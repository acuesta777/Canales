#!/usr/bin/env python3
"""TIMELINE NUEVO — un solo generador para todos los arcos (ver TIMELINE_NUEVO.md).

  PASO 1  timeline_segmentar.py : el CÓDIGO corta el audio en tramos de 3 a 8 s (por frases y pausas; nunca la IA).
  PASO 2  timeline_etiquetar.py : una IA etiqueta cada tramo (persona, lugar, fecha_cifra, cosa, hecho, idea; escena de Flow si la hay).
  PASO 3  este archivo          : REGLAS fijas deciden el tipo de cada tramo, su duración final y la variedad.
  PASO 4  cerrar_timeline.cerrar: planos animados, fichas, imágenes, relleno de clips de YT y personas reales (lo de siempre).

Tipos por etiqueta (prioridad ya resuelta en el paso 2):
  escena (trigger de Flow del arco) → Flow (solo COSAS)           persona protagonista → su foto real (fotos_protagonista/)
  persona familiar/otra             → imagen web buscada            lugar / fecha_cifra  → plano animado (mapa, ficha…)
  cosa                              → imagen web buscada            hecho / idea         → hueco: clip de YT en marco (lo llena el relleno)
Variedad: nunca dos imágenes seguidas del mismo tipo; entre imágenes entra un clip de YT, así que los clips aparecen desde el segundo 0.

Uso:  python3 timeline_nuevo.py <carpeta>
"""
import json, pathlib, sys

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

NECESITA = {"lugar": 6.0, "fecha_cifra": 6.0}       # un mapa o una ficha necesitan tiempo para leerse; el resto cabe en 3–8 s
MIN, MAX = 3.0, 8.0
BASE_IMG, BASE_PLANO = 4000, 5000


def _arco(carpeta):
    try:
        return str(json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")).get("arco") or "1").split(" ")[0]
    except Exception:
        return "1"


def dar_tiempo(tramos):
    """Un mapa o una ficha que dura menos de lo que necesita toma tiempo del tramo siguiente (si a este le quedan 3 s)."""
    for i, t in enumerate(tramos[:-1]):
        falta = (6.0 if t.get("directo") else NECESITA.get(t["que"], 0)) - t["dur"]
        sig = tramos[i + 1]
        if t.get("directo"):      # toma lo que el vecino pueda dar
            falta = min(falta, sig["dur"] - MIN, MAX - t["dur"])
        if falta > 0.05 and t["dur"] + falta <= MAX and sig["dur"] - falta >= MIN:
            t["fin"] = round(t["fin"] + falta, 2); t["dur"] = round(t["fin"] - t["inicio"], 2)
            sig["inicio"] = t["fin"]; sig["dur"] = round(sig["fin"] - sig["inicio"], 2)
    return tramos

from no_noticia import no_es_noticia


def _ids_estilos():
    """nombre del estilo → id del Atlas (para la tabla de momentos_planos.py)."""
    import agregar_planos as a, planos_nuevos as pn
    ids = {}
    for r in list(a.NUEVOS) + list(pn.ESTILOS) + [e for _, e in a.TEMAS]:
        ids[r[0]] = r[1]
    for k, v in a.VIDRUSH.items():
        ids[v[0][0] if isinstance(v[0], tuple) else v[0]] = k
    try:
        import generar_timeline_atlas as atlas
        for r in atlas.RELLENOS:
            ids.setdefault(r[0], r[1])
        for r in atlas.TRIGGER_TABLE:      # Mapa de Transporte, Mapa Topográfico y Plano Técnico solo están en esta tabla
            ids.setdefault(r[0], r[1])
    except Exception:
        pass
    return ids, set(getattr(a, "apagados", ())) | set(a.DESCARTADOS)


def _recorrido_ok(texto):
    import generar_timeline_atlas as atlas, planos_nuevos
    try:
        o, d = atlas.extract_lugares(texto)
        return bool(o and d and planos_nuevos.resolver(o) and planos_nuevos.resolver(d))
    except Exception:
        return False


SEPARACION = 3      # planos distintos que pasan, como mínimo, antes de volver a ver el mismo estilo


def variante(video, vez, tomadas):
    """Nombre de la versión de un estilo repetido: decide sus colores y su textura. La primera vez usa los del video; cada repetición, otros."""
    from variar import version
    if not vez:
        tomadas.add(version(video)[0])
        return ""
    nombre = next((n for n in (f"{video}-{vez}{k}" for k in range(60)) if version(n)[0] not in tomadas), f"{video}-{vez}")
    tomadas.add(version(nombre)[0])
    return nombre


def _apagados(carpeta):
    """Lo que el usuario apagó para el arco de este video (página de animaciones)."""
    import animaciones
    return animaciones.apagadas(_arco(pathlib.Path(carpeta)))


def estilos_por_momento(carpeta, tramos):
    """Por cada tramo con plano: el estilo de su momento MENOS usado en el video. Un estilo se puede repetir (pedido del usuario, 30-12-2026)
    con otros colores y otra animación (solo los de repetibles()), y nunca cerca del anterior. Si los de su momento no sirven o están muy cerca, uno de los generales.
    Se guarda en planos_elegidos.json, que agregar_planos ya respeta (manda sobre las reglas de palabras)."""
    import momentos_planos
    ids, malos = _ids_estilos()
    malos = malos | _apagados(carpeta)
    from collections import Counter
    usados, elegidos, ultimos, colores = Counter(), {}, [], {}
    varias = repetibles()
    generales = [n for m in ("pregunta", "secreto", "cita", "giro") for n in momentos_planos.estilos_de(m)]
    planos = [t for t in tramos if t["tipo"] == "plano"]
    fijos = {ids[t["estilo"]] for t in planos if t.get("estilo") in ids}      # planos que ya estaban (reasignar)
    for i, t in enumerate(planos):
        cerca = ultimos[-SEPARACION:] + [ids.get(x.get("estilo")) for x in planos[i + 1:i + 1 + SEPARACION]]
        t["momento"] = t.get("momento") or {"lugar": "viaje", "fecha_cifra": "fecha"}.get(t["que"], "")
        if t.get("estilo") in ids:      # ya tenía plano (reasignar): se queda como está y cuenta como usado
            aid = ids[t["estilo"]]
            colores.setdefault(aid, set())
            if not t.get("variante"):
                variante(carpeta.name, 0, colores[aid])
            usados[aid] += 1
            ultimos.append(aid)
            elegidos[str(int(t["inicio"]))] = {"atlas_id": aid}
            continue
        opciones = []
        for nombre in dict.fromkeys(momentos_planos.estilos_de(t["momento"]) + generales):
            aid = ids.get(nombre)
            if aid in ("V04", "#07") and not _recorrido_ok(t["texto"]):
                continue            # un recorrido necesita dos lugares que existan en el mapa; si no, otro estilo del momento
            if aid == "V06" and not __import__("planos_nuevos").comparacion(t["texto"]):
                continue            # la Comparación necesita dos cifras dichas; sin ellas sale vacía: otro estilo del momento
            if aid == "#26" and no_es_noticia(t["texto"]):
                continue            # una respuesta o la versión de alguien no es noticia
            if aid and aid not in malos and aid not in cerca and (aid in varias or not (usados[aid] or aid in fijos)):
                propio = nombre in momentos_planos.estilos_de(t["momento"])
                opciones.append((usados[aid] + (0 if propio else 1.5), len(opciones), aid, nombre))
        if opciones:
            _, _, aid, nombre = min(opciones)
            t["estilo"], t["variante"] = nombre, variante(carpeta.name, usados[aid], colores.setdefault(aid, set()))
            usados[aid] += 1
            ultimos.append(aid)
            elegidos[str(int(t["inicio"]))] = {"atlas_id": aid}
    f = carpeta / "05-montaje" / "planos_elegidos.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(elegidos, ensure_ascii=False, indent=1), encoding="utf-8")
    return elegidos


def _filas():
    """id del Atlas → (nombre, id, tipo de plano)"""
    import agregar_planos as ap, generar_timeline_atlas as atlas
    filas = {r[1]: (r[0], r[1], r[2]) for r in list(atlas.RELLENOS) + list(ap.NUEVOS)}
    for _, e in ap.TEMAS:
        filas[e[1]] = (e[0], e[1], e[2])
    for r in atlas.TRIGGER_TABLE:
        filas.setdefault(r[1], (r[0], r[1], r[2]))
    return filas


def repetibles():
    """Los planos de foto con frase: cada uno sale con otro fondo, otro color, otra letra y otro movimiento (temas_video), así que pueden repetirse.
    El periódico y el cine negro (siempre en blanco y negro), el cuaderno, los mapas… repetidos se ven iguales: una vez por video."""
    import plano_piezas
    return {a for a, f in _filas().items() if f[2] == "frase" and a in plano_piezas.PIELES and a != "#26"}


def plano_con_estilo(base, t, sid):
    """Segmento de plano animado COMPLETO con el estilo de la tabla de momentos (nada lo cambia después)."""
    import agregar_planos as ap, generar_timeline_atlas as atlas
    filas = {r[1]: (r[0], r[1], r[2]) for r in list(atlas.RELLENOS) + list(ap.NUEVOS)}
    for _, e in ap.TEMAS:
        filas[e[1]] = (e[0], e[1], e[2])
    for r in atlas.TRIGGER_TABLE:
        filas.setdefault(r[1], (r[0], r[1], r[2]))
    ids, _ = _ids_estilos()
    aid = ids[t["estilo"]]
    nombre, _id, tipo = filas.get(aid, (t["estilo"], aid, "frase"))
    texto = t["texto"]
    d = t.get("directo") or {}
    if d.get("estilo") == "Clase en Pizarrón":
        tipo = "pizarron"       # su pizarra de verdad, no foto con frase
        extra = {"pizarron": d["pizarra"]}
    else:
        extra = {}
    if aid == "V01":
        tipo = "collage"        # su propio diseño (dos fotos sobre video), no foto con frase
    seg = {**base, "segment_id": sid, "type": "plano_animado", "source": "remotion", "origen": "agregar_planos", "covers_text": texto,
           "plano_tipo": tipo, "atlas_style": nombre, "atlas_id": aid, "relleno": False, "momento": t.get("momento", ""),
           "ia_prompt": atlas.gen_prompt(tipo, nombre, aid, texto, atlas.extract_extra(tipo, texto)),
           "scene_description_es": f"[{nombre} {aid}] {texto[:100]}", **extra}
    if t.get("variante"):
        seg["variante"] = t["variante"]      # estilo repetido: otros colores y otra textura
    if aid == "#26":
        seg["periodico"] = {"titular": d.get("titular") or ap.titular_automatico(texto)}
    if d:
        seg["disparador"] = d["motivo"]
    if d.get("estilo") == "mapa" or d.get("ficha"):       # mapa con zoom: es una ficha; si se desmarca en la página, vuelve a ser el plano de antes
        import disparadores
        f = disparadores.ficha_de(t)
        que = "Mapa con zoom" if d["estilo"] == "mapa" else f"Ficha {f['tipo']}"
        texto_f = " · ".join(str(v) for v in (f["titulo"], f.get("dato"), f.get("detalle"), *f.get("items", [])) if v)
        seg["plano_antes"] = {k: seg.get(k) for k in ("atlas_id", "atlas_style", "ia_prompt", "scene_description_es")}
        seg.update(ficha=f, atlas_id="ficha", atlas_style=que, ia_prompt=f"{que}: {texto_f}",
                   scene_description_es=f"[{que}] {texto_f}")
    if aid == "#07":
        seg["traslado_origen"], seg["traslado_destino"] = atlas.extract_lugares(texto)
    if aid == "V04":
        seg["lugares"] = list(atlas.extract_lugares(texto))
    return seg


def reaplicar_estilos(carpeta, segmentos):
    """El estilo de la tabla viaja con el plano: si agregar_planos movió o cambió un plano, se vuelve a poner el estilo que pide su momento.
    Un plano se asocia con el tramo (con estilo) que empieza dentro de él. Las fichas no se tocan."""
    import agregar_planos as ap, generar_timeline_atlas as atlas
    tramos = json.loads((carpeta / "05-montaje" / "tramos.json").read_text(encoding="utf-8"))
    filas = {r[1]: (r[0], r[1], r[2]) for r in list(atlas.RELLENOS) + list(ap.NUEVOS)}
    for _, e in ap.TEMAS:
        filas[e[1]] = (e[0], e[1], e[2])
    for r in atlas.TRIGGER_TABLE:
        filas.setdefault(r[1], (r[0], r[1], r[2]))
    ids, _malos = _ids_estilos()
    cambios = 0
    for s in sorted(segmentos, key=lambda x: x["start_seconds"]):
        if s.get("type") != "plano_animado" or "ficha" in s or s.get("atlas_id") == "ficha":
            continue
        t = next((x for x in tramos if x.get("estilo") and s["start_seconds"] - 0.6 <= x["inicio"] < s["end_seconds"]), None)
        aid = ids.get(t["estilo"]) if t else None
        if not aid or s.get("atlas_id") == aid or aid not in filas:
            continue
        nombre, _id, tipo = filas[aid]
        s.update(atlas_style=nombre, atlas_id=aid, plano_tipo=tipo, relleno=False,
                 ia_prompt=atlas.gen_prompt(tipo, nombre, aid, s.get("covers_text", ""), {}),
                 scene_description_es=f"[{nombre} {aid}] {s.get('covers_text', '')[:100]}")
        if aid != "#26":
            s.pop("periodico", None)
        cambios += 1
    print(f"  Estilos de la tabla reaplicados: {cambios} planos")
    return segmentos


def decidir(tramos, foto_ok):
    """tipo final de cada tramo: flow · foto · web · plano · clip (hueco para YT)."""
    prev = "clip"
    for i, t in enumerate(tramos):
        if t["escena"] and t["prompt"]:
            tipo = "flow"
        elif t.get("directo"):      # la frase pide un plano concreto (disparadores.py): manda sobre la etiqueta de la IA
            t["tipo"] = prev = "plano"
            if t["directo"]["estilo"] != "mapa" and not t["directo"].get("ficha"):
                t["estilo"], t["variante"] = t["directo"]["estilo"], ""
            continue
        elif t["que"] == "persona" and t["persona"] == "protagonista":
            tipo = "foto" if foto_ok else "clip"
        elif t["que"] in ("persona", "cosa") and t["busqueda"]:
            tipo = "web"
        elif t["que"] in ("lugar", "fecha_cifra") or t.get("momento"):
            tipo = "plano"
        else:
            tipo = "clip"
        if tipo == "plano" and i + 1 < len(tramos) and tramos[i + 1].get("directo"):      # el de al lado tiene un disparador claro: este le deja el sitio
            tipo = "clip"
        if tipo == prev and tipo in ("foto", "web", "plano", "flow"):      # nunca dos iguales seguidos: entra un clip de YT
            tipo = "clip"
        if tipo in ("foto", "web") and prev in ("foto", "web"):           # tampoco dos imágenes fijas pegadas
            tipo = "clip"
        t["tipo"] = tipo
        prev = tipo
    return tramos


def segmentos(tramos, nombre, carpeta=None):
    out, flow_n = [], 0
    import personas_reales
    fotos = [str(f.relative_to(carpeta)) for f in personas_reales._fotos(carpeta)] if carpeta else []
    k_foto = 0
    for i, t in enumerate(tramos):
        base = dict(start_seconds=t["inicio"], end_seconds=t["fin"], duration=t["dur"], covers_text=t["texto"][:200])
        if t["tipo"] == "flow":
            flow_n += 1
            out.append({**base, "segment_id": flow_n, "source": "flow", "trigger_type": t["escena"], "ia_prompt": t["prompt"],
                        "scene_description_es": f"[Flow] {t['escena']}"})
        elif t["tipo"] == "foto":
            img = fotos[k_foto % len(fotos)] if fotos else None
            k_foto += 1
            out.append({**base, "segment_id": BASE_IMG + i, "type": "imagen_real_x", "source": "manual", "origen": "personas_reales", "imagen": img,
                        "ia_prompt": f"foto del protagonista: {nombre}", "scene_description_es": "[Imagen real] el protagonista"})
        elif t["tipo"] == "web":
            out.append({**base, "segment_id": BASE_IMG + i, "type": "imagen_web", "source": "brave", "origen": "personas_reales",
                        "mencion": t["busqueda"], "busqueda": t["busqueda"], "ia_prompt": t["busqueda"],
                        "scene_description_es": f"[Imagen web] {t['busqueda']}"})
        elif t["tipo"] == "plano" and t.get("estilo"):
            out.append(plano_con_estilo(base, t, 1000 + int(t["inicio"])))
        # clip: sin segmento = hueco, lo llena el relleno con clips de YT en marco
    return out


def main(carpeta):
    carpeta = pathlib.Path(carpeta).resolve()
    import reglas_triggers, personas_reales, timeline_segmentar, timeline_etiquetar
    from generar_clips_remotion import _nombre_personaje
    from cerrar_timeline import cerrar
    arco, nombre = _arco(carpeta), _nombre_personaje(carpeta)
    flow = sorted(reglas_triggers.flow(arco))
    print(f"TIMELINE NUEVO · {nombre} · arco {arco} · Flow solo con: {', '.join(flow)}")
    tramos = timeline_segmentar.segmentar(carpeta)
    print("  Paso 1 (código):", timeline_segmentar.resumen(tramos))
    alias = personas_reales._alias([t["texto"] for t in tramos], nombre)
    tramos = timeline_etiquetar.etiquetar(carpeta, tramos, nombre, alias, flow)
    import disparadores
    disparadores.repartir(tramos, _apagados(carpeta) | _ids_estilos()[1], disparadores.protagonista(carpeta))
    tramos = dar_tiempo(tramos)
    print("  Disparadores directos:", dict(__import__("collections").Counter(t["directo"]["estilo"] for t in tramos if t.get("directo"))))
    foto_ok = bool(personas_reales._fotos(carpeta))
    tramos = decidir(tramos, foto_ok)
    from collections import Counter
    print("  Paso 2 (IA):", dict(Counter(t["que"] for t in tramos)))
    print("  Paso 3 (reglas):", dict(Counter(t["tipo"] for t in tramos)))
    (carpeta / "05-montaje").mkdir(exist_ok=True)
    mz = carpeta / "05-montaje" / "mezcla_relleno.json"
    if not mz.exists():         # relleno 80 % YT en collage / 20 % YT normal (pedido del usuario); las fotos ya son segmentos del timeline
        mz.write_text(json.dumps({"yt": 20.0, "collage": 80.0, "grande": 0.0, "chica": 0.0}, indent=1), encoding="utf-8")
    el = estilos_por_momento(carpeta, tramos)
    for t in tramos:
        if t["tipo"] == "plano" and not t.get("estilo"):
            t["tipo"] = "clip"       # ningún estilo sirve para este texto: queda clip de YT
    print(f"  Estilos por momento: {len(el)} planos con estilo de la tabla")
    (carpeta / "05-montaje" / "tramos.json").write_text(json.dumps(tramos, ensure_ascii=False, indent=1), encoding="utf-8")
    cerrar(carpeta, segmentos(tramos, nombre, carpeta), arco=arco, nuevo=True)


def reasignar(carpeta):
    """Vuelve a repartir los planos de un video YA armado sin rehacer nada más: los momentos que se quedaron en clip por no repetir estilo
    pasan a plano. Imágenes, fotos, fichas y planos que ya están no se tocan; la IA no vuelve a leer el guion."""
    import shutil, time
    from collections import Counter
    from generar_clips_remotion import _nombre_personaje
    carpeta = pathlib.Path(carpeta).resolve()
    m = carpeta / "05-montaje"
    tramos = json.loads((m / "tramos.json").read_text(encoding="utf-8"))
    tl = json.loads((m / "timeline.json").read_text(encoding="utf-8"))
    segs = tl["visual_timeline"]
    dest = carpeta / "_backup" / f"antes_de_reasignar_{time.strftime('%Y%m%d_%H%M%S')}"
    dest.mkdir(parents=True, exist_ok=True)
    for n in ("tramos.json", "timeline.json", "planos_elegidos.json"):
        if (m / n).exists():
            shutil.copy2(m / n, dest / n)
    antes = sum(s.get("type") == "plano_animado" for s in segs)
    viejos = [t["tipo"] for t in tramos]
    tramos = decidir(tramos, viejos.count("foto") > 0)
    for t, v in zip(tramos, viejos):
        if v != "clip" or t["tipo"] != "plano":
            t["tipo"] = v           # solo cambia lo que era clip y puede ser plano
    estilos_por_momento(carpeta, tramos)
    ids = {s["segment_id"] for s in segs}
    for t, v in zip(tramos, viejos):
        if v != "clip" or t["tipo"] != "plano":
            continue
        fin = min(t["fin"], t["inicio"] + 8.0)
        sid = 1000 + int(t["inicio"])
        choca = any(s["start_seconds"] < fin - 0.05 and s["end_seconds"] > t["inicio"] + 0.05 for s in segs)
        if choca or sid in ids or not t.get("estilo"):
            t["tipo"] = "clip"
            t.pop("estilo", None); t.pop("variante", None)
            continue
        base = dict(start_seconds=t["inicio"], end_seconds=round(fin, 3), duration=round(fin - t["inicio"], 3), covers_text=t["texto"][:200])
        segs.append(plano_con_estilo(base, t, sid))
        ids.add(sid)
    segs.sort(key=lambda s: s["start_seconds"])
    (m / "tramos.json").write_text(json.dumps(tramos, ensure_ascii=False, indent=1), encoding="utf-8")
    (m / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    ahora = sum(s.get("type") == "plano_animado" for s in segs)
    print(f"✓ Planos repartidos otra vez: {antes} → {ahora}. Lo demás no cambió: {dict(Counter(s.get('type') for s in segs))}")


if __name__ == "__main__":
    reasignar(sys.argv[1]) if "--reasignar" in sys.argv else main(sys.argv[1])
