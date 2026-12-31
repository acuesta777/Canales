#!/usr/bin/env python3
"""remotion_vigilado.py — lanza Remotion con el Chrome del Mac y no lo deja colgado.
Si pasa SILENCIO segundos sin avanzar, corta ese intento y empieza otro (3 en total; el último, con el navegador propio de Remotion).
Lo llama remotion_chrome.sh. Uso: remotion_vigilado.py <remotion-cli.js> render|still …"""
import os, pathlib, shutil, signal, subprocess, sys, tempfile, threading, time

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SILENCIO = float(os.environ.get("REMOTION_SILENCIO") or 60)
INTENTOS = 3
if not os.environ.get("REMOTION_SILENCIO") and os.getloadavg()[0] > 4 * (os.cpu_count() or 8):
    SILENCIO = 170      # Mac muy cargado: va lento, no colgado; cortarlo solo lo carga más (3 × 170 cabe en los 600 s de quien llama)


# el navegador no abrió o se cayó: es cosa del momento (Mac cargado), no del plano → se intenta otra vez
PASAJERO = ("trying to connect to the browser", "Failed to launch the browser", "Target closed", "Session closed", "browser crashed", "Page crashed", "ECONNRESET", "socket hang up")


def cerrar_navegador(tmp):
    """Chrome vive en su propio grupo: matar a Remotion no lo cierra y quedaba abierto gastando memoria. Se reconoce porque su perfil
    está en la carpeta temporal de ESTE intento, así que nunca toca el Chrome del usuario ni el de otro plano."""
    for _ in range(3):
        ps = subprocess.run(["ps", "-Axww", "-o", "pid=,command="], capture_output=True, text=True).stdout
        suyos = [int(l.split(None, 1)[0]) for l in ps.splitlines() if tmp + "/" in l and int(l.split(None, 1)[0]) != os.getpid()]
        if not suyos:
            break
        for pid in suyos:
            try:
                os.killpg(pid, signal.SIGKILL) if os.getpgid(pid) == pid else os.kill(pid, signal.SIGKILL)      # jefe de grupo: con todos sus hijos
            except (ProcessLookupError, PermissionError):
                pass
        time.sleep(0.3)
    shutil.rmtree(tmp, ignore_errors=True)


def intento(orden):
    tmp = tempfile.mkdtemp(prefix="rv_", dir="/tmp")      # ruta corta: Chrome no admite rutas largas en su perfil
    try:
        return _intento(orden, tmp)
    finally:
        cerrar_navegador(tmp)


def _intento(orden, tmp):
    p = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, env={**os.environ, "TMPDIR": tmp})
    ultimo, dicho = [time.time()], []
    def pasar(de, a):
        while trozo := os.read(de.fileno(), 65536):
            ultimo[0] = time.time()
            a.buffer.write(trozo); a.flush()
            if a is sys.stderr:
                dicho.append(trozo.decode("utf-8", "ignore")); del dicho[:-50]
    hilos = [threading.Thread(target=pasar, args=x, daemon=True) for x in ((p.stdout, sys.stdout), (p.stderr, sys.stderr))]
    [h.start() for h in hilos]
    def matar(*_):
        for s in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(p.pid, s)
            except (ProcessLookupError, PermissionError):
                pass
            time.sleep(1)
    def fin(*_):
        matar(); cerrar_navegador(tmp); os._exit(143)
    signal.signal(signal.SIGTERM, fin); signal.signal(signal.SIGINT, fin)
    padre = os.getppid()
    while p.poll() is None:
        time.sleep(0.2)
        if os.getppid() != padre:      # quien lo pidió ya no está (Detener, tiempo agotado): no se deja trabajando solo
            fin()
        if time.time() - ultimo[0] > SILENCIO:
            matar()
            return None
    [h.join(5) for h in hilos]
    if p.returncode and any(x in "".join(dicho) for x in PASAJERO):
        return "navegador"
    return p.returncode


def main(cli, args):
    for k in range(1, INTENTOS + 1):
        chrome = pathlib.Path(CHROME).exists() and k < INTENTOS and not any(a.startswith("--browser-executable") for a in args)
        r = intento(["node", cli, *args, *([f"--browser-executable={CHROME}", "--chrome-mode=chrome-for-testing"] if chrome else [])])
        if r == "navegador":
            print(f"⏱ el navegador no abrió o se cayó: intento {k} fallido" + (", va otro" if k < INTENTOS else ""), file=sys.stderr, flush=True)
            time.sleep(5 if k < INTENTOS else 0)
            continue
        if r is not None:
            return r if r >= 0 else 1
        print(f"⏱ {SILENCIO:.0f} s sin avanzar: intento {k} cortado" + (", va otro" if k < INTENTOS else ""), file=sys.stderr, flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
