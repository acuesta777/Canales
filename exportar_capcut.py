#!/usr/bin/env python3
"""exportar_capcut.py — Crea un proyecto de CapCut con los mismos clips y tiempos que el dashboard, cada uno por separado.
  python3 exportar_capcut.py <carpeta> [--hasta 120]   guarda <carpeta>/capcut/ y lo añade a CapCut
  python3 exportar_capcut.py <carpeta> --guardar        solo guarda (lo usa render.py)
  python3 exportar_capcut.py <carpeta> --abrir          añade lo guardado y abre CapCut (lo usa «Abrir en CapCut.command»)
Lleva voz, música y zumbidos en pistas aparte; no lo que render.py pinta encima (cifras y rótulos). Cierra CapCut antes de correrlo."""
import argparse, copy, json, pathlib, random, re, shlex, shutil, subprocess, sys, time, uuid

import efectos
from dashboard import app, BASE_DIR

CAPCUT = pathlib.Path.home() / "Movies/CapCut/User Data/Projects/com.lveditor.draft"
US = 1_000_000


def nuevo():
    return str(uuid.uuid4()).upper()


def medir(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(f)],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    return float(j["format"].get("duration") or 0), v.get("width", 1280), v.get("height", 720)


def plantilla():
    """Un proyecto tuyo con video y audio sirve de molde: así el formato es el de tu versión de CapCut."""
    for d in sorted(CAPCUT.iterdir(), key=lambda p: -p.stat().st_mtime):
        f = d / "draft_info.json"
        if d.name.startswith("auto_") or not f.exists():
            continue
        j = json.loads(f.read_text(encoding="utf-8"))
        pistas = {t["type"]: t for t in reversed(j["tracks"]) if t["segments"]}
        if {"video", "audio"} <= set(pistas):
            return d, j, pistas
    sys.exit("✗ Crea en CapCut un proyecto cualquiera con un video y un audio; sirve de molde.")


def instalar(carpeta):
    """Copia el proyecto guardado en la carpeta del video a CapCut. Si ya está allí no lo pisa (puede tener tus cambios)."""
    guardado = carpeta / "capcut"
    meta = json.loads((guardado / "draft_meta_info.json").read_text(encoding="utf-8"))
    nombre, destino = meta["draft_name"], CAPCUT / meta["draft_name"]
    if destino.exists():
        return nombre
    shutil.copytree(guardado, destino)
    indice = CAPCUT / "root_meta_info.json"
    shutil.copy2(indice, pathlib.Path(__file__).parent / "logs" / "capcut_root_meta.antes.json")
    raiz = json.loads(indice.read_text(encoding="utf-8"))
    ficha = dict(raiz["all_draft_store"][0])
    ficha.update(draft_id=meta["draft_id"], draft_name=nombre, draft_fold_path=str(destino), draft_json_file=str(destino / "draft_info.json"),
                 draft_cover=str(destino / "draft_cover.jpg"), tm_draft_create=meta["tm_draft_create"], tm_draft_modified=int(time.time() * US),
                 tm_duration=meta["tm_duration"])
    raiz["all_draft_store"].insert(0, ficha)
    indice.write_text(json.dumps(raiz, ensure_ascii=False), encoding="utf-8")
    return nombre


def capcut_abierto():
    return subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True).returncode == 0


def apagado(carpeta, que):
    f = carpeta / "sonido.json"
    return f.exists() and json.loads(f.read_text(encoding="utf-8")).get(que) is False


def musica_de(carpeta):
    """La pista que usó el render (musica.txt; en videos anteriores, la dice su log)."""
    if apagado(carpeta, "musica"):
        return None
    anotada = carpeta / "05-montaje" / "musica.txt"
    if anotada.exists() and pathlib.Path(anotada.read_text(encoding="utf-8").strip()).is_file():
        return pathlib.Path(anotada.read_text(encoding="utf-8").strip())
    for f in (carpeta / "musica.mp3", carpeta / "musica_v1.mp3"):
        if f.exists():
            return f
    log = BASE_DIR / "logs" / f"render_{carpeta.name}.log"
    m = re.search(r"Música\s+: (\S+) \(banco: (\S+)\)", log.read_text(encoding="utf-8", errors="ignore")) if log.exists() else None
    f = BASE_DIR / "_musica_banco" / m.group(2) / m.group(1) if m else None
    return f if f and f.exists() else None


def zumbidos_de(carpeta, fin):
    """Los mismos zumbidos, en los mismos segundos y con la misma rotación que efectos.poner; en tantas pistas como se pisen."""
    ruta = carpeta / "05-montaje" / "timeline.json"
    if apagado(carpeta, "efectos") or not ruta.exists():
        return []
    sonidos = sorted((efectos.SFX / "zumbidos").glob("*.mp3")) or [efectos.SFX / "sfx_whoosh.mp3"]
    random.Random(carpeta.name).shuffle(sonidos)
    largos = {s: medir(s)[0] for s in sonidos}
    pistas = []
    for i, (t, _e) in enumerate(efectos.momentos(json.loads(ruta.read_text(encoding="utf-8")), fin)):
        s = sonidos[i % len(sonidos)]
        libre = next((p for p in pistas if p[-1][0] + p[-1][2] <= t), None)
        if libre is None:
            libre = []
            pistas.append(libre)
        libre.append((t, s, min(largos[s], fin - t)))
    return pistas


def main():
    a = argparse.ArgumentParser()
    a.add_argument("carpeta", type=pathlib.Path)
    a.add_argument("--hasta", type=float, default=0, help="solo los primeros N segundos")
    a.add_argument("--guardar", action="store_true")
    a.add_argument("--abrir", action="store_true")
    a.add_argument("--lanzar", action="store_true", help="exporta y abre CapCut (botón «Abrir en CapCut»)")
    o = a.parse_args()
    carpeta = o.carpeta.resolve()
    if o.abrir:
        if capcut_abierto():
            sys.exit("✗ CapCut está abierto: ciérralo y repite.")
        nombre = instalar(carpeta)
        subprocess.run(["open", "-a", "CapCut"])
        print(f"✓ Abriendo CapCut. Entra al proyecto «{nombre}»")
        return
    cards = app.test_client().get(f"/api/render_preview/{carpeta.relative_to(BASE_DIR.resolve())}").get_json()["segments"]
    audio = carpeta / f"{carpeta.name}.mp3"
    total = medir(audio)[0]
    molde_dir, molde, pistas = plantilla()
    por_id = {m["id"]: (grupo, m) for grupo, lista in molde["materials"].items() if isinstance(lista, list) for m in lista if isinstance(m, dict) and "id" in m}
    materiales = {g: ([] if isinstance(v, list) else v) for g, v in molde["materials"].items()}

    def pieza(tipo, archivo, inicio, dur):
        seg = copy.deepcopy(pistas[tipo]["segments"][0])
        grupo, mat = por_id[seg["material_id"]]
        mat = copy.deepcopy(mat)
        largo, ancho, alto = medir(archivo)
        mat.update(id=nuevo(), path=str(archivo), duration=int((largo or 10800) * US))
        if tipo == "video":
            foto = archivo.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
            mat.update(type="photo" if foto else "video", material_name=archivo.name, width=ancho, height=alto, has_audio=False, local_material_id="")
            mat["crop"] = {"upper_left_x": 0.0, "upper_left_y": 0.0, "upper_right_x": 1.0, "upper_right_y": 0.0,
                           "lower_left_x": 0.0, "lower_left_y": 1.0, "lower_right_x": 1.0, "lower_right_y": 1.0}
        else:
            mat.update(name=archivo.name, type="extract_music")
        materiales[grupo].append(mat)
        refs = []
        for r in seg["extra_material_refs"]:
            g, m = por_id.get(r, (None, None))
            if not g or g in ("transitions", "material_animations", "beats"):
                continue
            m = dict(copy.deepcopy(m), id=nuevo())
            materiales[g].append(m)
            refs.append(m["id"])
        us = int(dur * US)
        usa = min(us, int(largo * US)) if largo and tipo == "video" and mat["type"] == "video" else us
        seg.update(id=nuevo(), material_id=mat["id"], extra_material_refs=refs, keyframe_refs=[], common_keyframes=[], group_id="",
                   target_timerange={"start": int(inicio * US), "duration": us}, source_timerange={"start": 0, "duration": usa},
                   speed=usa / us, volume=1.0)
        for g in materiales.get("speeds", []):
            if g["id"] in refs:
                g["speed"] = usa / us
        if seg.get("clip"):
            seg["clip"].update(scale={"x": 1.0, "y": 1.0}, transform={"x": 0.0, "y": 0.0}, rotation=0.0, alpha=1.0)
        return seg

    videos = []
    for n, c in enumerate(cards):
        inicio = c["t_start"] if n else 0
        fin = cards[n + 1]["t_start"] if n + 1 < len(cards) else min(c["t_end"], total)
        if o.hasta:
            if inicio >= o.hasta:
                break
            fin = min(fin, o.hasta)
        if fin - inicio < 0.05:
            continue
        f = carpeta / "clips" / c["clip"] if c["type"] == "yt_clip" else carpeta / (c.get("clip_rel") or f"03-imagenes/{c['clip']}")
        if not f.exists():
            f = next(carpeta.glob(f"clips/**/{c['clip']}"), None)
        if not f:
            sys.exit(f"✗ Falta el archivo {c['clip']}")
        videos.append(pieza("video", f, inicio, fin - inicio))

    dur = videos[-1]["target_timerange"]["start"] + videos[-1]["target_timerange"]["duration"]
    voz = pieza("audio", audio, 0, dur / US)
    def sonido(archivo, inicio, largo, volumen):
        seg = pieza("audio", archivo, inicio, largo)
        seg["volume"] = seg["last_nonzero_volume"] = volumen
        return seg

    otras = [[sonido(s, t, d, efectos.VOLUMEN["whoosh"]) for t, s, d in p] for p in zumbidos_de(carpeta, dur / US)]
    musica, vueltas = musica_de(carpeta), []
    if musica:
        largo, t = medir(musica)[0], 0.0
        while dur / US - t > 0.5:
            vueltas.append(sonido(musica, t, min(largo, dur / US - t), 0.08))
            t += largo
        otras.insert(0, vueltas)
    nombre = "auto_" + carpeta.name + time.strftime("_%H%M")
    destino = carpeta / "capcut"
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir()
    info = copy.deepcopy(molde)
    info.update(id=nuevo(), duration=dur, materials=materiales, keyframe_graph_list=[], relationships=[], group_container=None, time_marks=None,
                static_cover_image_path="", path="", cover=None, canvas_config={**molde["canvas_config"], "ratio": "16:9", "width": 1920, "height": 1080})
    info["tracks"] = [dict(copy.deepcopy(pistas["video"]), id=nuevo(), segments=videos), dict(copy.deepcopy(pistas["audio"]), id=nuevo(), segments=[voz])]
    info["tracks"] += [dict(copy.deepcopy(pistas["audio"]), id=nuevo(), segments=s) for s in otras]
    for n, pista in enumerate(info["tracks"][1:], 1):
        for s in pista["segments"]:
            s["track_render_index"] = n
    (destino / "draft_info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    ahora = int(time.time() * US)
    meta = json.loads((molde_dir / "draft_meta_info.json").read_text(encoding="utf-8"))
    meta.update(draft_id=nuevo(), draft_name=nombre, draft_fold_path=str(CAPCUT / nombre), draft_root_path=str(CAPCUT), draft_materials=[],
                tm_draft_create=ahora, tm_draft_modified=ahora, tm_duration=dur)
    (destino / "draft_meta_info.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    for extra in ("draft_settings", "draft_agency_config.json"):
        if (molde_dir / extra).exists():
            shutil.copy2(molde_dir / extra, destino)

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", videos and str(materiales["videos"][0]["path"]), "-frames:v", "1", str(destino / "draft_cover.jpg")])
    abridor = carpeta / "Abrir en CapCut.command"
    abridor.write_text(f'#!/bin/zsh -l\ncd {shlex.quote(str(BASE_DIR))} && {shlex.quote(sys.executable)} exportar_capcut.py {shlex.quote(str(carpeta))} --abrir\n'
                       'echo; read -k1 "?Pulsa una tecla para cerrar"\n', encoding="utf-8")
    abridor.chmod(0o755)
    detalle = f"{len(videos)} clips + voz, {sum(map(len, otras)) - len(vueltas)} zumbidos, música {musica.name if musica else 'NO ENCONTRADA'}, {dur / US:.0f} s"
    if o.guardar or capcut_abierto():
        print(f"✓ Guardado en la carpeta del video ({detalle}). "
              + ("CapCut está abierto: ciérralo y vuelve a pulsar." if o.lanzar else "Se abre con doble clic en «Abrir en CapCut»"))
    else:
        nombre = instalar(carpeta)
        if o.lanzar:
            subprocess.run(["open", "-a", "CapCut"])
        print(f"✓ Proyecto «{nombre}» en CapCut: {detalle}" + (". Abriendo CapCut: entra en ese proyecto" if o.lanzar else ""))


if __name__ == "__main__":
    main()
