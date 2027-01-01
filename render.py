#!/usr/bin/env python3
"""
RENDER — Concatena clips con efectos TV + audio y renderiza el video final.
Uso: python3 render.py /ruta/carpeta/personaje/

Efectos por clip:
  - Flip horizontal aleatorio (50%)
  - Zoom 4%
  - Grano de película (noise estilo TV)
  - Variación sutil de brillo/saturación

Imágenes animadas (opcional):
  - imagenes/1.mp4, 2.mp4... → se insertan en timestamps fijos del CSV
  - imagenes_web/1.mp4, 2.mp4... → pool de relleno general, se intercalan
    cada IMG_WEB_INTERVAL clips entre los clips del video (rotación aleatoria)
  - Si no hay ninguna carpeta de imágenes, renderiza solo con clips.
"""

import sys, re, csv, math, random, itertools, subprocess, pathlib, tempfile, os

# ── Auto-redirect Arco 9 (Dinastía) ─────────────────────────────────────────
# Si la carpeta tiene subcarpeta bloques/ es un video Arco 9 — render_dinastia.py
# es el script correcto. render.py no tiene slot_dur por sección ni -t en apply_effects.
if len(sys.argv) >= 2:
    _carpeta = pathlib.Path(sys.argv[1])
    if __name__ == "__main__":   # lista maestra del pipeline: sin pasos marcados no hay render
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        from pasos import exigir
        exigir(_carpeta, sys.argv)
    if (_carpeta / "bloques").is_dir():
        _rd = pathlib.Path(__file__).parent / "render_dinastia.py"
        print(f"[render.py] Arco 9 detectado → redirigiendo a render_dinastia.py")
        os.execv(sys.executable, [sys.executable, str(_rd)] + sys.argv[1:])
    if (_carpeta / "05-montaje" / "prueba_cola").exists():   # comparar cola y paso a paso: mismos recortes, color y velocidad
        import random
        random.seed(_carpeta.resolve().name.removesuffix("_cola"))
# ─────────────────────────────────────────────────────────────────────────────

FFMPEG  = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
if not pathlib.Path(FFMPEG).exists():
    FFMPEG  = "/usr/local/bin/ffmpeg"
    FFPROBE = "/usr/local/bin/ffprobe"

ZOOM        = 1.04
NOISE       = 9
FLIP_CHANCE = 0.5
IMAGE_DUR   = 6.0     # duración fija de cada imagen animada
IMG_WEB_INTERVAL = 4  # insertar 1 imagen web cada N clips de video
LUFS_OBJETIVO = -14.0  # volumen final recomendado para YouTube

def run(cmd, check=True, capture=False):
    return subprocess.run(cmd, check=check,
                          capture_output=capture, text=capture)

def filtro_volumen(entradas, grafo, etiqueta):
    """Mide la mezcla y devuelve el filtro que la lleva a LUFS_OBJETIVO.
    Es una ganancia pareja (voz y música suben igual) más un limitador para los picos."""
    args = [FFMPEG, "-hide_banner", "-nostats", "-nostdin"]
    for e in entradas:
        args += ["-i", str(e)]
    medir = (grafo + ";" if grafo else "") + f"[{etiqueta}]ebur128=framelog=quiet[medido]"
    r = run(args + ["-filter_complex", medir, "-map", "[medido]", "-f", "null", "-"], capture=True)
    valores = re.findall(r"I:\s*(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    if not valores or float(valores[-1]) <= -60:
        print("  ⚠ No pude medir el volumen: se deja como está")
        return "anull"
    ganancia = max(-6.0, min(12.0, LUFS_OBJETIVO - float(valores[-1])))
    print(f"Volumen    : {valores[-1]} LUFS → {LUFS_OBJETIVO:.0f} LUFS ({ganancia:+.1f} dB)")
    return f"volume={ganancia:.2f}dB,alimiter=limit=0.84:level=false,aresample=48000"

def get_duration(path):
    r = run([FFPROBE, "-v", "error",
             "-show_entries", "format=duration",
             "-of", "default=nokey=1:noprint_wrappers=1",
             str(path)], capture=True)
    return float(r.stdout.strip())

def ts_to_sec(t):
    """MM:SS o HH:MM:SS a segundos float."""
    parts = [float(p) for p in str(t).strip().split(":")]
    if len(parts) == 3:
        return parts[0]*3600 + parts[1]*60 + parts[2]
    return parts[0]*60 + parts[1]

def _tapar(src):
    """Timeline nuevo: el clip de YouTube va con la marca de agua y los subtítulos quemados tapados con blur."""
    p = pathlib.Path(src)
    if p.parent.name == "clips" and (p.parent.parent / "05-montaje" / "tramos.json").exists() and not p.name.startswith(("foto_", "collage_")):
        import clip_texto
        return clip_texto.limpiar(p)
    return src


def _sin_letras(src):
    """Solo se pone en espejo un clip donde no se lee ninguna letra (si no, el texto sale al revés)."""
    import clip_texto
    return clip_texto.puede_voltear(src)


def apply_effects(src, dst, flip, fps=None, width=None, height=None):
    src = _tapar(src)
    flip = flip and _sin_letras(src)
    # Velocidad: ±1-2% aleatorio (imperceptible, rompe huellas temporales)
    speed = random.uniform(0.98, 1.02)
    pts = f"setpts={1/speed:.4f}*PTS"

    # Crop asimétrico: recortar 1-3% de cada lado de forma distinta
    cl = random.randint(1, 3)   # left
    cr = random.randint(1, 3)   # right
    ct = random.randint(1, 3)   # top
    cb = random.randint(1, 3)   # bottom
    # Zoom + crop simétrico primero, luego crop asimétrico
    crop_asym = (
        f"scale=iw*{ZOOM}:ih*{ZOOM},"
        f"crop=iw/{ZOOM}:ih/{ZOOM},"
        f"crop=iw-{cl+cr}:ih-{ct+cb}:{cl}:{ct},"
        f"scale=trunc((iw+{cl+cr})/2)*2:trunc((ih+{ct+cb})/2)*2"   # dimensiones pares siempre
    )

    filters = [crop_asym, pts]
    if flip:
        filters.append("hflip")
    br = random.uniform(-0.03, 0.03)
    sat = random.uniform(0.92, 1.08)
    filters.append(f"eq=brightness={br:.3f}:saturation={sat:.3f}")
    # Normalizar resolución y fps al final para que el concat no mezcle timebases
    if width and height:
        filters.append(f"scale={width}:{height}:force_original_aspect_ratio=disable")
    if fps:
        filters.append(f"fps={fps}")
    run([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(src),
        "-vf", ",".join(filters),
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p", "-an",
        "-y", str(dst)
    ])

def apply_effects_recycled(src, dst, flip):
    """Clip reciclado: transformaciones agresivas para evadir Content ID."""
    speed = random.uniform(0.96, 1.04)
    pts = f"setpts={1/speed:.4f}*PTS"
    # Crop más agresivo: lados opuestos al clip original
    cl = random.randint(4, 8)
    cr = random.randint(8, 14)
    ct = random.randint(4, 8)
    cb = random.randint(8, 14)
    crop_asym = (
        f"scale=iw*{ZOOM}:ih*{ZOOM},"
        f"crop=iw/{ZOOM}:ih/{ZOOM},"
        f"crop=iw-{cl+cr}:ih-{ct+cb}:{cl}:{ct},"
        f"scale=trunc((iw+{cl+cr})/2)*2:trunc((ih+{ct+cb})/2)*2"
    )
    filters = [crop_asym, pts]
    # Siempre hflip en reciclados — opuesto al original
    # (si se lee alguna letra no se voltea en ningún sentido: el texto saldría al revés)
    if _sin_letras(src):
        filters.append("hflip")
        # vflip aleatorio 30% — cambia composición radicalmente
        if random.random() < 0.30:
            filters.append("vflip")
    # Hue shift ±8° — cambia el fingerprint de color
    hue = random.uniform(-8, 8)
    br  = random.uniform(-0.08, 0.08)
    sat = random.uniform(0.80, 1.20)
    filters.append(f"hue=h={hue:.1f}")
    filters.append(f"eq=brightness={br:.3f}:saturation={sat:.3f}")
    # Blur leve 0-0.5px — distorsiona el hash perceptual
    if random.random() < 0.50:
        filters.append("gblur=sigma=0.4")
    run([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(src),
        "-vf", ",".join(filters),
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p", "-an",
        "-y", str(dst)
    ])

def strip_and_trim(src, dst, duration, width=None, height=None, fps=None):
    """Re-encodea imagen animada sin audio, recorta a 'duration' segundos.
    fps debe ser el racional EXACTO de los clips (ej. "30000/1001") para que
    el timebase del clip de imagen coincida con el de los clips normales.
    NO usar -video_track_timescale: causa mismatch con el timebase de apply_effects."""
    vf_parts = []
    if width and height:
        vf_parts.append(f"scale={width}:{height}:force_original_aspect_ratio=disable")
    if fps:
        vf_parts.append(f"fps={fps}")
    vf = ",".join(vf_parts) if vf_parts else "null"
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(src),
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
        "-pix_fmt", "yuv420p", "-an",
        "-y", str(dst)
    ]
    run(cmd)

def load_canal_config(char_folder):
    """Lee _config/<nicho>.json. El nicho es el directorio padre de char_folder."""
    import json as _json
    nicho      = __import__('nombres').nicho(char_folder)
    base_dir   = char_folder.parent.parent
    config_path = base_dir / "_config" / f"{nicho}.json"
    if config_path.exists():
        return _json.loads(config_path.read_text(encoding="utf-8"))
    return {}

def load_timeline_inserts(char_folder):
    """Lee 05-montaje/timeline.json + 03-imagenes/.
    El prefijo del clip (flow_ o img_) se toma de _config/<nicho>.json:
      harvester.default_source == "flow"  → flow_{:04d}_zp.mp4
      cualquier otro valor               → img_{:04d}.mp4
    Siempre intenta el prefijo del config primero; si no existe, prueba el otro.
    """
    timeline_f = char_folder / "05-montaje" / "timeline.json"
    img_dir    = char_folder / "03-imagenes"
    if not timeline_f.exists():
        return []
    import json as _json
    cfg    = load_canal_config(char_folder)
    source = cfg.get("harvester", {}).get("default_source", "img")
    # Mapa source → prefijo de archivo en 03-imagenes/
    PREFIX = {"flow": "flow", "higgsfield": "hf", "ia": "img", "img": "img"}
    primary_prefix   = PREFIX.get(source, "img")
    secondary_prefix = "flow" if primary_prefix != "flow" else "img"

    data     = _json.loads(timeline_f.read_text(encoding="utf-8"))
    segments = data.get("visual_timeline", [])
    result   = []
    for seg in segments:
        seg_id  = seg.get("segment_id", 0)
        start_s = seg.get("start_seconds", 0)
        dur     = seg.get("duration", seg.get("end_seconds", start_s + 6) - start_s)

        # plano_animado: se manejan aparte — no como sync inserts
        if seg.get("type") == "plano_animado":
            continue

        # seg_id puede ser int (1) o string ('flow_0001')
        if isinstance(seg_id, str) and '_' in seg_id:
            _num = seg_id.split('_')[-1]  # '0001'
            _id_fmt = _num
        else:
            _id_fmt = f"{int(seg_id):04d}"
        primary   = img_dir / f"{primary_prefix}_{_id_fmt}_zp.mp4"
        secondary = img_dir / f"{secondary_prefix}_{_id_fmt}_zp.mp4"
        if not secondary.exists():
            secondary = img_dir / f"img_{_id_fmt}.mp4"
        clip_path = primary if primary.exists() else secondary
        if clip_path.exists():
            result.append((start_s, clip_path, round(dur, 3)))
    result.sort(key=lambda x: x[0])
    return result


def load_sync(char_folder):
    """Lee *_sync.csv y retorna lista de (seg_secs, path_mp4_absoluta) ordenada por tiempo.
    Siempre busca el MP4 pre-convertido (.mp4) junto al JPG original."""
    csv_path = next(char_folder.glob("*_sync.csv"), None)
    if not csv_path:
        return []
    result = []
    used_files = set()
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                t = ts_to_sec(row["seg_inicio"])
                fuente = row["fuente"].strip()
                archivo = row["archivo"].strip()
                # Buscar MP4 pre-convertido primero, fallback a JPG original
                base = char_folder / fuente / pathlib.Path(archivo).stem
                mp4_path = base.with_suffix(".mp4")
                jpg_path = char_folder / fuente / archivo
                path = mp4_path if mp4_path.exists() else jpg_path
                if not path.exists():
                    print(f"  ⚠️  Archivo no encontrado: {path}")
                    continue
                key = f"{fuente}/{archivo}"
                if key in used_files:
                    print(f"  ⚠️  Imagen duplicada en sync CSV: {key} — se omite repetición")
                    continue
                used_files.add(key)
                result.append((t, path))
            except Exception as e:
                print(f"  ⚠️  Error en sync CSV: {e}")
    return sorted(result, key=lambda x: x[0]), used_files

def load_web_pool(char_folder, sync_used_files):
    """
    Carga el pool de imágenes de relleno en orden de prioridad:
    1. imagenes_web/ (excluyendo las ya usadas en sync)
    2. frames_extraidos/ del video
    Devuelve lista de paths MP4, sin repeticiones, mezclada aleatoriamente.
    Cada imagen se usa como máximo UNA vez.
    """
    pool = []
    
    # 1. imagenes_web/ no usadas en sync
    web_dir = char_folder / "imagenes_web"
    if web_dir.exists():
        for f in sorted(web_dir.glob("*.mp4")):
            key_jpg = f"imagenes_web/{f.stem}.jpg"
            key_mp4 = f"imagenes_web/{f.name}"
            if key_jpg not in sync_used_files and key_mp4 not in sync_used_files:
                pool.append(f)
    
    # 2. frames_extraidos/
    frames_dir = char_folder / "frames_extraidos"
    if frames_dir.exists():
        for f in sorted(frames_dir.glob("*.mp4")):
            pool.append(f)
    
    random.shuffle(pool)
    return pool  # lista finita — cada imagen se usa exactamente una vez

def load_inserts(char_folder, char_name, n_imagenes):
    """Retorna lista de (segundos_float, indice_1based) desde CSV prompts, filtrada por imágenes disponibles."""
    csv_path = char_folder / f"{char_name}_prompts.csv"
    if not csv_path.exists():
        return []
    result = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            if i > n_imagenes:
                break
            try:
                ts_col = row.get("seg_inicio") or row.get("timestamp") or ""
                result.append((ts_to_sec(ts_col), i))
            except Exception:
                pass
    return sorted(result)

def shuffled_cycle(n, ordered=False):
    """Generador que entrega (índice, is_recycled).
    Primera pasada completa: is_recycled=False.
    Ciclos siguientes: is_recycled=True (clips reciclados, al final del video).
    Si ordered=True respeta el orden 0..n-1 sin mezclar (cuando el usuario ordenó en el dashboard)."""
    indices = list(range(n))
    if not ordered:
        random.shuffle(indices)
    last_yielded = -1
    first_pass = True
    while True:
        for idx, i in enumerate(indices):
            if not ordered and i == last_yielded and n > 1:
                swap = (idx + 1) % len(indices)
                indices[idx], indices[swap] = indices[swap], indices[idx]
                i = indices[idx]
            yield (i, not first_pass)
            last_yielded = i
        last_end = last_yielded
        first_pass = False
        if not ordered:
            random.shuffle(indices)
            if indices[0] == last_end and n > 1:
                indices[0], indices[-1] = indices[-1], indices[0]

def check_clips_coverage(audio_dur, clip_dur, n_clips):
    """
    Retorna (necesarios, disponibles, deficit_pct).
    deficit_pct = qué % del material falta (0 si hay suficiente).
    """
    needed = math.ceil(audio_dur / clip_dur)
    if n_clips >= needed:
        return needed, n_clips, 0.0
    deficit_pct = (needed - n_clips) / needed
    return needed, n_clips, deficit_pct


def build_timeline(audio_dur, clip_durs, inserts, web_pool=None, sync_inserts=None, ordered=False, plano_animado_blocks=None):
    """
    Construye lista de segmentos. Cada imagen del pool se usa máximo UNA vez.
    tipos: 'clip' | 'img' | 'web' (path absoluta) | 'sync' (path absoluta)
    """
    timeline = []
    pos = 0.0
    pending_csv  = list(inserts)
    pending_sync = list(sync_inserts or [])
    _pa_blocks   = sorted(plano_animado_blocks or [], key=lambda x: x[0])
    clip_gen = shuffled_cycle(len(clip_durs), ordered=ordered)

    def _in_pa_block(t):
        """Devuelve (clip_path, dur_restante) si t cae dentro de un bloque plano_animado."""
        for (t0, t1, cp) in _pa_blocks:
            if t0 <= t < t1:
                return cp, t1 - t
        return None, 0

    # Pool finito — cada imagen aparece exactamente 1 vez
    web_iter = iter(web_pool) if web_pool else iter([])
    next_web = next(web_iter, None)
    clips_since_web = 0

    def next_fixed_event(pos=None):
        """Timestamp del próximo evento de tiempo fijo (sync, img CSV o plano_animado)."""
        t = None
        if pending_sync:
            t = pending_sync[0][0]
        if pending_csv:
            t_csv = pending_csv[0][0]
            t = t_csv if t is None else min(t, t_csv)
        # Incluir inicio de bloques plano_animado para truncar clips del pool
        if pos is not None:
            for (t0, t1, _cp) in _pa_blocks:
                if t0 > pos:
                    t = t0 if t is None else min(t, t0)
                    break
        return t

    def cap_dur(dur, pos, remaining):
        """Trunca cualquier segmento para que termine EXACTO en el próximo evento fijo."""
        nf = next_fixed_event(pos)
        if nf is not None and pos < nf < pos + dur:
            dur = nf - pos
        return min(dur, remaining)

    MIN_SEG = 2.5  # ningún segmento puede durar menos — evita cortes bruscos

    while pos < audio_dur - 0.05:
        remaining = audio_dur - pos

        # Plano animado: reemplaza el flujo YT completo en su rango de tiempo
        pa_clip, pa_dur = _in_pa_block(pos)
        if pa_clip:
            dur = min(pa_dur, remaining)
            timeline.append(("sync", pa_clip, round(dur, 3)))
            pos += dur
            continue

        # Anti-corte-brusco: si falta menos de MIN_SEG para el próximo evento fijo,
        # el evento entra AHORA (un poco antes) en vez de meter un segmento de 1s
        nf = next_fixed_event()
        entra_ya = not _pa_blocks and nf is not None and (nf - pos) < MIN_SEG  # con planos, inicios exactos

        # Sync: imagen sincronizada con guion (prioridad máxima, timestamp exacto)
        if pending_sync and (pos >= pending_sync[0][0] - 0.05 or
                             (entra_ya and nf == pending_sync[0][0])):
            entry = pending_sync.pop(0)
            t_insert, img_path = entry[0], entry[1]
            clip_dur = entry[2] if len(entry) > 2 else IMAGE_DUR
            dur = cap_dur(clip_dur, pos, remaining)
            timeline.append(("sync", img_path, dur))
            pos += dur
            continue

        # CSV prompts: imagen IA en timestamp fijo
        if pending_csv and (pos >= pending_csv[0][0] - 0.05 or
                            (entra_ya and nf == pending_csv[0][0])):
            t_insert, img_idx = pending_csv.pop(0)
            dur = cap_dur(IMAGE_DUR, pos, remaining)
            timeline.append(("img", img_idx, dur))
            pos += dur
            continue

        # Relleno: cada IMG_WEB_INTERVAL clips, si quedan imágenes disponibles
        if next_web is not None and clips_since_web >= IMG_WEB_INTERVAL:
            dur = cap_dur(IMAGE_DUR, pos, remaining)
            timeline.append(("web", next_web, dur))
            pos += dur
            clips_since_web = 0
            next_web = next(web_iter, None)  # avanza — nunca repite
            continue

        # Clip del video — también se trunca en el próximo evento fijo
        ci, is_recycled = next(clip_gen)
        flip = random.random() < FLIP_CHANCE
        dur = cap_dur(clip_durs[ci], pos, remaining)
        _nf = next_fixed_event(pos)
        if _nf is not None and _nf > pos:  # hueco entre eventos fijos: partes iguales, sin esquirlas de 2 s
            import huecos as _hu
            _p = min(_hu.pieza(_nf - pos, _nf), _nf - pos)
            dur = _p if clip_durs[ci] * 1.4 >= _p else clip_durs[ci]  # un clip algo corto se ralentiza (máx. 1,4×)
            if _nf - pos - dur < 2.5 and _nf - pos - dur > 0.05:
                dur = _nf - pos
        seg_type = "recycled_clip" if is_recycled else "clip"
        timeline.append((seg_type, ci, dur, flip))
        pos += dur
        clips_since_web += 1

    return timeline

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 render.py /ruta/carpeta/personaje/ [--preview SEGUNDOS]")
        sys.exit(1)

    char_folder  = pathlib.Path(sys.argv[1])
    clips_dir    = char_folder / "clips"
    imagenes_dir = char_folder / "imagenes"

    # ── Flags --preview y --canal ───────────────────────────────────────────
    preview_secs = None
    canal_destino = None
    for i, arg in enumerate(sys.argv[2:]):
        if arg == "--preview" and i + 3 < len(sys.argv):
            preview_secs = float(sys.argv[i + 3])
        elif arg.startswith("--preview="):
            preview_secs = float(arg.split("=", 1)[1])
        elif arg.startswith("--canal="):
            canal_destino = arg.split("=", 1)[1]
        elif arg == "--canal" and i + 2 < len(sys.argv[2:]):
            canal_destino = sys.argv[i + 3]

    # ── Candado antidesmonetización (los borradores --baja / --preview no se publican) ──
    if preview_secs is None and "--baja" not in sys.argv:
        import checklist_monetizacion
        checklist_monetizacion.exigir(char_folder)

    # ── Chequeo footage aprobado ────────────────────────────────────────────
    meta_path = char_folder / "metadata.json"
    if meta_path.exists():
        import json as _json
        _meta    = _json.loads(meta_path.read_text(encoding="utf-8"))
        _footage = _meta.get("footage", {})
        if _footage:
            # Arco 9 (Dinastía): aprobados.json es la fuente de verdad del dashboard
            _aprobados_path = char_folder / "05-montaje" / "aprobados.json"
            _aprobados_keys = set()
            if _aprobados_path.exists():
                _aprobados_data = _json.loads(_aprobados_path.read_text(encoding="utf-8"))
                if isinstance(_aprobados_data, dict):
                    # formato timeline_approval: {"fuente":"flow","approved_ids":[1,2,...]}
                    _ids = _aprobados_data.get("approved_ids", [])
                    _aprobados_keys = {f"flow_{i:04d}_zp.mp4" for i in _ids}
                elif isinstance(_aprobados_data, list):
                    _aprobados_keys = {pathlib.Path(e["file"]).name for e in _aprobados_data if e.get("type") == "flow" and e.get("file")}
            _pendientes = [
                c for c, v in _footage.items()
                if v.get("estado") == "pendiente" and c not in _aprobados_keys
            ]
            _errores    = [c for c, v in _footage.items() if v.get("estado") == "error"]
            if _pendientes:
                print(f"\n⛔ RENDER BLOQUEADO — {len(_pendientes)} imagen(s) sin aprobar:")
                for c in _pendientes[:5]:
                    print(f"   · {c}")
                print(f"\n   Abrí el dashboard: http://localhost:5001/aprobar/{sys.argv[1]}")
                print(f"   Aprobá las imágenes y volvé a lanzar el render.\n")
                sys.exit(1)
            if _errores:
                print(f"⚠  {len(_errores)} imagen(s) con error — se omitirán en el render.")

    # ── Audio ──────────────────────────────────────────────────────────────
    mp3s = sorted([f for f in char_folder.glob("*.mp3") if "_test" not in f.name and "_src" not in f.name and not f.name.startswith("_")])
    if not mp3s:
        print("ERROR: No encontré ningún .mp3 en la carpeta"); sys.exit(1)
    audio_file = mp3s[0]
    char_name  = audio_file.stem
    audio_dur  = get_duration(audio_file)
    _mp = char_folder / "metadata.json"  # "render_hasta": segundos para un ejemplo parcial
    if not preview_secs and _mp.exists():
        preview_secs = __import__("json").loads(_mp.read_text(encoding="utf-8")).get("render_hasta")
    if preview_secs:
        audio_dur = min(audio_dur, preview_secs)

    # ── Música de fondo (opcional) ─────────────────────────────────────────
    # Prioridad: 1) musica.mp3 local en carpeta del video
    #            2) banco centralizado _musica_banco/<nicho>/ con rotación anti-repetición
    music_file = None
    local_candidates = [
        char_folder / "musica.mp3",
        char_folder / "musica_v1.mp3",
    ]
    for candidate in local_candidates:
        if candidate.exists():
            music_file = candidate
            break

    if not music_file:   # re-render del mismo video: conserva SU pista (no re-sortea ni gasta turnos del banco)
        _mt = char_folder / "05-montaje" / "musica.txt"
        if _mt.exists() and pathlib.Path(_mt.read_text().strip()).exists():
            music_file = pathlib.Path(_mt.read_text().strip())
    if not music_file:
        try:
            import sys as _sys
            _sys.path.insert(0, str(pathlib.Path(__file__).parent))
            from musica_banco import get_musica_para_render
            # Inferir nicho desde la ruta: Canales/<nicho>/<personaje>/
            _nicho = __import__('nombres').nicho(char_folder)
            if not canal_destino and meta_path.exists():   # el canal sale del metadata (canal_yt) si no se pasó por línea de comandos
                canal_destino = __import__("json").loads(meta_path.read_text(encoding="utf-8")).get("canal_yt")
            _banco_path = get_musica_para_render(_nicho, canal=canal_destino)
            if _banco_path and _banco_path.exists():
                music_file = _banco_path
        except Exception as _e:
            pass  # Sin música si el banco falla — no bloquear el render

    _sj = char_folder / "sonido.json"   # apagado desde «Crear video»
    sonido = __import__("json").loads(_sj.read_text(encoding="utf-8")) if _sj.exists() else {}
    if sonido.get("musica") is False:
        music_file = None
        (char_folder / "05-montaje" / "musica.txt").unlink(missing_ok=True)
        print("Música     : apagada (sonido.json)")
    if music_file:
        print(f"Música     : {music_file.name} (banco: {music_file.parent.name}) — mezcla a -20dB en loop")
        (char_folder / "05-montaje").mkdir(exist_ok=True)   # para que el proyecto de CapCut lleve la misma pista
        (char_folder / "05-montaje" / "musica.txt").write_text(str(music_file.resolve()), encoding="utf-8")

    # ── Clips (respetar orden del dashboard; excluir rechazados) ──────────────
    import json as _json
    _rejected_yt = set()
    _clips_order  = []
    if meta_path.exists():
        _meta_full   = _json.loads(meta_path.read_text(encoding="utf-8"))
        # rejected_yt_clips = marcados como rechazados
        # deleted_yt_clips  = borrados físicamente desde el dashboard
        _rejected_yt = {k for k, v in _meta_full.get("rejected_yt_clips", {}).items() if v == "rechazado"}
        _rejected_yt |= set(_meta_full.get("deleted_yt_clips", {}).keys())
        _clips_order = _meta_full.get("clips_order", [])
    if _rejected_yt:
        print(f"ℹ️  Excluyendo {len(_rejected_yt)} clips rechazados desde dashboard")
    def _clip_num(f):
        m = re.search(r"(\d+)", f.stem)
        return int(m.group(1)) if m else 0
    _fotos_dir = clips_dir / "fotos"
    _all_clip_files = {f.name: f for f in list(clips_dir.glob("*.mp4")) + list(clips_dir.glob("google/*.mp4")) + list(clips_dir.glob("yt/*.mp4")) + (list(_fotos_dir.glob("*.mp4")) if _fotos_dir.exists() else [])
                       if re.search(r"\d+", f.stem) and f.name not in _rejected_yt}
    # ⛔ REGLA DURA (2026-12-22): el render usa SOLO lo que quedó aprobado en el dashboard (metadata.clips_order).
    # Nada de rellenar, reordenar, saltar clips ni reciclar. Si no cuadra, se detiene y avisa.
    if not _clips_order:
        print("⛔ RENDER BLOQUEADO: no hay orden aprobado en el dashboard (clips_order vacío). "
              "Aprueba en el dashboard; el render no rellena por su cuenta."); sys.exit(1)
    _faltan = [n for n in _clips_order if n not in _all_clip_files]
    if _faltan:
        print(f"⛔ RENDER BLOQUEADO: {len(_faltan)} clip(s) del orden aprobado no existen o están rechazados "
              f"(el render no los salta porque correría todo lo demás): {_faltan[:5]}"); sys.exit(1)
    # Respetar EXACTAMENTE el orden del dashboard — sin agregar clips extra
    clips = [_all_clip_files[n] for n in _clips_order]
    print(f"ℹ️  Orden clips: respetando dashboard ({len(clips)} clips)")
    if not clips:
        print("ERROR: No encontré clips en clips/"); sys.exit(1)
    clip_dur = get_duration(clips[0])

    # ── Verificar cobertura de clips vs audio ─────────────────────────────
    needed, available, deficit_pct = check_clips_coverage(audio_dur, clip_dur, len(clips))
    if deficit_pct > 0:
        print(f"ℹ️  Clips insuficientes ({deficit_pct*100:.0f}% de déficit estimado) — se verificará con el timeline real; el render NO recicla (regla dura)")

    # ── Imágenes animadas (opcionales) ────────────────────────────────────
    imagenes_dir.mkdir(exist_ok=True)  # siempre crear la carpeta
    imagenes = []
    if imagenes_dir.exists():
        imagenes = sorted(
            [f for f in imagenes_dir.glob("*.mp4") if re.fullmatch(r"\d+\.mp4", f.name)],
            key=lambda x: int(x.stem)
        )

    # ── Imágenes web (relleno general) ────────────────────────────────────
    imagenes_web_dir = char_folder / "imagenes_web"
    imagenes_web = []
    if imagenes_web_dir.exists():
        imagenes_web = sorted(
            [f for f in imagenes_web_dir.glob("*.mp4") if re.fullmatch(r"\d+\.mp4", f.name)],
            key=lambda x: int(x.stem)
        )

    inserts = load_inserts(char_folder, char_name, len(imagenes))
    sync_result = load_sync(char_folder)
    if sync_result:
        sync_inserts, sync_used_files = sync_result
    else:
        sync_inserts, sync_used_files = [], set()

    # timeline.json — flow inserts (imágenes IA/Pexels)
    timeline_inserts = load_timeline_inserts(char_folder)
    if timeline_inserts:
        print(f"Timeline   : {len(timeline_inserts)} imágenes desde timeline.json (Pexels/IA)")
        sync_inserts = sorted(sync_inserts + timeline_inserts, key=lambda x: x[0])

    # Marco de las imágenes de Flow: fondo que cambia, recuadro de tamaño variable y etiqueta arriba (marco_flow.py / enmarcar_flow.py)
    MARCOS = {}
    MARCO_TODO, MARCO_IDX, _SPECS = False, {}, iter(())
    try:
        MARCO_YT = bool(__import__("json").loads((char_folder / "metadata.json").read_text(encoding="utf-8")).get("marco_yt"))
    except Exception:
        MARCO_YT = False

    def _web_va_enmarcada(p):
        """Imágenes web: 80 % dentro de marco; el 20 % sin marco solo si es una foto grande (≥1000×700 y ≥50 KB). Una foto chica siempre va en marco."""
        import hashlib
        orig = next((q for q in (p.with_suffix(".jpg"), p.with_suffix(".jpeg"), p.with_suffix(".png"), p.with_suffix(".webp")) if q.exists()), None)
        grande = False
        if orig:
            try:
                from PIL import Image
                w, h = Image.open(orig).size
                grande = w >= 1000 and h >= 700 and orig.stat().st_size >= 50 * 1024
            except Exception:
                grande = False
        if not grande:
            return True
        return int(hashlib.md5(p.name.encode()).hexdigest(), 16) % 10 < 8
    try:
        import enmarcar_flow, marco_flow
        if enmarcar_flow.activo(char_folder):
            MARCOS = enmarcar_flow.preparar(char_folder, print)
            print(f"Marco Flow : {len(MARCOS)} imágenes de Flow con marco, fondo y etiqueta (se apaga con marco_flow: false en metadata.json)")
            MARCO_TODO = True       # además: clips de YT (siempre) e imágenes web (80 %) en marco, con fondo/color/estilo distinto
            import marcos
            _SPECS = iter(marcos.para_video(char_folder, "web", 900)[::-1])      # desde el final: el principio ya lo usan las cards
    except Exception as _ex:
        print(f"⚠ Marco Flow desactivado: {str(_ex)[:200]}")

    # plano_animado — clips Remotion que reemplazan el flujo YT en su rango de tiempo
    plano_animado_blocks = []
    tl_path = char_folder / "05-montaje" / "timeline.json"
    if tl_path.exists():
        import json as _json2
        _tl = _json2.loads(tl_path.read_text())
        for seg in _tl.get("visual_timeline", []):
            if seg.get("type") in ("plano_animado", "imagen_web", "imagen_real_x"):
                cp = seg.get("clip_path") or str(char_folder / "03-imagenes" / f"plano_animado_{seg.get('segment_id', 0):02d}.mp4")
                if cp and pathlib.Path(cp).exists():
                    start_s = seg.get("start_seconds", 0)
                    dur     = seg.get("duration", seg.get("end_seconds", start_s + 8) - start_s)
                    plano_animado_blocks.append((start_s, start_s + dur, pathlib.Path(cp)))
        if plano_animado_blocks:
            print(f"Plano anim : {len(plano_animado_blocks)} clips Remotion reemplazando flujo YT")

    # Pool de relleno: imagenes_web + frames_extraidos, sin repeticiones, sin las ya usadas en sync
    web_pool = load_web_pool(char_folder, sync_used_files)
    if web_pool:
        print(f"Pool relleno: {len(web_pool)} imágenes únicas (web + frames) · cada {IMG_WEB_INTERVAL} clips")

    out_file = (char_folder / (f"{char_name}_preview.mp4" if preview_secs else f"{char_name}_final.mp4")).resolve()

    if not preview_secs and out_file.exists() and (char_folder / "05-montaje" / "prueba_cola").exists():      # la versión manual no se pisa: esta es la de la cola
        out_file = out_file.with_name(f"{char_name}_final_cola.mp4")

    print(f"Personaje  : {char_name}")
    print(f"Audio      : {audio_file.name} ({audio_dur/60:.1f} min)")
    print(f"Clips      : {len(clips)} disponibles ({clip_dur:.1f}s c/u)")
    if imagenes:
        print(f"Imágenes   : {len(imagenes)} · {len(inserts)} inserciones en timestamps del CSV")
    else:
        print(f"Imágenes   : ninguna — modo solo clips")
    if sync_inserts:
        print(f"Sync guion : {len(sync_inserts)} imágenes sincronizadas con narración")
    print(f"Salida     : {out_file.name}")
    print("-" * 50)

    # ── Construir timeline ────────────────────────────────────────────────
    print("Midiendo duración real de cada clip...")
    clip_durs = [get_duration(c) for c in clips]
    timeline = build_timeline(audio_dur, clip_durs, inserts, web_pool=web_pool, sync_inserts=sync_inserts, ordered=bool(_clips_order), plano_animado_blocks=plano_animado_blocks)
    if plano_animado_blocks:  # con planos, el video sale card por card igual que el dashboard
        from dashboard import app, BASE_DIR
        try:      # las imágenes web ya llevan su marco desde que existe la card (igual que en el dashboard)
            import enmarcar_flow as _ef
            _ef.enmarcar_web(char_folder, print)
            _ef.enmarcar_flow_cards(char_folder, print)
        except Exception as _e:
            print(f"⚠ marco de imágenes web: {str(_e)[:100]}")
        rel = char_folder.resolve().relative_to(BASE_DIR.resolve())
        cards = app.test_client().get(f"/api/render_preview/{rel}").get_json()["segments"]
        idx = {c.name: i for i, c in enumerate(clips)}
        timeline = []
        for n, card in enumerate(cards):
            fin = cards[n + 1]["t_start"] if n + 1 < len(cards) else min(card["t_end"], audio_dur)
            dur = round(fin - (card["t_start"] if n else 0), 3)
            if dur < 0.05:
                continue
            if card["type"] == "yt_clip":
                if MARCO_TODO and MARCO_YT:
                    MARCO_IDX[len(timeline) + 1] = "yt"          # solo si metadata marco_yt: true; el «YT en collage» ya trae su propio marco y el YT normal va a pantalla completa
                timeline.append(("clip", idx[card["clip"]], dur, random.random() < FLIP_CHANCE))
            else:
                p = char_folder / (card.get("clip_rel") or f"03-imagenes/{card['clip']}")
                if not p.exists():
                    sys.exit(f"Falta el archivo de una card: {p}")
                if MARCO_TODO and card.get("web") and not (p.parent / "_sin_marco" / (p.name + ".json")).exists() and _web_va_enmarcada(p):
                    MARCO_IDX[len(timeline) + 1] = "web"
                timeline.append(("sync", p, dur))
        print(f"Cards      : {len(timeline)} (mismo orden y tiempos que el dashboard)")
    n_clips_in_tl    = sum(1 for s in timeline if s[0] == "clip")
    n_recycled_in_tl = sum(1 for s in timeline if s[0] == "recycled_clip")
    if n_recycled_in_tl:
        print(f"⛔ RENDER BLOQUEADO: faltan {n_recycled_in_tl} clips en el orden aprobado del dashboard y el render tendría que reciclar/rellenar. "
              "Regla dura: el render no mete nada por su cuenta. Completa esos huecos en el dashboard y vuelve a aprobar."); sys.exit(1)
    n_imgs_in_tl     = sum(1 for s in timeline if s[0] == "img")
    n_web_in_tl      = sum(1 for s in timeline if s[0] == "web")
    n_sync_in_tl     = sum(1 for s in timeline if s[0] == "sync")
    if n_web_in_tl:
        print(f"⛔ RENDER BLOQUEADO: el render iba a meter {n_web_in_tl} imágenes de relleno que no están en el dashboard. "
              "Regla dura: solo se renderiza lo aprobado en el dashboard."); sys.exit(1)
    print(f"Timeline   : {len(timeline)} segmentos ({n_clips_in_tl} clips + {n_recycled_in_tl} reciclados + {n_imgs_in_tl} imgs CSV + {n_web_in_tl} imgs relleno + {n_sync_in_tl} imgs sync)")

    # Guardar orden real de clips usado en el render (para validar vs dashboard)
    import json as _json
    _render_order = [clips[s[1]].name for s in timeline if s[0] in ("clip", "recycled_clip")]
    _render_order_path = char_folder / "render_used_order.json"
    _render_order_path.write_text(_json.dumps({
        "clips_order_dashboard": _clips_order,
        "clips_used_render": _render_order,
        "total_clips": len(_render_order),
        "recycled_start": n_clips_in_tl,
    }, indent=2, ensure_ascii=False))

    # Obtener resolución y fps del primer clip procesado (referencia para imágenes)
    ref_info = run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,r_frame_rate",
                    "-of", "csv=p=0", str(clips[0])], capture=True)
    ref_parts = ref_info.stdout.strip().split(",")
    ref_w, ref_h, ref_fps_raw = ref_parts[0], ref_parts[1], ref_parts[2]
    ref_w, ref_h = int(ref_w), int(ref_h)
    if plano_animado_blocks:  # los planos son 720p: no bajar el video a la resolución del relleno
        ref_w, ref_h = 1280, 720
    if "--baja" in sys.argv:  # borrador rápido para revisar; no pisa el video bueno
        ref_w, ref_h = 640, 360
        out_file = out_file.with_name(out_file.stem + "_baja.mp4")
    # Usar el racional EXACTO (ej. "30000/1001") — NO redondear a decimal,
    # el concat descarta frames si los timebases no coinciden exactamente
    ref_fps = ref_fps_raw

    with tempfile.TemporaryDirectory(prefix="render_") as tmp:
        tmp_dir = pathlib.Path(tmp)
        processed_clips = {}  # cache: clip_index → path procesado

        concat_lines = []
        print(f"\nProcesando segmentos... (clips: {ref_w}x{ref_h} @ {ref_fps}fps)")

        for i, seg in enumerate(timeline, 1):
            if seg[0] in ("clip", "recycled_clip"):
                _, ci, dur, flip = seg
                is_recycled = seg[0] == "recycled_clip"
                if is_recycled:
                    # Reciclado: aplicar crop distinto, siempre re-encodear
                    recycled_key = f"r_{ci}"
                    if recycled_key not in processed_clips:
                        dst_r = tmp_dir / f"recycled_{ci:05d}.mp4"
                        apply_effects_recycled(clips[ci], dst_r, flip)
                        processed_clips[recycled_key] = dst_r
                    src = processed_clips[recycled_key]
                else:
                    if ci not in processed_clips:
                        dst_clip = tmp_dir / f"clip_{ci:05d}.mp4"
                        # Fotos IA/protagonista: solo normalizar, sin anti-fingerprint
                        is_foto = "fotos" in str(clips[ci])
                        import re as _re
                        es_repetida = bool(_re.search(r"_v\d+\.mp4$", str(clips[ci])))  # foto que ya salió antes (variante _vN)
                        if is_foto and es_repetida:
                            # repetición: anti-fingerprint (zoom, recorte asimétrico, velocidad, brillo/saturación) SIN espejo: lleva texto
                            apply_effects(clips[ci], dst_clip, False, ref_fps, ref_w, ref_h)
                        elif is_foto:
                            strip_and_trim(clips[ci], dst_clip, get_duration(clips[ci]), ref_w, ref_h, ref_fps)
                        else:
                            # Re-encodear con zoom crop + hflip anti-fingerprint (solo clips YT)
                            apply_effects(clips[ci], dst_clip, flip, ref_fps, ref_w, ref_h)
                        processed_clips[ci] = dst_clip
                    src = processed_clips[ci]
                actual_dur = get_duration(src)
                if dur > actual_dur + 0.05:  # clip más corto que su card: cámara lenta
                    lento = tmp_dir / f"lento_{i:05d}.mp4"
                    run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(src),
                         "-vf", f"setpts={dur / actual_dur:.4f}*PTS,fps={ref_fps}", "-t", str(dur),
                         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-pix_fmt", "yuv420p",
                         "-an", "-y", str(lento)])
                    concat_lines.append(f"file '{lento}'")
                elif dur < actual_dur - 0.1:
                    trimmed = tmp_dir / f"trim_{i:05d}.mp4"
                    strip_and_trim(src, trimmed, dur, ref_w, ref_h, ref_fps)
                    concat_lines.append(f"file '{trimmed.resolve()}'")
                else:
                    concat_lines.append(f"file '{src}'")

            elif seg[0] == "sync":  # imagen sincronizada con guion — usar MP4 pre-convertido
                _, img_path, dur = seg
                if img_path.suffix.lower() == ".mp4":
                    src = img_path
                else:
                    mp4 = img_path.with_suffix(".mp4")
                    src = mp4 if mp4.exists() else img_path
                safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', img_path.stem)
                dst = tmp_dir / f"sync_{safe_name}_{i:05d}.mp4"
                if MARCOS and img_path.name in MARCOS and src.suffix.lower() == ".mp4" and not (img_path.parent / "_sin_marco" / (img_path.name + ".json")).exists():      # imagen de Flow: va dentro de su marco (si ya lo trae desde la card, no se repite)
                    _spec, _etq = MARCOS[img_path.name]
                    _enm = tmp_dir / f"marco_{safe_name}_{i:05d}.mp4"
                    if marco_flow.enmarcar(src, _enm, _spec, _etq, tmp=tmp_dir):
                        src = _enm
                    else:
                        print(f"⚠ No pude enmarcar {img_path.name}: va sin marco")
                if src.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    cmd = [
                        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
                        "-loop", "1", "-framerate", "30", "-i", str(src),
                        "-t", str(IMAGE_DUR),
                        "-vf", f"scale={ref_w}:{ref_h}:force_original_aspect_ratio=disable,fps={ref_fps}",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
                        "-pix_fmt", "yuv420p", "-an", "-y", str(dst)
                    ]
                    run(cmd)
                else:
                    strip_and_trim(src, dst, dur, ref_w, ref_h, ref_fps)
                concat_lines.append(f"file '{dst}'")

            elif seg[0] == "img":  # img CSV — re-encodear con resolución y fps de los clips
                _, img_idx, dur = seg
                src = imagenes[img_idx - 1]
                dst = tmp_dir / f"img_{img_idx:03d}.mp4"
                if not dst.exists():
                    strip_and_trim(src, dst, IMAGE_DUR, ref_w, ref_h, ref_fps)
                actual_dur = get_duration(dst)
                if dur < actual_dur - 0.1:
                    trimmed = tmp_dir / f"imgtrim_{i:05d}.mp4"
                    strip_and_trim(dst, trimmed, dur, ref_w, ref_h, ref_fps)
                    concat_lines.append(f"file '{trimmed}'")
                else:
                    concat_lines.append(f"file '{dst}'")

            else:  # web — imagen de relleno (path absoluta del pool)
                _, img_path, dur = seg
                safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', img_path.stem)
                dst = tmp_dir / f"web_{safe_name}_{i:05d}.mp4"
                strip_and_trim(img_path, dst, IMAGE_DUR, ref_w, ref_h, ref_fps)
                actual_dur = get_duration(dst)
                if dur < actual_dur - 0.1:
                    trimmed = tmp_dir / f"webtrim_{i:05d}.mp4"
                    strip_and_trim(dst, trimmed, dur, ref_w, ref_h, ref_fps)
                    concat_lines.append(f"file '{trimmed}'")
                else:
                    concat_lines.append(f"file '{dst}'")

            if MARCO_IDX.get(i) and concat_lines:      # clip de YT o imagen web: dentro de su marco
                _f = pathlib.Path(concat_lines[-1][6:-1])
                _sp = next(_SPECS, None)
                if _sp and _f.exists():
                    _enm = tmp_dir / f"marco_{MARCO_IDX[i]}_{i:05d}.mp4"
                    _tx = f"TOMA {i}" if MARCO_IDX[i] == "yt" else ""     # imágenes sin etiqueta fija «ARCHIVO»
                    if marco_flow.enmarcar(_f, _enm, _sp, _tx, tmp=tmp_dir):
                        concat_lines[-1] = f"file '{_enm}'"
                    else:
                        print(f"⚠ No pude enmarcar el segmento {i}: va sin marco")

            if i % 30 == 0 or i == len(timeline):
                print(f"  {i}/{len(timeline)} segmentos")

        if plano_animado_blocks:  # cada card con sus cuadros exactos, para que no se corra el audio
            fps = eval(str(ref_fps))
            import estilos as _look
            t = 0.0
            for k, (seg, line) in enumerate(zip(timeline, concat_lines)):
                d = seg[2]
                n = round((t + d) * fps) - round(t * fps)
                aspecto = _look.filtro(char_folder, seg[1] if pathlib.Path(str(seg[1])).name.startswith(("plano_animado_", "ficha_")) else None)     # el estilo copiado llega a todo
                t += d
                exacto = tmp_dir / f"exacto_{k:05d}.mp4"
                run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-i", line[6:-1],
                     "-vf", f"scale={ref_w}:{ref_h},setsar=1,fps={ref_fps},tpad=stop_mode=clone:stop_duration=3" + (f",{aspecto}" if aspecto else ""),
                     "-frames:v", str(n), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
                     "-pix_fmt", "yuv420p", "-video_track_timescale", "30000", "-an", "-y", str(exacto)])
                concat_lines[k] = f"file '{exacto}'"

        aspecto_final = "scale=iw:ih"
        if not plano_animado_blocks:      # sin planos no hubo paso por card: el estilo copiado se aplica aquí
            import estilos as _look
            aspecto_final = _look.filtro(char_folder) or aspecto_final
        concat_file = tmp_dir / "concat.txt"
        concat_file.write_text("\n".join(concat_lines) + "\n")

        print(f"\nRenderizando video final...")
        if out_file.name.endswith("_final_cola.mp4") and out_file.exists():      # el anterior se guarda, no se borra
            (char_folder / "_backup").mkdir(exist_ok=True)
            out_file.rename(char_folder / "_backup" / f"{out_file.stem}_{__import__('time').strftime('%Y%m%d_%H%M%S')}.mp4")
        if music_file:
            # Mezcla: voz + música en loop a -22dB (≈-32 LUFS bajo la voz)
            filter_complex = (
                f"[2:a]aloop=loop=-1:size=2e+09,atrim=duration={audio_dur:.3f},"
                f"asetpts=PTS-STARTPTS,volume=0.08[music];"
                f"[1:a][music]amix=inputs=2:duration=first:dropout_transition=2[audio]"
            )
            # Misma mezcla medida aparte (sin video): aquí la voz es la entrada 0 y la música la 1
            grafo_medir = filter_complex.replace("[2:a]", "[1:a]").replace("[1:a][music]", "[0:a][music]")
            volumen = filtro_volumen([audio_file, music_file], grafo_medir, "audio")
            filter_complex += f";[audio]{volumen}[salida]"
            run([
                FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
                "-fflags", "+genpts",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-i", str(audio_file),
                "-i", str(music_file),
                "-t", str(audio_dur),
                "-filter_complex", filter_complex,
                "-map", "0:v", "-map", "[salida]",
                "-vf", aspecto_final,
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
                "-pix_fmt", "yuv420p",
                "-fps_mode", "cfr",
                "-c:a", "aac", "-b:a", "192k",
                "-shortest",
                "-y", str(out_file)
            ])
        else:
            volumen = filtro_volumen([audio_file], "", "0:a")
            run([
                FFMPEG, "-hide_banner", "-loglevel", "warning", "-nostdin",
                "-fflags", "+genpts",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-i", str(audio_file),
                "-t", str(audio_dur),
                "-map", "0:v", "-map", "1:a",
                "-af", volumen,
                "-vf", aspecto_final,
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
                "-pix_fmt", "yuv420p",
                "-fps_mode", "cfr",
                "-c:a", "aac", "-b:a", "192k",
                "-shortest",
                "-y", str(out_file)
            ])

    import numeros
    print(f"Cifras     : {numeros.poner(char_folder, out_file)} pintadas al mencionarse")
    import rotulos
    inicios = [sum(x[2] for x in timeline[:i]) for i in range(len(timeline))]
    en_pantalla = [(t, s[2], s[1]) for t, s in zip(inicios, timeline) if s[0] == "sync"]
    print(f"Rótulos    : {rotulos.poner(char_folder, out_file, en_pantalla)} en pantalla")
    import efectos
    print(f"Efectos    : {efectos.poner(char_folder, out_file) if sonido.get('efectos') is not False else 0} sonidos")
    import ficcion
    if ficcion.poner(char_folder, out_file, FFMPEG):
        print("Ficción    : aviso en pantalla los primeros 10 s")
    import recuadro_audio     # arco 8: recuadro de «audio» mientras suena la intro
    try:
        print(f"Intro      : {'recuadro de audio puesto' if recuadro_audio.poner(char_folder, out_file) else 'sin intro de audio'}")
    except Exception as e:
        print(f"⚠️  No se pudo poner el recuadro de audio: {e}")
    if not preview_secs:   # copia editable del video en su carpeta (para retocar o para enseñar el montaje a YouTube)
        cc = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "exportar_capcut.py"), str(char_folder), "--guardar"],
                            capture_output=True, text=True, timeout=900)
        print(f"CapCut     : {(cc.stdout or cc.stderr).strip().splitlines()[-1:]}")
    if not preview_secs:   # paso «verificar el render» del pipeline: corre venga de donde venga (botón, cola o chat)
        for guion in ("verificar_render.py", "validar_orden_render.py"):
            v = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / guion), str(char_folder)],
                               capture_output=True, text=True, timeout=900)
            print(f"\n── {guion} ──\n{(v.stdout or v.stderr).strip()}")
    if not preview_secs:   # declaración del familiar: el clip con su sonido, después de la frase que lo presenta
        import entrevistas
        try:
            aviso = entrevistas.poner(char_folder, out_file)
            if aviso:
                print(f"Entrevista : {aviso}")
        except Exception as e:
            print(f"⚠️  No se pudo poner el clip de la entrevista: {e}")
    if not preview_secs:   # validador visual: mira el video terminado y avisa con el minuto (texto al revés, televisores de más, fondos verdes). No frena.
        print("\n── validador_visual.py ──", flush=True)
        (pathlib.Path(char_folder) / "05-montaje" / "validacion_visual.json").unlink(missing_ok=True)      # que no quede el aviso del render anterior
        try:
            v = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "validador_visual.py"), str(char_folder), str(out_file)],
                               capture_output=True, text=True, timeout=1800)
            print(v.stdout.strip() if not v.returncode else f"⚠ no se pudo revisar la imagen: {v.stderr.strip()[-200:]}")
        except Exception as e:
            print(f"⚠ no se pudo revisar la imagen: {e}")
    import resumen_tipos
    print("\n" + resumen_tipos.resumen(char_folder))
    size_mb = out_file.stat().st_size / (1024 * 1024)
    print(f"\n✓ Video final: {out_file}")
    print(f"  Duración: {audio_dur/60:.1f} min | Tamaño: {size_mb:.0f} MB")
    msg = f"✅ {out_file.name} listo — {audio_dur/60:.1f} min | {size_mb:.0f} MB"
def _macos_notify(title, body):
    pass

if __name__ == "__main__":
    if pathlib.Path("/usr/bin/caffeinate").exists():   # el Mac no entra en reposo mientras dura el render
        __import__("despierto").mantener()
    main()
