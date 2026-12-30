#!/usr/bin/env python3
"""
render_dinastia.py — Render Arco 9 Dinastía.

Lee 05-montaje/aprobados.json (generado por dashboard_dinastia.py).
Cada entrada tiene:
  {"type": "flow", "file": "...", "start": X, "end": Y, "slug": "..."}
  {"type": "yt",   "file": "...", "slug": "..."}

Estrategia:
  1. Ordena los items: Flow en su segundo exacto; YT distribuidos en los gaps.
  2. Aplica efectos anti-fingerprint a clips YT (apply_effects de render.py).
  3. Flow: strip_and_trim a duración exacta del slot.
  4. Concat todo + mezcla con MP3 → _final.mp4

Uso: python3 render_dinastia.py riqueza/hijos_vicente_fernandez/ [--preview 120]
"""
import sys, json, math, random, subprocess, pathlib, tempfile, argparse, shutil

FFMPEG  = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
ZOOM    = 1.04
NOISE   = 9

def run(cmd, check=True, capture=False):
    return subprocess.run(cmd, check=check, capture_output=capture, text=capture)

def get_duration(p):
    r = run([FFPROBE,"-v","error","-show_entries","format=duration",
             "-of","default=nokey=1:noprint_wrappers=1",str(p)], capture=True)
    return float(r.stdout.strip())

def get_fps(p):
    r = run([FFPROBE,"-v","error","-select_streams","v:0",
             "-show_entries","stream=r_frame_rate",
             "-of","default=nokey=1:noprint_wrappers=1",str(p)], capture=True)
    s = r.stdout.strip()
    if "/" in s:
        a,b = s.split("/"); return f"{a}/{b}"
    return s or "30"

def get_wh(p):
    r = run([FFPROBE,"-v","error","-select_streams","v:0",
             "-show_entries","stream=width,height",
             "-of","csv=p=0",str(p)], capture=True)
    parts = r.stdout.strip().split(",")
    return int(parts[0]), int(parts[1])

def apply_effects(src, dst, flip, fps, width, height, duration=None):
    if flip:      # en espejo solo si no se lee ninguna letra
        import clip_texto
        flip = clip_texto.puede_voltear(src)
    speed = random.uniform(0.98, 1.02)
    pts = f"setpts={1/speed:.4f}*PTS"
    cl,cr,ct,cb = [random.randint(1,3) for _ in range(4)]
    crop_asym = (f"scale=iw*{ZOOM}:ih*{ZOOM},"
                 f"crop=iw/{ZOOM}:ih/{ZOOM},"
                 f"crop=iw-{cl+cr}:ih-{ct+cb}:{cl}:{ct},"
                 f"scale=trunc((iw+{cl+cr})/2)*2:trunc((ih+{ct+cb})/2)*2")
    br  = random.uniform(-0.03, 0.03)
    sat = random.uniform(0.92, 1.08)
    vf = ",".join([crop_asym, pts,
                   *(["hflip"] if flip else []),
                   f"eq=brightness={br:.3f}:saturation={sat:.3f}",
                   f"scale={width}:{height}:force_original_aspect_ratio=disable",
                   f"fps={fps}"])
    cmd = [FFMPEG,"-hide_banner","-loglevel","error","-nostdin",
           "-i",str(src),"-vf",vf]
    if duration:
        cmd += ["-t", str(duration)]
    cmd += ["-c:v","libx264","-preset","ultrafast","-crf","28",
            "-pix_fmt","yuv420p","-an","-y",str(dst)]
    run(cmd)

def strip_and_trim(src, dst, duration, fps, width, height):
    vf = f"scale={width}:{height}:force_original_aspect_ratio=disable,fps={fps}"
    run([FFMPEG,"-hide_banner","-loglevel","error","-nostdin",
         "-i",str(src),"-t",str(duration),"-vf",vf,
         "-c:v","libx264","-preset","ultrafast","-crf","28",
         "-pix_fmt","yuv420p","-an","-y",str(dst)])

def fmt_t(s):
    s = int(s)
    return f"{s//60}:{s%60:02d}"

def validate_alignment(timeline, slot_dur):
    """Verifica que la foto de cada personaje arranque cuando el audio lo menciona.

    timeline entries: (typ, item, dur, real_dur)
      real_dur = duración medida con ffprobe del archivo temporal procesado.
      Si no se midió (segmento saltado), real_dur == dur (fallback teórico).
    """
    print("\n── Validación de alineación audio↔video (duraciones REALES) ─")
    video_t  = 0.0
    issues   = []
    for entry in timeline:
        typ, item, dur, real_dur = entry
        if typ == "foto":
            slug        = item.get("slug", "?")
            audio_start = item.get("start", 0)
            diff        = video_t - audio_start
            status      = "✅" if abs(diff) <= 2 else ("⚠ " if abs(diff) <= 10 else "❌")
            arrow       = "adelante" if diff > 0 else "atrás"
            print(f"  {status} {slug:<20s}  video={fmt_t(video_t)}  audio={fmt_t(audio_start)}  "
                  f"diff={diff:+.1f}s{' ← '+arrow if abs(diff) > 2 else ''}")
            if abs(diff) > 10:
                issues.append(slug)
        video_t += real_dur
    print("─────────────────────────────────────────────────────────────")
    if not issues:
        print("✅ Todos los personajes alineados (diff ≤ 10s en video real)")
    else:
        print(f"❌ {len(issues)} personaje(s) con desalineación > 10s: {', '.join(issues)}")
    print()
    return issues

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--preview", type=int, default=0)
    args = ap.parse_args()

    carpeta = pathlib.Path(args.carpeta).resolve()
    aprobados_f = carpeta / "05-montaje" / "aprobados.json"
    if not aprobados_f.exists():
        print("ERROR: no existe aprobados.json — aprueba primero desde el dashboard"); sys.exit(1)

    mp3s = sorted([f for f in carpeta.glob("*.mp3") if "_test" not in f.name])
    if not mp3s: print("ERROR: no hay .mp3"); sys.exit(1)
    audio_file = mp3s[0]
    audio_dur  = get_duration(audio_file)
    if args.preview: audio_dur = min(audio_dur, args.preview)
    print(f"Audio: {audio_file.name} ({audio_dur:.1f}s)")

    items = json.loads(aprobados_f.read_text())
    # Filtrar flow que supere audio_dur
    items = [i for i in items if not (i["type"] == "flow" and i.get("start", 0) >= audio_dur)]

    n_flow = sum(1 for i in items if i["type"] == "flow")
    n_foto = sum(1 for i in items if i["type"] == "foto")
    n_yt   = sum(1 for i in items if i["type"] == "yt")
    print(f"aprobados.json: {n_flow} Flow + {n_foto} Foto + {n_yt} YT = {len(items)} total")

    # ── Detectar resolución y fps de referencia ─────────────────────────────────
    ref = next((pathlib.Path(i["file"]) for i in items if i["type"]=="yt" and pathlib.Path(i["file"]).exists()), None)
    if not ref: print("ERROR: no hay clips YT disponibles"); sys.exit(1)
    W, H = get_wh(ref)
    FPS  = get_fps(ref)
    print(f"Resolución referencia: {W}x{H} @ {FPS}fps")

    # ── Calcular slot_dur POR SECCIÓN para alinear video con audio ───────────────
    # Las fotos marcan los límites de sección: su "start" = comienzo de la sección
    foto_entries = [(i, item) for i, item in enumerate(items) if item["type"] == "foto"]

    # Mapa slug → (sec_start, sec_end)
    slug_bounds = {}
    # Sección HOOK: de 0 hasta la primera foto
    hook_end = foto_entries[0][1]["start"] if foto_entries else audio_dur
    slug_bounds["HOOK"] = (0.0, hook_end)
    # Secciones de personajes
    for k, (_, foto) in enumerate(foto_entries):
        s = foto["start"]
        e = foto_entries[k+1][1]["start"] if k+1 < len(foto_entries) else audio_dur
        slug_bounds[foto["slug"]] = (s, e)

    # Para cada slug calcular slot_dur_yt
    slug_yt_slot = {}
    for slug, (sec_s, sec_e) in slug_bounds.items():
        sec_items  = [i for i in items if i.get("slug") == slug]
        n_yt_sec   = sum(1 for i in sec_items if i["type"] == "yt")
        # Usar la misma fórmula de clipping que el render para flow exacto
        flow_total = sum(
            max(1.0, min(i["end"], i.get("sec_end", i["end"])) - i["start"])
            for i in sec_items if i["type"] in ("flow", "foto")
        )
        available  = (sec_e - sec_s) - flow_total
        if n_yt_sec > 0:
            yt_s = available / n_yt_sec
            yt_s = max(3.0, min(8.0, yt_s))
        else:
            yt_s = 5.0
        slug_yt_slot[slug] = yt_s

    # slot_dur global (fallback)
    slot_dur = audio_dur / max(len(items), 1)
    slot_dur = max(3.0, min(8.0, slot_dur))

    print("Slots YT por sección:")
    for slug, s in slug_yt_slot.items():
        sec_s, sec_e = slug_bounds[slug]
        print(f"  {slug:<30s}  {fmt_t(sec_s)}–{fmt_t(sec_e)}  slot={s:.2f}s")

    timeline = []
    for item in items:
        if item["type"] in ("flow", "foto"):
            # Clipar al sec_end si el flow cruza la frontera de sección
            clip_end = min(item["end"], item.get("sec_end", item["end"]))
            dur = max(1.0, clip_end - item["start"])
            timeline.append((item["type"], item, dur, dur))  # real_dur se actualiza en el loop
        else:
            slug = item.get("slug", "")
            dur  = slug_yt_slot.get(slug, slot_dur)
            timeline.append(("yt", item, dur, dur))

    print(f"Timeline: {len(timeline)} segmentos")

    # ── Render de cada segmento ─────────────────────────────────────────────────
    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="render_dinastia_"))
    print(f"Tmp: {tmp_dir}")
    processed = []
    for idx, seg in enumerate(timeline):
        typ, item, dur = seg
        src = pathlib.Path(item["file"])
        dst = tmp_dir / f"seg_{idx:05d}.mp4"
        if not src.exists():
            print(f"  [{idx+1}/{len(timeline)}] ⚠ no existe: {src.name} — saltando")
            continue
        pct = round((idx+1)/len(timeline)*100)
        label = src.name
        print(f"  [{idx+1}/{len(timeline)}] {pct}% {typ} {label} ({dur:.1f}s)", end="\r", flush=True)
        real_dur = dur  # fallback teórico
        try:
            if typ in ("flow", "foto"):
                strip_and_trim(src, dst, dur, FPS, W, H)
            else:
                flip = random.random() < 0.5
                apply_effects(src, dst, flip, FPS, W, H, duration=dur)
            if dst.exists() and dst.stat().st_size > 1000:
                real_dur = get_duration(dst)  # duración real medida
                processed.append(dst)
        except Exception as e:
            print(f"\n  ⚠ error en {label}: {e}")
        # Guardar real_dur en la tupla para el validador
        timeline[idx] = (typ, item, dur, real_dur)

    print(f"\n✓ {len(processed)} segmentos procesados")

    # ── Concat ─────────────────────────────────────────────────────────────────
    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p}'" for p in processed))
    concat_mp4  = tmp_dir / "concat.mp4"
    print("Concatenando…")
    run([FFMPEG,"-hide_banner","-loglevel","error","-nostdin",
         "-f","concat","-safe","0","-i",str(concat_list),
         "-fflags","+genpts","-c","copy","-y",str(concat_mp4)])

    # ── Mix con audio ───────────────────────────────────────────────────────────
    personaje  = carpeta.name
    suffix     = f"_preview{args.preview}s" if args.preview else ""
    output     = carpeta / f"{personaje}_final{suffix}.mp4"
    print(f"Mezclando audio → {output.name}…")
    run([FFMPEG,"-hide_banner","-loglevel","error","-nostdin",
         "-i",str(concat_mp4),"-i",str(audio_file),
         "-map","0:v:0","-map","1:a:0",
         "-c:v","copy","-c:a","aac","-b:a","128k",
         "-shortest","-fflags","+genpts",
         "-y",str(output)])

    shutil.rmtree(tmp_dir, ignore_errors=True)
    dur_out = get_duration(output)
    size_mb = output.stat().st_size / 1024 / 1024
    print(f"\n✅ {output.name}  {dur_out:.1f}s  {size_mb:.1f}MB")

    validate_alignment(timeline, slot_dur)  # slot_dur mantenido por compatibilidad, no se usa

if __name__ == "__main__":
    main()
