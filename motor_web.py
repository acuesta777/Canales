"""El /pipeline desde «Crear video»: mismos archivos de reglas y mismos programas, con botones.
Pasos conectados: 4.1 estructura (proponer y aprobar) · 5.1 guion (lee el arco y riqueza.md) · 6.1 voz (con su check list)."""
import json, os, pathlib, re, subprocess, sys, threading, time

from flask import abort, jsonify, request, send_file

import escritor_guion
import historial
import pasos
import pasos_web
import proyectos_web

RAIZ = pathlib.Path(__file__).resolve().parent
ARCOS = pathlib.Path.home() / ".claude" / "skills" / "pipeline" / "arcos"
voz = {}      # carpeta -> {"ocupado", "log"}


SKILL = pathlib.Path.home() / ".claude/skills/pipeline/SKILL.md"
# Secciones del /pipeline que mandan sobre cómo se escribe. Se leen en vivo: un cambio allí vale aquí.
SECCIONES = ("LEER PRIMERO", "DURACIÓN Y REFERENCIA ANTES DE ESCRIBIR", "UNA VOZ FIJA", "Gancho y relato", "Pedidos (CTA)", "PASO 2 —",
             "PASO 2d", "PASO 3 —", "PASO 3a", "PASO 3b —", "PASO 3b-bis", "PASO 3c", "Reglas críticas")


def reglas_pipeline():
    if not SKILL.exists():
        return ""
    partes = re.split(r"(?m)^(?=## )", SKILL.read_text(encoding="utf-8"))
    return "".join(p for p in partes if p.startswith("## ") and any(s in p.split("\n", 1)[0] for s in SECCIONES))


def reglas(arco):
    """El archivo del arco y el manual editorial: la misma fuente que usa /pipeline."""
    n = str(arco).split(" ")[0]
    partes = [ARCOS / f"arco_{n}.md", RAIZ / "riqueza.md"]
    texto = "\n\n".join(f"<{p.name}>\n{p.read_text(encoding='utf-8')}\n</{p.name}>" for p in partes if n.isdigit() and p.exists())
    return (f"<reglas-del-pipeline>\nSolo las reglas de redacción: los comandos, pausas y preguntas al usuario los maneja la página. La duración y los caracteres que se piden en este encargo mandan sobre cualquier cifra de estas reglas.\n"
            f"{reglas_pipeline()}\n</reglas-del-pipeline>\n\n{texto}")


def carpeta_de(pid):
    rel = (proyectos_web.leer(pid).get("carpeta") or {}).get("rel")
    return RAIZ / rel if rel else None


def aviso_arco(c, arco, propuesta):
    """«Te sugiero este orden porque ya hiciste uno de ese arco en este canal»: cuál fue y qué cambia."""
    import estructuras
    canal, yo, previos = estructuras.canal_de(c), f"{c.parent.name}/{c.name}", []
    for e in historial.cargar().get("estructuras", []):
        meta = RAIZ / e["video"] / "metadata.json"
        if e["canal"] == canal and e["video"] != yo and meta.exists():
            if str(json.loads(meta.read_text(encoding="utf-8")).get("arco")) == arco:
                previos.append(e)
    if not previos:
        return f"Es el primer video del arco {arco} guardado en este canal: no hay orden anterior que evitar."
    orden = lambda bloques: " → ".join(b["titulo"] for b in bloques)
    lineas = [f"⚠ Ya hiciste {len(previos)} video(s) del arco {arco} en este canal. Te sugiero este orden para no repetirlo:"]
    lineas += [f"• Antes ({e['fecha']}, {estructuras.persona(e['video']).replace('_', ' ')}): {orden(e['bloques'])}" for e in previos[-3:]]
    nuevos = re.findall(r"^\|\s*B\d+\s*\|\s*([^|:]+)", propuesta, re.M)
    lineas.append("• Ahora: " + " → ".join(x.strip() for x in nuevos))
    return "\n".join(lineas)


def estructura(pid):
    d = request.get_json() or {}
    if request.args.get("aprobar"):
        c, texto = carpeta_de(pid), d.get("texto", "").strip()
        if not c or "|" not in texto:
            return jsonify(error="Falta la tabla de bloques")
        (c / "estructura.md").write_text(texto + "\n", encoding="utf-8")
        campo = lambda nombre: next((l.split(":", 1)[1].strip() for l in texto.splitlines() if l.startswith(nombre + ":")), "")
        if "Arranque escrito:" not in texto or "Ficha del narrador" not in texto:
            return jsonify(error="Falta la ficha del narrador o el arranque escrito")
        if not (c / "angulo.md").exists():
            (c / "angulo.md").write_text(f"Principal: {campo('Pregunta central')}\n", encoding="utf-8")
        meta = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
        meta["datos_clave"] = [x.strip() for x in campo("Datos clave").split("|") if x.strip()]
        (c / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        import estructuras
        cumple, detalle = estructuras.revisar(c)
        if not cumple:
            return jsonify(error="Bloques demasiado parecidos, cámbialos o vuelve a proponer: " + detalle)
        r = subprocess.run([sys.executable, str(RAIZ / "estructuras.py"), str(c), "--guardar"], cwd=RAIZ, capture_output=True, text=True, timeout=300)
        if r.returncode:
            return jsonify(error=(r.stderr or r.stdout)[-300:])
        canal = (proyectos_web.leer(pid).get("estado") or {}).get("canal", "")
        ficha = next((l for l in texto.splitlines() if l.startswith("Ficha del narrador")), "")
        if canal and ficha and not pasos_web.narrador(canal).exists():
            pasos_web.NARRADORES.mkdir(parents=True, exist_ok=True)
            pasos_web.narrador(canal).write_text(ficha + "\n", encoding="utf-8")
        cab = texto.splitlines()[0]
        m = re.search(r"hook\s+([A-E]).*?", cab, re.I), re.search(r"variante\s+([A-E])", cab, re.I), re.search(r"t[ií]tulo\s+(T[1-5])", cab, re.I)
        parecido = ""
        if all(m):
            arco = str((proyectos_web.leer(pid).get("estado") or {}).get("arco", "")).split(" ")[0]
            codigo, salida = pasos_web._run(["historial.py", "similitud", "--canal", __import__('nombres').nicho(c), "--arco", arco, "--hook", m[0][1],
                                             "--variante", m[1][1], "--titulo", m[2][1], "--datos-clave", "|".join(meta["datos_clave"]), "--carpeta", str(c)])
            if codigo:
                return jsonify(error="Se parece demasiado a los últimos del canal, cambia hook/variante/título:\n" + salida[-600:])
        pasos_web.marcar(c, "4.1")
        return jsonify(error="")
    try:
        proyectos_web.guardar(pid, "estado", d["estado"])
        import checklist_arco
        if (falta := checklist_arco.freno(d["estado"].get("arco"))):      # un arco nuevo a medias no empieza a escribir
            return jsonify(error=falta)
        c = RAIZ / proyectos_web.carpeta(pid)
        e = d["estado"]
        pasos_web.datos_iniciales(c, e)
        pasos_web.historial_solo(c, e)
        previas = subprocess.run([sys.executable, str(RAIZ / "estructuras.py"), str(c)], cwd=RAIZ, capture_output=True, text=True, timeout=300).stdout
        pide = (f"{reglas(e.get('arco'))}\n\nEstructuras ya usadas y propuestas para este video:\n{previas}\n\n"
                f"Personaje: {e.get('personaje')}\nArco: {e.get('arco')}\nÁngulo pedido: {e.get('doc') or 'libre'}\n"
                f"Duración: {escritor_guion.minutos_de(e)} minutos (unos {escritor_guion.minutos_de(e) * 900} caracteres en total).\n\n"
                "Propón la estructura en este formato EXACTO y nada más:\n"
                "variante <A-E>, hook <A-E>, título <T1-T5>\nEstructura base: <id de las propuestas>\n\n"
                "| B | Título: detalle | caracteres |\n|---|---|---|\n| B1 | Gancho: ... | 900 |\n\n"
                "Pregunta central: <una línea>\nDatos clave: <4 o 5 hechos separados por |>\n\n"
                "Ficha del narrador (canal " + e.get("canal", "") + "): <tono, trato tú o usted, 3-4 frases propias, regla de rigor>\n\n"
                "Arranque escrito:\n<el gancho real, unos 500 caracteres>\n\n"
                + (f"El canal ya tiene esta ficha del narrador, cópiala igual: {pasos_web.narrador(e.get('canal', '')).read_text(encoding='utf-8')}"
                   if pasos_web.narrador(e.get("canal", "")).exists() else "")
                + f"\nFicha del ángulo aprobada:\n{pasos_web._ficha(c, 'angulo.md')}\nTítulo elegido: {e.get('titulo', '')}")
        texto = escritor_guion.claude(pide, "Eres el guionista de este pipeline. Cumple las reglas dadas. No inventes hechos.", 600)
        return jsonify(texto=texto, aviso=aviso_arco(c, str(e.get("arco", "")).split(" ")[0], texto), rel=str(c.relative_to(RAIZ)), error="")
    except Exception as ex:
        return jsonify(error=str(ex)[:300])


GENERADORES = {"1": "riqueza", "2": "riqueza", "5": "tragedia", "6": "traicion", "7": "legado", "8": "ultimahora", "9": "dinastia", "10": "riqueza_tragedia", "12": "cosecha", "13": "privado",
               "14": "riqueza"}      # el 14 tiene su Flow confirmado: usa timeline_nuevo.py


def elegir_estilo(c, e):
    """Deja anotado el estilo de imagen elegido en la página, para cuando se arme la línea de tiempo."""
    marca = c / "05-montaje" / "sin_estilo"
    if e.get("est"):
        import estilos
        estilos.elegir(c, [e["est"]])
        marca.unlink(missing_ok=True)
    else:     # «Ninguno»: no se le pega el estilo fijo del canal
        marca.parent.mkdir(exist_ok=True)
        marca.write_text("En la página se eligió «Ninguno»\n")


def armar_manual(pid):
    """Paso 10, camino manual: línea de tiempo, imágenes, clips y planos de una vez; al terminar avisa para revisar el dashboard."""
    import armar_todo, cola_noche
    c = carpeta_de(pid)
    if not c or not (c / f"{c.name}.srt").exists() or voz.get(pid, {}).get("ocupado"):
        return jsonify(error="Primero tiene que estar lista la voz (paso 9)")
    if armar_todo.vivo(c):
        return jsonify(error="Ya se está armando")
    rel = str(c.relative_to(RAIZ))
    if any(v["carpeta"] == rel and v["estado"] in ("pendiente", "corriendo") for v in cola_noche.leer()):
        return jsonify(error="Este video está en la cola nocturna: quítalo de ahí para armarlo a mano")
    pide = request.get_json(silent=True) or {}
    solo_zip = bool(pide.get("zip"))
    ok, mensaje, *_ = cola_noche.revisar(c, con_zip=solo_zip)
    if not ok:
        return jsonify(error=mensaje)
    if pide.get("rehacer") and not armar_todo.linea_pendiente(c):
        if not (c / "05-montaje" / "tramos.json").exists():
            return jsonify(error="Esta línea de tiempo se hizo con el programa anterior: no se pueden repartir los planos otra vez")
        (c / "05-montaje" / ".reasignar").touch()
    if armar_todo.linea_pendiente(c):
        elegir_estilo(c, proyectos_web.leer(pid).get("estado", {}))
    armar_todo.lanzar(c, "flow" if solo_zip else "todo")
    return jsonify(error="")


def armar_detener(pid):
    import armar_todo
    c = carpeta_de(pid)
    return jsonify(error="" if c and armar_todo.detener(c) else "No se está armando nada")


def _armado(c):
    """Cómo va el armado a mano: lo que se muestra en el paso 10."""
    import armar_todo
    f = c / "05-montaje" / "estado_armar.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d["vivo"] = bool(armar_todo.vivo(c))
    import conteo_clips
    d["conteo"] = [x for x in (conteo_clips.linea(conteo_clips.de_video(c)), conteo_clips.total()) if x]
    if d.get("corriendo") and not d["vivo"]:      # se cortó (reinicio, apagón)
        d.update(corriendo=False, fallos=d.get("fallos") or ["Se interrumpió: vuelve a pulsar «Armar todo ahora»"])
    return d


def _voz(rel, clave, e):
    c = RAIZ / rel
    log = RAIZ / "logs" / f"tts_{c.name}.log"
    arco = str(e.get("arco", "")).split(" ")[0]
    ok = False
    try:
        with open(log, "w", encoding="utf-8") as f:
            def paso(*args, segundos="900"):
                f.flush()
                import voz_prueba      # velocidad, estabilidad… que elegiste en el paso 9 viajan a la voz por variables TTS_*
                return subprocess.run(["bash", str(RAIZ / "run_timeout.sh"), segundos, "tts", sys.executable, *args], cwd=RAIZ,
                                      env=dict(os.environ, **voz_prueba.entorno(e.get("voz_ajustes"))), stdout=f, stderr=subprocess.STDOUT).returncode == 0
            mp3 = c / f"{c.name}.mp3"
            ok = mp3.exists() or (paso(str(RAIZ / "voz_opinion.py"), "generar", str(c), segundos="2400") and mp3.exists())      # 2 partes, una detrás de otra
            if ok and arco == "8" and e.get("intro") is not False and not (c / f"_{c.name}_sin_intro.mp3").exists():     # PASO 4b
                ok = paso(str(RAIZ / "generar_intro_clip.py"), str(c), e.get("personaje", ""))
                con = c / f"{c.name}_final.mp3"
                if ok and con.exists():
                    mp3.rename(c / f"_{c.name}_sin_intro.mp3")
                    con.rename(mp3)
                else:
                    ok = False
            if ok:
                pasos_web.marcar(c, "6.1")
                f.write("\n— Tiempos del audio (6.2) —\n")
                if paso(str(RAIZ / "srt_single.py"), str(c), "--canal", __import__('nombres').nicho(c), "--completo", segundos="900") and (c / f"{c.name}.srt").exists():
                    pasos_web.marcar(c, "6.2")
                    elegir_estilo(c, e)
                    try:      # deja listo el aviso con el párrafo exacto; si falla, no estropea la voz
                        import voz_rara
                        voz_rara.revisar(c)
                    except Exception as ex:
                        f.write(f"⚠ No pude ubicar los párrafos con otro tono: {ex}\n")
                    f.write("\n✅ Voz y tiempos listos. Escucha el audio y elige en el paso 10: cola nocturna o armar ahora.\n")
                else:
                    ok = False
    finally:
        voz[clave] = {"ocupado": False, "ok": ok}


def bloqueo_voz(pid, c, e):
    """Por qué no se puede generar la voz todavía; vacío si todo lo de arriba está en verde."""
    if not (c / "estructura.md").exists():
        return "Primero aprueba la estructura"
    if (c / f"{c.name}.srt").exists():
        return "Este video ya tiene voz: no la repito desde aquí"
    revisado = proyectos_web.leer(pid).get("revisado", {})
    if not (c / f"{c.name}.mp3").exists() and revisado.get("semaforo") != pasos_web.huella(e.get("borrador", "")):
        return "El guion cambió o no pasó el semáforo: aprueba 5.2 y 5.4 con el guion actual"
    previos = [x for x in pasos.faltan(c) if x.split(" ")[0] in ("1.1", "1.2", "1.3", "1.3b", "1.4", "1.5", "2.1", "2.2", "2.3", "3.1", "4.1", "5.1", "5.2", "5.3", "5.4")]
    if previos:
        return "Faltan pasos: " + " · ".join(previos)
    import checklist_web
    v = checklist_web.validador(c)
    if v and not v[0]:
        return "El validador de guion no aprueba: " + v[1]
    import voz_opinion
    guion_txt, op = c / f"{c.name}.txt", c / "opinion.md"
    if guion_txt.exists():     # las mismas comprobaciones que hace la voz antes de grabar
        try:
            texto = guion_txt.read_text(encoding="utf-8").strip()
            voz_opinion.revisar("\n".join(voz_opinion.partir(texto, op.read_text(encoding="utf-8").strip())) if op.exists() else texto)
        except SystemExit as ex:
            return str(ex)
    malos = [punto for punto, ok, _d in checklist_web.revisar_carpeta(c) if ok is False]
    return "El check list está en rojo: " + " · ".join(malos) if malos else ""


def generar_voz(pid):
    c = carpeta_de(pid)
    if request.method == "POST":
        try:
            d = request.get_json() or {}
            proyectos_web.guardar(pid, "estado", d["estado"])
            c = RAIZ / proyectos_web.carpeta(pid)
            e = d["estado"]
            if e.get("voz") and not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", str(e["voz"])):
                return jsonify(error="El código de la voz no es válido: solo letras, números, guion y guion bajo (mín. 6).")
            if voz.get(pid, {}).get("ocupado"):
                return jsonify(error="La voz ya se está generando")
            if not (c / "estructura.md").exists():
                return jsonify(error="Primero aprueba la estructura")
            pasos_web.datos_iniciales(c, e)
            motivo = bloqueo_voz(pid, c, e)
            if motivo:
                return jsonify(error=motivo)
            f = RAIZ / "_config" / "voces_canales.json"
            fijas = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            canal = e.get("canal")
            if canal and canal not in fijas:     # voz elegida para un canal que no tenía: queda fija
                if e.get("voz") in fijas.values():
                    return jsonify(error="Esa voz ya es de otro canal")
                fijas[canal] = e["voz"]
                f.write_text(json.dumps(fijas, ensure_ascii=False, indent=2), encoding="utf-8")
            (c / "aporte.md").write_text(f"Fecha: {time.strftime('%Y-%m-%d')}\n\nSus palabras:\n{e.get('aporte', '')}\n", encoding="utf-8")
            voz[pid] = {"ocupado": True, "ok": False}
            threading.Thread(target=_voz, args=(str(c.relative_to(RAIZ)), pid, e), daemon=True).start()
            return jsonify(error="")
        except Exception as ex:
            return jsonify(error=str(ex)[:300])
    if not c:
        return jsonify(ocupado=False, ok=False, log="")
    log = RAIZ / "logs" / f"tts_{c.name}.log"
    return jsonify(bloqueo=bloqueo_voz(pid, c, proyectos_web.leer(pid).get("estado", {})), ocupado=voz.get(pid, {}).get("ocupado", False), ok=(c / f"{c.name}.srt").exists(), mp3=(c / f"{c.name}.mp3").exists(), audios=audios(c),
                   linea=not __import__("armar_todo").linea_pendiente(c), armado=_armado(c), rel=str(c.relative_to(RAIZ)),
                   log="\n".join(log.read_text(encoding="utf-8", errors="ignore").splitlines()[-25:]) if log.exists() else "",
                   estructura=(c / "estructura.md").read_text(encoding="utf-8") if (c / "estructura.md").exists() else "")


def audios(c):
    """Cada audio de la carpeta, para oírlo suelto: completo, intro, tu opinión y cada tramo del guion."""
    def nombre(f):
        n = f.stem
        if n == c.name:
            return "🎧 Audio completo (el que va al video)"
        if "sin_intro" in n:
            return "Guion completo sin la intro"
        if "intro" in n:
            return "Intro"
        if n == "2_opinion":
            return "💬 Tu opinión"
        m = re.match(r"[13]_(antes|despues)_(\d+)", n)
        return f"Guion {'antes' if m[1] == 'antes' else 'después'} de tu opinión · parte {int(m[2])}" if m else n
    # solo el guion completo, la intro (arco 8) y tu opinión; los tramos quedan en disco
    todos = sorted((f for f in c.glob("*.mp3") if "sin_intro" not in f.stem), key=lambda f: (f.stem != c.name, f.name))
    todos += list((c / "_partes_voz").glob("2_opinion.mp3"))
    return [{"f": f.relative_to(c).as_posix(), "nombre": nombre(f), "v": f"{int(f.stat().st_mtime)}-{f.stat().st_size}"} for f in todos]


def audio(pid):
    c, pedido = carpeta_de(pid), request.args.get("f", "")
    if not c or pedido not in [a["f"] for a in audios(c)]:
        abort(404)
    return send_file(c / pedido, conditional=True)


# ── Paso 10: dejar en cola nocturna desde «Crear video» (con Flow: copiar prompts → verificar ZIP → recién entonces se puede dejar) ──
def _flow_prompts(c):
    tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    return [s["ia_prompt"].strip() for s in tl if s.get("source") == "flow" and s.get("ia_prompt", "").strip()]


def _filas_cola(cola):
    """Lo que falta por hacer en la cola, para la grilla del paso 10: primero el que corre, luego los pendientes en su turno."""
    import cola_noche
    filas = []
    for v in sorted((v for v in cola if v["estado"] in ("corriendo", "pendiente")), key=lambda v: v["estado"] != "corriendo"):
        c, va = RAIZ / v["carpeta"], v["detalle"]
        if v["estado"] == "corriendo":
            try:
                e = json.loads((c / "05-montaje" / "estado_armar.json").read_text(encoding="utf-8"))
                va = f"{e['paso']} ({e.get('hechos', 0)}/{e.get('total', '?')})" if e.get("corriendo") and e.get("paso") else va
            except (OSError, ValueError):
                pass
            va += f" · lleva {cola_noche.duracion(time.time() - v['inicio_seg'])}" if v.get("inicio_seg") else ""
        falta = cola_noche.espera(c) if v["estado"] == "pendiente" else ""
        try:
            flow = 0 if __import__("armar_todo").linea_pendiente(c) else len(_flow_prompts(c))
        except (OSError, ValueError, KeyError):
            flow = 0
        sabe = falta != "linea" and not __import__("armar_todo").linea_pendiente(c)      # ¿ya se sabe si lleva Flow?
        if v["estado"] == "pendiente":
            va = {"linea": "Haciendo su línea de tiempo…", "zip": "Falta su ZIP de Flow", "falta": "Le falta algo"}.get(falta, "Listo, espera su turno")
        pid = (c / "_proyecto.txt").read_text(encoding="utf-8").strip() if (c / "_proyecto.txt").exists() else ""
        filas.append(dict(carpeta=v["carpeta"], canal=v["carpeta"].split("/")[0].replace("_", " "), video=c.name.replace("_", " "), pid=pid,
                          estado=v["estado"], va=va, falta=falta, flow=flow, sabe=sabe, zip=bool(flow) and not (c / "05-montaje" / "flow.zip").exists() and not __import__("armar_todo").flow_listo(c), sem=cola_noche.semaforo(c) if v["estado"] == "pendiente" else None, agregado=v.get("agregado", "")))
    return filas


def _cola_de_uno():
    """¿La cola que corre es la de un solo video («▶ Procesar» de su fila)? Entonces, al acabar, NO sigue con los pendientes."""
    r = subprocess.run(["pgrep", "-fl", r"cola_noche\.py correr [^ ]+/[^ ]+$"], capture_output=True, text=True).stdout
    return bool(r.strip())


def cola_estado(pid):
    c = carpeta_de(pid)
    import armar_todo
    linea = bool(c and not armar_todo.linea_pendiente(c))
    lista = bool(c and (c / f"{c.name}.srt").exists() and not voz.get(pid, {}).get("ocupado") and not armar_todo.vivo(c))      # se puede elegir camino
    import cola_noche
    cola = cola_noche.leer()
    pend = sum(1 for v in cola if v["estado"] == "pendiente")
    corriendo = any(v["estado"] == "corriendo" for v in cola)
    grilla = dict(filas=_filas_cola(cola), de_uno=corriendo and _cola_de_uno())
    if not c:
        return jsonify(linea=False, lista=False, flow=0, activo=False, estado="", pendientes=pend, corriendo=corriendo, **grilla)
    rel = str(c.relative_to(RAIZ))
    mio = next((v for v in cola_noche.leer() if v["carpeta"] == rel and v["estado"] in ("pendiente", "corriendo")), None)
    return jsonify(sem=cola_noche.semaforo(c), linea=linea, lista=lista, flow=len(_flow_prompts(c)) if linea else 0, activo=bool(mio), pendientes=pend, corriendo=corriendo, **grilla,
                   estado=(f"Ya está en la cola ({mio['estado']})" if mio else ""))


def cola_prompts(pid):
    c = carpeta_de(pid)
    if not c or not (c / "05-montaje" / "timeline.json").exists():
        return jsonify(text="", count=0)
    p = _flow_prompts(c)
    return jsonify(text="\n\n".join(p), count=len(p))


def cola_verificar(pid):
    c = carpeta_de(pid)
    if not c or not (c / "05-montaje" / "timeline.json").exists():
        return jsonify(ok=False, mensaje="Falta la línea de tiempo.")
    import cola_noche
    ok, mensaje, pedidas, certificado = cola_noche.revisar(c)
    if not ok:
        return jsonify(ok=False, mensaje=mensaje)
    if not pedidas:
        return jsonify(ok=True, mensaje="Este video no tiene imágenes de Flow: ya se puede dejar en cola.")
    return jsonify(ok=True, mensaje=f"ZIP listo: {pedidas} imágenes de Flow{certificado}. La cola las anima al procesar el video.")


def cola_quitar(pid):
    """«✏️ Modificar» de la grilla: saca el video de la cola para poder cambiarlo. Solo si está pendiente; no borra nada del video."""
    import cola_noche
    c = carpeta_de(pid)
    rel = str(c.relative_to(RAIZ)) if c else ""
    cola = cola_noche.leer()
    if not any(v["carpeta"] == rel and v["estado"] == "pendiente" for v in cola) or not cola_noche.quitar(rel):
        return jsonify(ok=False, mensaje="Ese video ya no está pendiente: si se está procesando, espera a que termine para modificarlo.")
    cola_noche.anotar(rel, "− Sacado de la cola para modificarlo")
    return jsonify(ok=True, mensaje="")


def cola_dejar(pid):
    c = carpeta_de(pid)
    if not c:
        return jsonify(ok=False, mensaje="No encuentro la carpeta del video.")
    import cola_noche
    ok, mensaje = cola_noche.anadir(c)       # vuelve a revisar todo (voz, referencia, fotos, ZIP): sin eso no se deja
    try:
        res = cola_noche.resumen(c)
    except Exception as e:
        res = [f"⛔ No pude armar el resumen: {str(e)[:80]}"]
    return jsonify(ok=ok, mensaje=mensaje if ok else "No se dejó en cola. " + mensaje, resumen=res)
