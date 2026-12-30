"""Geometría de las rutas: la cámara mira siempre a un punto, en la convención de FAIRINO.

Unidades FAIRINO: mm y grados. La orientación rx, ry, rz es una rotación ZYX del sistema flotante
(CobotsManual/robot_brief_introduction.rst), es decir R = Rz(rz) · Ry(ry) · Rx(rx).

Marco de la cámara (TCP): Z = eje óptico, X = derecha de la imagen, Y = abajo de la imagen.
Horizonte nivelado: el eje X de la cámara se mantiene horizontal.

Las rutas se definen relativas al objetivo: la orientación de cada punto depende solo del vector objetivo → cámara,
así que trasladar la ruta junto con el objetivo conserva el "mirar a".
"""
import math
from dataclasses import dataclass

WORLD_UP = (0.0, 0.0, 1.0)
ORIGIN = (0.0, 0.0, 0.0)


def _sub(a, b):
    return tuple(ai - bi for ai, bi in zip(a, b))


def _add(a, b):
    return tuple(ai + bi for ai, bi in zip(a, b))


def _dot(a, b):
    return sum(ai * bi for ai, bi in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    return math.sqrt(_dot(a, a))


def _normalize(a):
    n = _norm(a)
    if n < 1e-9:
        raise ValueError("vector nulo: la cámara coincide con el objetivo")
    return tuple(ai / n for ai in a)


def _column(rotation, i):
    return tuple(rotation[r][i] for r in range(3))


def look_at_rotation(camera, target, up=WORLD_UP):
    """Rotación (filas de una matriz 3x3) cuyo eje Z apunta de la cámara al objetivo, con X horizontal."""
    z = _normalize(_sub(target, camera))
    x = _cross(z, up)
    if _norm(x) < 1e-6:
        raise ValueError("la cámara mira en vertical: el horizonte queda indefinido")
    x = _normalize(x)
    y = _cross(z, x)
    return tuple((x[r], y[r], z[r]) for r in range(3))


def rotation_to_fairino_rpy(rotation):
    """Matriz → (rx, ry, rz) en grados con R = Rz(rz) · Ry(ry) · Rx(rx)."""
    r = rotation
    ry = math.atan2(-r[2][0], math.hypot(r[0][0], r[1][0]))
    rx = math.atan2(r[2][1], r[2][2])
    rz = math.atan2(r[1][0], r[0][0])
    return tuple(math.degrees(a) for a in (rx, ry, rz))


def fairino_rpy_to_rotation(rx, ry, rz):
    """(rx, ry, rz) en grados → matriz con R = Rz(rz) · Ry(ry) · Rx(rx)."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return (
        (cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa),
        (sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa),
        (-sb, cb * sa, cb * ca),
    )


def rotation_to_quaternion(rotation):
    """Matriz → cuaternión (w, x, y, z) normalizado."""
    r = rotation
    trace = r[0][0] + r[1][1] + r[2][2]
    if trace > 0:
        s = 0.5 / math.sqrt(trace + 1.0)
        q = (0.25 / s, (r[2][1] - r[1][2]) * s, (r[0][2] - r[2][0]) * s, (r[1][0] - r[0][1]) * s)
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = 2.0 * math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2])
        q = ((r[2][1] - r[1][2]) / s, 0.25 * s, (r[1][0] + r[0][1]) / s, (r[0][2] + r[2][0]) / s)
    elif r[1][1] > r[2][2]:
        s = 2.0 * math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2])
        q = ((r[0][2] - r[2][0]) / s, (r[1][0] + r[0][1]) / s, 0.25 * s, (r[2][1] + r[1][2]) / s)
    else:
        s = 2.0 * math.sqrt(1.0 + r[2][2] - r[0][0] - r[1][1])
        q = ((r[1][0] - r[0][1]) / s, (r[0][2] + r[2][0]) / s, (r[2][1] + r[1][2]) / s, 0.25 * s)
    n = math.sqrt(sum(v * v for v in q))
    return tuple(v / n for v in q)


def quaternion_to_rotation(q):
    w, x, y, z = q
    return (
        (1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
        (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
        (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)),
    )


def slerp(q0, q1, t):
    """Interpolación esférica entre cuaternientos (camino corto)."""
    d = sum(a * b for a, b in zip(q0, q1))
    if d < 0:
        q1, d = tuple(-v for v in q1), -d
    if d > 0.9995:
        q = tuple(a + t * (b - a) for a, b in zip(q0, q1))
    else:
        theta = math.acos(d)
        s0, s1 = math.sin((1 - t) * theta) / math.sin(theta), math.sin(t * theta) / math.sin(theta)
        q = tuple(s0 * a + s1 * b for a, b in zip(q0, q1))
    n = math.sqrt(sum(v * v for v in q))
    return tuple(v / n for v in q)


def interpolate_pose(pose_a, pose_b, t):
    """Pose intermedia (x, y, z, rx, ry, rz): posición lineal y orientación por slerp, como un MoveL sin blending."""
    position = tuple(a + t * (b - a) for a, b in zip(pose_a[:3], pose_b[:3]))
    qa = rotation_to_quaternion(fairino_rpy_to_rotation(*pose_a[3:6]))
    qb = rotation_to_quaternion(fairino_rpy_to_rotation(*pose_b[3:6]))
    return (*position, *rotation_to_fairino_rpy(quaternion_to_rotation(slerp(qa, qb, t))))


@dataclass(frozen=True)
class RelativeWaypoint:
    offset: tuple  # mm: vector objetivo → cámara (TCP)
    rpy: tuple     # grados, convención FAIRINO


def camera_tcp(camera):
    """TCP de la cámara según el JSON de una ruta: `tcp` (6 valores medidos) o el antiguo `offset_mm` sobre Z."""
    return camera["tcp"] if camera.get("tcp") else camera["offset_mm"]


def _tool(tcp):
    """(posición, rotación) de la cámara en la brida. Un número suelto es una distancia sobre el eje Z."""
    if isinstance(tcp, (int, float)):
        tcp = (0.0, 0.0, tcp, 0.0, 0.0, 0.0)
    x, y, z, rx, ry, rz = (float(v) for v in tcp)
    return (x, y, z), fairino_rpy_to_rotation(rx, ry, rz)


def _rotate(rotation, v):
    return tuple(_dot(row, v) for row in rotation)


def _compose(a, b):
    return tuple(tuple(_dot(row, _column(b, c)) for c in range(3)) for row in a)


def camera_to_flange(route, tcp):
    """Ruta de la brida a partir de la de la cámara y su TCP. Sigue siendo relativa al objetivo."""
    position, rotation = _tool(tcp)
    inverse = tuple(_column(rotation, c) for c in range(3))
    flange = []
    for wp in route:
        flange_rotation = _compose(fairino_rpy_to_rotation(*wp.rpy), inverse)
        offset = _sub(wp.offset, _rotate(flange_rotation, position))
        flange.append(RelativeWaypoint(offset, rotation_to_fairino_rpy(flange_rotation)))
    return flange


def flange_to_camera_point(flange_pose, tcp):
    """Posición de la cámara y su orientación a partir de una pose de brida (x, y, z, rx, ry, rz)."""
    position, rotation = _tool(tcp)
    flange_rotation = fairino_rpy_to_rotation(*flange_pose[3:6])
    return _add(flange_pose[:3], _rotate(flange_rotation, position)), _compose(flange_rotation, rotation)


def aim_errors(flange_pose, target, tcp):
    """(error del eje óptico respecto al objetivo, inclinación del horizonte) en grados para una pose de brida."""
    position, rotation = flange_to_camera_point(flange_pose, tcp)
    to_target = _normalize(_sub(target, position))
    aim = math.degrees(math.acos(max(-1.0, min(1.0, _dot(_column(rotation, 2), to_target)))))
    tilt = math.degrees(math.asin(max(-1.0, min(1.0, _column(rotation, 0)[2]))))
    return aim, tilt


def _chord_normal(a, b):
    """Dirección perpendicular a la cuerda a→b que se aleja del objetivo (el origen)."""
    chord = _sub(b, a)
    if _norm(chord) < 1e-9:
        return WORLD_UP
    u = _normalize(chord)
    mid = tuple((ai + bi) / 2 for ai, bi in zip(a, b))
    radial = _sub(mid, tuple(_dot(mid, u) * ui for ui in u))
    if _norm(radial) < 1e-6:  # la cuerda pasa por el objetivo: el arco se abomba hacia arriba
        radial = _sub(WORLD_UP, tuple(_dot(WORLD_UP, u) * ui for ui in u))
    return _normalize(radial)


def arc_offsets(a, b, bulge_mm, samples):
    """Puntos intermedios de un arco entre a y b, abombado bulge_mm perpendicular a la cuerda.

    Es una Bézier cuadrática que pasa exactamente por el punto de abombado en la mitad, no un arco
    circular exacto: para diseñar una toma la diferencia es invisible, y la puntería no depende de
    esto porque la orientación de cada punto se recalcula con look_at.
    """
    if samples < 1 or abs(bulge_mm) < 1e-9:
        return []
    mid = tuple((ai + bi) / 2 for ai, bi in zip(a, b))
    via = _add(mid, tuple(bulge_mm * ni for ni in _chord_normal(a, b)))
    control = _sub(tuple(2 * v for v in via), mid)
    points = []
    for i in range(1, samples + 1):
        t = i / (samples + 1)
        s = 1 - t
        points.append(tuple(s * s * ai + 2 * s * t * ci + t * t * bi for ai, ci, bi in zip(a, control, b)))
    return points


def _spec_points(spec):
    """[(offset, id)] de la ruta de cámara ya densificada; id es None en los puntos que genera un arco."""
    waypoints = spec["waypoints"]
    if len(waypoints) < 2:
        raise ValueError("la ruta necesita al menos 2 puntos")
    offsets_by_id = {w["id"]: tuple(float(v) for v in w["offset"]) for w in waypoints}
    order = [w["id"] for w in waypoints]
    segments = {(s["from"], s["to"]): s for s in spec.get("segments", [])}

    points = []
    for i, wid in enumerate(order):
        points.append((offsets_by_id[wid], wid))
        if i + 1 == len(order):
            continue
        nxt = order[i + 1]
        segment = segments.get((wid, nxt), {"type": "line"})
        if segment.get("type") == "arc":
            points.extend((o, None) for o in arc_offsets(offsets_by_id[wid], offsets_by_id[nxt],
                                                         float(segment.get("bulge_mm", 0.0)),
                                                         int(segment.get("samples", 6))))
    return points


def route_from_spec(spec):
    """Ruta de cámara a partir del JSON del simulador: densifica los arcos y calcula las orientaciones."""
    return [RelativeWaypoint(o, rotation_to_fairino_rpy(look_at_rotation(o, ORIGIN)))
            for o, _ in _spec_points(spec)]
