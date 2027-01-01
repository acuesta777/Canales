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
    import validar_fotos
    if validar_fotos.tipo_persona(carpeta, seg):      # una persona: se busca con su parentesco, no se prueba otra foto de la búsqueda vieja
        r = personas(carpeta, sid)
        return r if r["ok"] else dict(r, error=r.get("error") or "no hay más fotos buenas de esa persona")
    if validar_fotos.es_cosa(carpeta, seg):      # un objeto: si la foto no sirve, el texto en grande
        return textos(carpeta, [sid])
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


def textos(carpeta, sids):
    """Cambia esas cards por planos con el texto en grande. Lo anterior va a _rechazados; si uno no sale, su card queda como estaba."""
    import plano_texto
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p, tl = _cargar(carpeta)
    viejos, nuevos = {}, []
    for s in tl["visual_timeline"]:
        if s["segment_id"] in sids:
            viejo = dict(s)
            if s.get("type") == "plano_animado":      # los planos recién hechos no siempre traen su ruta escrita
                viejo.setdefault("clip_path", str(carpeta / "03-imagenes" / f"plano_animado_{s['segment_id']:02d}.mp4"))
            if plano_texto.convertir(carpeta, tl, s):
                viejos[viejo["segment_id"]] = viejo; nuevos.append(s)
                if viejo.get("type") == "plano_animado":
                    _apartar(carpeta, viejo["clip_path"])
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    mal = plano_texto.dibujar(carpeta, set(viejos))
    if mal:
        tl_p, tl = _cargar(carpeta)
        tl["visual_timeline"] = [viejos[s["segment_id"]] if s["segment_id"] in mal else s for s in tl["visual_timeline"]]
        tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
        for i in mal:
            ant = sorted((carpeta / "03-imagenes" / "_rechazados").glob(f"*_plano_animado_{i}.mp4"))
            if ant and viejos[i].get("type") == "plano_animado":
                shutil.move(str(ant[-1]), viejos[i]["clip_path"])
    bien = [i for i in viejos if i not in mal]
    for i in bien:
        if viejos[i].get("type") != "plano_animado" and viejos[i].get("clip_path"):
            _apartar(carpeta, viejos[i]["clip_path"])
    return {"ok": bool(bien), "textos": len(bien), "sin_foto": mal, "recargar": True, "estilo": "texto en grande", **({} if bien else {"error": "no se pudo hacer el plano de texto; queda como estaba"})}


def corregir(carpeta):
    """Botón «Corregir fotos equivocadas»: personas que no son y objetos que no se entienden."""
    import validar_fotos as vf
    carpeta = pathlib.Path(carpeta).resolve()
    r = personas(carpeta)
    if r.get("error"):
        return r
    _, tl = _cargar(carpeta)
    cosas = [s for s in tl["visual_timeline"] if s.get("type") in ("imagen_web", "imagen_real_x") and vf.es_cosa(carpeta, s)]
    con_foto = [s for s in cosas if s["type"] == "imagen_web" and s.get("imagen") and (carpeta / s["imagen"]).exists()]
    sirve = vf.juzgar(carpeta, [(carpeta / s["imagen"], s["busqueda"], s.get("covers_text", "")) for s in con_foto])
    buenas = {s["segment_id"] for s, ok in zip(con_foto, sirve) if ok}
    malas = [s["segment_id"] for s in cosas if s["segment_id"] not in buenas]
    t = textos(carpeta, malas) if malas else {"textos": 0, "sin_foto": []}
    return dict(r, ok=True, textos=t["textos"], sin_foto=r["sin_foto"] + t["sin_foto"], recargar=True)


def personas(carpeta, solo=None):
    """Cambia las fotos de familiares y otras personas que no son de quien dice el audio (sin gastar créditos).
    solo=None: todas las que su página de origen no confirme; solo=<segment_id>: esa card (botón «Rechazar»)."""
    import agregar_imagenes as ag, validar_fotos as vf
    from generar_clips_remotion import _nombre_personaje
    carpeta = pathlib.Path(carpeta).resolve()
    if not __import__("os").environ.get("REVISION_ARMANDO") and subprocess.run(["pgrep", "-f", f"(armar_todo|render).py.*{carpeta.name}"], capture_output=True).stdout:
        return {"ok": False, "error": "este video se está armando o renderizando; espera a que termine"}
    tl_p, tl = _cargar(carpeta)
    segs, nombre = tl["visual_timeline"], _nombre_personaje(carpeta)
    import identidad
    ficha = identidad.ficha(carpeta)
    nuevos = []
    for s in segs:
        tipo = vf.tipo_persona(carpeta, s) if s.get("type") == "imagen_web" and s.get("busqueda") != nombre else ""
        if not tipo or (solo is not None and s["segment_id"] != solo):
            continue
        exige = vf.exigencia(s["busqueda"], tipo, ficha)
        if solo is None and s.get("imagen") and exige(*vf.origen(carpeta / s["imagen"])):
            continue
        nuevos.append({k: v for k, v in s.items() if k not in ("cand", "imagen", "clip_path", "fuente_imagen", "afinidad_imagen")})
    if not nuevos:
        return {"ok": True, "cambiadas": 0, "protagonista": 0, "sin_foto": []}
    vf.compartir(carpeta, nuevos, nombre, todas=True)
    ids = {n["segment_id"] for n in nuevos}
    puestas = {s["imagen"] for s in segs if s.get("imagen")} | {i for s in segs if s["segment_id"] in ids for i in s.get("rechazadas", [])}
    ensayo = {"visual_timeline": nuevos + [dict(type="imagen_real_x", imagen=i, segment_id=-1) for i in puestas if (carpeta / i).exists()]}
    vf.validar(carpeta, ensayo, ensayo=True, brave=False)
    listos, sin, repetidas = {}, [], 0
    for n in nuevos:
        if not n.get("imagen"):
            # se acabaron las fotos distintas: antes que dejar a un desconocido, se repite una correcta, la que quede más lejos en el video
            usos, suyas = {}, {i for s in segs if s["segment_id"] == n["segment_id"] for i in [s.get("imagen"), *s.get("rechazadas", [])]}
            for x in nuevos + [x for x in segs if x["segment_id"] not in ids]:
                if x.get("imagen") and x["imagen"] not in suyas:
                    misma = x["type"] == "imagen_web" and x.get("cand") == n["cand"]
                    if misma or x["type"] == "imagen_real_x":
                        usos.setdefault((not misma, x["imagen"]), []).append(abs(x["start_seconds"] - n["start_seconds"]))
            lejos = [k for k, d in usos.items() if min(d) >= 60]
            if not lejos:
                sin.append(n["segment_id"]); continue
            de_el, n["imagen"] = min(lejos, key=lambda k: (k[0], len(usos[k]), -min(usos[k])))
            repetidas += 1
            if de_el:
                n.update(type="imagen_real_x", source="manual", fuente_imagen="carpeta", ia_prompt=f"foto del protagonista (no se halló: {n['busqueda']})")
        n["ia_prompt"] = n["ia_prompt"] if n["type"] == "imagen_real_x" else n["busqueda"]
        sal = carpeta / "03-imagenes" / f"imagen_{n['type']}_{n['segment_id']}.mp4"
        tmp = sal.with_name("_n_" + sal.name)
        if ag._clip_desde_imagen(carpeta / n["imagen"], tmp, n["duration"]):
            listos[n["segment_id"]] = (n, sal, tmp)
        else:
            tmp.unlink(missing_ok=True); sin.append(n["segment_id"])
    tl_p, tl = _cargar(carpeta)      # se lee otra vez: buscar tarda y otra card pudo cambiar mientras tanto
    for i, s in enumerate(tl["visual_timeline"]):
        if s["segment_id"] in listos:
            n, sal, tmp = listos[s["segment_id"]]
            _apartar(carpeta, s.get("clip_path") or sal)
            tmp.replace(sal)
            n["clip_path"] = str(sal)
            n["rechazadas"] = [*s.get("rechazadas", []), *([s["imagen"]] if s.get("imagen") else [])]
            tl["visual_timeline"][i] = n
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        import enmarcar_flow
        enmarcar_flow.enmarcar_web(carpeta)
    except Exception:
        pass
    otro = sum(n["type"] == "imagen_real_x" for n, _, _ in listos.values())
    return {"ok": bool(listos), "cambiadas": len(listos), "protagonista": otro, "repetidas": repetidas, "sin_foto": sin, "recargar": otro > 0}


def plano(carpeta, sid):
    import momentos_planos, timeline_nuevo
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p, tl = _cargar(carpeta)
    segs = tl["visual_timeline"]
    seg = next((s for s in segs if s["segment_id"] == sid), None)
    if not seg or seg.get("type") != "plano_animado":
        return {"ok": False, "error": "ese card no es un plano animado"}
    if seg.get("texto_grande"):
        return textos(carpeta, [sid])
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
    print(json.dumps(corregir(c) if tipo == "corregir" else imagen_web(c, n) if tipo == "web" else plano(c, n), ensure_ascii=False))
