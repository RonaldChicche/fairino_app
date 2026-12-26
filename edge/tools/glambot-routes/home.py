#!/usr/bin/env python3
"""Revisa la postura actual del brazo como posición de reposo y, si sirve, la guarda en home.json.

Mueve el brazo a mano hasta donde lo quieras, con la botonera o el panel, y corre:

  cd edge && uv run python tools/glambot-routes/home.py            # solo revisa
  cd edge && uv run python tools/glambot-routes/home.py --save     # revisa y guarda

Solo lee el robot. Desde el reposo, la ida y la vuelta de cada ruta deben girar poco, sin bajar a la mesa ni acercarse
a un límite. El controlador admite una sola conexión: cierra antes cualquier otro programa que lo use.
"""
import argparse
import asyncio
import json
import os

import kinematics as kin
from motion import travel
from person_routes import HOME_FILE, MIN_JOINT_MARGIN_DEG, ROUTES_DIR, plan, route_end

MAX_TURN_DEG = 90
MIN_HEIGHT_MM = 150
IN_USE = ("persona-esquina-arco", "persona-arco")


def problems(home, spec):
    """(giro máximo, motivos por los que este reposo no sirve para la ruta)."""
    legs = [travel(home, spec["seed_joints"]), travel(route_end(spec), home)]
    turn = max(abs(a - b) for leg in legs for a, b in zip(leg[0], leg[-1]))
    height = min(p[2] for leg in legs for joints in leg for p in kin.link_points(joints)[2:])
    margin = min(min(v - lo, hi - v) for leg in legs for joints in leg for v, (lo, hi) in zip(joints, kin.JOINT_LIMITS_DEG))
    found = []
    if turn > MAX_TURN_DEG:
        found.append(f"una articulación gira {turn:.0f}°, el máximo es {MAX_TURN_DEG}°")
    if height < MIN_HEIGHT_MM:
        found.append(f"el brazo pasa a {height:.0f} mm de la mesa")
    if margin < MIN_JOINT_MARGIN_DEG:
        found.append(f"una articulación queda a {margin:.0f}° de su límite")
    return turn, found


async def read_joints():
    from edge.robot.fairino import FairinoRobot
    robot = FairinoRobot({})
    await robot.connect()
    try:
        return [round(v, 2) for v in await robot._stable("jt_cur_pos")]
    finally:
        await robot.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    home = asyncio.run(read_joints())
    print("Postura actual:", home)
    good = True
    specs = {}
    for name in IN_USE:
        spec = json.loads((ROUTES_DIR / f"{name}.json").read_text(encoding="utf-8"))
        plan(spec, home)
        specs[name] = spec
        turn, found = problems(home, spec)
        good = good and not found
        print(f"{name}: giro máximo {turn:.0f}° · " + ("sirve" if not found else "NO SIRVE: " + "; ".join(found)))
    if args.save and good:
        HOME_FILE.write_text(json.dumps({"joints": home}) + "\n", encoding="utf-8")
        for name, spec in specs.items():
            (ROUTES_DIR / f"{name}.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Guardada como reposo. Las rutas en uso ya salen de ahí.")
    elif args.save:
        print("No se guardó.")
    return 0 if good else 1


if __name__ == "__main__":
    code = main()
    print(end="", flush=True)
    os._exit(code)
