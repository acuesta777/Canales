#!/usr/bin/env python3
"""
render_fotos_protagonista.py — Anima fotos del protagonista con HyperFrames.

Composición: fondo cuadriculado oscuro, foto en recuadro centrado con borde blanco,
filtro B&W, slide de entrada desde izquierda o derecha (alternando), se detiene
en el centro. Duración: 5 segundos por clip.

Uso:
  python3 render_fotos_protagonista.py <nicho>/<personaje>/
"""

import sys, pathlib, subprocess, json

HF_DIR   = pathlib.Path(__file__).parent / "EpocaDeOro" / "foto-artista"
EXTS     = {".jpg", ".jpeg", ".png", ".webp", ".JPG", ".JPEG", ".PNG"}

VERDE   = "\033[92m"
ROJO    = "\033[91m"
NEGRITA = "\033[1m"
RESET   = "\033[0m"


def render_foto(foto_path: pathlib.Path, out_mp4: pathlib.Path, direction: str) -> bool:
    # Copiar foto a assets/current.jpg (HyperFrames no puede leer rutas absolutas del filesystem)
    asset = HF_DIR / "assets" / "current.jpg"
    subprocess.run(["cp", str(foto_path), str(asset)], check=True)

    variables = json.dumps({"photoSrc": "assets/current.jpg", "slideDir": direction})
    cmd = ["npx", "hyperframes", "render", ".", "--variables", variables, "-o", str(out_mp4.resolve())]
    r = subprocess.run(cmd, cwd=str(HF_DIR), capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        print(f"  {ROJO}✗ {r.stderr[-300:]}{RESET}")
        return False
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)

    folder    = pathlib.Path(sys.argv[1])
    fotos_dir = folder / "fotos_protagonista"
    out_dir   = folder / "clips" / "fotos"

    if not fotos_dir.exists():
        sys.exit(f"{ROJO}✗ No existe {fotos_dir}{RESET}")

    fotos = sorted(f for f in fotos_dir.iterdir() if f.suffix.lower() in {e.lower() for e in EXTS})
    if not fotos:
        sys.exit(f"{ROJO}✗ Sin imágenes en {fotos_dir}{RESET}")

    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{NEGRITA}{'='*60}")
    print(f"  RENDER FOTOS PROTAGONISTA — {folder.name}")
    print(f"  {len(fotos)} foto(s) → clips/fotos/foto_XXXX.mp4 (HyperFrames)")
    print(f"{'='*60}{RESET}\n")

    ok = 0
    for idx, foto in enumerate(fotos):
        direction = "left" if idx % 2 == 0 else "right"
        out_mp4   = out_dir / f"foto_{idx:04d}.mp4"
        dir_label = "← izq" if direction == "left" else "der →"
        print(f"[{idx:02d}] {foto.name}  {dir_label}", end="  ", flush=True)

        if render_foto(foto, out_mp4, direction):
            size_kb = out_mp4.stat().st_size // 1024
            print(f"{VERDE}✓ foto_{idx:04d}.mp4 ({size_kb} KB){RESET}")
            ok += 1
        else:
            print(f"{ROJO}✗ falló{RESET}")

    print(f"\n{NEGRITA}{VERDE}{'='*60}")
    print(f"  ✓ {ok}/{len(fotos)} clips en clips/fotos/")
    print(f"{'='*60}{RESET}")


if __name__ == "__main__":
    main()
