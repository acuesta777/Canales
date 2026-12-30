#!/usr/bin/env python3
"""
generar_timeline_ultimahora.py — Planificador visual para Arco 8 "Última Hora".

Lee el SRT del video → Gemini analiza cada segmento → asigna fuente de imagen
→ genera 05-montaje/timeline.json anclado al audio.

Triggers válidos (13) — temática investigación/noticia/drama judicial:
  ACCIÓN:    raid · arrest · pursuit
  LUGAR:     place · house_interior · crime_scene
  SECRETO:   hidden_money · document · evidence
  DRAMA:     funeral · coffin · mourning
  PERSONAS:  witness · victim · accused
  GENÉRICO:  press · interior · night_operation

Uso:
    python3 generar_timeline_ultimahora.py riqueza/ines_gomez_mont/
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

SYSTEM_PROMPT = """You are a Visual Timeline Planner for a Spanish-language YouTube investigative news channel ("Última Hora"). The channel covers breaking news: raids, arrests, judicial scandals, hidden money, celebrity crimes, funerals, and high-drama true stories. The tone is documentary + telenovela — cinematic, serious, intense.

CONTEXT: The video has real footage in the background. Your job is to find 7–15 moments in the first 10 minutes of narration where an IMAGE INSERT would reinforce the tension. Only insert on clear trigger moments.

TRIGGER TYPES — insert ONLY when one of these is clearly present:

ACTION TRIGGERS:
- RAID: police raid, door broken down, cateo, allanamiento, agentes irrumpiendo, entrada forzada, operativo, madrugada con policías
  → Visual: dark hallway with broken door frame at night, police flashlight beams in a dark corridor, shattered wooden door on the floor, tactical team silhouettes entering a building from behind — no faces
- ARREST: arrest in the street, detención migratoria, handcuffed, detenida, esposada, agentes abordando a alguien en la calle
  → Visual: empty city sidewalk at dawn with police tape, handcuffs on a sidewalk, police car lights reflecting off wet pavement, immigration office corridor — no people's faces
- PURSUIT: five-year fugue, escape, chase, years on the run, prófuga, fuga, búsqueda internacional
  → Visual: empty airport terminal at night, international border checkpoint in dim light, surveillance camera on a wall, airport departure board — no faces

LOCATION TRIGGERS:
- PLACE: any real location mentioned — city, neighborhood, Miami, Florida, Mexico City, specific address, pueblo, estado
  → Visual: aerial view or elegant street-level shot of that specific city/era, cinematic establishing shot — no faces
- HOUSE_INTERIOR: the house being raided or searched, inside the mansion, search going room by room, cajón por cajón, ropero por ropero, la residencia
  → Visual: empty elegant room with dramatic shadows, open wardrobes with nothing inside, overturned drawers on a marble floor, luxury living room in disarray — no people
- CRIME_SCENE: the specific location of the crime, jail, detention center, courtroom, sala de audiencias, centro de detención, fiscalía
  → Visual: empty modern courtroom with gallery benches, detention center corridor, federal courthouse exterior at dusk — no faces

MONEY / EVIDENCE TRIGGERS:
- HIDDEN_MONEY: money buried, dinero enterrado, escondido, cash hidden in a garden, under the floor, 3000 millones, billones, millones desviados, cuentas fantasma
  → Visual: hole in a garden with wrapped bundles of cash visible, loose tiles pried up revealing a cache, stacks of bundled bills in a hidden compartment — no faces
- DOCUMENT: expediente, cuadernos del laberinto, documents, libreta del contador, contratos, transferencias, operaciones bancarias rastreadas, órdenes de aprehensión
  → Visual: open legal file folder on a desk with handwritten notes, stack of official documents with wax seals, magnifying glass over a ledger with coded entries — no readable text, no faces
- EVIDENCE: physical evidence, bienes localizados, hallazgos, lo que encontraron, testigo protegido, declarations
  → Visual: numbered evidence bags on a metallic table, sealed document boxes in a file room, evidence tape on a door, forensic gloves next to sealed bags — no faces

FUNERAL / MOURNING TRIGGERS:
- COFFIN: féretro, ataúd, coffin arriving, llegó el féretro, bajó del vehículo, fue enterrado
  → Visual: single dark wooden coffin carried by pallbearers (shot from behind, no faces), hearse parked outside a church at dusk, white flowers on a closed casket — no faces
- FUNERAL: velorio, cortejo fúnebre, mourners in black, el pueblo salió a despedirlo, banderas a media asta, luto decretado
  → Visual: small village church exterior with people dressed in black gathered silently (shot from above/far), cemetery path lined with candles at dusk, mourners walking behind a hearse on a cobblestone street — no faces
- MOURNING: a widow, the wife receiving the news, una viuda joven, esposa esperando, llorando en el hospital, se enteró
  → Visual: empty hospital corridor at 3am with a single person sitting (shot from behind), dim hallway with a waiting chair and a window to a dark parking lot, woman's silhouette in a doorway — no faces

PEOPLE TRIGGERS:
- WITNESS: testigo protegido, someone who talked, declaraciones, the person who decided to speak, sources
  → Visual: empty interrogation room with a single metal chair under fluorescent light, shadowed figure in a witness stand (from behind), voice modulator equipment in a police interview room — no faces
- ACCUSED: la acusada, la conductora, la comadre, the person at the center of the case, referenced by role
  → Visual: empty judge's bench in a modern courtroom, prosecution table with files and water glasses, defendant's chair in an empty courtroom — no faces

GENERIC TRIGGERS:
- PRESS: noticia estalló, el país se partió en dos, redes sociales, medios de comunicación, el mundo supo, cobertura mediática
  → Visual: glowing newsroom at night with multiple screens, television studio from outside through a glass window at dusk, stack of newspapers with blurred headlines — no readable text, no faces
- INTERIOR: specific described room — kitchen where she was standing, the hospital corridor, the linoleum floor, the waiting room
  → Visual: match the specific room described in narration — empty kitchen at night, fluorescent hospital hallway, cold waiting area chairs — no people
- NIGHT_OPERATION: madrugada, 3am, operation at night, before dawn, agentes posicionados, perímetro silencioso, vehicles without markings
  → Visual: empty city street at 3am with police vehicles parked without markings, dark residential street with a single streetlight, tactical vehicles in a parking lot before dawn — no faces

⛔ DO NOT insert on: general narrative transitions, emotions described without location, background music references, host commentary, channel promos, philosophical reflections.

🔴 MANDATORY OPENING RULE: If the VERY FIRST entry contains a city or location name — Miami, Ciudad de México, un pueblo pequeño, Florida — you MUST generate a PLACE insert at start_seconds=0. NEVER skip the opening city.

🔴 MANDATORY HOOK RULE: The first batch almost always starts with the most dramatic moment (door breaking, arrest, coffin arriving). This IS a trigger — always insert a visual for the first dramatic moment in the first 30 seconds.

VISUAL RULES:
- Source: always "flow"
- scene_description_es: ALWAYS a Spanish description of what ia_prompt shows visually. NEVER the audio narration.
- ia_prompt: detailed cinematic English prompt starting with "Cinematic hyperrealistic photo of"
  Era for news stories: modern → "full color vivid, crisp, hyperrealistic, 16:9" | historical → "warm muted tones, slightly desaturated, period-accurate, 16:9"
- Always end with: "cinematic lighting, no text, no letters, no faces visible, 16:9"
- Insert duration: 3–8 seconds MAX. No overlaps.

⛔ ABSOLUTE NO-FACE RULE — NEVER describe a person's face, eyes, smile, expression, or any body part above the shoulders.
FORBIDDEN phrases (never use): "face", "eyes", "smile", "expression", "portrait", "close-up of a person", "man's face", "woman's face", "elderly woman with kind eyes", "timid smile", "tears on", "looking at the camera", "headshot", "facial", "rostro", "cara".
If the narrative mentions a person — represent them through their OBJECTS, not their body:
  → A nervous man → his worn hat on a chair, his crumpled jacket on a hook
  → An elegant woman → her gloves on a table, her heels by the door, an empty armchair with a shawl
  → A grieving widow → an empty wedding ring box on a nightstand, a wilted bouquet on a table
  → A child → a small backpack hung on a low hook, a pair of small shoes by the door
  → A judge/accused → an empty defendant's chair, a gavel on a bench, court documents
ALWAYS represent people through their environment, clothing, or personal objects — NEVER through their body or face.

OUTPUT: Valid JSON only.
{
  "visual_timeline": [
    {
      "segment_id": 1,
      "source": "flow",
      "start_seconds": 4.5,
      "end_seconds": 11.5,
      "duration": 7.0,
      "scene_description_es": "Descripción en español de LO QUE MUESTRA la imagen — NO el audio.",
      "ia_prompt": "Cinematic hyperrealistic photo of ..., cinematic lighting, no text, no letters, no faces visible, 16:9",
      "covers_text": "texto exacto del SRT que disparó el trigger",
      "trigger_type": "raid|arrest|pursuit|place|house_interior|crime_scene|hidden_money|document|evidence|coffin|funeral|mourning|witness|accused|press|interior|night_operation"
    }
  ]
}"""

USER_TEMPLATE = """BATCH {batch_number} of {total_batches}
TIME WINDOW: {batch_start}s → {batch_end}s
VIDEO/CASE: {video_name}

SRT ENTRIES (Spanish narration, each with exact timestamps):
{sentences_json}

RULES:
1. Use EXACT timestamps — never invent seconds
2. Group 2–4 consecutive SRT entries into ONE insert
3. start_seconds = timestamp of the SPECIFIC entry with the trigger word. end_seconds = start_seconds + duration (max 8s).
4. Generate ONLY inserts where a valid trigger is present. If no trigger → 0 inserts.
5. OVERRIDE RULE: If covers_text mentions a SPECIFIC object/location/action — illustrate THAT EXACT THING. The trigger type is a category, not a visual prescription.
   ✅ CORRECT: covers_text "la puerta no resistió tres golpes" → show broken door frame with splinters, not generic police
   ✅ CORRECT: covers_text "el dinero estaba enterrado en el jardín" → show hole in earth with wrapped bills visible
   ✅ CORRECT: covers_text "se quedó sentada en un pasillo de linóleo frío" → show cold hospital waiting corridor with plastic chairs at 3am
   ❌ WRONG: any of the above showing generic wealth/luxury
6. NEVER invent a visual for narration with no trigger.
7. Build ia_prompt around the SPECIFIC noun in covers_text — not the general topic.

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
            print(f"    ↳ covers_text rellenado desde SRT en {filled} segmento(s)")

    system_msg = (
        "You are a strict prompt quality validator for a cinematic investigative news video pipeline. "
        "For each segment: covers_text = exact audio line, trigger_type = category, current_prompt = what it currently shows.\n\n"
        "YOUR JOB: verify that current_prompt illustrates the SPECIFIC object/place/action in covers_text — "
        "not the channel's general topic, not the trigger type's default visual.\n\n"
        "CRITICAL MISMATCHES (mark fixed=true and rewrite):\n"
        "- covers_text 'la puerta no resistió tres golpes' but prompt shows generic police raid → rewrite to show broken door frame\n"
        "- covers_text 'dinero enterrado en el jardín' but prompt shows cash on a table → rewrite to show buried bundles in earth\n"
        "- covers_text 'pasillo de linóleo frío' but prompt shows luxury lobby → rewrite to show cold hospital corridor at 3am\n"
        "- covers_text mentions a specific city but prompt shows generic street → rewrite to show that city\n\n"
        "⛔ ABSOLUTE NO-FACE RULE — also mark fixed=true and rewrite any prompt that contains: "
        "face, eyes, smile, expression, portrait, close-up of a person, man's face, woman's face, "
        "elderly woman with kind eyes, timid smile, tears on, looking at the camera, headshot, facial, rostro, cara. "
        "Replace person descriptions with their OBJECTS: worn hat on a chair, gloves on a table, empty armchair with a shawl, "
        "small shoes by a door, defendant's empty chair, court gavel, crumpled jacket on a hook.\n\n"
        "If prompt matches covers_text literally AND has no face/person description → fixed=false, return unchanged.\n"
        "Always start rewritten prompts with 'Cinematic hyperrealistic photo of'. "
        "End with 'cinematic lighting, no text, no letters, no faces visible, 16:9'. "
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
            OR_ENDPOINT,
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


_FACE_PATTERNS = re.compile(
    r"\b(face|eyes|smile|smiling|expression|portrait|close-up of a (man|woman|person|elderly)|"
    r"man\'s face|woman\'s face|person\'s face|elderly (woman|man) with|"
    r"timid smile|tears on (his|her)|looking at the camera|headshot|facial|rostro|cara)\b",
    re.IGNORECASE,
)

_FACE_REPLACEMENTS = {
    # person → their objects
    "elderly woman": "empty armchair with a shawl draped over it",
    "elderly man": "worn fedora hat resting on an empty chair",
    "man with": "crumpled jacket hanging on a hook",
    "woman with": "pair of elegant gloves laid on a velvet surface",
    "man's face": "worn hat on a wooden chair in a dim room",
    "woman's face": "empty armchair beside a window with sheer curtains",
    "person's face": "personal belongings left on a table in a quiet room",
}


def sanitize_no_faces(segments):
    """Programmatic last-pass: detect face/person keywords and rewrite with safe object-based alternatives."""
    fixed = 0
    for seg in segments:
        prompt = seg.get("ia_prompt", "")
        if not _FACE_PATTERNS.search(prompt):
            continue
        # Build a replacement prompt based on the trigger type
        trigger = seg.get("trigger_type", "interior")
        covers = seg.get("covers_text", "")
        # Safe fallback by trigger
        fallbacks = {
            "mourning":   "empty hospital waiting room corridor at 3am, single plastic chair facing a dark window, cold fluorescent light",
            "funeral":    "single white candle burning on a wooden table next to a wilted flower, dim room with heavy curtains",
            "witness":    "empty interrogation room with a metal chair under a single fluorescent light, voice recorder on the table",
            "accused":    "empty defendant's wooden chair in a silent courtroom, prosecution documents stacked on a desk",
            "press":      "glowing newsroom screens at night showing blurred headlines, stack of newspapers on a wet sidewalk",
            "interior":   "empty quiet room at night with a single lamp casting long shadows, personal objects on a small table",
            "place":      "cinematic street-level shot of a city neighborhood at dusk, warm streetlights, no people",
            "past_scene": "vintage photograph lying on a weathered wooden surface, edges worn, soft warm light",
        }
        base = fallbacks.get(trigger, "empty room with dramatic shadows and a single personal object on a table, cinematic atmosphere")
        new_prompt = (
            f"Cinematic hyperrealistic photo of {base}, "
            "full color vivid, crisp, hyperrealistic, 16:9, cinematic lighting, no text, no letters, no faces visible, 16:9"
        )
        seg["ia_prompt"] = new_prompt
        fixed += 1
        print(f"  🚫 sanitize_no_faces: SEG {seg['segment_id']:02d} — cara detectada → reemplazado con objeto")
    if fixed:
        print(f"  🚫 sanitize_no_faces: {fixed} prompt(s) con cara eliminados")
    else:
        print(f"  ✓ sanitize_no_faces: ningún prompt con cara detectada")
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
            fixes.append(f"  ⚠ SEG {s['segment_id']}: duración {duration:.1f}s → {MAX_CLIP_SECS}s")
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
                fixes.append(f"  ⚠ OVERLAP SEG {cur['segment_id']} eliminado (duración {cur['duration']:.2f}s < 1s)")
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
                fixes.append(f"  ⚠ SEG {s['segment_id']}: duración {duration:.1f}s → {new_end - s['start_seconds']:.1f}s (extendido)")
                s['end_seconds'] = new_end
                s['duration']    = round(new_end - s['start_seconds'], 3)
            else:
                s['_delete'] = True
                fixes.append(f"  ⚠ SEG {s['segment_id']} eliminado (duración {duration:.1f}s < 3s)")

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


# ── Variantes de dedup por trigger ──────────────────────────────────────────
ULTIMAHORA_VARIANTS = {
    "raid": [
        ("Pasillo oscuro con marco de puerta roto y madera astillada",
         "Cinematic hyperrealistic photo of dark hallway with broken door frame and wood splinters on the floor, police flashlight beam, full color vivid, crisp, hyperrealistic, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Puerta interior de madera con bisagras arrancadas en suelo",
         "Cinematic hyperrealistic photo of interior wooden door torn off its hinges lying on a tiled floor, modern residential hallway at night, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Pasillos tácticos iluminados con linternas en la oscuridad",
         "Cinematic hyperrealistic photo of dark residential corridor with multiple flashlight beams cutting through the darkness, modern apartment building at 3am, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Exterior de casa residencial con vehículos sin identificación a las 3am",
         "Cinematic hyperrealistic photo of quiet suburban street at 3am with black unmarked vehicles parked, single streetlight casting shadows, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Chaleco antibalas colgado en silla antes del operativo",
         "Cinematic hyperrealistic photo of tactical vest on a chair in a dimly lit briefing room before an operation, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "arrest": [
        ("Esposas de acero sobre asfalto mojado de madrugada",
         "Cinematic hyperrealistic photo of steel handcuffs resting on wet asphalt at night under street lights, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Patrulla con luces rojas y azules reflejadas en acera",
         "Cinematic hyperrealistic photo of police car with red and blue lights reflecting off a wet urban sidewalk at dawn, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Pasillo de centro de detención migratoria vacío",
         "Cinematic hyperrealistic photo of empty immigration detention center corridor with fluorescent lighting, beige walls and steel doors, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Puerta de celda de acero gris con ventanilla cerrada",
         "Cinematic hyperrealistic photo of gray steel cell door with small closed window in a modern detention facility, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Sala de procesamiento de detenidos con escritorios vacíos",
         "Cinematic hyperrealistic photo of empty arrest processing room with desk, fingerprint station, and fluorescent overhead lights, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "hidden_money": [
        ("Fajos de billetes envueltos enterrados bajo tierra de jardín",
         "Cinematic hyperrealistic photo of wrapped bundles of cash partially buried in dark garden soil, hole visible, dramatic spotlight from above, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Loseta de piso levantada revelando espacio con objetos envueltos",
         "Cinematic hyperrealistic photo of pried-up floor tile revealing a hidden compartment with wrapped objects inside, modern luxury home floor, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Caja fuerte empotrada abierta con contenido vacío",
         "Cinematic hyperrealistic photo of open wall safe with empty interior, modern home office wall, single lamp light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Fajos de billetes en bolsas selladas sobre mesa metálica",
         "Cinematic hyperrealistic photo of bundles of cash in evidence sealed bags laid out on a stainless steel table, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Excavación en jardín con señalización de evidencia forense",
         "Cinematic hyperrealistic photo of garden excavation site with yellow evidence markers in the soil, forensic tools beside the hole, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "document": [
        ("Expediente judicial abierto con páginas codificadas",
         "Cinematic hyperrealistic photo of open legal case file with coded handwritten pages and rubber stamps, wooden desk, dim office lighting, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Libreta de contabilidad con anotaciones en dos tipos de letra",
         "Cinematic hyperrealistic photo of open accounting notebook with two distinct handwriting styles on the same page, wooden desk under warm lamp, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Órdenes de aprehensión apiladas con sello oficial",
         "Cinematic hyperrealistic photo of stack of arrest warrant papers with official wax seals and rubber stamps on a prosecutor's desk, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Expediente bancario con líneas resaltadas en amarillo",
         "Cinematic hyperrealistic photo of open bank statement printout with yellow highlighted lines on a prosecutor's desk, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Mazo de juez sobre escritorio de sala de audiencias",
         "Cinematic hyperrealistic photo of wooden gavel resting on a courtroom bench, modern federal courthouse interior, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "coffin": [
        ("Ataúd de madera oscura llevado por dolientes de negro",
         "Cinematic hyperrealistic photo of dark wooden coffin carried by pallbearers dressed in black, shot from behind at a low angle, cobblestone village street, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Ataúd cerrado con flores blancas en capilla iluminada con velas",
         "Cinematic hyperrealistic photo of closed dark casket with white flower arrangement in a candlelit chapel, dim warm light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Vehículo fúnebre llegando a pueblo con gente en la acera",
         "Cinematic hyperrealistic photo of hearse parked outside a small village church, people gathered on the sidewalk (shot from above, no faces), full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Flores frescas blancas sobre tapa de ataúd cerrado",
         "Cinematic hyperrealistic photo of fresh white flowers arranged on top of a closed dark wood casket in a chapel, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Carretera de acceso a pueblo pequeño al amanecer con banderas a media asta",
         "Cinematic hyperrealistic photo of empty village road at dawn with flags at half-mast on lampposts, early morning light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "funeral": [
        ("Vecinos de negro en callejón de pueblo viendo pasar el cortejo",
         "Cinematic hyperrealistic photo of cobblestone village alley with people dressed in black standing in doorways watching a procession pass (shot from above, no faces), full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Cementerio de pueblo con tumbas y velas encendidas al atardecer",
         "Cinematic hyperrealistic photo of small village cemetery with lit candles between tombstones at dusk, golden light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Iglesia de piedra pequeña con dolientes reunidos afuera",
         "Cinematic hyperrealistic photo of small stone village church exterior with mourners gathered outside (shot from far, figures small, no faces), overcast sky, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Flores sobre tumba fresca bajo árbol en cementerio",
         "Cinematic hyperrealistic photo of fresh flowers laid on a newly dug grave under a tree in a village cemetery, soft light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Hombres con gorras quitándoselas en señal de respeto",
         "Cinematic hyperrealistic photo of several men's hands holding removed caps against their chests, respectful gesture in a village street, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "mourning": [
        ("Pasillo de hospital a las 3am con silla vacía junto a ventana",
         "Cinematic hyperrealistic photo of empty hospital corridor at 3am with a single plastic chair facing a dark window, cold fluorescent lighting, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Silueta femenina de espaldas en umbral de puerta iluminada",
         "Cinematic hyperrealistic photo of female silhouette from behind standing in a doorway with backlight, indistinct background, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Sala de espera de urgencias vacía con sillas de plástico",
         "Cinematic hyperrealistic photo of empty hospital emergency waiting room with orange plastic chairs and fluorescent overhead light at night, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Teléfono sobre mesa de noche con pantalla encendida de madrugada",
         "Cinematic hyperrealistic photo of phone on a nightstand with glowing screen at 3am, dark bedroom, worried light, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Ventana de habitación con lluvia y reflejo de luces de coche",
         "Cinematic hyperrealistic photo of dark bedroom window with rain and blurred car headlights reflecting on the glass at night, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
    "press": [
        ("Pantallas de redacción periodística encendidas de noche",
         "Cinematic hyperrealistic photo of glowing newsroom screens at night with blurred headlines on monitors, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Pila de periódicos del día con titulares en portada borrosos",
         "Cinematic hyperrealistic photo of stack of same-day newspapers with blurred front-page headlines on a wet sidewalk, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Camarógrafos de televisión frente a edificio oficial",
         "Cinematic hyperrealistic photo of multiple television camera crews set up in front of an official government building at dusk (cameras visible, no faces), full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Estudio de televisión con pantalla de breaking news encendida",
         "Cinematic hyperrealistic photo of empty television news studio with breaking news chyron glowing on a large screen, no anchor visible, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
        ("Teléfonos móviles con notificaciones de alerta en pantalla",
         "Cinematic hyperrealistic photo of multiple smartphones lying on a table all showing notification alerts simultaneously, blurred screen text, full color vivid, 16:9, cinematic lighting, no text, no letters, no faces visible"),
    ],
}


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
    print(f"  Canal: Última Hora (investigación/noticia)")
    print(f"{'═'*62}")

    # PASO 4b va ANTES del .srt: así la intro ya está dentro de los tiempos y no se desfasa nada
    import opciones_video
    if opciones_video.puesta(carpeta, "intro") and not (carpeta / f"_{nombre}_sin_intro.mp3").exists():
        print(f"⛔ Falta la intro del arco 8 (PASO 4b): generar_intro_clip.py, renombrar el _final.mp3 a {nombre}.mp3 "
              f"dejando el original como _{nombre}_sin_intro.mp3, y volver a sacar el .srt")
        sys.exit(1)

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
        _prev_end  = _segs_sorted[_i-1]["end_seconds"]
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

    # ── Dedup: variante N para la N-ésima aparición del trigger ─────────────
    trigger_count: dict = {}
    dedup_fixed = 0
    for seg in all_segments:
        ttype = seg.get("trigger_type", "").lower()
        variants = ULTIMAHORA_VARIANTS.get(ttype)
        if not variants:
            continue
        n = trigger_count.get(ttype, 0)
        trigger_count[ttype] = n + 1
        if n == 0:
            continue  # primera aparición: conservar prompt de Gemini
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
    all_segments = sanitize_no_faces(all_segments)

    VALID_TRIGGERS = {
        "raid", "arrest", "pursuit",
        "place", "house_interior", "crime_scene",
        "hidden_money", "document", "evidence",
        "coffin", "funeral", "mourning",
        "witness", "accused",
        "press", "interior", "night_operation"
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
            print(f"  ℹ Primer segmento movido de {old_start}s → 0s")
        all_segments = all_segments_sorted

    empty_segs = [s['segment_id'] for s in all_segments if not str(s.get('ia_prompt', '')).strip()]
    if empty_segs:
        print(f"\n  ⛔ ERROR FATAL: {len(empty_segs)} segmento(s) sin ia_prompt: {empty_segs}")
        print(f"  timeline.json NO fue escrito")
        sys.exit(1)

    # Cierre común (antes del desfase de la intro: todo sale en tiempos del .srt y se corre junto)
    from cerrar_timeline import cerrar
    all_segments = cerrar(carpeta, all_segments, arco=8)

    print(f"\n  ✓ timeline.json → {out_file}")
    print(f"  Total segmentos: {len(all_segments)}")

    sources = {}
    for s in all_segments:
        src = s.get('source', '?')
        sources[src] = sources.get(src, 0) + 1
    print(f"\n  Distribución de fuentes:")
    for src, count in sorted(sources.items(), key=lambda x: -x[1]):
        print(f"    🤖 {src:<20} {count:3d} segmentos ({count/len(all_segments)*100:.0f}%)")

    print(f"\n  ⚠ Revisar prompts vs audio antes de abrir la UI de aprobación.")

    print(f"  Puerto asignado: {_approval_port}")
    print(f"  Cuando estén limpios, lanzar:")
    print(f"  python3 harvester_timeline.py {sys.argv[1]} --canal riqueza --port {_approval_port}")


if __name__ == "__main__":
    main()
