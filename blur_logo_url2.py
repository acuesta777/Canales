#!/usr/bin/env python3
"""
blur_logo_url2.py — Aplica blur al logo top-right de los clips de jf34MPC2vYs.

Detecta clips con ese video ID en el nombre y aplica boxblur
a la región superior derecha (últimos ~30% ancho, primeros ~18% alto).
"""
import pathlib, subprocess, sys, shutil

CLIPS_DIR = pathlib.Path("riqueza/nicolasito_maduro/clips")
VIDEO_ID  = "jf34MPC2vYs"

# Región del logo (top-right): x=1050, y=0, w=870, h=195 para 1920x1080
# Se detecta dinámicamente con ffprobe
BLUR_STRENGTH = 25

def get_resolution(clip):
    r = subprocess.run([
        "ffprobe", "-v", "quiet", "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=p=0", str(clip)
    ], capture_output=True, text=True)
    if r.returncode != 0:
        return 1920, 1080
    parts = r.stdout.strip().split(",")
    return int(parts[0]), int(parts[1])

def blur_clip(src: pathlib.Path, dst: pathlib.Path):
    w, h = get_resolution(src)
    # Logo ocupa top-right: ~38% ancho, ~18% alto
    bw = int(w * 0.38)
    bh = int(h * 0.18)
    bx = w - bw
    by = 0
    # ffmpeg filter: split, blur the region, overlay
    vf = (
        f"[0:v]split[a][b];"
        f"[a]crop={bw}:{bh}:{bx}:{by},boxblur={BLUR_STRENGTH}[blurred];"
        f"[b][blurred]overlay={bx}:{by}[out]"
    )
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-filter_complex", vf,
        "-map", "[out]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-c:a", "aac", "-b:a", "128k",
        str(dst)
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0

def main():
    clips = sorted(CLIPS_DIR.glob(f"*{VIDEO_ID}*.mp4"))
    if not clips:
        # También puede que ya hayan sido renombrados por shuffle
        # Intentar buscar por todos los clips y procesar solo los de esa URL
        print(f"No se encontraron clips con ID {VIDEO_ID} en nombre.")
        print("Los clips pueden haber sido shuffleados ya. Nada que hacer.")
        return

    print(f"Clips a blurear: {len(clips)}")
    ok = 0
    for clip in clips:
        tmp = clip.with_suffix(".blur_tmp.mp4")
        print(f"  Blureando {clip.name}...", end=" ", flush=True)
        if blur_clip(clip, tmp):
            shutil.move(str(tmp), str(clip))
            print("OK")
            ok += 1
        else:
            if tmp.exists(): tmp.unlink()
            print("ERROR")
    print(f"\nCompletado: {ok}/{len(clips)} clips blureados")

if __name__ == "__main__":
    main()
