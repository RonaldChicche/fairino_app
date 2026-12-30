#!/usr/bin/env python3
"""Compara la velocidad que pide el plan con la que hizo el robot: uv run python tools/glambot-routes/speed_report.py [archivo ...]

Sin argumentos usa las lecturas de medidas/: siete tomas del 2026-12-26 en el FR10, con el instante y los ángulos del
brazo. Las tomas nuevas quedan en edge/data/route-test/<id>/ (track.json y take.json): pasa la ruta de su track.json.
"""
import json
import math
import sys
from bisect import bisect_left
from pathlib import Path

from edge.routes import kinematics as kin
from edge.routes import person_routes as p
from edge.routes.geometry import flange_to_camera_point

STEP_S = 0.2
# Velocidad que se busca: arranque y frenado del 20 % del tiempo cada uno. No es la separación de los puntos.
RAMP = 0.2
CURVE = 4000


def _wanted(t):
    if t > 0.5:
        return 1 - _wanted(1 - t)
    q = min(t / RAMP, 1)
    return (RAMP * (q ** 3 - q ** 4 / 2) + max(t - RAMP, 0)) / (1 - RAMP)


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data
    take = json.loads((path.parent / "take.json").read_text(encoding="utf-8"))
    return {k: take[k] for k in ("route", "distance", "height", "speed")} | {"track": data}


def interpolate(x, xs, ys):
    i = min(max(bisect_left(xs, x), 1), len(xs) - 1)
    a, b = xs[i - 1], xs[i]
    return ys[i - 1] + (ys[i] - ys[i - 1]) * min(max((x - a) / (b - a), 0), 1) if b > a else ys[i]


def travelled(take):
    """Instantes, milímetros recorridos por la cámara en cada uno y largo total de la ruta."""
    curve = [p.ROUTES[take["route"]](i / CURVE, take["distance"], take["height"]) for i in range(CURVE + 1)]
    lengths = [0.0]
    for a, b in zip(curve, curve[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    # Con DIRECTION_DEG = 180 la persona está hacia -X de la base y la izquierda de la cámara es -Y.
    angle = math.radians(p.DIRECTION_DEG)
    points, near = [], 0
    for t, joints in take["track"]:
        x, y, z = flange_to_camera_point(kin.forward(joints), p.CAMERA_TCP)[0]
        lens = (x * math.cos(angle) + y * math.sin(angle), -x * math.sin(angle) + y * math.cos(angle), z)
        near = min(range(max(near - 60, 0), min(near + 900, CURVE + 1)), key=lambda i: math.dist(curve[i], lens))
        points.append((t, lengths[near]))
    total = lengths[-1]
    first = max(i for i, (_, s) in enumerate(points) if s < 1)
    last = next(i for i, (_, s) in enumerate(points) if s > total - 1)
    points = points[first:last + 1]
    # Algunas lecturas llegan atrasadas y parecen un tirón: se quitan las que quedan muy por debajo de sus vecinas.
    late = 0.012 * total / (points[-1][0] - points[0][0])
    for _ in range(3):
        points = [b for a, b, c in zip([points[0], *points], points, [*points[1:], points[-1]])
                  if a is b or b is c or b[1] - (a[1] + (c[1] - a[1]) * (b[0] - a[0]) / (c[0] - a[0])) > -late]
    return [t - points[0][0] for t, _ in points], [s for _, s in points], total


def report(take):
    times, done, total = travelled(take)
    a, b = (interpolate(total * share, done, times) for share in (0.3, 0.6))
    cruise = 0.3 * total / (b - a)
    planned = total / cruise / (1 - RAMP)
    rows, t = [], STEP_S / 2
    while t < max(times[-1], planned):
        half = STEP_S / 2
        wanted = total * (_wanted(min((t + half) / planned, 1)) - _wanted((t - half) / planned)) / STEP_S
        real = (interpolate(min(t + half, times[-1]), times, done) - interpolate(min(t - half, times[-1]), times, done)) / STEP_S
        rows.append((t, wanted, real))
        t += STEP_S
    middle = [real for t, _, real in rows if planned * RAMP < t < times[-1] * 0.75]
    peak = max(range(len(rows)), key=lambda i: rows[i][2])
    print(f"\n{take['route']} a {take['speed']:.0f} %: {times[-1]:.1f} s reales, {planned:.1f} s según el plan")
    print(f"  centro {cruise:.0f} mm/s, entre {min(middle):.0f} y {max(middle):.0f} · pico {rows[peak][2]:.0f} mm/s a los {rows[peak][0]:.1f} s"
          f" · del pico a quieto {times[-1] - rows[peak][0]:.1f} s")
    print("  segundo  pedido  real")
    for t, wanted, real in rows:
        print(f"  {t:7.1f} {wanted:7.0f} {real:5.0f}  {'█' * round(real / cruise * 20)}")


if __name__ == "__main__":
    files = [Path(arg) for arg in sys.argv[1:]] or sorted((Path(__file__).resolve().parent / "medidas").glob("*.json"))
    for file in files:
        report(load(file))
