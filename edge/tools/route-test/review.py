"""Junta las tomas guardadas, les aplica varias cadenas de filtros y arma una página local para compararlas.

  cd edge && uv run python tools/route-test/review.py        # no necesita el robot ni la cámara

Deja los videos y la página en edge/data/revision/, que Git ignora: sale gente, así que no se publica.
"""
import html
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from edge.render.command import video_filters
from edge.render.profile import RenderProfile

DATA = Path(__file__).resolve().parents[2] / "data"
OUT = DATA / "revision"
FORMATS = {"5k60": ("5.3K a 60 fps", 2), "4k120": ("4K a 120 fps", 4)}
ROUTES = {"persona-esquina-arco": "Esquina y arco", "persona-arco": "Arco"}
LONGEST_S = 20

# Recortar antes de limpiar da lo mismo y evita procesar los dos tercios del cuadro que se descartan.
CROP = "crop=ih*9/16:ih"
SCALE = "scale=1080:1920:flags=lanczos:out_range=tv"
CLEAN = "hqdn3d=2:2:6:6"
LIGHT = "curves=all='0/0 0.12/0.16 0.35/0.50 0.65/0.79 1/1',colortemperature=temperature=5400:mix=0.8:pl=1"
CRISP = "unsharp=13:13:0.45:5:5:0,cas=0.4,eq=saturation=1.12"
CHAINS = {
    "1-sin-filtros": ("Sin filtros", f"{CROP},{SCALE}"),
    "2-actual": ("El de hoy", None),
    "3-luz-y-color": ("Luz y color", f"{CROP},{CLEAN},{SCALE},{LIGHT},unsharp=5:5:0.6:5:5:0,eq=saturation=1.1"),
    "4-luz-color-definicion": ("Luz, color y definición", f"{CROP},{CLEAN},{SCALE},{LIGHT},{CRISP}"),
}


def takes() -> list[dict]:
    found = [json.loads(file.read_text()) for file in DATA.glob("route-test/*/take.json")]
    return sorted((t for t in found if t["seconds"] <= LONGEST_S), key=lambda t: (t["route"], t.get("video") or "4k120", t["speed"], t["clip"]))


def label(take: dict) -> str:
    return f"{take['route'].removeprefix('persona-')}_{take['speed']:.0f}pct_{take.get('video') or '4k120'}_{Path(take['clip']).stem}"


def render(take: dict, chain: str) -> None:
    slow = FORMATS[take.get("video") or "4k120"][1]
    dest = OUT / f"{label(take)}__{chain}.mp4"
    if dest.exists():
        return
    source = DATA / "route-test" / take["id"] / "clip" / "raw.mp4"
    filters = CHAINS[chain][1]
    vf = f"{filters},setpts={slow}*PTS,fps=30,format=yuv420p" if filters else video_filters(RenderProfile(slow_factor=slow), slow * 30)
    part = dest.with_suffix(".part")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-vf", vf, "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-movflags", "+faststart", "-f", "mp4", str(part)], check=True)
    part.replace(dest)
    print(dest.name, flush=True)


def page(found: list[dict]) -> str:
    cards = []
    for take in found:
        name, slow = FORMATS[take.get("video") or "4k120"]
        facts = (f"{take['speed']:.0f} % de velocidad · {name} · cámara lenta {slow}× · {take['seconds']} s de recorrido · "
                 f"persona a {take['distance'] / 1000:g} m, {take['height'] / 1000:g} m de alto · clip {Path(take['clip']).stem}")
        videos = "".join(f'<figure><video src="{html.escape(label(take))}__{chain}.mp4" muted playsinline preload="metadata"></video><figcaption>{title}</figcaption></figure>'
                         for chain, (title, _) in CHAINS.items())
        cards.append(f'<section class="dz-panel take"><h2 class="heading">{ROUTES[take["route"]]}</h2><p>{facts}</p><div class="row">{videos}</div>'
                     '<div class="acts"><button type="button" class="dz-btn">Reproducir los cuatro</button></div></section>')
    return PAGE.replace("@takes@", "\n".join(cards))


PAGE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comparar tomas y filtros</title>
<link rel="stylesheet" href="../../../design/tokens.css">
<link rel="stylesheet" href="../../../design/components.css">
<style>
  body { margin: 0; }
  main { display: grid; gap: 24px; }
  .take { display: grid; gap: 12px; }
  .row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
  figure { margin: 0; display: grid; gap: 6px; }
  video { width: 100%; aspect-ratio: 9/16; background: var(--bg-2); cursor: zoom-in; }
  @media (max-width: 700px) { .row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
</head>
<body>
<div class="dz dz-app" data-theme="dark">
  <header class="dz-bar"><h1 class="heading">Comparar tomas y filtros</h1></header>
  <main class="dz-main">
    <p class="muted">Cada fila es una toma con cuatro cadenas de filtros, a la vez. Toca un video para verlo en pantalla completa.</p>
@takes@
  </main>
</div>
<script>
document.querySelectorAll(".take").forEach(take => {
  const videos = [...take.querySelectorAll("video")], button = take.querySelector("button")
  const show = () => { button.textContent = videos[0].paused ? "Reproducir los cuatro" : "Pausar" }
  button.onclick = () => {
    if (!videos[0].paused) videos.forEach(v => v.pause())
    else videos.forEach(v => { v.currentTime = videos[0].ended ? 0 : videos[0].currentTime; v.play() })
    show()
  }
  videos[0].onended = show
  videos.forEach(v => { v.onclick = () => v.requestFullscreen() })
})
</script>
</body>
</html>
"""


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = takes()
    (OUT / "index.html").write_text(page(found), encoding="utf-8")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda job: render(*job), [(take, chain) for take in found for chain in CHAINS]))
    print(f"{len(found)} tomas en {OUT / 'index.html'}")
