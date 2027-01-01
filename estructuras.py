"""Estructura (bloques) de cada video, guardada por canal en el historial (con copia en iCloud) para no repetirla.
Se lee de la tabla de <carpeta>/estructura.md:  | bloque | Título: detalle | caracteres |"""
import difflib, hashlib, json, pathlib, re
import historial

TOPE_PERSONA = 0.50   # otro video del MISMO personaje: bloques mucho más distintos, contra todos los que haya
TOPE = 0.80   # parecido del orden de bloques a partir del cual no se avanza
ULTIMOS = 4
TIPOS = (("gancho", "gancho|hook"), ("cierre", "cierre|cta|despedida"), ("resolucion", "resoluci|respuesta|revelaci"),
         ("drama", "drama|esc[aá]ndalo|pol[eé]mica|ca[ií]da|divorcio|tragedia"), ("origenes", "or[ií]gen|infancia|ni[ñn]ez|comienzo"),
         ("casas", "casa|mansi|propiedad|rancho|finca"), ("autos", "auto|carro|veh[ií]culo|colecci"), ("ingresos", "ingreso|contrato|salario|sueldo|negocio"),
         ("fortuna", "fortuna|patrimonio|cifra|dinero"), ("familia", "vida personal|familia|hijo|pareja|matrimonio|amor"),
         ("carrera", "carrera|gloria|[eé]xito|triunfo|debut"), ("hoy", "hoy|actual|ahora"))


def _tipo(texto):
    titulo = texto.split(":")[0].lower()
    return next((t for t, patron in TIPOS if re.search(patron, titulo)), titulo.strip())


def leer(carpeta):
    f = pathlib.Path(carpeta) / "estructura.md"
    if not f.exists():
        return []
    filas = re.findall(r"^\|\s*[^|]+\|\s*([^|]+?)\s*\|\s*([\d.,]+)\s*\|\s*$", f.read_text(encoding="utf-8"), re.M)
    return [{"tipo": _tipo(t), "titulo": t.split(":")[0].strip(), "chars": int(re.sub(r"\D", "", n))} for t, n in filas]


BIBLIOTECA = pathlib.Path.home() / ".claude/skills/prompt-guion/datos/biblioteca.json"
MINUTOS = 21   # duración mínima del video: solo sirven las estructuras que llegan hasta ahí


def biblioteca(minutos=MINUTOS):
    """Las estructuras de Prompt Guion que aguantan un video largo (complemento del arco, no lo reemplaza)."""
    if not BIBLIOTECA.exists():
        return []
    todas = json.loads(BIBLIOTECA.read_text(encoding="utf-8"))["estructuras"]
    return [e for e in todas if max(map(int, re.findall(r"\d+", e["duracion_recomendada"]))) >= minutos]


def base_de(carpeta, etiqueta="Estructura"):
    f = pathlib.Path(carpeta) / "estructura.md"
    m = re.search(etiqueta + r" base:\s*([\w-]+)", f.read_text(encoding="utf-8"), re.M) if f.exists() else None
    return m.group(1) if m else ""


def propuestas(carpeta, n=3):
    """Las n que hace más tiempo no usa el canal (las nunca usadas primero; el orden cambia según el video)."""
    c = pathlib.Path(carpeta).resolve()
    canal, yo = canal_de(c), f"{c.parent.name}/{c.name}"
    usadas = [e.get("base") for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo]
    ultima = {b: i for i, b in enumerate(usadas) if b}
    meta = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    orden = sorted(biblioteca(int(meta.get("video_prueba") or MINUTOS)), key=lambda e: (ultima.get(e["id"], -1), hashlib.md5((yo + e["id"]).encode()).hexdigest()))
    lineas = ["\nEstructuras de Prompt Guion para este video (elegir UNA; el arco sigue decidiendo el contenido):"]
    for e in orden[:n]:
        lineas.append(f"- {e['id']} · {e['nombre']} ({e['duracion_recomendada']}): {e['en_una_linea']}")
        lineas += [f"    {b['pct']:>3}% {b['funcion']}: {b['que_pasa']}" for b in e["beats"]]
    return "\n".join(lineas)


def canal_de(carpeta):
    c = pathlib.Path(carpeta).resolve()
    meta = c / "metadata.json"
    m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    return (m.get("canal_yt") or m.get("nicho") or __import__('nombres').nicho(c)).strip().lower()


def _codigo(canal):
    try:
        import canales_web
        return canales_web.codigo(canal)
    except Exception:
        return None


def guardar(carpeta):
    c = pathlib.Path(carpeta).resolve()
    bloques = leer(c)
    if not bloques:
        return False
    if c.name.endswith("_cola"):   # copia para comparar la cola: es el mismo video, no entra al historial
        return True
    if (c / "metadata.json").exists() and json.loads((c / "metadata.json").read_text(encoding="utf-8")).get("prueba_corta"):
        return True          # prueba del proceso: no ensucia el historial del canal
    data = historial.cargar()
    lista = [e for e in data.get("estructuras", []) if e["video"] != f"{c.parent.name}/{c.name}"]
    lista.append({"video": f"{c.parent.name}/{c.name}", "canal": canal_de(c), "codigo_canal": _codigo(canal_de(c)), "fecha": str(historial.date.today()), "base": base_de(c), "gancho": base_de(c, "Gancho"), "cierre": base_de(c, "Cierre"), "bloques": bloques})
    pasar_a_metadata(c)
    meta = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    lista[-1].update({k: meta[k] for k in ("variante_arco8", "titulo_formula") if meta.get(k)}, nicho=meta.get("nicho") or __import__('nombres').nicho(c),
                     formula={k: meta[k] for k in ("arco", "personaje", "hook", "variante_orden", "titulo_formula", "datos_clave", "pregunta") if meta.get(k)})     # aunque se borre la carpeta, el historial recuerda la fórmula
    data["estructuras"] = lista
    historial.guardar(data)
    return True


def pasar_a_metadata(carpeta):
    """Lo aprobado en 4.1 (estructura.md: 'variante D ..., hook C, título T3') y la pregunta del ángulo (angulo.md: 'Principal: ...')
    pasan a metadata.json, que es lo que lee el historial. Sin esto quedan solo en texto y los próximos videos no saben qué se usó."""
    c = pathlib.Path(carpeta)
    meta_p = c / "metadata.json"
    if not meta_p.exists():
        return {}
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    est = (c / "estructura.md").read_text(encoding="utf-8") if (c / "estructura.md").exists() else ""
    cab = est.splitlines()[0] if est else ""
    nuevos = {}
    for clave, patron in (("variante_orden", r"variante\s+([A-E])\b"), ("hook", r"hook\s+([A-E])\b"), ("titulo_formula", r"t[ií]tulo\s+(T[1-5]|A8-?\w+)\b"), ("variante_arco8", r"variante\s+([XY])\b")):
        m = re.search(patron, cab, re.I)
        if m and not meta.get(clave):
            nuevos[clave] = m.group(1).upper()
    ang = (c / "angulo.md").read_text(encoding="utf-8") if (c / "angulo.md").exists() else ""
    m = re.search(r"^Principal:\s*(.+)$", ang, re.M)
    if m and not meta.get("pregunta"):
        nuevos["pregunta"] = m.group(1).strip().strip('".')
    if nuevos:
        meta.update(nuevos)
        meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return nuevos


def persona(video):
    """«riqueza/juan_gabriel_v3» → «juan_gabriel»."""
    return re.sub(r"(_v\d+|_arco\d+|_integrado|_c\d{4}\w*)+$", "", video.split("/")[-1])


def del_mismo(canal, yo):
    return [e for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo and persona(e["video"]) == persona(yo)]


def revisar(carpeta):
    """(cumple, detalle) contra los últimos videos del mismo canal."""
    c = pathlib.Path(carpeta).resolve()
    nuevo = [b["tipo"] for b in leer(c)]
    if not nuevo:
        return False, "falta estructura.md con la tabla de bloques"
    canal, yo = canal_de(c), f"{c.parent.name}/{c.name.removesuffix('_cola')}"   # la copia de prueba es el mismo video
    previos = [e for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo][-ULTIMOS:]
    for e in del_mismo(canal, yo):
        p = difflib.SequenceMatcher(None, nuevo, [b["tipo"] for b in e["bloques"]], autojunk=False).ratio()
        if p >= TOPE_PERSONA:
            return False, f"mismo personaje: {p:.0%} igual a {e['video']} (tope {TOPE_PERSONA:.0%})"
    if not previos:
        return True, "primer video guardado de este canal"
    parecido = lambda e: difflib.SequenceMatcher(None, nuevo, [b["tipo"] for b in e["bloques"]], autojunk=False).ratio()
    peor = max(previos, key=parecido)
    p = parecido(peor)
    return p < TOPE, f"{p:.0%} igual a {peor['video']} (tope {TOPE:.0%})"


def anotar_duracion(carpeta, segundos):
    """Guarda en el historial cuánto duró el audio (lo llama srt_single.py, después de la voz)."""
    c = pathlib.Path(carpeta).resolve()
    data = historial.cargar()
    for e in data.get("estructuras", []):
        if e["video"] == f"{c.parent.name}/{c.name}":
            e["duracion_s"] = int(round(segundos))
            historial.guardar(data)
            return True
    return False


def duracion_sugerida(canal, minimo=21, maximo=30):
    """Minutos al azar dentro del rango, lejos (2 min o más) de los últimos videos del canal. → (minutos, anteriores)."""
    import random
    previos = [e for e in historial.cargar().get("estructuras", []) if e["canal"].lower() == canal.lower()][-ULTIMOS:]
    usados = [round(e["duracion_s"] / 60 if e.get("duracion_s") else sum(b["chars"] for b in e["bloques"]) / 1000) for e in previos]
    libres = [m for m in range(minimo, maximo + 1) if all(abs(m - u) >= 2 for u in usados)]
    if not libres:      # el canal ya cubrió todo el rango: la más alejada de la última
        libres = [max(range(minimo, maximo + 1), key=lambda m: abs(m - usados[-1]))]
    return random.choice(libres), usados


def anteriores(carpeta):
    """Lo que hay que leer ANTES de proponer la estructura nueva."""
    c = pathlib.Path(carpeta).resolve()
    canal, yo = canal_de(c), f"{c.parent.name}/{c.name}"
    previos = [e for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo][-ULTIMOS:]
    previos = [e for e in del_mismo(canal, yo) if e not in previos] + previos
    if not previos:
        return f"Canal '{canal}': no hay estructuras guardadas todavía."
    lineas = [f"Canal '{canal}': {len(previos)} estructuras a evitar. La nueva ordena los bloques de otra forma (parecido menor a {TOPE:.0%}; "
              f"si es el mismo personaje, menor a {TOPE_PERSONA:.0%} y con otros temas en cada bloque)."]
    for e in previos:
        total = sum(b["chars"] for b in e["bloques"]) or 1
        lineas.append(f"- {e['fecha']} {e['video']}: " + " → ".join(f"{b['titulo']} {b['chars'] * 100 // total}%" for b in e["bloques"]))
    return "\n".join(lineas)


if __name__ == "__main__":
    # python3 estructuras.py <carpeta>            → muestra las anteriores del canal y propone (antes de elegir, 4.1)
    # python3 estructuras.py <carpeta> --guardar  → EN CUANTO el usuario aprueba la estructura: graba bloques, variante, hook, título y pregunta
    import sys
    if "--guardar" in sys.argv[2:]:
        print("✓ Estructura y datos de uso guardados en el historial y en metadata.json" if guardar(sys.argv[1])
              else "⛔ No hay tabla de bloques en estructura.md: no se guardó")
    else:
        print(anteriores(sys.argv[1]))
        print(propuestas(sys.argv[1]))
