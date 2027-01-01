"""Proyectos: cada video de «Crear video» se guarda solo en config/proyectos/<id>.json (localhost:5097/crear?p=<id>)."""
import hashlib, json, os, pathlib, re, secrets, shutil, subprocess, sys, threading, time, unicodedata

import cola_web
import referencias_web
from flask import abort, jsonify, render_template_string, request, send_file

RAIZ = pathlib.Path(__file__).resolve().parent
CARPETA = RAIZ / "config" / "proyectos"
candado = threading.Lock()


def ruta(pid):
    if not re.fullmatch(r"[0-9a-f]{8}", pid or ""):
        abort(400)
    return CARPETA / f"{pid}.json"


def leer(pid):
    f = ruta(pid)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"estado": {}, "generado": {}}


def guardar(pid, clave, valor):
    """El formulario («estado») y lo que escribe la IA («generado») van aparte para que no se pisen."""
    with candado:
        d = leer(pid)
        d[clave] = valor
        CARPETA.mkdir(parents=True, exist_ok=True)
        tmp = ruta(pid).with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, ruta(pid))


NICHOS = ["riqueza", "noticias", "futbol", "historia", "familias", "secretos-mexicanos"]


def carpeta(pid):
    """Crea (una vez) la carpeta del video como el pipeline —nunca reutiliza una existente— y deja dentro lo llenado en la página.
    No pisa lo que la sesión haya cambiado: cada archivo solo se reescribe si sigue como lo dejó la página."""
    d = leer(pid)
    e, gen, info = d.get("estado", {}), d.get("generado", {}), d.get("carpeta") or {}
    nueva = False
    if not info.get("rel"):
        base = unicodedata.normalize("NFKD", e.get("personaje", "")).encode("ascii", "ignore").decode().lower()
        base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")
        if not base:
            raise ValueError("Falta el personaje o tema")
        import canales_web
        codigo = canales_web.codigo(e.get("canal"))
        if not codigo:
            raise ValueError("Elige primero el canal (en «2 Video»): su nombre y código van en la de la carpeta")
        base = f"{base}_c{codigo}"
        canal_dir = __import__('nombres').carpeta_canal(e["canal"])
        nombre, v = base, 1
        while (RAIZ / canal_dir / nombre).exists():
            v += 1
            nombre = f"{base}_v{v}"
        (RAIZ / canal_dir / nombre).mkdir(parents=True)
        info = {"rel": f"{canal_dir}/{nombre}", "huellas": {}}
        nueva = True
    c = RAIZ / info["rel"]
    c.mkdir(parents=True, exist_ok=True)
    huella = lambda t: hashlib.sha1(t.encode("utf-8")).hexdigest()

    def poner(archivo, texto):
        f = c / archivo
        if texto and (not f.exists() or huella(f.read_text(encoding="utf-8")) == info["huellas"].get(archivo)):
            f.write_text(texto, encoding="utf-8")
            info["huellas"][archivo] = huella(texto)

    if not (c / f"{c.name}.mp3").exists():          # con la voz hecha ya no se toca nada del guion
        guion = e.get("borrador", "").strip() or gen.get("guion", "")
        aporte = e.get("aporte", "").strip() if e.get("apruebo") else ""
        if e.get("opinion") is False:       # apagada: se quita si ya estaba metida en el guion
            viejo = e.get("aporte", "").strip()
            if viejo:
                guion = re.sub(r"\s+".join(map(re.escape, viejo.split())), "", guion).strip()
            aporte = ""
            (c / "opinion.md").unlink(missing_ok=True)
        ya = " ".join(aporte.split()) in " ".join(guion.split())     # el semáforo ya la integra antes del cierre
        entero = guion + ("\n\n" + aporte if guion and aporte and not ya else "")
        poner("guion_marcado.md", entero)
        poner(f"{c.name}.txt", re.sub(r"\[EDITORIAL\] ?", "", entero))      # la marca no se lee en voz alta
        poner("opinion.md", aporte)
        poner("documento.md", e.get("doc", "").strip())
        poner("referencia_guion.txt", "\n\n---\n\n".join(x.strip() for x in e.get("virales", []) if x.strip()))
        meta = {"personaje": e.get("personaje", ""), "arco": e.get("arco", "").split(" ")[0], "nicho": e.get("nicho") if e.get("nicho") in NICHOS else (c.parent.name if c.parent.name in NICHOS else "riqueza"), "canal_yt": e.get("canal", ""),
                "referencias": referencias_web.lista(e.get("url", "")),
                "referencia_mp4": next((r for r in referencias_web.lista(e.get("url", "")) if r.lower().endswith(".mp4")), ""),
                "referencia_url": next((r for r in referencias_web.lista(e.get("url", "")) if r.startswith("http")), ""), "titulo": e.get("titulo", ""), "video_prueba": bool(e.get("prueba") or e.get("corta")), "prueba_corta": bool(e.get("corta"))}
        meta_no = {k: False for k in ("intro", "opinion") if e.get(k) is False}
        if meta["arco"] == "2" and e.get("ficcion"):
            meta_no["ficcion"] = True
        poner("metadata.json", json.dumps({**{k: v for k, v in meta.items() if v}, **meta_no}, ensure_ascii=False, indent=2))
        sonido = {k: False for k in ("musica", "efectos") if e.get(k) is False}
        if sonido or (c / "sonido.json").exists():
            poner("sonido.json", json.dumps(sonido))
    if not (c / "_proyecto.txt").exists():
        (c / "_proyecto.txt").write_text(pid, encoding="utf-8")      # con esto el armado encuentra los clips cortados por adelantado
    __import__("entrevistas").llevar(pid, c)
    guardar(pid, "carpeta", info)
    llevar_referencias(pid)
    if nueva and not (e.get("prueba") or e.get("corta")):
        _cortar_en_segundo_plano(c)
    return info["rel"]


def _cortar_en_segundo_plano(c):
    """Video normal: el video de referencia se baja y se corta entero ya, mientras se hace el guion. Armar lo encuentra hecho.
    (Prueba corta: no, porque ahí solo se cortan los clips que pidan los huecos, y eso se sabe con el timeline.)"""
    try:
        m = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
        if not (m.get("referencias") or m.get("referencia_url") or m.get("referencia_mp4")):
            return
        log = RAIZ / "logs" / f"corte_{c.name}.log"
        log.parent.mkdir(exist_ok=True)
        with open(log, "w") as salida:
            subprocess.Popen([sys.executable, str(RAIZ / "armar_todo.py"), "cortar", str(c)], cwd=RAIZ, stdout=salida,
                             stderr=subprocess.STDOUT, start_new_session=True)
    except Exception as ex:
        print("No pude arrancar el corte en segundo plano:", str(ex)[:150])


def llevar_referencias(pid):
    """Los videos de referencia elegidos en la página mandan siempre: se copian a metadata.json aunque la voz ya esté hecha
    (antes, con la voz lista, quitar un video en la página no cambiaba nada y los clips seguían saliendo de los dos)."""
    d = leer(pid)
    info, refs = d.get("carpeta") or {}, referencias_web.lista(d.get("estado", {}).get("url", ""))
    if not info.get("rel") or not refs:
        return False
    c = RAIZ / info["rel"]
    f, estado = c / "metadata.json", c / "05-montaje" / "estado_armar.json"
    if not f.exists():
        return False
    try:
        if json.loads(estado.read_text(encoding="utf-8")).get("corriendo") and time.time() - estado.stat().st_mtime < 3600:
            return False      # armando ahora mismo: se copia en el siguiente guardado
    except Exception:
        pass
    antes = f.read_text(encoding="utf-8")
    m = json.loads(antes)
    nuevo_ = {"referencias": refs, "referencia_mp4": next((r for r in refs if r.lower().endswith(".mp4")), ""),
              "referencia_url": next((r for r in refs if r.startswith("http")), "")}
    if m.get("referencias") == refs and not m.get("url_referencia"):
        return False
    m.pop("url_referencia", None)
    for k, v in nuevo_.items():
        if v:
            m[k] = v
        else:
            m.pop(k, None)
    texto = json.dumps(m, ensure_ascii=False, indent=2)
    f.write_text(texto, encoding="utf-8")
    h = lambda t: hashlib.sha1(t.encode("utf-8")).hexdigest()
    if info.get("huellas", {}).get("metadata.json") == h(antes):      # seguía como lo dejó la página: que siga contando como suyo
        info["huellas"]["metadata.json"] = h(texto)
        guardar(pid, "carpeta", info)
    return True


def api_carpeta(pid):
    guardar(pid, "estado", request.get_json() or {})
    try:
        return jsonify(rel=carpeta(pid), error="")
    except Exception as ex:
        return jsonify(rel="", error=str(ex)[:200])


def nuevo():
    return secrets.token_hex(4)


def ultimo():
    hay = sorted(CARPETA.glob("*.json"), key=lambda f: -f.stat().st_mtime) if CARPETA.exists() else []
    return hay[0].stem if hay else nuevo()


OCULTOS = RAIZ / "config" / "proyectos_ocultos.json"


def ocultos():
    return set(json.loads(OCULTOS.read_text(encoding="utf-8"))) if OCULTOS.exists() else set()


def youtube_de(c, m):
    info = c / "upload_info.json"
    return (json.loads(info.read_text(encoding="utf-8")).get("youtube_url") if info.exists() else "") or m.get("youtube_url") or ""


def tarjetas():
    """Un proyecto = un borrador de «Crear video» y/o una carpeta de video (se juntan si es la misma)."""
    purgar_backups()
    fuera, por_rel = ocultos(), {}
    for meta in RAIZ.glob("*/*/metadata.json"):
        c = meta.parent
        if c.parent.name.startswith((".", "_")) or c.parent.name == "config":
            continue
        m = json.loads(meta.read_text(encoding="utf-8"))
        rel = f"{c.parent.name}/{c.name}"
        final = c / f"{c.name}_final.mp4"
        fase = "Completado" if final.exists() else "Línea de tiempo" if (c / "05-montaje" / "timeline.json").exists() else "Con voz" if (c / f"{c.name}.mp3").exists() else "Empezado"
        por_rel[rel] = {"clave": rel, "personaje": m.get("personaje", ""), "nombre": m.get("titulo") or m.get("personaje") or __import__('nombres').sin_codigo(c.name).replace('_', ' ').title(), "canal": m.get("canal_yt") or "Sin canal",
                        "nicho": __import__('nombres').nicho(c), "t": meta.stat().st_mtime, "fase": fase, "listo": final.exists(), "rel": rel, "pid": "",
                        "mini": (c / "miniatura_1.jpg").exists(), "minis": [(n, (c / f"miniatura_{n}.jpg").exists(), (m.get("miniaturas") or {}).get(f"miniatura_{n}", "pendiente")) for n in (1, 2, 3)],
                        "youtube": youtube_de(c, m),
                        "montaje": (c / "05-montaje" / "timeline.json").exists()}
    lista = []
    for f in CARPETA.glob("*.json") if CARPETA.exists() else []:
        d = json.loads(f.read_text(encoding="utf-8"))
        e, rel = d.get("estado", {}), (d.get("carpeta") or {}).get("rel", "")
        if rel in por_rel:
            por_rel[rel]["pid"] = f.stem
            if e.get("canal"):
                por_rel[rel]["canal"] = e["canal"]
        elif e.get("personaje") or e.get("titulo"):      # las páginas abiertas y vacías no son proyectos
            lista.append({"clave": f.stem, "personaje": e.get("personaje", ""), "nombre": e.get("titulo") or e.get("personaje"), "canal": e.get("canal") or "Sin canal", "nicho": e.get("nicho", ""),
                          "t": f.stat().st_mtime, "fase": "Borrador", "listo": False, "rel": "", "pid": f.stem, "mini": False, "montaje": False})
    lista += por_rel.values()
    for x in lista:
        x["fecha"] = time.strftime("%d-%m-%Y %H:%M", time.localtime(x["t"]))
    return sorted((x for x in lista if x["clave"] not in fuera), key=lambda x: -x["t"])


def archivo(tipo, nicho, nombre):
    c = (RAIZ / nicho / nombre).resolve()
    if c.parent.parent != RAIZ.resolve() or tipo not in ("video", "mini"):
        abort(404)
    f = c / (f"{c.name}_final.mp4" if tipo == "video" else "miniatura_1.jpg")
    if not f.exists():
        abort(404)
    return send_file(f, conditional=True, as_attachment=bool(request.args.get("bajar")))


DIAS_BACKUP = 30


def purgar_backups():
    """Borra los backups de la papelera (_backup_borrar_AAAA-MM-DD) cuya fecha ya llegó."""
    hoy = time.strftime("%Y-%m-%d")
    for d in RAIZ.glob("_backup_borrar_*"):
        m = re.fullmatch(r"_backup_borrar_(\d{4}-\d\d-\d\d)", d.name)
        if m and m.group(1) <= hoy and d.is_dir() and not d.is_symlink():
            shutil.rmtree(d, ignore_errors=True)


def mover_a_backup(clave):
    """Papelera: mueve la carpeta del video (y su borrador) al backup de 30 días. -> (ok, mensaje)"""
    fecha = time.strftime("%Y-%m-%d", time.localtime(time.time() + DIAS_BACKUP * 86400))
    destino = RAIZ / f"_backup_borrar_{fecha}"
    mover = []
    if re.fullmatch(r"[0-9a-f]{8}", clave):
        mover.append(ruta(clave))
    else:
        c = (RAIZ / clave).resolve()
        if c.parent.parent != RAIZ.resolve() or c.parent.name.startswith((".", "_")) or c.parent.name == "config" or not (c / "metadata.json").is_file():
            return False, "Carpeta no válida"
        if subprocess.run(["pgrep", "-f", re.escape(clave) + r"([/ ]|$)"], capture_output=True).returncode == 0:
            return False, "Ese video se está procesando ahora. Espera a que termine."
        mover.append(c)
        mover += [f for f in CARPETA.glob("*.json")
                  if (json.loads(f.read_text(encoding="utf-8")).get("carpeta") or {}).get("rel") == clave]
    for x in mover:
        if not x.exists():
            continue
        if x.is_dir() and (x / f"{x.name}.txt").is_file():      # el guion se queda para comparar videos nuevos
            h = RAIZ / "_historial_guiones" / x.name
            h.mkdir(parents=True, exist_ok=True)
            shutil.copy2(x / f"{x.name}.txt", h)
        d = destino / x.relative_to(RAIZ)
        if d.exists():
            d = d.with_name(f"{d.stem}_{int(time.time())}{d.suffix}")
        d.parent.mkdir(parents=True, exist_ok=True)
        x.rename(d)
    return True, f"Movido al backup. Se borra solo el {fecha}."


def ocultar():
    """Botón de la papelera."""
    with candado:
        ok, mensaje = mover_a_backup((request.get_json() or {}).get("clave", ""))
    return jsonify(ok=ok, mensaje=mensaje)


def retomar():
    """Proyecto sin borrador (hecho por el chat o copiado): se crea uno con lo que hay en su carpeta, sin tocar sus archivos."""
    rel = (request.get_json() or {}).get("rel", "")
    c = (RAIZ / rel).resolve()
    if c.parent.parent != RAIZ.resolve() or not (c / "metadata.json").is_file():
        return jsonify(pid="", mensaje="Carpeta no válida")
    for f in CARPETA.glob("*.json"):
        if (json.loads(f.read_text(encoding="utf-8")).get("carpeta") or {}).get("rel") == rel:
            return jsonify(pid=f.stem)
    m = json.loads((c / "metadata.json").read_text(encoding="utf-8"))
    texto = lambda n: (c / n).read_text(encoding="utf-8").strip() if (c / n).is_file() else ""
    e = {"personaje": m.get("personaje") or __import__('nombres').sin_codigo(c.name).replace('_', ' ').title(), "nicho": __import__('nombres').nicho(c), "arco": str(m.get("arco", "")),
         "canal": m.get("canal_yt", ""), "titulo": m.get("titulo", ""), "url": "\n".join(m.get("referencias") or [m.get("referencia_url") or m.get("url_referencia") or ""]).strip(),
         "borrador": texto("guion_marcado.md") or texto(f"{c.name}.txt"), "aporte": texto("opinion.md"), "apruebo": bool(texto("opinion.md")), **{k: False for k in ("intro", "opinion") if m.get(k) is False}, **({"ficcion": bool(m.get("ficcion"))} if str(m.get("arco")) == "2" else {})}
    pid = nuevo()
    guardar(pid, "estado", {k: v for k, v in e.items() if v})
    guardar(pid, "carpeta", {"rel": rel, "huellas": {}})          # sin huellas: nada de lo que ya existe se reescribe
    return jsonify(pid=pid)


def marco_flow(pid):
    """Interruptor del marco en las imágenes de Flow (metadata.json → marco_flow). Encendido por defecto."""
    import motor_web
    c = motor_web.carpeta_de(pid)
    if not c:
        return jsonify(activo=True, carpeta=False)
    f = c / "metadata.json"
    meta = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if request.method == "POST":
        meta["marco_flow"] = bool((request.get_json() or {}).get("activo"))
        f.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonify(activo=meta.get("marco_flow") is not False, carpeta=True)


def filtrar_clips(pid):
    """Casilla «Filtrar clips que contengan» del paso 10 (metadata.json → filtrar_clips). Vacía por defecto: no se filtra nada."""
    import motor_web
    c = motor_web.carpeta_de(pid)
    if not c:
        return jsonify(texto="", carpeta=False)
    f = c / "metadata.json"
    meta = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if request.method == "POST":
        texto = " ".join(str((request.get_json() or {}).get("texto") or "").split())[:300]
        antes = meta.pop("filtrar_clips", "")
        if texto:
            meta["filtrar_clips"] = texto
        f.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        if texto and texto != antes:      # se va mirando el video ya; armar (a mano o en la cola) lo encuentra hecho
            (RAIZ / "logs").mkdir(exist_ok=True)
            with open(RAIZ / "logs" / f"filtro_{c.name}.log", "w") as salida:
                subprocess.Popen([sys.executable, str(RAIZ / "armar_todo.py"), "analizar", str(c)], cwd=RAIZ, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)
    texto = meta.get("filtrar_clips", "")
    return jsonify(texto=texto, carpeta=True, rearmar="clips_order" in meta and texto != meta.get("filtro_usado", ""))


def _aprobacion_abierta():
    """La página de aprobación que ocupa el puerto 5099: {pid, video, propia} o None."""
    pids = subprocess.run(["lsof", "-t", "-iTCP:5099", "-sTCP:LISTEN"], capture_output=True, text=True).stdout.split()
    if not pids:
        return None
    cmd = subprocess.run(["ps", "-o", "command=", "-p", pids[0]], capture_output=True, text=True).stdout
    m = re.search(r"_launch_approval\.py\s+(\S.*?)\s*$", cmd)
    return {"pid": int(pids[0]), "video": pathlib.Path(m.group(1)).name if m else "", "propia": "_launch_approval.py" in cmd}


def abrir(que):
    """Línea de tiempo (la misma página de aprobación del pipeline) o CapCut, para un video."""
    c = (RAIZ / (request.get_json() or {}).get("rel", "")).resolve()
    if c.parent.parent != RAIZ.resolve() or not (c / "05-montaje" / "timeline.json").exists():
        return jsonify(ok=False, mensaje="Ese video todavía no tiene línea de tiempo")
    log = RAIZ / "logs" / f"{que}_{c.name}.log"
    if que == "linea":
        otra = _aprobacion_abierta()
        if otra and otra["video"] == c.name:
            return jsonify(ok=True, mensaje="Esta línea de tiempo ya está abierta en http://localhost:5099")
        if otra and (request.get_json() or {}).get("reemplazar") and otra["propia"]:
            import signal
            os.kill(otra["pid"], signal.SIGTERM)       # solo el proceso de aprobación (_launch_approval.py), por su id
            for _ in range(20):
                time.sleep(0.25)
                if not _aprobacion_abierta():
                    break
            otra = _aprobacion_abierta()
        if otra:
            return jsonify(ok=False, ocupada=True, video=otra["video"], puede_cerrar=otra["propia"],
                           mensaje=f"Ya hay otra línea de tiempo abierta para aprobar: «{otra['video'] or 'otro video'}» (puerto 5099). Solo puede haber una a la vez.")
        with open(log, "w") as f:
            subprocess.Popen([sys.executable, str(RAIZ / "_launch_approval.py"), str(c)], cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        return jsonify(ok=True, mensaje="Abriendo la línea de tiempo en tu navegador…")
    if que != "capcut":
        abort(404)
    pasos = ([] if (c / "capcut" / "draft_meta_info.json").exists() else [[str(c)]]) + [[str(c), "--abrir"]]
    for args in pasos:
        r = subprocess.run([sys.executable, str(RAIZ / "exportar_capcut.py"), *args], cwd=RAIZ, capture_output=True, text=True, timeout=900)
        lineas = (r.stdout if not r.returncode else r.stderr).strip().splitlines()
        if r.returncode:
            break
    return jsonify(ok=not r.returncode, mensaje=lineas[-1] if lineas else "No se pudo abrir en CapCut")


PAGINA = """<!doctype html><meta charset=utf-8><title>Proyectos</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px}a{color:#8fb7ff;text-decoration:none}h1{margin:0}small{color:#9aa3bd}
.n{float:right;background:#6d4cff;color:#fff;border-radius:8px;padding:9px 16px}.f button{background:#161b2e;color:#e8eaf2;border:1px solid #2a3354;border-radius:18px;padding:7px 13px;margin:0 6px 8px 0;cursor:pointer}
.f button.on{background:#6d4cff;border-color:#6d4cff}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:18px;margin-top:10px}
.c{background:#121728;border:1px solid #2a3354;border-radius:14px;overflow:hidden}.i{height:140px;background:#1d2238 center/cover;position:relative;display:flex;align-items:center;justify-content:center;font-size:36px}
.e{position:absolute;top:8px;left:8px;background:#000b;border-radius:14px;padding:3px 10px;font-size:11px;text-transform:uppercase}.x{position:absolute;top:6px;right:8px;background:#000b;border:0;color:#fff;border-radius:50%;width:28px;height:28px;cursor:pointer}
.t{padding:12px}.t b{display:block;height:38px;overflow:hidden}.a{margin-top:10px;display:flex;flex-wrap:wrap;gap:12px;font-size:13px}.g{align-items:start}summary{cursor:pointer;color:#8fb7ff;font-size:13px;margin-top:10px}
.m{display:flex;gap:6px;margin:8px 0}.m>div{flex:1;text-align:center;font-size:11px}.m img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:6px;cursor:pointer;border:2px solid transparent}.m img.aprobada{border-color:#1f8a4c}.m img.rechazada{border-color:#c62f2f;opacity:.5}
details button,details select,details input[type=text],details input[type=number]{background:#25304f;color:#e8eaf2;border:1px solid #2a3354;border-radius:6px;padding:3px 8px;font-size:12px;cursor:pointer;margin:2px 0}</style>
<a class=n href="/crear?p=nuevo">＋ Crear video</a><h1>Mis Proyectos</h1><small>Tus videos y borradores · <a href="/dash/logs" target=_blank>📋 Registro</a></small>
<p class=f id=estados></p><p class=f id=canales></p><div class=g>
{% for x in lista %}<div class=c data-f="{{x.fase}}" data-c="{{x.canal}}">
<div class=i {% if x.mini %}style="background-image:url('/proyecto-archivo/mini/{{x.rel}}')"{% endif %}>{% if not x.mini %}🎞{% endif %}<span class=e>{% if x.fase=='Completado' %}✅ Completado{% else %}⏳ En proceso · {{x.fase}}{% endif %}</span><button class=x title="Mover al backup (se borra a los 30 días)" data-k="{{x.clave}}">🗑</button></div>
<div class=t><b>{{x.nombre}}</b><small>{{x.fecha}}<br>📁 {{x.canal}}{% if x.nicho %} · {{x.nicho}}{% endif %}</small><div class=a>
{% if x.listo %}<a href="/proyecto-archivo/video/{{x.rel}}" target=_blank>▶ Ver</a><a href="/proyecto-archivo/video/{{x.rel}}?bajar=1">⬇ Descargar</a>{% endif %}
{% if x.montaje %}<a href="#" data-q="linea" data-r="{{x.rel}}">🎞 Línea de tiempo</a>{% endif %}
{% if x.rel %}<a href="http://localhost:5001/aprobar/{{x.rel}}/" target=_blank>📋 Dashboard</a>{% endif %}
{% if x.montaje %}<a href="#" data-q="capcut" data-r="{{x.rel}}">✂️ CapCut</a>{% endif %}
{% if x.pid %}<a href="/crear?p={{x.pid}}">{% if x.listo %}Abrir ›{% else %}▶ Retomar{% endif %}</a>{% elif x.rel and not x.listo %}<a href="#" data-retomar="{{x.rel}}">▶ Retomar</a>{% endif %}{% if x.youtube %}<a href="{{x.youtube}}" target=_blank>▶ Ver en YouTube</a>{% endif %}{% if x.personaje %}<a href="/miniaturas?q={{x.personaje|urlencode}}">🖼 Inspiración</a>{% endif %}</div>
{% if x.rel %}<details data-rel="{{x.rel}}"><summary>Miniaturas{% if x.listo and not x.youtube %} y subida{% endif %}</summary>
<div class=m>{% for n, hay, estado in x.minis %}<div>{% if hay %}<img loading=lazy class="{{estado}}" src="/dash/video/{{x.rel}}/miniatura/{{n}}" onclick="window.open(this.src)"><br><button data-mini="approve" data-n={{n}}>✓</button> <button data-mini="reject" data-n={{n}}>✗</button> {% else %}<small>sin miniatura {{n}}</small><br>{% endif %}<button data-regen={{n}} title="Regenerar miniatura {{n}}">🔄</button></div>{% endfor %}</div>
<small>Para 🔄:</small> <input type=number class=edad value=50 min=10 max=100 style="width:60px" title="Edad"> <input type=text class=cifra placeholder="Cifra: 5 MILLONES" size=14> <label><small><input type=checkbox class=mujer> mujer</small></label>
{% if x.listo and not x.youtube %}<p><select class=canal><option value="">— elige canal —</option>{% for c in canales %}<option value="{{c}}">{{c[:-5]}}</option>{% endfor %}</select> <select class=priv><option value=private>Privado</option><option value=unlisted>No listado</option><option value=public>Público</option></select> <button data-subir>⬆ Subir a YouTube</button></p>{% endif %}</details>{% endif %}</div></div>{% endfor %}</div>
<script>
const cs=[...document.querySelectorAll('.c')];let est='todos',can='';
function fila(id,ops,sel,poner){const d=document.getElementById(id);d.innerHTML='';ops.forEach(([v,n,k])=>{const b=document.createElement('button');b.textContent=n+' '+k;b.className=v===sel?'on':'';b.onclick=()=>{poner(v);pintar()};d.appendChild(b)})}
function pintar(){
  const l=c=>c.dataset.f==='Completado';
  fila('estados',[['todos','Todos',cs.length],['curso','En proceso',cs.filter(c=>!l(c)).length],['listos','Completado',cs.filter(l).length]],est,v=>est=v);
  fila('canales',[['','📁 Todas las carpetas',cs.length],...[...new Set(cs.map(c=>c.dataset.c))].sort().map(n=>[n,'📁 '+n,cs.filter(c=>c.dataset.c===n).length])],can,v=>can=v);
  cs.forEach(c=>c.hidden=(est==='listos'&&!l(c))||(est==='curso'&&l(c))||(can&&c.dataset.c!==can))}
document.querySelectorAll('.x').forEach(b=>b.onclick=async()=>{if(!confirm('¿Mover este video al backup? Se borra solo en 30 días.'))return;
  const r=await (await fetch('/proyecto-ocultar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({clave:b.dataset.k})})).json();alert(r.mensaje);location.reload()});
document.querySelectorAll('[data-retomar]').forEach(a=>a.onclick=async ev=>{ev.preventDefault();
  const r=await (await fetch('/proyecto-retomar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rel:a.dataset.retomar})})).json();
  if(r.pid)location.href='/crear?p='+r.pid;else alert(r.mensaje)});
document.querySelectorAll('[data-q]').forEach(a=>a.onclick=async ev=>{ev.preventDefault();const t=a.textContent;a.textContent='⏳ Abriendo…';
  const ir=cuerpo=>fetch('/proyecto-abrir/'+a.dataset.q,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cuerpo)}).then(x=>x.json());
  let r=await ir({rel:a.dataset.r});
  if(r.ocupada&&r.puede_cerrar&&confirm(r.mensaje+'\\n\\n¿Cerrar esa y abrir la de este video?\\n(Lo que no hayas guardado de esa aprobación se pierde.)'))r=await ir({rel:a.dataset.r,reemplazar:true});
  a.textContent=t;alert((r.ok?'':'⛔ ')+r.mensaje)});
const enviar=(ruta,cuerpo)=>fetch('/dash/'+ruta,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cuerpo)}).then(r=>r.json()).catch(()=>({ok:false,error:'El dashboard no responde'}));
document.querySelectorAll('details[data-rel]').forEach(d=>{const rel=d.dataset.rel,v=s=>d.querySelector(s);
  d.querySelectorAll('[data-mini]').forEach(b=>b.onclick=async()=>{const r=await enviar('api/'+b.dataset.mini+'_thumbnail',{personaje:rel,num:+b.dataset.n});if(!r.ok)return alert(r.error);
    b.parentNode.querySelector('img').className=b.dataset.mini==='approve'?'aprobada':'rechazada'});
  d.querySelectorAll('[data-regen]').forEach(b=>b.onclick=async()=>{const n=+b.dataset.regen;if(!confirm('¿Generar de nuevo la miniatura '+n+'?'))return;b.textContent='⏳';
    const r=await enviar('api/regen_thumbnail/'+rel,{num:n,edad:v('.edad').value,cifra:v('.cifra').value.trim(),mujer:v('.mujer').checked});if(!r.ok){b.textContent='🔄';return alert(r.error)}
    const t=setInterval(async()=>{const e=await (await fetch('/dash/api/regen_status/'+rel+'/'+n)).json();if(e.running)return;clearInterval(t);if(e.returncode)alert('No se pudo generar: '+(e.log_tail||[]).slice(-3).join(' '));location.reload()},8000)});
  const s=v('[data-subir]');if(s)s.onclick=async()=>{const c=v('.canal'),p=v('.priv');if(!c.value)return alert('Elige el canal');if(!confirm('¿Subir '+rel+' al canal '+c.selectedOptions[0].text+' como '+p.selectedOptions[0].text+'?'))return;
    s.disabled=true;s.textContent='⏳ Subiendo…';const r=await enviar('api/upload/'+rel,{canal_json:c.value,privacidad:p.value});if(!r.ok){s.disabled=false;s.textContent='⬆ Subir a YouTube';return alert(r.error)}
    const t=setInterval(async()=>{const e=await (await fetch('/dash/api/upload_status/'+rel)).json();if(e.running)return;clearInterval(t);alert(e.returncode?'No subió: '+(e.log_tail||[]).slice(-3).join(' '):'Video subido');location.reload()},5000)}});
pintar();
</script>"""


def vista():
    return render_template_string(PAGINA, lista=tarjetas(), canales=cola_web.canales())


def api(pid):
    if request.method == "POST":
        guardar(pid, "estado", request.get_json() or {})
        try:
            llevar_referencias(pid)
        except Exception as ex:      # guardar nunca falla por esto; se reintenta en el siguiente guardado
            print("No pude copiar los videos de referencia:", str(ex)[:150])
        try:
            __import__("precorte").programar(pid)
        except Exception as ex:
            print("No pude adelantar el corte:", str(ex)[:150])
        return jsonify(ok=True)
    return jsonify(leer(pid))
