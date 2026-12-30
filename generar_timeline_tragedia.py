#!/usr/bin/env python3
"""
generar_timeline_tragedia.py — Planificador visual para Arco 5 (Tragedia / Crisis Médica).

Lee el SRT del video → Gemini analiza cada segmento → asigna fuente de imagen
→ genera 05-montaje/timeline.json anclado al audio.

Triggers válidos (13) — SOLO para narrativa de crisis médica:
  CRISIS:        hospital · ambulance · icu · waiting_room · medical_equipment
  HISTORIA:      place · past_scene · family_reunion · rehabilitation · exit_hospital
  TRANSVERSAL:   poverty · romance · funeral · press · interior · document

Fuentes posibles:
  - "flow" : imagen generada con Google Flow (escenas dramáticas, hospitalarias, emotivas)

Uso:
    python3 generar_timeline_tragedia.py riqueza/don_francisco/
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

SYSTEM_PROMPT = """You are a Visual Timeline Planner for a Spanish-language YouTube channel about celebrity medical crises called "Caxando Famosos". The channel's brand is EMOTIONAL DRAMA — hospitals, families waiting, rehabilitation, the fragility of life, and the quiet human stories of recovery.

CONTEXT: The video has real celebrity footage in the background. Your job is to find 7–15 moments in the first 10 minutes of narration where an IMAGE INSERT would reinforce the story. You have 13 trigger types — use all of them.

TRIGGER TYPES — insert ONLY when one of these is clearly present:

CRISIS TRIGGERS (the medical emergency itself):
- HOSPITAL: hospital, emergency room, clinic, medical facility, admitted — urgencias, hospital, sala de urgencias, internado, clínica, sanatorio
  → Visual: empty hospital corridor at night, ambulance entrance lit by fluorescent lights, emergency room doors — no faces
- AMBULANCE: ambulance moving, paramedics, stretcher, emergency medical team en route — ambulancia, paramédicos, camilla, equipo de emergencias
  → Visual: ambulance with lights and sirens on a city street at night, interior of ambulance with equipment — no faces
- ICU: intensive care unit, monitores, equipos médicos, life support, oxygen mask, IV drip — terapia intensiva, UCI, cuidados intensivos, monitores cardíacos, mascarilla de oxígeno, suero
  → Visual: hospital ICU equipment — cardiac monitor with waveform, IV drip stand, oxygen equipment, hospital bed with rails — no faces, no people
- WAITING_ROOM: waiting room, family waiting, hours without news, praying in a waiting area — sala de espera, familia esperando, horas sin noticias, rezando en la sala
  → Visual: empty hospital waiting room with plastic chairs and fluorescent lighting at night, coffee machine in a corner, hospital hallway with chairs — no faces
- MEDICAL_EQUIPMENT: specific medical devices mentioned — desfibrilador, monitor cardíaco, resonancia magnética, tomografía, escáner, suero intravenoso, sonda
  → Visual: close-up of cardiac monitor showing waveform, MRI machine in dim radiology room, IV bag with tube — no faces, no readable text

STORY TRIGGERS (narrative elements around the crisis):
- PLACE: any real location mentioned — city, hospital name, neighborhood, country, street — Ciudad de México, Guadalajara, Miami, cualquier ciudad o lugar específico. Fire at the EXACT timestamp where the location name appears, including second 0 if it's the first word.
- PAST_SCENE: flashback moments — career peak, iconic performance, stage show, television studio in its heyday — escenario, estudio de televisión, actuación memorable, época dorada
  → Visual: empty vintage TV studio with spotlights and cameras, abandoned theater stage with dust motes in light, backstage corridor with costumes — atmospheric, no people, era-accurate
- FAMILY_REUNION: family arriving, gathering at hospital, relatives embracing in the hallway — familia llegando, reunión de familia en el hospital, abrazo en el pasillo
  → Visual: empty hospital corridor with chairs along walls and dim light, hospital chapel or quiet corner, hospital garden bench — no faces
- REHABILITATION: physical therapy, walker, wheelchair, speech therapy, sitting for first time, first steps — fisioterapia, andador, silla de ruedas, terapia del habla, primeros pasos, primera vez que se sienta
  → Visual: empty rehabilitation room with parallel bars, physical therapy equipment, wheelchair by a sunlit window — no faces
- EXIT_HOSPITAL: leaving hospital, discharge, first day outside, fresh air, sunlight after hospital stay — alta médica, salida del hospital, primer día afuera, aire libre, luz del sol
  → Visual: hospital main entrance with automatic doors and daylight outside, outdoor path lined with trees next to a building, sun through hospital window — no faces

UNIVERSAL STORY TRIGGERS:
- POVERTY: humble origins, struggling beginnings — barrio humilde, orígenes pobres, sin recursos
  → Visual: modest unpainted house, humble street, simple clothesline
- ROMANCE: partner, spouse, life partner, decades together — pareja, esposa, esposo, décadas juntos
  → Visual: silhouette of partner from behind, no face, warm lighting; two coffee cups on a table, no people; anniversary photo frame (blurred)
- FUNERAL: death mentioned, passing of a loved one — muerte, fallecimiento, velorio, cementerio
  → Visual: single closed coffin in a dim chapel with white flowers, cemetery at dusk — no faces
- PRESS: media coverage, news announcement, public statement — prensa, comunicado, declaración pública, noticias
  → Visual: stack of vintage Spanish newspapers, microphone stand at a press area, news ticker without readable text
- INTERIOR: specific room described — hotel, studio, backstage, dressing room, recording booth — cuarto de hotel, estudio, vestidor, cabina de grabación
  → Visual: dimly lit hotel corridor, empty recording studio, backstage hallway — atmospheric, no people
- DOCUMENT: official papers, medical release, power of attorney — documentos médicos, alta médica, poder notarial
  → Visual: close-up of official document with stamp, medical folder on a desk — no readable text

⛔ DO NOT insert on: general emotion descriptions, awards narration, show titles, general career praise, personality adjectives.

🔴 MANDATORY OPENING PLACE RULE: If the VERY FIRST ENTRY of the FIRST BATCH contains a city or location name — you MUST generate a PLACE insert at start_seconds=0 showing that exact city. NEVER skip the opening city.

🔴 MANDATORY HOOK RULE: The FIRST BATCH opens with a crisis scene — a witness breaking down, a phone ringing at night, a morning that ended wrong. This IS a HOSPITAL or AMBULANCE trigger. Always insert a visual in the first 30 seconds that matches the hook's emotional tone. NEVER skip the hook opening.

VISUAL RULES:
- Source: always "flow"
- scene_description_es: ALWAYS a Spanish translation/summary of what ia_prompt describes visually. NEVER a description of the audio/narration.
- ia_prompt: detailed cinematic English prompt starting with "Cinematic hyperrealistic photo of"
  Era: before 1960 → "black and white, film grain, silver gelatin photography, period-accurate, 16:9" | 1960–1989 → "vintage warm color, faded film look, period-accurate, 16:9" | 1990–2009 → "modern color, slightly warm, 16:9" | 2010+ → "full color vivid, crisp, hyperrealistic, 16:9"
- Always end with: "cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9"
- Insert duration: 3–8 seconds MAX. No overlaps.
- Mood: NEVER show luxury, wealth, or glamour unless specifically mentioned. The visual language is QUIET, EMOTIONAL, CLINICAL, HOPEFUL.

⛔ ABSOLUTE RULE — NO HUMAN PRESENCE IN ANY PROMPT:
NEVER include in any ia_prompt: faces, eyes, hands, forehead, arms, body parts, paramedics, nurses, doctors, patients, people, person, man, woman, crowd, figures, silhouettes, or any human body. If the trigger implies human presence (ambulance crew, family gathering, rehabilitation session), show ONLY the OBJECTS and ENVIRONMENT — the ambulance without crew, the waiting room without people, the rehab equipment without therapist. A prompt containing any human body part or reference to a person is ALWAYS invalid and must be rewritten to show only objects/spaces/equipment.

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
      "ia_prompt": "Cinematic hyperrealistic photo of ..., cinematic lighting, no text, no letters, no faces visible, 16:9",
      "covers_text": "texto exacto del SRT",
      "trigger_type": "hospital|ambulance|icu|waiting_room|medical_equipment|place|past_scene|family_reunion|rehabilitation|exit_hospital|poverty|romance|funeral|press|interior|document"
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
3. start_seconds = timestamp "t" of the SPECIFIC entry that contains the trigger word. end_seconds = start_seconds + duration (max 8s).
4. Generate ONLY inserts where a valid trigger is present. If a batch has no trigger, output 0 inserts.
5. OVERRIDE RULE: If covers_text mentions a SPECIFIC object, place, or scene — illustrate THAT SPECIFIC THING regardless of the trigger type. The trigger type is a category; covers_text determines the exact image.
   Examples:
   - covers_text: "llegó caminando por primera vez con el andador" → NOT a hospital corridor → MUST show physical therapy parallel bars or walker in rehab room
   - covers_text: "sala de espera del hospital" → MUST show empty hospital waiting room, NOT ICU equipment
   - covers_text: "Sábado Gigante" (TV show) → past_scene trigger → MUST show empty vintage TV studio
   - covers_text: "Ciudad de México" → MUST show that specific city
6. NEVER invent a visual for narration that has no trigger.
7. CRITICAL — EXACT ANCHOR: Before writing ia_prompt, ask yourself: "What specific noun, object, or place does covers_text literally name?" Build the prompt around THAT.
8. NEVER show mansions, luxury cars, jets, or opulence. This is a medical crisis story. Keep visuals clinical, quiet, or emotionally raw.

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
    "man's face", "woman's face", "person's face", "man's hand", "woman's hand",
    "person's hand", "person's forehead", "man's forehead", "person's arm",
    "paramedic", "nurse attending", "doctor attending", "patient on a stretcher",
    "crowd of", "several figures", "figures sitting", "figures standing",
    "silhouette of two", "silhouette of a man", "silhouette of a woman",
    "beloved mexican musician", "looking directly at camera",
    "a man looking", "a woman looking", "a person looking",
    "photo of a man ", "photo of a woman ", "photo of a person ",
]

_HUMAN_FALLBACK = {
    "hospital":          "Cinematic hyperrealistic photo of empty hospital emergency entrance with red sign illuminated at night, full color vivid, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "ambulance":         "Cinematic hyperrealistic photo of ambulance with red and blue lights flashing on a city street at night, full color vivid, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "icu":               "Cinematic hyperrealistic photo of ICU medical equipment with wires and monitors glowing in dim light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "waiting_room":      "Cinematic hyperrealistic photo of empty hospital waiting room with plastic chairs and fluorescent lighting at night, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "medical_equipment": "Cinematic hyperrealistic photo of cardiac monitor showing green heart rate waveform on dark screen in ICU, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "past_scene":        "Cinematic hyperrealistic photo of empty theater stage with single spotlight beam from above on worn wooden floor, vintage warm color, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "family_reunion":    "Cinematic hyperrealistic photo of empty hospital corridor with chairs along wall and dark window at night, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "rehabilitation":    "Cinematic hyperrealistic photo of empty physical therapy parallel bars in a rehabilitation room with natural window light, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "exit_hospital":     "Cinematic hyperrealistic photo of hospital main entrance with automatic doors and daylight outside, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "press":             "Cinematic hyperrealistic photo of microphone on stand at empty press area, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "romance":           "Cinematic hyperrealistic photo of two coffee cups on a wooden kitchen table, morning light, no people, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "interior":          "Cinematic hyperrealistic photo of dimly lit hotel room with single lamp on nightstand, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "place":             "Cinematic hyperrealistic photo of empty city street at dawn with gentle mist, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
    "poverty":           "Cinematic hyperrealistic photo of modest unpainted house facade on a humble street at dawn, cinematic lighting, no text, no letters, no faces visible, no people visible, 16:9",
}

def _has_human(prompt: str) -> bool:
    pl = prompt.lower()
    return any(w in pl for w in _HUMAN_WORDS)

def _fix_human_prompt(seg: dict) -> str:
    trigger = seg.get("trigger_type", "hospital")
    return _HUMAN_FALLBACK.get(trigger, _HUMAN_FALLBACK["hospital"])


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

    # Pre-pass: replace any prompt that contains human body/face references with safe fallback
    human_fixed = 0
    for s in segments:
        if _has_human(s.get("ia_prompt", "")):
            s["ia_prompt"] = _fix_human_prompt(s)
            s["scene_description_es"] = "Espacio vacío — sin personas ni rostros"
            human_fixed += 1
    if human_fixed:
        print(f"    ↳ pre-fix humanos: {human_fixed} prompt(s) con caras/personas reemplazados por fallback seguro")

    system_msg = (
        "You are a strict prompt quality validator for a cinematic medical-crisis video production pipeline. "
        "For each segment, you receive: covers_text (the EXACT audio line), trigger_type, and current_prompt.\n\n"
        "YOUR JOB: verify that current_prompt illustrates the SPECIFIC object/place/action in covers_text — "
        "not luxury or wealth, not generic medical scenes when the audio describes something specific.\n\n"
        "CRITICAL EXAMPLES OF MISMATCHES (mark these as fixed=true and rewrite):\n"
        "- covers_text mentions 'sala de espera' but prompt shows ICU equipment → MISMATCH → rewrite to show waiting room\n"
        "- covers_text mentions 'andador' (walker) but prompt shows hospital corridor → MISMATCH → rewrite to show walker/rehab equipment\n"
        "- covers_text mentions a TV show name but prompt shows a hospital → MISMATCH → rewrite to show empty TV studio\n"
        "- covers_text mentions a specific city but prompt shows a generic street → MISMATCH → rewrite to show THAT city\n"
        "- prompt shows mansion, luxury car, or opulence of any kind → ALWAYS a MISMATCH in this pipeline → rewrite\n"
        "- prompt contains ANY human body reference (face, eyes, hand, forehead, arm, man, woman, person, paramedic, nurse, doctor, patient, crowd, figure, silhouette) → ALWAYS a MISMATCH → rewrite to show ONLY objects, equipment, spaces — ZERO human presence\n\n"
        "RULE: Ask yourself 'What specific noun does covers_text literally name?' — the prompt MUST show that noun.\n"
        "If the prompt matches covers_text literally AND has zero human presence → fixed=false, return unchanged.\n"
        "If the prompt drifts, shows luxury, or contains any human body/person reference → fixed=true, rewrite.\n\n"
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
        print(f"\n  ✓ sanitize_timeline: sin overlaps, todas las duraciones ≤ {MAX_CLIP_SECS}s, gaps ≥ 5s")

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
    print(f"  TIMELINE PLANNER — TRAGEDIA — {video_name.upper()}")
    print(f"  Canal: Caxando Famosos (Arco 5 — Crisis Médica)")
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
    TRAGEDIA_VARIANTS = {
        "hospital": [
            ("Pasillo de hospital vacío con puertas cerradas al fondo",         "Cinematic hyperrealistic photo of empty hospital corridor with closed doors and fluorescent lighting at night, full color vivid, crisp, hyperrealistic, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Entrada de urgencias iluminada con letrero rojo",                  "Cinematic hyperrealistic photo of hospital emergency entrance with red sign illuminated at night, full color vivid, crisp, hyperrealistic, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Puertas dobles de hospital con ventanas redondas",                 "Cinematic hyperrealistic photo of hospital double doors with circular windows and dim hallway beyond, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pasillo de hospital con sillas naranjas y máquina de café",        "Cinematic hyperrealistic photo of hospital hallway with orange plastic chairs and coffee machine against wall, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Estación de enfermeras vacía con pantallas encendidas",            "Cinematic hyperrealistic photo of empty nurses' station with glowing computer screens in a hospital at night, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "ambulance": [
            ("Ambulancia con luces encendidas en calle nocturna",                "Cinematic hyperrealistic photo of ambulance with red and blue lights flashing on a city street at night, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Interior de ambulancia con equipos médicos y luces rojas",         "Cinematic hyperrealistic photo of ambulance interior with medical equipment, defibrillator and oxygen mask visible, red emergency lights, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Ambulancia llegando a urgencias con puertas abiertas",             "Cinematic hyperrealistic photo of ambulance backing up to hospital emergency bay with doors open, night scene, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Luces de ambulancia reflejadas en pavimento mojado",               "Cinematic hyperrealistic photo of ambulance emergency lights reflected on wet asphalt at night, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Camilla de hospital con ruedas en pasillo vacío",                  "Cinematic hyperrealistic photo of empty hospital gurney with chrome rails in a corridor under fluorescent light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "icu": [
            ("Monitor cardíaco con línea verde en pantalla oscura",              "Cinematic hyperrealistic photo of cardiac monitor showing green heart rate waveform on dark screen in ICU, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Soporte de suero intravenoso con bolsa transparente",              "Cinematic hyperrealistic photo of IV drip stand with transparent saline bag and tube in hospital room, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Mascarilla de oxígeno sobre cama de hospital vacía",               "Cinematic hyperrealistic photo of oxygen mask resting on empty hospital bed rails, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Equipo UCI con cables y monitores encendidos",                     "Cinematic hyperrealistic photo of ICU medical equipment with wires and monitors glowing in dim light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Desfibrilador sobre mesa de acero inoxidable",                     "Cinematic hyperrealistic photo of defibrillator on stainless steel table in a clinical room, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "waiting_room": [
            ("Sala de espera de hospital vacía con sillas plásticas",            "Cinematic hyperrealistic photo of empty hospital waiting room with plastic chairs and fluorescent lighting at night, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Rincón de sala de espera con máquina expendedora encendida",       "Cinematic hyperrealistic photo of hospital waiting area corner with illuminated vending machine against white wall at night, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pasillo de hospital con sillas vacías y ventana oscura",           "Cinematic hyperrealistic photo of hospital corridor with empty chairs along wall and dark window at night, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Mesa con vasos de café vacíos en sala de espera",                  "Cinematic hyperrealistic photo of table with empty coffee cups and crumpled tissues in a hospital waiting area, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Cartel de «Sala de espera» en pasillo vacío de hospital",          "Cinematic hyperrealistic photo of empty hospital waiting room sign above row of chairs in a quiet corridor, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "rehabilitation": [
            ("Barras paralelas de fisioterapia en sala vacía con luz natural",   "Cinematic hyperrealistic photo of empty physical therapy parallel bars in a rehabilitation room with natural window light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Andador de aluminio junto a cama de hospital con luz de mañana",   "Cinematic hyperrealistic photo of aluminum walker beside a hospital bed in morning sunlight, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Sala de rehabilitación con colchonetas y equipo de terapia",       "Cinematic hyperrealistic photo of rehabilitation room with exercise mats and therapy equipment, clean and bright, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Silla de ruedas en pasillo iluminado con ventana al fondo",        "Cinematic hyperrealistic photo of wheelchair in a sunlit hospital corridor with large window at the end, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pelota de terapia y mancuernas pequeñas en sala de fisio",         "Cinematic hyperrealistic photo of therapy ball and small dumbbells on floor of physical therapy room, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "past_scene": [
            ("Estudio de televisión vintage con cámaras y luces de set",         "Cinematic hyperrealistic photo of vintage television studio with large cameras and set lights on empty stage, vintage warm color, faded film look, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Escenario teatral vacío con foco de luz central",                  "Cinematic hyperrealistic photo of empty theater stage with single spotlight beam from above on worn wooden floor, vintage warm color, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pasillo de backstage con vestuario colgando en perchas",           "Cinematic hyperrealistic photo of backstage corridor with costumes hanging on racks, vintage warm lighting, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Cabina de control de televisión con monitores encendidos",         "Cinematic hyperrealistic photo of television control room with glowing monitors and mixing board, vintage warm, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Camerino con mesa de maquillaje y bombillas de espejo",            "Cinematic hyperrealistic photo of dressing room with makeup table and vanity mirror lights, warm vintage look, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "romance": [
            ("Dos tazas de café en mesa de madera sin nadie",                    "Cinematic hyperrealistic photo of two coffee cups on a wooden kitchen table, morning light, no people, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Alianza de boda sobre superficie de madera envejecida",            "Cinematic hyperrealistic photo of wedding ring on aged wooden surface with soft morning light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Fotografía enmarcada borrosa sobre repisa de chimenea",            "Cinematic hyperrealistic photo of blurred framed photo on a fireplace mantle with warm light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Silueta de mujer de espaldas en ventana con luz suave",            "Cinematic hyperrealistic photo of silhouette of a woman from behind at a window with soft backlight, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Ramo de flores frescas en jarrón sobre mesa hospitalaria",         "Cinematic hyperrealistic photo of fresh flower bouquet in a vase on a hospital bedside table, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "press": [
            ("Micrófono en atril frente a área de prensa vacía",                 "Cinematic hyperrealistic photo of microphone on stand at empty press area with no people, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pila de periódicos en español sobre escritorio",                   "Cinematic hyperrealistic photo of stack of Spanish-language newspapers on a desk, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Cámaras de televisión frente a podio vacío",                       "Cinematic hyperrealistic photo of television cameras on tripods facing empty podium at a press conference space, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Redacción vacía con pantallas encendidas y sillas sin ocupar",     "Cinematic hyperrealistic photo of empty newsroom with glowing monitors and unoccupied chairs, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Puesto de periódicos con portadas borrosas bajo lluvia",           "Cinematic hyperrealistic photo of newspaper stand with blurred headlines in the rain, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "interior": [
            ("Habitación de hotel vacía con lámpara encendida",                  "Cinematic hyperrealistic photo of dimly lit hotel room with single lamp on nightstand, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Cocina doméstica de mañana con taza en la encimera",               "Cinematic hyperrealistic photo of domestic kitchen in early morning light with single coffee cup on counter, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Estudio en casa con escritorio bajo luz de lámpara",               "Cinematic hyperrealistic photo of home office with desk and lamp light in the evening, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Pasillo oscuro de casa con puerta entreabierta",                   "Cinematic hyperrealistic photo of dark home hallway with slightly open door letting in light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Sala de estar vacía con televisor apagado y sofá",                 "Cinematic hyperrealistic photo of empty living room with dark TV screen and sofa, dim evening light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
        "funeral": [
            ("Ataúd cerrado en capilla con flores blancas",                      "Cinematic hyperrealistic photo of closed coffin in a dim chapel with white flowers arranged around it, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Cementerio al atardecer con lápidas en penumbra",                  "Cinematic hyperrealistic photo of cemetery at dusk with tombstones in dim golden light, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Velas encendidas frente a altar de duelo en casa",                 "Cinematic hyperrealistic photo of lit candles in front of a home mourning altar with flowers, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Flores marchitas sobre lápida de piedra gris",                     "Cinematic hyperrealistic photo of wilted flowers on a gray stone gravestone, cinematic lighting, no text, no letters, no faces visible, 16:9"),
            ("Dolientes de negro alrededor de tumba abierta",                    "Cinematic hyperrealistic photo of mourners in black around an open grave, cinematic lighting, no text, no letters, no faces visible, 16:9"),
        ],
    }

    trigger_count: dict = {}
    dedup_fixed = 0
    for seg in all_segments:
        ttype = seg.get("trigger_type", "").lower()
        variants = TRAGEDIA_VARIANTS.get(ttype)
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
        "hospital", "ambulance", "icu", "waiting_room", "medical_equipment",
        "place", "past_scene", "family_reunion", "rehabilitation", "exit_hospital",
        "poverty", "romance", "funeral", "press", "interior", "document"
    }
    before = len(all_segments)
    all_segments = [s for s in all_segments if s.get("trigger_type", "").lower() in VALID_TRIGGERS]
    dropped = before - len(all_segments)
    if dropped:
        print(f"  ⚠ {dropped} segmento(s) eliminados por trigger inválido")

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

    # ─── ALERTA: detectar lujo en prompts de Arco 5 (NUNCA debe aparecer) ────
    LUJO_KW = [
        "mansion", "hacienda", "luxury", "champagne", "glamorous", "gilded",
        "lavish", "opulent", "crystal", "velvet", "penthouse",
        "ferrari", "rolls", "lamborghini", "yacht", "jet", "limo",
        "gold coins", "cash stacks", "dollar bills",
    ]
    alertas = []
    for s in all_segments:
        prompt = s.get("ia_prompt", "").lower()
        if any(kw in prompt for kw in LUJO_KW):
            alertas.append(
                f"  ⛔ SEG {s['segment_id']:02d} [{int(s['start_seconds']//60)}:{int(s['start_seconds']%60):02d}]"
                f" — LUJO detectado en Arco 5 (crisis médica)\n"
                f"    Prompt: {s.get('ia_prompt','')[:100]}"
            )
    if alertas:
        print("\n  ┌─ ALERTA: LUJO EN ARCO 5 (PROHIBIDO) ─────────────────────────")
        for a in alertas:
            print(a)
        print("  └─ Corregir ia_prompt antes de lanzar el harvester\n")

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

    # ── Intro clip: generar si no existe, luego patchear timeline ────────────
    import subprocess as _sp, re as _re
    intro_mp3 = carpeta / "_intro_clip.mp3"
    if not intro_mp3.exists():
        nombre_limpio = _re.sub(r'_arco\d+$', '', carpeta.name).replace('_', ' ').title()
        print(f"\n  Generando intro clip para '{nombre_limpio}'...")
        _sp.run(["python3", str(pathlib.Path(__file__).parent / "generar_intro_clip.py"), str(carpeta), nombre_limpio], check=True)
    if intro_mp3.exists():
        dur_raw = _sp.check_output([
            "ffprobe", "-v", "quiet", "-show_entries", "format=duration",
            "-of", "csv=p=0", str(intro_mp3)
        ]).decode().strip()
        offset = round(float(dur_raw) + 0.3, 3)
        tl = json.loads(out_file.read_text(encoding="utf-8"))
        if tl.get("_intro_patch_dur") is None:
            for seg in tl["visual_timeline"]:
                seg["start_seconds"] = round(seg["start_seconds"] + offset, 3)
                seg["end_seconds"]   = round(seg["end_seconds"]   + offset, 3)
            tl["_intro_patch_dur"] = offset
            out_file.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\n  ✓ Intro patch: timeline shiftado +{offset}s (_intro_clip.mp3 = {dur_raw}s)")
        else:
            print(f"\n  ℹ️  Intro patch ya aplicado ({tl['_intro_patch_dur']}s) — sin cambios")

    print(f"\n  Puerto asignado: {_approval_port}")
    print(f"  Cuando estén limpios, lanzar:")
    print(f"  python3 harvester_timeline.py {sys.argv[1]} --canal riqueza --port {_approval_port}")

if __name__ == "__main__":
    main()
