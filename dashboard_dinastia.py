#!/usr/bin/env python3
"""
dashboard_dinastia.py — Dashboard Arco 9 (Dinastía / multi-personaje).

Tabs:
  • HOOK  — clips de clips/ raíz + imágenes Flow en ese rango de tiempo
  • Un tab por miembro (leído de bloques/00_HOOK.txt … NN_MIEMBRO.txt)
  • CIERRE (si existe)

Cada tab muestra el timeline unificado: slots Flow (en su segundo exacto)
intercalados con slots YT vacíos o cargados, en orden cronológico.

Audio player en el header para escuchar el MP3 mientras se revisa.

Uso:
    python3 dashboard_dinastia.py riqueza/hijos_vicente_fernandez/ [--port 5001]
"""

import json, pathlib, subprocess, threading, re, time, math, random, shutil
from flask import Flask, jsonify, request, send_file

HOME    = pathlib.Path.home()
FFMPEG  = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
ICLOUD_ARTISTAS = HOME / "Library/Mobile Documents/com~apple~CloudDocs/Artistas"

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("carpeta")
_ap.add_argument("--port", type=int, default=5001)
_args = _ap.parse_args()

CARPETA  = pathlib.Path(_args.carpeta).resolve()
PORT     = _args.port
METADATA = CARPETA / "metadata.json"
TL_FILE  = CARPETA / "05-montaje" / "timeline.json"
IMG_DIR  = CARPETA / "03-imagenes"
BLOQUES  = CARPETA / "bloques"
MP3      = next(CARPETA.glob("*.mp3"), None)

app   = Flask(__name__)
_LOCK = threading.Lock()

# ── iCloud helpers ────────────────────────────────────────────────────────────
def _norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", "", s)

def _buscar_icloud(slug):
    """Busca carpeta en iCloud/Artistas por slug normalizado."""
    if not ICLOUD_ARTISTAS.exists():
        return None
    n = _norm(slug)                      # ej. "alejandronfernandez"
    palabras = slug.lower().replace("_", " ").split()  # ["alejandro", "fernandez"]
    dirs = [d for d in ICLOUD_ARTISTAS.iterdir() if d.is_dir()]
    # 1. exacto
    for d in dirs:
        if _norm(d.name) == n:
            return d
    # 2. todas las palabras del slug presentes en el nombre del dir
    for d in dirs:
        dn = _norm(d.name)
        if all(_norm(p) in dn for p in palabras):
            return d
    # 3. primera + segunda palabra (nombre + apellido)
    if len(palabras) >= 2:
        for d in dirs:
            dn = _norm(d.name)
            if _norm(palabras[0]) in dn and _norm(palabras[1]) in dn:
                return d
    return None

def _cargar_desde_icloud(slug):
    """Copia clips de iCloud al pool local del slug, con shuffle. Retorna (n_copiados, carpeta_icloud)."""
    carpeta_icloud = _buscar_icloud(slug)
    if not carpeta_icloud:
        return 0, None
    clips_ic = sorted(carpeta_icloud.glob("*.mp4"))
    if not clips_ic:
        return 0, carpeta_icloud
    dest = CARPETA / "clips" / slug if slug != "HOOK" else CARPETA / "clips"
    dest.mkdir(parents=True, exist_ok=True)
    ya_hay = set(f.name for f in dest.glob("*.mp4"))
    nuevos = [c for c in clips_ic if c.name not in ya_hay]
    for c in nuevos:
        shutil.copy2(c, dest / c.name)
    # shuffle total — rename via __tmp_ to avoid collisions with existing clip_ names
    todos = sorted(dest.glob("*.mp4"))
    random.shuffle(todos)
    tmps = []
    for i, c in enumerate(todos):
        tmp = dest / f"__tmp_{i:06d}.mp4"
        shutil.move(str(c), str(tmp)); tmps.append(tmp)
    for i, t in enumerate(tmps):
        t.rename(dest / f"clip_{i:06d}.mp4")
    return len(nuevos), carpeta_icloud

def _init_icloud_all():
    """Al arrancar: para cada slug de bloque, carga clips de iCloud si hay.
    Usa slugs derivados de los archivos de bloque (ej: ANTONIO, FLOR, ANGELA),
    NO los nombres de artista de miembros.txt."""
    if not BLOQUES.exists():
        return
    import re as _re
    bloque_files = sorted(f for f in BLOQUES.glob("[0-9]*.txt") if f.name != "miembros.txt")
    slugs = [_re.sub(r"^\d+_", "", f.stem) for f in bloque_files]
    print(f"[iCloud] Buscando clips en iCloud/Artistas...", flush=True)
    for slug in slugs:
        if slug in ("HOOK", "CIERRE"):
            continue  # pool principal, no necesitan iCloud propio
        dest = CARPETA / "clips" / slug
        ya = len(list(dest.glob("*.mp4"))) if dest.exists() else 0
        if ya >= 40:
            print(f"[iCloud] {slug}: ya tiene {ya} clips locales — sin carga iCloud", flush=True)
            continue
        n, ic = _cargar_desde_icloud(slug)
        if ic:
            print(f"[iCloud] {slug}: {n} clips nuevos copiados desde {ic.name} (total local: {ya+n})", flush=True)
        else:
            print(f"[iCloud] {slug}: no encontrado en iCloud/Artistas", flush=True)

# ── helpers ──────────────────────────────────────────────────────────────────
def get_duration(p):
    try:
        r = subprocess.run(
            [FFPROBE,"-v","error","-show_entries","format=duration",
             "-of","default=nokey=1:noprint_wrappers=1",str(p)],
            capture_output=True, text=True, timeout=10)
        return round(float(r.stdout.strip()), 2)
    except Exception:
        return 5.0

def make_thumb(src, thumb):
    src = pathlib.Path(src); thumb = pathlib.Path(thumb)
    if thumb.exists(): return True
    thumb.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run([FFMPEG,"-y","-ss","0.5","-i",str(src),
            "-frames:v","1","-vf",
            "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2",
            str(thumb)], capture_output=True, timeout=15)
        return thumb.exists()
    except Exception: return False

def slug_to_label(s):
    return s.replace("_", " ").title()

def fmt_t(s):
    m = int(s // 60)
    return f"{m}:{int(s % 60):02d}"

# ── secciones (bloques → rangos de tiempo) ───────────────────────────────────
def get_secciones():
    if not BLOQUES.exists():
        return []
    mp3_dur = get_duration(MP3) if MP3 else 1935.0
    files = sorted(f for f in BLOQUES.glob("[0-9]*.txt")
                   if f.name != "miembros.txt")
    total_chars = sum(len(f.read_text()) for f in files)
    secciones = []
    t = 0.0
    for f in files:
        chars = len(f.read_text())
        pct   = chars / total_chars if total_chars else 0
        slug  = re.sub(r"^\d+_", "", f.stem)
        end   = t + mp3_dur * pct
        secciones.append({
            "slug":    slug,
            "label":   slug_to_label(slug),
            "start_s": round(t, 1),
            "end_s":   round(end, 1),
        })
        t = end
    return secciones

# ── metadata ─────────────────────────────────────────────────────────────────
def load_meta():
    if METADATA.exists():
        try: return json.loads(METADATA.read_text())
        except Exception: pass
    return {}

def save_meta(m):
    with _LOCK:
        tmp = METADATA.with_suffix(".tmp")
        tmp.write_text(json.dumps(m, ensure_ascii=False, indent=2))
        tmp.replace(METADATA)

# ── flow cards ────────────────────────────────────────────────────────────────
def get_all_flow():
    if not TL_FILE.exists(): return []
    data = json.loads(TL_FILE.read_text())
    segs = data.get("visual_timeline", [])
    meta = load_meta()
    deleted = meta.get("deleted_flow_clips", {})
    cards = []
    for s in segs:
        sid  = s["segment_id"]
        key  = f"flow_{sid:04d}"
        clip_veo = IMG_DIR / f"flow_{sid:04d}.mp4"
        clip_zp  = IMG_DIR / f"flow_{sid:04d}_zp.mp4"
        clip = clip_veo if clip_veo.exists() else clip_zp if clip_zp.exists() else None
        thumb = IMG_DIR / f"thumbs/flow_{sid:04d}.jpg"
        if clip:
            make_thumb(clip, thumb)
        cards.append({
            "id":       key,
            "type":     "flow",
            "seg_id":   sid,
            "filename": clip.name if clip else None,
            "has_file": clip is not None,
            "start":    s["start_seconds"],
            "end":      s["end_seconds"],
            "duration": s.get("duration", s["end_seconds"] - s["start_seconds"]),
            "prompt":   s.get("ia_prompt", ""),
            "desc":     s.get("scene_description_es", ""),
            "covers":   s.get("covers_text", ""),
            "trigger":  s.get("trigger_type", ""),
            "deleted":  key in deleted,
            "thumb":    f"/thumb/flow/flow_{sid:04d}.jpg" if clip else None,
            "video":    f"/video/flow/{clip.name}" if clip else None,
        })
    return cards

# ── pool helpers ──────────────────────────────────────────────────────────────
def _pool_dir(slug):
    return CARPETA / "clips" if slug == "HOOK" else CARPETA / "clips" / slug

def _thumb_key(slug):
    return "hook" if slug == "HOOK" else slug

def _all_pool_files(slug):
    d = _pool_dir(slug)
    if not d.exists(): return []
    return sorted(c.name for c in d.glob("*.mp4"))

def calc_clips_needed(start_s, end_s, flow_in_section):
    """Clips to fill the gaps not covered by Flow images."""
    flow_cov = sum(
        min(f["end"], end_s) - max(f["start"], start_s)
        for f in flow_in_section
    )
    gap = max(0.0, (end_s - start_s) - flow_cov)
    return max(5, math.ceil(gap / 5.0))

def get_section_assignment(slug, needed, meta):
    """
    Returns list of `needed` clip filenames assigned to this section.
    Persists in metadata['section_assignments'][slug].
    Rejects per-section in metadata['rejected_per_section'][slug].
    """
    assignments  = meta.setdefault("section_assignments", {})
    rejected_map = meta.setdefault("rejected_per_section", {})
    rejected_set = set((rejected_map.get(slug) or {}).keys())
    pool = [f for f in _all_pool_files(slug) if f not in rejected_set]
    if not pool:
        return []
    current = [f for f in (assignments.get(slug) or [])
               if f in pool]
    # fill up to needed
    if len(current) < needed:
        used = set(f for lst in assignments.values() for f in lst)
        unused = [f for f in pool if f not in used and f not in current]
        random.shuffle(unused)
        take = unused[:needed - len(current)]
        # if not enough unused, allow reuse from other sections
        if len(current) + len(take) < needed:
            extra = [f for f in pool if f not in current and f not in take]
            random.shuffle(extra)
            take += extra[:needed - len(current) - len(take)]
        current = current + take
    assignments[slug] = current[:needed]
    return assignments[slug]

def _make_clip_card(slug, fname):
    clips_dir = _pool_dir(slug)
    tk = _thumb_key(slug)
    p  = clips_dir / fname
    if not p.exists(): return None
    thumb = CARPETA / "clips" / "thumbs" / tk / fname.replace(".mp4", ".jpg")
    make_thumb(p, thumb)
    return {
        "filename": fname,
        "type":     "yt",
        "duration": get_duration(p),
        "thumb":    f"/thumb/yt/{tk}/{fname.replace('.mp4', '.jpg')}",
        "video":    f"/video/yt/{slug}/{fname}",
        "deleted":  False,
    }

def get_clips_for_section(slug, flow_in_section, start_s, end_s):
    """Return the assigned clips (with thumbnails) for this section."""
    meta   = load_meta()
    needed = calc_clips_needed(start_s, end_s, flow_in_section)
    fnames = get_section_assignment(slug, needed, meta)
    save_meta(meta)
    cards = []
    for f in fnames:
        c = _make_clip_card(slug, f)
        if c:
            cards.append(c)
    return cards, needed

# ── download job ──────────────────────────────────────────────────────────────
_dl_jobs: dict = {}

def _run_dl(job_id, url, slug):
    import shutil
    dest = _pool_dir(slug)
    dest.mkdir(parents=True, exist_ok=True)
    antes = len(list(dest.glob("*.mp4")))
    try:
        if slug == "HOOK":
            # clips.py coloca los clips en CARPETA/clips/ directamente
            subprocess.run(
                ["python3", str(pathlib.Path(__file__).parent / "clips.py"),
                 url, str(CARPETA) + "/"],
                timeout=600, check=True,
                cwd=str(pathlib.Path(__file__).parent))
        else:
            # Descargar a carpeta temporal dentro de CARPETA para que clips.py
            # no mezcle con los clips del HOOK
            tmp_carpeta = CARPETA / f"_tmp_{slug}"
            tmp_carpeta.mkdir(exist_ok=True)
            subprocess.run(
                ["python3", str(pathlib.Path(__file__).parent / "clips.py"),
                 url, str(tmp_carpeta) + "/"],
                timeout=600, check=True,
                cwd=str(pathlib.Path(__file__).parent))
            # Mover clips nuevos a clips/<slug>/
            for mp4 in sorted((tmp_carpeta / "clips").glob("*.mp4")):
                shutil.move(str(mp4), str(dest / mp4.name))
            # Limpiar carpeta temporal
            shutil.rmtree(str(tmp_carpeta), ignore_errors=True)
        # Shuffle final de todos los clips del slug
        all_clips = sorted(dest.glob("*.mp4"))
        random.shuffle(all_clips)
        # Renombrar con nombre temporal para evitar colisiones
        tmps = []
        for i, c in enumerate(all_clips):
            tmp = dest / f"__shuf_tmp_{i:06d}.mp4"
            c.rename(tmp)
            tmps.append(tmp)
        for i, t in enumerate(tmps):
            t.rename(dest / f"clip_{i:06d}.mp4")
        # Limpiar section_assignments para que se reasignen con los clips nuevos
        m = load_meta()
        m.setdefault("section_assignments", {}).pop(slug, None)
        save_meta(m)
    except Exception as e:
        _dl_jobs[job_id]["error"] = str(e)
    _dl_jobs[job_id]["added"] = len(list(dest.glob("*.mp4"))) - antes
    _dl_jobs[job_id]["done"]  = True

# ── routes ────────────────────────────────────────────────────────────────────
@app.route("/audio")
def audio():
    if MP3 and MP3.exists():
        return send_file(str(MP3), conditional=True)
    return "", 404

@app.route("/thumb/flow/<path:fname>")
def thumb_flow(fname):
    p = IMG_DIR / "thumbs" / fname
    if p.exists(): return send_file(str(p), mimetype="image/jpeg")
    return "", 404

@app.route("/video/flow/<path:fname>")
def video_flow(fname):
    p = IMG_DIR / fname
    if p.exists(): return send_file(str(p), conditional=True)
    return "", 404

@app.route("/thumb/yt/<slug>/<path:fname>")
def thumb_yt(slug, fname):
    p = CARPETA / "clips" / "thumbs" / slug / fname
    if p.exists(): return send_file(str(p), mimetype="image/jpeg")
    return "", 404

@app.route("/thumb/foto/<slug>")
def thumb_foto(slug):
    p = CARPETA / "fotos_protagonista" / slug / "foto_animada.mp4"
    if not p.exists(): return "", 404
    t = CARPETA / "fotos_protagonista" / slug / "foto_animada_thumb.jpg"
    make_thumb(p, t)
    if t.exists(): return send_file(str(t), mimetype="image/jpeg")
    return "", 404

@app.route("/video/foto/<slug>")
def video_foto(slug):
    p = CARPETA / "fotos_protagonista" / slug / "foto_animada.mp4"
    if p.exists(): return send_file(str(p), conditional=True)
    return "", 404

@app.route("/video/yt/<slug>/<path:fname>")
def video_yt(slug, fname):
    p = (CARPETA / "clips" / fname) if slug == "HOOK" else (CARPETA / "clips" / slug / fname)
    if not p.exists():
        p = CARPETA / "clips" / fname
    if p.exists(): return send_file(str(p), conditional=True)
    return "", 404

# ── API ───────────────────────────────────────────────────────────────────────
@app.route("/api/state")
def api_state():
    secs = get_secciones()
    all_flow = get_all_flow()
    result = []
    meta = load_meta()
    for s in secs:
        fc = len([f for f in all_flow if s["start_s"] <= f["start"] < s["end_s"]])
        pool_total = len(_all_pool_files(s["slug"]))
        flow_in_sec = [f for f in all_flow if s["start_s"] <= f["start"] < s["end_s"]]
        needed = calc_clips_needed(s["start_s"], s["end_s"], flow_in_sec)
        assigned = meta.get("section_assignments", {}).get(s["slug"], [])
        pool_dir = _pool_dir(s["slug"])
        cc = len([f for f in assigned if (pool_dir/f).exists()])
        result.append({**s,
            "flow_count":  fc,
            "clip_count":  cc,
            "clips_needed": needed,
            "pool_total":  pool_total,
        })
    return jsonify({"secciones": result, "mp3": MP3.name if MP3 else None})

@app.route("/api/seccion/<slug>")
def api_seccion(slug):
    secs = get_secciones()
    idx  = next((i for i, s in enumerate(secs) if s["slug"] == slug), None)
    if idx is None: return jsonify({"error": "not found"}), 404
    sec  = secs[idx]
    # end_s de la sección anterior para calcular dónde aparece la foto en el video
    prev_end_s = secs[idx - 1]["end_s"] if idx > 0 else 0
    # También: el último flow de las secciones anteriores puede sobrepasar prev_end_s
    all_flow = get_all_flow()
    prev_flow_max_end = max(
        (f["end"] for f in all_flow if f["end"] <= sec["start_s"] + 10 and f["start"] < sec["start_s"]),
        default=prev_end_s
    )
    effective_start = max(sec["start_s"], prev_flow_max_end)
    flow  = [f for f in all_flow if sec["start_s"] <= f["start"] < sec["end_s"]]
    clips, needed = get_clips_for_section(slug, flow, sec["start_s"], sec["end_s"])
    return jsonify({"flow": flow, "clips": clips, "seccion": sec,
                    "prev_end_s": prev_end_s, "effective_start": effective_start,
                    "clips_needed": needed, "pool_total": len(_all_pool_files(slug))})

@app.route("/api/flow/delete/<key>", methods=["POST"])
def api_flow_delete(key):
    m = load_meta()
    d = m.setdefault("deleted_flow_clips", {})
    if key in d: del d[key]
    else: d[key] = True
    save_meta(m)
    return jsonify({"ok": True, "deleted": key in m["deleted_flow_clips"]})

@app.route("/api/yt/reject/<slug>/<fname>", methods=["POST"])
def api_yt_reject(slug, fname):
    """Reject a clip: mark as rejected for this section, replace with a new one."""
    m = load_meta()
    # Mark rejected for this section
    rmap = m.setdefault("rejected_per_section", {})
    rmap.setdefault(slug, {})[fname] = True
    # Remove from assignment
    asgn = m.setdefault("section_assignments", {})
    lst  = asgn.get(slug, [])
    if fname in lst:
        lst.remove(fname)
    # Find replacement from pool
    rejected_set = set((rmap.get(slug) or {}).keys())
    pool = [f for f in _all_pool_files(slug) if f not in rejected_set]
    used = set(f for s, l in asgn.items() for f in l)
    unused = [f for f in pool if f not in used and f not in lst]
    random.shuffle(unused)
    replacement = None
    if unused:
        replacement = unused[0]
        lst.append(replacement)
    elif pool:
        # all used — allow reuse
        candidates = [f for f in pool if f not in lst]
        if candidates:
            replacement = random.choice(candidates)
            lst.append(replacement)
    asgn[slug] = lst
    save_meta(m)
    # Build card for replacement
    card = _make_clip_card(slug, replacement) if replacement else None
    return jsonify({"ok": True, "replacement": card})

@app.route("/api/dl/start", methods=["POST"])
def api_dl_start():
    data = request.get_json()
    url  = (data or {}).get("url", "").strip()
    slug = (data or {}).get("slug", "").strip()
    if not url or not slug:
        return jsonify({"error": "url y slug requeridos"}), 400
    jid = f"{slug}_{int(time.time())}"
    _dl_jobs[jid] = {"done": False, "added": 0, "error": ""}
    threading.Thread(target=_run_dl, args=(jid, url, slug), daemon=True).start()
    return jsonify({"job_id": jid})

@app.route("/api/dl/status/<job_id>")
def api_dl_status(job_id):
    return jsonify(_dl_jobs.get(job_id, {"error": "not found"}))

@app.route("/api/upload/<slug>", methods=["POST"])
def api_upload(slug):
    if "file" not in request.files:
        return jsonify({"error": "no file"}), 400
    f = request.files["file"]
    dest = CARPETA / "clips" if slug == "HOOK" else CARPETA / "clips" / slug
    dest.mkdir(parents=True, exist_ok=True)
    fname = re.sub(r"[^a-zA-Z0-9._-]", "_", f.filename)
    f.save(str(dest / fname))
    return jsonify({"ok": True, "filename": fname})

# ── HTML ──────────────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dashboard Dinastía</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#0f0f0f;color:#e8e8e8;min-height:100vh}

header{background:#1a1a1a;padding:12px 16px;border-bottom:1px solid #2a2a2a}
.hdr-top{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.hdr-top h1{font-size:1rem;font-weight:600;color:#fff;flex:1}
.hdr-top .sub{font-size:.75rem;color:#888}
audio{width:100%;height:36px;border-radius:4px;accent-color:#ff6b35}

.tabs{display:flex;gap:4px;padding:10px 14px;background:#151515;border-bottom:1px solid #2a2a2a;overflow-x:auto;white-space:nowrap}
.tab{padding:6px 14px;border-radius:18px;cursor:pointer;font-size:.8rem;font-weight:600;border:none;transition:all .15s;white-space:nowrap}
.tab.hook{background:#0ea5e933;color:#38bdf8;border:1px solid #0ea5e966}
.tab.hook.active{background:#0ea5e9;color:#fff}
.tab.member{background:#1e1e1e;color:#ccc;border:1px solid #333}
.tab.member.active{background:#ff6b35;color:#fff;border-color:#ff6b35}
.tab.cierre{background:#22c55e22;color:#86efac;border:1px solid #22c55e55}
.tab.cierre.active{background:#22c55e;color:#fff}
.tab .badge{margin-left:5px;background:#ffffff22;border-radius:8px;padding:1px 6px;font-size:.68rem}

.section{display:none;padding:14px}
.section.active{display:block}

.sec-header{margin-bottom:12px;padding-bottom:10px;border-bottom:1px solid #2a2a2a}
.sec-row1{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.sec-row1 h2{font-size:.95rem;font-weight:700;color:#ff6b35;flex:1}
.sec-range{font-size:.72rem;color:#666;background:#1a1a1a;padding:3px 8px;border-radius:10px}
.url-row{display:flex;gap:7px}
.url-input{flex:1;background:#1a1a1a;border:1px solid #333;border-radius:6px;color:#e8e8e8;padding:6px 10px;font-size:.8rem}
.url-input:focus{outline:none;border-color:#ff6b35}
.btn-dl{background:#ff6b35;color:#fff;border:none;border-radius:6px;padding:6px 12px;cursor:pointer;font-size:.78rem;font-weight:600;white-space:nowrap}
.btn-dl:disabled{opacity:.5;cursor:not-allowed}

.drop-zone{border:2px dashed #2a2a2a;border-radius:7px;padding:9px;text-align:center;color:#555;font-size:.73rem;margin-bottom:9px;cursor:pointer;transition:all .2s}
.drop-zone.over,.drop-zone:hover{border-color:#ff6b35;color:#ff6b35;background:#ff6b3511}
.status-bar{margin-bottom:9px;padding:5px 10px;background:#1a1a1a;border-radius:5px;font-size:.72rem;color:#666;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.ok{color:#4ade80}.err{color:#f87171}.warn{color:#fbbf24}
.pool-info{color:#888;font-size:.7rem}

.timeline-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(185px,1fr));gap:10px}
.card{background:#1c1c1c;border:1px solid #2a2a2a;border-radius:7px;overflow:hidden;transition:border-color .15s}
.card:hover{border-color:#444}
.card.deleted{opacity:.3;border-color:#ff4444}
.card.flow-card{border-top:3px solid #7c3aed}
.card.yt-card{border-top:3px solid #ff6b35}
.card img,.card video{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;cursor:pointer;background:#111}
.card video{transition:opacity .1s}
.card-top{display:flex;align-items:center;gap:5px;padding:5px 8px 2px}
.card-num{min-width:18px;height:18px;background:#333;border-radius:4px;font-size:.62rem;font-weight:700;color:#aaa;display:flex;align-items:center;justify-content:center;padding:0 3px}
.badge-flow{font-size:.6rem;font-weight:700;padding:1px 6px;border-radius:8px;background:#7c3aed33;color:#a78bfa;text-transform:uppercase}
.badge-yt{font-size:.6rem;font-weight:700;padding:1px 6px;border-radius:8px;background:#ff6b3533;color:#ff6b35;text-transform:uppercase}
.badge-foto{font-size:.6rem;font-weight:700;padding:1px 6px;border-radius:8px;background:#00bcd433;color:#00bcd4;text-transform:uppercase}
.foto-card{border:1px solid #00bcd444;background:#001a1f}
.card-time{font-size:.67rem;color:#555;padding:0 8px 2px}
.card-desc{padding:2px 8px 5px;font-size:.72rem;color:#ccc;line-height:1.3;max-height:40px;overflow:hidden}
.card-trigger{margin:0 8px 5px;display:inline-block;padding:2px 6px;border-radius:8px;font-size:.6rem;font-weight:700;text-transform:uppercase;background:#7c3aed22;color:#a78bfa}
.card-actions{border-top:1px solid #222}
.btn-del{width:100%;padding:5px;border:none;cursor:pointer;font-size:.7rem;font-weight:600;background:#ff444416;color:#ff6666;border-radius:0 0 7px 7px}
.btn-del:hover,.btn-del.on{background:#ff4444;color:#fff}
.empty-msg{padding:12px;text-align:center;font-size:.75rem;color:#555;font-style:italic}

.modal{display:none;position:fixed;inset:0;background:#000c;z-index:1000;align-items:center;justify-content:center}
.modal.show{display:flex}
.modal video{max-width:90vw;max-height:85vh;border-radius:8px}
.modal-close{position:fixed;top:14px;right:16px;background:#fff2;color:#fff;border:none;border-radius:50%;width:30px;height:30px;cursor:pointer;font-size:1rem}
</style>
</head>
<body>
<header>
  <div class="hdr-top">
    <h1 id="hdr-title">Dashboard Dinastía</h1>
    <span class="sub" id="hdr-sub">cargando…</span>
    <button id="btn-aprobar-todos" onclick="aprobarTodos()"
      style="margin-left:auto;padding:8px 18px;background:#22c55e;color:#000;font-weight:700;font-size:.85rem;border:none;border-radius:6px;cursor:pointer">
      ✅ Aprobar todos
    </button>
  </div>
  <audio id="audio-player" controls src="/audio"></audio>
</header>
<div class="tabs" id="tabs"></div>
<div id="sections"></div>

<div class="modal" id="modal" onclick="closeModal()">
  <button class="modal-close" onclick="closeModal()">✕</button>
  <video id="modal-vid" controls onclick="ev=>ev.stopPropagation()"></video>
</div>

<script>
let SECS = [];

async function init(){
  const r = await fetch('/api/state');
  const d = await r.json();
  SECS = d.secciones;
  document.getElementById('hdr-sub').textContent =
    `${SECS.length} secciones · ${SECS.reduce((a,s)=>a+s.flow_count,0)} imágenes Flow`;
  buildTabs();
  if(SECS.length) activateTab(SECS[0].slug);
}

function tabCls(slug){
  if(slug==='HOOK')   return 'tab hook';
  if(slug==='CIERRE') return 'tab cierre';
  return 'tab member';
}
function slugLbl(s){ return s.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase()); }
function fmtT(s){ return Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0'); }

function buildTabs(){
  const el = document.getElementById('tabs');
  el.innerHTML = '';
  SECS.forEach(sec=>{
    const t = document.createElement('button');
    t.id = `tab-${sec.slug}`;
    t.className = tabCls(sec.slug);
    t.innerHTML = `${sec.label}<span class="badge">${sec.flow_count}🟣 ${sec.clip_count}🟠</span>`;
    t.onclick = ()=>activateTab(sec.slug);
    el.appendChild(t);
  });
}

function activateTab(slug){
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
  document.getElementById(`tab-${slug}`)?.classList.add('active');
  if(!document.getElementById(`sec-${slug}`)) buildSection(slug);
  document.getElementById(`sec-${slug}`)?.classList.add('active');
  loadSection(slug);
}

function buildSection(slug){
  const meta = SECS.find(s=>s.slug===slug)||{};
  const isHook = slug==='HOOK';
  const ph = isHook ? 'URL de referencia (mismo video del hook)' : `URL YouTube — clips de ${slugLbl(slug)}`;
  const div = document.createElement('div');
  div.id = `sec-${slug}`; div.className = 'section';
  div.innerHTML = `
    <div class="sec-header">
      <div class="sec-row1">
        <h2>${meta.label||slug}</h2>
        <span class="sec-range">${fmtT(meta.start_s||0)} → ${fmtT(meta.end_s||0)}</span>
      </div>
      <div class="url-row">
        <input class="url-input" id="url-${slug}" placeholder="${ph}">
        <button class="btn-dl" id="dl-${slug}" onclick="startDl('${slug}')">⬇ Descargar clips</button>
      </div>
    </div>
    <div class="drop-zone" id="drop-${slug}"
      ondragover="ev=>{ev.preventDefault();document.getElementById('drop-${slug}').classList.add('over')}"
      ondragleave="document.getElementById('drop-${slug}').classList.remove('over')"
      ondrop="handleDrop(event,'${slug}')">
      📁 Arrastra .mp4 aquí o haz clic
      <input type="file" accept="video/*" multiple style="display:none" id="file-${slug}"
        onchange="handleFiles(event,'${slug}')">
    </div>
    <div class="status-bar" id="st-${slug}">Cargando…</div>
    <div class="timeline-grid" id="grid-${slug}"></div>`;
  document.getElementById('sections').appendChild(div);
  div.querySelector('.drop-zone').addEventListener('click',()=>document.getElementById(`file-${slug}`).click());
}

async function loadSection(slug){
  const r = await fetch(`/api/seccion/${slug}`);
  const d = await r.json();
  renderSection(slug, d);
  // Update tab badge
  const t = document.getElementById(`tab-${slug}`);
  if(t){ const b=t.querySelector('.badge'); if(b) b.textContent=`${(d.flow||[]).length}🟣 ${(d.clips||[]).length}🟠`; }
}

function renderSection(slug, d){
  const grid = document.getElementById(`grid-${slug}`);
  const st   = document.getElementById(`st-${slug}`);
  if(!grid) return;
  const flow  = (d.flow  || []).sort((a,b)=>a.start-b.start);
  const clips = d.clips || [];
  const needed = d.clips_needed || 0;
  const pool   = d.pool_total  || 0;
  st.innerHTML = (flow.length+clips.length)
    ? `<span class="ok">✓ ${flow.length} imágenes Flow · ${clips.length}/${needed} clips YT</span>
       <span class="pool-info">Pool: ${pool} disponibles</span>`
    : `<span class="warn">Sin clips — añade URL arriba (necesita ~${needed} clips)</span>
       <span class="pool-info">Pool: ${pool}</span>`;
  grid.innerHTML = '';

  // secStart/secEnd para el interleave de flow; effectiveStart para la foto card
  const secStart      = d.seccion?.start_s    || 0;
  const secEnd        = d.seccion?.end_s      || 9999;
  const effectiveStart = d.effective_start ?? secStart;

  // Card CIAN de foto animada — SIEMPRE primero en tabs de personaje, aunque no haya clips
  const isMemberTab = slug !== 'HOOK' && slug !== 'CIERRE';
  if(isMemberTab){
    const fotoCard = document.createElement('div');
    fotoCard.className = 'card foto-card';
    const videoUrl = `/video/foto/${slug}`;
    const thumbUrl = `/thumb/foto/${slug}`;
    fotoCard.innerHTML = `
      <div class="card-top">
        <span class="card-num">📸</span>
        <span class="badge-foto">📸 FOTO</span>
      </div>
      <div class="card-time">${fmtT(secStart)} → ${fmtT(secStart+5)}</div>
      <div style="position:relative">
        <video src="${videoUrl}" muted loop preload="auto"
           style="width:100%;aspect-ratio:16/9;object-fit:cover;display:block;cursor:pointer;background:#111"
           onclick="openModal('${videoUrl}')"
           onloadedmetadata="this.currentTime=1"
           onmouseenter="this.currentTime=0;this.play()" onmouseleave="this.pause();this.currentTime=1"></video>
        <div style="position:absolute;bottom:0;left:0;right:0;padding:6px 8px;background:linear-gradient(transparent,rgba(0,0,0,.75));color:#fff;font-size:.7rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;pointer-events:none">${slug.replace(/_/g,' ')}</div>
      </div>`;
    grid.appendChild(fotoCard);
  }

  if(!flow.length && !clips.length){
    if(!isMemberTab)
      grid.innerHTML = '<div class="empty-msg">Sección vacía — añade clips arriba</div>';
    else
      grid.insertAdjacentHTML('beforeend','<div class="empty-msg" style="margin-top:8px">Sin clips — añade URL arriba</div>');
    return;
  }
  // ── Interleave: distribuir clips YT en los gaps entre imágenes Flow ──
  const sortedFlow = [...flow].sort((a,b)=>a.start-b.start);

  // Calcular gaps entre Flow images
  const gaps = [];
  let prevEnd = secStart;
  for(const f of sortedFlow){
    if(f.start > prevEnd + 0.3)
      gaps.push({gap_end_before_flow: f, duration: f.start - prevEnd});
    prevEnd = f.end;
  }
  // Gap final (después del último Flow)
  if(prevEnd < secEnd - 0.3)
    gaps.push({gap_end_before_flow: null, duration: secEnd - prevEnd});

  // Distribuir clips proporcionalmente a duración de cada gap
  const totalGap = gaps.reduce((a,g)=>a+g.duration, 0) || 1;
  let ci = 0;
  // Build ordered list with time stamps for YT clips
  const ordered = [];
  for(const g of gaps){
    const n = Math.max(0, Math.round(clips.length * g.duration / totalGap));
    // Calcular el inicio del gap
    const gapStart = g.gap_end_before_flow
      ? g.gap_end_before_flow.start - g.duration
      : secEnd - g.duration;
    const clipSlot = g.duration / Math.max(n, 1);
    for(let i=0; i<n && ci<clips.length; i++, ci++){
      const c = {...clips[ci]};
      c._ytStart = gapStart + i * clipSlot;
      c._ytEnd   = c._ytStart + 5;
      ordered.push(c);
    }
    if(g.gap_end_before_flow)
      ordered.push(g.gap_end_before_flow);
  }
  // Remaining clips al final
  while(ci < clips.length){
    const c = {...clips[ci++]};
    c._ytStart = secEnd - 5;
    c._ytEnd   = secEnd;
    ordered.push(c);
  }
  // Flow items sin gap previo (start == secStart, o no había gap antes)
  for(const f of sortedFlow)
    if(!ordered.includes(f)) ordered.unshift(f);

  ordered.forEach((c, idx)=>{
    const isFlow = c.type==='flow';
    const card = document.createElement('div');
    card.className = `card ${isFlow?'flow-card':'yt-card'}${c.deleted?' deleted':''}`;
    const mediaHTML = c.thumb
      ? `<video src="${c.video}" poster="${c.thumb}" muted loop preload="none"
           style="width:100%;aspect-ratio:16/9;object-fit:cover;display:block;cursor:pointer;background:#111"
           onclick="openModal('${c.video}')"
           onmouseenter="this.play()" onmouseleave="this.pause();this.currentTime=0"></video>`
      : `<div style="width:100%;aspect-ratio:16/9;background:#111;display:flex;align-items:center;justify-content:center;color:#333;font-size:.65rem">${isFlow?'⏳ generando…':'📹'}</div>`;
    const timeHTML = isFlow
      ? `<div class="card-time">${fmtT(c.start)} → ${fmtT(c.end)}</div>`
      : `<div class="card-time">${c._ytStart!=null ? fmtT(c._ytStart)+' → '+fmtT(c._ytEnd) : c.duration+'s'}</div>`;
    const descHTML = isFlow
      ? `<div class="card-desc">${c.desc||c.covers||c.prompt||''}</div>
         ${c.trigger?`<span class="card-trigger">${c.trigger}</span>`:''}`
      : `<div class="card-desc">${c.filename||''}</div>`;
    const flowEp = isFlow ? `/api/flow/delete/${c.id}` : null;
    const cardId  = isFlow ? c.id : c.filename;
    card.innerHTML = `
      <div class="card-top">
        <span class="card-num">${idx+1}</span>
        <span class="${isFlow?'badge-flow':'badge-yt'}">${isFlow?'🟣 Flow':'🟠 YT'}</span>
      </div>
      ${timeHTML}${mediaHTML}${descHTML}
      ${isFlow ? '' : `<div class="card-actions">
        <button class="btn-del" onclick="rejectClip('${slug}','${c.filename}',this)">🔄 Reemplazar</button>
      </div>`}`;
    grid.appendChild(card);
  });
}

async function toggleFlowDel(key, slug, btn){
  const r = await fetch(`/api/flow/delete/${key}`,{method:'POST'});
  loadSection(slug);
}

async function rejectClip(slug, fname, btn){
  btn.disabled=true; btn.textContent='⏳';
  const r = await fetch(`/api/yt/reject/${slug}/${fname}`,{method:'POST'});
  const d = await r.json();
  if(d.replacement){
    const card = btn.closest('.card');
    if(card){
      const rep = d.replacement;
      const vid = card.querySelector('video');
      if(vid){
        vid.src = rep.video;
        vid.poster = rep.thumb + '?t=' + Date.now();
        vid.onclick = ()=>openModal(rep.video);
        vid.onmouseenter = function(){ this.play(); };
        vid.onmouseleave = function(){ this.pause(); this.currentTime=0; };
      }
      const descEl = card.querySelector('.card-desc');
      if(descEl) descEl.textContent = rep.filename;
      const timeEl = card.querySelector('.card-time');
      if(timeEl) timeEl.textContent = rep.duration + 's';
      btn.onclick = ()=>rejectClip(slug, rep.filename, btn);
    }
    btn.disabled=false; btn.textContent='🔄 Reemplazar';
  } else {
    btn.disabled=false; btn.textContent='🔄 Reemplazar';
    alert('Pool agotado para esta sección. Descarga más clips con la URL de YouTube.');
  }
}

async function startDl(slug){
  const url = document.getElementById(`url-${slug}`).value.trim();
  if(!url){ alert('Pega una URL de YouTube'); return; }
  const btn = document.getElementById(`dl-${slug}`);
  btn.disabled=true; btn.textContent='⏳ Descargando…';
  document.getElementById(`st-${slug}`).innerHTML = '<span>Iniciando descarga…</span>';
  const r = await fetch('/api/dl/start',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify({url,slug})});
  const d = await r.json();
  if(d.error){ btn.disabled=false; btn.textContent='⬇ Descargar clips'; alert(d.error); return; }
  pollDl(d.job_id,slug,btn);
}

async function pollDl(jid,slug,btn){
  let dots=0;
  while(true){
    await new Promise(res=>setTimeout(res,3000));
    const d = await fetch(`/api/dl/status/${jid}`).then(r=>r.json());
    dots=(dots+1)%4;
    const st=document.getElementById(`st-${slug}`);
    if(d.done){
      btn.disabled=false; btn.textContent='⬇ Descargar clips';
      if(d.error) st.innerHTML=`<span class="err">Error: ${d.error}</span>`;
      else st.innerHTML=`<span class="ok">✓ +${d.added} clips descargados — recargando…</span>`;
      await loadSection(slug);
      if(!d.error) st.innerHTML=`<span class="ok">✓ +${d.added} clips listos</span>`;
      return;
    }
    if(d.error){ st.innerHTML=`<span class="err">Error: ${d.error}</span>`; btn.disabled=false; btn.textContent='⬇ Descargar clips'; return; }
    st.innerHTML=`<span class="warn">⏳ Descargando y cortando clips${'…'.slice(0,dots+1)}</span>`;
  }
}

async function handleFiles(evt,slug){ await uploadFiles(slug,evt.target.files); }
async function handleDrop(evt,slug){
  evt.preventDefault();
  document.getElementById(`drop-${slug}`).classList.remove('over');
  await uploadFiles(slug,evt.dataTransfer.files);
}
async function uploadFiles(slug,files){
  const st=document.getElementById(`st-${slug}`);
  st.innerHTML=`<span>⏳ Subiendo ${files.length} archivo(s)…</span>`;
  let ok=0;
  for(const f of files){
    const fd=new FormData(); fd.append('file',f);
    const d=await fetch(`/api/upload/${slug}`,{method:'POST',body:fd}).then(r=>r.json());
    if(d.ok) ok++;
  }
  st.innerHTML=`<span class="ok">✓ ${ok}/${files.length} subido(s)</span>`;
  loadSection(slug);
}

function openModal(url){
  if(!url) return;
  const v=document.getElementById('modal-vid');
  v.src=url; v.play();
  document.getElementById('modal').classList.add('show');
}
function closeModal(){
  const v=document.getElementById('modal-vid');
  v.pause(); v.src='';
  document.getElementById('modal').classList.remove('show');
}
document.addEventListener('keydown',e=>{ if(e.key==='Escape') closeModal(); });

init();

async function aprobarTodos(){
  const btn = document.getElementById('btn-aprobar-todos');
  btn.disabled = true; btn.textContent = '⏳ Aprobando…';
  try {
    const r = await fetch('/api/aprobar', {method:'POST'});
    const d = await r.json();
    if(d.ok){
      btn.textContent = `✅ Aprobado (${d.total} clips)`;
      btn.style.background = '#16a34a';
    } else {
      btn.textContent = '❌ Error'; btn.disabled = false;
    }
  } catch(e){ btn.textContent = '❌ Error'; btn.disabled = false; }
}
</script>
</body>
</html>
"""

@app.route("/")
@app.route("/aprobar/<canal>/<personaje>/")
def index(**kw):
    return HTML

@app.route("/api/aprobar", methods=["POST"])
def api_aprobar():
    """Guarda aprobados.json en el ORDEN INTERCALADO exacto del dashboard."""
    secs = get_secciones()
    all_flow = get_all_flow()
    meta = load_meta()
    aprobados = []

    for s in secs:
        slug     = s["slug"]
        sec_start = s["start_s"]
        sec_end   = s["end_s"]

        # Flow de esta sección ordenado por tiempo
        flow_sec = sorted([f for f in all_flow if sec_start <= f["start"] < sec_end],
                          key=lambda x: x["start"])

        # YT clips de esta sección
        pool      = _pool_dir(slug)
        deleted   = set(meta.get("deleted_yt_clips",  {}).get(slug, {}).keys())
        rejected  = set(meta.get("rejected_yt_clips", {}).get(slug, {}).keys())
        excluidos = deleted | rejected
        sa = meta.get("section_assignments", {}).get(slug, [])
        if sa:
            yt_clips = [pool / n for n in sa if (pool / n).exists() and n not in excluidos]
        else:
            yt_clips = sorted([c for c in pool.glob("*.mp4") if c.name not in excluidos])

        n_yt = len(yt_clips)

        # ── Interleave igual al JS de renderSection() ──────────────────────────
        # Calcular gaps entre Flow images
        gaps = []
        prev_end = sec_start
        for f in flow_sec:
            if f["start"] > prev_end + 0.3:
                gaps.append({"flow": f, "duration": f["start"] - prev_end})
            prev_end = f["end"]
        if prev_end < sec_end - 0.3:
            gaps.append({"flow": None, "duration": sec_end - prev_end})

        total_gap = sum(g["duration"] for g in gaps) or 1
        ci = 0
        ordered = []
        for g in gaps:
            n = max(0, round(n_yt * g["duration"] / total_gap))
            for _ in range(n):
                if ci < n_yt:
                    ordered.append(("yt", yt_clips[ci])); ci += 1
            if g["flow"]:
                ordered.append(("flow", g["flow"]))
        while ci < n_yt:
            ordered.append(("yt", yt_clips[ci])); ci += 1
        # Flow sin gap previo al inicio
        flow_in_ordered = {id(g["flow"]) for g in gaps if g["flow"]}
        for f in flow_sec:
            if id(f) not in flow_in_ordered:
                ordered.insert(0, ("flow", f))

        # ── Foto animada como primer clip del personaje ───────────────────────
        is_member = slug not in ("HOOK", "CIERRE")
        if is_member:
            foto_path = CARPETA / "fotos_protagonista" / slug / "foto_animada.mp4"
            if foto_path.exists():
                # Usar sec_start real del audio — el render clipa los flow que lo sobrepasen
                aprobados.append({"type": "foto", "file": str(foto_path),
                                  "slug": slug, "start": sec_start, "end": sec_start + 5})

        # ── Serializar ────────────────────────────────────────────────────────
        for typ, item in ordered:
            if typ == "flow":
                fid = item["id"]
                candidates = list(IMG_DIR.glob(f"{fid}_zp.mp4")) + list(IMG_DIR.glob(f"{fid}.mp4"))
                clip_path = candidates[0] if candidates else None
                if clip_path and clip_path.exists():
                    aprobados.append({"type": "flow", "id": fid,
                                      "file": str(clip_path), "slug": slug,
                                      "start": item["start"], "end": item["end"],
                                      "sec_end": sec_end})
            else:
                aprobados.append({"type": "yt", "file": str(item),
                                  "slug": slug, "filename": item.name})

    out = CARPETA / "05-montaje" / "aprobados.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(aprobados, indent=2, ensure_ascii=False))
    return jsonify({"ok": True, "total": len(aprobados), "file": str(out)})

if __name__ == "__main__":
    # Cargar clips de iCloud para cada personaje antes de arrancar
    print("\n[iCloud] Buscando clips en iCloud/Artistas...")
    _init_icloud_all()

    secs = get_secciones()
    all_flow = get_all_flow()
    print(f"\n{'='*62}")
    print(f"  DASHBOARD DINASTÍA — {CARPETA.name.upper()}")
    print(f"  MP3 : {MP3.name if MP3 else '— no encontrado'}")
    print(f"  Secciones:")
    for s in secs:
        fc = len([f for f in all_flow if s["start_s"] <= f["start"] < s["end_s"]])
        print(f"    {s['slug']:32s}  {fmt_t(s['start_s'])} – {fmt_t(s['end_s'])}  Flow:{fc}")
    print(f"  🌐 http://localhost:{PORT}")
    print(f"{'='*62}\n")
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
