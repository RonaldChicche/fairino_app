"""Página local y temporal para calibrar el TCP de la cámara con una punta fija (B3).

  cd edge && uv run --with scipy python tools/tcp-calibration/calibrate.py

Abre http://127.0.0.1:8780. Solo lee la posición del robot: el brazo lo mueve una persona, con la botonera o a mano.
Los puntos quedan en edge/data/tcp/, que Git ignora, y siguen ahí si se cierra la página o el programa.
"""
import argparse
import asyncio
import json
import math
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import solve
from edge.robot.fairino import FairinoRobot
from edge.robot.monitor import Link

DATA = HERE.parents[1] / "data" / "tcp"
DESIGN = HERE.parents[2] / "design"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
STILL_S, STILL_MM, STILL_DEG = 0.4, 0.2, 0.05
KINDS = ("touch", "center", "edge")
MAX_GAP_MM = 50


class Problem(Exception):
    """Algo que la persona puede corregir: se muestra tal cual."""


class App:
    def __init__(self, robot_ip: str):
        self._robot_ip = robot_ip
        self.robot = self.robot_error = None
        self._busy = asyncio.Lock()
        saved = DATA / "points.json"
        data = json.loads(saved.read_text()) if saved.exists() else {}
        self.points, self.gap = data.get("points", []), data.get("gap_mm", 5.0)

    async def connect(self) -> None:
        async with self._busy:
            try:
                await self._connect()
                self.robot_error = None
            except Exception as exc:
                self.robot_error = str(exc) or type(exc).__name__
                raise Problem(self.robot_error)

    async def _connect(self) -> None:
        if self.robot:
            raise Problem("Ya hubo una conexión con el robot. Cierra este programa y ábrelo de nuevo: el controlador admite una sola.")
        # Un ping antes: el SDK se queda esperando si no hay nadie, y tantear los puertos ya tumbó el controlador una vez.
        ping = await asyncio.to_thread(subprocess.run, ["ping", "-c", "1", self._robot_ip], capture_output=True, timeout=15)
        if ping.returncode:
            raise Problem(f"El robot no responde en {self._robot_ip}. Revisa el cable y que esta computadora esté en su red.")
        robot = FairinoRobot({}, ip=self._robot_ip)
        await robot.connect()
        self.robot = robot

    async def _flange(self) -> list[float]:
        if not self.robot or self.robot.link is not Link.CONNECTED:
            raise Problem("El robot no está conectado.")
        return await self.robot._stable("flange_cur_pos")

    async def add(self, kind: str) -> None:
        if kind not in KINDS:
            raise Problem("Tipo de punto desconocido.")
        async with self._busy:
            before = await self._flange()
            await asyncio.sleep(STILL_S)
            after = await self._flange()
            m = np.linalg.inv(solve.pose_to_matrix(before)) @ solve.pose_to_matrix(after)
            turned = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(m[:3, :3]) - 1) / 2))))
            if np.linalg.norm(m[:3, 3]) > STILL_MM or turned > STILL_DEG:
                raise Problem("El brazo todavía se mueve. Espera a que quede quieto y guarda otra vez.")
            self.points.append({"id": max((p["id"] for p in self.points), default=0) + 1, "kind": kind,
                                "time": time.strftime("%H:%M:%S"), "pose": after, "joints": await self.robot._stable("jt_cur_pos")})
            self._store()

    async def delete(self, number: int) -> None:
        self.points = [p for p in self.points if p["id"] != number]
        self._store()

    async def set_gap(self, gap: float) -> None:
        if not 0 <= gap <= MAX_GAP_MM:
            raise Problem(f"La separación va de 0 a {MAX_GAP_MM} mm.")
        self.gap = gap
        self._store()

    async def restart(self) -> None:
        """No borra: aparta lo anterior con su fecha."""
        async with self._busy:
            if DATA.exists():
                DATA.rename(DATA.with_name(f"tcp-{time.strftime('%Y%m%d-%H%M%S')}"))
            self.points = []

    def result(self) -> dict:
        poses = {kind: [p["pose"] for p in self.points if p["kind"] == kind] for kind in KINDS}
        try:
            out = solve.solve(poses["touch"], poses["center"], poses["edge"], self.gap)
        except solve.NotEnough as exc:
            return {"missing": str(exc)}
        out["point_errors"] = dict(zip((p["id"] for p in self.points if p["kind"] == "touch"), out["point_errors"]))
        return out

    def _store(self) -> None:
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = DATA / "points.tmp"
        tmp.write_text(json.dumps({"gap_mm": self.gap, "points": self.points, "result": self.result()}, indent=1, ensure_ascii=False))
        tmp.replace(DATA / "points.json")

    async def state(self) -> dict:
        connected = bool(self.robot) and self.robot.link is Link.CONNECTED
        tool = None
        if connected:
            pkg = self.robot._sdk.robot_state_pkg
            tool = {"number": pkg.tool, "tcp": [round(v, 1) for v in pkg.toolCoord], "load_kg": round(pkg.load, 2),
                    "workpiece": pkg.user}
        return {"robot": {"connected": connected, "error": self.robot_error, "tool": tool}, "gap": self.gap,
                "points": [{k: p[k] for k in ("id", "kind", "pose")} for p in self.points], "result": self.result()}


def make_handler(app: App, loop: asyncio.AbstractEventLoop):
    actions = {"/api/connect": lambda b: app.connect(), "/api/point": lambda b: app.add(b["kind"]),
               "/api/delete": lambda b: app.delete(int(b["id"])), "/api/gap": lambda b: app.set_gap(float(b["gap"])),
               "/api/restart": lambda b: app.restart()}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, body: bytes, kind: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload, status: int = 200) -> None:
            self._send(json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

        def _run(self, work):
            return asyncio.run_coroutine_threadsafe(work, loop).result()

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/api/state":
                return self._json(self._run(app.state()))
            file = HERE / "index.html" if path == "/" else (DESIGN / path.removeprefix("/design/")).resolve()
            if not (path == "/" or file.is_relative_to(DESIGN)) or not file.is_file():
                return self._json({"error": "no existe"}, 404)
            self._send(file.read_bytes(), TYPES.get(file.suffix, "application/octet-stream"))

        def do_POST(self):
            # Pedir JSON impide que otra página abierta en el navegador mande órdenes aquí.
            if self.path not in actions or self.headers.get("Content-Type") != "application/json":
                return self._json({"error": "no existe"}, 404)
            try:
                self._run(actions[self.path](json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self._json({"ok": True})
            except Problem as exc:
                self._json({"error": str(exc)}, 409)
            except Exception as exc:
                self._json({"error": f"Error inesperado: {exc!r}"}, 500)

    return Handler


async def main(args) -> None:
    app = App(args.robot_ip)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(app, asyncio.get_running_loop()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Abre http://127.0.0.1:{args.port} · Ctrl+C para cerrar")
    try:
        await asyncio.Event().wait()
    finally:
        server.shutdown()
        if app.robot:
            await app.robot.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--robot-ip", default="192.168.58.2")
    parser.add_argument("--port", type=int, default=8780)
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
