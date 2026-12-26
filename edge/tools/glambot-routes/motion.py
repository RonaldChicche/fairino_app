"""Recorrido completo del brazo, cuadro a cuadro: del reposo al inicio, la ruta y la vuelta al reposo."""
import kinematics as kin
from person_routes import CAMERA_TCP, MIN_HEIGHT_MM, flange_path, plan, read_home
from routes import flange_to_camera_point

TRAVEL_FRAMES = 80
ROUTE_SAMPLES = 16


def travel(start, end):
    """Movimiento articular (MoveJ): todas las articulaciones salen y llegan a la vez."""
    return [[a + (b - a) * k / TRAVEL_FRAMES for a, b in zip(start, end)] for k in range(TRAVEL_FRAMES + 1)]


def travel_problem(start, end, margin_deg=10):
    """Por qué no conviene ir de una postura a otra, o None. Solo conoce la mesa y los límites del brazo."""
    for joints in travel(start, end):
        if min(p[2] for p in kin.link_points(joints)[2:]) < MIN_HEIGHT_MM:
            return "el brazo pasaría muy cerca de la mesa"
        if min(min(v - lo, hi - v) for v, (lo, hi) in zip(joints, kin.JOINT_LIMITS_DEG)) < margin_deg:
            return "una articulación quedaría muy cerca de su límite"
    return None


def motion(name, distance, height):
    """Cuadros de `ida` (del reposo al inicio), `ruta` y `vuelta`. ValueError si el brazo no puede hacerla."""
    home = read_home()
    spec, info = plan(name, distance, height)
    track = [("ida", joints) for joints in travel(home, info["start"])]
    ref = info["start"]
    for pose in flange_path(spec, ROUTE_SAMPLES):
        ref = kin.inverse(pose, ref)[0]
        track.append(("ruta", ref))
    track += [("vuelta", joints) for joints in travel(ref, home)]

    frames = []
    for phase, joints in track:
        lens, rotation = flange_to_camera_point(kin.forward(joints), CAMERA_TCP)
        frames.append({"phase": phase, "joints": [round(v, 2) for v in joints],
                       "links": [[round(v, 1) for v in p] for p in kin.link_points(joints)],
                       "lens": [round(v, 1) for v in lens], "rotation": [[round(v, 5) for v in row] for row in rotation]})
    return {"limits": kin.JOINT_LIMITS_DEG, "frames": frames, "target": spec["target"], "mount_z": spec["robot"]["mount_z"],
            "person_height": spec["subject_height"], "fov_h_deg": spec["camera"]["fov_h_deg"]}
