#!/usr/bin/env python3
"""Escribe las rutas de person_routes.py como programas del robot: uv run python -m edge.routes.person_lua CARPETA

Un programa por ruta, con tres modos. Variables de sistema:
  PC → robot: 1 distancia de la persona (mm) · 2 su altura (mm) · 3 modo (1 ir al inicio, 2 grabar, 3 ir al reposo)
              4 ID de la orden · 5 permiso para salir: el PC escribe el ID cuando la cámara confirma que graba
              8 velocidad de la ruta (%)
  robot → PC: 6 estado (0 leyendo, 1 esperando permiso, 2 moviendo, 3 terminado, -1 no alcanza, -2 sin permiso a tiempo,
              -3 la herramienta activa no es la de la ruta, -4 orden incompleta o fuera de rango) · 7 ID aceptado

Las variables guardan el valor anterior incluso apagando el robot. Por eso el programa borra el ID y el permiso al
leerlos: una orden sirve una sola vez, y darle play desde el panel no mueve nada (D16).
La lente se calcula aquí igual que en person_routes.py; test_person_lua.py comprueba que coincidan.
Los viajes van con blend -1, que espera a que el brazo llegue. Así el programa sigue vivo mientras el brazo se mueve y
la parada tiene qué cortar.
La ruta es una sola spline que pasa por los puntos. Con un MoveL por tramo, el siguiente arrancaba antes de terminar el
anterior y las dos velocidades se sumaban: el brazo iba al doble en cada unión.
Los programas salen sin comentarios a propósito.
"""
import sys
from pathlib import Path

from edge.routes import kinematics as kin
from edge.routes import person_routes as p
from edge.routes.geometry import flange_to_camera_point, rotation_to_fairino_rpy

STATUS = {-1: "el brazo no alcanza un punto de la ruta", -2: "la cámara no confirmó a tiempo que graba",
          -3: "la herramienta activa del robot no es la de la cámara", -4: "la orden llegó incompleta o fuera de rango"}
SPEED_MAX = 100
# Velocidad real, con el límite general del robot al 100 %: unos 14°/s y la cámara por debajo de 250 mm/s (D60 pide despacio).
TRAVEL_SPEED = 8
ACC = 20
# Tiempo medio por tramo de la spline, el del manual. A 30 % mandó la velocidad, no este valor; falta ver si pone un mínimo.
SPLINE_MS = 2000
PERMIT_TIMEOUT_S = 15

LENS = {
    "persona-esquina-arco": """  local down = ease(t / 0.55)
  local lateral = 450 - 970 * ease((t - 0.12) / 0.88)
  local near = DISTANCE - math.sqrt(radius * radius - lateral * lateral)
  return ahead - 130 + (near - ahead + 130) * down, lateral, high + (low - high) * down""",
    "persona-arco": """  local angle = math.asin(500 / radius) * (2 * t - 1)
  return DISTANCE - radius * math.cos(angle), radius * math.sin(angle), low + 240 * t""",
}

TEMPLATE = """local TOOL = @tool@
local SEED = {@seed@}
local HOME = {@home@}
local EXPECTED = {@expected@}

local x, y, z, rx, ry, rz = GetForwardKin(@seed@)
if rz == nil then
  return
end

SetSysVarValue(s_var_6, 0)
SetSysVarValue(s_var_5, 0)
local DISTANCE = GetSysVarValue(s_var_1)
local HEIGHT = GetSysVarValue(s_var_2)
local MODE = GetSysVarValue(s_var_3)
local ORDER = GetSysVarValue(s_var_4)
local SPEED = GetSysVarValue(s_var_8)
SetSysVarValue(s_var_4, 0)
SetSysVarValue(s_var_7, ORDER)

local actual = {x, y, z, rx, ry, rz}
for i = 1, 6 do
  local gap = math.abs(actual[i] - EXPECTED[i])
  if i > 3 then
    gap = math.min(gap, math.abs(gap - 360))
  end
  if gap > 1 then
    SetSysVarValue(s_var_6, -3)
    return
  end
end

local known = MODE == 1 or MODE == 2 or MODE == 3
if ORDER < 1 or not known or DISTANCE < @dmin@ or DISTANCE > @dmax@ or HEIGHT < @hmin@ or HEIGHT > @hmax@ or SPEED < 1 or SPEED > @speedmax@ then
  SetSysVarValue(s_var_6, -4)
  return
end

if MODE == 3 then
  local hx, hy, hz, hrx, hry, hrz = GetForwardKin(@home@)
  SetSysVarValue(s_var_6, 2)
  MoveJ(HOME[1], HOME[2], HOME[3], HOME[4], HOME[5], HOME[6], hx, hy, hz, hrx, hry, hrz, TOOL, 0, @travel@, @acc@, 100, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0, 0, 0)
  SetSysVarValue(s_var_6, 3)
  return
end

local aim = @head@ * HEIGHT + @aimoffset@ - @mount@
local ahead = math.min(DISTANCE - @lens@, @ahead@)
local radius = DISTANCE - ahead
local low = math.max(aim, @zmin@)
local high = math.min(low + 600, @zmax@)
local atan2 = math.atan2 or math.atan

local function ease(t)
  t = math.max(0, math.min(1, t))
  return t * t * (3 - 2 * t)
end

local function lens(t)
@lensbody@
end

local segments = {@segments@}
local whole = 0
for i = 1, #segments do
  whole = whole + segments[i]
end

local curve = {}
local lengths = {0}
for i = 0, @steps@ do
  local a, b, c = lens(i / @steps@)
  curve[i + 1] = {a, b, c}
  if i > 0 then
    local q = curve[i]
    lengths[i + 1] = lengths[i] + math.sqrt((a - q[1]) * (a - q[1]) + (b - q[2]) * (b - q[2]) + (c - q[3]) * (c - q[3]))
  end
end

local poses = {}
local joints = {}
local ref = SEED
local j = 2
local total = lengths[@steps@ + 1]
local done = 0
for n = 1, @points@ do
  if n > 1 then
    done = done + segments[n - 1]
  end
  local wanted = total * (done / whole)
  while j <= @steps@ and lengths[j] < wanted do
    j = j + 1
  end
  local part = (wanted - lengths[j - 1]) / (lengths[j] - lengths[j - 1])
  local before = curve[j - 1]
  local after = curve[j]
  local q = {}
  for i = 1, 3 do
    q[i] = before[i] + (after[i] - before[i]) * part
  end
  local dx = DISTANCE - q[1]
  local dy = -q[2]
  local dz = aim - q[3]
  local size = math.sqrt(dx * dx + dy * dy + dz * dz)
  local vx = dx * @fx@ + dy * @sx@
  local vy = dx * @fy@ + dy * @sy@
  local down = math.deg(math.asin(-dz / size))
  local pose = {q[1] * @fx@ + q[2] * @sx@, q[1] * @fy@ + q[2] * @sy@, q[3], -90 - down, 0, math.deg(atan2(-vx, vy))}
  if GetInverseKinHasSolution(0, pose, ref) ~= 1 then
    SetSysVarValue(s_var_6, -1)
    return
  end
  local solution = GetInverseKinRef(0, pose, ref)
  if n > 1 then
    for i = 1, 6 do
      if math.abs(solution[i] - ref[i]) > 30 then
        SetSysVarValue(s_var_6, -1)
        return
      end
    end
  end
  poses[n] = pose
  joints[n] = solution
  ref = solution
end

if MODE == 1 then
  local a = joints[1]
  local p = poses[1]
  SetSysVarValue(s_var_6, 2)
  MoveJ(a[1], a[2], a[3], a[4], a[5], a[6], p[1], p[2], p[3], p[4], p[5], p[6], TOOL, 0, @travel@, @acc@, 100, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0, 0, 0)
  SetSysVarValue(s_var_6, 3)
  return
end

SetSysVarValue(s_var_6, 1)
local ready = false
for i = 1, @ticks@ do
  if GetSysVarValue(s_var_5) == ORDER then
    ready = true
    break
  end
  WaitMs(10)
end
if not ready then
  SetSysVarValue(s_var_6, -2)
  return
end

SetSysVarValue(s_var_6, 2)
NewSplineStart(1, @splinems@)
for n = 1, @points@ do
  local a = joints[n]
  local p = poses[n]
  local last = 0
  if n == @points@ then
    last = 1
  end
  NewSplinePoint(a[1], a[2], a[3], a[4], a[5], a[6], p[1], p[2], p[3], p[4], p[5], p[6], TOOL, 0, SPEED, @acc@, 100, 0, last)
end
NewSplineEnd()
SetSysVarValue(s_var_6, 3)
"""


STOP_TEST_DEG = 20
STOP_TEST_SPEED = 5
STOP_TEST = """local x, y, z, rx, ry, rz = GetForwardKin(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
if rz == nil then
  return
end

SetSysVarValue(s_var_6, 0)
local TURN = GetSysVarValue(s_var_3)
local ORDER = GetSysVarValue(s_var_4)
SetSysVarValue(s_var_4, 0)
SetSysVarValue(s_var_7, ORDER)
if ORDER < 1 or math.abs(TURN) ~= @turn@ then
  SetSysVarValue(s_var_6, -4)
  return
end
local a = GetSysVarValue(s_var_9)
local b = GetSysVarValue(s_var_10)
local c = GetSysVarValue(s_var_11)
local d = GetSysVarValue(s_var_12)
local e = GetSysVarValue(s_var_13)
local f = GetSysVarValue(s_var_14) + TURN
x, y, z, rx, ry, rz = GetForwardKin(a, b, c, d, e, f)
SetSysVarValue(s_var_6, 2)
MoveJ(a, b, c, d, e, f, x, y, z, rx, ry, rz, @tool@, 0, @speed@, @acc@, 100, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0, 0, 0)
SetSysVarValue(s_var_6, 3)
"""


def stop_test_program():
    """Gira solo la muñeca (J6), despacio, para probar Detener. Las variables 9 a 14 son la postura actual."""
    lua = STOP_TEST
    for key, value in {"turn": STOP_TEST_DEG, "tool": p.CAMERA_TOOL, "speed": STOP_TEST_SPEED, "acc": ACC}.items():
        lua = lua.replace(f"@{key}@", str(value))
    return lua


def program(name):
    seed = [round(v, 3) for v in p.plan(name)[1]["start"]]
    position, rotation = flange_to_camera_point(kin.forward(seed), p.CAMERA_TCP)
    angle = p.math.radians(p.DIRECTION_DEG)
    listed = lambda values: ", ".join(f"{v + 0.0:.3f}" for v in values)
    forward = [round(v, 9) + 0.0 for v in (p.math.cos(angle), p.math.sin(angle))]
    values = {
        "tool": p.CAMERA_TOOL, "seed": listed(seed), "home": listed(p.read_home()),
        "expected": listed((*position, *rotation_to_fairino_rpy(rotation))),
        "dmin": p.DISTANCE_MM[0], "dmax": p.DISTANCE_MM[1], "hmin": p.HEIGHT_MM[0], "hmax": p.HEIGHT_MM[1],
        "speedmax": SPEED_MAX, "travel": TRAVEL_SPEED, "acc": ACC, "splinems": SPLINE_MS, "ticks": PERMIT_TIMEOUT_S * 100,
        "head": p.HEAD_FRAC, "aimoffset": f"({p.AIM_Z_OFFSET})", "mount": p.MOUNT_Z, "lens": p.LENS_DISTANCE_MM, "ahead": p.MAX_AHEAD_MM,
        "zmin": p.LENS_Z_MM[0], "zmax": p.LENS_Z_MM[1], "steps": p.CURVE_STEPS, "points": p.POINTS, "segments": ", ".join(map(str, p.SEGMENTS)),
        "fx": f"({forward[0]})", "fy": f"({forward[1]})", "sx": f"({-forward[1] + 0.0})", "sy": f"({forward[0]})",
        "lensbody": LENS[name],
    }
    lua = TEMPLATE
    for key, value in values.items():
        lua = lua.replace(f"@{key}@", str(value))
    if "@" in lua or "--" in lua:
        raise ValueError("el programa quedó con marcas sin reemplazar o con comentarios")
    return lua


def program_file(name):
    return name.replace("-", "_") + ".lua"


if __name__ == "__main__":
    for route in p.ROUTES:
        path = Path(sys.argv[1]) / program_file(route)
        path.write_text(program(route), encoding="utf-8")
        print(path)
