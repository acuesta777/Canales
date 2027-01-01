"""checklist_arco.py — ¿Está un arco completo? Comprueba en el código y en su archivo todo lo que un arco necesita; no depende de la memoria de nadie.
  python3 checklist_arco.py 14        un arco
  python3 checklist_arco.py           tabla de todos
Se ve en http://localhost:5097/validar-arco. Un arco NUEVO (14 en adelante) con un ❌ no deja proponer la estructura: motor_web.estructura() lo frena.
Si mañana se agrega otra tabla por arco, se agrega aquí su fila."""
import difflib, itertools, pathlib, re, sys

RAIZ = pathlib.Path(__file__).resolve().parent
ARCHIVOS = pathlib.Path.home() / ".claude" / "skills" / "pipeline" / "arcos"
DESDE = 14      # del 14 en adelante el check list frena; los de antes solo avisan (ya estaban en uso)


def ordenes(texto):
    """{variante: [bloques]} de la tabla «| A | idea | Uno → Dos → … |»."""
    return {m[0]: [x.strip() for x in m[1].split("→")] for m in re.findall(r"^\|\s*([A-EXY])\s*\|[^|]*\|([^|\n]*→[^|\n]*)\|", texto, re.M)}



def revisar(arco):
    """[(grupo, punto, '✅'|'❌'|'⚠️', detalle, cómo se arregla)]"""
    import animaciones, arcos_fichas, checklist_monetizacion, estructuras, freno_emocion, historial, motor_web, reglas_gancho, reglas_triggers
    n = str(arco).split(" ")[0]
    f = ARCHIVOS / f"arco_{n}.md"
    txt = f.read_text(encoding="utf-8") if f.exists() else ""
    filas = []

    def fila(grupo, punto, ok, detalle, arreglo="", aviso=False):
        filas.append((grupo, punto, "✅" if ok else "⚠️" if aviso else "❌", detalle, "" if ok else arreglo))

    g = "Guion"
    nombre = animaciones.ARCOS.get(n) or arcos_fichas.de(n).get("nombre")
    fila(g, "Nombre en el menú", bool(nombre), nombre or "no está", "ponerle nombre en «Validar arco»")
    fila(g, "Archivo con bloques y reglas", len(txt) > 1500 and "|" in txt, f"arco_{n}.md, {len(txt):,} caracteres", "redactar los bloques del arco")
    minutos = int(arcos_fichas.minutos(n) or animaciones.MINUTOS.get(n) or 0)
    fila(g, "Duración propia", bool(minutos), f"{minutos} min" if minutos else "usa 24 min por defecto", "medir referentes y aplicar la duración")
    rango = historial.RANGOS_CHARS.get(n)
    fila(g, "Rango de largo para variar entre videos", bool(rango) and rango[0] <= minutos * 1000 <= rango[1],
         f"{rango[0]:,} a {rango[1]:,}; el selector pide {minutos * 1000:,}" if rango else "sin rango", "ponerlo en historial.py → RANGOS_CHARS y que contenga la duración", aviso=int(n) < DESDE if n.isdigit() else False)
    tipo = reglas_gancho.tipo(n)
    fila(g, "Forma de abrir (gancho)", bool(tipo), (reglas_gancho.TIPOS.get(tipo) or {}).get("nombre", "sin regla"), "decidir cómo abre: reglas_gancho.py → ARCO_TIPO")
    v = reglas_gancho.verificar(n, "Texto de prueba. " * 300) if tipo else None
    fila(g, "El gancho se comprueba solo", bool(v) and v[0] in "✅❌", "sí" if v and v[0] in "✅❌" else "nadie lo mide", "escribir su verificador en reglas_gancho.verificar()", aviso=True)
    fila(g, "El cierre se comprueba solo", bool(reglas_gancho.cierre_fila(n, "Texto de prueba. " * 300)), "sí" if reglas_gancho.cierre_fila(n, "Texto de prueba. " * 300) else "nadie lo mide",
         "agregar su cierre en reglas_gancho.cierre_fila()", aviso=True)

    g = "No repetirse"
    o = ordenes(txt)
    fila(g, "Varios órdenes de bloques (mín. 3)", len(o) >= 3, f"{len(o)} variantes" if o else "no encuentro la tabla de órdenes en su archivo", "agregar al archivo la tabla de variantes A a E",
         aviso=int(n) < DESDE if n.isdigit() else False)
    if len(o) >= 2:
        sm = lambda a, b: difflib.SequenceMatcher(None, [estructuras._tipo(x) for x in o[a]], [estructuras._tipo(x) for x in o[b]], autojunk=False).ratio()
        peor = max(((max(sm(a, b), sm(b, a)), a, b) for a, b in itertools.combinations(o, 2)))
        fila(g, "Los órdenes son distintos de verdad", peor[0] < estructuras.TOPE, f"los más parecidos, {peor[1]} y {peor[2]}: {peor[0]:.0%} (tope {estructuras.TOPE:.0%})", "mover o cambiar bloques en esas dos variantes")
    hooks = re.search(r"\|\s*Hook\s*\|", txt, re.I) or len(set(re.findall(r"hook[s]?\s*(?:tipo\s*)?[«\"]?([A-E]|D[1-3])\b", txt, re.I))) >= 3
    fila(g, "Varias formas de abrir explicadas", bool(hooks), "sí" if hooks else "no dice cómo cambia la apertura", "agregar la tabla de hooks A a E", aviso=int(n) < DESDE if n.isdigit() else False)
    a = {"arco": n, "hook_tipo": "A", "variante_orden": "A", "titulo_formula": "T1", "datos_clave": ["uno dato distinto"]}
    igual, otro = historial.similitud_videos({**a, "datos_clave": ["nada comun aqui"]}, a)[0], historial.similitud_videos({**a, "hook_tipo": "B", "variante_orden": "B", "datos_clave": ["nada comun aqui"]}, a)[0]
    fila(g, "El historial distingue repetido de nuevo", igual > 0.70 and otro <= 0.50, f"misma fórmula {igual:.0%} (frena al segundo seguido); con otro orden y otro hook {otro:.0%} (pasa hasta al tercero)", "revisar historial.similitud_videos")
    import inspect
    fila(g, "El historial ve los videos hechos en la app", hasattr(historial, "con_los_de_la_app") and "formula=" in inspect.getsource(estructuras.guardar), "orden, hook, título, datos y pregunta", "revisar historial.con_los_de_la_app")

    g = "Antidesmonetización"
    malas = [q for q in re.findall(r"«([^»]{8,})»", txt) if re.search(checklist_monetizacion.NOTAS, q, re.I) and "nunca" not in txt[max(0, txt.index(q) - 60):txt.index(q)].lower()]
    fila(g, "Sus frases modelo pasan el check list", not malas, "ninguna choca" if not malas else "choca: " + "; ".join(malas[:3]), "cambiar esas frases en el archivo del arco")
    fila(g, "Comentarios editoriales pedidos", "EDITORIAL" in txt or "editorial" in motor_web.reglas(n).lower(), "en su archivo" if "EDITORIAL" in txt else "en el manual común", "pedir mínimo 3 marcas [EDITORIAL]")
    fila(g, "Tono decidido (neutro o sensible)", n in freno_emocion.TONO_ARCO or n in freno_emocion.ARCOS_NEUTROS, freno_emocion.TONO_ARCO.get(n) or ("neutro" if n in freno_emocion.ARCOS_NEUTROS else "sin decidir"),
         "decidirlo en freno_emocion.py")
    hechos = re.search(r"invent|con fuente|fuentes?\b|ficci[oó]n|rumor", txt, re.I)
    fila(g, "Regla sobre hechos, fuentes o rumores", bool(hechos), "sí" if hechos else "no lo dice", "decir qué se puede afirmar y cómo se citan las fuentes", aviso=int(n) < DESDE if n.isdigit() else False)

    g = "Imagen y montaje"
    conf = n in reglas_triggers.CONFIRMADOS
    fila(g, "Imágenes de Flow decididas por ti", conf, ", ".join(sorted(reglas_triggers.flow(n))) if conf else "provisionales, sin tu confirmación", "preguntarte qué va con Flow y ponerlo en reglas_triggers.py")
    fuera = reglas_triggers.flow(n) - reglas_triggers.validos(n)
    raros = [t for t in reglas_triggers.flow(n) if "_" in t and t not in reglas_triggers.EXPLICA] if conf else []
    fila(g, "La IA entiende cada tipo de Flow", not fuera and not raros, "sí" if not fuera and not raros else ", ".join(sorted(fuera) + raros), "explicarlos en reglas_triggers.py → EXPLICA")
    gen = motor_web.GENERADORES.get(n)
    prog = "timeline_nuevo.py" if conf else f"generar_timeline_{gen}.py"
    fila(g, "Programa de línea de tiempo", bool(gen) and (RAIZ / prog).exists(), prog if gen else "ninguno: Armar se detendría", "agregarlo en motor_web.py → GENERADORES")
    fila(g, "Planos animados conectados", n in animaciones.CONECTADOS or conf, "sí" if n in animaciones.CONECTADOS or conf else "no pasa por el cierre común", "agregarlo en animaciones.py → CONECTADOS", aviso=int(n) < DESDE if n.isdigit() else False)
    return filas


# Lo que NO depende del arco: la app lo revisa en cada video, sea cual sea
EN_CADA_VIDEO = [
    ("Estructura (4.1)", "Orden de bloques, hook, título, datos y pregunta contra el historial. Frena si se parece demasiado."),
    ("Ángulo (2.3)", "Si ya contaste a ese personaje, avisa y pide otra pregunta y hechos nuevos."),
    ("Hechos (5.2)", "Los datos se validan sobre el guion final. Frena si cambió después."),
    ("Semáforo", "Largo, gancho, cierre, ritmo, frases de IA y frases repetidas de tus otros guiones. El largo frena; el estilo avisa."),
    ("Antes de la voz", "Check list antidesmonetización. Frena si falla en los nichos riqueza y futbol."),
    ("Antes del render", "El mismo check list y las licencias de las fotos."),
    ("Freno de emoción", "Avisa en el semáforo si hay demasiados videos sensibles seguidos. No frena."),
]


def faltan(arco):
    """Los puntos obligatorios sin cumplir (❌)."""
    return [f"{p}: {d}" for _g, p, e, d, _a in revisar(arco) if e == "❌"]


def freno(arco):
    """Texto de error si es un arco nuevo incompleto; '' si se puede seguir."""
    n = str(arco or "").split(" ")[0]
    if not n.isdigit() or int(n) < DESDE:
        return ""
    f = faltan(n)
    return f"El arco {n} está incompleto ({len(f)}): " + "; ".join(f) + ". Míralo en «Validar arco»." if f else ""


if __name__ == "__main__":
    import animaciones
    if len(sys.argv) > 1:
        grupo = ""
        for g, p, e, d, a in revisar(sys.argv[1]):
            if g != grupo:
                print(f"\n{g.upper()}"); grupo = g
            print(f"  {e} {p}: {d}" + (f"  → {a}" if a else ""))
        sys.exit(1 if faltan(sys.argv[1]) else 0)
    for n in sorted(set(animaciones.ARCOS) | {"4"}, key=int):
        r = revisar(n)
        print(f"Arco {n:>2}  ✅ {sum(x[2] == '✅' for x in r):>2}  ❌ {sum(x[2] == '❌' for x in r)}  ⚠️ {sum(x[2] == '⚠️' for x in r)}   " + "; ".join(x[1] for x in r if x[2] == "❌"))
