"""Genera tokens.css y copia el sistema de diseño a edge/ y web/ (D54).

    python3 design/sync.py                     escribe tokens.css y las copias
    python3 design/sync.py --check             no escribe: falla si algo no coincide
    python3 design/sync.py --artifact CARPETA  arma los archivos del artifact
"""
import json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COPIES = [ROOT / "edge/src/edge/server/static/design", ROOT / "web/public/design"]
SCREENS = [ROOT / "edge/src/edge/server", ROOT / "web/src"]
SCREEN_TYPES = {".html", ".css", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".astro", ".svg", ".py"}
HEADER = "/* Copia de design/. No la edites: cambia design/ y corre python3 design/sync.py */\n"

CONTRAST = [
    (["ink", "muted"], ["bg", "bg-2", "surface", "surface-2", "surface-3"], 4.5),
    (["focus"], ["bg", "bg-2", "surface", "surface-2", "surface-3"], 3),
    (["line-strong"], ["bg", "surface", "surface-2"], 3),
    (["on-color"], ["lime", "lime-2", "sky", "coral"], 4.5),
    (["lime-text", "sky-text", "coral-text"], ["bg", "bg-2", "surface", "surface-2"], 4.5),
]

HEX = re.compile(r"""(?:[:=,(]\s*|:[^;{}"'\n]*\s|["'`])(?<!href=")(?<!href=')(#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4}))\b""")
COLOR_FN = re.compile(r"\b(?:rgba?|hsla?|oklch|oklab|hwb)\([^)]*\)")
COLOR_NAME = re.compile(r"\b(?:color|background|background-color|border[\w-]*|outline|fill|stroke)\s*[:=]\s*[^;\"'\n]*?[\"'\s:]?\b(white|black|red|green|blue|gr[ae]y|yellow|orange|pink|purple)\b")
FONT = re.compile(r"\bfont(?:-family|Family)\s*:\s*(?!\s*[\"'`]?(?:var\(--font-|inherit))[^;\n]+|\bfont\s*:\s*(?!\s*inherit)(?![^;\n]*var\(--font-)[^;\n]+")
REMOTE_FONT = re.compile(r"fonts\.googleapis|fonts\.gstatic|use\.typekit|fonts\.bunny")


def tokens():
    return json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))


def render_css(t):
    out = ["/* Datzon Eventos — generated from tokens.json */"]
    for f in t["type"]["fonts"]:
        out.append(f'@font-face {{ font-family: "{f["family"]}"; src: url("{f["file"]}") format("woff2"); font-weight: {f["weight"]}; font-style: normal; font-display: swap; }}')
    for selector, theme in ((':root, [data-theme="dark"]', "dark"), ('[data-theme="light"]', "light")):
        out += [f"{selector} {{", *(f'  --{c["name"]}: {c["value"][theme]};' for c in t["color"]["tokens"]), "}"]
    out.append(":root {")
    for family in ("spacing", "radius", "timing"):
        out += [f'  --{x["name"]}: {x["value"]};' for x in t[family]["tokens"]]
    out += [f"  --font-{k}: {v};" for k, v in t["type"]["families"].items()] + ["}"]
    for g in t["type"]["groups"]:
        for s in g["styles"]:
            spacing = f' letter-spacing: {s["letterSpacing"]};' if "letterSpacing" in s else ""
            out.append(f'.{s["name"]} {{ font-family: var(--font-{g["family"]}); font-size: {s["fontSize"]}; line-height: {s["lineHeight"]}; font-weight: {s["fontWeight"]};{spacing} }}')
    return "\n".join(out) + "\n"


def luminance(color):
    v = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def check_contrast(t):
    values = {c["name"]: c["value"] for c in t["color"]["tokens"]}
    for inks, grounds, minimum in CONTRAST:
        for theme in ("dark", "light"):
            for ink in inks:
                for ground in grounds:
                    a, b = sorted((luminance(values[ink][theme]), luminance(values[ground][theme])), reverse=True)
                    ratio = (a + 0.05) / (b + 0.05)
                    if ratio < minimum:
                        yield f"tokens.json: {ink} sobre {ground} ({theme}) tiene contraste {ratio:.2f} y necesita {minimum}"


def copy_contents(css):
    files = {"tokens.css": (HEADER + css).encode(), "components.css": (HEADER + (HERE / "components.css").read_text(encoding="utf-8")).encode()}
    for pattern in ("fonts/*", "logos/*.svg"):
        for f in sorted(HERE.glob(pattern)):
            files[str(f.relative_to(HERE))] = f.read_bytes()
    return files


def check_copies(css):
    if (HERE / "tokens.css").read_text(encoding="utf-8") != css:
        yield "design/tokens.css no coincide con tokens.json"
    want = copy_contents(css)
    for target in COPIES:
        name = target.relative_to(ROOT)
        have = {str(f.relative_to(target)): f.read_bytes() for f in target.rglob("*") if f.is_file() and f.name != ".DS_Store"}
        for f in sorted(want.keys() | have.keys()):
            if f not in have:
                yield f"{name}/{f} falta"
            elif f not in want:
                yield f"{name}/{f} sobra"
            elif have[f] != want[f]:
                yield f"{name}/{f} no coincide con design/"


def check_screens(t):
    palette = {v.lower() for c in t["color"]["tokens"] for v in c["value"].values()}
    for base in SCREENS:
        for f in sorted(base.rglob("*")):
            if f.suffix not in SCREEN_TYPES or any(c in f.parents for c in COPIES):
                continue
            # Los programas de correo no leen variables ni fuentes propias: ahí valen los colores de la paleta, escritos.
            email = "emails" in f.relative_to(base).parts
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                where = f"{f.relative_to(ROOT)}:{n}"
                loose = HEX.findall(line) + COLOR_FN.findall(line) + COLOR_NAME.findall(line)
                for color in loose:
                    if not (email and color.lower() in palette):
                        yield f"{where} color suelto {color}: usa una variable de design/tokens.css"
                if FONT.search(line) and not email:
                    yield f"{where} fuente suelta: usa var(--font-display), var(--font-sans) o var(--font-mono)"
                if REMOTE_FONT.search(line):
                    yield f"{where} fuente de otro servidor: la tablet trabaja sin internet"


def artifact_files():
    files = {"README.md": "DESIGN.md", "tokens.json": "tokens.json", "tokens.css": "tokens.css",
             "design-system.json": "artifact.json", "components/bundle.css": "components.css", "assets/Logos/README.md": "logos/logos.md"}
    files |= {f"fonts/{f.name}": f"fonts/{f.name}" for f in HERE.glob("fonts/*")}
    files |= {f"assets/Logos/{f.name}": f"logos/{f.name}" for f in HERE.glob("logos/*.svg")}
    files |= {f"components/{f.stem}/README.md": f"components/{f.name}" for f in HERE.glob("components/*.md")}
    files |= {f"components/{f.stem}/preview.html": f"components/{f.name}" for f in HERE.glob("components/*.html")}
    return {k: HERE / v for k, v in files.items()}


def main(args):
    if args[:1] == ["--artifact"] and len(args) == 2:
        for name, source in artifact_files().items():
            target = Path(args[1]) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        return 0
    if args not in ([], ["--check"]):
        print(__doc__)
        return 2
    t = tokens()
    css = render_css(t)
    if not args:
        (HERE / "tokens.css").write_text(css, encoding="utf-8")
        for target in COPIES:
            shutil.rmtree(target, ignore_errors=True)
            for name, data in copy_contents(css).items():
                (target / name).parent.mkdir(parents=True, exist_ok=True)
                (target / name).write_bytes(data)
    problems = [*check_contrast(t), *check_copies(css), *check_screens(t)]
    print("\n".join(problems) if problems else "Diseño en orden.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
