"""Recorrido completo del brazo, cuadro a cuadro: del reposo al inicio, la ruta y la vuelta al reposo."""
from edge.routes import kinematics as kin
from edge.routes.geometry import flange_to_camera_point
from edge.routes.person_routes import CAMERA_TCP, flange_path, plan, read_home
from edge.routes.travel import travel

ROUTE_SAMPLES = 16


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
