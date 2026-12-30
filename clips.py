#!/usr/bin/env python3
"""
CLIPS — Descarga un video de YouTube y genera clips de duración variable reordenados.
Uso: python3 clips.py <youtube_url> <carpeta_personaje>

Flujo:
  1. Descarga el video con yt-dlp
  2. Corta en clips con duración INDIVIDUAL aleatoria 3–7s por clip (no uniforme)
  3. Detecta y recorta cambios bruscos al inicio/fin de cada clip
  4. Reordena con Fisher-Yates + derangement garantizado
  5. Guarda en <carpeta_personaje>/clips/ como 1.mp4, 2.mp4...
"""

import sys, os, re, glob, json, random, subprocess, pathlib

# ================== CONFIG ==================
# Cada clip tiene su propia duración aleatoria individual (3–7s)
# Una duración única por ejecución sigue siendo una firma detectable:
# todos los clips miden exactamente lo mismo → Content ID los alinea por timestamp
CLIP_DUR_MIN = 3.0   # segundos mínimos por clip
CLIP_DUR_MAX = 7.0   # segundos máximos por clip
SCENE_THRESHOLD  = 0.35     # detección de cortes bruscos (medio)
SCENE_MARGIN     = 0.15     # segundos a recortar alrededor del corte
MIN_CLIP_DUR     = 1.5      # clips más cortos que esto se eliminan
YT_FORMAT        = "bestvideo[ext=mp4][height>=720]+bestaudio[ext=m4a]/bestvideo[ext=mp4][height>=480]+bestaudio[ext=m4a]/bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"

# Paths de herramientas
YTDLP   = "/opt/homebrew/bin/yt-dlp"
FFMPEG  = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"

# Fallback Intel
if not pathlib.Path(YTDLP).exists():
    YTDLP = "/usr/local/bin/yt-dlp"
if not pathlib.Path(FFMPEG).exists():
    FFMPEG = "/usr/local/bin/ffmpeg"
if not pathlib.Path(FFPROBE).exists():
    FFPROBE = "/usr/local/bin/ffprobe"

# ================== HELPERS ==================
def run(cmd, check=True, capture=False):
    kwargs = dict(check=check)
    if capture:
        kwargs["capture_output"] = True
        kwargs["text"] = True
    return subprocess.run(cmd, **kwargs)

def check_tools():
    for tool, path in [("yt-dlp", YTDLP), ("ffmpeg", FFMPEG), ("ffprobe", FFPROBE)]:
        if not pathlib.Path(path).exists():
            print(f"ERROR: {tool} no encontrado en {path}")
            print(f"  Instala con: brew install {tool.replace('yt-dlp','yt-dlp') if 'yt' in tool else tool}")
            sys.exit(1)

# ================== PASO 1: DESCARGA ==================
def _hasta():
    """Prueba de 5 min: solo se usan los primeros N segundos del video de referencia (CLIPS_HASTA, 0 = todo)."""
    return int(os.environ.get("CLIPS_HASTA") or 0)


def download_video(url, tmp_dir):
    print(f"[DESCARGA] URL: {url}")
    SEC = ["--download-sections", f"*0-{_hasta()}", "--force-keyframes-at-cuts"] if _hasta() else []
    if SEC:
        print(f"[DESCARGA] Prueba: solo los primeros {_hasta()} s del video")
        tmp_dir = tmp_dir / f"prueba_{_hasta()}s"      # carpeta aparte: el video completo de iCloud/yt no se confunde con el recorte
        tmp_dir.mkdir(exist_ok=True)

    # Obtener el nombre exacto del archivo ANTES de descargar
    r = run([YTDLP, "--no-playlist", "--get-filename",
             "-o", "%(title)s.%(ext)s", url], capture=True, check=False)
    expected_name = r.stdout.strip() if r.returncode == 0 else None
    # Normalizar extensión a mp4
    if expected_name and not expected_name.endswith(".mp4"):
        expected_name = pathlib.Path(expected_name).stem + ".mp4"

    out_template = str(tmp_dir / "%(title)s.%(ext)s")

    # Intento 1: cookies de Brave + cliente web
    print("[DESCARGA] Intento 1: cookies Brave + web...")
    cmd = [
        YTDLP, "--no-playlist", *SEC,
        "--cookies-from-browser", "brave",
        "--extractor-args", "youtube:player_client=web",
        "-f", YT_FORMAT,
        "--merge-output-format", "mp4",
        "-o", out_template,
        url,
    ]
    result = run(cmd, check=False)
    if result.returncode != 0:
        print("[DESCARGA] Intento 2: tv_embedded (sin PO Token)...")
        cmd2 = [
            YTDLP, "--no-playlist", *SEC,
            "--extractor-args", "youtube:player_client=tv_embedded",
            "-f", YT_FORMAT,
            "--merge-output-format", "mp4",
            "-o", out_template,
            url,
        ]
        result2 = run(cmd2, check=False)
        if result2.returncode != 0:
            print("[DESCARGA] Intento 3: web_creator con cookies Brave...")
            cmd3 = [
                YTDLP, "--no-playlist", *SEC,
                "--cookies-from-browser", "brave",
                "--extractor-args", "youtube:player_client=web_creator,web",
                "-f", YT_FORMAT,
                "--merge-output-format", "mp4",
                "-o", out_template,
                url,
            ]
            result3 = run(cmd3, check=False)
            if result3.returncode != 0:
                print("[DESCARGA] Intento 4: formato best fallback con Brave...")
                cmd4 = [
                    YTDLP, "--no-playlist", *SEC,
                    "--cookies-from-browser", "brave",
                    "-f", "best",
                    "-o", out_template,
                    url,
                ]
                run(cmd4, check=True)

    # Buscar el archivo por nombre exacto primero, luego por el más reciente
    if expected_name:
        exact = tmp_dir / expected_name
        if exact.exists():
            print(f"[DESCARGA] ✓ Video: {exact.name}")
            return exact

    # Fallback: el MP4 más reciente de la carpeta
    mp4s = sorted(tmp_dir.glob("*.mp4"), key=lambda x: x.stat().st_mtime, reverse=True)
    if not mp4s:
        print("ERROR: No se encontró ningún mp4 después de la descarga.")
        sys.exit(1)
    video_path = mp4s[0]
    print(f"[DESCARGA] ✓ Video: {video_path.name}")
    return video_path

# ================== PASO 2: CORTAR CLIPS ==================
def cut_clips(video_path, clips_dir, vid_id="vid"):
    """Corta el video en clips con duración INDIVIDUAL aleatoria (3–7s cada uno).
    Cada clip tiene su propio tiempo de corte calculado antes de llamar a ffmpeg,
    eliminando la firma temporal uniforme que Content ID usa para alinear fragmentos."""

    # Obtener duración total
    r = run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nokey=1:noprint_wrappers=1", str(video_path)],
            capture=True, check=True)
    total_dur = float(r.stdout.strip())
    if _hasta():
        total_dur = min(total_dur, _hasta())      # prueba: se corta solo el comienzo del video
    print(f"[CORTE] Duración total del video: {total_dur:.1f}s ({total_dur/60:.1f} min)")

    # Generar puntos de corte con duración aleatoria individual por clip
    cut_points = []  # lista de (start, end) en segundos
    pos = 0.0
    while pos < total_dur - CLIP_DUR_MIN:
        dur = round(random.uniform(CLIP_DUR_MIN, CLIP_DUR_MAX), 2)
        end = min(pos + dur, total_dur)
        if end - pos >= CLIP_DUR_MIN:
            cut_points.append((pos, end))
        pos = end

    if not cut_points:
        print("[CORTE] ⚠️  Video demasiado corto para cortar.")
        return []

    import tele_referencia      # tramos que ya traen un televisor dibujado: fuera (el televisor es un marco nuestro con cupo)
    tele = tele_referencia.segundos(video_path, clips_dir.parent, _hasta() or None)
    limpios = [c for c in cut_points if not tele_referencia.hay(tele, *c)]
    if limpios:
        cut_points = limpios

    tope = int(os.environ.get("CLIPS_MAX") or 0)     # prueba corta: solo los clips que hacen falta, repartidos por todo el video
    if tope and len(cut_points) > tope:
        n = len(cut_points)
        cut_points = [cut_points[random.randrange(i * n // tope, max((i + 1) * n // tope, i * n // tope + 1))] for i in range(tope)]
        print(f"[CORTE] Prueba corta: solo {tope} clips (de {n} posibles), repartidos por todo el video")
    durs = [e - s for s, e in cut_points]
    print(f"[CORTE] Generando {len(cut_points)} clips con duraciones individuales: "
          f"mín={min(durs):.2f}s máx={max(durs):.2f}s promedio={sum(durs)/len(durs):.2f}s")

    p = vid_id
    import clip_texto      # logo (y subtítulos, si el video los trae) tapados al cortar: los clips ya salen limpios hasta en el dashboard
    carpeta_v = clips_dir.parent
    try:
        filtro = clip_texto.filtro_referencia(video_path, carpeta_v)
    except Exception as e:
        print(f"[CORTE] ⚠ sin tapar logo/subtítulos ({str(e)[:80]})")
        filtro = None
    from concurrent.futures import ThreadPoolExecutor      # 4 ffmpeg a la vez (el Mac tiene 10 núcleos); mismos cortes y mismos nombres

    def cortar(item):
        i, (start, end) = item
        out = clips_dir / f"__{p}_seg_{i:06d}.mp4"
        run([
            FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
            "-ss", str(start),
            "-to", str(end),
            "-i", str(video_path),
            *(["-filter_complex", filtro, "-map", "[o]"] if filtro else []),
            "-an",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
            "-threads", "2",
            "-avoid_negative_ts", "make_zero",
            "-reset_timestamps", "1",
            str(out),
        ], check=True)
        if filtro:
            try:
                clip_texto.tapar_en_sitio(out, video_path, carpeta_v)
            except Exception:
                pass
        return out

    with ThreadPoolExecutor(4) as ex:
        segs = list(ex.map(cortar, enumerate(cut_points)))

    print(f"[CORTE] ✓ {len(segs)} clips generados con duraciones variables")

    # Shuffle inmediato — Fisher-Yates + derangement
    n = len(segs)
    perm = list(range(n))
    for i in range(n - 1, 0, -1):
        j = random.randint(0, i)
        perm[i], perm[j] = perm[j], perm[i]
    for _ in range(50):
        fixed = [i for i in range(n) if perm[i] == i]
        if not fixed:
            break
        for i in fixed:
            swap = random.choice([x for x in range(n) if x != i])
            perm[i], perm[swap] = perm[swap], perm[i]

    for i, f in enumerate(segs):
        f.rename(clips_dir / f"__{p}_rnd_{i:06d}.mp4")
    rnds = sorted(clips_dir.glob(f"__{p}_rnd_*.mp4"))
    for new_pos in range(n):
        rnds[perm[new_pos]].rename(clips_dir / f"__{p}_shuf_{new_pos:06d}.mp4")
    for i, f in enumerate(sorted(clips_dir.glob(f"__{p}_shuf_*.mp4"))):
        f.rename(clips_dir / f"__{p}_done_{i:06d}.mp4")
    print(f"[CORTE] ✓ Clips shuffleados (Fisher-Yates + derangement)")

    segs = sorted(clips_dir.glob(f"__{p}_done_*.mp4"))
    return segs

# ================== PASO 3: RECORTAR CORTES BRUSCOS ==================
def trim_scene_cuts(clips_dir, vid_id="vid"):
    print(f"[TRIM] Detectando cortes bruscos (threshold={SCENE_THRESHOLD})...")
    p = vid_id
    segs = sorted(clips_dir.glob(f"__{p}_done_*.mp4"))
    trimmed = 0

    for clip in segs:
        # Duración del clip
        r = run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nokey=1:noprint_wrappers=1", str(clip)],
                capture=True, check=False)
        try:
            cd = float(r.stdout.strip())
        except Exception:
            continue
        if cd < MIN_CLIP_DUR * 2:
            continue

        # Detectar escenas
        filter_str = f"movie={clip},select=gt(scene\\,{SCENE_THRESHOLD})"
        p = run([FFPROBE, "-v", "error", "-show_frames", "-select_streams", "v",
                 "-show_entries", "frame=best_effort_timestamp_time",
                 "-of", "json", "-f", "lavfi", filter_str],
                capture=True, check=False)
        scene_times = []
        try:
            for fr in json.loads(p.stdout).get("frames", []):
                t = fr.get("best_effort_timestamp_time")
                if t:
                    scene_times.append(float(t))
        except Exception:
            continue

        ts, te = 0.0, cd
        early = [t for t in scene_times if 0.05 < t < 1.5]
        if early:
            ts = max(early) + SCENE_MARGIN
        late = [t for t in scene_times if t > cd - 1.5]
        if late:
            te = min(late) - SCENE_MARGIN

        if ts == 0.0 and te == cd:
            continue
        if (te - ts) < MIN_CLIP_DUR or ts >= te:
            continue

        out = clip.parent / clip.name.replace(f"__{p}_done_", f"__{p}_trim_")
        res = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
                   "-i", str(clip),
                   "-ss", str(ts), "-to", str(te),
                   "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-an",
                   str(out)],
                  capture=True, check=False)
        if res.returncode == 0 and out.exists():
            out.replace(clip)
            trimmed += 1

    print(f"[TRIM] ✓ {trimmed} clips con cortes bruscos recortados")

# ================== PASO 4: RENOMBRAR ==================
def rename_sequential(clips_dir, vid_id="vid"):
    p = vid_id
    segs = sorted(clips_dir.glob(f"__{p}_done_*.mp4"))
    if not segs:
        print("ERROR: No se encontraron segmentos para renombrar.")
        sys.exit(1)

    # Usar prefijo vid_id para evitar colisiones entre procesos paralelos
    for i, f in enumerate(segs, 1):
        f.rename(clips_dir / f"__tmp__{i:06d}.mp4")
    tmps = sorted(clips_dir.glob("__tmp__*.mp4"))
    for i, f in enumerate(tmps, 1):
        f.rename(clips_dir / f"{vid_id}_{i:06d}.mp4")

    # Registrar fuente en manifiesto para validación posterior
    manifest_path = clips_dir / "clips_sources.json"
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
        except Exception:
            manifest = {}
    manifest[vid_id] = len(tmps)
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"[RENAME] ✓ {len(tmps)} clips → {vid_id}_XXXXXX.mp4 (fuentes registradas: {list(manifest.keys())})")

    return len(tmps)

# ================== PASO 5: SHUFFLE + DERANGEMENT ==================
def shuffle_clips(clips_dir, n=None):
    # Incluye TODOS los clips con nombre vid_id_XXXXXX.mp4 o clip_XXXXXX.mp4
    files = [f for f in clips_dir.glob("*.mp4")
             if not f.name.startswith("__") and re.search(r"_\d{6}\.mp4$", f.name)]
    n = len(files)
    print(f"[SHUFFLE] Reordenando {n} clips combinados (Fisher-Yates + derangement)...")
    if n <= 1:
        return

    perm = list(range(n))
    # Fisher-Yates
    for i in range(n - 1, 0, -1):
        j = random.randint(0, i)
        perm[i], perm[j] = perm[j], perm[i]
    # Derangement: corregir posiciones fijas
    for _ in range(50):
        fixed = [i for i in range(n) if perm[i] == i]
        if not fixed:
            break
        for i in fixed:
            swap = random.choice([x for x in range(n) if x != i])
            perm[i], perm[swap] = perm[swap], perm[i]

    # Renombrar a __tmp__
    for i, f in enumerate(files):
        f.rename(clips_dir / f"__tmp__{i:06d}.mp4")
    tmps = sorted(clips_dir.glob("__tmp__*.mp4"))

    # Aplicar permutación → __ord__
    for new_pos in range(n):
        tmps[perm[new_pos]].rename(clips_dir / f"__ord__{new_pos:06d}.mp4")

    # Renombrar __ord__ → clip_XXXXXX.mp4 (formato estándar post-shuffle)
    for i, f in enumerate(sorted(clips_dir.glob("__ord__*.mp4"))):
        f.rename(clips_dir / f"clip_{i:06d}.mp4")

    print(f"[SHUFFLE] ✓ Clips reordenados")

# ================== MAIN ==================
def main():
    if len(sys.argv) < 3:
        print("Uso: python3 clips.py <youtube_url> <carpeta_personaje>")
        sys.exit(1)

    url         = sys.argv[1]
    char_folder = pathlib.Path(sys.argv[2])

    if not char_folder.is_dir():
        print(f"ERROR: No existe la carpeta: {char_folder}")
        sys.exit(1)

    clips_dir = char_folder / "clips"
    clips_dir.mkdir(exist_ok=True)

    check_tools()

    # Extraer video ID de la URL para prefijo único — evita colisiones entre procesos paralelos
    vid_id_match = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    vid_id = vid_id_match.group(1) if vid_id_match else f"vid{random.randint(1000,9999)}"

    # Solo limpiar temporales de ESTE proceso (prefijo único), nunca tocar los de otros procesos
    for f in clips_dir.glob(f"__{vid_id}_*.mp4"):
        f.unlink()

    # Descargar en iCloud Drive/yt/
    icloud_yt = pathlib.Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/yt"
    icloud_yt.mkdir(parents=True, exist_ok=True)
    video_path = download_video(url, icloud_yt)

    cut_clips(video_path, clips_dir, vid_id)

    trim_scene_cuts(clips_dir, vid_id)
    n = rename_sequential(clips_dir, vid_id)
    shuffle_clips(clips_dir)

    print(f"\n✓ Listo: {n} clips (duraciones variables {CLIP_DUR_MIN}–{CLIP_DUR_MAX}s) en {clips_dir}")

if __name__ == "__main__":
    main()
