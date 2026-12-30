#!/usr/bin/env python3
"""Copia en iCloud del programa, las reglas y los textos de cada video. SIN videos, audios, imágenes ni claves.
   python3 respaldo.py   →  iCloud Drive/Respaldo Canales/canales_AAAA-MM-DD_HHMM.zip"""
import pathlib, re, time, zipfile

CASA = pathlib.Path.home()
RAIZ = pathlib.Path(__file__).resolve().parent
GUARDAR = 30      # copias que se conservan
DESTINO = CASA / "Library/Mobile Documents/com~apple~CloudDocs/Respaldo Canales"
TEXTO = {".py", ".md", ".json", ".sh", ".txt", ".html", ".css", ".js", ".ts", ".tsx", ".srt", ".csv", ".swift", ".applescript", ".plist"}
FUERA_DIR = {"node_modules", "__pycache__", ".git", ".remotion", "_jsonytapi", "jsonytapi", "tokens", "logs", "_logs", "clips", "voces", "_musica", "_musica_banco"}
SECRETO_NOMBRE = re.compile(r"client_secret|token|cookie|backup-codes|credential|password|_key|\.env|\.pickle", re.I)
SECRETO_DENTRO = re.compile(r"AIza[A-Za-z0-9_-]{25,}|sk-[A-Za-z0-9_-]{24,}|BSA[A-Za-z0-9_-]{24,}|GOCSPX-|\"refresh_token\"|-----BEGIN [A-Z ]*PRIVATE KEY"
                            r"|(?i:api_?key|secret|token|password)\s*[=:]\s*[\"'][A-Za-z0-9_\-]{20,}[\"']")


def archivos():
    zonas = [(RAIZ, "Canales"), (CASA / ".claude/skills", "claude/skills"), (CASA / ".claude/projects", "claude/memoria")]
    for base, nombre in zonas:
        for f in base.rglob("*"):
            partes = f.relative_to(base).parts
            if not f.is_file() or f.suffix.lower() not in TEXTO or FUERA_DIR & set(partes[:-1]) or any(x.startswith(".venv") or x in ("venv", "site-packages") for x in partes[:-1]) or SECRETO_NOMBRE.search(f.name) or f.stat().st_size > 3_000_000:
                continue
            if nombre == "claude/memoria" and "memory" not in partes:      # de las sesiones solo la memoria, no las conversaciones
                continue
            yield f, f"{nombre}/{f.relative_to(base)}"
    if (CASA / ".claude/CLAUDE.md").exists():
        yield CASA / ".claude/CLAUDE.md", "claude/CLAUDE.md"


def respaldar():
    DESTINO.mkdir(parents=True, exist_ok=True)
    zip_ = DESTINO / f"canales_{time.strftime('%Y-%m-%d_%H%M')}.zip"
    hechos, saltados = 0, []
    with zipfile.ZipFile(zip_, "w", zipfile.ZIP_DEFLATED) as z:
        for f, dentro in archivos():
            texto = f.read_text(encoding="utf-8", errors="ignore")
            if SECRETO_DENTRO.search(texto):
                if f.suffix.lower() == ".json":      # un JSON con claves es un archivo de credenciales: entero fuera
                    saltados.append(dentro)
                    continue
                limpio = SECRETO_DENTRO.sub("CLAVE_QUITADA", texto)      # el código se guarda, sin la clave
                z.writestr(dentro, limpio)
                saltados.append(dentro + " (copiado sin la clave)")
            else:
                z.write(f, dentro)
            hechos += 1
        z.writestr("LEEME.txt", "Respaldo del programa de canales. No incluye videos, audios, imágenes ni claves.\n"
                   "Restaurar: descomprimir; 'Canales' va en Descargas y 'claude/skills' en ~/.claude/skills.\n"
                   "Archivos con claves (fuera o copiados sin ellas; si falta una, hay que volver a ponerla):\n" + "\n".join(saltados))
    for viejo in sorted(DESTINO.glob("canales_*.zip"))[:-GUARDAR]:     # solo se quedan las últimas copias
        viejo.unlink()
    return zip_, hechos, saltados


def instalar():
    """Que se haga solo cada día a las 22:00 (si el Mac estaba dormido, al despertar)."""
    import os, plistlib, subprocess, sys
    plist = CASA / "Library/LaunchAgents/com.canales.respaldo.plist"
    registro = str(CASA / "Library/Logs/canales/respaldo.log")      # launchd no puede escribir en Descargas
    pathlib.Path(registro).parent.mkdir(parents=True, exist_ok=True)
    plist.write_bytes(plistlib.dumps({"Label": "com.canales.respaldo", "EnvironmentVariables": {"LANG": "es_ES.UTF-8"}, "ProgramArguments": ["/opt/homebrew/bin/python3", str(RAIZ / "respaldo.py")],
                                      "StartCalendarInterval": {"Hour": 22, "Minute": 0}, "StandardOutPath": registro, "StandardErrorPath": registro}))
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", str(plist)], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)], check=True)


if __name__ == "__main__":
    import sys
    if "instalar" in sys.argv:
        instalar()
        print("✓ Respaldo diario a las 22:00")
        sys.exit(0)
    z, n, fuera = respaldar()
    print(f"{z}\n{n} archivos · {z.stat().st_size / 1e6:.1f} MB · {len(fuera)} con claves (quitadas)")
    print("\n".join(fuera[:15]))
