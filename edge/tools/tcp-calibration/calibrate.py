"""Página local y temporal para calibrar el TCP de la cámara por puntos (B3).

  cd edge && uv run --with 'opencv-python-headless==4.*' --with scipy python tools/tcp-calibration/calibrate.py --serial 058

Abre http://127.0.0.1:8780. Solo lee la posición del robot: el brazo lo mueve una persona, con la botonera o a mano.
Los puntos quedan en edge/data/tcp/, que Git ignora, y siguen ahí si se cierra la página o el programa.
"""
import argparse
import asyncio
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import solve
from edge.camera.gopro import GoProCamera
from edge.robot.fairino import FairinoRobot
from edge.robot.monitor import Link

DATA = HERE.parents[1] / "data" / "tcp"
DESIGN = HERE.parents[2] / "design"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}
CLIP_S = 0.8
STILL_MM, STILL_DEG = 0.2, 0.05
MODES = ("pattern", "touch")


class Problem(Exception):
    """Algo que la persona puede corregir: se muestra tal cual."""


class App:
    def __init__(self, serial: str, robot_ip: str):
        self._serial, self._robot_ip = serial, robot_ip
        self.robot = self.camera = None
        self.errors = {"robot": None, "camera": None}
        self.points, self.results, self.solving = [], {}, False
        self._busy = asyncio.Lock()
        self._solve_again = False
        if (DATA / "points.json").exists():
            self.points = json.loads((DATA / "points.json").read_text())

    # --- conexiones

    async def connect(self, what: str) -> None:
        async with self._busy:
            try:
                await (self._connect_robot() if what == "robot" else self._connect_camera())
                self.errors[what] = None
            except Exception as exc:
                self.errors[what] = str(exc) or type(exc).__name__
                raise Problem(self.errors[what])

    async def _connect_robot(self) -> None:
        if self.robot:
            raise Problem("Ya hubo una conexión con el robot. Cierra este programa y ábrelo de nuevo: el controlador admite una sola.")
        # Un ping antes: el SDK se queda esperando si no hay nadie, y tantear los puertos ya tumbó el controlador una vez.
        ping = await asyncio.to_thread(subprocess.run, ["ping", "-c", "1", self._robot_ip], capture_output=True, timeout=15)
        if ping.returncode:
            raise Problem(f"El robot no responde en {self._robot_ip}. Revisa el cable y que esta computadora esté en su red.")
        robot = FairinoRobot({}, ip=self._robot_ip)
        await robot.connect()
        self.robot = robot

    async def _connect_camera(self) -> None:
        old, self.camera = self.camera, None
        if old:
            try:
                await old.close()
            except Exception:
                pass
        camera = GoProCamera(self._serial)
        try:
            await asyncio.wait_for(camera.open(), 20)
        except Exception as exc:
            raise Problem(f"No veo la cámara. Enciéndela y revisa el cable. ({str(exc) or type(exc).__name__})")
        self.camera = camera

    # --- puntos

    async def _flange(self) -> list[float]:
        if not self.robot or self.robot.link is not Link.CONNECTED:
            raise Problem("El robot no está conectado.")
        return await self.robot._stable("flange_cur_pos")

    async def add(self, mode: str) -> None:
        if mode not in MODES:
            raise Problem("Modo desconocido.")
        async with self._busy:
            before = await self._flange()
            number = max((p["id"] for p in self.points), default=0) + 1
            point = {"id": number, "mode": mode, "time": time.strftime("%H:%M:%S")}
            if mode == "pattern":
                point |= await self._photo(number)
            after = await self._flange()
            moved, turned = self._distance(before, after)
            if moved > STILL_MM or turned > STILL_DEG:
                raise Problem("El brazo se movió mientras se guardaba el punto. Espera a que quede quieto y repite.")
            self.points.append(point | {"pose": after, "joints": await self.robot._stable("jt_cur_pos")})
            self._store()
        self._solve_soon()

    @staticmethod
    def _distance(a, b) -> tuple[float, float]:
        m = np.linalg.inv(solve.pose_to_matrix(a)) @ solve.pose_to_matrix(b)
        return float(np.linalg.norm(m[:3, 3])), float(np.degrees(np.arccos(np.clip((np.trace(m[:3, :3]) - 1) / 2, -1, 1))))

    async def _photo(self, number: int) -> dict:
        """Un cuadro del mismo video que usa una toma: así la calibración vale para lo que se graba."""
        if not self.camera:
            raise Problem("La cámara no está conectada.")
        DATA.mkdir(parents=True, exist_ok=True)
        clip, frame = DATA / "clip.mp4", DATA / f"{number}.png"
        try:
            await self.camera.prepare()
            await self.camera.start_recording()
            deadline = time.monotonic() + 5
            while not await self.camera.is_recording():
                if time.monotonic() > deadline:
                    raise Problem("La cámara no confirmó que estuviera grabando.")
                await asyncio.sleep(0.05)
            await asyncio.sleep(CLIP_S)
            await self.camera.stop_recording()
            await self.camera.download(await self.camera.last_clip(), clip)
        except Problem:
            raise
        except Exception as exc:
            raise Problem(f"La cámara falló. Conéctala de nuevo. ({str(exc) or type(exc).__name__})")
        # Sin autogiro: el resultado se refiere al sensor, no a cómo la cámara decide enderezar el video.
        await asyncio.to_thread(subprocess.run, ["ffmpeg", "-v", "error", "-y", "-noautorotate", "-ss", "0.3", "-i", str(clip),
                                                 "-frames:v", "1", str(frame)], check=True)
        clip.unlink()
        return await asyncio.to_thread(self._detect, frame)

    @staticmethod
    def _detect(frame: Path) -> dict:
        image = cv2.imread(str(frame))
        height, width = image.shape[:2]
        try:
            corners, ids = solve.detect(image)
        except solve.NotEnough as exc:
            cv2.imwrite(str(DATA / "last.jpg"), cv2.resize(image, (1280, 1280 * height // width)))
            frame.unlink()
            raise Problem(f"No sirve esta foto: {exc}.")
        for x, y in corners:
            cv2.circle(image, (int(x), int(y)), 16, (0, 217, 170), 6)
        cv2.imwrite(str(DATA / "last.jpg"), cv2.resize(image, (1280, 1280 * height // width)))
        return {"corners": corners.tolist(), "ids": ids.tolist(), "size": [width, height]}

    async def delete(self, number: int) -> None:
        self.points = [p for p in self.points if p["id"] != number]
        self._store()
        self._solve_soon()

    async def restart(self) -> None:
        """No borra: aparta lo anterior con su fecha."""
        async with self._busy:
            if DATA.exists():
                DATA.rename(DATA.with_name(f"tcp-{time.strftime('%Y%m%d-%H%M%S')}"))
            self.points, self.results = [], {}

    def _store(self) -> None:
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = DATA / "points.tmp"
        tmp.write_text(json.dumps(self.points))
        tmp.replace(DATA / "points.json")

    # --- cálculo

    def _solve_soon(self) -> None:
        self._solve_again = True
        if not self.solving:
            self.solving = True
            self._solver = asyncio.create_task(self._solve())

    async def _solve(self) -> None:
        try:
            while self._solve_again:
                self._solve_again = False
                self.results = await asyncio.to_thread(self._results, list(self.points))
                if any("tcp" in r for r in self.results.values()):
                    (DATA / "result.json").write_text(json.dumps(self.results, indent=1, ensure_ascii=False))
        finally:
            self.solving = False

    @staticmethod
    def _results(points: list[dict]) -> dict:
        out = {}
        for mode in MODES:
            mine = [p for p in points if p["mode"] == mode]
            if not mine:
                continue
            try:
                result = solve.solve_pattern(mine, mine[0]["size"]) if mode == "pattern" else solve.solve_touch(mine)
                out[mode] = result | {"points": len(mine), "point_errors": dict(zip((p["id"] for p in mine), result["point_errors"]))}
            except solve.NotEnough as exc:
                out[mode] = {"missing": str(exc), "points": len(mine)}
            except (cv2.error, np.linalg.LinAlgError, ValueError):
                out[mode] = {"missing": "estos puntos no alcanzan para un cálculo estable: agrega más, con inclinaciones distintas", "points": len(mine)}
        return out

    async def state(self) -> dict:
        pose = None
        if self.robot and self.robot.link is Link.CONNECTED:
            pose = list(self.robot._sdk.robot_state_pkg.flange_cur_pos)
        last = DATA / "last.jpg"
        return {"robot": {"connected": pose is not None, "pose": pose, "error": self.errors["robot"]},
                "camera": {"connected": self.camera is not None, "error": self.errors["camera"]},
                "points": [{k: p[k] for k in ("id", "mode", "time", "pose")} for p in self.points],
                "results": self.results, "solving": self.solving, "busy": self._busy.locked(),
                "photo": last.stat().st_mtime if last.exists() else None}

    async def close(self) -> None:
        for thing in (self.camera, self.robot):
            if thing:
                try:
                    await thing.close()
                except Exception:
                    pass


def make_handler(app: App, loop: asyncio.AbstractEventLoop, pattern: bytes):
    actions = {"/api/connect": lambda b: app.connect(b["what"]), "/api/point": lambda b: app.add(b["mode"]),
               "/api/delete": lambda b: app.delete(int(b["id"])), "/api/restart": lambda b: app.restart()}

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
            if path == "/pattern.png":
                return self._send(pattern, "image/png")
            pages = {"/": HERE / "index.html", "/pattern": HERE / "pattern.html", "/last.jpg": DATA / "last.jpg"}
            file = pages.get(path) or (DESIGN / path.removeprefix("/design/")).resolve()
            if not (path in pages or file.is_relative_to(DESIGN)) or not file.is_file():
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
    app = App(args.serial, args.robot_ip)
    if app.points:
        app._solve_soon()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(app, asyncio.get_running_loop(), solve.pattern_png()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Abre http://127.0.0.1:{args.port} · Ctrl+C para cerrar")
    try:
        await asyncio.Event().wait()
    finally:
        server.shutdown()
        await app.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True, help="últimos 3 dígitos del serial de la GoPro")
    parser.add_argument("--robot-ip", default="192.168.58.2")
    parser.add_argument("--port", type=int, default=8780)
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
