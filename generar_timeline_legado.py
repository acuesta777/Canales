#!/usr/bin/env python3
"""
generar_timeline_legado.py — Planificador visual para canal Legado Cinematográfico.

Lee el SRT del video → Gemini analiza cada segmento → asigna fuente de imagen
→ genera 05-montaje/timeline.json anclado al audio.

Triggers válidos (13):
  ÉPICA:   place · cinema · concert · press
  DRAMA:   poverty · romance · funeral · illness · hospital · document · interior · accident · money

Fuentes posibles:
  - "flow" : imagen generada con Google Flow (cinematic hyperrealistic)

Uso:
    python3 generar_timeline_legado.py riqueza/john_travolta/
"""

import sys, re, json, pathlib, time, os
import urllib.request, urllib.error

BATCH_SECONDS   = 90
MAX_SEG_SECS    = 8.0
MIN_SEG_SECS    = 2.0
PRIORITY_WINDOW = 180

HOME        = pathlib.Path.home()
KEY_FILE    = HOME / ".openrouter_key"
OR_MODEL    = "google/gemini-2.5-flash-lite"
OR_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM_PROMPT = """You are a Visual Timeline Planner for a Spanish-language YouTube channel about iconic cultural figures called "Legado Cinematográfico". The channel's brand is HUMAN DRAMA — poverty, sacrifice, betrayal, redemption, and the intimate truth behind public legends.

CONTEXT: The video has real celebrity footage in the background. Your job is to find 7–15 moments in the first 10 minutes of narration where an IMAGE INSERT would reinforce the story. You have 13 trigger types — use all of them.

TRIGGER TYPES — insert ONLY when one of these is clearly present:

EPIC TRIGGERS (the icon's public world):
- PLACE: any real location mentioned — state, city, town, neighborhood, country, road, highway, street, building. Fire at the EXACT timestamp where the location name appears, including second 0 if it's the first word.
- CINEMA: film role, movie premiere, cinema, filming a scene — película, cine, premiere, rodaje, actuación, escena
  → Visual: vintage movie theater marquee at night, empty cinema seats with screen glowing, film reel on a projector, premiere red carpet (no faces)
- CONCERT: concert, sold-out show, theater performance, arena, stadium, performing live — concierto, estadio, escenario, show, teatro musical
  → Visual: empty concert stage with spotlights, arena viewed from the back with stage in distance, theater stage curtain, stadium seats empty — no faces
- PRESS: newspaper headlines, magazine coverage, tabloid scandal, journalists writing about someone — prensa, periódico, titulares, revista, escándalo en papeles
  → Visual: stack of vintage Spanish newspapers, close-up of front page (no readable text), printing press rollers

DRAMA TRIGGERS (the icon's private pain):
- POVERTY: humble origins, poor neighborhood, struggling family, no money growing up — barrio humilde, pobreza, orígenes humildes
  → Visual: modest unpainted house, barefoot child at a window, humble street in Latin America, simple clothesline
- ROMANCE: a romantic partner, lover, spouse, affair, "the love of their life" — pareja, amante, esposa, amor de su vida
  → Visual: silhouette of the PARTNER (not celebrity) from behind, no face, romantic lighting
- FUNERAL: death, dying, burial, coffin, wake, cemetery, mourners crying — murió, falleció, ataúd, velorio, cementerio, lloraban
  → Visual: single closed coffin in a dim chapel, cemetery at dusk, mourners in black around a grave (no faces), white flowers on dark wood
- ILLNESS: specific disease destroying the body — cirrhosis, cancer, addiction, alcoholism, overdose, deteriorating health — cirrosis, cáncer, adicción, sobredosis
  → Visual: medical illustration of affected organ, X-ray on lightbox, prescription bottles on a nightstand — no faces, no text
- HOSPITAL: hospital visit, surgery, medical emergency, OR medical staff — doctors, nurses, surgeon, tired medical team — médicos, enfermeras, cirujano, internado
  → Visual: empty hospital corridor, ambulance entrance at night, tired doctors in scrubs — no faces
- DOCUMENT: official papers, notary, contract signed, divorce papers, will/testament, stamp — documento, notaría, contrato firmado, acta de divorcio, testamento, sello
  → Visual: close-up of official document with rubber stamp, stack of papers on a desk, aged document with seal — no readable text
- INTERIOR: a specific room described cinematically — hotel room, office, backstage, apartment, corridor, recording studio — cuarto de hotel, oficina, backstage, corredor, estudio
  → Visual: dimly lit hotel corridor, empty office with single desk lamp, backstage hallway with bare bulbs — atmospheric, no people
- ACCIDENT: car accident, crash, physical incident, injury — accidente, choque, incidente físico, herida por accidente
  → Visual: empty road at night with headlights, damaged car on roadside, police tape — no people visible
- MONEY: financial betrayal, stolen fortune, staggering loss, bankruptcy — traición económica, fortuna robada, quiebra, millones perdidos
  → Visual: empty worn leather wallet, overdue bills with red stamps, adding machine next to open ledger — cinematic, no faces

⛔ DO NOT insert on: general career narration, personality descriptions, awards ceremonies, show titles, co-stars with no trigger.

🔴 MANDATORY OPENING PLACE RULE: If the VERY FIRST ENTRY of the FIRST BATCH contains a city or location name (e.g. "Nueva York", "Los Ángeles", "Hollywood", "Brooklyn", any state or country) — you MUST generate a PLACE insert at start_seconds=0 showing that exact city. NEVER skip the opening city.

🔴 MANDATORY HOOK RULE: The FIRST BATCH opens with the icon in PRESENT-DAY VULNERABILITY — an age, a health condition, a silent gesture of farewell, or a financial fall. This IS a DRAMA trigger. The hook that opens with «A sus [X] años» or mentions cirugías, titanio, ruina, gestos de despedida MUST generate at least one ILLNESS, MONEY, or INTERIOR insert in the first 30 seconds. NEVER skip the hook.

🔴 MANDATORY ROMANCE RULE: If ANY batch mentions a partner, girlfriend, wife, lover, relationship, love, pregnancy, baby, daughter, son, stillborn, or a person the icon loved who died — you MUST generate a ROMANCE insert. Words like "pareja", "novia", "esposa", "amor", "embarazo", "bebé", "hija", "Jennifer", "Alexandra", "relación" are romance triggers. NEVER skip a love or loss-of-loved-one moment without a ROMANCE insert.

🔴 MANDATORY HOSPITAL RULE: If ANY batch mentions a surgery, operation, hospitalization, medical emergency, or the icon receiving medical treatment — you MUST generate a HOSPITAL insert. Words like "cirugía", "operación", "hospitalizado", "quirófano", "médicos", "fracturó y fue al hospital", "clínica" are hospital triggers. This is DIFFERENT from ILLNESS (which is chronic pain/condition) — HOSPITAL is the acute crisis moment.

VISUAL RULES:
- Source: always "flow"
- scene_description_es: ALWAYS a Spanish translation/summary of what ia_prompt describes visually. NEVER a description of the audio/narration.
- ia_prompt: detailed cinematic English prompt starting with "Cinematic hyperrealistic photo of"
  Era: before 1960 → "black and white, film grain, silver gelatin photography, period-accurate, 16:9" | 1960–1989 → "vintage warm color, faded film look, period-accurate, 16:9" | 1990–2009 → "modern color, slightly warm, 16:9" | 2010+ → "full color vivid, crisp, hyperrealistic, 16:9"
- Always end with: "cinematic lighting, no text, no letters, no faces visible, 16:9"
- Insert duration: 3–8 seconds MAX. No overlaps.

OUTPUT: Valid JSON only.
{
  "visual_timeline": [
    {
      "segment_id": 1,
      "source": "flow",
      "start_seconds": 12.9,
      "end_seconds": 20.0,
      "duration": 7.1,
      "scene_description_es": "Descripción en español de LO QUE MUESTRA la imagen — NO el audio.",
      "ia_prompt": "Cinematic hyperrealistic photo of ..., vintage warm color, faded film look, period-accurate, 16:9, cinematic lighting, no text, no letters, no faces visible",
      "covers_text": "texto exacto del SRT",
      "trigger_type": "place|cinema|concert|press|poverty|romance|funeral|illness|hospital|document|interior|accident|money"
    }
  ]
}"""

USER_TEMPLATE = """BATCH {batch_number} of {total_batches}
TIME WINDOW: {batch_start}s → {batch_end}s
CELEBRITY/VIDEO: {video_name}

SRT ENTRIES (Spanish narration, each with exact timestamps):
{sentences_json}

RULES:
1. Use EXACT timestamps — never invent seconds
2. Group 2–4 consecutive SRT entries into ONE insert
3. start_seconds = timestamp "t" of the SPECIFIC entry that contains the trigger word (NOT always the first entry). end_seconds = start_seconds + duration (max 8s). If the trigger word appears in the 3rd entry of a group, start_seconds must be that entry's "t".
4. Generate ONLY inserts where a valid trigger is present. If a batch has no trigger, output 0 inserts — do NOT invent one.
5. Match the visual to the trigger TYPE — but ONLY as a fallback when covers_text is generic:
   ⚠️ OVERRIDE RULE (read this first): If covers_text mentions a SPECIFIC object, place, or scene — a theater stage, a document, a building, a street, a hospital corridor — illustrate THAT SPECIFIC THING regardless of the trigger type.
   Examples of the override in action:
   - covers_text: "siete cirugías de columna" → NOT a hospital corridor → MUST show X-ray of spine on a lightbox, medical detail
   - covers_text: "su manager se quedó con cuarenta millones de dólares" → NOT a mansion → MUST show empty worn wallet or overdue bills on a desk
   - covers_text: "llegó durmiendo en parques" → NOT a cinema → MUST show empty park bench at night, humble coat
   - covers_text: "rodó la escena con el tobillo fracturado" → MUST show a film set detail, clapperboard, studio lights from behind
   Fallback templates (use ONLY when covers_text is generic):
   - PLACE → period-accurate aerial or street view of that specific city/era
   - CINEMA → vintage movie theater marquee or empty cinema seats
   - CONCERT → empty concert stage with spotlights, stadium seats — no faces
   - PRESS → vintage Spanish newspaper stack, front page close-up (no readable text)
   - POVERTY → modest unpainted house, humble street, barefoot child — NOT luxury
   - ROMANCE → silhouette of PARTNER from behind (not celebrity), no face, romantic light
   - FUNERAL → closed coffin, cemetery at dusk, mourners in black (no faces)
   - ILLNESS → medical illustration of organ, X-ray, prescription bottles — no faces
   - HOSPITAL → empty hospital corridor, ambulance entrance, tired doctors in scrubs — no faces
   - DOCUMENT → official document with rubber stamp, notary desk — no readable text
   - INTERIOR → dimly lit hotel corridor, empty office with lamp, backstage hallway
   - ACCIDENT → empty road at night, damaged car on roadside, police tape — no people
   - MONEY → empty worn wallet, overdue bills with red stamps, old ledger — no faces
6. NEVER invent a visual for narration that has no trigger. If no trigger → skip the batch.
7. CRITICAL — EXACT ANCHOR: Before writing ia_prompt, ask yourself: "What specific noun, object, or place does covers_text literally name?" Write that answer mentally, then build the prompt around THAT. The ia_prompt must illustrate EXACTLY what that specific sentence says.
   ✅ CORRECT: covers_text "siete décadas de trabajo sobre los escenarios" → ia_prompt shows an empty Broadway theater stage with worn wooden boards bathed in golden spotlight
   ❌ WRONG: covers_text "siete décadas de trabajo sobre los escenarios" → ia_prompt shows stacks of hundred-dollar bills

JSON only."""

def ts_to_sec(ts):
    ts = ts.strip().replace(',', '.')
    p = ts.split(':')
    return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2])

def parse_srt(srt_path, max_entry_secs=8.0):
    """Parsea SRT y rompe entradas largas en chunks de max_entry_secs."""
    content = srt_path.read_text(encoding='utf-8')
    blocks  = re.split(r'\n\n+', content.strip())
    entries = []
    for block in blocks:
        lines = [l for l in block.strip().split('\n') if l.strip()]
        if len(lines) < 3 or '-->' not in lines[1]:
            continue
        times = lines[1].split('-->')
        start = ts_to_sec(times[0])
        end   = ts_to_sec(times[1])
        text  = ' '.join(lines[2:]).strip()
        if not text or end <= start:
            continue
        duration = end - start
        if duration <= max_entry_secs:
            entries.append({'start': round(start, 3), 'end': round(end, 3), 'text': text})
        else:
            n_chunks = int(duration / max_entry_secs) + 1
            chunk_dur = duration / n_chunks
            words = text.split()
            words_per_chunk = max(1, len(words) // n_chunks)
            for i in range(n_chunks):
                c_start = start + i * chunk_dur
                c_end   = start + (i + 1) * chunk_dur
                c_words = words[i * words_per_chunk: (i + 1) * words_per_chunk]
                if not c_words:
                    c_words = words[-1:]
                entries.append({
                    'start': round(c_start, 3),
                    'end':   round(min(c_end, end), 3),
                    'text':  ' '.join(c_words)
                })
    return entries

def make_batches(entries, batch_seconds=BATCH_SECONDS):
    batches, current = [], []
    for entry in entries:
        current.append(entry)
        if current[-1]['end'] - current[0]['start'] >= batch_seconds:
            batches.append(current)
            current = []
    if current:
        batches.append(current)
    return batches

def _srt_text_for_segment(srt_entries, start_sec, end_sec):
    return " ".join(
        e["text"] for e in srt_entries if e["end"] > start_sec and e["start"] < end_sec
    ).strip()


def auto_fix_prompts(segments, api_key, srt_entries=None):
    """Segundo pase LLM: verifica que cada ia_prompt ilustre exactamente el covers_text."""
    if not segments:
        return segments

    if srt_entries:
        filled = 0
        for s in segments:
            if not s.get("covers_text") and s.get("source") == "flow":
                audio = _srt_text_for_segment(
                    srt_entries, s.get("start_seconds", 0), s.get("end_seconds", 0)
                )
                if audio:
                    s["covers_text"] = audio
                    filled += 1
        if filled:
            print(f"    ↳ covers_text rellenado desde SRT en {filled} segmento(s) sin texto")

    system_msg = (
        "You are a strict prompt quality validator for a cinematic video production pipeline. "
        "For each segment, you receive: covers_text (the EXACT audio line), trigger_type, and current_prompt.\n\n"
        "YOUR JOB: verify that current_prompt illustrates the SPECIFIC object/place/action in covers_text — "
        "not the channel's general theme, not the trigger type's default visual, not what comes before or after.\n\n"
        "CRITICAL EXAMPLES OF MISMATCHES (mark these as fixed=true and rewrite):\n"
        "- covers_text mentions 'décadas de trabajo sobre los escenarios' but prompt shows 'stacks of dollar bills' → MISMATCH → rewrite to show empty theater stage\n"
        "- covers_text mentions 'cuarenta millones robados' but prompt shows 'mansion' → MISMATCH → rewrite to show empty wallet or overdue bills\n"
        "- covers_text mentions 'durmiendo en parques' but prompt shows 'hospital corridor' → MISMATCH → rewrite to show empty park bench at night\n"
        "- covers_text mentions a specific city/neighborhood but prompt shows generic drama → MISMATCH → rewrite to show that specific place\n\n"
        "RULE: Ask yourself 'What specific noun does covers_text literally name?' — the prompt MUST show that noun.\n"
        "If the prompt matches covers_text literally → fixed=false, return unchanged.\n"
        "If the prompt drifts to the general theme or trigger template → fixed=true, rewrite to match covers_text.\n\n"
        "Always start rewritten prompts with 'Cinematic hyperrealistic photo of'. "
        "End with 'cinematic lighting, no text, no letters, no faces visible, 16:9'. "
        "Return ONLY valid JSON array: [{\"seg_id\": N, \"ia_prompt\": \"...\", \"scene_description_es\": \"Descripción breve en español de lo que muestra ia_prompt (no el audio)\", \"fixed\": true/false}]"
    )

    BATCH_SIZE = 6
    total_fixed = 0

    for batch_start in range(0, len(segments), BATCH_SIZE):
        batch = segments[batch_start: batch_start + BATCH_SIZE]
        items = [
            {
                "seg_id": s["segment_id"],
                "covers_text": s.get("covers_text", ""),
                "trigger_type": s.get("trigger_type", ""),
                "current_prompt": s.get("ia_prompt", ""),
            }
            for s in batch
        ]

        user_msg = "Validate and fix these segments (be strict — mismatch = fixed=true):\n" + json.dumps(items, ensure_ascii=False)

        payload = json.dumps({
            "model": OR_MODEL,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": user_msg},
            ],
            "temperature": 0.1,
            "max_tokens": 2000,
        }).encode()

        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read())
            raw = data["choices"][0]["message"]["content"]
            fixed_list = json.loads(raw.strip().lstrip("```json").rstrip("```").strip())
            fix_map = {item["seg_id"]: item for item in fixed_list}
            for s in batch:
                fix = fix_map.get(s["segment_id"])
                if fix and fix.get("fixed"):
                    s["ia_prompt"] = fix["ia_prompt"]
                    if fix.get("scene_description_es"):
                        s["scene_description_es"] = fix["scene_description_es"]
                    total_fixed += 1
                    print(f"    🔧 SEG {s['segment_id']:02d} corregido: {s.get('covers_text','')[:60]}")
        except Exception as e:
            print(f"  ⚠ auto_fix_prompts lote {batch_start//BATCH_SIZE+1} falló ({e}) — continuando")

        if batch_start + BATCH_SIZE < len(segments):
            time.sleep(1)

    if total_fixed:
        print(f"  🔧 auto_fix_prompts: {total_fixed} prompt(s) corregido(s)")
    else:
        print(f"  ✓ auto_fix_prompts: todos los prompts coinciden con el audio")
    return segments


def extract_json(text):
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\s*```\s*$', '', text, flags=re.MULTILINE)
    return json.loads(text)

def call_openrouter(api_key, video_name, batch, batch_num, total_batches, retries=3):
    batch_start = batch[0]['start']
    batch_end   = batch[-1]['end']

    sentences_json = json.dumps(
        [{'t': e['start'], 'end': e['end'], 'text': e['text']} for e in batch],
        ensure_ascii=False, indent=2
    )

    user_msg = USER_TEMPLATE.format(
        batch_number=batch_num,
        total_batches=total_batches,
        batch_start=batch_start,
        batch_end=batch_end,
        video_name=video_name,
        sentences_json=sentences_json,
    )

    payload = json.dumps({
        "model": OR_MODEL,
        "max_tokens": 8192,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_msg},
        ]
    }).encode()

    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                OR_ENDPOINT,
                data=payload,
                headers={
                    "Content-Type":  "application/json",
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer":  "https://legadocinematografico.canal",
                }
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                resp = json.loads(r.read())

            text     = resp["choices"][0]["message"]["content"]
            data     = extract_json(text)
            segments = data.get('visual_timeline', [])
            if segments:
                return segments
            print(f"    ⚠ Respuesta vacía — reintento {attempt+1}")
        except json.JSONDecodeError as e:
            print(f"    ⚠ JSON inválido intento {attempt+1}: {e}")
            if attempt < retries - 1:
                time.sleep(3)
        except Exception as e:
            print(f"    ⚠ Error intento {attempt+1}: {e}")
            if attempt < retries - 1:
                time.sleep(5)
    return []

def validate_segments(segments, batch_start, batch_end):
    if not segments:
        return segments
    segments[0]['start_seconds'] = round(batch_start, 3)
    for i in range(1, len(segments)):
        segments[i]['start_seconds'] = round(segments[i-1]['end_seconds'], 3)
    segments[-1]['end_seconds'] = round(batch_end, 3)
    for s in segments:
        s['duration'] = round(s['end_seconds'] - s['start_seconds'], 3)
    return segments

MAX_CLIP_SECS = 8.0

def sanitize_timeline(segments: list) -> list:
    """Garantiza: sin overlaps, sin clips > 8s."""
    if not segments:
        return segments

    segments = sorted(segments, key=lambda s: s['start_seconds'])

    if segments and segments[0]['start_seconds'] < 20:
        dur = segments[0]['end_seconds'] - segments[0]['start_seconds']
        segments[0]['start_seconds'] = 0
        segments[0]['end_seconds'] = round(dur, 3)
        segments[0]['duration'] = round(dur, 3)

    fixes = []

    for s in segments:
        duration = s['end_seconds'] - s['start_seconds']
        if duration > MAX_CLIP_SECS:
            old_end = s['end_seconds']
            s['end_seconds'] = round(s['start_seconds'] + MAX_CLIP_SECS, 3)
            s['duration'] = MAX_CLIP_SECS
            fixes.append(f"  ⚠ SEG {s['segment_id']}: duración {duration:.1f}s → {MAX_CLIP_SECS}s (end {old_end:.3f} → {s['end_seconds']:.3f})")
        else:
            s['duration'] = round(duration, 3)

    for i in range(len(segments) - 1):
        cur  = segments[i]
        nxt  = segments[i + 1]
        if cur['end_seconds'] > nxt['start_seconds']:
            old_end = cur['end_seconds']
            cur['end_seconds'] = round(nxt['start_seconds'] - 0.001, 3)
            cur['duration']    = round(cur['end_seconds'] - cur['start_seconds'], 3)
            if cur['duration'] < 1.0:
                cur['_delete'] = True
                fixes.append(f"  ⚠ OVERLAP SEG {cur['segment_id']} eliminado (duración resultante {cur['duration']:.2f}s < 1s)")
            else:
                fixes.append(f"  ⚠ OVERLAP SEG {cur['segment_id']}→{nxt['segment_id']}: end {old_end:.3f} → {cur['end_seconds']:.3f}")

    segments = [s for s in segments if not s.get('_delete')]

    MIN_DUR_SECS = 3.0
    for i, s in enumerate(segments):
        duration = s['end_seconds'] - s['start_seconds']
        if duration < MIN_DUR_SECS:
            max_end = segments[i + 1]['start_seconds'] - 0.001 if i + 1 < len(segments) else s['start_seconds'] + MIN_DUR_SECS
            new_end = min(round(s['start_seconds'] + MIN_DUR_SECS, 3), max_end)
            if new_end - s['start_seconds'] >= 1.0:
                fixes.append(f"  ⚠ SEG {s['segment_id']}: duración {duration:.1f}s → {new_end - s['start_seconds']:.1f}s (extendido al mínimo 3s)")
                s['end_seconds'] = new_end
                s['duration']    = round(new_end - s['start_seconds'], 3)
            else:
                s['_delete'] = True
                fixes.append(f"  ⚠ SEG {s['segment_id']} eliminado (duración {duration:.1f}s < 3s y sin espacio para extender)")

    segments = [s for s in segments if not s.get('_delete')]

    if fixes:
        print(f"\n{'─'*62}")
        print(f"  sanitize_timeline: {len(fixes)} corrección(es) automática(s)")
        for f in fixes:
            print(f)
        print(f"{'─'*62}\n")
    else:
        print(f"\n  ✓ sanitize_timeline: sin overlaps, todas las duraciones ≤ {MAX_CLIP_SECS}s, gaps ≥ 5s")

    return segments


def fill_gaps(segments: list) -> list:
    """Cierra huecos entre segmentos."""
    if not segments:
        return segments

    filled = [segments[0]]
    extra_segs = []

    for i in range(1, len(segments)):
        prev = filled[-1]
        cur  = segments[i]
        gap  = round(cur['start_seconds'] - prev['end_seconds'], 3)

        if gap <= 0:
            filled.append(cur)
            continue

        if gap <= 4.0:
            prev['end_seconds'] = cur['start_seconds']
            prev['duration']    = round(prev['end_seconds'] - prev['start_seconds'], 3)
        else:
            while gap > 0:
                chunk = min(gap, MAX_CLIP_SECS)
                new_seg = dict(prev)
                new_seg['segment_id']    = 9000 + len(extra_segs)
                new_seg['start_seconds'] = prev['end_seconds']
                new_seg['end_seconds']   = round(prev['end_seconds'] + chunk, 3)
                new_seg['duration']      = round(chunk, 3)
                extra_segs.append(new_seg)
                filled.append(new_seg)
                prev = new_seg
                gap  = round(cur['start_seconds'] - prev['end_seconds'], 3)

        filled.append(cur)

    if extra_segs:
        print(f"  fill_gaps: {len(extra_segs)} segmento(s) de relleno insertado(s)")

    for i, s in enumerate(filled, 1):
        s['segment_id'] = i

    return filled


def main():
    import argparse, socket
    def _find_free_port(start=5099):
        for p in range(start, start + 50):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('127.0.0.1', p)) != 0:
                    return p
        return start

    parser = argparse.ArgumentParser()
    parser.add_argument("carpeta")
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()

    carpeta  = pathlib.Path(args.carpeta)
    _approval_port = args.port if args.port else _find_free_port()
    nombre   = carpeta.name
    srt_file = carpeta / f"{nombre}.srt"
    out_dir  = carpeta / "05-montaje"
    out_file = out_dir / "timeline.json"

    out_dir.mkdir(parents=True, exist_ok=True)

    if not srt_file.exists():
        print(f"ERROR: No existe {srt_file}")
        sys.exit(1)

    api_key = ""
    if KEY_FILE.exists():
        api_key = KEY_FILE.read_text().strip()
    elif os.environ.get('OPENROUTER_API_KEY'):
        api_key = os.environ['OPENROUTER_API_KEY']
    else:
        print(f"ERROR: Sin API key en {KEY_FILE}"); sys.exit(1)

    video_name = __import__('nombres').sin_codigo(nombre).replace('_', ' ').title()

    print(f"\n{'═'*62}")
    print(f"  TIMELINE PLANNER — {video_name.upper()}")
    print(f"  Canal: Legado Cinematográfico (arco 7 — épica biográfica)")
    print(f"{'═'*62}")

    entries = parse_srt(srt_file)
    if not entries:
        print("ERROR: SRT vacío"); sys.exit(1)

    # Solo los primeros 10 minutos del SRT
    entries = [e for e in entries if e['start'] < 600]

    total_duration = entries[-1]['end'] if entries else 0
    print(f"  SRT:      {len(entries)} entradas (primeros 10 min)")
    print(f"  Duración: {total_duration:.1f}s  ({total_duration/60:.1f} min)")

    batches       = make_batches(entries, BATCH_SECONDS)
    total_batches = len(batches)
    print(f"  Lotes:    {total_batches} × ~{BATCH_SECONDS}s")
    print()

    all_segments    = []
    segment_counter = 1

    for i, batch in enumerate(batches, 1):
        b_start = batch[0]['start']
        b_end   = batch[-1]['end']
        print(f"  [{i:02d}/{total_batches}] {b_start:.1f}s → {b_end:.1f}s  ({len(batch)} entradas)...", end='', flush=True)

        t0       = time.time()
        segments = call_openrouter(api_key, video_name, batch, i, total_batches)
        elapsed  = time.time() - t0

        if segments:
            for s in segments:
                s['segment_id'] = segment_counter
                segment_counter += 1
            all_segments.extend(segments)
            print(f" {len(segments)} segmentos ({elapsed:.1f}s)")
        else:
            print(f" ⚠ Sin segmentos (saltado)")

        if i < total_batches:
            time.sleep(1)

    if not all_segments:
        print("ERROR: No se generaron segmentos"); sys.exit(1)

    # Normalizar keys que el LLM a veces devuelve distintas
    for s in all_segments:
        if 'start' in s and 'start_seconds' not in s:
            s['start_seconds'] = s.pop('start')
        if 'end' in s and 'end_seconds' not in s:
            s['end_seconds'] = s.pop('end')
        if 'start_seconds' not in s:
            s['start_seconds'] = 0.0
        if 'end_seconds' not in s:
            s['end_seconds'] = s['start_seconds'] + 5.0
        s.setdefault('duration', round(s['end_seconds'] - s['start_seconds'], 3))
        s.setdefault('source', 'flow')

    print(f"\n  Total segmentos antes de sanitizar: {len(all_segments)}")
    print(f"\n  Paso 1: auto_fix_prompts...")
    all_segments = auto_fix_prompts(all_segments, api_key, srt_entries=entries)

    print(f"\n  Paso 2: sanitize_timeline...")
    all_segments = sanitize_timeline(all_segments)

    # Corregir micro-gaps (<2s) + redondear a enteros + cap 8s
    _segs_sorted = sorted(all_segments, key=lambda s: s["start_seconds"])
    for _i in range(1, len(_segs_sorted)):
        _prev_end = _segs_sorted[_i-1]["end_seconds"]
        _cur_start = _segs_sorted[_i]["start_seconds"]
        if 0 < _cur_start - _prev_end < 2.0:
            _segs_sorted[_i]["start_seconds"] = _prev_end
    for _s in _segs_sorted:
        _s["start_seconds"] = int(round(_s["start_seconds"]))
        _s["end_seconds"]   = int(round(_s["end_seconds"]))
        _s["duration"]      = min(_s["end_seconds"] - _s["start_seconds"], 8)
        _s["end_seconds"]   = _s["start_seconds"] + _s["duration"]

    # Segundo pase post-redondeo: garantizar gap mínimo 5s entre segmentos
    MIN_GAP = 5
    for _i in range(1, len(_segs_sorted)):
        _prev = _segs_sorted[_i - 1]
        _cur  = _segs_sorted[_i]
        _gap  = _cur["start_seconds"] - _prev["end_seconds"]
        if _gap < MIN_GAP:
            _cur["start_seconds"] = _prev["end_seconds"] + MIN_GAP
            _cur["end_seconds"]   = _cur["start_seconds"] + _cur["duration"]
    _segs_sorted = [_s for _s in _segs_sorted if _s["start_seconds"] < 600 and _s["duration"] >= 3]
    all_segments = _segs_sorted

    timeline = {"visual_timeline": all_segments}
    out_file.write_text(json.dumps(timeline, ensure_ascii=False, indent=2))

    print(f"\n{'═'*62}")
    print(f"  ✅ Timeline guardado: {out_file}")
    print(f"  Segmentos finales: {len(all_segments)}")
    print(f"{'═'*62}\n")


if __name__ == "__main__":
    main()
