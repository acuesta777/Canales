"""despierto.py — mientras un trabajo corre, la Mac no se duerme NI apaga la pantalla.
Con la pantalla apagada el navegador que dibuja los planos animados se queda esperando y cada plano falla por tiempo (Puma, 30-12-2026: 9 fallos seguidos)."""
import os, shutil, subprocess


def mantener(pid=None):
    try:
        poner_chrome()
    except Exception as e:
        print("  (no pude poner Chrome para los planos:", str(e)[:80] + ")")
    if not shutil.which("caffeinate"):
        return
    subprocess.Popen(["caffeinate", "-u", "-t", "10"])                              # la enciende si ya estaba apagada
    subprocess.Popen(["caffeinate", "-dims", "-w", str(pid or os.getpid())])      # y la deja encendida hasta que termine


def poner_chrome(raiz=None):
    """Deja remotion_chrome.sh como el «remotion» de cada carpeta de planos (un npm install lo quita; se vuelve a poner solo)."""
    import pathlib
    raiz = pathlib.Path(raiz or pathlib.Path(__file__).resolve().parent)
    guion = (raiz / "remotion_chrome.sh").read_text(encoding="utf-8")
    for nm in [raiz / "atlas_templates" / "_base" / "node_modules", *raiz.glob("*/node_modules")]:
        b = nm / ".bin" / "remotion"
        if not (nm / "@remotion" / "cli" / "remotion-cli.js").exists() or b.is_file() and not b.is_symlink() and b.read_text(encoding="utf-8") == guion:
            continue
        tmp = b.with_name("remotion.nuevo")
        tmp.write_text(guion, encoding="utf-8")
        tmp.chmod(0o755)
        tmp.replace(b)      # solo cambia el enlace, el programa de Remotion queda igual
