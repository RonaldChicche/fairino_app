"""Prueba de una ruta con el robot y la cámara reales: qué se puede hacer en cada momento y cómo (D53, D60)."""
import asyncio
import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "glambot-routes"))
import kinematics as kin
import person_lua
import person_routes
from motion import travel_problem
from routes import flange_to_camera_point

from edge.camera.gopro import CAPTURE, CAPTURE_5K
from edge.robot.monitor import Link
from edge.robot.protocol import Param, Primitive, RunFailed
from edge.session.machine import SessionManager
from edge.session.states import State

DATA = HERE.parents[1] / "data" / "route-test"
STOP_TEST = "prueba-detener"
# Se pide parar por ángulo y no por tiempo: así la prueba sirve a cualquier velocidad del robot.
STOP_TEST_AT_DEG = 5
STOP_TEST_LIMIT_S = 0.8
# Formato de la cámara -> (ajustes, cuántas veces se puede ralentizar sin inventar cuadros).
FORMATS = {"5k60": (CAPTURE_5K, 2), "4k120": (CAPTURE, 4)}
MODES = {"start": 1, "record": 2, "home": 3}
COUNTDOWN_S = 5
CAMERA_LEAD_S = 3
AT_DEG = 0.5
STOP_LIMIT_S = 1.5
MIN_BATTERY_PCT, MIN_FREE_GB = 15, 5


class Problem(Exception):
    """Algo que la persona puede corregir: se muestra tal cual."""


def programs() -> dict[str, tuple[str, str]]:
    """Ruta -> (archivo, Lua). El nombre lleva la huella del contenido: un cambio se sube como programa nuevo."""
    found = {}
    sources = {route: person_lua.program(route) for route in person_routes.ROUTES}
    for route, lua in {**sources, STOP_TEST: person_lua.stop_test_program()}.items():
        stem = person_lua.program_file(route).removesuffix(".lua")
        found[route] = (f"{stem}_{hashlib.sha256(lua.encode()).hexdigest()[:8]}.lua", lua)
    return found


def primitives(files: dict[str, tuple[str, str]]) -> dict[str, Primitive]:
    params = {"distance": Param(1, *person_routes.DISTANCE_MM), "height": Param(2, *person_routes.HEIGHT_MM),
              "mode": Param(3, 1, 3), "speed": Param(8, 1, person_lua.SPEED_MAX)}
    common = {"take_id_variable": 4, "status_variable": 6, "echo_variable": 7, "done_status": 3}
    found = {route: Primitive(files[route][0], params, **common, max_seconds=240, permit_variable=5,
                              waits_permit=lambda p: p["mode"] == MODES["record"]) for route in person_routes.ROUTES}
    turn = {"turn": Param(3, -person_lua.STOP_TEST_DEG, person_lua.STOP_TEST_DEG)}
    return {**found, STOP_TEST: Primitive(files[STOP_TEST][0], turn, **common, max_seconds=60, joints_variables=(9, 10, 11, 12, 13, 14))}


class Stage:
    def __init__(self, robot, camera, renderer, files, countdown: float = COUNTDOWN_S):
        self._robot, self._camera, self._renderer, self._files = robot, camera, renderer, files
        self._countdown = countdown
        self._busy = asyncio.Lock()
        self._stop = asyncio.Event()
        self.phase, self.message, self.error, self.count = "idle", "", "", 0
        self.camera_status = None
        saved = sorted(DATA.glob("*/take.json"), key=lambda file: file.stat().st_mtime, reverse=True)
        self.takes: list[dict] = [json.loads(file.read_text()) for file in saved[:1]]
        self._joints: list[float] | None = None
        self._stop_asked: float | None = None
        self.still_moving = False
        self.stop_works = False
        self._saving: asyncio.Task | None = None

    # Lo que se ve

    async def refresh(self) -> None:
        if self._robot.link is Link.CONNECTED:
            try:
                before, self._joints = self._joints, await self._robot._stable("jt_cur_pos")
                moved = before is not None and person_routes.turn(before, self._joints) > 0.05
                self.still_moving = moved and self._stop_asked is not None and time.monotonic() - self._stop_asked > STOP_LIMIT_S
            except RuntimeError:
                self._joints = None
        else:
            self._joints = None
        if not self._busy.locked() and not self.saving:
            self.camera_status = await self._camera.status()

    def camera_problem(self) -> str | None:
        status = self.camera_status
        if status is None:
            return "La cámara está apagada o desconectada. Préndela con su botón y revisa el cable."
        if status.overheating:
            return "La cámara está muy caliente. Déjala enfriar."
        if status.battery_pct < MIN_BATTERY_PCT:
            return f"A la cámara le queda {status.battery_pct} % de batería. Cárgala antes de seguir."
        if status.free_gb < MIN_FREE_GB:
            return "La cámara no tiene espacio. Vacía su tarjeta."
        return None

    def where(self, route: str, distance: float, height: float) -> str:
        """`home`, `start`, `end` u `other`, según la postura actual del brazo."""
        if not self._joints:
            return "unknown"
        info = self._plan(route, distance, height)
        for place, joints in (("start", info["start"]), ("end", info["end"]), ("home", person_routes.read_home())):
            if person_routes.turn(self._joints, joints) < AT_DEG:
                return place
        return "other"

    def _plan(self, route: str, distance: float, height: float) -> dict:
        if route not in self._files:
            raise Problem("No conozco esa ruta.")
        for value, (low, high), name in ((distance, person_routes.DISTANCE_MM, "distancia"), (height, person_routes.HEIGHT_MM, "altura")):
            if not low <= value <= high:
                raise Problem(f"La {name} va de {low / 1000:g} a {high / 1000:g} metros.")
        try:
            return person_routes.plan(route, distance, height)[1]
        except ValueError as exc:
            raise Problem(f"El brazo no puede hacer esa ruta: {exc}.")

    # Lo que se hace

    def _begin(self, needs_stop: bool = True) -> None:
        if self._busy.locked():
            raise Problem("Espera a que termine lo que está haciendo el brazo.")
        if self._robot.link is not Link.CONNECTED:
            raise Problem("El robot no está conectado.")
        if not self._joints:
            raise Problem("Todavía no se conoce la posición del brazo.")
        if needs_stop and not self.stop_works:
            raise Problem("Primero prueba Detener.")
        self._stop.clear()
        self._stop_asked, self.still_moving = None, False
        self.error = self.message = ""

    async def test_stop(self) -> None:
        """Gira un poco la muñeca y la detiene sola: hasta que esto funcione, no se permite ningún otro movimiento."""
        self._begin(needs_stop=False)
        self.stop_works = False
        async with self._busy:
            start = self._joints
            turn = -person_lua.STOP_TEST_DEG if start[5] > 0 else person_lua.STOP_TEST_DEG
            track: list[tuple[float, float]] = []
            try:
                await self._robot.set_mode(True)
                self.phase = "testing"
                run = asyncio.create_task(self.run_arm(str(uuid.uuid4()), STOP_TEST, {"turn": turn}))
                asked = None
                while not run.done():
                    now, joints = time.monotonic(), await self._robot._stable("jt_cur_pos")
                    track.append((now, joints[5]))
                    if asked is None and person_routes.turn(joints, start) > STOP_TEST_AT_DEG:
                        await self.stop()
                        asked = time.monotonic()
                await asyncio.gather(run, return_exceptions=True)
            finally:
                await self._rest_mode()
            if asked is None:
                raise Problem("La prueba no sirvió: la muñeca no llegó a moverse o la detuviste antes.")
            final = track[-1][1]
            settled = next(t for t, angle in track if all(abs(a - final) < 0.03 for u, a in track if u >= t)) - asked
            left = abs(turn) - abs(final - start[5])
            print(f"prueba de Detener: quieto {settled:.2f} s después, a {left:.1f}° de terminar", flush=True)
            if settled < 0:
                raise Problem("La prueba no sirvió: la muñeca terminó de girar antes de pedirle que parara.")
            if settled > STOP_TEST_LIMIT_S or left < 1:
                raise Problem("Detener no frenó el brazo. No lo muevas desde aquí.")
            self.stop_works = True
            self.message = f"Detener funciona: el brazo quedó quieto en {max(settled, 0.05):.1f} segundos."

    async def to_start(self, route: str, distance: float, height: float) -> None:
        self._begin()
        info = self._plan(route, distance, height)
        async with self._busy:
            await self._check_camera()
            await self._travel("to_start", route, distance, height, info["start"])
            self.message = "El brazo está en la posición inicial. Ya puede entrar la persona."

    async def to_home(self) -> None:
        self._begin()
        route = next(iter(self._files))
        async with self._busy:
            await self._travel("to_home", route, *person_routes.NOMINAL.values(), person_routes.read_home())
            self.message = "El brazo está en reposo."

    async def go(self, route: str, distance: float, height: float, speed: float, video: str) -> None:
        self._begin()
        if video not in FORMATS:
            raise Problem("No conozco ese formato de video.")
        if not 1 <= speed <= person_lua.SPEED_MAX:
            raise Problem(f"La velocidad va de 1 a {person_lua.SPEED_MAX} %.")
        info = self._plan(route, distance, height)
        if person_routes.turn(self._joints, info["start"]) >= AT_DEG:
            raise Problem("El brazo no está en la posición inicial de esta ruta.")
        async with self._busy:
            if self.saving:
                raise Problem("Espera a que termine el video de la toma anterior.")
            self._camera.capture, slow = FORMATS[video]
            await self._check_camera()
            take = None
            try:
                await self._camera.open()
                await self._robot.set_mode(True)
                take = await self._take(route, distance, height, speed, info)
            finally:
                await self._rest_mode()
                if take is None:
                    await self._camera.close()
            # El video se prepara aparte: el brazo queda libre para volver al reposo.
            if take:
                take.update(video=video, slow=slow)
                self._saving = asyncio.create_task(self._save(take))

    @property
    def saving(self) -> bool:
        return self._saving is not None and not self._saving.done()

    async def _save(self, take: dict) -> None:
        try:
            try:
                await self._camera.download(take["clip"], take["folder"] / "raw.mp4")
            finally:
                await self._camera.close()
            take["raw_mb"] = round((take["folder"] / "raw.mp4").stat().st_size / 1e6)
            take["faster"] = await self._renderer(take["folder"], take.get("cut"), take["slow"])
            (take["folder"] / "take.json").write_text(json.dumps({k: v for k, v in take.items() if k != "folder"}))
            self.takes.insert(0, take)
        except Exception as exc:
            self.error = f"No se pudo preparar el video: {exc or type(exc).__name__}. El clip sigue en la tarjeta de la cámara."

    async def stop(self) -> None:
        """Ayuda al operador, no protege a nadie: para eso está el paro de emergencia físico (D50)."""
        self._stop.set()
        self._stop_asked = self._stop_asked or time.monotonic()

    @property
    def stopping(self) -> bool:
        return self._stop.is_set()

    async def run_arm(self, order: str, route: str, params: dict) -> None:
        """Corre un programa del robot y, si se pide detener, insiste hasta que pare: una sola orden de parar que llegue
        antes de que el programa arranque se perdería."""
        async def stopper():
            await self._stop.wait()
            while True:
                try:
                    await self._robot.stop()
                except Exception as exc:
                    print("detener:", exc)
                await asyncio.sleep(0.2)
        insisting = asyncio.create_task(stopper())
        try:
            await self._robot.run_primitive(order, route, params)
        finally:
            insisting.cancel()

    async def _check_camera(self) -> None:
        self.phase = "checking"
        try:
            self.camera_status = await self._camera.status()
            if problem := self.camera_problem():
                raise Problem(problem)
            await self._camera.prepare()
        except Exception:
            self.phase = "idle"
            raise

    async def _rest_mode(self) -> None:
        # En manual ningún programa arranca, tampoco desde el panel del robot.
        self.phase = "idle"
        await self._robot.set_mode(False)

    async def _travel(self, phase: str, route: str, distance: float, height: float, goal: list[float]) -> None:
        if person_routes.turn(self._joints, goal) < AT_DEG:
            self.phase = "idle"
            return
        if problem := travel_problem(self._joints, goal):
            self.phase = "idle"
            raise Problem(f"No muevo el brazo desde aquí: {problem}. Acércalo a mano al reposo.")
        try:
            await self._robot.set_mode(True)
            self.phase = phase
            if self._stop.is_set():
                raise Problem("Detenido.")
            mode = MODES["start" if phase == "to_start" else "home"]
            await self.run_arm(str(uuid.uuid4()), route, {"distance": distance, "height": height, "mode": mode, "speed": 1})
        except RunFailed as exc:
            raise Problem("Detenido." if self._stop.is_set() else self._explain(exc))
        finally:
            await self._rest_mode()
        self._joints = await self._robot._stable("jt_cur_pos")
        if self._stop.is_set() or person_routes.turn(self._joints, goal) >= AT_DEG:
            raise Problem("El brazo se detuvo antes de llegar.")

    async def _take(self, route: str, distance: float, height: float, speed: float, info: dict) -> dict | None:
        take = {"id": str(uuid.uuid4()), "route": route, "distance": distance, "height": height, "speed": speed}
        zero = time.monotonic() + self._countdown
        manager = SessionManager(_Arm(self, zero, take), self._camera, _Video(self, take))
        self.phase = "countdown"
        running = None
        try:
            while (left := zero - time.monotonic()) > 0:
                self.count = int(left) + 1
                if self._stop.is_set():
                    break
                if running is None and left <= CAMERA_LEAD_S:
                    running = asyncio.create_task(manager.run(take["id"], route, {"distance": distance, "height": height, "mode": MODES["record"], "speed": speed}))
                await asyncio.sleep(0.05)
        finally:
            self.count = 0
        if running is None:
            self.message = "Cancelado. El brazo no se movió."
            return None
        session = await running
        if self._stop.is_set() and "seconds" not in take and session.state is not State.DONE:
            self.message = "Cancelado. El brazo no se movió."
            return None
        if session.state is not State.DONE:
            raise Problem("Detenido." if self._stop.is_set() else f"La toma no salió: {session.error}")
        self.message = "Listo. La persona puede salir."
        return take

    @staticmethod
    def _explain(exc: RunFailed) -> str:
        observation = exc.report.get("observation")
        reason = person_lua.STATUS.get(observation.status) if observation else None
        return f"El brazo no completó el movimiento: {reason or '; '.join(exc.reasons)}."


class _Arm:
    """El brazo dentro de una toma: sale cuando la cuenta llega a cero y guarda por dónde pasó la lente."""

    def __init__(self, stage: Stage, zero: float, take: dict):
        self._stage, self._zero, self._take = stage, zero, take
        take["recording_since"] = None

    async def run_primitive(self, session_id: str, primitive: str, params: dict) -> None:
        stage, take = self._stage, self._take
        take["recording_since"] = time.monotonic()
        while time.monotonic() < self._zero:
            if stage._stop.is_set():
                raise RuntimeError("cancelada en la cuenta")
            await asyncio.sleep(0.02)
        if stage._stop.is_set():
            raise RuntimeError("cancelada en la cuenta")
        stage.phase = "recording"
        track: list[tuple[float, list[float]]] = []
        watcher = asyncio.create_task(self._watch(track))
        try:
            await stage.run_arm(session_id, primitive, params)
        except RunFailed as exc:
            raise RuntimeError(stage._explain(exc))
        finally:
            watcher.cancel()
            self._measure(track)
        if stage._stop.is_set():
            raise RuntimeError("detenida a mitad de la ruta")

    async def _watch(self, track: list) -> None:
        while True:
            try:
                asked = time.monotonic()
                joints = await self._stage._robot._stable("jt_cur_pos")
                track.append(((asked + time.monotonic()) / 2, joints))
            except RuntimeError:
                pass
            await asyncio.sleep(0.005)

    def _measure(self, track: list) -> None:
        lens = [(t, flange_to_camera_point(kin.forward(j), person_routes.CAMERA_TCP)[0]) for t, j in track]
        # Unas décimas de milímetro entre lecturas son ruido, no movimiento.
        moving = [k for k in range(1, len(lens)) if sum((a - b) ** 2 for a, b in zip(lens[k][1], lens[k - 1][1])) ** 0.5 > 0.3]
        if not moving:
            return
        first, last = lens[moving[0] - 1], lens[moving[-1]]
        length = sum(sum((a - b) ** 2 for a, b in zip(lens[k][1], lens[k - 1][1])) ** 0.5 for k in moving)
        take = self._take
        take.update(seconds=round(last[0] - first[0], 1), mm=round(length), delay=round(first[0] - self._zero, 2),
                    cut=(max(0.0, first[0] - take["recording_since"] - 0.3), last[0] - first[0] + 0.6))
        folder = DATA / take["id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "track.json").write_text(json.dumps([[round(t - first[0], 3), [round(v, 3) for v in j]] for t, j in track]))


class _Video:
    """Solo anota qué clip es: descargarlo y procesarlo no debe retener el brazo."""

    def __init__(self, stage: Stage, take: dict):
        self._stage, self._take = stage, take

    async def render(self, session_id: str) -> str:
        folder = DATA / session_id
        folder.mkdir(parents=True, exist_ok=True)
        self._take.update(folder=folder, clip=await self._stage._camera.last_clip())
        return str(folder)
