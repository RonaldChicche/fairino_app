#!/usr/bin/env python3
"""Rutas de prueba para una persona de pie frente al robot, a partir de tres medidas.

Escribe routes/<ruta>.json, que el simulador abre y del que sale el Lua. No se conecta al robot. Solo escribe
una ruta si todo su recorrido es alcanzable, con margen en las articulaciones y sin bajar a la mesa.

  python3 person_routes.py --mount-z 700 --distance 2000

  --mount-z    del piso a la base del robot, mm
  --distance   de la base a los pies de la persona, mm, en horizontal
  --direction  hacia dónde está la persona: ángulo en el plano XY de la base, grados (180 = -X)
"""
import argparse
import json
import math
from pathlib import Path

import kinematics as kin
from routes import RelativeWaypoint, _add, _norm, aim_errors, camera_tcp, camera_to_flange, interpolate_pose, route_from_spec

ROUTES_DIR = Path(__file__).resolve().parent / "routes"

# Herramienta `camara` del controlador: debe tener estos mismos valores, y el Lua lo comprueba antes de mover.
# Posición medida con tcp-calibration (B3). Giro de -90°: el soporte, abajo de la imagen, mira hacia +X de la brida.
# Los 8° son de una foto de perfil (unos 7°) y del punto 7 de la calibración (10° ± 5°): la cámara mira algo más arriba que la brida.
CAMERA_TOOL = 2
CAMERA_TCP = [-17.9, 18.7, 94.7, 8.0, 0.0, -90.0]
# Reposo: de ahí sale el brazo hacia el inicio de una ruta y ahí vuelve. Se cambia con home.py.
HOME_FILE = Path(__file__).resolve().parent / "home.json"
HOME_JOINTS = json.loads(HOME_FILE.read_text(encoding="utf-8"))["joints"]
# Ancho visible tras recortar 9:16 del centro de un cuadro 16:9 en Wide. Aproximado, sin medir.
FOV_H_DEG = 42
HEAD_FRAC = 0.935
AIM_Z_OFFSET = -300

ARM_REACH_WITH_CAMERA_MM = 1500
PERSON_MARGIN_MM = 300
MIN_HEIGHT_MM = 80
MIN_JOINT_MARGIN_DEG = 10
MAX_JUMP_DEG = 15
SAMPLES = 8

def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def swoop(distance, straight=False, start=(650, 450, 600), pan_ahead=780, pan_side=520, points=13):
    """De una esquina superior baja a la altura del pecho y sigue de paneo al otro lado, en una sola curva.

    El paneo es un arco alrededor de la persona (su tamaño no cambia) o, con `straight`, una recta (crece al pasar por
    el centro).
    """
    radius = distance - pan_ahead

    def at(t):
        down, lateral = _ease(t / 0.55), start[1] - (start[1] + pan_side) * _ease((t - 0.12) / 0.88)
        low = pan_ahead if straight else distance - math.sqrt(radius ** 2 - lateral ** 2)
        return start[0] + (low - start[0]) * down, lateral, start[2] * (1 - down)

    return _even(at, points)


def arc(distance, center_ahead=760, side=500, rise=240, points=13):
    """Rodea a la persona de derecha a izquierda a la altura del pecho, subiendo un poco."""
    radius = distance - center_ahead
    edge = math.asin(side / radius)

    def at(t):
        angle = edge * (2 * t - 1)
        return distance - radius * math.cos(angle), radius * math.sin(angle), rise * t
    return _even(at, points)


def _even(at, points):
    """Puntos a igual distancia entre sí sobre la curva `at(0..1)`, para que la velocidad sea pareja."""
    curve = [at(i / 400) for i in range(401)]
    lengths = [0.0]
    for a, b in zip(curve, curve[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    return [curve[min(range(401), key=lambda i: abs(lengths[i] - lengths[-1] * n / (points - 1)))] for n in range(points)]


# Posición de la cámara en cada punto: (hacia la persona desde el eje de la base, hacia un lado, sobre la mira), mm.
# Las fijas no dependen de --distance: así quedan siempre al alcance y al alejar a la persona solo cambia el encuadre.
SHAPES = {
    "persona-esquina-arco": swoop,
    "persona-esquina-recta": lambda distance: swoop(distance, straight=True),
    "persona-grua": [(900, 0, -100), (900, 0, 100), (900, 0, 300), (900, 0, 500)],
    "persona-arco": arc,
    "persona-acercamiento": [(550, 0, 250), (720, 0, 170), (880, 0, 90), (1000, 0, 30)],
}


def build_spec(name, shape, args):
    direction = math.radians(args.direction)
    head = HEAD_FRAC * args.person_height
    target = [args.distance * math.cos(direction), args.distance * math.sin(direction),
              head + AIM_Z_OFFSET - args.mount_z]
    points = shape(args.distance) if callable(shape) else shape
    waypoints = []
    forward, side = (math.cos(direction), math.sin(direction)), (-math.sin(direction), math.cos(direction))
    for i, (ahead, lateral, dz) in enumerate(points, 1):
        back = ahead - args.distance
        offset = [back * forward[0] + lateral * side[0], back * forward[1] + lateral * side[1], dz]
        waypoints.append({"id": i, "offset": [round(v, 1) for v in offset]})
    return {
        "name": name,
        "target": [round(v, 1) for v in target],
        "subject_height": args.person_height,
        "aim_z_offset": AIM_Z_OFFSET,
        "robot": {"mount_z": args.mount_z, "reach_mm": 1400},
        "camera": {"fov_h_deg": FOV_H_DEG, "tool": CAMERA_TOOL, "tcp": CAMERA_TCP},
        "motion": {"speed": 10, "acc": 20, "blend_mm": 30 if callable(shape) else 10, "camera_timeout_s": 30},
        "seed_joints": None,
        "waypoints": waypoints,
        "segments": [{"from": i, "to": i + 1, "type": "line", "bulge_mm": 0, "samples": 6}
                     for i in range(1, len(waypoints))],
    }


def camera_path(spec, samples):
    """Poses de la cámara a lo largo de la ruta, con `samples` pasos por tramo."""
    camera = [(*_add(spec["target"], wp.offset), *wp.rpy) for wp in route_from_spec(spec)]
    path = [camera[0]]
    for a, b in zip(camera, camera[1:]):
        path.extend(interpolate_pose(a, b, k / samples) for k in range(1, samples + 1))
    return path


def follow(poses, seed):
    """(margen articular, altura mínima, posturas) siguiendo la ruta desde una postura, o el motivo del rechazo."""
    margin, height, ref, track = math.inf, math.inf, seed, []
    for index, pose in enumerate(poses):
        solutions = kin.inverse(pose, ref)
        if not solutions:
            return kin.check(pose, ref)["detail"] or "sin solución"
        joints = solutions[0]
        if index and max(abs(a - b) for a, b in zip(joints, ref)) > MAX_JUMP_DEG:
            return "la postura salta de golpe"
        margin = min(margin, *(min(v - lo, hi - v) for v, (lo, hi) in zip(joints, kin.JOINT_LIMITS_DEG)))
        height = min(height, *(p[2] for p in kin.link_points(joints)[2:]))
        track.append(joints)
        ref = joints
    if margin < MIN_JOINT_MARGIN_DEG:
        return f"solo quedan {margin:.0f}° hasta un límite articular"
    if height < MIN_HEIGHT_MM:
        return f"una articulación baja a {height:.0f} mm de la mesa"
    return margin, height, track


def flange_path(spec, samples=SAMPLES):
    """Poses de la brida que siguen a la cámara a lo largo de la ruta."""
    cameras = [RelativeWaypoint(p[:3], p[3:]) for p in camera_path(spec, samples)]
    return [(*wp.offset, *wp.rpy) for wp in camera_to_flange(cameras, camera_tcp(spec["camera"]))]


def route_end(spec):
    """Articulaciones al terminar la ruta, saliendo de su postura inicial."""
    joints = spec["seed_joints"]
    for pose in flange_path(spec):
        joints = kin.inverse(pose, joints)[0]
    return joints


def plan(spec, home=HOME_JOINTS):
    """Pone en el spec la mejor postura de partida y devuelve el resumen de la ruta. Falla si ninguna sirve."""
    target = tuple(spec["target"])
    tcp = camera_tcp(spec["camera"])
    poses = flange_path(spec)

    outcomes = [(seed, follow(poses, seed)) for seed in kin.inverse(poses[0])]
    valid = [(seed, o) for seed, o in outcomes if not isinstance(o, str)]
    if not valid:
        reasons = sorted({o for _, o in outcomes}) or [kin.check(poses[0])["detail"]]
        raise ValueError("; ".join(reasons))
    # La que menos gira desde el reposo: un giro grande de muñeca enreda el cable de la cámara.
    turn = lambda joints: max(abs(a - b) for a, b in zip(joints, home))
    seed, (margin, height, _) = min(valid, key=lambda item: turn(item[0]))
    spec["seed_joints"] = [round(v, 4) for v in seed]
    offsets = [w["offset"] for w in spec["waypoints"]]
    return {
        "margin": margin, "height": height, "turn": turn(seed),
        "aim": max(aim_errors(p, target, tcp)[0] for p in poses),
        "tilt": max(abs(aim_errors(p, target, tcp)[1]) for p in poses),
        "length": sum(math.dist(a, b) for a, b in zip(offsets, offsets[1:])),
        "near": min(_norm(o) for o in offsets), "far": max(_norm(o) for o in offsets),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mount-z", type=float, required=True)
    parser.add_argument("--distance", type=float, required=True)
    parser.add_argument("--direction", type=float, default=180.0)
    parser.add_argument("--person-height", type=float, default=1700.0)
    args = parser.parse_args()
    if args.distance < ARM_REACH_WITH_CAMERA_MM + PERSON_MARGIN_MM:
        parser.error(f"a {args.distance:.0f} mm la persona queda al alcance del brazo o muy cerca: "
                     f"usa al menos {ARM_REACH_WITH_CAMERA_MM + PERSON_MARGIN_MM} mm")

    failed = False
    for name, shape in SHAPES.items():
        spec = build_spec(name, shape, args)
        try:
            info = plan(spec)
        except ValueError as exc:
            failed = True
            print(f"{name}: NO SIRVE, no se escribió. {exc}")
            continue
        (ROUTES_DIR / f"{name}.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {info['length']:.0f} mm de recorrido · cámara a {info['near']:.0f}-{info['far']:.0f} mm de la persona · "
              f"margen articular {info['margin']:.0f}° · giro desde el reposo {info['turn']:.0f}° · altura mínima sobre la base {info['height']:.0f} mm · "
              f"puntería {info['aim']:.2f}° · horizonte {info['tilt']:.2f}°")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
