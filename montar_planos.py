#!/usr/bin/env python3
"""Monta un video con los clips del timeline (planos animados + Flow) y la locución.
Uso: python3 montar_planos.py <nicho>/<personaje>/ [salida.mp4]
Cada clip se ajusta al tiempo exacto de su frase (sin deriva); no lleva música ni efectos."""
import json, pathlib, subprocess, sys, tempfile

T = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else T / f"{T.name}_final.mp4"
if OUT.exists():
    sys.exit(f"Ya existe {OUT}: pasá otro nombre de salida para no pisarlo")
segs = json.loads((T / "05-montaje/timeline.json").read_text())["visual_timeline"]
rutas = [T / "03-imagenes" / (f"plano_animado_{s['segment_id']:02d}.mp4" if s["type"] == "plano_animado"
                              else f"flow_{s['segment_id']:04d}_zp.mp4") for s in segs]
faltan = [r.name for r in rutas if not r.exists()]
if faltan:
    sys.exit("Faltan clips: " + ", ".join(faltan))
with tempfile.TemporaryDirectory() as tmp:
    lista = []
    for i, (s, src) in enumerate(zip(segs, rutas)):
        fin = segs[i + 1]["start_seconds"] if i + 1 < len(segs) else s["end_seconds"]
        frames = round(fin * 30) - (round(s["start_seconds"] * 30) if i else 0)
        parte = pathlib.Path(tmp) / f"{i:04d}.mp4"
        # mismo color en todas las partes: si no, ffmpeg pierde frames al concatenar
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-an", "-vf",
            "scale=1920:1080:in_range=auto:out_range=tv:out_color_matrix=bt709,setsar=1,fps=30,"
            "tpad=stop_mode=clone:stop_duration=15,format=yuv420p,"
            "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709",
            "-frames:v", str(frames), "-c:v", "libx264", "-preset", "fast", "-crf", "19", str(parte)], check=True)
        lista.append(f"file '{parte}'")
    txt = pathlib.Path(tmp) / "lista.txt"
    txt.write_text("\n".join(lista))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-n", "-f", "concat", "-safe", "0", "-i", str(txt),
        "-i", str(T / f"{T.name}.mp3"), "-map", "0:v", "-map", "1:a", "-t", str(segs[-1]["end_seconds"]),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(OUT)], check=True)
print(f"✓ {OUT}")
