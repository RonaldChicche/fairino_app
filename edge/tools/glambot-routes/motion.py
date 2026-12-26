"""Recorrido completo del brazo en una ruta, cuadro a cuadro, para verlo en sim/play.html antes de correrla."""
import kinematics as kin
from person_routes import REST_JOINTS, camera_path
from routes import RelativeWaypoint, camera_tcp, camera_to_flange, flange_to_camera_point

APPROACH_FRAMES = 80
ROUTE_SAMPLES = 40


def motion(spec, start=REST_JOINTS):
    """Acercamiento (MoveJ: cada articulación avanza a la par) y ruta (MoveL de la lente). Falla si un punto no se alcanza."""
    if not spec["camera"].get("tool"):
        raise ValueError("la simulación es para rutas que usan la herramienta de la cámara")
    tcp, seed = camera_tcp(spec["camera"]), spec["seed_joints"]
    track = [("acercamiento", [a + (b - a) * k / APPROACH_FRAMES for a, b in zip(start, seed)])
             for k in range(APPROACH_FRAMES + 1)]
    ref = seed
    for pose in camera_path(spec, ROUTE_SAMPLES):
        flange = camera_to_flange([RelativeWaypoint(pose[:3], pose[3:])], tcp)[0]
        solutions = kin.inverse((*flange.offset, *flange.rpy), ref)
        if not solutions:
            raise ValueError("el brazo no alcanza todo el recorrido")
        ref = solutions[0]
        track.append(("ruta", ref))

    frames = []
    for phase, joints in track:
        lens, rotation = flange_to_camera_point(kin.forward(joints), tcp)
        frames.append({"phase": phase, "joints": [round(v, 2) for v in joints],
                       "links": [[round(v, 1) for v in p] for p in kin.link_points(joints)],
                       "lens": [round(v, 1) for v in lens], "rotation": [[round(v, 5) for v in row] for row in rotation]})
    return {"limits": kin.JOINT_LIMITS_DEG, "frames": frames, "target": spec["target"], "mount_z": spec["robot"]["mount_z"],
            "person_height": spec["subject_height"], "fov_h_deg": spec["camera"]["fov_h_deg"]}
