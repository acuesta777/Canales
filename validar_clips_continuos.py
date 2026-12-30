#!/usr/bin/env python3
"""
validar_clips_continuos.py — detecta clips visualmente similares consecutivos en el pool.

Uso:
  python3 validar_clips_continuos.py riqueza/maria_gabriela_chavez_v5/
  python3 validar_clips_continuos.py riqueza/maria_gabriela_chavez_v5/ --fix   # auto-swap
  python3 validar_clips_continuos.py riqueza/maria_gabriela_chavez_v5/ --threshold 8

Compara frames adyacentes usando pHash manual (PIL puro, sin numpy ni imagehash).
Umbral por defecto: 10 (0=idéntico, >15=diferente).
"""

import sys, json, pathlib, subprocess, tempfile, os, argparse
from PIL import Image


# ── pHash manual con PIL puro ──────────────────────────────────────────────────

def phash(img: Image.Image, hash_size: int = 8) -> int:
    """Perceptual hash: resize a hash_size×hash_size DCT-aprox vía PIL."""
    # Paso 1: escalar a hash_size*4 × hash_size*4 en gris
    size = hash_size * 4
    img = img.convert("L").resize((size, size), Image.LANCZOS)
    pixels = list(img.getdata())

    # Paso 2: DCT 1D simplificado fila×columna (aproximación rápida)
    # Usamos la media de bloques 4×4 como coeficientes de baja frecuencia
    coeffs = []
    for row in range(hash_size):
        for col in range(hash_size):
            block = []
            for r in range(4):
                for c in range(4):
                    block.append(pixels[(row * 4 + r) * size + (col * 4 + c)])
            coeffs.append(sum(block) / 16)

    avg = sum(coeffs) / len(coeffs)
    bits = [1 if v >= avg else 0 for v in coeffs]
    h = 0
    for b in bits:
        h = (h << 1) | b
    return h


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


# ── Extracción de frame central ────────────────────────────────────────────────

def extract_frame(clip_path: pathlib.Path, tmp_dir: str) -> Image.Image | None:
    out = os.path.join(tmp_dir, "frame.jpg")
    # Extraer frame al 50% de duración
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", str(clip_path)],
        capture_output=True, text=True
    )
    dur = 2.5  # default
    try:
        info = json.loads(r.stdout)
        for s in info.get("streams", []):
            if s.get("codec_type") == "video":
                dur = float(s.get("duration", 5)) / 2
                break
    except Exception:
        pass

    res = subprocess.run(
        ["ffmpeg", "-y", "-ss", str(dur), "-i", str(clip_path),
         "-vframes", "1", "-q:v", "5", out],
        capture_output=True
    )
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        return None
    try:
        return Image.open(out).copy()
    except Exception:
        return None


# ── Núcleo ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("carpeta")
    parser.add_argument("--threshold", type=int, default=10,
                        help="Distancia Hamming máxima para considerar 'similar' (def=10)")
    parser.add_argument("--fix", action="store_true",
                        help="Auto-swap: intercambia el segundo clip con el siguiente diferente")
    args = parser.parse_args()

    carpeta = pathlib.Path(args.carpeta)
    meta_path = carpeta / "metadata.json"

    if not meta_path.exists():
        print("✗ No hay metadata.json en", carpeta); sys.exit(1)

    meta = json.loads(meta_path.read_text())
    order = meta.get("clips_order", [])
    if not order:
        print("✗ clips_order vacío"); sys.exit(1)

    clips_dir = carpeta / "clips"
    fotos_dir = clips_dir / "fotos"

    def resolve(name: str) -> pathlib.Path:
        # Buscar en clips/fotos/ primero, luego en clips/
        for d in [fotos_dir, clips_dir]:
            p = d / name
            if p.exists():
                return p
        return clips_dir / name  # fallback

    print(f"{'='*60}")
    print(f"  VALIDADOR CLIPS CONTINUOS — {carpeta.name}")
    print(f"  {len(order)} clips en pool | umbral Hamming ≤ {args.threshold}")
    print(f"{'='*60}")

    problemas = []

    with tempfile.TemporaryDirectory() as tmp:
        cache: dict[str, int | None] = {}  # name → phash

        def get_hash(name: str) -> int | None:
            if name in cache:
                return cache[name]
            path = resolve(name)
            if not path.exists():
                cache[name] = None
                return None
            img = extract_frame(path, tmp)
            if img is None:
                cache[name] = None
                return None
            h = phash(img)
            cache[name] = h
            return h

        print(f"  Calculando hashes ({len(order)} clips)...")
        hashes = []
        for i, name in enumerate(order):
            h = get_hash(name)
            hashes.append(h)
            if (i + 1) % 50 == 0:
                print(f"  {i+1}/{len(order)}...")

        print(f"  Comparando pares adyacentes...")
        for i in range(len(order) - 1):
            h1, h2 = hashes[i], hashes[i + 1]
            if h1 is None or h2 is None:
                continue
            dist = hamming(h1, h2)
            if dist <= args.threshold:
                problemas.append({
                    "pos": i,
                    "clip_a": order[i],
                    "clip_b": order[i + 1],
                    "dist": dist,
                })

    print()
    if not problemas:
        print(f"  ✅ Sin pares similares consecutivos (umbral {args.threshold})")
        sys.exit(0)

    print(f"  ⚠ {len(problemas)} par(es) similares encontrados:\n")
    for p in problemas:
        print(f"  Pos {p['pos']:03d}–{p['pos']+1:03d}  dist={p['dist']:2d}  "
              f"{p['clip_a']}  ↔  {p['clip_b']}")

    if not args.fix:
        print(f"\n  Usá --fix para auto-swap. {len(problemas)} problema(s).")
        sys.exit(1)

    # ── Auto-fix: swap clip_b con el primer clip adelante que sea diferente ──
    print(f"\n  Aplicando swaps...")
    new_order = list(order)
    fixed = 0
    for p in sorted(problemas, key=lambda x: x["pos"], reverse=True):
        i = p["pos"] + 1  # posición del clip_b a mover
        h_prev = phash_from_cache(new_order[i - 1], cache) if i > 0 else None
        # Buscar el primer clip adelante que sea diferente
        swapped = False
        for j in range(i + 1, min(i + 30, len(new_order))):
            hj = phash_from_cache(new_order[j], cache)
            if hj is None or h_prev is None:
                continue
            if hamming(h_prev, hj) > args.threshold:
                new_order[i], new_order[j] = new_order[j], new_order[i]
                print(f"  ✓ Swap pos {i} ({new_order[j]}) ↔ pos {j} ({new_order[i]})")
                fixed += 1
                swapped = True
                break
        if not swapped:
            print(f"  ⚠ No se encontró reemplazo para pos {i} ({new_order[i]})")

    meta["clips_order"] = new_order
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"\n  ✓ metadata.json actualizado — {fixed} swap(s) aplicado(s)")
    sys.exit(0 if fixed == len(problemas) else 1)


def phash_from_cache(name: str, cache: dict) -> int | None:
    return cache.get(name)


if __name__ == "__main__":
    main()
