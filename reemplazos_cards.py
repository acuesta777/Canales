#!/usr/bin/env python3
"""reemplazos_cards.py — botón «Rechazar» del dashboard para imágenes web y planos animados (timeline nuevo).

· imagen web  → otra candidata ya descargada de la MISMA búsqueda (sin gastar créditos), que no se use en otro segmento.
               Si no queda ninguna, avisa: «Buscar otra (Brave)» de la página de aprobación sigue siendo la que gasta un crédito.
· plano animado → otro estilo de la tabla de momentos (momentos_planos.py) para el MISMO momento, que no se haya usado en el video.
               Las fichas no se reemplazan aquí.
Lo rechazado no se borra: va a 03-imagenes/_rechazados/.
"""
import json, pathlib, shutil, subprocess, sys, time

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))


def _cargar(carpeta):
    p = pathlib.Path(carpeta) / "05-montaje" / "timeline.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


def _apartar(carpeta, clip):
    """Mueve un clip rechazado a 03-imagenes/_rechazados/ (nunca se borra)."""
    clip = pathlib.Path(clip)
    if clip.exists():
        dest = pathlib.Path(carpeta) / "03-imagenes" / "_rechazados"
        dest.mkdir(exist_ok=True)
        shutil.move(str(clip), str(dest / f"{int(time.time())}_{clip.name}"))


def imagen_web(carpeta, sid):
    import agregar_imagenes as ag
    from PIL import Image
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p, tl = _cargar(carpeta)
    seg = next((s for s in tl["visual_timeline"] if s["segment_id"] == sid), None)
    if not seg or seg.get("type") != "imagen_web":
        return {"ok": False, "error": "ese card no es una imagen web"}
    actual = seg.get("imagen") or ""
    usadas = {s.get("imagen") for s in tl["visual_timeline"] if s.get("imagen")}
    cand = carpeta / "web_candidatas"
    rutas = []
    for r in sorted(cand.glob(f"{ag._prefijo(seg)}_*.jpg")):
        rel = str(r.relative_to(carpeta))
        try:
            if rel in usadas or min(Image.open(r).size) < 600:
                continue
        except Exception:
            continue
        rutas.append(r)
    if not rutas:
        return {"ok": False, "error": "no quedan más candidatas de esta búsqueda; usa «Buscar otra (Brave)» en la página de aprobación (gasta un crédito)"}
    try:
        nueva = ag._elegir(carpeta, seg, rutas)          # la que mejor encaja con lo narrado
    except Exception:
        nueva = rutas[0]
    sal = carpeta / "03-imagenes" / f"imagen_{seg['type']}_{sid}.mp4"
    _apartar(carpeta, sal)
    if not ag._clip_desde_imagen(nueva, sal, seg["duration"]):
        return {"ok": False, "error": "no se pudo animar la imagen nueva"}
    seg["imagen"] = str(nueva.relative_to(carpeta))
    seg["fuente_imagen"] = "gratis"
    seg["clip_path"] = str(sal)
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    try:      # la imagen nueva también va en su marco, para que la card muestre lo mismo que el render
        import enmarcar_flow
        enmarcar_flow.enmarcar_web(carpeta)
    except Exception:
        pass
    return {"ok": True, "imagen": seg["imagen"], "anterior": actual}


def plano(carpeta, sid):
    import momentos_planos, timeline_nuevo
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p, tl = _cargar(carpeta)
    segs = tl["visual_timeline"]
    seg = next((s for s in segs if s["segment_id"] == sid), None)
    if not seg or seg.get("type") != "plano_animado":
        return {"ok": False, "error": "ese card no es un plano animado"}
    if "ficha" in seg or seg.get("atlas_id") == "ficha":
        return {"ok": False, "error": "las fichas no se reemplazan aquí"}
    momento = seg.get("momento") or ""
    ids, malos = timeline_nuevo._ids_estilos()
    usados = {s.get("atlas_id") for s in segs if s.get("type") == "plano_animado"}
    texto = seg.get("covers_text", "")
    libres = []
    for nombre in momentos_planos.estilos_de(momento):
        aid = ids.get(nombre)
        if not aid or aid in usados or aid in malos:
            continue
        if aid in ("V04", "#07") and not timeline_nuevo._recorrido_ok(texto):
            continue
        if aid == "V06" and not __import__("planos_nuevos").comparacion(texto):
            continue            # la Comparación necesita dos cifras dichas; sin ellas sale vacía
        libres.append(nombre)
    if not libres:
        return {"ok": False, "error": f"no quedan estilos libres para el momento «{momento or 'sin momento'}»"}
    nuevo = timeline_nuevo.plano_con_estilo(
        {k: seg[k] for k in ("start_seconds", "end_seconds", "duration") if k in seg},
        {"estilo": libres[0], "texto": texto, "momento": momento}, sid)
    sal = carpeta / "03-imagenes" / f"plano_animado_{sid}.mp4"
    nuevo["clip_path"] = str(sal)
    _apartar(carpeta, sal)
    i = segs.index(seg)
    segs[i] = nuevo
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    rel = str(carpeta.relative_to(RAIZ)) if str(carpeta).startswith(str(RAIZ)) else str(carpeta)
    r = subprocess.run([sys.executable, str(RAIZ / "generar_clips_remotion.py"), rel, "--seg", str(sid), "--workers", "1"],
                       capture_output=True, text=True, timeout=900, cwd=str(RAIZ))
    if not sal.exists():
        segs[i] = seg                                   # no salió: se deja el plano anterior
        tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
        ant = sorted((carpeta / "03-imagenes" / "_rechazados").glob(f"*_{sal.name}"))
        if ant:
            shutil.move(str(ant[-1]), str(sal))
        return {"ok": False, "error": "no se pudo renderizar el estilo nuevo; queda el anterior", "log": (r.stdout + r.stderr)[-300:]}
    return {"ok": True, "estilo": nuevo["atlas_style"], "descripcion": nuevo["scene_description_es"], "anterior": seg.get("atlas_style")}


if __name__ == "__main__":
    # uso: reemplazos_cards.py <carpeta> web|plano <segment_id>   (la carpeta va PRIMERO: generar_timeline_atlas lee sys.argv[1] al importarse)   (el dashboard lo llama como proceso aparte: generar_timeline_atlas
    # exige argumentos de línea de comandos al importarse, y así no toca el proceso del dashboard)
    c, tipo, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    print(json.dumps(imagen_web(c, n) if tipo == "web" else plano(c, n), ensure_ascii=False))
