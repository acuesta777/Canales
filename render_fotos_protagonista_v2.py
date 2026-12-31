#!/usr/bin/env python3
"""
render_fotos_protagonista_v2.py — Anima las fotos del personaje con diseños que rotan
(atlas_templates/fotos_rotativas.tsx). 5 segundos por foto, en clips/fotos/foto_XXXX.mp4.

Uso:
  python3 render_fotos_protagonista_v2.py <nicho>/<personaje>/
"""
import json, pathlib, shutil, subprocess, sys, tempfile, zlib
from PIL import Image

TEMPLATES = pathlib.Path(__file__).resolve().parent / "atlas_templates"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = pathlib.Path(sys.argv[1]).resolve()
    origen = folder / "fotos_protagonista"
    from agencias import url_de_agencia, archivo_de_agencia   # fotos de agencia: se apartan solas, sin preguntar
    for f in list(origen.glob("*")) if origen.exists() else []:
        if f.is_file() and f.suffix.lower() in EXTS and (url_de_agencia(f.name) or archivo_de_agencia(f.read_bytes())
                                                         or any(x in f.name.lower() for x in ("gettyimages", "shutterstock"))):
            destino = folder / "apartadas_agencia"
            destino.mkdir(exist_ok=True)
            f.rename(destino / f.name)
            print(f"⚠ foto de agencia apartada: {f.name}")
    fotos = sorted(f for f in origen.glob("*") if f.suffix.lower() in EXTS) if origen.exists() else []
    if not fotos:
        sys.exit(f"✗ Sin imágenes en {origen}")
    salida = folder / "clips" / "fotos"
    salida.mkdir(parents=True, exist_ok=True)
    for viejo in [*salida.glob("foto_[0-9]*.mp4"), *salida.glob("foto_g_*.mp4")]:
        viejo.unlink()
    # fotos grandes horizontales: solo zoompan; chicas o verticales: diseños animados
    grandes, chicas = [], []
    for f in fotos:
        w, h = Image.open(f).size
        (grandes if w >= h and w >= 800 and h >= 600 else chicas).append(f)
    from zoompan_clip import make_zoompan
    for n, f in enumerate(grandes):
        with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
            Image.open(f).convert("RGB").save(tmp.name, quality=95)
            make_zoompan(pathlib.Path(tmp.name), salida / f"foto_g_{n:04d}.mp4", 7.0, direction="down")
    print(f"✓ {len(grandes)} fotos grandes con zoompan")
    fotos = chicas
    if not fotos:
        return
    trabajo = folder / "_trabajo" / "seg_fotos"
    public = trabajo / "public"
    shutil.rmtree(trabajo, ignore_errors=True)
    public.mkdir(parents=True)
    info = []
    for n, f in enumerate(fotos):
        im = Image.open(f).convert("RGB")
        im.thumbnail((1600, 1600))
        im.save(public / f"f{n}.jpg", quality=92)
        info.append(dict(src=f"f{n}.jpg", w=im.width, h=im.height))
    inicio = zlib.crc32(folder.name.encode()) % 40   # cada video arranca en otro diseño y color
    escenas = [[info[n], info[(n + 1) % len(info)]] for n in range(len(info))]
    shutil.copy2(TEMPLATES / "fotos_rotativas.tsx", trabajo)
    shutil.copy2(TEMPLATES / "_base" / "package.json", trabajo)
    (trabajo / "node_modules").symlink_to(TEMPLATES / "_base" / "node_modules")
    total = len(escenas) * 150
    (trabajo / "index.tsx").write_text(
        'import React from "react";\nimport {Composition, Sequence, AbsoluteFill, registerRoot} from "remotion";\n'
        'import {FotoRotativa} from "./fotos_rotativas";\n'
        f"const E = {json.dumps(escenas)};\n"
        "const C = () => <AbsoluteFill>{E.map((f, i) => <Sequence key={i} from={i * 150} durationInFrames={150}>"
        f"<FotoRotativa fotos={{f}} k={{i + {inicio}}} /></Sequence>)}}</AbsoluteFill>;\n"
        f'registerRoot(() => <Composition id="C" component={{C}} durationInFrames={{{total}}} fps={{30}} width={{1920}} height={{1080}} />);\n')
    todo = trabajo / "todo.mp4"
    subprocess.run(["npx", "remotion", "render", "index.tsx", "C", str(todo), "--overwrite", "--muted", "--bundle-cache=false", "--scale=0.6666666666666666"],
                   cwd=trabajo, check=True, capture_output=True)
    for n in range(len(escenas)):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(n * 5), "-i", str(todo), "-frames:v", "150",
                        "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-an",
                        str(salida / f"foto_{n:04d}.mp4")], check=True)
    todo.unlink()
    print(f"✓ {len(escenas)} fotos animadas en {salida}")


if __name__ == "__main__":
    main()
