"""Ensayo de una toma sin brazo: cuenta regresiva, GoPro real, render en AWS y QR del video.

  cd edge && uv run --with segno python tools/rehearsal/rehearsal.py --serial 058

El robot no se conecta ni se mueve: en su lugar se espera --seconds. Pide `aws login` hecho.
"""
import argparse
import asyncio
import shutil
import subprocess
import time
import uuid
from pathlib import Path

import segno

from edge.camera.gopro import GoProCamera
from edge.session.machine import SessionManager
from edge.session.states import State

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "edge/data/rehearsal"
COUNTDOWN_S = 5
CAMERA_LEAD_S = 1.5
RENDER_TIMEOUT_S = 900


def shell(*command: str, check: bool = True) -> str:
    done = subprocess.run(command, capture_output=True, text=True, cwd=ROOT)
    if check and done.returncode:
        raise RuntimeError(f"{command[0]} falló: {done.stderr.strip()[-300:]}")
    return done.stdout.strip() if done.returncode == 0 else ""


class StillRobot:
    """Ocupa el lugar del brazo. Espera el cero de la cuenta, como hará la ruta real (D53)."""

    def __init__(self, zero_at: float, seconds: float):
        self._zero_at, self._seconds = zero_at, seconds

    async def run_primitive(self, session_id: str, primitive: str, params: dict) -> None:
        await asyncio.sleep(max(0, self._zero_at - time.monotonic()))
        print("¡ACCIÓN!")
        await asyncio.sleep(self._seconds)
        print("Listo, ya puedes moverte.")


class CloudRenderer:
    def __init__(self, camera, raw: str, final: str, domain: str):
        self._camera, self._raw, self._final, self._domain = camera, raw, final, domain

    async def render(self, session_id: str) -> str:
        folder = DATA / session_id
        folder.mkdir(parents=True)
        clip = folder / "raw.mp4"
        await self._step("Descargar de la cámara", self._camera.download(await self._camera.last_clip(), clip))
        await self._step(f"Subir {clip.stat().st_size / 1e6:.0f} MB", asyncio.to_thread(
            shell, "aws", "s3", "cp", "--only-show-errors", str(clip), f"s3://{self._raw}/raw/{session_id}.mp4"))
        await self._step("Render en AWS", self._wait_final(session_id))
        return f"https://{self._domain}/final/{session_id}.mp4"

    async def _step(self, name: str, work) -> None:
        start = time.monotonic()
        await work
        print(f"  {name}: {time.monotonic() - start:.1f} s")

    async def _wait_final(self, session_id: str) -> None:
        deadline = time.monotonic() + RENDER_TIMEOUT_S
        while time.monotonic() < deadline:
            if await asyncio.to_thread(shell, "aws", "s3api", "head-object", "--bucket", self._final,
                                       "--key", f"final/{session_id}.mp4", check=False):
                return
            await asyncio.sleep(3)
        raise RuntimeError("el render no terminó a tiempo")

    def delete(self, session_id: str) -> None:
        shell("aws", "s3", "rm", f"s3://{self._raw}/raw/{session_id}.mp4")
        shell("aws", "s3", "rm", f"s3://{self._final}/final/{session_id}.mp4")
        shutil.rmtree(DATA / session_id, ignore_errors=True)


async def rehearse(camera, seconds: float) -> None:
    raw, final, domain = (shell("infra/tf.sh", "dev", "output", "-raw", name) for name in ("raw_bucket", "final_bucket", "video_domain"))
    renderer = CloudRenderer(camera, raw, final, domain)
    await asyncio.to_thread(input, "Cámara lista. Enter para empezar la cuenta: ")

    session_id = str(uuid.uuid4())
    zero_at = time.monotonic() + COUNTDOWN_S
    manager = SessionManager(StillRobot(zero_at, seconds), camera, renderer)
    print(f"Toma {session_id}")

    async def count():
        for n in range(COUNTDOWN_S, 0, -1):
            print(n)
            await asyncio.sleep(max(0, zero_at - n + 1 - time.monotonic()))

    counting = asyncio.create_task(count())
    await asyncio.sleep(COUNTDOWN_S - CAMERA_LEAD_S)
    try:
        session = await manager.run(session_id, "still", {})
        await counting
        if session.state is not State.DONE:
            print(f"La toma falló: {session.error}")
            return
        print(f"\nTu video: {session.output}\n")
        segno.make(session.output).terminal(compact=True)
        await asyncio.to_thread(input, "Enter para borrar el video de la nube y de esta computadora: ")
    finally:
        await asyncio.to_thread(renderer.delete, session_id)
    print("Borrado. El clip original sigue en la tarjeta de la GoPro, y CloudFront puede conservar su copia hasta una hora.")


async def main(args) -> None:
    camera = GoProCamera(args.serial)
    while not (status := await camera.status()):
        await asyncio.to_thread(input, "La cámara está apagada o desconectada. Préndela con su botón, revisa el cable y dale Enter: ")
    print(f"Batería {status.battery_pct} % · {status.free_gb:.0f} GB libres" + (" · ¡SOBRECALENTADA!" if status.overheating else ""))
    await camera.open()
    try:
        await rehearse(camera, args.seconds)
    finally:
        await camera.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serial", required=True, help="últimos 3 dígitos del serial de la GoPro")
    parser.add_argument("--seconds", type=float, default=4.0, help="lo que duraría la ruta del brazo")
    asyncio.run(main(parser.parse_args()))
