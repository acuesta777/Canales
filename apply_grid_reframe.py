#!/usr/bin/env python3
"""
apply_grid_reframe.py — Reencuadra todos los clips de una carpeta con fondo cuadriculado.
Uso: python3 apply_grid_reframe.py <nicho>/<personaje>/
El clip queda centrado al 65% sobre fondo cuadriculado #f4f4f2 (1920x1080).
"""
import sys, pathlib, subprocess, shutil, tempfile

FC_FILTER = (
    "[0:v]scale=1248:702[cl_scaled];"
    "[cl_scaled]split[cl_a][cl_b];"
    "[cl_a]crop=392:52:845:30[logo];"
    "[logo]gblur=sigma=25[blurred];"
    "[cl_b][blurred]overlay=845:30[cl_nologio];"
    "[cl_nologio]split[cl1][cl2];"
    "[cl1]pad=1920:1080:336:189:0x0b0b0b,drawgrid=w=60:h=60:t=1:color=0x212121[bg];"
    "[bg][cl2]overlay=336:189[out]"
)

ROJO   = "\033[91m"
VERDE  = "\033[92m"
RESET  = "\033[0m"

def reframe(src: pathlib.Path, dst: pathlib.Path) -> bool:
    result = subprocess.run(
        [
            "/opt/homebrew/bin/ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
            "-i", str(src),
            "-filter_complex", FC_FILTER,
            "-map", "[out]",
            "-an",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
            str(dst),
        ],
        capture_output=True,
    )
    return result.returncode == 0

def main():
    if len(sys.argv) < 2:
        sys.exit("Uso: python3 apply_grid_reframe.py <nicho>/<personaje>/")

    folder = pathlib.Path(sys.argv[1])
    clips_dir = folder / "clips"
    if not clips_dir.exists():
        sys.exit(f"{ROJO}✗ No existe {clips_dir}{RESET}")

    clips = sorted(clips_dir.glob("clip_*.mp4"))
    if not clips:
        sys.exit(f"{ROJO}✗ Sin clips en {clips_dir} — ¿ya corrió clips.py?{RESET}")

    print(f"  Reencuadrando {len(clips)} clips con fondo cuadriculado...")
    ok = err = 0
    for clip in clips:
        tmp = clip.with_suffix(".reframe.mp4")
        if reframe(clip, tmp):
            shutil.move(str(tmp), str(clip))
            ok += 1
            print(f"  ✓ {clip.name}", flush=True)
        else:
            tmp.unlink(missing_ok=True)
            err += 1
            print(f"  {ROJO}✗ {clip.name}{RESET}", flush=True)

    print(f"\n  {VERDE}✓ {ok} clips reencuadrados{RESET}" + (f"  {ROJO}| {err} errores{RESET}" if err else ""))

if __name__ == "__main__":
    main()
