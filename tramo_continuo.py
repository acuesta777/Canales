"""Plano V07 "Recorrido continuo": un solo mapa sin cortes que dura lo que dure la narración del recorrido, para cualquier personaje.
Uso (después de agregar_planos.py y ANTES de la aprobación):  python3 tramo_continuo.py <carpeta> 
Lee 05-montaje/recorrido.json (lo escribe Claude mirando el .srt; un solo tramo por video, solo si hay 3 ciudades o más):
  {"fin": 411.2, "paradas": [{"lugar": "Maracay", "desde": 291.7, "grande": "1983", "chico": "Aquí nació",
                              "dibujo": "a small-town baseball field with palm trees (en inglés, propio de la historia)", "foto": "foto.jpg"}, ...]}
"desde"/"fin" son segundos del audio; "dibujo" describe lo que ai33 dibuja en esa parada; "foto" es opcional (fotos_protagonista/)
y reemplaza al dibujo. El estilo, la cámara y los prompts rotan por canal y video (mapa_estilos.py)."""
import difflib, tempfile, json, math, pathlib, re, shutil, subprocess, sys
import mapa_estilos, planos_nuevos

RAIZ = pathlib.Path(__file__).resolve().parent
MIN_S, PARADA_S, K = 8, 0.8, 150


def ubicar(carpeta, rec):
    """Con Whisper (tiempo por palabra) pone en cada parada `dice`: el segundo exacto en que la voz nombra el lugar."""
    carpeta = pathlib.Path(carpeta).resolve()
    audio = carpeta / f"{carpeta.name}.mp3"
    if not audio.exists():
        print("⚠ sin audio: las ciudades salen según los segundos del .srt")
        return rec
    ini = max(0.0, float(rec["paradas"][0]["desde"]) - 2)
    with tempfile.TemporaryDirectory() as tmp:
        corte = pathlib.Path(tmp) / "tramo.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ini), "-to", str(float(rec["fin"]) + 2), "-i", str(audio),
                        "-ar", "16000", "-ac", "1", str(corte)], check=True)
        subprocess.run(["whisper", str(corte), "--model", "small", "--language", "es", "--word_timestamps", "True",
                        "--output_format", "json", "--output_dir", tmp, "--fp16", "False"], check=True, capture_output=True, timeout=3600)
        palabras = [(ini + w["start"], planos_nuevos._llano(w["word"]))
                    for s in json.loads(corte.with_suffix(".json").read_text())["segments"] for w in s.get("words", [])]
    desde = 0
    for p in rec["paradas"]:
        nombre = [planos_nuevos._llano(x) for x in p["lugar"].split()]
        # la primera vez que se oye, sin volver atrás; tolera una letra mal oída (Detroit / Detrói)
        for i in range(desde, len(palabras) - len(nombre) + 1):
            oido = [w.strip("¿?¡!\"',.;:") for _, w in palabras[i:i + len(nombre)]]
            if difflib.SequenceMatcher(None, " ".join(oido), " ".join(nombre)).ratio() >= 0.8:
                p["dice"], desde = round(palabras[i][0], 2), i + len(nombre)
                break
        else:
            p.pop("dice", None)
            print(f"⚠ Whisper no oyó «{p['lugar']}»: queda según el .srt")
    return rec


def datos(recorrido):
    paradas, fin = recorrido["paradas"], float(recorrido["fin"])
    ini = float(paradas[0]["desde"])
    lugares = [planos_nuevos.resolver(p["lugar"]) for p in paradas]
    faltan = [p["lugar"] for p, l in zip(paradas, lugares) if not l]
    if faltan:
        raise SystemExit(f"⛔ no ubico en el mapa: {faltan} (usar ciudad o país, no estados)")
    if len({l[:2] for l in lugares}) < 3:
        raise SystemExit("⛔ hacen falta al menos 3 ciudades distintas")
    if fin - ini < MIN_S:   # sin máximo: dura hasta que se termina de narrar el recorrido
        raise SystemExit(f"⛔ el tramo dura {fin - ini:.0f}s; muy corto para un recorrido (mínimo {MIN_S})")
    t = [float(p["desde"]) for p in paradas] + [fin]
    if any(b - a < PARADA_S for a, b in zip(t, t[1:])):
        raise SystemExit(f"⛔ cada parada necesita al menos {PARADA_S} s y los tiempos deben crecer")
    my = lambda la: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-70, min(70, la))) / 2)))
    lon0, lat0 = min(l[0] for l in lugares), max(l[1] for l in lugares)
    pr = lambda lo, la: [round((lo - lon0) * K, 1), round((my(lat0) - my(la)) * K, 1)]
    caja = (lon0 - 35, max(l[0] for l in lugares) + 35, min(l[1] for l in lugares) - 25, lat0 + 25)
    paises = []
    for f in planos_nuevos._paises():
        g, d = f["geometry"], ""
        for poli in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            lo, la = [c[0] for c in poli[0]], [c[1] for c in poli[0]]
            if max(lo) < caja[0] or min(lo) > caja[1] or max(la) < caja[2] or min(la) > caja[3]:
                continue
            d += "M" + "L".join("%s %s" % tuple(pr(*c[:2])) for c in poli[0]) + "Z"
        if d:
            paises.append({"d": d, "m": f["properties"]["ADM0_A3"] in {l[2] for l in lugares}})
    salida, llega = [], []   # cuándo arranca el viaje y cuándo se nombra cada ciudad (relativo al tramo)
    for i, p in enumerate(paradas):
        m = float(p.get("dice", float(p["desde"]) + (0.6 if i == 0 else 2.2))) - ini
        m = max(m, 0.3 if i == 0 else llega[-1] + 1.0)
        llega.append(round(min(m, fin - ini - 0.3), 2))
        salida.append(0.0 if i == 0 else round(max(llega[-1] - 2.2, llega[i - 1] + 0.4), 2))
    return {"dur": round(fin - ini, 2), "paises": paises, "paradas": [
        {"t": salida[i], "m": llega[i], "p": pr(*l[:2]), "nombre": p["lugar"], "grande": p.get("grande", ""),
         "chico": p.get("chico", ""), "foto": p.get("foto", "")} for i, (p, l) in enumerate(zip(paradas, lugares))]}


def render(seg, carpeta, salida):
    carpeta = pathlib.Path(carpeta).resolve()
    d = datos(seg["recorrido"])
    trabajo = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion"
    (trabajo / "public").mkdir(parents=True, exist_ok=True)
    v = mapa_estilos.perfil(carpeta)
    d["v"], d["tema"] = v, mapa_estilos.TEMAS[v["tema"]]
    originales = seg["recorrido"]["paradas"]
    dibujos = mapa_estilos.arte(carpeta, v, originales, trabajo / "public")
    for i, p in enumerate(d["paradas"]):
        p["dibujo"] = dibujos[i]
        if p["foto"]:
            origen = carpeta / "fotos_protagonista" / p["foto"]
            p["foto"] = f"f{i}.jpg"
            subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1100", str(origen), "--out", str(trabajo / "public" / p["foto"])],
                           check=True, capture_output=True)
    plantilla = (RAIZ / "atlas_templates" / "tramo_continuo.tsx").read_text(encoding="utf-8")
    (trabajo / "Tramo.tsx").write_text(plantilla.replace("__DATOS__", json.dumps(d)), encoding="utf-8")
    base = RAIZ / "atlas_templates" / "_base"
    if not (trabajo / "node_modules").exists():
        (trabajo / "node_modules").symlink_to(base / "node_modules")
        shutil.copy2(base / "package.json", trabajo / "package.json")
    salida.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["npx", "remotion", "render", "Tramo.tsx", "C", str(salida), "--overwrite", "--scale=0.6666666666666666", "--bundle-cache=false"],
                       cwd=trabajo, capture_output=True, text=True, timeout=max(900, int(d["dur"] * 20)))
    return r.returncode == 0, r.stderr[-400:]


MOVIMIENTO = r"\b(naci|se fue|se va|se iba|se mud|mudar|lleg|viaj|vivi|traslad|regres|volvi|pas[óo] a|aterriz|emigr|se instal|march|de ah[íi]|de all[íi]|march|rumbo|termin[óo] en|firm[óo] con|cambiado a|enviado a)"
LUGAR = r"\b(?:[Ee]n|[Aa]|[Hh]acia|[Dd]esde|[Pp]ara|[Cc]on|(?:fue|sali[óo]|mud[óo]|pas[óo]|march[óo]) de)\s+((?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)(?:\s+(?:de\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+){0,2})"


def rutas(entradas, hueco=45.0):
    """Recorridos narrados: tramos seguidos del .srt que dicen que alguien va de un lugar a otro.
    `entradas`: [{"start", "end", "text"}]. Devuelve [{"fin": s, "paradas": [{"lugar", "desde"}]}]."""
    frases, texto, ini = [], "", None
    for e in entradas:
        ini = e["start"] if ini is None else ini
        texto += " " + e["text"]
        if texto.rstrip('"” ').endswith((".", "?", "!", "…")):
            frases.append((ini, e["end"], texto))
            texto, ini = "", None
    grupos = []
    for a, b, t in frases:
        if not re.search(MOVIMIENTO, t, re.I):
            continue
        hallados = []
        for m in re.finditer(LUGAR, t):
            palabras = m.group(1).split()
            for n in range(len(palabras), 0, -1):
                nombre = " ".join(palabras[:n])
                if planos_nuevos.resolver(nombre):
                    hallados.append((round(a + (b - a) * m.start(1) / len(t), 1), nombre))
                    break
        if not hallados:
            continue
        if not grupos or a - grupos[-1]["fin"] > hueco:
            grupos.append({"fin": b, "paradas": []})
        g = grupos[-1]
        g["fin"] = b
        for seg, nombre in hallados:
            if not g["paradas"] or planos_nuevos.resolver(nombre)[:2] != planos_nuevos.resolver(g["paradas"][-1]["lugar"])[:2]:
                g["paradas"].append({"lugar": nombre, "desde": seg})
    return [g for g in grupos if len({planos_nuevos.resolver(p["lugar"])[:2] for p in g["paradas"]}) >= 2]


def el_largo(entradas):
    """El recorrido que merece el V07 (uno por video): el de más ciudades, con 3 como mínimo."""
    largos = [(len({p["lugar"] for p in g["paradas"]}), g) for g in rutas(entradas)]
    largos = [x for x in largos if x[0] >= 3]
    return max(largos, key=lambda x: x[0])[1] if largos else None


def insertar(carpeta):
    """Mete el tramo en la línea de tiempo: lo que caiga dentro se quita y lo que lo pisa se recorta."""
    montaje = pathlib.Path(carpeta).resolve() / "05-montaje"
    rec = json.loads((montaje / "recorrido.json").read_text(encoding="utf-8"))
    import animaciones
    if not animaciones.permitida(carpeta, "V07"):
        raise SystemExit("⛔ el mapa de recorrido está apagado para este arco (http://localhost:5097/animaciones)")
    datos(rec)   # valida antes de tocar nada
    rec = ubicar(carpeta, rec)
    tl = json.loads((montaje / "timeline.json").read_text(encoding="utf-8"))
    (montaje / "timeline.antes_del_tramo.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    off = float(tl.get("_intro_patch_dur") or 0)     # arco 8: la línea de tiempo va corrida por la intro
    ini, fin = float(rec["paradas"][0]["desde"]) + off, float(rec["fin"]) + off
    nuevos, quitados, texto = [], 0, []
    viejos = [s for s in tl["visual_timeline"] if s.get("atlas_id") != "V07"]
    for s in viejos:
        a, b = float(s["start_seconds"]), float(s["end_seconds"])
        if b <= ini or a >= fin:
            nuevos.append(s)
            continue
        texto.append(s.get("covers_text", ""))
        if a >= ini and b <= fin:
            quitados += 1
            continue
        a, b = (a, ini) if a < ini else (fin, b)
        nuevos.append({**s, "start_seconds": round(a, 2), "end_seconds": round(b, 2), "duration": round(b - a, 2)})
    lugares = " → ".join(dict.fromkeys(p["lugar"] for p in rec["paradas"]))
    nuevos.append(dict(segment_id=max(s["segment_id"] for s in viejos) + 1, type="plano_animado", source="remotion", origen="tramo_continuo",
                       atlas_id="V07", atlas_style="Recorrido Continuo", plano_tipo="datos", start_seconds=ini, end_seconds=fin,
                       duration=round(fin - ini, 2), covers_text=" ".join(texto)[:400], recorrido=rec,
                       ia_prompt=f"Plano animado estilo Recorrido Continuo (V07). {lugares}",
                       scene_description_es=f"[Recorrido Continuo V07] {lugares}"))
    tl["visual_timeline"] = sorted(nuevos, key=lambda s: s["start_seconds"])
    tl["total_segments"] = len(nuevos)
    for clave in ("numeros", "rotulos"):   # el tramo ya muestra sus datos: no pintar encima
        if clave in tl:
            tl[clave] = [n for n in tl[clave] if not ini <= n["t"] < fin]
    (montaje / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ tramo de {fin - ini:.0f}s ({lugares}) en la línea de tiempo; {quitados} segmentos reemplazados")


if __name__ == "__main__":
    insertar(sys.argv[1])
