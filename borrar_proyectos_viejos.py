#!/usr/bin/env python3
"""
Borra carpetas de proyectos de video con más de 30 días de antigüedad.
Corre el último día del mes. Solo toca carpetas con MP4 Y subidas a YouTube (upload_info.json):
un video renderizado que aún no se subió NUNCA se borra.
El montaje se CONSERVA para apelaciones a YouTube (usuario, 2026-12-24): proyecto de CapCut, los archivos que usa,
guion y textos, y la voz. Se borra el resto (video final incluido). Si no se puede guardar el montaje, no se toca.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timedelta

BASE = Path("/Users/anyelocuesta/Downloads/Canales")
LOG_FILE = BASE / "logs" / "borrar_proyectos_viejos.log"
DIAS = 30

EXCLUIR = {
    "_config", "_jsonytapi", "_logs", "_memory", "_musica", "__pycache__",
    "logs", "memory", "referencias", "config",
}


def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def es_ultimo_dia_del_mes() -> bool:
    manana = datetime.now() + timedelta(days=1)
    return manana.day == 1


def antiguedad_dias(folder: Path) -> float:
    """Días desde la última modificación de la carpeta."""
    return (datetime.now().timestamp() - folder.stat().st_mtime) / 86400


def tiene_mp4(folder: Path) -> bool:
    return any(folder.glob("*.mp4"))


TEXTOS = {".txt", ".srt", ".md", ".json", ".command"}


def a_borrar(proyecto: Path):
    """Archivos que no forman parte del montaje. None si no hay proyecto de CapCut del que saber qué usa."""
    info = proyecto / "capcut" / "draft_info.json"
    if not info.exists():
        return None
    materiales = json.loads(info.read_text(encoding="utf-8"))["materials"]
    usados = {Path(m["path"]).resolve() for g in ("videos", "audios") for m in materiales.get(g, []) if m.get("path")}
    if not usados or not all(f.exists() for f in usados):
        return None
    return [f for f in proyecto.rglob("*") if (f.is_file() or f.is_symlink()) and f.resolve() not in usados
            and f.relative_to(proyecto).parts[0] not in ("capcut", "node_modules")
            and not (f.suffix.lower() in TEXTOS and "_trabajo" not in f.parts)]


def detectar_canales() -> list[Path]:
    canales = []
    for item in sorted(BASE.iterdir()):
        if not item.is_dir():
            continue
        if item.name in EXCLUIR or item.name.startswith(".") or item.name.startswith("_"):
            continue
        if any(sub.is_dir() and tiene_mp4(sub) for sub in item.iterdir()):
            canales.append(item)
    return canales


def main(dry_run=False, forzar=False):
    if not forzar and not es_ultimo_dia_del_mes():
        print(f"Hoy no es el último día del mes. Usa --forzar para ejecutar igual.")
        return

    modo = "DRY-RUN" if dry_run else "REAL"
    log(f"=== Borrar proyectos >30 días [{modo}] ===")

    total_liberado = 0
    borrados = 0
    limite = datetime.now() - timedelta(days=DIAS)

    for canal in detectar_canales():
        for proyecto in sorted(canal.iterdir()):
            if not proyecto.is_dir():
                continue
            if not tiene_mp4(proyecto):
                continue
            dias = antiguedad_dias(proyecto)
            if dias < DIAS:
                continue
            if not (proyecto / "upload_info.json").exists():
                log(f"  ⏭ [{canal.name}/{proyecto.name}] {dias:.0f} días — SIN subir (no hay upload_info.json): no se toca")
                continue

            nombre = f"{canal.name}/{proyecto.name}"
            if not (proyecto / "capcut" / "draft_info.json").exists():
                if dry_run:
                    log(f"  [{nombre}] {dias:.0f} días — primero guardaría el montaje y luego borraría el resto")
                    continue
                subprocess.run([sys.executable, str(BASE / "exportar_capcut.py"), str(proyecto), "--guardar"], capture_output=True, timeout=900)
            sobran = a_borrar(proyecto)
            if sobran is None:
                log(f"  ⏭ [{nombre}] no se pudo guardar el montaje (o le faltan archivos): no se toca")
                continue

            mb = round(sum(f.lstat().st_size for f in sobran) / 1_000_000)
            if dry_run:
                log(f"  [{nombre}] {dias:.0f} días — borraría {mb} MB y conservaría el montaje")
            else:
                for f in sobran:
                    f.unlink()
                for d in sorted((d for d in proyecto.rglob("*") if d.is_dir() and not d.is_symlink()), key=lambda d: -len(d.parts)):
                    if not any(d.iterdir()):
                        d.rmdir()
                total_liberado += mb
                borrados += 1
                log(f"  ✓ [{nombre}] {dias:.0f} días — liberado {mb} MB, montaje conservado")

    if not dry_run:
        log(f"=== Total: {borrados} proyectos limpiados, {total_liberado:,} MB liberados ===")
    else:
        log("=== Fin dry-run. Usa --ejecutar para aplicar. ===")


if __name__ == "__main__":
    import sys
    dry = "--ejecutar" not in sys.argv
    forzar = "--forzar" in sys.argv
    main(dry_run=dry, forzar=forzar)
