"""Video de prueba de una toma: recorta la parte en que el brazo se mueve y la procesa como el video final."""
import asyncio
from dataclasses import replace
from pathlib import Path

from edge.render.ffmpeg import FfmpegRenderer
from edge.render.profile import RenderProfile

# Una toma lenta no se puede ralentizar más: se lleva a esta duración, y así se ve el movimiento como quedaría rápido.
PREVIEW_S = 12


def slow_factor(seconds: float) -> float:
    normal = RenderProfile().slow_factor
    return normal if seconds * normal <= PREVIEW_S * 2 else round(PREVIEW_S / seconds, 3)


async def make_preview(folder: Path, cut: tuple[float, float] | None) -> float:
    """Escribe final.mp4 a partir de raw.mp4 y devuelve el factor de velocidad: 4 es cuatro veces más lento que en vivo."""
    clip = folder / "clip" / "raw.mp4"
    clip.parent.mkdir(exist_ok=True)
    trim = ["-ss", f"{cut[0]:.2f}", "-t", f"{cut[1]:.2f}"] if cut else []
    proc = await asyncio.create_subprocess_exec("ffmpeg", "-v", "error", "-y", *trim, "-i", str(folder / "raw.mp4"),
                                                "-map", "0:v:0", "-c", "copy", str(clip), stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode:
        raise RuntimeError(f"no se pudo recortar el clip: {err.decode(errors='replace')[-200:]}")
    factor = slow_factor(cut[1] if cut else PREVIEW_S)
    profile = RenderProfile() if factor == RenderProfile().slow_factor else replace(RenderProfile(), slow_factor=factor, denoise=None)
    await FfmpegRenderer(folder, profile).render("clip")
    (folder / "clip" / "final.mp4").replace(folder / "final.mp4")
    return factor
