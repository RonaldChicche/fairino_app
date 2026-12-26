"""Recorrido completo del brazo, cuadro a cuadro: del reposo al inicio, la ruta y la vuelta al reposo."""
import json

import kinematics as kin
from person_routes import HOME_FILE, camera_path
from routes import RelativeWaypoint, camera_tcp, camera_to_flange, flange_to_camera_point

TRAVEL_FRAMES = 80
ROUTE_SAMPLES = 16


def travel(start, end):
    """Movimiento articular (MoveJ): todas las articulaciones salen y llegan a la vez."""
    return [[a + (b - a) * k / TRAVEL_FRAMES for a, b in zip(start, end)] for k in range(TRAVEL_FRAMES + 1)]


def motion(spec):
    """Cuadros de `ida` (del reposo al inicio), `ruta` y `vuelta`. Falla si la ruta tiene un punto que no se alcanza."""
    if not spec["camera"].get("tool"):
        raise ValueError("la simulación es para rutas que usan la herramienta de la cámara")
    home = json.loads(HOME_FILE.read_text(encoding="utf-8"))["joints"]
    tcp, seed = camera_tcp(spec["camera"]), spec["seed_joints"]
    track = [("ida", joints) for joints in travel(home, seed)]
    ref = seed
    for pose in camera_path(spec, ROUTE_SAMPLES):
        flange = camera_to_flange([RelativeWaypoint(pose[:3], pose[3:])], tcp)[0]
        solutions = kin.inverse((*flange.offset, *flange.rpy), ref)
        if not solutions:
            raise ValueError("el brazo no alcanza todo el recorrido")
        ref = solutions[0]
        track.append(("ruta", ref))
    track += [("vuelta", joints) for joints in travel(ref, home)]

    frames = []
    for phase, joints in track:
        lens, rotation = flange_to_camera_point(kin.forward(joints), tcp)
        frames.append({"phase": phase, "joints": [round(v, 2) for v in joints],
                       "links": [[round(v, 1) for v in p] for p in kin.link_points(joints)],
                       "lens": [round(v, 1) for v in lens], "rotation": [[round(v, 5) for v in row] for row in rotation]})
    return {"limits": kin.JOINT_LIMITS_DEG, "frames": frames, "target": spec["target"], "mount_z": spec["robot"]["mount_z"],
            "person_height": spec["subject_height"], "fov_h_deg": spec["camera"]["fov_h_deg"]}
