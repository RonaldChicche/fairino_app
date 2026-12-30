"""Página local para probar las rutas con el robot y la cámara reales.

  cd edge && uv run python tools/route-test/server.py --serial 058

Abre http://127.0.0.1:8790. El brazo solo se mueve cuando una persona toca un botón, con el paro de emergencia físico en
la mano y nadie al alcance. El controlador admite una sola conexión: cierra antes cualquier otro programa que lo use.
Los videos quedan en edge/data/route-test/, que Git ignora.
"""
import argparse
import asyncio
import json
import re
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from preview import make_preview
from stage import DATA, Problem, Stage, primitives, programs

from edge.camera.gopro import GoProCamera
from edge.robot.fairino import FairinoRobot
from edge.robot.monitor import Link
from edge.routes import person_routes

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[2] / "design"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
VIDEO = re.compile(r"/video/([0-9a-f-]{36})\.mp4")
NAMES = {"persona-esquina-arco": "Esquina y arco", "persona-arco": "Arco"}


class App:
    def __init__(self, stage: Stage, robot, port: int):
        self.stage, self.robot, self.port = stage, robot, port
        self.robot_error = "Conectando con el robot…"
        self.task: asyncio.Task | None = None

    async def connect(self, ip: str, files) -> None:
        try:
            # Un ping antes: el SDK se queda esperando si no hay nadie.
            ping = await asyncio.to_thread(subprocess.run, ["ping", "-c", "1", ip], capture_output=True, timeout=15)
            if ping.returncode:
                raise RuntimeError(f"no responde en {ip}. Revisa el cable de red")
            await self.robot.connect()
            # Al 100 % para que la velocidad de la página sea la real. En automático, el modo en que corren las rutas.
            await self.robot.set_mode(True)
            try:
                await self.robot.set_global_speed(100)
            finally:
                await self.robot.set_mode(False)
            present = await self.robot.list_programs()
            for name, lua in files.values():
                if name not in present:
                    await self.robot.upload_program(name, lua)
            current = {name for name, _ in files.values()}
            stems = {name.rsplit("_", 1)[0] for name in current}
            for name in present:
                if name.rsplit("_", 1)[0] in stems and name not in current:
                    await self.robot.delete_program(name)
            self.robot_error = ""
        except Exception as exc:
            self.robot_error = f"El robot {exc}." if isinstance(exc, RuntimeError) else str(exc) or type(exc).__name__

    async def watch(self) -> None:
        while True:
            try:
                await self.stage.refresh()
            except Exception as exc:
                print("lectura:", type(exc).__name__, exc)
            await asyncio.sleep(0.3 if self.stage.phase != "idle" else 1)

    async def state(self, query: dict) -> dict:
        stage = self.stage
        try:
            place, problem = stage.where(query["route"], query["distance"], query["height"]), None
        except Problem as exc:
            place, problem = "unknown", str(exc)
        connected = self.robot.link is Link.CONNECTED and not self.robot_error
        camera = stage.camera_problem()
        idle = stage.phase == "idle" and connected and stage.stop_works
        status = stage.camera_status
        return {
            "phase": stage.phase, "stopping": stage.stopping and stage.phase != "idle", "runaway": stage.still_moving, "count": stage.count, "place": place, "message": stage.message, "error": stage.error or problem,
            "robot": self.robot_error or ("" if connected else "Se perdió la conexión con el robot. Si el brazo se está moviendo, usa el paro de emergencia."),
            "camera": camera, "battery": status and status.battery_pct, "free": status and round(status.free_gb),
            "stop_works": stage.stop_works, "saving": stage.saving,
            "can": {"test": stage.phase == "idle" and connected, "start": idle and not camera and not problem and place != "start", "go": idle and not camera and place == "start" and not stage.saving,
                    "home": idle and place != "home", "stop": stage.phase != "idle"},
            "takes": [{k: t.get(k) for k in ("id", "route", "distance", "height", "speed", "seconds", "mm", "delay", "raw_mb", "faster", "slow", "video")} for t in stage.takes],
        }

    def launch(self, action: str, body: dict) -> None:
        if action == "stop":
            asyncio.ensure_future(self._guard(self.stage.stop()))
            return
        if self.task and not self.task.done():
            raise Problem("Espera a que termine lo que está haciendo el brazo.")
        where = (str(body.get("route")), float(body.get("distance", 0)), float(body.get("height", 0)))
        work = {"test": self.stage.test_stop, "start": lambda: self.stage.to_start(*where), "home": self.stage.to_home,
                "go": lambda: self.stage.go(*where, float(body.get("speed", 0)), str(body.get("video")))}[action]
        self.task = asyncio.ensure_future(self._guard(work()))

    async def _guard(self, work) -> None:
        try:
            await work
        except Exception as exc:
            self.stage.error = str(exc) if isinstance(exc, Problem) else f"Algo falló: {exc or type(exc).__name__}"
            self.stage.message = ""


def make_handler(app: App, loop: asyncio.AbstractEventLoop):
    hosts = {f"127.0.0.1:{app.port}", f"localhost:{app.port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, body: bytes, kind: str, status: int = 200, headers: dict | None = None) -> None:
            self.send_response(status)
            for key, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store", **(headers or {})}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload, status: int = 200) -> None:
            self._send(json.dumps(payload).encode(), "application/json", status)

        def _run(self, coroutine):
            return asyncio.run_coroutine_threadsafe(coroutine, loop).result(timeout=20)

        def _video(self, take: str) -> None:
            file = DATA / take / "final.mp4"
            if not file.is_file():
                return self._send(b"", "text/plain", 404)
            size, wanted = file.stat().st_size, re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
            first = int(wanted[1]) if wanted else 0
            last = min(int(wanted[2]), size - 1) if wanted and wanted[2] else size - 1
            if first > last:
                return self._send(b"", "text/plain", 416)
            with file.open("rb") as f:
                f.seek(first)
                body = f.read(last - first + 1)
            self._send(body, "video/mp4", 206 if wanted else 200,
                       {"Accept-Ranges": "bytes", **({"Content-Range": f"bytes {first}-{last}/{size}"} if wanted else {})})

        def do_GET(self):
            if self.headers.get("Host") not in hosts:
                return self._send(b"", "text/plain", 403)
            path, _, raw = self.path.partition("?")
            if path == "/api/state":
                pairs = dict(p.split("=", 1) for p in raw.split("&") if "=" in p)
                try:
                    query = {"route": pairs["route"], "distance": float(pairs["distance"]), "height": float(pairs["height"])}
                    return self._json(self._run(app.state(query)))
                except (KeyError, ValueError):
                    return self._json({"error": "faltan datos"}, 400)
            if path == "/api/options":
                return self._json({"routes": NAMES, "distance": person_routes.DISTANCE_MM, "height": person_routes.HEIGHT_MM, "nominal": person_routes.NOMINAL})
            if found := VIDEO.fullmatch(path):
                return self._video(found[1])
            file = HERE / "index.html" if path == "/" else (DESIGN / path.removeprefix("/design/")).resolve()
            if not (path == "/" or file.is_relative_to(DESIGN)) or not file.is_file():
                return self._send(b"", "text/plain", 404)
            self._send(file.read_bytes(), TYPES.get(file.suffix, "application/octet-stream"))

        def do_POST(self):
            # Solo esta página: otro sitio abierto en el navegador no debe poder mover el brazo.
            own = self.headers.get("Host") in hosts and self.headers.get("Origin", "").removeprefix("http://") in hosts
            action = self.path.removeprefix("/api/")
            if not own or self.headers.get("Content-Type") != "application/json" or action not in ("test", "start", "go", "home", "stop"):
                return self._send(b"", "text/plain", 403)
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

            async def launch():
                app.launch(action, body)
            try:
                self._run(launch())
                self._json({})
            except (Problem, TypeError, ValueError) as exc:
                self._json({"error": str(exc)}, 409)

    return Handler


async def main(args, robot=None, camera=None) -> None:
    files = programs()
    robot = robot or FairinoRobot(primitives(files), ip=args.ip)
    stage = Stage(robot, camera or GoProCamera(args.serial), make_preview, files)
    app = App(stage, robot, args.port)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(app, asyncio.get_running_loop()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Abre http://127.0.0.1:{args.port}  ·  Ctrl+C para cerrar", flush=True)
    for name in person_routes.ROUTES:
        person_routes.plan(name)
    await app.connect(args.ip, files)
    print(app.robot_error or "Robot conectado y rutas cargadas.", flush=True)
    try:
        await app.watch()
    finally:
        server.shutdown()
        await robot.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True, help="últimos 3 dígitos del serial de la GoPro")
    parser.add_argument("--ip", default="192.168.58.2")
    parser.add_argument("--port", type=int, default=8790)
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
