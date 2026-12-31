"""Variantes de animación para fotos que se repiten: la misma foto nunca se anima igual dos veces.
  foto_g_0003.mp4 (zoompan 'down') -> foto_g_0003_v1.mp4 (otra dirección) ...
  foto_0002.mp4 (marco animado)    -> foto_0002_v1.mp4 (otro diseño y otra pareja de fotos) ...
Genérico: lee las fotos de <carpeta>/fotos_protagonista igual que render_fotos_protagonista_v2.py."""
import json, pathlib, re, shutil, subprocess, sys, tempfile, zlib
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent
TEMPLATES = RAIZ / "atlas_templates"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
DIRECCIONES = ["down", "up", "right", "left", "diag_dr", "diag_ul", "diag_dl", "diag_ur"]  # la vuelta 0 es 'down' (la original)
VARIANTE = re.compile(r"^(foto(?:_g)?_\d+)_v(\d+)\.mp4$")


def es_variante(nombre):
    return bool(VARIANTE.match(nombre))


def nombre_variante(base, vuelta):
    return base if vuelta == 0 else base.replace(".mp4", f"_v{vuelta}.mp4")


def _fuentes(carpeta):
    origen = carpeta / "fotos_protagonista"
    fotos = sorted(f for f in origen.glob("*") if f.suffix.lower() in EXTS) if origen.exists() else []
    grandes, chicas = [], []
    for f in fotos:
        w, h = Image.open(f).size
        (grandes if w >= h and w >= 800 and h >= 600 else chicas).append(f)
    return grandes, chicas


def _ruta(carpeta, nombre):
    return carpeta / "clips" / "fotos" / nombre


def asegurar(carpeta, nombres):
    """Crea las variantes que falten. Devuelve los nombres que no se pudieron crear."""
    carpeta = pathlib.Path(carpeta).resolve()
    pendientes = [VARIANTE.match(n) for n in set(nombres) if es_variante(n) and not _ruta(carpeta, n).exists()]
    pendientes = [(m.group(1), int(m.group(2))) for m in pendientes]
    if not pendientes:
        return []
    grandes, chicas = _fuentes(carpeta)
    falta = []
    from zoompan_clip import make_zoompan
    chicas_ped = []
    for base, v in pendientes:
        n = int(base.rsplit("_", 1)[1])
        if base.startswith("foto_g_"):
            if n >= len(grandes):
                falta.append(f"{base}_v{v}.mp4"); continue
            with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
                Image.open(grandes[n]).convert("RGB").save(tmp.name, quality=95)
                make_zoompan(pathlib.Path(tmp.name), _ruta(carpeta, f"{base}_v{v}.mp4"), 7.0, direction=DIRECCIONES[v % 8])
        elif n < len(chicas):
            chicas_ped.append((n, v))
        else:
            falta.append(f"{base}_v{v}.mp4")
    if chicas_ped:
        _render_chicas(carpeta, chicas, chicas_ped)
    return falta


def _render_chicas(carpeta, chicas, pedidos):
    trabajo = carpeta / "_trabajo" / "seg_fotos_var"
    public = trabajo / "public"
    shutil.rmtree(trabajo, ignore_errors=True)
    public.mkdir(parents=True)
    info = []
    for n, f in enumerate(chicas):
        im = Image.open(f).convert("RGB"); im.thumbnail((1600, 1600)); im.save(public / f"f{n}.jpg", quality=92)
        info.append(dict(src=f"f{n}.jpg", w=im.width, h=im.height))
    inicio = zlib.crc32(carpeta.name.encode()) % 40
    escenas = [[info[n], info[(n + 1 + v) % len(info)]] for n, v in pedidos]
    ks = [n + inicio + 7 * v for n, v in pedidos]   # otro diseño (7 mod 4 = 3) y otro color
    shutil.copy2(TEMPLATES / "fotos_rotativas.tsx", trabajo)
    shutil.copy2(TEMPLATES / "_base" / "package.json", trabajo)
    (trabajo / "node_modules").symlink_to(TEMPLATES / "_base" / "node_modules")
    (trabajo / "index.tsx").write_text(
        'import React from "react";\nimport {Composition, Sequence, AbsoluteFill, registerRoot} from "remotion";\n'
        'import {FotoRotativa} from "./fotos_rotativas";\n'
        f"const E = {json.dumps(escenas)};\nconst K = {json.dumps(ks)};\n"
        "const C = () => <AbsoluteFill>{E.map((f, i) => <Sequence key={i} from={i * 150} durationInFrames={150}>"
        "<FotoRotativa fotos={f} k={K[i]} /></Sequence>)}</AbsoluteFill>;\n"
        f'registerRoot(() => <Composition id="C" component={{C}} durationInFrames={{{len(escenas) * 150}}} fps={{30}} width={{1920}} height={{1080}} />);\n')
    todo = trabajo / "todo.mp4"
    subprocess.run(["npx", "remotion", "render", "index.tsx", "C", str(todo), "--overwrite", "--muted", "--bundle-cache=false", "--scale=0.6666666666666666"],
                   cwd=trabajo, check=True, capture_output=True)
    for i, (n, v) in enumerate(pedidos):
        destino = _ruta(carpeta, f"foto_{n:04d}_v{v}.mp4")
        destino.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(i * 5), "-i", str(todo), "-frames:v", "150",
                        "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(destino)], check=True)
    shutil.rmtree(trabajo, ignore_errors=True)


if __name__ == "__main__":
    print(asegurar(sys.argv[1], sys.argv[2:]))
