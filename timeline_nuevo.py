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
        falta = NECESITA.get(t["que"], 0) - t["dur"]
        sig = tramos[i + 1]
        if falta > 0.05 and t["dur"] + falta <= MAX and sig["dur"] - falta >= MIN:
            t["fin"] = round(t["fin"] + falta, 2); t["dur"] = round(t["fin"] - t["inicio"], 2)
            sig["inicio"] = t["fin"]; sig["dur"] = round(sig["fin"] - sig["inicio"], 2)
    return tramos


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


def estilos_por_momento(carpeta, tramos):
    """Por cada tramo con plano y un momento: el primer estilo de su lista que aún no se usó en el video.
    Se guarda en planos_elegidos.json, que agregar_planos ya respeta (manda sobre las reglas de palabras)."""
    import momentos_planos
    ids, malos = _ids_estilos()
    usados, elegidos = set(), {}
    for t in tramos:
        if t["tipo"] != "plano":
            continue
        t["momento"] = t.get("momento") or {"lugar": "viaje", "fecha_cifra": "fecha"}.get(t["que"], "")
        if not t["momento"]:
            continue
        for nombre in momentos_planos.estilos_de(t["momento"]):
            aid = ids.get(nombre)
            if aid in ("V04", "#07") and not _recorrido_ok(t["texto"]):
                continue            # un recorrido necesita dos lugares que existan en el mapa; si no, otro estilo del momento
            if aid == "V06" and not __import__("planos_nuevos").comparacion(t["texto"]):
                continue            # la Comparación necesita dos cifras dichas; sin ellas sale vacía: otro estilo del momento
            if aid and aid not in usados and aid not in malos:
                usados.add(aid); elegidos[str(int(t["inicio"]))] = {"atlas_id": aid}; t["estilo"] = nombre
                break
    f = carpeta / "05-montaje" / "planos_elegidos.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(elegidos, ensure_ascii=False, indent=1), encoding="utf-8")
    return elegidos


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
    seg = {**base, "segment_id": sid, "type": "plano_animado", "source": "remotion", "origen": "agregar_planos", "covers_text": texto,
           "plano_tipo": tipo, "atlas_style": nombre, "atlas_id": aid, "relleno": False, "momento": t.get("momento", ""),
           "ia_prompt": atlas.gen_prompt(tipo, nombre, aid, texto, atlas.extract_extra(tipo, texto)),
           "scene_description_es": f"[{nombre} {aid}] {texto[:100]}"}
    if aid == "#26":
        seg["periodico"] = {"titular": ap.titular_automatico(texto)}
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
        if any(o is not s and o.get("atlas_id") == aid for o in segmentos):
            continue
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
    for t in tramos:
        if t["escena"] and t["prompt"]:
            tipo = "flow"
        elif t["que"] == "persona" and t["persona"] == "protagonista":
            tipo = "foto" if foto_ok else "clip"
        elif t["que"] in ("persona", "cosa") and t["busqueda"]:
            tipo = "web"
        elif t["que"] in ("lugar", "fecha_cifra") or t.get("momento"):
            tipo = "plano"
        else:
            tipo = "clip"
        if tipo == "plano" and False:
            pass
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
    tramos = dar_tiempo(tramos)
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
            t["tipo"] = "clip"       # sin estilo libre en la tabla para su momento: queda clip de YT (nada de estilo al azar)
    print(f"  Estilos por momento: {len(el)} planos con estilo de la tabla")
    (carpeta / "05-montaje" / "tramos.json").write_text(json.dumps(tramos, ensure_ascii=False, indent=1), encoding="utf-8")
    cerrar(carpeta, segmentos(tramos, nombre, carpeta), arco=arco, nuevo=True)


if __name__ == "__main__":
    main(sys.argv[1])
