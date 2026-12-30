#!/usr/bin/env python3
"""REGLAS DE RAÍZ de la línea de tiempo (cualquier arco que pase por cerrar_timeline.py):

1. PERSONAS = IMÁGENES REALES, NUNCA FLOW. Donde el audio nombra a una persona, el segmento no es Flow:
     - familiar, pareja, hijo, hermano, otra figura  → imagen_web (se busca en la web: «hijo de José Luis Rodríguez»)
     - el propio protagonista                         → su foto real de fotos_protagonista/ (sin repetir)
2. DOS FLOW SEGUIDOS NO VAN: el segundo pasa a foto real del protagonista.
3. NINGÚN PLANO PASA DE 8 s: lo que sobra de un plano largo (ficha, Atlas) se cubre con imagen real.

Quién es persona lo decide Claude con la suscripción (queda en 05-montaje/personas.json); si no responde, una regla de texto
(«hijo de …», «su esposa», «las hijas del cantante»).

Uso:  python3 personas_reales.py <carpeta>      (idempotente: lo ya convertido no se toca)
      from personas_reales import aplicar; aplicar(carpeta)
"""
import json, pathlib, random, re, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

ORIGEN = "personas_reales"
BASE_ID = 3600
MAX_PLANO = 8.0          # un plano animado no pasa de esto
MIN_COLA = 3.0           # lo que sobra se cubre solo si dura al menos esto
HUECO_JUNTOS = 3.0       # dos Flow separados por menos de esto cuentan como seguidos (los huecos menores se cierran)
MAX_FOTOS_PROTA = 0.35   # de los Flow, como mucho esta parte pasa a foto del protagonista por solo nombrarlo
EXT = (".jpg", ".jpeg", ".png", ".webp")

RELACION = (r"esposa|esposo|mujer|marido|hij[oa]s?|hermano|hermana|hermanos|madre|padre|mam[aá]|pap[aá]|sobrin[oa]s?|nieto|nieta|"
            r"novia|novio|pareja|suegr[oa]|yerno|nuera|viuda|viudo|amante|abuel[oa]|primo|prima|t[ií]o|t[ií]a|cu[ñn]ad[oa]|exesposa|ex esposa|ex pareja")


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower().translate(str.maketrans("áéíóúñü", "aeiounu")))


def _alias(textos, nombre):
    """«El Puma», «La Reina»…: un apodo con artículo que se repite en el guion."""
    from collections import Counter
    c = Counter(m.group(0) for t in textos for m in re.finditer(r"\b(?:El|La)\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}\b", t))
    pila = {p.lower() for p in nombre.split()}
    return [a for a, n in c.most_common(3) if n >= 3 and a.split()[-1].lower() not in pila]


def _srt(carpeta):
    from armar_relleno import _srt as lee
    return lee(carpeta)


def _con_claude(carpeta, srt, nombre, alias):
    pide = (f"Video sobre {nombre}" + (f" (apodo: {', '.join(alias)})" if alias else "") + ". En estas líneas (con su segundo) busca TODAS las veces que la "
            "narración nombra a una PERSONA: el protagonista, su esposa o pareja, sus hijos, hermanos, padres, sobrinos u otras personas con nombre. "
            "Para cada una da el tipo: \"protagonista\", \"familiar\" (cualquier pariente o pareja suya) u \"otra\" (otra persona concreta).\n"
            "Y en `busqueda` el texto que se escribiría en Google Imágenes para hallar su foto REAL: de un familiar, «relación de Nombre completo del "
            f"protagonista» ({nombre}), por ejemplo «hijo de {nombre}», «esposa de {nombre}», o su nombre propio si lo dice («Lila Morillo»); "
            "de otra persona, su nombre completo. Nunca lugares, medios, fechas ni cosas.\n"
            'Responde SOLO un JSON: [{"segundo": 12, "tipo": "familiar", "que": "hijo", "busqueda": "hijo de ' + nombre + '"}]\n\n'
            + "\n".join(f"[{int(x)}] {t}" for x, _, t in srt))
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                        "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=420)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m:
        raise RuntimeError((r.stdout or r.stderr)[:150])
    return [dict(segundo=float(x["segundo"]), tipo=x.get("tipo", "otra"), que=x.get("que", ""), busqueda=x.get("busqueda") or x.get("que", ""))
            for x in json.loads(m.group(0)) if x.get("segundo") is not None and x.get("tipo") in ("protagonista", "familiar", "otra")]


def _con_reglas(srt, nombre, alias):
    """Sin Claude: relación + «de» + el protagonista, «su hijo / su esposa», «hijas del cantante»."""
    sujeto = "|".join(re.escape(_norm(p)) for p in nombre.split()[:-1] + [nombre] + alias if len(p) > 2) + "|cantante|actor|actriz|artista|famoso|famosa"
    out = []
    for x, _, t in srt:
        n = _norm(t)
        rel = re.search(rf"\b({RELACION})\b", n)
        if rel and (re.search(rf"\b({RELACION})\s+(?:de|del|de la)\s+(?:su\s+)?({sujeto})\b", n) or re.search(rf"\bsus?\s+(?:{RELACION})\b", n)):
            out.append(dict(segundo=x, tipo="familiar", que=rel.group(1), busqueda=f"{rel.group(1)} de {nombre}"))
        elif any(re.search(rf"\b{re.escape(_norm(a))}\b", n) for a in [nombre] + alias) or any(
                re.search(rf"\b{re.escape(_norm(p))}\b", n) for p in nombre.split()[:-1] if len(p) > 3):
            out.append(dict(segundo=x, tipo="protagonista", que=nombre, busqueda=nombre))
    return out


def personas(carpeta, nombre, alias):
    cache = carpeta / "05-montaje" / "personas.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    srt = _srt(carpeta)
    try:
        lista = _con_claude(carpeta, srt, nombre, alias)
    except Exception as e:
        print(f"  ⚠ personas: Claude no respondió ({str(e)[:90]}); va la regla de texto")
        lista = _con_reglas(srt, nombre, alias)
    cache.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    return lista


def _fotos(carpeta):
    d = carpeta / "fotos_protagonista"
    fs = sorted(p for p in d.iterdir() if p.suffix.lower() in EXT) if d.is_dir() else []
    buenas = carpeta / "fotos_buenas.json"
    if buenas.exists() and fs:
        try:
            ok = set(json.loads(buenas.read_text(encoding="utf-8")))
            fs = [p for p in fs if p.name in ok or str(p.relative_to(carpeta)) in ok] or fs
        except Exception:
            pass
    random.Random(carpeta.name).shuffle(fs)
    return fs


def aplicar(carpeta, colas=True):
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8"))
    segs = sorted(tl["visual_timeline"], key=lambda s: s["start_seconds"])
    from generar_clips_remotion import _nombre_personaje
    nombre = _nombre_personaje(carpeta)
    alias = _alias([s.get("covers_text", "") for s in segs], nombre)
    lista = personas(carpeta, nombre, alias)
    lista += [m for m in _con_reglas(_srt(carpeta), nombre, alias) if m["tipo"] == "familiar"       # la regla de texto completa lo que Claude no marcó
              and not any(x["tipo"] == "familiar" and abs(x["segundo"] - m["segundo"]) < 1.5 for x in lista)]
    for m in lista:     # un familiar se busca SIEMPRE junto al protagonista: «Liliana» sola daría cualquier Liliana
        if m["tipo"] == "familiar" and _norm(nombre) not in _norm(m["busqueda"]):
            rel = re.match(rf"\s*({RELACION})\b", _norm(m.get("que", "")))
            m["busqueda"] = f"{m['busqueda']} {rel.group(1)} de {nombre}" if rel and rel.group(1) not in _norm(m["busqueda"]) else f"{m['busqueda']} {nombre}"
        if m["tipo"] == "familiar" and alias and _norm(alias[0]) not in _norm(m["busqueda"]):
            m["busqueda"] += f" {alias[0]}"      # el apodo famoso evita otro «José Luis Rodríguez» (hallaba marchas por la memoria)
    lista.sort(key=lambda m: m["segundo"])
    fotos = _fotos(carpeta)
    usadas = {s["imagen"] for s in segs if s.get("origen") == ORIGEN and s.get("imagen")}
    nuevo_id = [max([BASE_ID] + [s["segment_id"] + 1 for s in segs if s.get("origen") == ORIGEN])]
    cuenta = dict(familiar=0, protagonista=0, seguidos=0, colas=0)

    def foto_libre():
        for f in fotos:
            rel = str(f.relative_to(carpeta))
            if rel not in usadas:
                usadas.add(rel)
                return rel
        return None

    def a_foto(s, motivo):
        rel = foto_libre()
        if not rel:
            return False
        s.update(type="imagen_real_x", source="manual", origen=ORIGEN, imagen=rel, ia_prompt=f"foto del protagonista: {nombre}",
                 scene_description_es=f"[Imagen real] {motivo}")
        for k in ("busqueda", "mencion", "clip_path", "atlas_id", "atlas_style", "plano_tipo", "ficha", "relleno", "plano_antes"):
            s.pop(k, None)
        s["segment_id"] = nuevo_id[0]; nuevo_id[0] += 1
        return True

    def a_web(s, m):
        q = m["busqueda"]
        s.update(type="imagen_web", source="brave", origen=ORIGEN, mencion=m.get("que") or q, busqueda=q, ia_prompt=q,
                 scene_description_es=f"[Imagen web] {q}")
        for k in ("clip_path", "atlas_id", "atlas_style", "plano_tipo", "ficha", "relleno", "plano_antes", "imagen"):
            s.pop(k, None)
        s["segment_id"] = nuevo_id[0]; nuevo_id[0] += 1

    es_flow = lambda s: s.get("source") == "flow"
    flows = [s for s in segs if es_flow(s)]

    # 1) personas nombradas en un Flow → imagen real
    for s in flows:
        dentro = [m for m in lista if s["start_seconds"] - 0.5 <= m["segundo"] < s["end_seconds"]]
        fam = next((m for m in dentro if m["tipo"] in ("familiar", "otra")), None)
        if fam:
            a_web(s, fam); cuenta["familiar"] += 1
    topes = int(MAX_FOTOS_PROTA * max(len(flows), 1))
    previo = None
    for s in segs:
        if es_flow(s) and any(m["tipo"] == "protagonista" and s["start_seconds"] - 0.5 <= m["segundo"] < s["end_seconds"] for m in lista):
            if cuenta["protagonista"] < topes and not (previo and previo.get("type") == "imagen_real_x") and a_foto(s, f"se nombra a {nombre}"):
                cuenta["protagonista"] += 1
        previo = s

    # 2) dos Flow seguidos no van
    segs.sort(key=lambda s: s["start_seconds"])
    for i in range(1, len(segs)):
        a, b = segs[i - 1], segs[i]
        if es_flow(a) and es_flow(b) and b["start_seconds"] - a["end_seconds"] < HUECO_JUNTOS:
            if a_foto(b, "no van dos Flow seguidos"):
                cuenta["seguidos"] += 1

    # 3) ningún plano pasa de MAX_PLANO: lo que sobra se cubre con imagen real
    extra = []
    for s in segs:
        d = s["end_seconds"] - s["start_seconds"]
        if s.get("type") == "plano_animado" and d > MAX_PLANO + 0.01 and not colas:
            s["end_seconds"] = round(s["start_seconds"] + MAX_PLANO, 2); s["duration"] = MAX_PLANO      # timeline nuevo: lo que sobra queda hueco para un clip de YT
            continue
        if s.get("type") == "plano_animado" and d > MAX_PLANO + 0.01:
            cabeza = round(min(MAX_PLANO, d - MIN_COLA), 2)
            if d - cabeza < MIN_COLA - 0.01:
                continue
            cola = dict(start_seconds=round(s["start_seconds"] + cabeza, 2), end_seconds=s["end_seconds"], duration=round(d - cabeza, 2),
                        covers_text=s.get("covers_text", ""))
            if a_foto(cola, f"cubre lo que sobraba del plano largo ({round(d, 1)} s)"):
                s["end_seconds"] = cola["start_seconds"]; s["duration"] = cabeza
                extra.append(cola); cuenta["colas"] += 1
    segs = sorted(segs + extra, key=lambda s: s["start_seconds"])
    tl["visual_timeline"] = segs
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Personas reales: {cuenta['familiar']} familiares/otras por buscar en la web · {cuenta['protagonista']} fotos del protagonista · "
          f"{cuenta['seguidos']} Flow seguidos corregidos · {cuenta['colas']} planos largos recortados")
    return cuenta


if __name__ == "__main__":
    aplicar(sys.argv[1])
