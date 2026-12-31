#!/usr/bin/env python3
"""voz_prueba.py — Prueba de voz: frases cortas del guion, cada una con una emoción, para oír la voz y los ajustes ANTES de grabar el guion.
  python3 voz_prueba.py <carpeta> <codigo_voz> [ajustes.json]      (lo lanza la app; gasta unos pocos créditos de ai33)
Los ajustes (velocidad, estabilidad, similitud, estilo) viajan por variables de entorno TTS_*; tts_single las lee."""
import json, os, pathlib, random, re, sys, threading, time

EMOCIONES = [("sadness", "😢 Triste"), ("fear", "😨 Miedo"), ("pain", "💔 Dolor"), ("awe", "🤩 Asombro"), ("curiosity", "🤔 Curiosidad"),
             ("joy", "😄 Alegría"), ("desire", "😍 Deseo"), ("confusion", "😕 Confusión"), (None, "😐 Neutral (sin etiqueta)")]      # las del escritor; [surprise] está prohibida
AJUSTES = {"speed": "TTS_SPEED", "stability": "TTS_STABILITY", "similarity": "TTS_SIMILARITY", "style": "TTS_STYLE"}
DEFECTO = {"speed": 1.0, "stability": None, "similarity": None, "style": None}      # None = no se manda: ai33 usa su valor propio


def entorno(aj):
    """Variables de entorno para tts_single a partir de los ajustes elegidos; solo lo que el usuario movió."""
    env = {}
    for k, var in AJUSTES.items():
        v = (aj or {}).get(k)
        if v in (None, ""):
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if k == "speed" and not 0.7 <= v <= 1.2:
            continue
        if k != "speed" and not 0 <= v <= 1:
            continue
        env[var] = f"{v:g}"
    return env


def resumen(voz, aj):
    e = entorno(aj)
    return f"voz {voz} · velocidad {e.get('TTS_SPEED', 'automática (0,98–1,05)')}" + "".join(
        f" · {n} {e[v]}" for n, v in (("estabilidad", "TTS_STABILITY"), ("similitud", "TTS_SIMILARITY"), ("estilo", "TTS_STYLE")) if v in e)


def frases(guion, cuantas=6):
    """Frases cortas (35–85 letras) repartidas por todo el guion, sin etiquetas ni números."""
    limpio = re.sub(r"\[[^\]]*\]", "", guion)
    todas = [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", limpio) if 35 <= len(x.strip()) <= 85 and not re.search(r"\d", x)]
    if not todas:
        return []
    paso = max(len(todas) // cuantas, 1)
    return [todas[min(i * paso + paso // 2, len(todas) - 1)] for i in range(cuantas)]


ORDINALES = ["Número uno", "Número dos", "Número tres", "Número cuatro"]


def puntos_del_gancho(guion):
    """Los 4 puntos («Primero:… Segundo:… Tercero:… Cuarto:…») que el gancho promete."""
    m = re.search(r"(?ms)^Primero:(.*?)^Segundo:(.*?)^Tercero:(.*?)^Cuarto:(.*?)(?:\n\s*\n|\Z)", guion)
    return [re.sub(r"\[[^\]]*\]\s*", "", x).strip().split("\n")[0] for x in m.groups()] if m else []


def preguntas_numeradas(guion):
    """Los 4 puntos del gancho pasados a pregunta corta («Número uno: ¿…?»). Solo para la PRUEBA de voz: el guion no se toca."""
    pts = puntos_del_gancho(guion)
    if len(pts) < 4:
        return []
    import escritor_guion
    pide = ("Convierte cada punto en UNA pregunta corta y directa en español (máx. 15 palabras), con datos que ya estén en el punto; sin inventar nada y con los números escritos en letras (dos mil veintidós, no 2022). "
            "Responde SOLO 4 líneas, una por punto, sin numerar y sin comillas.\n\n" + "\n".join(f"{i + 1}. {p}" for i, p in enumerate(pts)))
    try:
        r = [l.strip().lstrip("-•0123456789. ").strip() for l in escritor_guion.claude(pide, "Eres un editor de guiones de YouTube.", 150).splitlines() if l.strip()]
        r = [q if q.startswith("¿") else "¿" + q.rstrip("?") + "?" for q in r][:4]
    except Exception:
        r = []
    return [f"{ORDINALES[i]}: {q}" for i, q in enumerate(r)] if len(r) == 4 else []


def generar(carpeta, voz, aj):
    import tts_single
    c = pathlib.Path(carpeta)
    guion = (c / f"{c.name}.txt").read_text(encoding="utf-8") if (c / f"{c.name}.txt").exists() else ""
    if not guion:
        guion = next((f.read_text(encoding="utf-8") for f in sorted(c.glob("*.txt"))), "")
    reales = [m.strip() for m in re.findall(r"(?im)^(?:\[(?:curiosity|confusion)\]\s*)?(n[úu]mero (?:uno|dos|tres|cuatro):\s*¿[^?\n]+\?)", guion)]
    pr = reales[:4] if len(reales) >= 4 else preguntas_numeradas(guion)      # si el guion ya trae las 4 preguntas numeradas, se prueban ESAS
    if len(pr) < 4:
        print("⛔ No pude armar las 4 preguntas: el gancho necesita los puntos «Primero: … Segundo: … Tercero: … Cuarto: …»")
        return 2
    carp = c / "_prueba_voz"
    carp.mkdir(exist_ok=True)
    for f in (carp / "1.mp3", carp / "lista.json"):
        f.unlink(missing_ok=True)
    cfg = tts_single.PROVIDERS["AI33"]
    cfg["_canal_voice_id"] = voz
    # la expresión de las preguntas del gancho es [confusion] (la que eligió el usuario; [curiosity] suena raro en preguntas)
    items = [{"emocion": "😕 Confusión [confusion]", "frase": f} for f in pr]
    texto = "\n\n".join("[confusion] " + f for f in pr)
    print("→ Una sola grabación: 4 preguntas numeradas, todas con [confusion]", flush=True)
    destino = carp / "1.mp3"
    if not tts_single.run_tts("AI33", texto, str(destino)):
        print("⛔ ai33 no generó la prueba")
        return 1
    (carp / "lista.json").write_text(json.dumps({"ajustes": resumen(voz, aj), "items": items, "audio": "1.mp3"}, ensure_ascii=False), encoding="utf-8")
    print("✅ Prueba lista")
    return 0


def recorte(guion, objetivo=5000):
    """Los primeros ~5.000 caracteres del guion TAL CUAL va a grabarse (sin la marca [EDITORIAL]), cortando entre párrafos."""
    limpio = re.sub(r"\[EDITORIAL\] ?", "", guion).strip()
    out, total = [], 0
    for p in re.split(r"\n\s*\n", limpio):
        if total >= objetivo:
            break
        out.append(p.strip())
        total += len(p) + 2
    return "\n\n".join(out)


def cinco(carpeta, voz, aj):
    import tts_single, voz_opinion
    carp = pathlib.Path(carpeta) / "_prueba_voz"
    texto = (carp / "cinco_texto.txt").read_text(encoding="utf-8")
    try:
        voz_opinion.revisar(texto)          # las mismas reglas que la grabación real
    except SystemExit as ex:
        print("⛔ " + str(ex))
        return 3
    for f in carp.glob("cinco*"):
        if f.name != "cinco_texto.txt":
            f.unlink()
    tts_single.PROVIDERS["AI33"]["_canal_voice_id"] = voz
    partes = []
    for k, t in enumerate(voz_opinion.trozos(texto), 1):
        destino = carp / f"cinco_{k}.mp3"
        print(f"→ Parte {k}: {len(t)} caracteres", flush=True)
        if not tts_single.run_tts("AI33", t, str(destino)):
            print(f"⛔ ai33 no generó la parte {k}")
            return 1
        partes.append(destino)
    voz_opinion.unir(partes, -1, carp / "cinco.mp3")
    seg = voz_opinion.duracion(carp / "cinco.mp3")
    (carp / "cinco.json").write_text(json.dumps({"ajustes": resumen(voz, aj), "caracteres": len(texto), "segundos": round(seg), "voz": voz}, ensure_ascii=False), encoding="utf-8")
    print("✅ Listos los primeros minutos")
    return 0


# ───────── lado de la app (Flask) ─────────
_estado = {}


def _carpeta(pid):
    import motor_web
    return motor_web.carpeta_de(pid)


def prueba(pid):
    from flask import jsonify, request
    c = _carpeta(pid)
    if request.method == "POST":
        d = request.get_json() or {}
        e, aj = d.get("estado") or {}, d.get("ajustes") or {}
        voz = str(e.get("voz") or "").strip()
        if not c:
            return jsonify(error="Primero crea la carpeta del video")
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", voz):
            return jsonify(error="Elige una voz o escribe un código válido")
        if _estado.get(pid, {}).get("ocupado"):
            return jsonify(error="La prueba ya se está generando")
        _estado[pid] = {"ocupado": True, "log": ""}
        env = dict(os.environ, **entorno(aj))

        def correr():
            import subprocess
            r = subprocess.run([sys.executable, str(pathlib.Path(__file__)), str(c), voz], env=env, capture_output=True, text=True, timeout=600)
            _estado[pid] = {"ocupado": False, "ok": r.returncode == 0, "log": (r.stdout + r.stderr)[-600:]}
        threading.Thread(target=correr, daemon=True).start()
        return jsonify(error="")
    lista = {}
    if c and (c / "_prueba_voz" / "lista.json").exists():
        lista = json.loads((c / "_prueba_voz" / "lista.json").read_text(encoding="utf-8"))
    s = _estado.get(pid, {})
    return jsonify(ocupado=s.get("ocupado", False), ok=s.get("ok"), log=s.get("log", ""), lista=lista, v=int(time.time()))


def cinco_ruta(pid):
    from flask import jsonify, request
    c = _carpeta(pid)
    k = "c" + pid
    if request.method == "POST":
        d = request.get_json() or {}
        e, aj = d.get("estado") or {}, d.get("ajustes") or {}
        voz = str(e.get("voz") or "").strip()
        if not c:
            return jsonify(error="Primero crea la carpeta del video")
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", voz):
            return jsonify(error="Elige una voz o escribe un código válido")
        if not str(e.get("borrador", "")).strip():
            return jsonify(error="No hay guion")
        if _estado.get(k, {}).get("ocupado") or _estado.get(pid, {}).get("ocupado"):
            return jsonify(error="Ya hay una grabación de prueba en marcha")
        (c / "_prueba_voz").mkdir(exist_ok=True)
        (c / "_prueba_voz" / "cinco_texto.txt").write_text(recorte(e["borrador"]), encoding="utf-8")
        _estado[k] = {"ocupado": True, "log": ""}
        env = dict(os.environ, **entorno(aj))

        def correr():
            import subprocess
            try:
                r = subprocess.run([sys.executable, str(pathlib.Path(__file__)), str(c), voz, "cinco"], env=env, capture_output=True, text=True, timeout=1500)
                _estado[k] = {"ocupado": False, "ok": r.returncode == 0, "log": (r.stdout + r.stderr)[-600:]}
            except Exception as ex:
                _estado[k] = {"ocupado": False, "ok": False, "log": str(ex)[:300]}
        threading.Thread(target=correr, daemon=True).start()
        return jsonify(error="")
    info = {}
    if c and (c / "_prueba_voz" / "cinco.json").exists():
        info = json.loads((c / "_prueba_voz" / "cinco.json").read_text(encoding="utf-8"))
    s = _estado.get(k, {})
    return jsonify(ocupado=s.get("ocupado", False), ok=s.get("ok"), log=s.get("log", ""), info=info, v=int(time.time()),
                   prueba5=bool(c and (c / MARCA_PRUEBA).exists()),
                   prueba5_pendiente=bool(c and (c / MARCA_PRUEBA).exists() and not (c / f"{c.name}.srt").exists()))


MARCA_PRUEBA = "_modo_prueba_5min.json"


def usar_cinco(pid):
    """Sigue los pasos del video (tiempos del audio, línea de tiempo…) con el audio de 5 minutos como si fuera la voz.
    Lo que había en la carpeta se mueve a _backup/antes_prueba5_<fecha>/ (nada se borra) y «Volver al video completo» lo devuelve."""
    import shutil
    from flask import jsonify
    import motor_web, proyectos_web
    c = _carpeta(pid)
    carp = c / "_prueba_voz" if c else None
    if not c or not (carp / "cinco.mp3").exists() or not (carp / "cinco_texto.txt").exists():
        return jsonify(error="Primero graba y escucha los 5 minutos")
    n = c.name if c else ""
    reintento = bool(c and (c / MARCA_PRUEBA).exists())
    if reintento and (c / f"{n}.srt").exists():
        return jsonify(error="Este video ya está en modo prueba de 5 minutos")
    if motor_web.voz.get(pid, {}).get("ocupado") or _estado.get(pid, {}).get("ocupado") or _estado.get("c" + str(pid), {}).get("ocupado"):
        return jsonify(error="Hay algo trabajando: espera a que termine")
    if reintento:       # el audio y el texto de prueba ya están puestos: solo se vuelven a lanzar los pasos que siguen
        e = proyectos_web.leer(pid).get("estado", {})
        motor_web.voz[pid] = {"ocupado": True, "ok": False}
        threading.Thread(target=motor_web._voz, args=(str(c.relative_to(motor_web.RAIZ)), pid, e), daemon=True).start()
        return jsonify(error="")
    resp = c / "_backup" / f"antes_prueba5_{time.strftime('%Y%m%d_%H%M%S')}"
    resp.mkdir(parents=True, exist_ok=True)
    for nombre in (f"{n}.txt", f"{n}.mp3", f"{n}.srt", "05-montaje", "opinion_tramo.json", "_partes_voz"):
        f = c / nombre
        if f.exists():
            shutil.move(str(f), str(resp / nombre))
    if (c / "PASOS.md").exists():       # la prueba marca 6.1, 6.2 y 7.1 como hechos: se guarda cómo estaban para desmarcarlos al volver
        shutil.copy2(c / "PASOS.md", resp / "PASOS.antes.md")
    shutil.copy2(carp / "cinco.mp3", c / f"{n}.mp3")
    (c / f"{n}.txt").write_text((carp / "cinco_texto.txt").read_text(encoding="utf-8"), encoding="utf-8")
    (c / MARCA_PRUEBA).write_text(json.dumps({"respaldo": str(resp.relative_to(c)), "fecha": time.strftime("%Y-%m-%d %H:%M")}), encoding="utf-8")
    e = proyectos_web.leer(pid).get("estado", {})
    motor_web.voz[pid] = {"ocupado": True, "ok": False}
    threading.Thread(target=motor_web._voz, args=(str(c.relative_to(motor_web.RAIZ)), pid, e), daemon=True).start()
    return jsonify(error="")


def salir_cinco(pid):
    """Vuelve al video completo: lo hecho con el audio de prueba se guarda en _backup y se restauran los archivos de antes."""
    import shutil
    from flask import jsonify
    import motor_web
    c = _carpeta(pid)
    marca = c / MARCA_PRUEBA if c else None
    if not marca or not marca.exists():
        return jsonify(error="Este video no está en modo prueba")
    if motor_web.voz.get(pid, {}).get("ocupado"):
        return jsonify(error="Todavía está trabajando: espera a que termine")
    orig = c / json.loads(marca.read_text(encoding="utf-8"))["respaldo"]
    dest = c / "_backup" / f"resultado_prueba5_{time.strftime('%Y%m%d_%H%M%S')}"
    dest.mkdir(parents=True, exist_ok=True)
    n = c.name
    # lo generado en la prueba (clips, imágenes, descargas de solo 3 min, videos de prueba) también sale: el video completo empieza limpio
    import desde_cero
    mp = c / "metadata.json"
    exento = json.loads(mp.read_text(encoding="utf-8")).get("checklist_exento") if mp.exists() else None
    desde_cero.apartar(c, dest, extra=("web_candidatas", *(f.name for f in c.glob(f"{n}_final*.mp4"))),
                       quitar_meta=("checklist_exento",) if "prueba" in str(exento or "") else ())      # el permiso era solo para la prueba
    for nombre in (f"{n}.txt", f"{n}.mp3", f"{n}.srt", "05-montaje", "opinion_tramo.json", "_partes_voz", MARCA_PRUEBA):
        f = c / nombre
        if f.exists():
            shutil.move(str(f), str(dest / nombre))
    if (orig / "PASOS.antes.md").exists():
        if (c / "PASOS.md").exists():
            shutil.move(str(c / "PASOS.md"), str(dest / "PASOS.md"))
        shutil.move(str(orig / "PASOS.antes.md"), str(c / "PASOS.md"))
    for f in list(orig.iterdir()):
        shutil.move(str(f), str(c / f.name))
    log = pathlib.Path(motor_web.RAIZ) / "logs" / f"tts_{n}.log"      # el registro de la voz de prueba: si se queda, la página cree que la voz completa falló
    if log.exists():
        shutil.move(str(log), str(dest / log.name))
    motor_web.voz.pop(pid, None)
    return jsonify(error="")


def prueba_audio(pid):
    from flask import abort, request, send_file
    c, f = _carpeta(pid), request.args.get("f", "")
    if not c or not re.fullmatch(r"(\d|cinco)\.mp3", f) or not (c / "_prueba_voz" / f).exists():
        abort(404)
    return send_file(c / "_prueba_voz" / f, conditional=True)


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    _aj = {"speed": os.environ.get("TTS_SPEED")}
    sys.exit(cinco(sys.argv[1], sys.argv[2], _aj) if len(sys.argv) > 3 and sys.argv[3] == "cinco" else generar(sys.argv[1], sys.argv[2], _aj))
