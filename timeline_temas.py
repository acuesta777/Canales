#!/usr/bin/env python3
"""CORTE POR TEMAS (idea del usuario, 2027-01-01). EN PRUEBA: la app todavía usa timeline_segmentar.py + timeline_etiquetar.py.

  1. IA: lee el guion entero → reparto (quién es quién) y temas largos.            2. IA: parte cada tema en subtemas (una sola idea).
  3. CÓDIGO: pone los segundos y parte cada subtema en pedazos de 3 a 8 s, en frases y pausas, sin mezclar subtemas (salvo los de menos de 3 s).
  4. IA: de cada pedazo, de qué habla en detalle, a quién nombra y qué se mostraría. La búsqueda la arma el CÓDIGO con la identidad completa.
  5. IA (otra lectura): valida cada pedazo contra lo que dice la voz y corrige lo que no cuadra.
La IA nunca escribe segundos: señala trozos numerados.

  python3 timeline_temas.py <carpeta> <salida.json>
"""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import timeline_segmentar as seg

MIN, MAX, CICLO = seg.MIN, seg.MAX, seg.CICLO
TIPOS = ("persona", "lugar", "fecha_cifra", "cosa", "hecho", "idea")


def _ia(pide, modelo="sonnet"):
    error = ""
    for _ in range(2):
        r = subprocess.run(["claude", "-p", "--model", modelo, "--effort", "low", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                            "--system-prompt", "Respondes solo JSON válido, en español."], input=pide, capture_output=True, text=True, timeout=400)
        try:
            return json.loads(re.search(r"[\[{].*[\]}]", r.stdout, re.S).group(0))
        except (AttributeError, ValueError):
            error = (r.stdout or r.stderr)[:160]
    raise RuntimeError(f"la IA no respondió bien: {error}")


def trozos(pal):
    """El guion en trozos numerados: cada sitio donde se PUEDE cortar sin partir la voz. [(primera palabra, última palabra)]"""
    out, a = [], 0
    for j in [*sorted(seg._cortes(pal)), len(pal) - 1]:
        if j >= a:
            out.append((a, j))
            a = j + 1
    return out


def _texto(pal, a, b):
    return " ".join(t for _x, _y, t in pal[a:b + 1])


def _listado(pal, tr, a, b):
    return "\n".join(f"[{n}] {_texto(pal, *tr[n])}" for n in range(a, b + 1))


def _limites(lista, a, b):
    """Los comienzos que dio la IA → rangos seguidos que cubren de a hasta b, sin huecos."""
    d = {}
    for x in lista:
        if str(x.get("desde", "")).isdigit() and a <= int(x["desde"]) <= b:
            d.setdefault(int(x["desde"]), x)
    if not d:
        d = {a: {}}
    ini = sorted(d)
    d[a] = d.pop(ini[0])
    ini[0] = a
    return [(x, (ini[k + 1] - 1) if k + 1 < len(ini) else b, d[x]) for k, x in enumerate(ini)]


def temas(pal, tr, quien):
    d = _ia(f"Guion narrado de un video documental sobre {quien}, partido en trozos numerados.\n"
            "1) reparto: TODAS las personas que se nombran, aunque sea por parentesco. nombre (completo, como lo usaría la prensa), relacion (qué es del protagonista o quién es, "
            "con la MISMA cautela del guion), parentesco (de 1 a 3 palabras para buscarlo en internet: «hermano», «exesposa», «supuesto hijo» si el guion no lo da por hecho, «representante»; vacío si no tiene relación con él), alias (otras formas en que se le llama). El protagonista va primero, con relacion «protagonista».\n"
            "2) nacionalidad del protagonista, un adjetivo («venezolano»); vacío si no te consta.\n"
            "3) temas: las partes LARGAS del guion donde se habla de lo mismo (por lo general, de 20 a 90 segundos; unas 3 palabras por segundo), en orden y sin saltarte nada. "
            "Un tema empieza donde la voz CAMBIA de asunto. desde = número del trozo donde empieza; tema = de qué se habla, en 4 a 10 palabras concretas.\n"
            'JSON: {"reparto": [{"nombre": "", "relacion": "", "parentesco": "", "alias": []}], "nacionalidad": "", "temas": [{"desde": 0, "tema": ""}]}\n\n' + _listado(pal, tr, 0, len(tr) - 1))
    return d["reparto"], str(d.get("nacionalidad") or "").strip(), _limites(d["temas"], 0, len(tr) - 1)


def subtemas(pal, tr, quien, grupo):
    """grupo: [(a, b, tema)] seguidos. → [(a, b, tema, subtema, cortes)]"""
    d = _ia(f"Guion de un video sobre {quien}. Parte cada TEMA en subtemas: un subtema es UNA sola idea (una persona, un lugar, un año, un hecho, una pregunta).\n"
            "- Empieza un subtema nuevo cuando la voz pasa a otra persona, otro lugar, otra fecha u otro hecho. No juntes dos ideas ni partas una a la mitad.\n"
            "- Una fecha o un lugar va con el hecho del que habla («hay que volver a 1995, a una entrevista con El Tiempo» es un solo subtema).\n"
            "- Un subtema dura lo que dure la idea: 3 segundos o 20 (unas 3 palabras por segundo). Evita los de menos de 8 palabras: van con la idea a la que pertenecen.\n"
            "desde = número del trozo donde empieza. subtema = la idea, en 4 a 10 palabras. cortes = si el subtema pasa de 8 segundos, los números de los trozos donde "
            "conviene CAMBIAR de plano dentro de él: donde empieza otra frase o se nombra algo nuevo que mostrar (cada plano de 9 a 22 palabras). Una frase que se entiende entera no se separa de su año, "
            "su lugar ni su nombre: «hay que volver a 1995, | a una entrevista» está mal; «…28 años de silencio, | hay que volver a 1995, a una entrevista con El Tiempo» está bien.\n"
            'JSON: [{"desde": 0, "subtema": "", "cortes": []}]\n\n' + "\n\n".join(f"TEMA: {t}\n{_listado(pal, tr, a, b)}" for a, b, t in grupo))
    out = []
    for a, b, t in grupo:
        out += [(x, y, t, str(i.get("subtema") or t).strip(), [int(c) for c in i.get("cortes") or [] if str(c).isdigit() and x < int(c) <= y]) for x, y, i in _limites(d, a, b)]
    return out


_SIGUE = {"de", "del", "a", "al", "en", "con", "que", "por", "para", "sin", "sobre", "como", "según"}


def _mal_corte(pal, j):
    """Lo que cuesta cortar después de la palabra j: deja colgada la frase («volver a 1995, | a una entrevista», «El Tiempo | de Colombia») o
    manda el final de una frase, suelto, al pedazo siguiente («el ADN en | 2022.»)."""
    if j + 1 >= len(pal) or seg.FIN_FRASE.search(pal[j][2]):
        return 0
    suelto = any(seg.FIN_FRASE.search(pal[x][2]) for x in range(j + 1, min(j + 4, len(pal))))
    return 5 * suelto + 5 * (pal[j + 1][2].lower().strip("¿¡«") in _SIGUE) + 3 * (pal[j][2].lower() in _SIGUE | {"el", "la", "los", "las", "un", "una", "su", "y"})


def _partir(pal, cortes, buenos, a, b, ini, fin, k0):
    """Corta las palabras a..b (de ini a fin segundos) en pedazos de 3 a 8 s: donde la IA vio cambiar lo que se muestra (buenos), luego en fin de frase o pausa y, a igualdad, el ritmo de CICLO."""
    if fin - ini <= MAX:
        return [(a, b)]
    sale = lambda j: fin if j == b else pal[j + 1][0]
    mejor = {(a - 1, 0): (0.0, None)}
    for j in range(a, b + 1):
        for (i, k), (c, _p) in list(mejor.items()):
            if i >= j:
                continue
            d = sale(j) - (ini if i == a - 1 else pal[i + 1][0])
            if d > MAX + 1e-6 or d < MIN - 1e-6:
                continue
            x = c + abs(d - CICLO[(k0 + k) % len(CICLO)]) * .2 + (0 if j == b or j in buenos else {2: 1, 1: 2.5}.get(cortes.get(j, 0), 7)) + (0 if j == b else _mal_corte(pal, j))
            if x < mejor.get((j, k + 1), (1e9,))[0]:
                mejor[(j, k + 1)] = (x, (i, k))
    fines = [s for s in mejor if s[0] == b]
    if not fines:
        return [(a, b)]
    s, out = min(fines, key=lambda s: mejor[s][0]), []
    while s[0] >= a:
        p = mejor[s][1]
        out.append((p[0] + 1, s[0]))
        s = p
    return out[::-1]


def pedazos(carpeta, pal, tr, subs):
    """Los segundos exactos. Un subtema de menos de 3 s se une al vecino de su tema (o al de al lado) que menos dure."""
    fin_audio, cortes = seg.duracion_audio(carpeta, pal), seg._cortes(pal)
    s = [dict(a=tr[a][0], b=tr[b][1], tema=t, subtema=x) for a, b, t, x, _c in subs]
    buenos = {tr[n][0] - 1 for *_x, c in subs for n in c}      # la palabra DESPUÉS de la cual se corta
    empieza = lambda i: 0.0 if i == 0 else pal[s[i]["a"]][0]
    dura = lambda i: (fin_audio if i == len(s) - 1 else pal[s[i + 1]["a"]][0]) - empieza(i)
    while len(s) > 1 and (cortos := [i for i in range(len(s)) if dura(i) < MIN]):
        i = min(cortos, key=dura)
        v = [j for j in (i - 1, i + 1) if 0 <= j < len(s)]
        j = min(v, key=lambda j: (s[j]["tema"] != s[i]["tema"], dura(j)))
        x, y = min(i, j), max(i, j)
        largo = s[j]
        s[x:y + 1] = [dict(a=s[x]["a"], b=s[y]["b"], tema=largo["tema"], subtema=f"{s[x]['subtema']} / {s[y]['subtema']}")]
    out = []
    for i, x in enumerate(s):
        ini, fin = empieza(i), fin_audio if i == len(s) - 1 else pal[s[i + 1]["a"]][0]
        partes = _partir(pal, cortes, buenos, x["a"], x["b"], ini, fin, len(out))
        for n, (a, b) in enumerate(partes):
            t0, t1 = ini if n == 0 else pal[a][0], fin if n == len(partes) - 1 else pal[b + 1][0]
            out.append(dict(inicio=round(t0, 2), fin=round(t1, 2), dur=round(t1 - t0, 2), texto=_texto(pal, a, b), tema=x["tema"], subtema=x["subtema"]))
    for n, t in enumerate(out, 1):
        t["n"] = n
    return out


def _reparto(rep):
    return "\n".join(f"- {p['nombre']}: {p.get('relacion', '')}" + (f" (también: {', '.join(p['alias'])})" if p.get("alias") else "") for p in rep)


def _lineas(ts):
    out, s = [], None
    for t in ts:
        if t["subtema"] != s:
            s = t["subtema"]
            out.append(f"\nTEMA: {t['tema']} · SUBTEMA: {s}")
        out.append(f"[{t['n']}] {t['texto']}")
    return "\n".join(out)


REGLAS = ("- detalle: de qué habla ESE pedazo, en 6 a 16 palabras, con nombres completos en vez de «él», «ella» o «el joven» (saca quién es del reparto y del subtema).\n"
          "- Cuenta solo lo que dice ESE pedazo: no adelantes lo que se dice después ni lo des por hecho. Guarda la cautela del guion («supuesto», «según…»); una pregunta sigue siendo pregunta.\n"
          f"- tipo: lo más importante que se puede mostrar: {', '.join(TIPOS)}.\n"
          "- personas: los nombres EXACTOS del reparto de quienes habla ese pedazo (también si los nombra con un pronombre), primero de quien MÁS habla; vacío si no habla de nadie en concreto.\n"
          "- mostrar: lo concreto que se buscaría en internet además de las personas, en 2 a 6 palabras («entrevista El Tiempo Colombia 1995», «mansión en Miami»); SOLO lo que ese pedazo nombra; nunca una frase citada ni una idea; vacío si no hay nada concreto.\n")


def _previo(ts, lote):
    antes = ts[max(0, lote[0]["n"] - 9):lote[0]["n"] - 1]
    return "\n\nLO QUE SE DIJO JUSTO ANTES (solo contexto, no lo anotes): " + " ".join(t["texto"] for t in antes) if antes else ""


def describir(quien, rep, lote, previo="", otra=True):
    d = _ia(f"Guion de un video documental sobre {quien}, cortado en pedazos. Cada pedazo es un plano del video. Describe cada uno.\n" + REGLAS
            + 'JSON con TODOS, cada uno con SU número entre corchetes: [{"n": %d, "detalle": "", "tipo": "", "personas": [], "mostrar": ""}]\n\nREPARTO:\n' % lote[0]["n"] + _reparto(rep) + previo + "\n" + _lineas(lote))
    suyos = {t["n"] for t in lote}
    r = {int(x["n"]): x for x in d if str(x.get("n", "")).isdigit() and int(x["n"]) in suyos}      # un número de otro lote pisaría la descripción de otro pedazo
    if len(r) < len(lote) and otra:
        r.update(describir(quien, rep, [t for t in lote if t["n"] not in r], previo, False))
    return r


def validar(quien, rep, lote, previo=""):
    """Otra lectura, desconfiada: devuelve solo lo que no cuadra, ya corregido."""
    filas = "\n".join(f"[{t['n']}] VOZ: {t['texto']}\n    SUBTEMA: {t['subtema']}\n    DETALLE: {t['detalle']}\n    TIPO: {t['tipo']} · PERSONAS: {', '.join(t['personas']) or '—'} · MOSTRAR: {t['mostrar'] or '—'}" for t in lote)
    d = _ia(f"Eres el revisor de un video documental sobre {quien}. Otro leyó el guion y anotó de qué habla cada pedazo. Lee lo que dice la VOZ, en orden, y busca errores: "
            "¿de verdad habla de eso y de esa persona?, ¿el subtema es el suyo?, ¿afirma algo que el guion no ha dicho, o da por hecho lo que solo es una duda?\n"
            "NO es un error decir quién es «él», «el joven», «un hermano» o «esa muerte» cuando se entiende por el reparto, por el subtema o por lo que se acaba de decir: al contrario, tiene que decirlo. "
            "Sí es un error poner a OTRA persona, un lugar, un año o un hecho que no es.\n"
            "Devuelve SOLO los pedazos con un error de verdad (no cambies los que estén bien dichos de otra manera), con TODOS los campos ya corregidos y el motivo en pocas palabras. Lista vacía si todo está bien.\n"
            "Cómo debe ser cada campo:\n" + REGLAS
            + 'JSON: [{"n": 1, "motivo": "", "subtema": "", "detalle": "", "tipo": "", "personas": [], "mostrar": ""}]\n\nREPARTO:\n' + _reparto(rep) + previo + "\n\n" + filas)
    suyos = {t["n"] for t in lote}
    return {int(x["n"]): x for x in d if str(x.get("n", "")).isdigit() and int(x["n"]) in suyos}


def _solo_lo_dicho(t):
    """`mostrar` no puede traer un año ni una palabra que ese pedazo no dice (la misma regla que usa el timeline de hoy)."""
    import timeline_etiquetar
    m = t["mostrar"]
    sobran = {w.lower() for w in timeline_etiquetar.palabras_inventadas(t["texto"], m)} | {n for n in re.findall(r"\d+", m) if n not in t["texto"]}
    m = " ".join(w for w in m.split() if w.strip(".,:;«»\"'").lower() not in sobran)
    return _sin_sueltas(m)


def _sin_sueltas(m):
    """Sin palabritas colgando en las puntas («titulares en», «de ADN»); el artículo de un nombre propio se queda («El Tiempo»)."""
    suelta = r"(?:de|del|en|con|y|la|el|los|las|un|una|por|a)"
    return re.sub(rf"^(?:{suelta}\s+)*(?:{suelta}$)?|(?:\s+{suelta})+$", "", m).strip()


def busqueda(t, rep, quien, nac):
    """Lo que se escribe en el buscador. Cada familiar va con su parentesco y la identidad completa del protagonista: «Oswaldo Rodríguez hermano de José Luis
    Rodríguez El Puma el cantante venezolano». Nunca un nombre suelto. Un lugar va solo: con el nombre del protagonista saldría él y no el lugar."""
    import identidad
    yo, mostrar = f"{quien} {nac}".strip(), "" if t["tipo"] == "idea" else _solo_lo_dicho(t)
    if t["tipo"] == "lugar" and mostrar:
        return mostrar
    par = {p["nombre"]: "protagonista" if p.get("relacion") == "protagonista" else str(p.get("parentesco") or "").strip() for p in rep}
    gente = [p for p in t["personas"] if p in par]
    voz = identidad.llano(t["texto"])      # si la voz nombra a un familiar («su hermano», «Oswaldo»), se busca a ese familiar, no al protagonista
    gente.sort(key=lambda p: not (par[p] != "protagonista" and any(f" {w} " in voz or f" {w}s " in voz for w in identidad.llano(f"{p.split()[0]} {par[p].split()[-1] if par[p] else ''}").split())))
    if gente and par[gente[0]] != "protagonista":
        q = par[gente[0]]
        juntos = [p for p in gente if par[p] == q][:2]      # «Liliana y Lilibeth»: las dos hijas, en la misma búsqueda
        base = f"{' y '.join(juntos)} {q + ('s' if len(juntos) > 1 and q[-1:] in 'aeo' else '')} de {yo}" if q else f"{juntos[0]} {yo}"
        rel = next(str(p.get("relacion") or "") for p in rep if p["nombre"] == juntos[0])
        if otro := next((p for p in par if par[p] and par[p] != "protagonista" and p != juntos[0] and rel.lower().startswith(f"{q} de {' '.join(p.split()[:max(1, len(p.split()) - 1)])}".lower())), None):
            base = f"{juntos[0]} {q} de {otro} {par[otro]} de {yo}"      # «representante de Juan José», no del protagonista
    elif gente or mostrar:
        base = yo
    else:
        return ""
    dicho, mas = identidad.llano(base).split(), []
    for w in mostrar.split():
        if len(w) > 3 and identidad.llano(w).strip() in dicho:      # ya está en el nombre: fuera, con su artículo («El Puma»)
            while mas and len(mas[-1]) < 4 and not mas[-1].isdigit():
                mas.pop()
        else:
            mas.append(w)
    return f"{base} {_sin_sueltas(' '.join(mas))}".strip()


def hacer(carpeta, avisa=print):
    import identidad
    carpeta = pathlib.Path(carpeta).resolve()
    quien, pal = identidad.quien(carpeta), seg.palabras(carpeta)
    tr = trozos(pal)
    rep, nac, tem = temas(pal, tr, quien)
    avisa(f"  {len(tem)} temas · {len(rep)} personas · {nac}")
    grupos, g = [], []
    for a, b, x in tem:
        g.append((a, b, str(x.get("tema") or "").strip()))
        if g[-1][1] - g[0][0] > 60:
            grupos.append(g)
            g = []
    if g:
        grupos.append(g)
    with ThreadPoolExecutor(6) as ex:
        subs = [s for r in ex.map(lambda g: subtemas(pal, tr, quien, g), grupos) for s in r]
        ts = pedazos(carpeta, pal, tr, subs)
        avisa(f"  {len(subs)} subtemas · {seg.resumen(ts)}")
        lotes = [ts[i:i + 30] for i in range(0, len(ts), 30)]
        hechos = {n: x for r in ex.map(lambda l: describir(quien, rep, l, _previo(ts, l)), lotes) for n, x in r.items()}
        nombres = {p["nombre"] for p in rep}

        def poner(t, x):
            t["detalle"] = str(x.get("detalle") or t.get("detalle") or t["subtema"]).strip()
            t["tipo"] = x.get("tipo") if x.get("tipo") in TIPOS else t.get("tipo", "idea")
            t["personas"] = [p for p in (x.get("personas") if "personas" in x else t.get("personas", [])) or [] if p in nombres]
            t["mostrar"] = str(x.get("mostrar", t.get("mostrar", "")) or "").strip()
        for t in ts:
            poner(t, hechos.get(t["n"], {}))
        malos = {n: x for r in ex.map(lambda l: validar(quien, rep, l, _previo(ts, l)), lotes) for n, x in r.items()}
    for t in ts:
        if x := malos.get(t["n"]):
            t["antes"] = {k: t[k] for k in ("subtema", "detalle", "tipo", "personas", "mostrar")}
            t["corregido"] = str(x.get("motivo") or "").strip()
            t["subtema"] = str(x.get("subtema") or t["subtema"]).strip()
            poner(t, x)
        t["busqueda"] = busqueda(t, rep, quien, nac)
    avisa(f"  Validador: {len(malos)} pedazos corregidos de {len(ts)}")
    return dict(subs=subs, quien=quien, nacionalidad=nac, reparto=rep, pedazos=ts)


if __name__ == "__main__":
    pathlib.Path(sys.argv[2]).write_text(json.dumps(hacer(sys.argv[1]), ensure_ascii=False, indent=1), encoding="utf-8")
