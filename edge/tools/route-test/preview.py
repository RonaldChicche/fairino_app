"""Video de prueba de una toma: recorta la parte en que el brazo se mueve y la procesa como el video final."""
import asyncio
from pathlib import Path

from edge.render.ffmpeg import FfmpegRenderer
from edge.render.profile import RenderProfile

# Mientras el brazo vaya lento, la toma se acelera a lo que duraría la final y luego recibe la cámara lenta de siempre.
# Se acelera parejo a propósito: si el brazo va a tirones, se tienen que ver.
TAKE_S, LONGEST_S = 4, 6
CAMERA_FPS = "120000/1001"


async def make_preview(folder: Path, cut: tuple[float, float] | None) -> float:
    """Escribe final.mp4 a partir de raw.mp4 y devuelve cuántas veces hubo que acelerar la toma antes de la cámara lenta."""
    clip = folder / "clip" / "raw.mp4"
    clip.parent.mkdir(exist_ok=True)
    trim = ["-ss", f"{cut[0]:.2f}", "-t", f"{cut[1]:.2f}"] if cut else []
    faster = round(cut[1] / TAKE_S, 2) if cut and cut[1] > LONGEST_S else 1
    speed_up = ["-vf", f"setpts=PTS/{faster},fps={CAMERA_FPS}", "-c:v", "libx264", "-crf", "12", "-preset", "ultrafast"]
    proc = await asyncio.create_subprocess_exec("ffmpeg", "-v", "error", "-y", "-hwaccel", "auto", *trim, "-i", str(folder / "raw.mp4"),
                                                "-map", "0:v:0", *(speed_up if faster > 1 else ["-c", "copy"]), str(clip),
                                                stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode:
        raise RuntimeError(f"no se pudo recortar el clip: {err.decode(errors='replace')[-200:]}")
    await FfmpegRenderer(folder, RenderProfile()).render("clip")
    (folder / "clip" / "final.mp4").replace(folder / "final.mp4")
    return faster
