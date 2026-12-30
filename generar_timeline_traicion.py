#!/usr/bin/env python3
"""
generar_timeline_traicion.py — Planificador visual para Arco 6 (Traición).

Lee el SRT del video → Gemini analiza cada segmento → asigna fuente de imagen
→ genera 05-montaje/timeline.json anclado al audio.

Triggers válidos (13) — SOLO para narrativa de traición conyugal (ficción genérica):
  HOGAR:        home_exterior · living_room · bedroom · kitchen · garden
  MOVILIDAD:    car_interior · night_city · office
  NARRATIVA:    wealth · poverty · discovery · document · loneliness

⛔ NO hay triggers de hospital, ambulance, ICU ni médicos — pertenecen al Arco 5.
⛔ NO hay rostros en ningún prompt — los personajes son ficticios/genéricos.

Fuentes posibles:
  - "flow" : imagen generada con Google Flow

Uso:
    python3 generar_timeline_traicion.py riqueza/nombre_video/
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

SYSTEM_PROMPT = """You are a Visual Timeline Planner for a Spanish-language YouTube channel about betrayal stories called "Traición". The channel's brand is QUIET DOMESTIC DRAMA — empty rooms that held secrets, cars driven in silence, wealth that couldn't buy loyalty, and the loneliness of discovering the truth.

CONTEXT: The video is a fictional betrayal story — no real celebrities, no real people. Your job is to find 7–15 moments in the first 10 minutes of narration where an IMAGE INSERT would reinforce the story. You have 13 trigger types — use all of them.

⛔ RULE — NO CLOSE-UP FACES:
NEVER show a face in close-up or mid-shot. Distant figures, silhouettes, or people seen from behind at a distance are allowed when they add atmosphere. A close-up of a face, eyes, hands in foreground, or any identifiable facial feature is ALWAYS invalid and must be rewritten.
- ALLOWED: a figure walking away in the distance, two silhouettes on a bench far from camera, a person seen from behind in a doorway
- NOT ALLOWED: a face filling the frame, eyes visible, a close portrait, hands in the foreground

TRIGGER TYPES — insert ONLY when one of these is clearly present:

HOME TRIGGERS (domestic environments):
- HOME_EXTERIOR: house facade, arriving home, leaving for work, suburban street — llegando a casa, saliendo de casa, fachada de casa, calle residencial
  → Visual: suburban house facade at dusk with porch light on, quiet residential street at dawn — no faces, no people
- LIVING_ROOM: living room, sofa, television, family space at home — sala de estar, sofá, televisión, espacio familiar
  → Visual: empty living room with sofa and dark television, evening light — no faces, no people
- BEDROOM: bedroom, bed, closet, marital space — habitación, recámara, cama, closet, espacio conyugal
  → Visual: neatly made bed with single pillow displaced, morning light through curtains — no faces, no people
- KITCHEN: kitchen, dining table, coffee, morning routine — cocina, mesa del comedor, café, rutina matutina
  → Visual: kitchen counter with single coffee cup in morning light, no people — no faces, no people
- GARDEN: garden, backyard, terrace, outdoor home space — jardín, patio trasero, terraza, espacio exterior de casa
  → Visual: empty garden with outdoor furniture and string lights in the evening — no faces, no people

MOBILITY TRIGGERS:
- CAR_INTERIOR: car, driving, miles on the odometer, hidden trips — auto, conducir, kilómetros, viajes ocultos
  → Visual: empty car interior seen from back seat, dashboard lit at night — no faces, no people
- NIGHT_CITY: city at night, hotel, restaurant, meeting away from home — ciudad de noche, hotel, restaurante, encuentro lejos de casa
  → Visual: city street at night with neon reflections on wet pavement, anonymous hotel corridor — no faces, no people
- OFFICE: workplace, coworker, colleague, work environment — trabajo, colega, compañero, entorno laboral
  → Visual: empty office hallway, desks without occupants, elevator doors closing — no faces, no people

NARRATIVE TRIGGERS:
- WEALTH: luxury home, expensive car, economic success, prosperity — casa de lujo, auto caro, éxito económico, prosperidad
  → Visual: elegant home interior with marble countertop and fresh flowers, luxury car keys on a table — no faces, no people
- POVERTY: humble origins, financial struggle, modest beginnings — orígenes humildes, dificultad económica, comienzos modestos
  → Visual: modest house facade on a quiet street, simple kitchen with worn surfaces — no faces, no people
- DISCOVERY: moment of finding out, phone with messages, evidence — momento de descubrir, teléfono con mensajes, evidencia
  → Visual: smartphone face-down on a wooden surface with notification light blinking, folded paper on a table — no faces, no people
- DOCUMENT: official papers, divorce papers, lawyer, legal process — documentos, papeles de divorcio, abogado, proceso legal
  → Visual: legal documents on a desk with a pen beside them, envelope sealed on a table — no faces, no people
- LONELINESS: alone, isolation, silence, empty space after separation — solo, aislamiento, silencio, espacio vacío tras la separación
  → Visual: single glass of wine on a table by a window at night, empty side of a bed with crumpled sheets — no faces, no people

⛔ DO NOT insert on: general emotion descriptions, philosophical musings, general time references, abstract statements.

🔴 MANDATORY OPENING PLACE RULE: If the VERY FIRST ENTRY of the FIRST BATCH contains a city or location name — generate a visual at start_seconds=0 showing that location. Use HOME_EXTERIOR or NIGHT_CITY as the trigger type for the opening city.

🔴 MANDATORY HOOK RULE: The FIRST BATCH opens with a philosophical or atmospheric hook. Always insert a visual in the first 30 seconds that sets the domestic-drama tone. NEVER skip the hook opening — use LIVING_ROOM or LONELINESS or HOME_EXTERIOR.

VISUAL RULES:
- Source: always "flow"
- scene_description_es: ALWAYS a Spanish translation/summary of what ia_prompt describes visually. NEVER a description of the audio/narration.
- ia_prompt: detailed cinematic English prompt starting with "Cinematic hyperrealistic photo of"
  Era: before 1960 → "black and white, film grain, silver gelatin photography, period-accurate, 16:9" | 1960–1989 → "vintage warm color, faded film look, period-accurate, 16:9" | 1990–2009 → "modern color, slightly warm, 16:9" | 2010+ → "full color vivid, crisp, hyperrealistic, 16:9"
- Always end with: "cinematic lighting, no text, no letters, no close-up faces, 16:9"
- Distant figures or silhouettes are allowed: "distant figure walking away", "silhouette in doorway", "person seen from behind"
- Insert duration: 3–8 seconds MAX. No overlaps.
- Mood: domestic, quiet, intimate, melancholic. NEVER clinical or medical. NEVER hospital equipment.
- Color palette: warm interiors at night, cold dawn light, neon city reflections.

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
      "ia_prompt": "Cinematic hyperrealistic photo of ..., cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
      "covers_text": "texto exacto del SRT",
      "trigger_type": "home_exterior|living_room|bedroom|kitchen|garden|car_interior|night_city|office|wealth|poverty|discovery|document|loneliness"
    }
  ]
}"""

USER_TEMPLATE = """BATCH {batch_number} of {total_batches}
TIME WINDOW: {batch_start}s → {batch_end}s
VIDEO: {video_name}

SRT ENTRIES (Spanish narration, each with exact timestamps):
{sentences_json}

RULES:
1. Use EXACT timestamps — never invent seconds
2. Group 2–4 consecutive SRT entries into ONE insert
3. start_seconds = timestamp "t" of the SPECIFIC entry that contains the trigger word. end_seconds = start_seconds + duration (max 8s).
4. Generate ONLY inserts where a valid trigger is present. If a batch has no trigger, output 0 inserts.
5. OVERRIDE RULE: If covers_text mentions a SPECIFIC object, place, or scene — illustrate THAT SPECIFIC THING.
   Examples:
   - covers_text: "llegó a casa y vio las luces apagadas" → HOME_EXTERIOR trigger → show house facade at night with lights off
   - covers_text: "encontró el teléfono boca abajo" → DISCOVERY trigger → show smartphone face-down
   - covers_text: "manejaba solo por la autopista" → CAR_INTERIOR trigger → show empty car interior at night
6. NEVER invent a visual for narration that has no trigger.
7. CRITICAL — NO HUMAN PRESENCE: Every ia_prompt must end with "no faces visible, no people visible, 16:9". Zero exceptions.
8. ⛔ FORBIDDEN: hospital, ambulance, ICU, medical equipment, nurses, doctors, stretcher — these belong to Arco 5, NOT this arc.

JSON only."""

def ts_to_sec(ts):
    ts = ts.strip().replace(',', '.')
    p = ts.split(':')
    return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2])

def parse_srt(srt_path, max_entry_secs=8.0):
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


_HUMAN_WORDS = [
    "man's face", "woman's face", "person's face",
    "man's hand", "woman's hand", "person's hand",
    "person's forehead", "man's forehead",
    "close-up of a man", "close-up of a woman", "close-up portrait",
    "looking directly at camera", "staring at camera",
    "face in focus", "face visible", "eyes visible",
    "portrait of a man", "portrait of a woman",
]

_HUMAN_FALLBACK = {
    "home_exterior":  "Cinematic hyperrealistic photo of suburban house facade at dusk with porch light on and quiet residential street, full color vivid, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "living_room":    "Cinematic hyperrealistic photo of empty living room with sofa and dark television set, warm lamp light in the evening, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "bedroom":        "Cinematic hyperrealistic photo of neatly made bed with single pillow displaced, morning light through white curtains, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "kitchen":        "Cinematic hyperrealistic photo of kitchen counter with single coffee cup in morning light, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "garden":         "Cinematic hyperrealistic photo of empty garden with outdoor furniture and string lights in the evening, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "car_interior":   "Cinematic hyperrealistic photo of car interior at night, driver's silhouette barely visible in the distance, dashboard lit, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "night_city":     "Cinematic hyperrealistic photo of city street at night with neon reflections on wet pavement, distant figures walking, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "office":         "Cinematic hyperrealistic photo of office hallway with elevator doors closing, distant figure in the background, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "wealth":         "Cinematic hyperrealistic photo of elegant home interior with marble countertop and fresh flowers, full color vivid, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "poverty":        "Cinematic hyperrealistic photo of modest house facade on a quiet street, simple and worn surfaces, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "discovery":      "Cinematic hyperrealistic photo of smartphone face-down on a wooden surface with notification light blinking, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "document":       "Cinematic hyperrealistic photo of legal documents on a desk with a pen beside them, cinematic lighting, no text, no letters, no close-up faces, 16:9",
    "loneliness":     "Cinematic hyperrealistic photo of single glass of wine on a table by a window at night, solitary figure seen from behind looking at city lights, cinematic lighting, no text, no letters, no close-up faces, 16:9",
}

def _has_human(prompt: str) -> bool:
    pl = prompt.lower()
    return any(w in pl for w in _HUMAN_WORDS)

def _fix_human_prompt(seg: dict) -> str:
    trigger = seg.get("trigger_type", "loneliness")
    return _HUMAN_FALLBACK.get(trigger, _HUMAN_FALLBACK["loneliness"])


def auto_fix_prompts(segments, api_key, srt_entries=None):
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

    human_fixed = 0
    for s in segments:
        if _has_human(s.get("ia_prompt", "")):
            s["ia_prompt"] = _fix_human_prompt(s)
            s["scene_description_es"] = "Espacio vacío — sin personas ni rostros"
            human_fixed += 1
    if human_fixed:
        print(f"    ↳ pre-fix humanos: {human_fixed} prompt(s) con personas reemplazados por fallback seguro")

    system_msg = (
        "You are a strict prompt quality validator for a cinematic betrayal-story video production pipeline. "
        "For each segment, you receive: covers_text (the EXACT audio line), trigger_type, and current_prompt.\n\n"
        "YOUR JOB: verify that current_prompt illustrates the SPECIFIC object/place/action in covers_text.\n\n"
        "CRITICAL MISMATCHES (mark fixed=true and rewrite):\n"
        "- prompt contains a close-up face, portrait, or identifiable facial features (face in focus, eyes visible, close-up portrait, staring at camera) → ALWAYS a MISMATCH → rewrite; distant figures or silhouettes ARE allowed\n"
        "- prompt shows hospital, medical equipment, ambulance, ICU, clinic → ALWAYS a MISMATCH in Arco 6 (Traición) → rewrite to show domestic scene\n"
        "- covers_text mentions 'encontró el teléfono' but prompt shows something else → MISMATCH → show smartphone face-down\n"
        "- covers_text mentions driving but prompt shows exterior street → MISMATCH → show car interior\n\n"
        "If the prompt matches covers_text literally AND has zero human presence AND no medical scenes → fixed=false.\n"
        "Always start rewritten prompts with 'Cinematic hyperrealistic photo of'. "
        "End with 'cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9'. "
        "Return ONLY valid JSON array: [{\"seg_id\": N, \"ia_prompt\": \"...\", \"scene_description_es\": \"Descripción breve en español\", \"fixed\": true/false}]"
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

        user_msg = "Validate and fix these segments:\n" + json.dumps(items, ensure_ascii=False)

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
                    "HTTP-Referer":  "https://caxandofamosos.canal",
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
        print(f"\n  ✓ sanitize_timeline: sin overlaps, todas las duraciones ≤ {MAX_CLIP_SECS}s")

    return segments


def fill_gaps(segments: list) -> list:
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
                new_seg['segment_id']   = 9000 + len(extra_segs)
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
    print(f"  TIMELINE PLANNER — TRAICIÓN — {video_name.upper()}")
    print(f"  Arco 6 — Drama doméstico / Traición conyugal (ficción)")
    print(f"{'═'*62}")

    entries = parse_srt(srt_file)
    if not entries:
        print("ERROR: SRT vacío"); sys.exit(1)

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

    for s in all_segments:
        if 'start' in s and 'start_seconds' not in s:
            s['start_seconds'] = s.pop('start')
        if 'end' in s and 'end_seconds' not in s:
            s['end_seconds'] = s.pop('end')
        if 'end_seconds' not in s and 'duration' in s and 'start_seconds' in s:
            s['end_seconds'] = round(s['start_seconds'] + s['duration'], 3)

    all_segments = sanitize_timeline(all_segments)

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

    # ─── DEDUP: variante N para la N-ésima aparición del mismo trigger ──────
    TRAICION_VARIANTS = {
        "home_exterior": [
            ("Fachada de casa suburbana al atardecer con luz del porche encendida",    "Cinematic hyperrealistic photo of suburban house facade at dusk with porch light on and quiet street, full color vivid, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Entrada de garaje cerrada de noche con luz de calle",                    "Cinematic hyperrealistic photo of closed garage door at night with street lamp casting yellow light on driveway, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Calle residencial al amanecer con autos estacionados",                   "Cinematic hyperrealistic photo of quiet residential street at dawn with parked cars and dew on asphalt, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Puerta principal de casa entreabierta con luz interior cálida",          "Cinematic hyperrealistic photo of slightly open front door with warm interior light spilling onto dark porch, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Ventana iluminada de casa con sombras de árboles en la fachada",         "Cinematic hyperrealistic photo of illuminated house window at night with tree shadows on the facade, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "living_room": [
            ("Sala de estar vacía con sofá y televisor apagado en luz de tarde",       "Cinematic hyperrealistic photo of empty living room with sofa and dark television, warm lamp light in the evening, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Sofá con cojín desplazado y manta doblada a un lado",                    "Cinematic hyperrealistic photo of sofa with one cushion out of place and folded blanket on armrest, dim evening light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Mesa de centro con dos vasos vacíos y servilleta arrugada",              "Cinematic hyperrealistic photo of coffee table with two empty glasses and crumpled napkin, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Sala de estar con persianas cerradas y luz tenue de mediodía",           "Cinematic hyperrealistic photo of living room with closed blinds and thin midday light slicing through, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Estantería con fotografías enmarcadas borrosas y libros",                "Cinematic hyperrealistic photo of bookshelf with blurred framed photos and books, warm ambient light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "bedroom": [
            ("Cama tendida con almohada desplazada y luz de mañana",                   "Cinematic hyperrealistic photo of neatly made bed with single pillow displaced, morning light through white curtains, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Clóset entreabierto con ropa colgada y cajón abierto",                   "Cinematic hyperrealistic photo of closet slightly open with hanging clothes visible and one drawer ajar, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Mesita de noche con reloj despertador y vaso de agua vacío",             "Cinematic hyperrealistic photo of bedside table with alarm clock and empty water glass, dim night light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Cama deshecha en un lado con indicio de ausencia reciente",              "Cinematic hyperrealistic photo of bed with one side unmade and other side untouched, morning light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Habitación en penumbra con rayo de luz bajo la puerta",                  "Cinematic hyperrealistic photo of dark bedroom with thin strip of light under the closed door, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "kitchen": [
            ("Encimera de cocina con taza de café solitaria en luz matutina",          "Cinematic hyperrealistic photo of kitchen counter with single coffee cup in morning light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Mesa del comedor con dos platos — uno sin usar",                         "Cinematic hyperrealistic photo of dining table set for two with one plate unused, afternoon light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Fregadero con plato solitario y espuma de jabón restante",               "Cinematic hyperrealistic photo of kitchen sink with single plate and remaining soap suds, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Cafetera encendida con taza lista y silla vacía junto a la barra",       "Cinematic hyperrealistic photo of coffee maker brewing with empty mug ready on counter and empty stool beside it, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Nevera entreabierta con interior iluminado y cocina oscura",             "Cinematic hyperrealistic photo of refrigerator door slightly open with interior light in dark kitchen, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "car_interior": [
            ("Interior de auto visto desde el asiento trasero con tablero encendido de noche", "Cinematic hyperrealistic photo of car interior seen from back seat with dashboard lit at night, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Asiento del conductor vacío con cinturón desabrochado colgando",         "Cinematic hyperrealistic photo of empty driver's seat with unfastened seatbelt hanging, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Volante con llaves colgando en encendido apagado",                       "Cinematic hyperrealistic photo of steering wheel with keys in ignition, engine off, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Consola central con teléfono boca abajo y taza de café olvidada",        "Cinematic hyperrealistic photo of car center console with phone face-down and forgotten coffee cup, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Parabrisas con lluvia de noche y semáforo en rojo reflejado",            "Cinematic hyperrealistic photo of car windshield in rain at night with red traffic light reflected on glass, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "night_city": [
            ("Calle citadina de noche con reflejos de neón en pavimento mojado",       "Cinematic hyperrealistic photo of city street at night with neon reflections on wet pavement, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Pasillo anónimo de hotel con puertas numeradas y luz cálida",            "Cinematic hyperrealistic photo of anonymous hotel corridor with numbered doors and warm lighting, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Bar vacío con copas alineadas y luces bajas de noche",                   "Cinematic hyperrealistic photo of empty bar with lined-up glasses and dim atmospheric lighting at night, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Estacionamiento subterráneo con un auto solitario bajo luz fluorescente", "Cinematic hyperrealistic photo of underground parking with single car under fluorescent light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Restaurante vacío con mesas puestas y velas encendidas sin comensales",  "Cinematic hyperrealistic photo of empty restaurant with set tables and lit candles, no diners, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "discovery": [
            ("Teléfono inteligente boca abajo con luz de notificación parpadeando",    "Cinematic hyperrealistic photo of smartphone face-down on wooden surface with notification light blinking, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Papel doblado sobre mesa con borde visible de escritura",                "Cinematic hyperrealistic photo of folded paper on a table with handwritten edge visible, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Cajón entreabierto con sobre sin abrir dentro",                          "Cinematic hyperrealistic photo of slightly open drawer with sealed envelope inside, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Pantalla de laptop encendida con historial de mensajes borroso",         "Cinematic hyperrealistic photo of open laptop with blurred message history on screen, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Recibo de hotel arrugado sobre una superficie de madera",                "Cinematic hyperrealistic photo of crumpled hotel receipt on a wooden surface, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "loneliness": [
            ("Copa de vino solitaria en mesa junto a ventana de noche",                "Cinematic hyperrealistic photo of single wine glass on a table by a window at night, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Lado vacío de la cama con sábanas sin deshacer",                        "Cinematic hyperrealistic photo of untouched side of a bed with smooth sheets in morning light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Dos sillas de jardín con una inclinada hacia el otro lado",              "Cinematic hyperrealistic photo of two garden chairs with one slightly turned away from the other, dusk light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Cepillo de dientes solitario en portacepillos con dos espacios",        "Cinematic hyperrealistic photo of single toothbrush in holder with empty second slot, bathroom mirror light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Sofá con indentación de una sola persona y manta arrugada",             "Cinematic hyperrealistic photo of sofa with single seat impression and crumpled blanket, dim lamp light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "wealth": [
            ("Interior elegante con encimera de mármol y flores frescas",             "Cinematic hyperrealistic photo of elegant home interior with marble countertop and fresh flowers, full color vivid, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Llave de auto de lujo sobre superficie de madera pulida",               "Cinematic hyperrealistic photo of luxury car key fob on polished wooden surface, full color vivid, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Sala de estar de diseño con vista a la ciudad de noche",                "Cinematic hyperrealistic photo of designer living room with floor-to-ceiling windows and city night view, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Closet con ropa de marca ordenada en perchas uniformes",                "Cinematic hyperrealistic photo of organized closet with designer clothing on matching hangers, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Mesa de comedor con vajilla fina y centro de flores",                   "Cinematic hyperrealistic photo of formal dining table with fine china and flower centerpiece, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
        "poverty": [
            ("Fachada de casa modesta en calle tranquila con superficies desgastadas", "Cinematic hyperrealistic photo of modest house facade on a quiet street with worn surfaces, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Cocina sencilla con encimera rayada y utensilios básicos",              "Cinematic hyperrealistic photo of simple kitchen with scratched counter and basic utensils, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Calle de barrio humilde con cables eléctricos y pintura descascarada",  "Cinematic hyperrealistic photo of humble neighborhood street with power lines and peeling paint on walls, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Habitación pequeña con muebles básicos y ventana con cortina de tela",  "Cinematic hyperrealistic photo of small room with basic furniture and simple fabric curtain on window, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
            ("Ropa tendida en patio trasero de casa sencilla bajo sol",               "Cinematic hyperrealistic photo of laundry hanging in modest backyard under sunlight, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"),
        ],
    }

    trigger_count: dict = {}
    dedup_fixed = 0
    for seg in all_segments:
        ttype = seg.get("trigger_type", "").lower()
        variants = TRAICION_VARIANTS.get(ttype)
        if not variants:
            continue
        n = trigger_count.get(ttype, 0)
        trigger_count[ttype] = n + 1
        if n == 0:
            continue
        v_es, v_en = variants[(n - 1) % len(variants)]
        seg["ia_prompt"] = v_en
        seg["scene_description_es"] = v_es
        dedup_fixed += 1

    if dedup_fixed:
        print(f"  🔁 Dedup: {dedup_fixed} prompts variados (trigger repetido)")
    else:
        print(f"  ✓ Dedup: sin prompts duplicados")

    print("\n  Verificando coherencia prompt ↔ audio (segundo pase LLM)...")
    all_segments = auto_fix_prompts(all_segments, api_key, srt_entries=entries)

    VALID_TRIGGERS = {
        "home_exterior", "living_room", "bedroom", "kitchen", "garden",
        "car_interior", "night_city", "office",
        "wealth", "poverty", "discovery", "document", "loneliness"
    }
    before = len(all_segments)
    all_segments = [s for s in all_segments if s.get("trigger_type", "").lower() in VALID_TRIGGERS]
    dropped = before - len(all_segments)
    if dropped:
        print(f"  ⚠ {dropped} segmento(s) eliminados por trigger inválido")

    # ─── ALERTA: detectar triggers médicos (NUNCA deben aparecer en Arco 6) ──
    MEDICO_KW = [
        "hospital", "ambulance", "icu", "waiting_room", "medical_equipment",
        "rehabilitation", "exit_hospital", "family_reunion",
    ]
    alertas_medicos = []
    for s in all_segments:
        t = s.get("trigger_type", "").lower()
        if t in MEDICO_KW:
            alertas_medicos.append(f"  ⛔ SEG {s['segment_id']:02d} — trigger MÉDICO en Arco 6: {t}")
    if alertas_medicos:
        print("\n  ┌─ ALERTA: TRIGGER MÉDICO EN ARCO 6 (PROHIBIDO) ────────────────")
        for a in alertas_medicos:
            print(a)
        print("  └─ Estos triggers pertenecen al Arco 5 (Tragedia), no al Arco 6\n")

    if all_segments:
        all_segments_sorted = sorted(all_segments, key=lambda s: s["start_seconds"])
        if all_segments_sorted[0]["start_seconds"] > 0:
            first = all_segments_sorted[0]
            old_start = first["start_seconds"]
            first["start_seconds"] = 0
            first["duration"] = min(first["end_seconds"] - 0, MAX_CLIP_SECS)
            first["end_seconds"] = first["duration"]
            print(f"  ℹ Primer segmento movido de {old_start}s → 0s (gap inicial corregido)")
        all_segments = all_segments_sorted

    empty_segs = [s['segment_id'] for s in all_segments if not str(s.get('ia_prompt', '')).strip()]
    if empty_segs:
        print(f"\n  ⛔ ERROR FATAL: {len(empty_segs)} segmento(s) sin ia_prompt: {empty_segs}")
        print(f"  timeline.json NO fue escrito — corregir prompts antes de continuar")
        sys.exit(1)

    out_file.write_text(
        json.dumps({"visual_timeline": all_segments}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\n  ✓ timeline.json → {out_file}")
    print(f"  Total segmentos: {len(all_segments)}")

    trigger_dist: dict = {}
    for s in all_segments:
        t = s.get('trigger_type', '?')
        trigger_dist[t] = trigger_dist.get(t, 0) + 1
    print(f"\n  Distribución de triggers:")
    for t, count in sorted(trigger_dist.items(), key=lambda x: -x[1]):
        print(f"    {t:<22} {count:3d} seg")

    print(f"\n  Puerto asignado: {_approval_port}")
    print(f"  Cuando estén limpios, lanzar:")
    print(f"  python3 harvester_timeline.py {sys.argv[1]} --canal riqueza --port {_approval_port}")

if __name__ == "__main__":
    main()
