"""Calcula el TCP de la cámara: dónde está el lente y hacia dónde mira, respecto a la brida.

Marco de la cámara: Z = eje óptico, X = derecha de la imagen, Y = abajo. Ángulos en la convención de FAIRINO (R = Rz·Ry·Rx).
"""
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

SQUARES, SQUARE_MM = (7, 5), 35.0
DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
BOARD = cv2.aruco.CharucoBoard(SQUARES, SQUARE_MM, SQUARE_MM * 0.75, DICTIONARY)
MIN_CORNERS = 10
MIN_PATTERN_POINTS, MIN_TOUCH_POINTS = 8, 4
# Con menos giro entre puntos, el lente y el patrón se confunden y el resultado parece bueno sin serlo.
MIN_SPREAD_DEG = 12.0


class NotEnough(ValueError):
    pass


def pattern_png(pixels_per_mm: int = 12) -> bytes:
    size = [int(n * SQUARE_MM * pixels_per_mm) for n in SQUARES]
    return cv2.imencode(".png", BOARD.generateImage(size))[1].tobytes()


def detect(image) -> tuple[np.ndarray, np.ndarray]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    corners, ids, _, _ = cv2.aruco.CharucoDetector(BOARD).detectBoard(gray)
    if ids is None or len(ids) < MIN_CORNERS:
        raise NotEnough(f"se ven {0 if ids is None else len(ids)} de {(SQUARES[0] - 1) * (SQUARES[1] - 1)} esquinas del patrón: "
                        "acércate, quita reflejos o cuida que no se corte")
    return corners.reshape(-1, 2).astype(float), ids.ravel()


def pose_to_matrix(pose) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = Rotation.from_euler("xyz", pose[3:], degrees=True).as_matrix(), pose[:3]
    return m


def matrix_to_pose(m) -> list[float]:
    return [*map(float, m[:3, 3]), *map(float, Rotation.from_matrix(m[:3, :3]).as_euler("xyz", degrees=True))]


def spread(poses) -> list[float]:
    """Giro de los puntos alrededor de cada uno de sus ejes principales, de mayor a menor, en grados."""
    rotations = Rotation.from_euler("xyz", [p[3:] for p in poses], degrees=True)
    vectors = (rotations.mean().inv() * rotations).as_rotvec(degrees=True)
    return sorted(np.sqrt(np.linalg.eigvalsh(vectors.T @ vectors / len(poses)).clip(0)).tolist(), reverse=True)


def _check(poses, minimum):
    if len(poses) < minimum:
        raise NotEnough(f"faltan {minimum - len(poses)} puntos para calcular")
    if spread(poses)[1] < MIN_SPREAD_DEG:
        raise NotEnough("los puntos se parecen demasiado: inclina la cámara también hacia el otro lado")


def _jackknife(estimates) -> np.ndarray:
    e = np.array(estimates)
    return np.sqrt((len(e) - 1) / len(e) * ((e - e.mean(0)) ** 2).sum(0))


def _pack(m):
    return np.r_[m[:3, 3], Rotation.from_matrix(m[:3, :3]).as_rotvec()]


def _unpack(v):
    m = np.eye(4)
    m[:3, 3], m[:3, :3] = v[:3], Rotation.from_rotvec(v[3:6]).as_matrix()
    return m


def _fit(flanges, objects, images, k, d, start):
    def residuals(x):
        tool, board, scale = _unpack(x[:6]), _unpack(x[6:12]), x[12]
        out = []
        for flange, obj, img in zip(flanges, objects, images):
            m = np.linalg.inv(flange @ tool) @ board
            seen, _ = cv2.projectPoints(obj * scale, cv2.Rodrigues(m[:3, :3])[0], m[:3, 3], k, d)
            out.append((seen.reshape(-1, 2) - img).ravel())
        return np.concatenate(out)

    fit = least_squares(residuals, start, x_scale=np.r_[[10] * 3, [0.1] * 3, [10] * 3, [0.1] * 3, 0.01], loss="soft_l1", f_scale=3.0)
    return fit.x, residuals(fit.x)


def _look_through_center(tool, k, d, size):
    """El video se recorta desde el centro de la imagen, que no cae justo en el eje óptico: se apunta con el centro."""
    x, y = cv2.undistortPoints(np.array([[[size[0] / 2, size[1] / 2]]]), k, d).ravel()
    ray = np.array([x, y, 1]) / np.linalg.norm([x, y, 1])
    out = tool.copy()
    out[:3, :3] = tool[:3, :3] @ Rotation.from_rotvec(np.cross([0, 0, 1], ray)).as_matrix()
    return out


def solve_pattern(points, size) -> dict:
    """points: [{pose, corners, ids}]. size: ancho y alto de la imagen."""
    poses = [p["pose"] for p in points]
    _check(poses, MIN_PATTERN_POINTS)
    grid = np.asarray(BOARD.getChessboardCorners(), dtype=np.float32)
    objects = [grid[np.asarray(p["ids"])] for p in points]
    images = [np.asarray(p["corners"], dtype=np.float32) for p in points]
    _, k, d, rvecs, tvecs = cv2.calibrateCamera(objects, images, tuple(size), None, None, flags=cv2.CALIB_RATIONAL_MODEL)

    flanges = [pose_to_matrix(p) for p in poses]
    rotation, translation = cv2.calibrateHandEye([f[:3, :3] for f in flanges], [f[:3, 3] for f in flanges],
                                                 [cv2.Rodrigues(r)[0] for r in rvecs], tvecs, method=cv2.CALIB_HAND_EYE_PARK)
    tool = np.eye(4)
    tool[:3, :3], tool[:3, 3] = rotation, translation.ravel()
    seen = np.eye(4)
    seen[:3, :3], seen[:3, 3] = cv2.Rodrigues(rvecs[0])[0], tvecs[0].ravel()
    start = np.r_[_pack(tool), _pack(flanges[0] @ tool @ seen), 1.0]

    x, residual = _fit(flanges, objects, images, k, d, start)
    tool = _look_through_center(_unpack(x[:6]), k, d, size)

    others = []
    for i in range(len(points)):
        keep = [j for j in range(len(points)) if j != i]
        y, _ = _fit([flanges[j] for j in keep], [objects[j] for j in keep], [images[j] for j in keep], k, d, x)
        turn = Rotation.from_matrix(_unpack(x[:6])[:3, :3].T @ _unpack(y[:6])[:3, :3]).as_rotvec(degrees=True)
        others.append(np.r_[y[:3], turn])
    sigma = _jackknife(others)

    errors, at = [], 0
    for img in images:
        chunk = residual[at:at + img.size]
        at += img.size
        errors.append(float(np.sqrt((chunk ** 2).sum() / len(img))))
    return {"tcp": matrix_to_pose(tool), "error_mm": float(np.linalg.norm(sigma[:3])), "error_deg": float(np.linalg.norm(sigma[3:])),
            "square_mm": float(x[12] * SQUARE_MM), "point_errors": errors, "unit": "px", "spread_deg": spread(poses)}


def solve_touch(points) -> dict:
    """points: [{pose}], todos con el mismo punto físico delante del lente. Da la posición, no el ángulo."""
    poses = [p["pose"] for p in points]
    _check(poses, MIN_TOUCH_POINTS)
    flanges = [pose_to_matrix(p) for p in poses]

    def fit(ms):
        a = np.vstack([np.c_[m[:3, :3], -np.eye(3)] for m in ms])
        return np.linalg.lstsq(a, -np.concatenate([m[:3, 3] for m in ms]), rcond=None)[0]

    x = fit(flanges)
    errors = [float(np.linalg.norm(m[:3, :3] @ x[:3] + m[:3, 3] - x[3:])) for m in flanges]
    sigma = _jackknife([fit(flanges[:i] + flanges[i + 1:])[:3] for i in range(len(flanges))])
    return {"tcp": [*map(float, x[:3]), None, None, None], "error_mm": float(np.linalg.norm(sigma)), "error_deg": None,
            "point_errors": errors, "unit": "mm", "spread_deg": spread(poses)}
