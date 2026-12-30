#!/usr/bin/env python3
"""
generar_intro_clip.py — Genera intro_clip.mp3 rotable para Arco 8.

Elige aleatoriamente una variante de texto Y una voz entre las disponibles.
Luego concatena: intro_clip.mp3 + <personaje>.mp3 → <personaje>_con_intro.mp3
El render.py usará el _con_intro.mp3 automáticamente (sorted()[0] con prefijo _
va primero — renombrar a nombre sin guión bajo).

Uso:
  python3 generar_intro_clip.py riqueza/yolanda_andrade_arco8/  "Yolanda Andrade"
  python3 generar_intro_clip.py riqueza/yolanda_andrade_arco8/  "Yolanda Andrade"  --variante 3
  python3 generar_intro_clip.py riqueza/yolanda_andrade_arco8/  "Yolanda Andrade"  --solo-tts
"""

import sys, os, json, time, pathlib, uuid, random, subprocess, re, argparse
import urllib.request, urllib.error

# ─── VOCES ROTABLES ──────────────────────────────────────────────────────────
# Agregar más voces aquí a medida que el usuario las proporcione
VOCES = [
    "fishaudio_08c64d3e2b3441ddae257a8b4269218a",
    "fishaudio_db109423063445589b97537646493185",
]

# ─── TEXTOS ROTABLES ─────────────────────────────────────────────────────────
# [NOMBRE] se reemplaza con el nombre real del personaje
# [EL_ELLA] / [DEL_DE_LA] / [LO_LA] se reemplazan según género detectado
# Regla: NUNCA afirmar muerte/diagnóstico directo — siempre lenguaje ambiguo
# Anti-fingerprint: cada variante tiene estructura y ritmo distintos
VARIANTES = [
    # 1 — comunidad conmocionada
    "Estamos en shock. Acabamos de recibir una noticia que nadie quería escuchar sobre [NOMBRE]. Lo que está pasando con [EL_ELLA] en este momento nos tiene con el corazón destrozado.",

    # 2 — confirmación de medios
    "Medios de comunicación acaban de confirmar algo sobre [NOMBRE] que ha dejado a toda la comunidad sin palabras. Una noticia devastadora que nadie esperaba recibir hoy.",

    # 3 — corto y directo
    "Lo que acaba de ocurrir con [NOMBRE] tiene a todos llorando. Una noticia que cambió todo en cuestión de horas.",

    # 4 — incredulidad colectiva
    "No podemos creer lo que estamos viendo. Las últimas horas han sido muy difíciles para quienes seguimos de cerca a [NOMBRE]. Esto es lo que se sabe hasta ahora.",

    # 5 — familia rompe silencio
    "Acabamos de enterarnos de algo sobre [NOMBRE] que nos dejó sin aliento. Su familia acaba de romper el silencio y lo que dijeron lo cambia todo.",

    # 6 — nadie lo esperaba
    "Una noticia que sacudió a todos los que amamos a [NOMBRE]. Lo que está viviendo [EL_ELLA] en este momento es algo que ninguno de nosotros esperaba.",

    # 7 — mundo del espectáculo
    "El mundo del espectáculo está conmocionado. Algo acaba de ocurrir con [NOMBRE] que nadie se imaginaba y los detalles son devastadores.",

    # 8 — amanecer con noticia
    "Hoy amanecimos con una noticia que nos rompió el alma. [NOMBRE] está en boca de todos y lo que se reveló en las últimas horas no tiene precedentes.",

    # 9 — corazón en la mano
    "No sabemos cómo decirles esto. Lo que está pasando con [NOMBRE] en este momento es algo que nos tiene a todos con el corazón en la mano.",

    # 10 — medios ya no pueden callarlo
    "Algo muy serio acaba de ocurrir con [NOMBRE] y los medios ya no pueden callarlo. Lo que se confirmó hoy dejó a todos sus seguidores destrozados.",
]

# Nombres típicamente masculinos (expandir según necesidad)
_NOMBRES_MASCULINOS = {
    "jean", "carlos", "jose", "luis", "miguel", "rafael", "roberto", "mario",
    "antonio", "jorge", "manuel", "pedro", "francisco", "juan", "andres",
    "alejandro", "fernando", "guillermo", "victor", "hector", "alberto",
    "diego", "gabriel", "david", "daniel", "pablo", "Ricardo", "Ricardo",
    "guy", "roberto", "arnaldo", "marco", "simon", "felix", "oscar",
    "enrique", "javier", "sergio", "omar", "ivan", "cesar", "alan",
}

def detectar_genero(nombre: str) -> str:
    """Devuelve 'm' o 'f' según el primer nombre."""
    primer = nombre.strip().split()[0].lower()
    # quitar tildes básicas
    primer = primer.replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    if primer in _NOMBRES_MASCULINOS:
        return "m"
    # heurística: termina en 'a' → femenino, en 'o'/'e' → masculino
    if primer.endswith("a"):
        return "f"
    return "m"  # default masculino si hay duda

def aplicar_genero(texto: str, genero: str) -> str:
    el_ella  = "él"   if genero == "m" else "ella"
    del_dela = "del"  if genero == "m" else "de la"
    lo_la    = "lo"   if genero == "m" else "la"
    return (texto
        .replace("[EL_ELLA]",  el_ella)
        .replace("[DEL_DE_LA]", del_dela)
        .replace("[LO_LA]",    lo_la)
    )

# ─── CONFIG TTS (igual que tts_single.py) ────────────────────────────────────
AI33_BASE    = "https://api.ai33.pro"
TTS_PATH     = "/v3/text-to-speech"
TASK_PATH    = "/v3/task"
KEY_FILE     = pathlib.Path.home() / ".ai33_key"
SPEED        = "0.95"
POLL_SECONDS = 8
MAX_WAIT     = 300  # 5 min — intro es corta, no necesita 15 min

FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")


# ─── HELPERS TTS ─────────────────────────────────────────────────────────────
def encode_multipart(fields):
    boundary = uuid.uuid4().hex
    body = b""
    for key, value in fields.items():
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode()
        body += str(value).encode("utf-8") + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def tts_ai33(text, voice_id, out_mp3):
    api_key = KEY_FILE.read_text().strip() if KEY_FILE.exists() else ""
    if not api_key:
        print(f"⛔ Sin API key en {KEY_FILE}"); return False

    body, ct = encode_multipart({
        "text": text, "voice_id": voice_id,
        "speed": SPEED, "with_transcript": "false",
    })
    headers = {"xi-api-key": api_key, "Content-Type": ct}

    # POST
    print(f"  → Enviando TTS ({len(text)} chars) | voz={voice_id[:30]}...")
    try:
        req = urllib.request.Request(f"{AI33_BASE}{TTS_PATH}", data=body, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read().decode())
    except Exception as e:
        print(f"  ⛔ POST falló: {e}"); return False

    task_id = (resp.get("task_id") or "").strip()
    if not task_id:
        print(f"  ⛔ Sin task_id. Respuesta: {resp}"); return False
    print(f"  → task_id={task_id} — esperando...")

    # POLL
    poll_url = f"{AI33_BASE}{TASK_PATH}/{task_id}"
    start = time.time()
    audio_url = ""
    while time.time() - start < MAX_WAIT:
        time.sleep(POLL_SECONDS)
        try:
            req2 = urllib.request.Request(poll_url, headers={"xi-api-key": api_key})
            with urllib.request.urlopen(req2, timeout=30) as r2:
                r2data = json.loads(r2.read().decode())
        except Exception:
            continue
        inner = r2data.get("data") or r2data
        status = (inner.get("status") or "").strip()
        print(f"  status={status} ({int(time.time()-start)}s)")
        if status == "done":
            meta = inner.get("metadata") or {}
            audio_url = (meta.get("audio_url") or inner.get("audio_url") or "").strip()
            break
        elif status in ("error", "failed"):
            print(f"  ⛔ Error en tarea: {inner}"); return False

    if not audio_url:
        print("  ⛔ Timeout o sin audio_url"); return False

    time.sleep(2)
    result = subprocess.run(["curl", "-sL", "-o", out_mp3, audio_url], timeout=60, capture_output=True)
    if result.returncode != 0 or not pathlib.Path(out_mp3).exists():
        print("  ⛔ Falló la descarga"); return False

    size = pathlib.Path(out_mp3).stat().st_size
    print(f"  ✓ intro_clip.mp3 guardado ({size//1024} KB)")
    return True


# ─── CONCAT intro + guion ────────────────────────────────────────────────────
def get_duration(mp3_path):
    """Retorna duración en segundos vía ffprobe."""
    out = subprocess.check_output([
        "ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(mp3_path)
    ], stderr=subprocess.DEVNULL)
    return float(json.loads(out)["format"]["duration"])


def concat_audios(intro_mp3, guion_mp3, out_mp3):
    """Concatena intro + guion con 0.3s de silencio, re-encodeando para timestamps continuos."""
    # aresample explícito evita el bug de libmp3lame con padding inadecuado
    subprocess.run([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", intro_mp3, "-i", guion_mp3,
        "-filter_complex",
        "[0:a]aresample=44100[a0];[1:a]aresample=44100[a1];[a0][a1]concat=n=2:v=0:a=1[out]",
        "-map", "[out]",
        "-ar", "44100", "-ac", "2",
        "-codec:a", "libmp3lame", "-b:a", "128k", "-y", out_mp3
    ], check=True)
    size = pathlib.Path(out_mp3).stat().st_size
    print(f"  ✓ Audio final: {pathlib.Path(out_mp3).name} ({size//1024} KB)")
    return True


def patch_timeline(carpeta, intro_dur):
    """
    Desplaza todos los segmentos del timeline +intro_dur segundos.
    Los primeros intro_dur segundos quedan sin segmento IA → render.py
    los cubre automáticamente con clips de YT, como hace con cualquier gap.
    """
    tl_path = carpeta / "05-montaje" / "timeline.json"
    if not tl_path.exists():
        print(f"  ⚠ No encontré timeline.json en {tl_path} — omitiendo patch.")
        return False

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    segs = tl.get("visual_timeline", [])

    # Evitar doble patch
    if tl.get("_intro_patch_dur"):
        print(f"  ⚠ timeline.json ya fue patcheado ({tl['_intro_patch_dur']}s) — omitiendo.")
        return False

    offset = round(intro_dur + 0.3, 2)  # +0.3s del silencio entre intro y guion

    for s in segs:
        s["start_seconds"] = round(s["start_seconds"] + offset, 2)
        s["end_seconds"]   = round(s["end_seconds"]   + offset, 2)

    tl["_intro_patch_dur"] = offset  # marca para evitar doble patch

    # Backup antes de modificar
    backup = tl_path.parent / "timeline_pre_intro.json"
    backup.write_text(json.dumps(json.loads(tl_path.read_text()), indent=2, ensure_ascii=False))

    tl_path.write_text(json.dumps(tl, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ timeline.json: {len(segs)} segmentos desplazados +{offset}s")
    print(f"  ✓ t=0–{offset}s cubierto con clips YT automáticamente (render.py)")
    print(f"  ✓ Backup: timeline_pre_intro.json")
    return True


# ─── MAIN ────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("carpeta", help="Carpeta del personaje (ej: riqueza/yolanda_andrade_arco8/)")
    parser.add_argument("nombre", help='Nombre del personaje (ej: "Yolanda Andrade")')
    parser.add_argument("--variante", type=int, default=0,
                        help="Forzar variante 1-10 (default: aleatoria)")
    parser.add_argument("--voz", default="",
                        help="Forzar voice_id (default: aleatoria entre VOCES)")
    parser.add_argument("--solo-tts", action="store_true",
                        help="Solo generar intro_clip.mp3, sin concatenar al guion")
    parser.add_argument("--solo-patch", action="store_true",
                        help="Solo patchear timeline.json con la duración de intro_clip.mp3 existente")
    args = parser.parse_args()

    carpeta = pathlib.Path(args.carpeta)
    import opciones_video
    if not opciones_video.puesta(carpeta, "intro"):
        print("Intro apagada en este video: no se genera ni se concatena.")
        sys.exit(0)
    if not carpeta.is_dir():
        print(f"⛔ No existe la carpeta: {carpeta}"); sys.exit(1)

    nombre = args.nombre.strip()
    genero = detectar_genero(nombre)

    # Elegir variante
    if args.variante and 1 <= args.variante <= len(VARIANTES):
        idx = args.variante - 1
    else:
        idx = random.randint(0, len(VARIANTES) - 1)
    texto = VARIANTES[idx].replace("[NOMBRE]", nombre)
    texto = aplicar_genero(texto, genero)
    print(f"\n{'='*55}")
    print(f"  INTRO CLIP — {nombre} (género: {'masculino' if genero=='m' else 'femenino'})")
    print(f"  Variante  : {idx+1}/{len(VARIANTES)}")

    # Elegir voz
    voz = args.voz.strip() if args.voz else random.choice(VOCES)
    print(f"  Voz       : {voz[:40]}")
    print(f"  Texto     : {texto[:80]}...")
    print(f"{'='*55}\n")

    intro_mp3 = str(carpeta / "_intro_clip.mp3")

    # Si ya existe intro_clip.mp3 no regenerar (evitar gastar créditos)
    if pathlib.Path(intro_mp3).exists():
        kb = pathlib.Path(intro_mp3).stat().st_size // 1024
        print(f"ℹ️  intro_clip.mp3 ya existe ({kb} KB) — usando el existente.")
        print(f"   Para regenerar: borrar {intro_mp3} y volver a correr.")
    else:
        ok = tts_ai33(texto, voz, intro_mp3)
        if not ok:
            print("⛔ No se pudo generar intro_clip.mp3"); sys.exit(1)

    if args.solo_patch:
        intro_mp3_path = carpeta / "_intro_clip.mp3"
        if not intro_mp3_path.exists():
            print(f"⛔ No existe intro_clip.mp3 en {carpeta}"); sys.exit(1)
        intro_dur = get_duration(str(intro_mp3_path))
        print(f"\n  Modo --solo-patch: intro_clip.mp3 = {intro_dur:.1f}s")
        patch_timeline(carpeta, intro_dur)
        sys.exit(0)

    if args.solo_tts:
        intro_dur = get_duration(intro_mp3)
        print(f"\n✓ Modo --solo-tts: intro_clip.mp3 listo ({intro_dur:.1f}s). Sin concat.")
        print(f"  Para patchear el timeline corré sin --solo-tts después de tener el guion MP3.")
        sys.exit(0)

    # Buscar guion principal
    mp3s = sorted([
        f for f in carpeta.glob("*.mp3")
        if f.name != "_intro_clip.mp3"
        and "_test" not in f.name
        and "_src" not in f.name
        and "intro_clip" not in f.name
        and not f.name.startswith("_")
    ])
    if not mp3s:
        print("⛔ No encontré el MP3 del guion en la carpeta."); sys.exit(1)

    guion_mp3 = str(mp3s[0])
    print(f"\nGuion MP3 : {mp3s[0].name}")

    # Output: mismo nombre que el guion pero con _intro_ antes del stem
    out_name = mp3s[0].stem + "_final.mp3"
    out_mp3  = str(carpeta / out_name)

    print(f"Concat    : intro_clip.mp3 + {mp3s[0].name} → {out_name}")
    ok = concat_audios(intro_mp3, guion_mp3, out_mp3)
    if not ok:
        print("⛔ Falló el concat"); sys.exit(1)

    # Guardar registro de qué variante y voz se usaron (anti-fingerprint tracking)
    registro = carpeta / "intro_clip_registro.json"
    reg = {}
    if registro.exists():
        try: reg = json.loads(registro.read_text())
        except: pass
    reg = {"variante": idx+1, "texto": texto, "voz": voz, "guion": mp3s[0].name, "output": out_name}
    registro.write_text(json.dumps(reg, indent=2, ensure_ascii=False))

    # Medir duración del intro para patchear el timeline
    intro_dur = get_duration(intro_mp3)
    print(f"\nIntro duración: {intro_dur:.1f}s → desplazando timeline +{intro_dur+0.3:.1f}s")
    patch_timeline(carpeta, intro_dur)

    print(f"\n✓ Audio listo para render: {out_name}")
    print(f"  render.py tomará {out_name} automáticamente.")
    print(f"\n  Anti-fingerprint: variante {idx+1}, voz {voz[:25]}...")
    print(f"  NOTA: si regenerás el timeline, borrá intro_clip.mp3 y volvé a correr este script.")


if __name__ == "__main__":
    main()
