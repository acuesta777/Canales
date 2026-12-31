#!/usr/bin/env python3
"""precorte.py — corta el video de referencia apenas se elige en la página, mientras se escribe el guion.

Los clips quedan en _precorte/<proyecto>/<referencias>/clips y armar_todo.clips_base los pone en la carpeta del video sin volver a cortar
(copia instantánea del disco, casi no ocupa). Cada proyecto tiene los suyos: dos videos con la misma referencia no comparten cortes.
Uso: python3 precorte.py <proyecto>
"""
import fcntl, hashlib, json, pathlib, re, shutil, subprocess, sys, time

RAIZ = pathlib.Path(__file__).resolve().parent
RESERVA = RAIZ / "_precorte"
ESPERA = 20      # segundos quieto antes de empezar: por si todavía estás cambiando el video en la página
YT = re.compile(r"https?://(www\.|m\.)?(youtube\.com/(watch\?\S*v=|shorts/|live/)|youtu\.be/)[\w-]{11}\S*$")
JUNTO = ("cortes_referencia.json", "referencia_limpieza.json", "televisores_referencia.json")      # lo que el corte averigua del video


def carpeta(pid, refs):
    return RESERVA / pid / hashlib.sha1(json.dumps(sorted(refs), ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def listo(d):
    return (d / "clips" / "_referencias.json").exists()


def validas(refs):
    import referencias_web
    return bool(refs) and all(YT.match(r) or referencias_web.es_local(r) for r in refs)


def cortar(pid, refs):
    """Corta (o espera al que ya está cortando). -> ¿quedó?"""
    import armar_todo
    d = carpeta(pid, refs)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".corte.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        if listo(d):
            return True
        if (d / "clips").exists():      # un corte que quedó a medias: se aparta y se empieza limpio
            (d / "clips").rename(d / f"clips_a_medias_{time.strftime('%Y%m%d_%H%M%S')}")
        (d / "clips").mkdir()
        (d / "05-montaje").mkdir(exist_ok=True)
        (d / "metadata.json").write_text(json.dumps({"referencias": refs}, ensure_ascii=False), encoding="utf-8")
        return bool(armar_todo._cortar(d, d / "clips", armar_todo.CLIPS_TOTAL)) and listo(d)


def traer(c, d):
    """Copia los clips ya cortados a la carpeta del video (clon de APFS; si el disco no puede, copia normal)."""
    (c / "clips").mkdir(exist_ok=True)
    (c / "05-montaje").mkdir(exist_ok=True)
    fs = sorted((d / "clips").iterdir(), key=lambda f: f.name == "_referencias.json")      # el sello, al final
    for f in fs + [d / "05-montaje" / n for n in JUNTO if (d / "05-montaje" / n).exists()]:
        a = c / f.relative_to(d)
        if not f.is_file() or a.exists():
            continue
        if subprocess.run(["cp", "-cp", str(f), str(a)], capture_output=True).returncode:
            shutil.copy2(f, a)
    return True


def elegidas(pid):
    """Las referencias que tiene ahora la página, o [] si no toca adelantar nada."""
    import proyectos_web, referencias_web
    e = proyectos_web.leer(pid).get("estado", {})
    if e.get("prueba") or e.get("corta"):      # en las pruebas solo se cortan los pocos clips que piden los huecos
        return []
    refs = referencias_web.lista(e.get("url", ""))
    return refs if validas(refs) else []


def programar(pid):
    """La página acaba de guardar: si hay referencia nueva, se corta en segundo plano. Una vez por referencia."""
    refs = elegidas(pid)
    if not refs:
        return False
    d = carpeta(pid, refs)
    info = __import__("proyectos_web").leer(pid).get("carpeta") or {}
    c = RAIZ / info["rel"] if info.get("rel") else None
    if (d / "pedido").exists() or listo(d) or c and (c / f"{c.name}_final.mp4").exists():
        return False
    sello = c / "clips" / "_referencias.json" if c else None
    import armar_todo
    # el video ya tiene sus clips (los de antes no traen sello: abrir un proyecto viejo no debe ponerse a cortar)
    if c and (json.loads(sello.read_text(encoding="utf-8")) == sorted(refs) if sello.exists() else armar_todo._hay_clips(c / "clips")):
        return False
    d.mkdir(parents=True, exist_ok=True)
    (d / "pedido").touch()
    log = RAIZ / "logs" / f"precorte_{pid}.log"
    log.parent.mkdir(exist_ok=True)
    with open(log, "w") as salida:
        subprocess.Popen(["nice", "-n", "10", sys.executable, str(RAIZ / "precorte.py"), pid, *refs], cwd=RAIZ, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)
    return True


def estado(pid):
    """Texto corto para la página."""
    refs = elegidas(pid)
    if not refs:
        return ""
    d = carpeta(pid, refs)
    if listo(d):
        return f"✅ Video de referencia ya cortado ({len(list((d / 'clips').glob('*.mp4')))} clips)"
    if subprocess.run(["pgrep", "-f", f"precorte.py {pid} "], capture_output=True).returncode == 0:
        return "⏳ Cortando el video de referencia mientras sigues con el guion…"
    return "⚠ No se pudo adelantar el corte: se hará al armar" if (d / "fallo").exists() else ""


def vista(pid):
    from flask import jsonify
    return jsonify(texto=estado(pid) if re.fullmatch(r"[0-9a-f]{8}", pid) else "")


def main(pid, refs):
    time.sleep(ESPERA)
    d = carpeta(pid, refs)
    if elegidas(pid) != refs:      # lo cambiaste mientras tanto
        (d / "pedido").unlink(missing_ok=True)
        return 0
    try:
        ok = cortar(pid, refs)
    except (Exception, SystemExit) as e:
        print("⚠", str(e)[:200])
        ok = False
    (d / "fallo").unlink(missing_ok=True) if ok else (d / "fallo").touch()
    return 0 if ok else 1


if __name__ == "__main__":
    if shutil.which("caffeinate"):
        import os
        subprocess.Popen(["caffeinate", "-ims", "-w", str(os.getpid())])      # cortar no necesita la pantalla
    sys.exit(main(sys.argv[1], sys.argv[2:]))
