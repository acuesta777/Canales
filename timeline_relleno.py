#!/usr/bin/env python3
"""RELLENO del corte por temas (2027-01-01). EN PRUEBA: la app no lo usa. Solo ASIGNA: no anima ni renderiza.

  1. IA: para cada segmento libre, los clips y fotos cuyo contenido va mejor con lo que dice la voz (por su descripción).
  2. CÓDIGO: reparte. Clip en marco (collage) 80 % y normal 20 %; un clip que es una foto quieta va animado en su marco (fotograma); nunca dos normales ni dos fotos seguidas;
     de un clip hasta 3 planos, cada uno con otra forma y separados 5 minutos; el clip tiene que durar lo que dura el segmento.
"""
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from timeline_temas import _ia

LEJOS, MAX_CLIP, MAX_FOTO, CADA_FOTO = 300, 3, 2, 4      # s entre dos usos · planos por clip · usos por foto · 1 foto de cada 4 rellenos
LUJO = r"\bautos?\b|autom[óo]vil|coche|carro|deportivo|porsche|ferrari|rolls|maserati|suv\b|sed[áa]n|veh[íi]culo|camioneta|maletero|reloj|cron[óo]grafo|yate|billete|piscina|mansi[óo]n|casa (?:blanca|moderna|de )|terraza|rascacielos|edificio|vestidor|armario|propiedad"
AJENO = r"ciruj|quir[óo]fano|mascarilla|guantes|tubos|laboratorio|militar|uniforme|uniformad|ni[ñn]os|videollamada|flota boca|toalla|\bbes[aáo]"


MUERTE = r"muri[óo]|muert[eo]|falleci|infarto|persona que muri|perdi[óo] la vida|dejó de existir|estuvo viv[oa]|en vida\b"
CARRERA = r"\bcant[aóo]|escenario|artista|carrera|p[úu]blico|m[úu]sica|canci[óo]n|disco|conocid|famos|farándula"
OTRO = r"\b(?:el|la|un|una) joven\b|junior|\bhij[oa]\b|\buna mujer (?:que|pas[óo]|de \d)|\bun hombre (?:que|pas[óo]|de \d)"      # la frase habla de otra persona, no del protagonista


QUIEN = {"otros": (), "mujer": False, "aspecto": "el protagonista"}      # lo pone asignar() en cada video


def confunde(s, v):
    """¿Ese material en esa frase haría creer algo falso? (2027-01-01). Vale para cualquier personaje: los nombres de los demás salen del reparto."""
    texto, que = s["texto"], (v["que"] if isinstance(v, dict) else v)
    luto = re.search(MUERTE, texto, re.I) or re.search(MUERTE, s["detalle"], re.I)
    if luto and re.search(r"sonr[íi]|sonriente|\br[íi]e|riendo|abraz|cariños|\bcant[ao]|brazos abiertos|fiesta|besa|copas?\b|guitarr|selfie", que, re.I):
        return True      # una muerte nunca va con gente contenta
    ajeno = re.search(OTRO, f"{texto} {s['detalle']}", re.I) or any(n in s["detalle"] for n in QUIEN["otros"])
    if ajeno and re.search(r"\bjoven|\bj[óo]venes|pelo oscuro|cabello oscuro|blanco y negro|antigua|sepia|beb[ée]", que, re.I):
        return True      # el protagonista de joven parecería ser la otra persona
    if re.search(r"\bmuri[óo]\b|dejó de existir|con su muerte", texto, re.I) and re.search(r"retrato|primer plano|pensativo|mirada|^serio|^sentado", que, re.I):
        return True      # el protagonista solo mientras se dice que alguien murió: parecería que murió él
    conductora = re.search(r"micr[óo]fono|entrevist|libreta|presentador", que, re.I)
    if not conductora and re.search((r"\bhombre" if QUIEN["mujer"] else r"\bmujer") + r"|pareja|familia|beb[ée]|cuatro personas|tres personas", que, re.I) and not re.search(r"su familia", texto, re.I):
        return True      # su esposa o sus otros hijos parecerían ser la madre, la hija o el hijo de los que se habla
    if isinstance(v, dict) and v.get("lugar") and not re.search(r"ciudad|\bmuri[óo]\b|dar (?:la|una) noticia|" + re.escape(v["lugar"]), texto, re.I):
        return True      # la foto de la ciudad, solo si se habla de ella o se da la noticia de la muerte
    return False


def catalogo(vistos, riqueza=False):
    """Los clips que se pueden usar: con gente y sin lujo (salvo arco de riqueza), médicos ni cosas ajenas a la historia."""
    fuera = AJENO if riqueza else f"{AJENO}|{LUJO}"
    return {k: v for k, v in vistos.items() if (v.get("gente") or 0) > 0 and v.get("clase") not in (() if riqueza else ("carro", "objeto", "barco", "dinero", "avion")) and not re.search(fuera, v["que"], re.I)}


def parejas(quien, segs, clips, fotos, contexto, n=14, puede=None):
    """puede = {n: ids que le sirven a ese segmento}: en la segunda vuelta cada uno elige solo de los suyos."""
    lista = "\n".join([f"{k} [clip, {'cualquier duración' if v.get('foto') else str(round(v['dur'], 1)) + ' s'}, {v['clase']}{', con letras' if v.get('letras') else ''}] {v['que']}" for k, v in clips.items()] + [f"{k} [foto] {v}" for k, v in fotos.items()])
    def lote(l):
        r = _ia(f"Montas un documental sobre {quien}. {contexto}\nMATERIAL (en casi todos sale el protagonista: {QUIEN['aspecto']}):\n{lista}\n\n"
                "Para CADA segmento elige de 14 a 18 del material (al menos 4 fotos; un clip solo sirve si dura lo que dura el segmento o más; las fotos sirven siempre), del mejor al peor, según lo que dice la voz y el ánimo de la frase: si habla de preguntas, medios o respuestas → entrevista o micrófono; de su carrera o escenario → cantando (SOLO entonces: si habla de una respuesta, la prensa, el ADN o la familia, no pongas a nadie cantando); "
                "de décadas atrás → de joven o en blanco y negro; de callar, duda, ausencia → gesto serio, pensativo, solo; de dos versiones o un cruce → dos hombres hablando, gestos de discusión. "
                "En los que hablan de una muerte o de la familia que da la noticia: NUNCA sonriendo, celebrando ni cantando. Mujeres o familia solo si el segmento habla de familia, hijas o madre. Una ciudad solo si habla de la ciudad, o cuando dice que alguien murió (entonces la ciudad va primera). "
                "Varía: no pongas los mismos primeros en segmentos vecinos. por = en 3 a 8 palabras, por qué va el primero.\n"
                'JSON, un objeto por segmento: [{"n": 1, "ids": ["", ""], "por": ""}]\n\nSEGMENTOS:\n' + "\n".join(f"{s['n']}. [{s['dur']:.1f} s] «{s['texto']}» ({s['detalle']})" + (f" ELIGE SOLO DE: {', '.join(sorted(puede[s['n']]))}" if puede else "") for s in l))
        return {int(x["n"]): ([i for i in map(str, x["ids"]) if i in clips or i in fotos], str(x.get("por") or "")) for x in r if str(x.get("n", "")).isdigit()}
    out, lotes = {}, [segs[i:i + n] for i in range(0, len(segs), n)]
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(lote, lotes):
            out.update(r)
    return out


def normal_ok(v):
    return not (v.get("cambia") or v.get("letras") or v.get("foto"))


def sirven(s, todos, puesto, clips, fotos):
    """Los ids que le sirven a un segmento según lo ya puesto: dura lo suficiente, no confunde, no ha salido cerca ni demasiadas veces."""
    usos, lado = defaultdict(list), set()
    for t in todos:
        m, foto = (puesto[t["n"]]["medio"], puesto[t["n"]]["forma"] == "foto") if puesto.get(t["n"]) else (t.get("medio"), t.get("tipo") == "web")
        if m and t["n"] != s["n"]:
            usos[m].append(t["inicio"])
        if foto and abs(t["n"] - s["n"]) == 1:
            lado.add(t["n"])
    libre = lambda m, tope: len(usos[m]) < tope and all(abs(s["inicio"] - x) >= LEJOS for x in usos[m])
    return ({k for k, v in clips.items() if (v.get("foto") or v["dur"] >= s["dur"] - .3) and not confunde(s, v) and libre(v["medio"], MAX_CLIP)}
            | {k for k, v in fotos.items() if not lado and not confunde(s, v) and libre(v["medio"], MAX_FOTO)})


def repartir(todos, libres, clips, fotos, gusta, normal=.2, pasadas=60):
    """El mejor de varios repartos: en cada pasada los que quedaron mal eligen antes (si no, los primeros del video se quedan con lo que les sirve a los últimos)."""
    veto = {s["n"]: {k for d in (clips, fotos) for k, v in d.items() if confunde(s, v)} for s in libres}
    culpa, mejor = Counter(), None
    for _ in range(pasadas):
        o = _reparto(todos, libres, clips, fotos, gusta, normal, culpa, veto)
        malos = [n for n, a in o.items() if not (a and a["propio"])]
        nota = (sum(a is None for a in o.values()), len(malos), sum(a["puesto"] for a in o.values() if a))
        if mejor is None or nota < mejor[0]:
            mejor = (nota, o)
        if not malos:
            break
        culpa.update(malos)
    return mejor[1]


def _reparto(todos, libres, clips, fotos, gusta, normal, culpa, veto):
    """{n: asignación}. `todos` = la tabla completa, con lo ya asignado."""
    usos, formas, out = defaultdict(list), defaultdict(set), {}
    pone = {s["n"]: dict(tipo=s.get("tipo")) for s in todos}
    for s in todos:
        if s.get("medio"):
            i = s["medio"]; usos[i].append(s["inicio"]); formas[i].add({"web": "foto"}.get(s["tipo"], s["tipo"]))
    nclip = Counter()
    # primero los que tienen menos de dónde escoger (los largos); el resto, en orden
    sirve = lambda s: sum(i not in veto[s["n"]] and (i in fotos or bool(clips[i].get("foto")) or clips[i]["dur"] >= s["dur"] - .3) for i in gusta.get(s["n"], ([], ""))[0])
    for s in sorted(libres, key=lambda s: (-culpa[s["n"]], sirve(s) > 7, s["inicio"])):
        n, t, d = s["n"], s["inicio"], s["dur"]
        antes, desp = pone.get(n - 1, {}).get("tipo"), pone.get(n + 1, {}).get("tipo")
        ids, por = gusta.get(n, ([], ""))
        toca_foto = nclip["foto"] * CADA_FOTO < sum(nclip.values()) + 1
        mejor = None
        for r, i in enumerate([*ids, *(k for k in clips if k not in ids), *(k for k in fotos if k not in ids)]):
            esfoto = i in fotos
            m = fotos[i]["medio"] if esfoto else clips[i]["medio"]
            propio = r < len(ids)
            if i in veto[n]:
                continue
            if esfoto and (not propio or "web" in (antes, desp) or len(usos[m]) >= MAX_FOTO):
                continue
            if not esfoto and (len(usos[m]) >= MAX_CLIP or (clips[i]["dur"] < d - .3 and not clips[i].get("foto"))):
                continue
            if usos[m] and min(abs(t - x) for x in usos[m]) < LEJOS:
                continue
            forma = "foto"
            if not esfoto:
                v = clips[i]
                quiere = normal_ok(v) and "yt" not in (antes, desp) and nclip["yt"] < normal * (nclip["yt"] + nclip["collage"] + nclip["fotograma"] + 1)
                orden = (["yt"] if quiere else []) + (["fotograma"] if v.get("foto") else []) + (["collage"] if clips[i]["dur"] >= d - .3 else []) + (["yt"] if normal_ok(v) and "yt" not in (antes, desp) and not quiere else [])
                forma = next((f for f in orden if f not in formas[m]), None)
                if not forma:
                    continue
            coste = (r if propio else 30) + 7 * len(usos[m]) + (-4 if forma == "yt" and quiere else 0) + (-4 if esfoto and toca_foto else 14 if esfoto else 0) + (3 if not esfoto and clips[i].get("letras") else 0) + (4 if forma == "yt" and not quiere else 0)
            que = (fotos if esfoto else clips)[i]["que"]
            if re.search(r"\bcant[ao]\b|guitarra|orquesta", que, re.I) and not re.search(CARRERA, s["texto"], re.I):
                coste += 10      # cantando, solo si se habla de su carrera
            if mejor is None or coste < mejor[0]:
                mejor = (coste, i, m, forma, propio, r)
        if not mejor:
            out[n] = None
            continue
        _, i, m, forma, propio, r = mejor
        usos[m].append(t); formas[m].add(forma); nclip[forma] += 1
        out[n] = dict(id=i, medio=m, forma=forma, propio=propio, puesto=r + 1, por=por if r == 0 else "", veces=len(usos[m]))
        pone[n] = dict(tipo="web" if forma == "foto" else forma)
    return out


def asignar(quien, todos, clips, fotos, contexto, otros=(), mujer=False, aspecto="el protagonista", gusta=None, vueltas=3, avisa=print):
    """Todo el relleno de un video: ({n: asignación o None}, lo elegido por la IA). clips/fotos = {id: {que, medio, ...}}. otros = nombres de los demás del reparto.
    Cada segmento que quede con algo que no se eligió para su frase se vuelve a preguntar, solo con lo que le sirve."""
    QUIEN.update(otros=tuple(otros), mujer=mujer, aspecto=aspecto)
    libres, descr = [s for s in todos if not s.get("tipo")], {k: v["que"] for k, v in fotos.items()}
    g = dict(gusta) if gusta else parejas(quien, libres, clips, descr, contexto)
    g = {n: ([i for i in ids if i in clips or i in fotos], por) for n, (ids, por) in g.items()}
    o = repartir(todos, libres, clips, fotos, g)
    for _ in range(vueltas):
        malos = [s for s in libres if not (o[s["n"]] and o[s["n"]]["propio"])]
        bien = {n: a for n, a in o.items() if a and a["propio"]}
        puede = {s["n"]: sirven(s, todos, bien, clips, fotos) for s in malos}
        malos = [s for s in malos if puede[s["n"]]]
        if not malos:
            break
        nuevo = parejas(quien, malos, clips, descr, contexto, n=5, puede=puede)
        g2 = {**g, **{n: ([*(i for i in ids if i in puede[n]), *g.get(n, ([], ""))[0]], por) for n, (ids, por) in nuevo.items() if n in puede}}
        o2 = repartir(todos, libres, clips, fotos, g2)
        mal = lambda x: sum(not (a and a["propio"]) for a in x.values())
        avisa(f"relleno: {mal(o)} sin un clip elegido para su frase → {mal(o2)}")
        if mal(o2) < mal(o):
            g, o = g2, o2
    return o, g
