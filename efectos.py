"""Un zumbido cuando algo entra a la pantalla (cada plano animado). Rotan los de assets/sfx/zumbidos/
(si está vacía, assets/sfx/sfx_whoosh.mp3). El orden cambia en cada video."""
import json, random, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SFX = Path(__file__).resolve().parent / "assets" / "sfx"
VOLUMEN = {"whoosh": 0.30}


def momentos(data, dur):
    """[(segundo, efecto)] a partir del timeline."""
    from generar_clips_remotion import golpes_cinetica
    tiempos = []
    for s in data.get("visual_timeline", []):
        if s.get("type") != "plano_animado":
            continue
        # en la tipografía cinética suena con cada palabra; en los demás, al entrar el plano
        golpes = golpes_cinetica(s) if s.get("atlas_id") == "#10" else [0]
        tiempos += [s["start_seconds"] + g for g in golpes]
    return sorted((t, "whoosh") for t in tiempos if t < dur - 0.5)


def poner(carpeta, video):
    carpeta, video = Path(carpeta).resolve(), Path(video).resolve()
    ruta = carpeta / "05-montaje" / "timeline.json"
    if not ruta.exists():
        return 0
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", str(video)]))
    lista = momentos(json.loads(ruta.read_text(encoding="utf-8")), dur)
    if not lista:
        return 0
    zumbidos = sorted((SFX / "zumbidos").glob("*.mp3")) or [SFX / "sfx_whoosh.mp3"]
    random.Random(carpeta.name).shuffle(zumbidos)  # mismo orden al re-renderizar, distinto en cada video
    cmd, grafo, mezcla = ["ffmpeg", "-y", "-v", "error", "-i", str(video)], [], "[0:a]"
    for k, sonido in enumerate(zumbidos):
        usos = [t for i, (t, _e) in enumerate(lista) if i % len(zumbidos) == k]
        cmd += ["-i", str(sonido)]
        if not usos:
            continue
        ramas = "".join(f"[z{k}_{i}]" for i in range(len(usos)))
        grafo.append(f"[{k + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={VOLUMEN['whoosh']},asplit={len(usos)}{ramas}")
        for i, t in enumerate(usos):
            grafo.append(f"[z{k}_{i}]adelay={int(t * 1000)}:all=1[d{k}_{i}]")
            mezcla += f"[d{k}_{i}]"
    grafo.append(f"{mezcla}amix=inputs={mezcla.count('[')}:duration=first:normalize=0,alimiter=limit=0.84:level=false[a]")
    salida = video.with_name(video.stem + "_sfx.mp4")
    subprocess.run(cmd + ["-filter_complex", ";".join(grafo), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(salida)], check=True)
    salida.replace(video)
    return len(lista)
