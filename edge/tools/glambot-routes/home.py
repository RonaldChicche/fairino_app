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

from edge.routes.person_routes import HOME_FILE, ROUTES, plan, turn
from edge.routes.travel import travel_problem

MAX_TURN_DEG = 90


def problems(home, info):
    """(giro máximo, motivos por los que este reposo no sirve para la ruta)."""
    legs = [(home, info["start"]), (info["end"], home)]
    most = max(turn(*leg) for leg in legs)
    found = [text for text in (travel_problem(*leg) for leg in legs) if text]
    if most > MAX_TURN_DEG:
        found.append(f"una articulación gira {most:.0f}°, el máximo es {MAX_TURN_DEG}°")
    return most, found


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
    for name in ROUTES:
        most, found = problems(home, plan(name, home=home)[1])
        good = good and not found
        print(f"{name}: giro máximo {most:.0f}° · " + ("sirve" if not found else "NO SIRVE: " + "; ".join(found)))
    if args.save and good:
        HOME_FILE.write_text(json.dumps({"joints": home}) + "\n", encoding="utf-8")
        print("Guardada como reposo. Falta volver a subir las rutas al robot: lo hace la página de prueba al abrirse.")
    elif args.save:
        print("No se guardó.")
    return 0 if good else 1


if __name__ == "__main__":
    code = main()
    print(end="", flush=True)
    os._exit(code)
