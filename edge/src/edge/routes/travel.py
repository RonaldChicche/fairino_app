"""Viajes del brazo entre el reposo y la ruta: por dónde pasa y si conviene hacerlos."""
from edge.routes import kinematics as kin
from edge.routes.person_routes import MIN_HEIGHT_MM

TRAVEL_FRAMES = 80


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
