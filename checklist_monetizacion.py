"""Candado antidesmonetización: si un punto no se cumple, no se avanza.
  python3 checklist_monetizacion.py <carpeta> --etapa guion    (antes de grabar la voz)
  python3 checklist_monetizacion.py <carpeta>                  (lo llama render.py antes de renderizar)
Sale con código 1 si algo falla."""
import json, pathlib, re, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
EMOCIONES = r"\[(awe|anger|affection|amusement|curiosity|pain|sadness|joy|fear|contempt|desire|confusion)\]"
PROHIBIDAS = r"increíble|impactante|brutal|loquísimo|alucinante|tremendo|fascinante|sorprendente|épico|extraordinario"
LLM = (r"cabe destacar|es de resaltar|en el contexto de|de manera significativa|a lo largo de su trayectoria|el cual|lo cual|en dicho|"
       r"papel (?:crucial|fundamental)|huella imborrable|un antes y un después|aquí es donde todo")
COLOQUIAL = r"lo que pasa es que|lo que llama la atención|en ese entonces|pa' ese tiempo|le fue de maravilla|y mira que|lo que nadie esperaba|ahí fue cuando"


def revisar(carpeta, etapa="render"):
    """Devuelve [(punto, cumple, detalle)]."""
    c = pathlib.Path(carpeta).resolve()
    leer = lambda p: p.read_text(encoding="utf-8") if p.exists() else ""
    meta = json.loads(leer(c / "metadata.json") or "{}")
    guion = leer(c / f"{c.name}.txt")
    if not guion:
        return [("Guion", False, f"no existe {c.name}.txt")]
    n = lambda patron, t=guion: len(re.findall(patron, t, re.I))
    editorial = max(n(r"\[EDITORIAL\]"), n(r"EDITORIAL", leer(c / "guion_marcado.md")))
    minimo = 2 if str(meta.get("arco")) == "8" else 3     # el arco 8 es periodístico: mínimo 2 (skill /pipeline)
    out = [(f"Comentarios editoriales (mín. {minimo})", editorial >= minimo, str(editorial)),
           ("Etiquetas de emoción (mín. 5)", n(EMOCIONES) >= 5, str(n(EMOCIONES))),
           ("Sin palabras prohibidas al arrancar", n(PROHIBIDAS, guion[:500]) == 0, str(n(PROHIBIDAS, guion[:500]))),
           ("Frases de IA (máx. 3)", n(LLM) <= 3, str(n(LLM))),
           ("Frases coloquiales (mín. 3)", n(COLOQUIAL) >= 3, str(n(COLOQUIAL)))]
    aviso = r"una aclaraci[oó]n antes|antes de seguir, una aclaraci|no vas a encontrar aqu[ií] rumores|todo lo que (?:est[eé]|sea) [^.]{0,40}lo voy a decir como"
    out.append(("Sin párrafo de aclaración sobre fuentes", n(aviso) == 0, str(n(aviso))))
    if not (c / f"{c.name}.mp3").exists():     # antes de grabar, en todos los arcos; tu párrafo de opinión no cuenta
        narrador = " ".join(guion.split()).replace(" ".join(leer(c / "opinion.md").split()) or "\0", " ")
        notas = re.findall(r"\bno (?:he |hemos )?(?:encontr[éeamo]+\w*|podido (?:confirmar|verificar|comprobar))|\byo no he visto|\bno encontr[éeamo]\w*|"
                           r"\bno hay (?:hechos nuevos|evidencia concluyente|un puente documentado|un (?:solo )?documento|informaci[oó]n suficiente)|\b(?:no|s[ií]) (?:se (?:ha |pudo )?)?confirm(?:ó|ado)\b|\bno (?:hay|se (?:encuentran|tienen)) (?:datos|pruebas)\b|\bhay que ser justos?\b|\bnadie puede juzgar\b", narrador, re.I)
        out.append(("El guion no narra la investigación («se rumora» o se quita)", not notas, ", ".join(sorted(set(notas))[:4]) or "0"))
        dudas = len(re.findall(r"\b(?:condicional|verific\w+|confirm\w+|desmentid\w+|sin pruebas?|no está probado|documentos?|se desconoce)\b", narrador, re.I))
        out.append(("Cuenta una historia, no una verificación (máx. 6 dudas)", dudas <= 6, str(dudas)))
    voz = " ".join(re.sub(r"\[[^\]]*\]", " ", guion).split())
    detalle = (r"\d|\b(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|lunes|martes|mi[eé]rcoles|jueves|viernes|"
               r"s[aá]bado|domingo|millones|mil|cien|d[oó]lares|pesos|de la (?:mañana|tarde|noche|madrugada))\b")
    out.append(("Arranca con un detalle concreto (fecha, hora o cifra)", bool(re.search(detalle, voz[:250], re.I)), "primeras líneas"))
    promesa = r"en este video|vas a (?:saber|ver|escuchar|descubrir|conocer)|vamos a (?:revisar|ver|contar|repasar|descubrir)|te voy a (?:contar|mostrar)|al final"
    out.append(("Promete pronto qué se va a revelar", bool(re.search(promesa, voz[:900], re.I)), "primer minuto"))
    limpio = lambda t: " ".join(re.sub(r"\[[^\]]*\]", " ", t).split()).lower()
    opinion = limpio(leer(c / "opinion.md"))
    import opciones_video
    out.append(("Tu opinión dentro del guion", True, "apagada en este video") if not opciones_video.puesta(c, "opinion") else ("Tu opinión dentro del guion", bool(opinion) and any(f.strip()[:60] in limpio(guion) for f in re.split(r"(?<=\.)\s+", opinion) if len(f) > 40), "opinion.md"))

    cmd = [sys.executable, str(RAIZ / "historial.py"), "similitud", "--canal", meta.get("nicho") or __import__('nombres').nicho(c), "--arco", str(meta.get("arco", 1)),
           "--personaje", (meta.get("personaje") or c.name).replace("_", " ").title(), "--guion", str(c / f"{c.name}.txt"), "--carpeta", str(c)]
    for clave, opcion in (("hook", "--hook"), ("variante", "--variante"), ("titulo_formula", "--titulo"), ("pregunta", "--pregunta"), ("datos_clave", "--datos-clave")):
        if meta.get(clave):
            v = meta[clave]
            cmd += [opcion, "|".join(v) if isinstance(v, list) else str(v)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    motivos = [l.strip(" -") for l in r.stdout.split("NO pasa:")[-1].splitlines() if l.strip().startswith("-")] if r.returncode else []
    out.append(("Distinto de los videos anteriores", r.returncode == 0, "; ".join(motivos) or ("ok" if r.returncode == 0 else r.stderr[-200:])))

    import estructuras
    cumple, detalle = estructuras.revisar(c)
    out.append(("Estructura distinta en este canal", cumple, detalle))

    if etapa == "guion":
        import guion_biblioteca
        m = guion_biblioteca.muletillas(voz)
        out.append(("Sin muletillas de IA ni clichés de retención (máx. 2)", len(m) <= 2, ", ".join(sorted(set(m))) or "0"))

    if etapa == "render":
        import verificar_voz
        mp3 = c / f"{c.name}.mp3"
        if mp3.exists():
            malos = verificar_voz.revisar_tono(mp3)[1]
            out.append(("La voz no cambia a otra", not malos, "ok" if not malos else ", ".join(f"{a // 60}:{a % 60:02d}" for a, _ in malos)))
        subprocess.run([sys.executable, str(RAIZ / "creditos.py"), str(c)], capture_output=True, timeout=300)
        out.append(("Licencias de fotos guardadas", (c / "licencias.txt").exists(), "licencias.txt" if (c / "licencias.txt").exists() else "falta licencias.txt"))
    return out


CANALES_CON_CANDADO = ("riqueza", "futbol")   # los criterios salen de riqueza.md


def exigir_voz(carpeta):
    """Lo llaman los programas de voz: no se graba si el check list del guion no está en verde."""
    if __import__('nombres').nicho(carpeta) in CANALES_CON_CANDADO:
        exigir(carpeta, "guion")
        import estructuras
        estructuras.guardar(carpeta)   # queda en el historial al pasar el check list


def exigir(carpeta, etapa="render"):
    filas = revisar(carpeta, etapa)
    print("CHECK LIST ANTIDESMONETIZACIÓN")
    for punto, ok, detalle in filas:
        print(f"  {'✅' if ok else '❌'} {punto}: {detalle}")
    fallan = sum(not ok for _p, ok, _d in filas)
    meta = pathlib.Path(carpeta).resolve() / "metadata.json"
    exento = json.loads(meta.read_text(encoding="utf-8")).get("checklist_exento") if meta.exists() else None
    if fallan and exento:   # solo por orden del usuario, para un video concreto
        print(f"⚠ {fallan} punto(s) sin cumplir; se avanza por orden tuya: {exento}")
        return
    if fallan:
        sys.exit(f"⛔ NO SE AVANZA: {fallan} punto(s) sin cumplir.")


if __name__ == "__main__":
    exigir(sys.argv[1], "guion" if "guion" in sys.argv[2:] else "render")
