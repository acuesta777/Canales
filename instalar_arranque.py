#!/usr/bin/env python3
"""Deja las páginas siempre activas en este Mac: arrancan al iniciar sesión y reviven si se caen.
  python3 instalar_arranque.py            instala
  python3 instalar_arranque.py quitar     lo quita
  python3 instalar_arranque.py reiniciar  tras cambiar código"""
import os, pathlib, plistlib, shutil, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
PAGINAS = {"estilos": "estilos_web.py", "dashboard": "dashboard.py", "pasos": "panel_pasos.py"}
AGENTES, LOGS = pathlib.Path.home() / "Library" / "LaunchAgents", pathlib.Path.home() / "Library" / "Logs" / "canales"
USUARIO = f"gui/{os.getuid()}"

accion = (sys.argv[1:] or ["instalar"])[0]
LOGS.mkdir(parents=True, exist_ok=True)
for nombre, guion in PAGINAS.items():
    etiqueta = f"com.canales.{nombre}"
    plist = AGENTES / f"{etiqueta}.plist"
    if accion == "reiniciar":
        subprocess.run(["launchctl", "kickstart", "-k", f"{USUARIO}/{etiqueta}"], check=True)
        continue
    subprocess.run(["launchctl", "bootout", f"{USUARIO}/{etiqueta}"], capture_output=True)
    if accion == "quitar":
        plist.unlink(missing_ok=True)
        continue
    with open(plist, "wb") as f:
        plistlib.dump({"Label": etiqueta, "ProgramArguments": [shutil.which("python3"), str(RAIZ / guion)], "WorkingDirectory": str(RAIZ),
                       "EnvironmentVariables": {"PATH": f"/opt/homebrew/bin:/usr/local/bin:{pathlib.Path.home()}/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "es_ES.UTF-8", "PYTHONUNBUFFERED": "1"},
                       "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10, "AbandonProcessGroup": True,
                       "StandardOutPath": str(LOGS / f"{nombre}.log"), "StandardErrorPath": str(LOGS / f"{nombre}.log")}, f)
    subprocess.run(["launchctl", "bootstrap", USUARIO, str(plist)], check=True)
print("✓", accion)
