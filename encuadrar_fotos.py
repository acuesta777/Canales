#!/usr/bin/env python3
"""encuadrar_fotos.py <carpeta> — Revisa las fotos de fotos_protagonista/ con detección de caras (Apple Vision).
Deja SOLO fotos con UNA cara dominante (sin collages ni fotos con otra persona de igual tamaño) en fotos_buenas.json, y guarda en
fotos_encuadradas/ una copia recortada con la cara CENTRADA, para que ningún plano (recuadro, polaroid, post-it)
la corte aunque la foto original la tenga a un lado. generar_clips_remotion.py usa esas copias."""
import sys, json, subprocess, shutil
from pathlib import Path
from PIL import Image

AQUI = Path(__file__).parent
EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif")


def main(carpeta):
    c = Path(carpeta)
    fotos = [f for f in sorted((c / "fotos_protagonista").glob("*")) if f.suffix.lower() in EXT]
    tmp = c / "_trabajo" / "caras_tmp"
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    m = {}
    for i, f in enumerate(fotos):
        t = tmp / f"{i}.jpg"
        Image.open(f).convert("RGB").save(t); m[str(t)] = f
    r = subprocess.run(["swift", str(AQUI / "caras_todas.swift")] + list(m), capture_output=True, text=True)
    caras = json.loads(r.stdout)
    salida = c / "fotos_encuadradas"
    shutil.rmtree(salida, ignore_errors=True); salida.mkdir()
    buenas = []
    for t, f in m.items():
        cs = caras.get(t, [])
        im = Image.open(f).convert("RGB"); W, H = im.size
        cs = sorted(cs, key=lambda b: -b[2])
        if not cs or (len(cs) > 1 and cs[0][2] < 2 * cs[1][2]):
            print(f"✗ {f.name[:40]}: {len(cs)} caras sin una dominante"); continue
        x, y, w, h = cs[0]
        if w < 0.07:
            print(f"✗ {f.name[:40]}: cara muy chica"); continue
        cx, cy, fw, fh = (x + w / 2) * W, (y + h / 2) * H, w * W, h * H
        cw = min(2 * min(cx, W - cx), W)
        if cw < max(500, 1.7 * fw):
            print(f"✗ {f.name[:40]}: cara pegada al borde"); continue
        ch = min(H, cw / 1.3)
        x0 = cx - cw / 2
        y0 = min(max(min(cy - ch * 0.42, y * H - 0.45 * fh), 0), H - ch)     # aire arriba: la cabeza entera
        im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).save(salida / (f.name + ".jpg"), quality=93)
        buenas.append(f.name); print(f"✓ {f.name[:40]}  cara {w:.2f}×{h:.2f}")
    (c / "fotos_buenas.json").write_text(json.dumps(buenas, ensure_ascii=False, indent=1))
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{len(buenas)}/{len(fotos)} fotos aptas")


if __name__ == "__main__":
    main(sys.argv[1])
