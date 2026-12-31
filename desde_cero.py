#!/usr/bin/env python3
"""desde_cero.py — aparta lo GENERADO de un video (clips, imágenes, planos, descargas) a una carpeta de respaldo, para volver a armarlo limpio.

No borra nada: mueve. Se queda lo que no se genera: voz, guion, tiempos, línea de tiempo, fotos del protagonista, mezcla del relleno y música.
Lo usan «Volver al video completo» (voz_prueba.salir_cinco) y la cola cuando ya existe la versión manual (cola_noche.hacer).
"""
import json, pathlib, shutil

GENERADO = ("clips", "03-imagenes", "_trabajo", "_backup_planos", "capcut", "yt_busqueda", "render_used_order.json", "resumen_tipos.md", "Abrir en CapCut.command")
MONTAJE = ("aprobados.json", "clips_en_planos.json", "cortes_referencia.json", "estado_armar.json", "estado_zip.json", "etiquetas_marco.json", "fichas.json",
           "fotos_validadas.json", "juez_vision.json", "relleno_propuesta.json", "referencia_limpieza.json", "televisores_referencia.json", "validacion_visual.json", "_miniaturas")
ORDEN = ("clips_order", "deleted_yt_clips", "rejected_yt_clips")


def apartar(carpeta, destino, extra=(), quitar_meta=()):
    """Mueve lo generado a `destino` y limpia el orden de clips de metadata.json. Devuelve lo que movió."""
    c, destino = pathlib.Path(carpeta), pathlib.Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    movido = []
    for sub, nombres in (("", (*GENERADO, *extra)), ("05-montaje", MONTAJE)):
        for n in nombres:
            f = c / sub / n
            if f.exists():
                (destino / sub).mkdir(exist_ok=True)
                shutil.move(str(f), str(destino / sub / n))
                movido.append(f"{sub}/{n}".lstrip("/"))
    for d in ("clips/fotos", "clips/google", "03-imagenes"):
        (c / d).mkdir(parents=True, exist_ok=True)
    mp = c / "metadata.json"
    if mp.exists():
        shutil.copy2(mp, destino / "metadata.json")
        m = json.loads(mp.read_text(encoding="utf-8"))
        for k in (*ORDEN, *quitar_meta):
            m.pop(k, None)
        mp.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    return movido
