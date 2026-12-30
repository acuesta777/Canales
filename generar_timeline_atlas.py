#!/usr/bin/env python3
"""
Genera timeline.json desde un SRT usando estilos Remotion Atlas SEN6.

Uso:
  python3 generar_timeline_atlas.py <nicho>/<personaje>/

Ejemplo:
  python3 generar_timeline_atlas.py riqueza/omar_vizquel/
"""

import json
import re
import sys
from pathlib import Path

BASE_DIR = Path("/Users/anyelocuesta/Downloads/Canales")

def _resolve(arg):
    d = BASE_DIR / arg.rstrip("/")  # acepta ruta relativa o absoluta
    srt = d / f"{d.name}.srt"
    out = d / "05-montaje" / "timeline.json"
    if not srt.exists():
        sys.exit(f"ERROR: SRT no encontrado: {srt}")
    out.parent.mkdir(parents=True, exist_ok=True)
    return str(srt), str(out), d.name

if len(sys.argv) < 2:
    print(__doc__); sys.exit(1)

SRT_PATH, OUT_PATH, _PERSONAJE = _resolve(sys.argv[1])

# ---------------------------------------------------------------------------
# TABLA DE TRIGGERS — mapeo de patrones a estilos Remotion
# ---------------------------------------------------------------------------
# Reglas GENÉRICAS: sin nombres, ciudades ni frases de ningún guion en particular.
# Gana la primera que coincide, así que van de más específica a más general.
LUGAR = r"(?-i:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?: [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)?)"
# "2,877 hits", "4 mansiones": número (no año ni dinero) + cosa
ITEM = r"\b(?!(?:19|20)\d\d\b)\d[\d.,]*\s+(?:(?!(?:de|del|y|a|en|al|millón|millones|mil|por)\b)[A-Za-záéíóúñÁÉÍÓÚ]|millones de (?!d[óo]lares|pesos|euros))"

TRIGGER_TABLE = [
    ("Tipografía Cinética", "#10", "quote", "Preguntas al espectador / citas",
        [r"¿[^?]{8,90}\?", r'["“][^"”]{20,}["”]']),
    ("Diario Antiguo", "#26", "noticia", "Noticias / medios",
        [r"(según|de acuerdo con).{1,40}(periódico|diario|revista|medio|portal|prensa|(?-i:The [A-Z]|ESPN|CNN))",
         r"(publicó|reportó|reveló|informó).{1,50}(periódico|diario|revista|medio|portal|prensa)",
         r"nota de prensa|comunicado oficial|los titulares|las portadas"]),
    ("Mapa de Transporte", "#07", "traslado", "Movimiento entre dos lugares",
        [r"(mudó|viajó|trasladó|emigró|se fue|llegó|regresó|volvió|dejó|salió|pasó)"]),
    ("Mapa Topográfico", "#08", "topografico", "Cima / el mejor",
        [r"(el|la) (mejor|más grande).{0,40}(de la historia|del mundo|de todos los tiempos|en su)",
         r"(llegó|alcanzó|tocó).{0,20}(la cima|la gloria|la cumbre)|número uno del mundo"]),
    ("Cuaderno con Birome", "#15", "lista", "Listas de logros / posesiones",
        [r"(?:" + ITEM + r"[^\d]{0,80}){3}"]),
    ("Clase en Pizarrón", "#13", "pizarron", "Reglas / umbrales",
        [r"(necesita|requiere|exige|regla|ley|fórmula|mínimo).{0,60}(\d+\s*%|por ciento|votos)",
         r"(\d+\s*%|por ciento).{0,60}(necesari|requerid|mínimo|para ser)"]),
    ("Plano Técnico", "#14", "propiedad", "Inmuebles",
        [r"\b(mansión|residencia|propiedad|casa|apartamento|finca|hacienda|penthouse)\b.{0,70}\ben " + LUGAR,
         r"\d+\s*(habitaciones|hectáreas|metros cuadrados)"]),
    ("Gráfico Editorial", "#09", "stat", "Dinero / porcentajes",
        [r"\$\s?\d", r"\d[\d.,]*\s*(millones|millón|%|por ciento)", r"fortuna (estimada|de)|patrimonio (neto|de)"]),
    ("Brillo Tech", "#03", "brillo_tech", "Contratos / fichajes",
        [r"firmó.{0,40}(contrato|extensión|acuerdo)", r"\b(fichaje|traspaso|transferencia)\b"]),
    ("Pared de Post-its", "#22", "postits", "Varias conexiones de un caso",
        [r"(?:(?:investigaciones?|demandas?|documentos|declaraciones|testimonios|denuncias?)\b.{0,70}){3}",
         r"acuerdo confidencial|una red de"]),
    ("Cine Negro / Noir", "#35", "noir", "Acusaciones / justicia",
        [r"acusaci|acusad|denunci|demanda|arrest|detenid|\bjuicio\b|judicial|escándalo|violencia|cárcel|\bpreso\b|fraude"]),
    ("Campo de Flujo", "#11", "flujo", "Sistemas / canteras",
        [r"factoría|semillero|\bcantera\b|\bacademias?\b|generaciones de|industria de"]),
    ("Diario Antiguo", "#26", "vintage", "Origen / época",
        [r"\b(19|20)\d\d\b", r"\b(nació|creció)\b|su infancia|de niño|en el barrio"]),
]

def extract_lugares(text):
    """(origen, destino) a partir de 'de/desde/dejó X' y 'a/hacia X'."""
    o = re.search(r"\b(?:[Dd]esde|[Dd]ejó|[Ss]alió de|[Dd]e)\s+(" + LUGAR.replace("(?-i:", "(?:") + ")", text)
    d = re.search(r"\b(?:a|hacia)\s+(" + LUGAR.replace("(?-i:", "(?:") + ")", text)
    return (o.group(1) if o else None), (d.group(1) if d else None)

# Planos de relleno cuando el texto no dispara nada: foto del personaje o frase, rotando estilo
RELLENOS = [
    ("Pared de Post-its", "#22", "foto"),
    ("Tipografía Cinética", "#10", "frase"),
    ("Página de Manga", "#23", "foto"),
    ("Acuarela", "#16", "frase"),
    ("Diorama de Papel", "#21", "foto"),
    ("Tinta Sumi-e", "#18", "frase"),
]

# ---------------------------------------------------------------------------
# Parser SRT
# ---------------------------------------------------------------------------
def parse_srt(path):
    text = Path(path).read_text(encoding="utf-8")
    blocks = re.split(r"\n\n+", text.strip())
    entries = []
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        # Buscar línea de tiempo
        time_line = None
        for i, l in enumerate(lines):
            m = re.match(r"(\d+:\d+:\d+[,\.]\d+)\s*-->\s*(\d+:\d+:\d+[,\.]\d+)", l)
            if m:
                time_line = m
                content = " ".join(lines[i+1:]).strip()
                break
        if not time_line:
            continue
        def to_sec(t):
            t = t.replace(",", ".")
            h, mi, s = t.split(":")
            return int(h)*3600 + int(mi)*60 + float(s)
        entries.append({
            "start": to_sec(time_line.group(1)),
            "end": to_sec(time_line.group(2)),
            "text": content
        })
    import tiempos_palabras
    return tiempos_palabras.aplicar(entries, path)

# ---------------------------------------------------------------------------
# Detectar trigger en un texto
# ---------------------------------------------------------------------------
def detect_trigger(text):
    """Retorna (style_name, atlas_id, plano_tipo, desc, patron_disparado) o (None,None,None,None,None)."""
    t = text
    for style_name, atlas_id, plano_tipo, desc, patterns in TRIGGER_TABLE:
        for pat in patterns:
            if re.search(pat, t, re.IGNORECASE):
                if plano_tipo == "traslado" and not all(extract_lugares(t)):
                    continue  # sin dos lugares no hay ruta que dibujar
                return style_name, atlas_id, plano_tipo, desc, pat
    return None, None, None, None, None


def validate_timeline(segments):
    """Imprime reporte de validación: qué disparó cada segmento, inconsistencias, consecutivos."""
    print("\n" + "="*70)
    print("VALIDACIÓN DEL TIMELINE")
    print("="*70)

    errors = []
    warnings = []
    prev_atlas = None
    styles_count = {}

    for s in segments:
        sid = s.get("segment_id", "?")
        stype = s.get("type")
        covers = s.get("covers_text", "")
        atlas_id = s.get("atlas_id", "")

        if stype != "plano_animado":
            prev_atlas = None
            continue

        styles_count[atlas_id] = styles_count.get(atlas_id, 0) + 1

        # Verificar que el trigger real coincide con el atlas_id asignado
        _, real_id, _, _, pat = detect_trigger(covers)
        if real_id and real_id != atlas_id:
            errors.append(f"  ERR seg{sid:03d}: asignado={atlas_id} pero covers dispara={real_id}  patron={pat!r}")
        elif not real_id and atlas_id != "#10":
            warnings.append(f"  WARN seg{sid:03d}: {atlas_id} sin trigger match (¿asignado manualmente?)")

        # Anti-repetición
        if prev_atlas and prev_atlas == atlas_id:
            errors.append(f"  ERR seg{sid:03d}: consecutivo {atlas_id} == seg anterior")

        prev_atlas = atlas_id

    print(f"\nEstilos usados:")
    for aid, cnt in sorted(styles_count.items(), key=lambda x: -x[1]):
        mark = " <-- necesita BG (AI33)" if aid in {"#07","#08","#35"} else ""
        print(f"  {aid:4s}  {cnt:3d} segs{mark}")

    if errors:
        print(f"\n ERRORES ({len(errors)}):")
        for e in errors: print(e)
    else:
        print("\n OK — sin errores de asignacion ni consecutivos")

    if warnings:
        print(f"\n ADVERTENCIAS ({len(warnings)}):")
        for w in warnings: print(w)

    print("="*70 + "\n")

# ---------------------------------------------------------------------------
# Construir texto cubierto en un rango de tiempo
# ---------------------------------------------------------------------------
def palabras(entries):
    """(inicio, fin, palabra): tiempo real de Whisper (ver tiempos_palabras.py) o, si no hay, estimado dentro del subtítulo."""
    out = []
    for e in entries:
        ws = e["text"].split()
        if len(e.get("tiempos", ())) == len(ws):
            out.extend((a, b, w) for (a, b), w in zip(e["tiempos"], ws))
            continue
        total = sum(len(w) + 1 for w in ws) or 1
        t, dur = e["start"], e["end"] - e["start"]
        for w in ws:
            d = dur * (len(w) + 1) / total
            out.append((t, t + d, w))
            t += d
    return out


def inicio_de_frase(todas, desde, hasta, atlas_id):
    """Comienzo de la última frase desde la cual el texto sigue activando el mismo estilo."""
    previas = [w for a, b, w in todas if a < desde - 0.05]
    abre = not previas or previas[-1].rstrip('"”').endswith((".", "?", "!", "…"))
    mejor = desde
    for a, b, w in todas:
        if not (desde - 0.05 <= a < hasta - 0.05):
            continue
        if abre:
            resto = " ".join(x for i, f, x in todas if a - 0.05 <= i < hasta - 0.05)
            if detect_trigger(resto)[1] == atlas_id:
                mejor = a
        abre = w.rstrip('"”').endswith((".", "?", "!", "…"))
    return mejor


def get_covered_text(entries, t_start, t_end):
    return " ".join(w for a, b, w in palabras(entries) if t_start - 0.05 <= a < t_end - 0.05)

# ---------------------------------------------------------------------------
# Generar IA prompt para plano animado
# ---------------------------------------------------------------------------
def gen_prompt(plano_tipo, style_name, atlas_id, covers_text, extra=None):
    t = covers_text[:200]
    prompts = {
        "quote":       f"Tipografía cinética pura. Texto: '{t[:80]}'. Letras grandes sobre negro, animación de entrada por letra, sin imágenes de fondo.",
        "traslado":    f"Mapa de transporte animado mostrando ruta entre {extra.get('origen','origen')} y {extra.get('destino','destino')}. Línea punteada que viaja sobre el mapa.",
        "topografico": f"Mapa topográfico con curva de ascenso. '{t[:60]}'. Línea sube hacia la cima.",
        "stat":        f"Gráfico editorial con la cifra '{extra.get('stat','stat')}' animada desde 0 hasta el valor. Estilo Bloomberg, negro con acento dorado.",
        "pizarron":    f"Pizarrón negro con escritura manual de la fórmula '{t[:80]}'. Tiza blanca sobre verde oscuro.",
        "propiedad":   f"Plano técnico arquitectónico de propiedad en {extra.get('location','location')}. Líneas planas azules, croquis minimalista.",
        "lista":       f"Cuaderno de birome con lista escrita a mano. Items: {t[:100]}. Papel con rayas, tinta azul.",
        "postits":     f"Pared de post-its con múltiples notas. '{t[:60]}'. Post-its de colores organizados en conexiones.",
        "noir":        f"Cine negro años 40. Escena oscura, luz de neón, tipografía de expediente judicial. '{t[:60]}'.",
        "vintage":     f"Diario antiguo estilo litografía. Papel sepia envejecido, texto manuscrito. '{t[:80]}'.",
        "flujo":       f"Campo de flujo con partículas en movimiento. Red de conexiones entre nodos. '{t[:60]}'.",
        "brillo_tech": f"Interfaz tecnológica brillante. Pantalla de transferencia digital con cifra '{extra.get('stat','stat')}' animada.",
    }
    return prompts.get(plano_tipo, f"Plano animado estilo {style_name} ({atlas_id}). Contenido: {t[:80]}")

# ---------------------------------------------------------------------------
# Extraer datos específicos del texto para campos extra
# ---------------------------------------------------------------------------
def extract_extra(plano_tipo, text):
    t = text.lower()
    extra = {}
    if plano_tipo == "traslado":
        extra["origen"], extra["destino"] = extract_lugares(text)
    elif plano_tipo in ("stat", "brillo_tech"):
        m = re.search(r"(\d+[\.,]?\d*)\s*(millones?|%)", t)
        if m:
            extra["stat"] = m.group(0)
        m2 = re.search(r"\$?\s*(\d+[\.,]?\d*)", t)
        if m2:
            extra["stat"] = extra.get("stat", m2.group(0))
    elif plano_tipo == "propiedad":
        m = re.search(r"\ben (" + LUGAR.replace("(?-i:", "(?:") + ")", text)
        extra["location"] = m.group(1) if m else "propiedad"
    return extra

# ---------------------------------------------------------------------------
# MAIN: generar timeline
# ---------------------------------------------------------------------------
def main():
    entries = parse_srt(SRT_PATH)
    if not entries:
        print("ERROR: no entries parsed from SRT")
        return

    total_duration = entries[-1]["end"]
    print(f"Video duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")
    print(f"SRT entries: {len(entries)}")

    # Construir ventanas de tiempo para detectar segmentos animables
    # Estrategia: ventana deslizante de 5s, detectar triggers
    # Luego consolidar en segmentos de 3-8s para plano_animado
    # con flow entre medio

    # Paso 1: marcar timestamps con trigger
    WINDOW = 10.0  # segundos de texto a evaluar
    MIN_PLANO = 5.0
    MAX_PLANO = 10.0   # un plano animado nunca pasa de 10s
    FLOW = 8.0         # tramos flow de 8s (5-8s para cuadrar con el siguiente plano)
    TOLERANCIA = 6.0   # una zona que arrancó hace <=6s todavía se puede usar
    TARGET_PLANOS_PER_MIN = 4
    last_was_plano = False  # forzar flow después de cada plano_animado

    # Generar "eventos" = momentos donde hay trigger
    events = []
    t = 0.0
    step = 2.0  # evaluar cada 2 segundos
    while t < total_duration:
        window_text = get_covered_text(entries, t, t + WINDOW)
        if window_text:
            style_name, atlas_id, plano_tipo, desc, _pat = detect_trigger(window_text)
            if plano_tipo:
                events.append({
                    "t": t,
                    "style": style_name,
                    "atlas_id": atlas_id,
                    "plano_tipo": plano_tipo,
                    "text": window_text
                })
        t += step

    print(f"Events detected: {len(events)}")

    # Paso 2: convertir eventos en segmentos, respetando densidad
    # Queremos ~6 planos/min con duración 3-8s
    segments = []
    seg_id = 1
    cur_time = 0.0

    # Crear lista de "zonas animadas" usando los eventos
    # Consolidar eventos cercanos en un solo plano
    MIN_GAP = 3.0  # mínimo gap entre planos consecutivos del mismo tipo

    # Agrupar eventos en "bloques animables"
    animable_zones = []
    if events:
        zone_start = events[0]["t"]
        zone_data = events[0]
        for i in range(1, len(events)):
            if events[i]["t"] - events[i-1]["t"] < MIN_GAP and events[i]["plano_tipo"] == zone_data["plano_tipo"]:
                # extender zona
                pass
            else:
                zone_end = min(zone_start + MAX_PLANO, total_duration)
                animable_zones.append({**zone_data, "start": zone_start, "end": zone_end})
                zone_start = events[i]["t"]
                zone_data = events[i]
        zone_end = min(zone_start + MAX_PLANO, total_duration)
        animable_zones.append({**zone_data, "start": zone_start, "end": zone_end})

    print(f"Animable zones: {len(animable_zones)}")

    # Paso 3: construir el timeline intercalando plano_animado y flow
    # asegurándonos de tener 6 por minuto
    # Estrategia: por cada minuto, tomar hasta 6 zonas; rellenar con flow

    cur_time = 0.0
    zone_idx = 0
    last_was_plano = False
    final_segments = []

    todas = palabras(entries)

    def cortes(desde, minimo, maximo):
        """Puntos de corte en el rango, por niveles: fin de frase, coma, cualquier palabra."""
        rango = [(b, w.rstrip('"”')) for a, b, w in todas if desde + minimo <= b <= desde + maximo]
        return [[b for b, w in rango if w.endswith((".", "?", "!", "…"))],
                [b for b, w in rango if w.endswith((",", ";", ":"))],
                [b for b, w in rango]]

    def add_flow(dur):
        txt = get_covered_text(entries, cur_time, cur_time + dur)
        final_segments.append({
            "segment_id": 0, "type": "flow",
            "start_seconds": round(cur_time, 1), "end_seconds": round(cur_time + dur, 1),
            "covers_text": txt[:200],
            "ia_prompt": f"Escena visual cinematográfica. {txt[:100]}. Calidad fotográfica, colores cálidos.",
            "scene_description_es": txt[:150], "duration": round(dur, 2)})

    previo = None
    objetivo = 0.0      # segundo en que toca el próximo plano
    relleno_i = 0

    def fin_de_plano(desde):
        niveles = cortes(desde, 5.0, 8.0)
        return next((n[-1] for n in niveles if n), min(desde + 7.0, total_duration))

    while cur_time < total_duration - 0.5:
        falta = objetivo - cur_time
        if falta > 0.5:                      # flow hasta el próximo plano (tramos de 8s como máximo)
            partes = int(falta // FLOW) + (1 if falta % FLOW > 0.05 else 0)
            tramo = falta / partes
            for _ in range(partes):
                d = min(tramo, total_duration - cur_time)
                if d < 0.5:
                    break
                add_flow(d)
                cur_time += d
            continue

        plano_end = fin_de_plano(cur_time)
        covers = get_covered_text(entries, cur_time, plano_end)
        estilo, aid, tipo, _, _ = detect_trigger(covers)
        if tipo is None:                     # quizá el dato aparece un poco más adelante
            estilo2, aid2, tipo2, _, _ = detect_trigger(get_covered_text(entries, cur_time, cur_time + MAX_PLANO))
            if tipo2 and aid2 != previo:
                estilo, aid, tipo = estilo2, aid2, tipo2
                plano_end = min(cur_time + MAX_PLANO, total_duration)
                plano_end = next((f for n in cortes(cur_time, 5.0, MAX_PLANO) for f in n
                                  if detect_trigger(get_covered_text(entries, cur_time, f))[1] == aid), plano_end)
                covers = get_covered_text(entries, cur_time, plano_end)
        relleno = tipo is None or aid == previo
        if relleno:                          # nada que animar: foto o frase, variando
            while RELLENOS[relleno_i % len(RELLENOS)][1] == previo:
                relleno_i += 1
            estilo, aid, tipo = RELLENOS[relleno_i % len(RELLENOS)]
            relleno_i += 1
        if not relleno:                      # el plano empieza en la frase que lo activa
            inicio = inicio_de_frase(todas, cur_time, plano_end, aid)
            if inicio - cur_time >= 3.0:
                add_flow(inicio - cur_time)
                cur_time = objetivo = inicio
                candidatos = [f for n in cortes(cur_time, 5.0, MAX_PLANO) for f in n]
                plano_end = next((f for f in candidatos if detect_trigger(
                    get_covered_text(entries, cur_time, f))[1] == aid), min(cur_time + MAX_PLANO, total_duration))
                covers = get_covered_text(entries, cur_time, plano_end)
        extra = {} if relleno else extract_extra(tipo, covers)
        seg = {
            "segment_id": 0,
            "type": "plano_animado",
            "start_seconds": round(cur_time, 1),
            "end_seconds": round(plano_end, 1),
            "covers_text": covers,
            "plano_tipo": tipo,
            "atlas_style": estilo,
            "atlas_id": aid,
            "relleno": relleno,
            "ia_prompt": gen_prompt(tipo, estilo, aid, covers, extra),
            "scene_description_es": f"[{estilo} {aid}] {covers[:100]}",
            "duration": round(plano_end - cur_time, 2)
        }
        if tipo == "traslado":
            seg["traslado_origen"] = extra.get("origen", "")
            seg["traslado_destino"] = extra.get("destino", "")
        elif tipo in ("stat", "brillo_tech"):
            seg["stat_display"] = extra.get("stat", "")
        elif tipo == "propiedad":
            seg["propiedad_location"] = extra.get("location", "")
        final_segments.append(seg)
        previo = aid
        cur_time = plano_end
        # 4 por minuto = uno cada 15s, dejando siempre un flow de al menos 4s
        objetivo = max(objetivo + 60.0 / TARGET_PLANOS_PER_MIN, cur_time + 4.0)

    # Renumerar
    for i, s in enumerate(final_segments):
        s["segment_id"] = i + 1

    # Stats finales
    plano_count = sum(1 for s in final_segments if s["type"] == "plano_animado")
    flow_count = sum(1 for s in final_segments if s["type"] == "flow")
    total_min = total_duration / 60
    planos_per_min = plano_count / total_min

    print(f"\n=== TIMELINE STATS ===")
    print(f"Total segments: {len(final_segments)}")
    print(f"Plano animado:  {plano_count} ({planos_per_min:.1f}/min)")
    print(f"Flow:           {flow_count}")
    print(f"Video duration: {total_duration:.1f}s ({total_min:.1f} min)")

    # Distribución por estilo
    from collections import Counter
    estilos = Counter(s.get("atlas_style","flow") for s in final_segments if s["type"]=="plano_animado")
    print("\nDistribución por estilo:")
    for estilo, cnt in estilos.most_common():
        print(f"  {estilo}: {cnt}")

    # Conservar lo redactado a mano (titulares, etc.) si el segmento dice lo mismo
    if Path(OUT_PATH).exists():
        previos = {s["covers_text"]: s for s in json.loads(Path(OUT_PATH).read_text())["visual_timeline"]}
    else:
        previos = {}

    # Escribir JSON
    output = {
        "personaje": _PERSONAJE,
        "nicho": Path(OUT_PATH).parents[2].name,
        "arco": 1,
        "total_duration_seconds": round(total_duration, 1),
        "trigger_table_version": "1.0",
        "estilos_usados": list(estilos.keys()),
        "visual_timeline": final_segments
    }

    # Post-proceso: no dos planos animados consecutivos del mismo atlas_id
    # En vez de convertir a flow, rota al siguiente estilo neutro disponible
    FALLBACK_STYLES = [
        ("Tipografía Cinética", "#10", "quote"),
        ("Cuaderno con Birome", "#15", "lista"),
        ("Clase en Pizarrón",   "#13", "pizarron"),
        ("Gráfico Editorial",   "#09", "stat"),
        ("Brillo Tech",         "#03", "brillo_tech"),
        ("Pared de Post-its",   "#22", "postits"),
        ("Campo de Flujo",      "#11", "flujo"),
        ("Diario Antiguo",      "#26", "noticia"),
    ]
    # Estilos que requieren imagen de fondo AI33 — no usar como fallback aleatorio
    STYLES_NEED_BG = {"#07", "#08", "#35"}

    vt = output["visual_timeline"]
    cleaned = []
    prev_atlas = None
    rotated = 0
    fallback_idx = 0
    for seg in vt:
        if seg.get("type") == "plano_animado":
            aid = seg.get("atlas_id")
            if aid and aid == prev_atlas:
                # Buscar el siguiente fallback que no sea igual al actual ni requiera BG
                seg = dict(seg)
                for _ in range(len(FALLBACK_STYLES)):
                    fb_style, fb_id, fb_tipo = FALLBACK_STYLES[fallback_idx % len(FALLBACK_STYLES)]
                    fallback_idx += 1
                    if fb_id != aid and fb_id not in STYLES_NEED_BG:
                        seg["atlas_style"] = fb_style
                        seg["atlas_id"] = fb_id
                        seg["plano_tipo"] = fb_tipo
                        seg["scene_description_es"] = f"[{fb_style} {fb_id}] {seg.get('covers_text','')[:80]}"
                        break
                rotated += 1
                prev_atlas = seg["atlas_id"]
            else:
                prev_atlas = aid
        else:
            prev_atlas = None
        cleaned.append(seg)
    output["visual_timeline"] = cleaned
    if rotated:
        print(f"  ⚡ Post-proceso: {rotated} consecutivos del mismo estilo → rotados a estilo alternativo")

    for s_ in output["visual_timeline"]:
        for k in ("periodico", "plano", "cuaderno", "postits", "cinetica", "manga", "acuarela", "diorama", "topografico", "sumie"):
            if k in previos.get(s_["covers_text"], {}):
                s_[k] = previos[s_["covers_text"]][k]

    Path(OUT_PATH).write_text(json.dumps(output, ensure_ascii=False, indent=2))
    print(f"\n✅ Timeline escrito en: {OUT_PATH}")

    # Validación automática
    validate_timeline(output["visual_timeline"])

    # Preview primeros 20 segmentos
    print("\n=== PREVIEW PRIMEROS 20 SEGMENTOS ===")
    for s in output["visual_timeline"][:20]:
        tipo_label = f"[{s.get('atlas_style','flow')} {s.get('atlas_id','')}]" if s["type"]=="plano_animado" else "[FLOW]"
        print(f"  {s['segment_id']:03d} {s['start_seconds']:7.1f}s → {s['end_seconds']:7.1f}s  {s['type']:14s} {tipo_label} {s['covers_text'][:50]}")

if __name__ == "__main__":
    main()
