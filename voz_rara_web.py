"""Paso 9 de «Crear video»: aviso de los párrafos donde la voz cambia de tono y botón para regrabar solo ese párrafo (voz_rara.py)."""
import json, os, pathlib, subprocess, sys, threading

from flask import abort, jsonify, request, send_file

import proyectos_web
import voz_prueba
import voz_rara

RAIZ = pathlib.Path(__file__).resolve().parent
candado = threading.Lock()
revisando, procesos, fallos = set(), {}, {}


def _revisar(pid, c):
    try:
        voz_rara.revisar(c)
        fallos.pop(pid, None)
    except Exception as e:
        fallos[pid] = str(e)[:160]
    finally:
        revisando.discard(pid)


def _grabando(c):
    """El id del párrafo que se está grabando ahora mismo; '' si ninguno. Sirve aunque se haya reiniciado la app."""
    f = voz_rara.carpeta_regrabar(c) / "grabando.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    p = procesos.get(d["pid"])
    if p:
        return d["id"] if p.poll() is None else ""
    r = subprocess.run(["ps", "-o", "command=", "-p", str(d["pid"])], capture_output=True, text=True).stdout
    return d["id"] if "voz_rara.py grabar" in r else ""


def _ocupado(c):
    """Por qué no se puede cambiar el audio ahora; '' si se puede."""
    import armar_todo, cola_noche
    rel = str(c.relative_to(RAIZ))
    if armar_todo.vivo(c, "armar|todo|zip|flow|linea"):
        return "Este video se está armando: espera a que termine"
    if any(v["carpeta"] == rel and v["estado"] == "corriendo" for v in cola_noche.leer()):
        return "La cola está haciendo este video: espera a que termine"
    if subprocess.run(["pgrep", "-f", rf"render(_dinastia)?\.py .*{c.name}/?( |$)"], capture_output=True).returncode == 0:
        return "Este video se está renderizando: espera a que termine"
    return ""


def estado(pid):
    import motor_web
    c = motor_web.carpeta_de(pid)
    listo = c and (c / f"{c.name}.mp3").exists() and (c / f"{c.name}.srt").exists() and not motor_web.voz.get(pid, {}).get("ocupado")
    if request.method == "POST":
        if not listo:
            return jsonify(error="Primero tiene que estar lista la voz")
        d = request.get_json(silent=True) or {}
        ident, que = str(d.get("id", "")), d.get("accion")
        with candado:
            if _grabando(c):
                return jsonify(error="Ya se está grabando un párrafo: espera a que termine")
            datos, t = voz_rara.buscar(c, ident)
            if not t:
                return jsonify(error="Ese tramo ya no está: recarga la página")
            if que == "ignorar":
                t["ignorado"] = True
                voz_rara._guardar(c, datos)
                return jsonify(error="")
            if que == "usar":
                return jsonify(error=_ocupado(c) or voz_rara.usar(c, ident))
            if que == "grabar" and not t.get("sin_corte"):
                aj = (proyectos_web.leer(pid).get("estado") or {}).get("voz_ajustes")
                log = RAIZ / "logs" / f"regrabar_{c.name}.log"
                with open(log, "w") as f:      # proceso propio: sigue aunque se reinicie la app, y así no se paga dos veces
                    p = subprocess.Popen([sys.executable, str(RAIZ / "voz_rara.py"), "grabar", str(c), ident], cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT,
                                         env=dict(os.environ, **voz_prueba.entorno(aj)), start_new_session=True)
                procesos[p.pid] = p
                (voz_rara.carpeta_regrabar(c) / "grabando.json").write_text(json.dumps({"id": ident, "pid": p.pid}))
                return jsonify(error="")
        return jsonify(error="No se puede hacer eso con este tramo")
    if not listo:      # el audio acaba de llegar y se calculan los tiempos: el aviso sale ya, sin esperar
        log = RAIZ / "logs" / f"tts_{c.name}.log" if c else None
        ya = [l[2:] for l in log.read_text(encoding="utf-8", errors="ignore").splitlines() if l.startswith("⚠ La ")] if log and log.exists() and (c / f"{c.name}.mp3").exists() else []
        return jsonify(listo=False, partes=ya, tramos=[])
    d = voz_rara.leer(c)
    grabando = _grabando(c)
    if d is None and pid not in fallos and not grabando:
        with candado:
            if pid not in revisando:
                revisando.add(pid)
                threading.Thread(target=_revisar, args=(pid, c), daemon=True).start()
    ultimo = RAIZ / "logs" / f"regrabar_{c.name}.log"
    linea = next((l for l in reversed(ultimo.read_text(encoding="utf-8", errors="ignore").splitlines()) if l.startswith("⛔")), "") if ultimo.exists() else ""
    tramos = []
    for t in (d or {}).get("tramos", []):
        if t.get("ignorado"):
            continue
        r = voz_rara.rutas(c, t)
        tramos.append({**{k: t.get(k) for k in ("id", "texto", "letras", "desde", "hasta", "sin_corte", "sigue_aguda")}, "error": t.get("error") or "",
                       "grabando": grabando == t["id"], "nuevo": int(r["nuevo"].stat().st_mtime) if r["nuevo"].exists() and grabando != t["id"] else 0})
    return jsonify(listo=True, partes=voz_rara.aviso_partes(c), revisando=pid in revisando, fallo=fallos.get(pid, ""), tramos=tramos, grabando=bool(grabando), aviso="" if grabando else linea,
                   cambiados=len((d or {}).get("cambiados", [])), video=any(c.glob(f"{c.name}_final*.mp4")))


def audio(pid):
    """El tramo con 3 segundos de contexto: como está ahora (antes) o con el párrafo nuevo ya pegado (nuevo)."""
    import motor_web
    c, cual = motor_web.carpeta_de(pid), request.args.get("cual")
    _, t = voz_rara.buscar(c, request.args.get("id", "")) if c else (None, None)
    if not t or cual not in ("antes", "nuevo"):
        abort(404)
    f = voz_rara.rutas(c, t)[cual]
    if cual == "antes" and not f.exists():
        voz_rara.trozo_viejo(c, t)
    if not f.exists():
        abort(404)
    return send_file(f, conditional=True)
