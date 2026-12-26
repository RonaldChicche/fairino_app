"""Calcula el TCP de la cámara, dónde está el lente y hacia dónde mira respecto a la brida, con una punta fija.

Marco de la cámara: Z = hacia donde mira, X = derecha de la imagen, Y = abajo. Ángulos en la convención de FAIRINO (R = Rz·Ry·Rx).
"""
import numpy as np
from scipy.spatial.transform import Rotation

MIN_TOUCHES = 4
# Con menos giro entre puntos, un error de milímetros al acercarse se vuelve de centímetros en el resultado.
MIN_SPREAD_DEG = 12.0
MIN_AIM_MM = 150.0
MIN_EDGE_DEG = 15.0


class NotEnough(ValueError):
    pass


def pose_to_matrix(pose) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = Rotation.from_euler("xyz", pose[3:], degrees=True).as_matrix(), pose[:3]
    return m


def _unit(v):
    return v / np.linalg.norm(v)


def _spread(flanges) -> np.ndarray:
    rotations = Rotation.from_matrix([m[:3, :3] for m in flanges])
    vectors = (rotations.mean().inv() * rotations).as_rotvec(degrees=True)
    return np.sqrt(np.linalg.eigvalsh(vectors.T @ vectors / len(flanges)).clip(0))[::-1]


def _pivot(flanges) -> np.ndarray:
    """La punta vista desde la brida (3) y desde la base (3): es la misma en todos los puntos."""
    a = np.vstack([np.c_[m[:3, :3], -np.eye(3)] for m in flanges])
    return np.linalg.lstsq(a, -np.concatenate([m[:3, 3] for m in flanges]), rcond=None)[0]


def solve(touches, centers, edges, gap_mm: float) -> dict:
    """touches: poses de la brida con la punta casi pegada al lente. centers y edges: de lejos, con la punta
    en el centro y en el borde derecho de la pantalla. gap_mm: separación entre lente y punta al acercarse."""
    if len(touches) < MIN_TOUCHES:
        missing = MIN_TOUCHES - len(touches)
        raise NotEnough("falta 1 punto" if missing == 1 else f"faltan {missing} puntos")
    flanges = [pose_to_matrix(p) for p in touches]
    if _spread(flanges)[1] < MIN_SPREAD_DEG:
        raise NotEnough("los puntos se parecen demasiado: inclina más la cámara, y en direcciones distintas")

    x = _pivot(flanges)
    near, tip = x[:3], x[3:]
    n = len(flanges)
    others = np.array([_pivot(flanges[:i] + flanges[i + 1:]) for i in range(n)])
    error_mm = float(np.sqrt((n - 1) / n * ((others[:, :3] - others[:, :3].mean(0)) ** 2).sum()))
    result = {"tcp": [*map(float, near), None, None, None], "error_mm": error_mm, "error_deg": None, "gap_applied": False,
              # Contra lo que predicen los demás: con pocos puntos, uno malo arrastra el cálculo y se disimula.
              "point_errors": [float(np.linalg.norm(m[:3, :3] @ o[:3] + m[:3, 3] - o[3:])) for m, o in zip(flanges, others)]}

    def seen(pose):
        m = pose_to_matrix(pose)
        return m[:3, :3].T @ (tip - m[:3, 3])

    if not centers:
        return result
    rays = [seen(p) - near for p in centers]
    distance = min(np.linalg.norm(r) for r in rays)
    if distance < MIN_AIM_MM:
        return result | {"aim_problem": "en el punto centrado la cámara estaba muy cerca. Quítalo y repite a unos 30 cm"}
    z = _unit(sum(_unit(r) for r in rays))
    lens = near - gap_mm * z
    result |= {"tcp": [*map(float, lens), None, None, None], "gap_applied": True,
               "error_deg": float(np.degrees(np.arctan2(error_mm, distance)))}
    if not edges:
        return result
    sideways = []
    for pose in edges:
        ray = seen(pose) - lens
        if np.degrees(np.arccos(np.clip(_unit(ray) @ z, -1, 1))) < MIN_EDGE_DEG:
            return result | {"aim_problem": "en el punto del borde, la punta estaba casi en el centro. Quítalo y repite con la punta en el borde derecho"}
        sideways.append(_unit(ray - (ray @ z) * z))
    right = _unit(sum(sideways))
    rotation = np.c_[right, np.cross(z, right), z]
    result["tcp"][3:] = map(float, Rotation.from_matrix(rotation).as_euler("xyz", degrees=True))
    return result
