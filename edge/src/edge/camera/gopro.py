import asyncio
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from open_gopro import WiredGoPro
from open_gopro.models import constants

ENCODING = constants.StatusId.ENCODING
BUSY = constants.StatusId.BUSY
TOGGLE = constants.Toggle
VIDEO_GROUP = 1000

# Ajuste de la HERO10 -> (opción, nombre). D19 y D7. Los números salen de tools/camera-probe/resultados/catalogo_hero10.json.
CAPTURE = {
    2: (1, "resolución 4K"),
    3: (1, "120 fps"),
    121: (0, "lente Wide"),
    135: (0, "HyperSmooth apagado"),
    124: (1, "bitrate alto"),
    59: (0, "apagado automático en Nunca"),
    112: (5, "orientación fija en horizontal"),
    117: (2, "nitidez baja"),
    115: (12, "balance de blancos en 5000K"),
    13: (1, "ISO máximo 1600"),
}

# Más detalle y menos grano con poca luz que 4K a 120 fps (medido el 2026-12-26), pero solo alcanza para cámara lenta de 2 veces.
CAPTURE_5K = {**CAPTURE, 2: (100, "resolución 5.3K"), 3: (5, "60 fps")}


class CameraError(Exception):
    pass


@dataclass
class CameraStatus:
    battery_pct: int
    free_gb: float
    overheating: bool


class GoProCamera:
    def __init__(self, serial: str, stop_timeout: float = 5.0):
        # La IP por USB sale de los 3 últimos dígitos del serial. El mDNS del SDK no
        # encuentra la cámara en macOS, y la HERO10 no soporta camera_info ni last_captured.
        self._serial, self._stop_timeout = serial, stop_timeout
        self._ip = f"172.2{serial[0]}.1{serial[1:]}.51"
        self._gopro = WiredGoPro(serial=serial)
        self.capture = CAPTURE

    async def open(self) -> None:
        await self._gopro.open()
        await self.prepare()

    async def close(self) -> None:
        await self._gopro.close()

    async def status(self) -> CameraStatus | None:
        """None si la cámara está apagada o desconectada: por USB no se distinguen, ni se puede encender."""
        try:
            status = (await asyncio.to_thread(self._get_json, "/gopro/camera/state", 2))["status"]
        except OSError:
            return None
        return CameraStatus(status["70"], status["54"] / 1e6, bool(status["6"]))

    async def prepare(self) -> None:
        """Deja la cámara en modo video con los ajustes de captura. Si no lo logra falla, y la toma no arranca."""
        await asyncio.to_thread(self._prepare)

    def _wrong_settings(self) -> list[str]:
        state = self._get_json("/gopro/camera/state")
        wrong = [] if state["status"].get("96") == VIDEO_GROUP else ["modo video"]
        return wrong + [name for key, (option, name) in self.capture.items() if state["settings"].get(str(key)) != option]

    def _prepare(self) -> None:
        # Dos vueltas: la cámara rechaza un ajuste mientras otro todavía es incompatible, como 120 fps en 5.3K.
        for _ in range(2):
            if not self._wrong_settings():
                return
            self._try_get(f"/gopro/camera/presets/set_group?id={VIDEO_GROUP}")
            for key, (option, _name) in self.capture.items():
                self._try_get(f"/gopro/camera/setting?setting={key}&option={option}")
        if wrong := self._wrong_settings():
            raise CameraError("la cámara no aceptó: " + ", ".join(wrong))

    def _try_get(self, path: str) -> None:
        try:
            self._get_json(path)
        except urllib.error.HTTPError:
            pass

    async def start_recording(self) -> None:
        resp = await self._gopro.http_command.set_shutter(shutter=TOGGLE.ENABLE)
        if not resp.ok:
            raise CameraError("la cámara rechazó iniciar la grabación")

    async def is_recording(self) -> bool:
        state = (await self._gopro.http_command.get_camera_state()).data
        return bool(state.get(ENCODING))

    async def stop_recording(self) -> None:
        resp = await self._gopro.http_command.set_shutter(shutter=TOGGLE.DISABLE)
        if not resp.ok:
            raise CameraError("la cámara rechazó detener la grabación")
        # Tras parar, la cámara sigue ocupada unos 500 ms cerrando el archivo.
        deadline = time.monotonic() + self._stop_timeout
        while time.monotonic() < deadline:
            state = (await self._gopro.http_command.get_camera_state()).data
            if not state.get(ENCODING) and not state.get(BUSY):
                return
            await asyncio.sleep(0.05)
        raise CameraError("la cámara no quedó libre tras detener la grabación")

    async def last_clip(self) -> str:
        listing = await asyncio.to_thread(self._get_json, "/gopro/media/list")
        folder = listing["media"][-1]
        return f"{folder['d']}/{folder['fs'][-1]['n']}"

    async def download(self, clip: str, dest: Path) -> None:
        await asyncio.to_thread(self._download, clip, dest)

    def _get_json(self, path: str, timeout: float = 10) -> dict:
        with urllib.request.urlopen(f"http://{self._ip}:8080{path}", timeout=timeout) as r:
            return json.load(r)

    def _download(self, clip: str, dest: Path) -> None:
        with urllib.request.urlopen(f"http://{self._ip}:8080/videos/DCIM/{clip}", timeout=30) as r:
            with open(dest, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
