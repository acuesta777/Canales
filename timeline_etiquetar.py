#!/usr/bin/env python3
"""PASO 2 del timeline nuevo: ETIQUETAR cada tramo (lo hace una IA; NO toca los segundos).

Por cada tramo que cortó timeline_segmentar.py, la IA responde solo:
  que      : persona · lugar · fecha_cifra · cosa · hecho · idea          (lo MÁS importante que habría que mostrar)
  persona  : protagonista · familiar · otra        (solo si que = persona)
  busqueda : lo que se escribiría en Google Imágenes (persona, lugar o cosa)
  escena   : uno de los triggers de Flow del arco (funeral, accident, …) si el tramo describe esa escena específica; si no, ""
  prompt   : prompt de imagen en inglés (SOLO COSAS, nunca personas) cuando hay escena
Caché: 05-montaje/etiquetas_tramos.json (por texto del tramo), para no volver a preguntar lo ya etiquetado.
"""
import hashlib, json, pathlib, re, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
QUE = ("persona", "lugar", "fecha_cifra", "cosa", "hecho", "idea")
LOTE = 30


def _pregunta(nombre, alias, flow, lote):
    import momentos_planos
    from reglas_triggers import EXPLICA
    desc = "; ".join(f"{k} = {v[0]}" for k, v in momentos_planos.MOMENTOS.items())
    return (
        f"Video documental sobre {nombre}" + (f" (apodo: {', '.join(alias)})" if alias else "") + ". Abajo, tramos numerados del guion narrado.\n"
        "Para CADA tramo di qué es lo MÁS importante que habría que mostrar en pantalla:\n"
        "- persona: se nombra a una persona (el protagonista, su esposa, hijos, hermanos, otra persona con nombre)\n"
        "- lugar: una ciudad, país o sitio concreto es lo central\n"
        "- fecha_cifra: una fecha, edad, monto o cifra concreta es lo central\n"
        "- cosa: un objeto o documento que se puede mostrar (casa, auto, contrato, prueba, periódico…)\n"
        "- hecho: algo que pasó y que existiría en video de archivo (entrevista, boda, muerte, juicio, concierto…)\n"
        "- idea: reflexión, pregunta, opinión o transición sin nada concreto que mostrar\n"
        "Si hay varias, elige la más importante en este orden: persona, lugar, fecha_cifra, cosa, hecho, idea.\n"
        "Campos: n (el número), que, momento (ver abajo; vacío si no hay), persona (solo si que=persona: protagonista, familiar u otra), "
        f"busqueda (lo que escribirías en Google Imágenes para hallar la foto REAL; de un familiar usa «relación de {nombre}» o su nombre propio + {nombre}), "
        "REGLA DE busqueda: usa SOLO lo que ese tramo NOMBRA con sus palabras; nunca adelantes ni adivines algo que el texto no dice "
        "(si dice «una sigla de tres letras» NO pongas ADN; si es solo pregunta o transición, que=idea y busqueda vacía). "
        f"escena (SOLO si el tramo describe una de estas escenas específicas: {', '.join(f'{k} ({EXPLICA[k]})' if k in EXPLICA else k for k in flow)}; si no, \"\"), "
        "prompt (solo con escena: prompt en inglés que empieza con «Cinematic hyperrealistic photo of» y describe SOLO COSAS, lugares u objetos; "
        "NUNCA personas, siluetas, manos ni multitudes; termina con «cinematic lighting, no text, no letters, no faces visible, 16:9»).\n"
        f"MOMENTO (para elegir un plano animado; cada tramo tiene uno o ninguno): {desc}.\n"
        'Responde SOLO un JSON: [{"n": 1, "que": "persona", "momento": "", "persona": "familiar", "busqueda": "hijo de ' + nombre + '", "escena": "", "prompt": ""}]\n\n'
        + "\n".join(f"[{t['n']}] {t['texto']}" for t in lote))


def _claude(pide):
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                        "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=600)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m:
        raise RuntimeError((r.stdout or r.stderr)[:160])
    return json.loads(m.group(0))


def _limpio(x, flow):
    que = x.get("que") if x.get("que") in QUE else "idea"
    persona = x.get("persona") if que == "persona" and x.get("persona") in ("protagonista", "familiar", "otra") else ""
    escena = x.get("escena") if x.get("escena") in flow else ""
    import momentos_planos
    momento = x.get("momento") if x.get("momento") in momentos_planos.MOMENTOS else ""
    return dict(que=que, momento=momento, persona=persona, busqueda=(x.get("busqueda") or "").strip(), escena=escena,
                prompt=(x.get("prompt") or "").strip() if escena else "")


_GENERICAS = {"de", "del", "la", "el", "los", "las", "y", "hijo", "hija", "hijos", "hijas", "hermano", "hermana", "hermanos", "padre", "madre",
              "esposa", "esposo", "relacion", "foto", "fotos", "imagen", "imagenes", "titular", "titulares", "periodico", "recorte", "noticia",
              # palabras de AYUDA para el buscador: no afirman ningún hecho, solo afinan qué foto sale
              "entrevista", "entrevistas", "conferencia", "prensa", "cantante", "actor", "actriz", "artista", "mapa", "redes", "sociales", "respuesta",
              "declaraciones", "versiones", "familia", "microfono", "programa", "television", "concierto", "escenario", "retrato", "archivo",
              "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"}


def palabras_inventadas(texto, busqueda, contexto=""):
    """Palabras de la búsqueda que el tramo NO dice. Los nombres propios (con mayúscula) se permiten: identifican a quien el narrador
    nombra por contexto o con un pronombre. Todo lo demás (ADN, prueba, casa, contrato…) debe estar en el texto: la imagen nunca
    puede adelantarse ni adivinar algo que el narrador todavía no dijo. Vale para TODOS los guiones y arcos (lo usa el etiquetador)."""
    import unicodedata
    norm = lambda t: unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    dichas = {w[:5] for w in re.findall(r"[a-z0-9]+", norm(texto))}
    cerca = {w[:5] for w in re.findall(r"[a-z0-9]+", norm(contexto))}      # lo dicho en los tramos anteriores inmediatos (solo para siglas y nombres)
    malas = []
    for w in re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ]+", busqueda):
        n = norm(w)
        if n in _GENERICAS or len(n) < 3:
            continue
        if w[0].isupper() and not (len(w) > 1 and w.isupper()):
            continue                       # nombre propio
        if n.isdigit():
            continue                       # un año o cifra: no revela un hecho
        if len(w) > 1 and w.isupper() and n[:5] in cerca:
            continue                       # una sigla ya dicha unos segundos antes (un programa, un canal)
        if n[:5] not in dichas:
            malas.append(w)
    return malas


def etiquetar(carpeta, tramos, nombre, alias, flow):
    carpeta = pathlib.Path(carpeta)
    cache_p = carpeta / "05-montaje" / "etiquetas_tramos.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    clave = lambda t: hashlib.md5((t["texto"] + "|" + ",".join(sorted(flow)) + "|m2").encode()).hexdigest()
    for t in tramos:
        t["n"] = tramos.index(t) + 1
    faltan = [t for t in tramos if clave(t) not in cache]
    for i in range(0, len(faltan), LOTE):
        lote = faltan[i:i + LOTE]
        try:
            res = {int(x["n"]): _limpio(x, flow) for x in _claude(_pregunta(nombre, alias, flow, lote)) if str(x.get("n", "")).isdigit()}
        except Exception as e:
            print(f"  ⚠ etiquetas: la IA no respondió el lote {i // LOTE + 1} ({str(e)[:80]}): esos tramos quedan como «idea»")
            res = {}
        for t in lote:
            cache[clave(t)] = res.get(t["n"]) or dict(que="idea", momento="", persona="", busqueda="", escena="", prompt="")
        cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    for t in tramos:
        t.update(cache[clave(t)])
        k = tramos.index(t)
        malas = palabras_inventadas(t["texto"], t.get("busqueda", ""), " ".join(x["texto"] for x in tramos[max(0, k - 6):k])) if t.get("busqueda") else []
        if malas:       # la búsqueda se adelantó a lo que dice el audio: se descarta; el tramo queda como idea (sin imagen inventada)
            print(f"  ⚠ tramo {t['n']}: la búsqueda «{t['busqueda']}» dice algo que el tramo no dice ({', '.join(malas)}) → se descarta")
            t["busqueda"] = ""
            if t.get("que") in ("cosa", "hecho"):
                t["que"] = "idea"
    return tramos
