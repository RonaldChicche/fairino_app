#!/usr/bin/env python3
"""Corre los programas del robot en esta computadora, con un robot falso, y los compara con person_routes.py.

  uv run python tools/glambot-routes/test_person_lua.py        # necesita `lua` instalado; no toca el robot
"""
import math
import subprocess
import tempfile
from pathlib import Path

from edge.routes import kinematics as kin
from edge.routes import person_lua
from edge.routes import person_routes as p
from edge.routes.geometry import _add, flange_to_camera_point, rotation_to_fairino_rpy, route_from_spec

GOOD = {1: 2000, 2: 1700, 3: 2, 4: 7, 8: 10}
FAKE = """
local v = {%(vars)s}
for i = 1, 20 do _G["s_var_" .. i] = i end
GetForwardKin = function() if %(validating)s then return nil end return %(fk)s end
SetSysVarValue = function(i, value) v[i] = value end
GetSysVarValue = function(i) return v[i] or 0 end
GetInverseKinHasSolution = function() return 1 end
GetInverseKinRef = function(_, _, ref) return ref end
WaitMs = function() if %(permit)s then v[5] = v[7] end end
local function move(kind, count) return function(...)
  assert(select("#", ...) == count)
  local a = {...}
  print("move", kind, a[7], a[8], a[9], a[10], a[11], a[12], a[13], kind == "J" and a[22] or a[19])
end end
MoveJ, NewSplinePoint = move("J", 29), move("S", 19)
NewSplineStart = function(kind) print("spline", kind) end
NewSplineEnd = function() print("spline", "end") end
dofile("%(file)s")
print("status", v[6], v[4])
"""


def run(folder, name, order=None, tcp=p.CAMERA_TCP, permit=True, validating=False):
    seed = [round(v, 3) for v in p.plan(name)[1]["start"]]
    position, rotation = flange_to_camera_point(kin.forward(seed), tcp)
    code = FAKE % {"vars": ", ".join(f"[{k}] = {v}" for k, v in {**GOOD, **(order or {})}.items()), "permit": str(permit).lower(),
                   "validating": str(validating).lower(), "file": folder / person_lua.program_file(name),
                   "fk": ", ".join(map(str, (*position, *rotation_to_fairino_rpy(rotation))))}
    done = subprocess.run(["lua", "-"], input=code, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    lines = [line.split("\t") for line in done.stdout.splitlines()]
    moves = [(line[1], [float(v) for v in line[2:8]], int(line[8]), int(line[9])) for line in lines if line[0] == "move"]
    status = next(line for line in lines if line[0] == "status")
    return moves, status[1], status[2]


def check_same_path(folder, name):
    for distance in (p.DISTANCE_MM[0], 2000, 2230, p.DISTANCE_MM[1]):
        for height in (p.HEIGHT_MM[0], 1700, p.HEIGHT_MM[1]):
            spec = p.build_spec(name, distance, height)
            wanted = [(*_add(spec["target"], wp.offset), *wp.rpy) for wp in route_from_spec(spec)]
            start, status, _ = run(folder, name, {1: distance, 2: height, 3: 1})
            route, done, order = run(folder, name, {1: distance, 2: height, 3: 2})
            assert (status, done, order) == ("3", "3", "0"), (status, done, order)
            assert [m[0] for m in start + route] == ["J"] + ["S"] * p.POINTS and all(m[2] == p.CAMERA_TOOL for m in start + route)
            assert start[0][1] == route[0][1], "la spline empieza donde ya está el brazo"
            assert start[0][3] == -1 and [m[3] for m in route] == [0] * (p.POINTS - 1) + [1]
            for (_, pose, _, _), want in zip(route, wanted, strict=True):
                assert math.dist(pose[:3], want[:3]) < 0.01, (pose, want)
                assert all(abs((a - b + 180) % 360 - 180) < 0.01 for a, b in zip(pose[3:], want[3:])), (pose, want)


def check_refuses(folder, name):
    assert run(folder, name, {3: 3})[0][-1][3] == -1
    cases = {
        "-4": [{4: 0}, {1: 150}, {1: 2500}, {2: 900}, {3: 0}, {3: 1.5}, {8: 0}, {8: 101}, {3: 3, 4: 0}],
        "-2": [{"permit": False}],
        "-3": [{"tcp": 0.0}, {"tcp": [*p.CAMERA_TCP[:3], 0, 0, 0]}, {"tcp": [-197.89, -30.4, 147.46, -5.78, -33.22, 20.28]}],
    }
    for wanted, orders in cases.items():
        for order in orders:
            options = {k: v for k, v in order.items() if isinstance(k, str)}
            moves, status, _ = run(folder, name, {k: v for k, v in order.items() if isinstance(k, int)}, **options)
            assert (moves, status) == ([], wanted), (order, moves, status)
    assert run(folder, name, validating=True)[0] == []


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for route in p.ROUTES:
            (Path(tmp) / person_lua.program_file(route)).write_text(person_lua.program(route))
            check_same_path(Path(tmp), route)
            check_refuses(Path(tmp), route)
            print(f"OK  {route}")
