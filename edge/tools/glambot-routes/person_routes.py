#!/usr/bin/env python3
"""Rutas para una persona de pie frente al robot. Parámetros: su distancia a la base y su altura (C4 en Notion).

Aquí se define la forma de cada ruta; person_lua.py la escribe como programa del robot, motion.py la dibuja y
tools/route-test la corre. Este archivo no se conecta al robot.

  python3 person_routes.py        # tabla de distancias y alturas que el brazo alcanza
"""
import functools
import json
import math
from pathlib import Path

import kinematics as kin
from routes import RelativeWaypoint, _add, _norm, aim_errors, camera_tcp, camera_to_flange, interpolate_pose, route_from_spec

# Montaje: del piso a la base y hacia dónde está la persona (180 = -X de la base).
MOUNT_Z = 774
DIRECTION_DEG = 180

# Herramienta `camara` del controlador: debe tener estos mismos valores, y el Lua lo comprueba antes de mover.
# Posición medida con tcp-calibration (B3). Giro de -90°: el soporte, abajo de la imagen, mira hacia +X de la brida.
# Los 8° son de una foto de perfil (unos 7°) y del punto 7 de la calibración (10° ± 5°): la cámara mira algo más arriba que la brida.
CAMERA_TOOL = 2
CAMERA_TCP = [-17.9, 18.7, 94.7, 8.0, 0.0, -90.0]
# Reposo: de ahí sale el brazo hacia el inicio de una ruta y ahí vuelve. Se cambia con home.py.
HOME_FILE = Path(__file__).resolve().parent / "home.json"

# Ancho visible tras recortar 9:16 del centro de un cuadro 16:9 en Wide. Aproximado, sin medir.
FOV_H_DEG = 42
# La cámara mira 300 mm por debajo de los ojos: así caen en la línea del tercio superior.
HEAD_FRAC = 0.935
AIM_Z_OFFSET = -300

# Rango de los parámetros: todo lo que hay dentro lo alcanza el brazo (la tabla de este archivo).
DISTANCE_MM = (1900, 2400)
HEIGHT_MM = (1400, 2000)
NOMINAL = {"distance": 2000, "height": 1700}

# La cámara se queda a esta distancia de la persona mientras el brazo llegue: el encuadre no cambia al alejarse ella.
LENS_DISTANCE_MM = 1220
MAX_AHEAD_MM = 950
LENS_Z_MM = (300, 1130)
POINTS = 17
# Parte inicial y final del tiempo en que los puntos van más juntos, para arrancar y frenar suave. Supone que el robot tarda
# lo mismo en cada tramo, y a velocidad real no se cumple: al final acelera y frena de golpe (NOTAS.md, sin resolver).
RAMP = 0.2
CURVE_STEPS = 400

MIN_HEIGHT_MM = 80
MIN_JOINT_MARGIN_DEG = 10
MAX_JUMP_DEG = 15
SAMPLES = 8


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def aim_z(height):
    """Altura a la que mira la cámara, desde la base."""
    return HEAD_FRAC * height + AIM_Z_OFFSET - MOUNT_Z


def _setup(distance, height):
    ahead = min(distance - LENS_DISTANCE_MM, MAX_AHEAD_MM)
    low = max(aim_z(height), LENS_Z_MM[0])
    return ahead, distance - ahead, low, min(low + 600, LENS_Z_MM[1])


def corner(t, distance, height):
    """De la esquina superior izquierda baja a la altura del pecho y sigue de paneo a la derecha, en una sola curva."""
    ahead, radius, low, high = _setup(distance, height)
    down, lateral = _ease(t / 0.55), 450 - 970 * _ease((t - 0.12) / 0.88)
    near = distance - math.sqrt(radius ** 2 - lateral ** 2)
    return ahead - 130 + (near - ahead + 130) * down, lateral, high + (low - high) * down


def arc(t, distance, height):
    """Rodea a la persona de derecha a izquierda a la altura del pecho, subiendo un poco."""
    _, radius, low, _ = _setup(distance, height)
    angle = math.asin(500 / radius) * (2 * t - 1)
    return distance - radius * math.cos(angle), radius * math.sin(angle), low + 240 * t


ROUTES = {"persona-esquina-arco": corner, "persona-arco": arc}


def _progress(t):
    """Parte del recorrido hecha en el instante t: arranque suave, velocidad pareja y frenado suave."""
    if t > 0.5:
        return 1 - _progress(1 - t)
    q = min(t / RAMP, 1)
    return (RAMP * (q ** 3 - q ** 4 / 2) + max(t - RAMP, 0)) / (1 - RAMP)


def lens_points(name, distance, height):
    """Puntos de la lente (hacia la persona, hacia la izquierda de la cámara, altura), a igual tiempo entre sí."""
    curve = [ROUTES[name](i / CURVE_STEPS, distance, height) for i in range(CURVE_STEPS + 1)]
    lengths = [0.0]
    for a, b in zip(curve, curve[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    points, j = [], 1
    for n in range(POINTS):
        wanted = lengths[-1] * _progress(n / (POINTS - 1))
        while j < CURVE_STEPS and lengths[j] < wanted:
            j += 1
        part = (wanted - lengths[j - 1]) / (lengths[j] - lengths[j - 1])
        points.append(tuple(a + (b - a) * part for a, b in zip(curve[j - 1], curve[j])))
    return points


def build_spec(name, distance=NOMINAL["distance"], height=NOMINAL["height"]):
    angle = math.radians(DIRECTION_DEG)
    forward, side = (math.cos(angle), math.sin(angle)), (-math.sin(angle), math.cos(angle))
    target = [distance * forward[0], distance * forward[1], aim_z(height)]
    offsets = [[(ahead - distance) * forward[0] + lateral * side[0], (ahead - distance) * forward[1] + lateral * side[1], z - target[2]]
               for ahead, lateral, z in lens_points(name, distance, height)]
    return {
        "name": name, "target": target, "subject_height": height, "aim_z_offset": AIM_Z_OFFSET,
        "robot": {"mount_z": MOUNT_Z, "reach_mm": 1400},
        "camera": {"fov_h_deg": FOV_H_DEG, "tool": CAMERA_TOOL, "tcp": CAMERA_TCP},
        "motion": {"speed": 10, "acc": 20, "blend_mm": 30, "camera_timeout_s": 30},
        "seed_joints": None,
        "waypoints": [{"id": i, "offset": offset} for i, offset in enumerate(offsets, 1)],
        "segments": [],
    }


def read_home():
    return json.loads(HOME_FILE.read_text(encoding="utf-8"))["joints"]


def camera_path(spec, samples):
    """Poses de la cámara a lo largo de la ruta, con `samples` pasos por tramo."""
    camera = [(*_add(spec["target"], wp.offset), *wp.rpy) for wp in route_from_spec(spec)]
    path = [camera[0]]
    for a, b in zip(camera, camera[1:]):
        path.extend(interpolate_pose(a, b, k / samples) for k in range(1, samples + 1))
    return path


def flange_path(spec, samples=SAMPLES):
    """Poses de la brida que siguen a la cámara a lo largo de la ruta."""
    cameras = [RelativeWaypoint(p[:3], p[3:]) for p in camera_path(spec, samples)]
    return [(*wp.offset, *wp.rpy) for wp in camera_to_flange(cameras, camera_tcp(spec["camera"]))]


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


def turn(a, b):
    """Lo que gira la articulación que más gira entre dos posturas."""
    return max(abs(x - y) for x, y in zip(a, b))


def _start_candidates(name, distance, height, poses, home):
    """Posturas para el primer punto. La ruta nominal elige la que menos gira desde el reposo, porque un giro grande de
    muñeca enreda el cable; las demás parten de la nominal, igual que el programa del robot."""
    if (distance, height) == (NOMINAL["distance"], NOMINAL["height"]):
        return sorted(kin.inverse(poses[0]), key=lambda seed: turn(seed, home))
    return kin.inverse(poses[0], nominal_start(name, tuple(home)))[:1]


@functools.lru_cache(maxsize=None)
def nominal_start(name, home):
    return plan(name, home=home)[1]["start"]


def plan(name, distance=NOMINAL["distance"], height=NOMINAL["height"], home=None):
    """Ruta con sus posturas: spec, y un resumen con `start`, `end` y medidas. ValueError si el brazo no puede hacerla."""
    home = home or read_home()
    spec = build_spec(name, distance, height)
    target, tcp = tuple(spec["target"]), camera_tcp(spec["camera"])
    poses = flange_path(spec)
    reasons = []
    for seed in _start_candidates(name, distance, height, poses, home):
        outcome = follow(poses, seed)
        if isinstance(outcome, str):
            reasons.append(outcome)
            continue
        margin, low, track = outcome
        spec["seed_joints"] = [round(v, 4) for v in seed]
        distances = [_norm(w["offset"]) for w in spec["waypoints"]]
        return spec, {
            "start": seed, "end": track[-1], "margin": margin, "height": low,
            "turn": max(turn(seed, home), turn(track[-1], home)),
            "aim": max(aim_errors(p, target, tcp)[0] for p in poses), "near": min(distances), "far": max(distances),
        }
    raise ValueError("; ".join(reasons) or kin.check(poses[0])["detail"])


def main():
    for name in ROUTES:
        print(f"\n{name}: margen articular / giro desde o hacia el reposo / distancia mínima de la cámara a la persona")
        heights = range(HEIGHT_MM[0], HEIGHT_MM[1] + 1, 200)
        print("distancia " + "".join(f"{h / 1000:>16.2f} m" for h in heights))
        for distance in range(DISTANCE_MM[0], DISTANCE_MM[1] + 1, 250):
            cells = []
            for height in heights:
                try:
                    _, info = plan(name, distance, height)
                    cells.append(f"{info['margin']:.0f}° / {info['turn']:.0f}° / {info['near'] / 1000:.2f}")
                except ValueError:
                    cells.append("no llega")
            print(f"{distance / 1000:>7.2f} m " + "".join(f"{c:>18}" for c in cells))


if __name__ == "__main__":
    main()
