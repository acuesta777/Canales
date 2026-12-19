#!/usr/bin/env python3
"""Planos animados dentro del timeline de /pipeline, SIN tocar sus segmentos Flow.

generar_timeline_riqueza.py llama a agregar(); no hay que correr nada aparte.
Los planos solo ocupan huecos libres; lo que quede libre se llena con clips de YouTube.
"""
import json, sys
import re
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
POR_MINUTO = 4
MAX_DIARIO = 4
NOTICIA = r"peri[óo]dico|prensa|noticia|titular|anunci|report|public[óo]|medios|declar"
MINIMO, MAXIMO, CADA, AIRE = 5.0, 10.0, 60.0 / POR_MINUTO, 4.0
# estilos que ya tienen plantilla aprobada
CON_PLANTILLA = {"#36", "#37", "#40", "#42", "#31", "#32", "#33", "#05", "#27", "#28", "#01", "#03", "#13", "#08", "#10", "#14", "#15", "#16", "#17", "#18", "#20", "#29", "#30", "#34", "#35", "#21", "#22", "#23", "#26"}
AJUSTES = ("periodico", "plano", "cuaderno", "postits", "cinetica", "manga",
           "acuarela", "diorama", "topografico", "sumie",
           "vitral", "origami", "noir", "ukiyo", "deco", "neon", "ciencia", "brillo", "pizarron", "lowpoly", "lino", "bauhaus", "psico", "carta", "agujero", "termica", "synth", "terminal", "arcade")
NUEVOS = [("Vitral", "#17", "frase"), ("Origami", "#20", "frase"), ("Grabado Japonés", "#29", "frase"),
          ("Art Déco", "#30", "frase"), ("Cartel de Neón", "#34", "frase"),
          ("Clase en Pizarrón", "#13", "frase"), ("Ciencia Vectorial", "#01", "frase"), ("Brillo Tech", "#03", "frase"),
          ("Low Poly", "#05", "frase"), ("Linograbado", "#27", "frase"), ("Afiche Bauhaus", "#28", "frase"),
          ("Afiche Psicodélico", "#31", "frase"), ("Carta Estelar", "#32", "frase"), ("Agujero Negro", "#33", "frase"),
          ("Cámara Térmica", "#36", "frase"), ("Synthwave", "#37", "frase"), ("Terminal de Fósforo", "#40", "frase"),
          ("Arcade Vectorial", "#42", "frase")]
# frases que piden un estilo concreto cuando no hay un dato que animar
TEMAS = [(r"198\d|a[ñn]os (80|ochenta)", ("Synthwave", "#37", "frase")),
         (r"archivo|documento|denuncia|demanda|registro|tribunal", ("Terminal de Fósforo", "#40", "frase")),
         (r"bajo la lupa|presi[óo]n|tensi[óo]n|calor|peligro", ("Cámara Térmica", "#36", "frase")),
         (r"juego|partido|puntos|marca|compet", ("Arcade Vectorial", "#42", "frase")),
         (r"ca[íi]da|oscur|abismo|se derrumb|perdi[óo] todo|hundi", ("Agujero Negro", "#33", "frase")),
         (r"destino|estrella|sue[ñn]o|camino|leyenda", ("Carta Estelar", "#32", "frase")),
         (r"fiesta|m[úu]sica|locura|a[ñn]os (60|70)|197\d|196\d", ("Afiche Psicodélico", "#31", "frase")),
         (r"trabaj|sacrificio|esfuerzo|obrero|humilde|barrio", ("Linograbado", "#27", "frase")),
         (r"temporadas|campa[ñn]as|d[ée]cada|\b\d+ a[ñn]os\b", ("Afiche Bauhaus", "#28", "frase")),
         (r"viaj|isla|\bmar\b|playa|vivi[óo] en|residencia", ("Low Poly", "#05", "frase")),
         (r"jugada|fildeo|defensa|torpedero|t[ée]cnica|entrena|manos", ("Clase en Pizarrón", "#13", "frase")),
         (r"redes|viral|internet|video|televisi[óo]n|pantalla", ("Brillo Tech", "#03", "frase")),
         (r"por qu[ée]|explica|pregunta|c[óo]mo es posible|la raz[óo]n", ("Ciencia Vectorial", "#01", "frase")),
         (r"mill[oó]n|d[óo]lar|salario|contrato|fortuna", ("Art Déco", "#30", "frase")),
         (r"debut|estadio|grandes ligas|fama|[íi]dolo", ("Cartel de Neón", "#34", "frase")),
         (r"venezuela|caracas|origen|familia|paciencia|silencio", ("Grabado Japonés", "#29", "frase")),
         (r"acus|denunci|investig|esc[áa]ndalo|demanda|polic[íi]a|misterio|nadie sabe", ("Cine Negro", "#35", "noir")),
         (r"guante de oro|premio|trofeo|cooperstown|sal[óo]n de la fama|leyenda|gloria|r[ée]cord", ("Vitral", "#17", "frase")),
         (r"ni[ñn]o|infancia|creci[óo]|naci[óo]|a los \d+ a[ñn]os|su madre|su padre|sue[ñn]o", ("Origami", "#20", "frase"))]


def elegir(atlas, texto, usados, recientes, forzado=None):
    """Puntúa cada estilo según lo que dice la frase y lo ya usado. Devuelve (estilo, id, tipo, relleno)."""
    estilos = {r[1]: r for r in atlas.RELLENOS + NUEVOS + [e for _, e in TEMAS]}
    dato = atlas.detect_trigger(texto)
    if dato[1] in CON_PLANTILLA:
        estilos[dato[1]] = dato[:3]
    if forzado:
        e = estilos.get(forzado) or next(((r[0], r[1], r[2]) for r in atlas.TRIGGER_TABLE if r[1] == forzado), None)
        if e:
            return (*e, not (dato[1] == forzado))

    def puntos(aid):
        p = 4.0 if dato[1] == aid else 0.0
        p += sum(3.0 for patron, e in TEMAS if e[1] == aid and re.search(patron, texto, re.I))
        return p - 1.2 * usados[aid]

    def permitido(aid):
        if aid not in CON_PLANTILLA or aid in recientes[-4:]:
            return False
        if aid == "#26":        # el diario solo para noticias de verdad y con tope
            return bool(re.search(NOTICIA, texto, re.I)) and usados[aid] < MAX_DIARIO
        return True

    aid = max((a for a in estilos if permitido(a)), key=puntos)
    return (*estilos[aid], not (dato[1] == aid))


def agregar(carpeta, segmentos, hasta=None):
    """Recibe los segmentos de /pipeline y devuelve la lista con los planos incluidos."""
    carpeta = Path(carpeta).resolve()
    sys.path.insert(0, str(AQUI))
    argv, sys.argv = sys.argv, [sys.argv[0], str(carpeta)]     # el módulo lee argv al importarse
    import generar_timeline_atlas as atlas
    sys.argv = argv
    entradas = atlas.parse_srt(str(carpeta / f"{carpeta.name}.srt"))
    todas = atlas.palabras(entradas)
    hasta = min(hasta or entradas[-1]["end"], entradas[-1]["end"])
    fin_frase = (".", "?", "!", "…")

    # titulares y ajustes redactados a mano en una corrida anterior
    previo = carpeta / "05-montaje" / "timeline.json"
    viejos = json.loads(previo.read_text())["visual_timeline"] if previo.exists() else []
    ajustes = {s["covers_text"]: {k: s[k] for k in AJUSTES if k in s} for s in viejos}

    # decisiones de quien leyó el guion (Claude en /pipeline): mandan sobre las reglas
    archivo = carpeta / "05-montaje" / "planos_elegidos.json"
    elegidos = json.loads(archivo.read_text()) if archivo.exists() else {}

    # los planos que /pipeline marca sin estilo del Atlas conservan su momento (trigger) y reciben estilo
    anclas = sorted(s["start_seconds"] for s in segmentos
                    if s.get("type") == "plano_animado" and not s.get("atlas_id"))
    base = [s for s in segmentos if not (s.get("type") == "plano_animado" and not s.get("atlas_id"))]

    huecos = []

    def medir():
        huecos.clear()
        t = 0.0
        for s in sorted(base, key=lambda s: s["start_seconds"]):
            if s["start_seconds"] > t:
                huecos.append((t, min(s["start_seconds"], hasta)))
            t = max(t, s["end_seconds"])
        if t < hasta:
            huecos.append((t, hasta))
    medir()

    def arranques(desde, limite):
        """Comienzos de frase (o, si no hay cerca, de palabra) donde puede empezar un plano."""
        frase, palabra, abre = [], [], True
        for a, _, w in todas:
            if desde - 0.05 <= a <= limite:
                (frase if abre else palabra).append(a)
            abre = w.rstrip('"”').endswith(fin_frase)
        cerca = [a for a in frase if a <= desde + 3.0]         # no saltar demasiado por esperar el punto
        return cerca or palabra or frase

    def final(desde, limite, maximo=MAXIMO):
        tope = min(desde + maximo, limite)
        rango = [(b, w.rstrip('"”')) for _, b, w in todas if desde + MINIMO <= b <= tope]
        for signos in (fin_frase, (",", ";", ":")):
            cortes = [b for b, w in rango if w.endswith(signos)]
            if cortes:
                return cortes[-1]
        return min(desde + min(8.0, maximo), limite)

    def tramo(desde, maximo=MAXIMO):
        """(inicio, fin) de un plano que empieza en 'desde' o poco después, sin pisar un Flow."""
        for a, b in huecos:
            if b - max(a, desde) < MINIMO:
                continue
            ini = next(iter(arranques(max(a, desde), b - MINIMO)), None)
            if ini is not None:
                return ini, final(ini, b, maximo)
        return None

    def llenar(minuto, puestos, maximo, aire, repartir):
        """Completa un minuto hasta POR_MINUTO planos sin pisar los ya puestos."""
        puestos = list(puestos)
        t = minuto * 60.0
        while t < (minuto + 1) * 60 and sum(int(x // 60) == minuto for x, _ in puestos) < POR_MINUTO:
            nuevo = tramo(t, maximo)
            if not nuevo or nuevo[0] >= (minuto + 1) * 60:
                break
            choque = [y for x, y in puestos if nuevo[0] < y + aire and x < nuevo[1] + aire]
            if choque:
                t = max(t + 0.5, max(choque) + aire)
                continue
            puestos.append(nuevo)
            t = nuevo[1] + aire
            if repartir:
                n = sum(int(x // 60) == minuto for x, _ in puestos)
                t = max(t, minuto * 60.0 + n * CADA)
        return puestos

    tramos = []
    for ancla in anclas:                                        # primero los triggers de /pipeline
        t = tramo(ancla)
        if t and t[0] - ancla <= 8.0 and all(t[1] + AIRE <= x or t[0] >= y + AIRE for x, y in tramos):
            tramos.append(t)

    def completar(minuto, cuota):
        # de lo más holgado a lo más apretado: primero planos largos y repartidos
        intentos = [llenar(minuto, tramos, mx, aire, rep)
                    for mx, aire in ((10, AIRE), (8, AIRE), (6.5, 3.0), (5.5, 2.0))
                    for rep in (True, False)]
        return next((i for i in intentos if cuenta(i, minuto) >= cuota), max(intentos, key=lambda i: cuenta(i, minuto)))

    cuenta = lambda ts, minuto: sum(int(x // 60) == minuto for x, _ in ts)
    cortos, cedidos = [], []
    for minuto in range(int(hasta // 60) + 1):
        cuota = round(min(60.0, hasta - minuto * 60) / CADA)
        mejor = completar(minuto, cuota)
        # los planos mandan: si no caben, se quita el Flow que más sitio libera
        while cuenta(mejor, minuto) < cuota:
            opciones = []
            for f in [f for f in base if f.get("type") != "plano_animado"
                      and f["end_seconds"] > minuto * 60 and f["start_seconds"] < (minuto + 1) * 60]:
                base.remove(f)
                medir()
                prueba = completar(minuto, cuota)
                libre = sum(max(0, min(b, (minuto + 1) * 60) - max(a, minuto * 60)) for a, b in huecos)
                opciones.append((cuenta(prueba, minuto), libre, -f["start_seconds"], f, prueba))
                base.append(f)
                medir()
            if not opciones:
                break
            _, _, _, f, mejor = max(opciones, key=lambda o: o[:3])
            base.remove(f)
            medir()
            cedidos.append(f)
        tramos = mejor
        if cuenta(mejor, minuto) < cuota:
            cortos.append(f"{minuto}:00 ({cuenta(mejor, minuto)})")
    if cortos:
        print(f"  ⚠ minutos sin sitio para {POR_MINUTO} planos: {', '.join(cortos)}")
    if cedidos:
        print("  ↪ Flow que cedieron su sitio a un plano: "
              + ", ".join(f"{int(f['start_seconds'] // 60)}:{int(f['start_seconds'] % 60):02d}" for f in cedidos))

    nuevos, usados, recientes, ids = [], Counter(), [], {s["segment_id"] for s in base}
    for ini, fin in sorted(tramos):
        texto = atlas.get_covered_text(entradas, ini, fin)
        # por segundo de inicio, con 4 s de tolerancia (el hueco puede moverse entre corridas)
        cerca = min(elegidos, key=lambda k: abs(int(k) - ini), default=None)
        elegido = elegidos.pop(cerca) if cerca is not None and abs(int(cerca) - ini) <= 4 else {}
        estilo, aid, tipo, relleno = elegir(atlas, texto, usados, recientes, elegido.get("atlas_id"))
        extra = {} if relleno else atlas.extract_extra(tipo, texto)
        sid = 1000 + int(ini)                                   # estable entre corridas: no confunde renders
        while sid in ids:
            sid += 1
        ids.add(sid)
        seg = dict(segment_id=sid, type="plano_animado", source="remotion", origen="agregar_planos",
                   start_seconds=round(ini, 1), end_seconds=round(fin, 1),
                   duration=round(fin - ini, 2), covers_text=texto, plano_tipo=tipo,
                   atlas_style=estilo, atlas_id=aid, relleno=relleno,
                   ia_prompt=atlas.gen_prompt(tipo, estilo, aid, texto, extra),
                   scene_description_es=f"[{estilo} {aid}] {texto[:100]}")
        if tipo == "propiedad":
            seg["propiedad_location"] = extra.get("location", "")
        seg.update(ajustes.get(texto, {}))
        for clave in ("foto", "motivo"):
            if elegido.get(clave):
                seg[clave] = elegido[clave]
        if elegido.get("titular"):
            seg["periodico"] = {**seg.get("periodico", {}), "titular": elegido["titular"]}
        nuevos.append(seg)
        usados[aid] += 1
        recientes.append(aid)

    print(f"\n  🎞 planos animados: {len(nuevos)} ({len(nuevos) / (hasta / 60):.1f}/min), Flow sin cambios: {len(base)}")
    for estilo, n in Counter(s["atlas_style"] for s in nuevos).most_common():
        print(f"      {estilo}: {n}")
    for s in nuevos:
        if s["atlas_id"] == "#26" and not s.get("periodico", {}).get("titular"):
            print(f"      FALTA TITULAR seg {s['segment_id']}: {s['covers_text']}")
    return sorted(base + nuevos, key=lambda s: s["start_seconds"])
