#!/usr/bin/env python3
"""
fichas_datos.py — Fichas animadas con DATOS DEL GUION (fecha, lista, cifras, recorrido, collage, pregunta,
personaje, cita, capitulo).

  python3 fichas_datos.py extraer <carpeta> [--max 8] [--hasta 900]   → 05-montaje/fichas.json (Claude, tu login)
  python3 fichas_datos.py render  <carpeta>                            → clips/fichas/ficha_XXXX.mp4 (720p, 5 s)

Revisa fichas.json antes de renderizar. Toda cifra de una ficha tiene que estar en el guion; si no, se descarta.
No las mete en la línea de tiempo: eso se hace después de que las apruebes.
"""
import random
import argparse, json, pathlib, re, shutil, subprocess, sys, zlib

RAIZ = pathlib.Path(__file__).resolve().parent
BASE = RAIZ / "atlas_templates" / "_base"
TIPOS = {"fecha", "lista", "cifras", "recorrido", "collage", "pregunta", "personaje", "cita", "capitulo"}
# fondo, papel, tinta, acento, suave — cada video toma una (y otra trama y lado de entrada)
PALETAS = [("#0f2b23", "#f4f1e6", "#14211c", "#d9902f", "#9fd8bd"), ("#14213d", "#f7f7fb", "#10172b", "#e63946", "#9bb4ff"),
           ("#2b1724", "#fbf3ec", "#2a1420", "#c8553d", "#f0b8d0"), ("#1c1c1f", "#f2ead8", "#1d1b16", "#3a86a8", "#cfcfd6"),
           ("#3a2a14", "#fff8ea", "#2b1f0e", "#2a7f62", "#ffd89a")]


def parrafos(carpeta):
    srt = (carpeta / f"{carpeta.name}.srt").read_text(encoding="utf-8").replace("\r", "")
    out = []
    for b in srt.strip().split("\n\n"):
        l = b.split("\n")
        if len(l) >= 3:
            h, m, s = l[1].split(" --> ")[0].replace(",", ".").split(":")
            out.append((int(h) * 3600 + int(m) * 60 + float(s), " ".join(l[2:])))
    return out


def cifras_ok(ficha, guion):
    texto = " ".join(str(v) for k, v in ficha.items() if k in ("titulo", "dato", "detalle", "items"))
    en_guion = set(re.sub(r"(?<=\d)[.,](?=\d)", "", guion).split())
    nums = set(re.findall(r"\d+", " ".join(en_guion)))
    return all(n in nums for n in re.findall(r"\d+", re.sub(r"(?<=\d)[.,](?=\d)", "", texto)))


def llano(s):
    return " ".join(re.sub(r"[^\w ]", " ", str(s).lower()).split())


def cita_ok(f, guion):
    """Una cita solo vale si está tal cual en el guion."""
    return f.get("tipo") != "cita" or (len(llano(f.get("dato", ""))) > 15 and llano(f.get("dato", "")) in llano(guion))


def extraer(carpeta, maximo, hasta):
    lineas = [(t, x) for t, x in parrafos(carpeta) if t < hasta]
    guion = " ".join(x for _, x in lineas)
    pide = f"""Elige hasta {maximo} momentos de este guion que se entiendan mejor con una ficha de datos en pantalla.
Usa SOLO datos que estén en el texto, sin añadir nada. Varía los tipos.
Tipos: fecha (titulo=mes y año, dato=día o año, detalle=lugar como «Ciudad, País»: si es un lugar real sale un MAPA con zoom a la ciudad) · lista (titulo, items=3 a 5 cortos) ·
cifras (titulo, items=2 a 4 como "11 Guantes de Oro", la cifra primero) · recorrido (titulo, items=2 a 4 lugares en orden) ·
collage (dato=cifra o año grande, titulo corto, detalle) · pregunta (titulo corto, dato=la pregunta) ·
personaje (SOLO el protagonista, una vez, al presentarlo: titulo=nombre, dato=oficio o cargo, items=1 o 2 datos como la edad, detalle=apodo si lo dice) ·
cita (SOLO palabras que el guion atribuye a alguien: titulo=quién y cuándo, dato=la frase copiada letra por letra, máx. 180 caracteres) ·
capitulo (al empezar un bloque nuevo del relato, máx. 3: titulo=2 a 5 palabras, detalle="Capítulo N").
Textos cortos. Cada ficha lleva "segundo" (el de la línea donde empieza) y "tipo".
Responde SOLO un JSON: una lista.

""" + "\n".join(f"[{int(t)}] {x}" for t, x in lineas)
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                        "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=300)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m:
        sys.exit(f"✗ Claude no devolvió fichas: {(r.stdout or r.stderr)[:300]}")
    todas = json.loads(m.group(0))
    buenas = sorted((f for f in todas if f.get("tipo") in TIPOS and f.get("titulo") and cifras_ok(f, guion) and cita_ok(f, guion)), key=lambda f: f.get("segundo", 0))
    (carpeta / "05-montaje" / "fichas.json").write_text(json.dumps(buenas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ {len(buenas)} fichas ({len(todas) - len(buenas)} descartadas por cifras que no están en el guion o formato)")


def insertar(carpeta):
    """Cada ficha ocupa el sitio del plano animado más cercano a su momento (no añade cortes ni rompe la separación)."""
    ftl, ff = carpeta / "05-montaje" / "timeline.json", carpeta / "05-montaje" / "fichas.json"
    tl, fichas = json.loads(ftl.read_text(encoding="utf-8")), json.loads(ff.read_text(encoding="utf-8"))
    planos = [s for s in tl["visual_timeline"] if s.get("type") == "plano_animado"]
    for s in planos:                      # repetir la orden no apila fichas
        if "clip_path_antes" in s:
            viejo = s.pop("clip_path_antes")
            s.pop("clip_path", None)
            if viejo:
                s["clip_path"] = viejo
    usados, puestos = set(), []
    for n, f in enumerate(fichas):
        cerca = sorted((abs(float(s["start_seconds"]) - f.get("segundo", 0)), i) for i, s in enumerate(planos) if i not in usados)
        if not cerca or cerca[0][0] > 15:
            print(f"  ⚠ sin plano cercano para la ficha {n} ({f['tipo']}, seg {f.get('segundo')})")
            continue
        s = planos[cerca[0][1]]
        usados.add(cerca[0][1])
        f["dur"] = round(float(s.get("end_seconds") or float(s["start_seconds"]) + float(s.get("duration", 5))) - float(s["start_seconds"]), 3)
        puestos.append((n, f, s))
    ff.write_text(json.dumps(fichas, ensure_ascii=False, indent=1), encoding="utf-8")
    render(carpeta)
    for n, f, s in puestos:
        s["clip_path_antes"] = s.get("clip_path")
        s["clip_path"] = str(carpeta / "clips" / "fichas" / f"ficha_{n:04d}.mp4")
        print(f"  {f['tipo']:10} → segundo {float(s['start_seconds']):.0f} ({f['dur']} s)")
    ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {len(puestos)} fichas en la línea de tiempo")

_NUM = {"1": "un uno una", "2": "dos", "3": "tres", "4": "cuatro", "5": "cinco", "6": "seis", "7": "siete", "8": "ocho",
        "9": "nueve", "10": "diez", "11": "once", "12": "doce"}
_VACIAS = {"para", "como", "pero", "sobre", "entre", "desde", "hasta", "este", "esta", "esos", "esas", "tiene", "tienen", "años", "año"}


def _sin_acentos(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def momento_dicho(carpeta, f):
    """Segundo EXACTO en que el audio dice el dato de la ficha (Whisper, tiempos por palabra). None si no lo encuentra.
    Busca primero lo que la ficha muestra (dato, items) y solo después el título; ventana de -5 a +12 s del segundo aproximado."""
    fw = carpeta / "05-montaje" / "whisper_palabras.json"
    if not fw.exists():
        return None
    palabras = json.loads(fw.read_text(encoding="utf-8")).get("palabras", [])
    centro = float(f.get("segundo", 0))
    ventana = [(float(a), _sin_acentos(re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", w))) for a, _, w in palabras if -5 <= float(a) - centro <= 12]

    def claves(textos):
        out = []
        for t in textos:
            for tok in re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", str(t)):
                n = _sin_acentos(tok)
                if tok.isdigit():
                    out += [tok] + _NUM.get(tok, "").split()
                elif len(n) >= 4 and n not in _VACIAS:
                    out.append(n)
        return out
    for textos in ([f.get("dato")], f.get("items") or [], [f.get("detalle")], [f.get("titulo")]):
        ks = claves([t for t in textos if t])
        # el primer item/dato que se dice (no la última coincidencia suelta)
        hits = sorted(a for a, w in ventana if any(w == k or (len(k) >= 5 and w.startswith(k[:5])) for k in ks))
        if hits:
            return hits[0]
    return None


def _ajustar_en_huecos(vt, s, objetivo):
    """Mueve el plano s (misma duración) hacia el segundo `objetivo` usando los huecos de al lado. Tras mover,
    el hueco de antes y el de después deben quedar en 0 o >= 3 s (regla: ninguna pieza < 3 s). Devuelve el desfase final."""
    otros = sorted((x for x in vt if x is not s), key=lambda x: float(x["start_seconds"]))
    ini, fin = float(s["start_seconds"]), float(s["end_seconds"])
    prev = max((float(x["end_seconds"]) for x in otros if float(x["end_seconds"]) <= ini + 1e-6), default=0.0)
    sig = min((float(x["start_seconds"]) for x in otros if float(x["start_seconds"]) >= fin - 1e-6), default=fin)
    gb, ga = ini - prev, sig - fin
    mejor = (abs(ini - objetivo), 0.0)
    paso = 0.05
    d = -gb
    while d <= ga + 1e-9:
        antes, despues = gb + d, ga - d
        if all(g < 0.02 or g >= 3.0 for g in (antes, despues)):
            e = abs(ini + d - objetivo)
            if e < mejor[0] - 1e-9:
                mejor = (e, d)
        d += paso
    d = round(mejor[1], 2)
    if d:
        s["start_seconds"], s["end_seconds"] = round(ini + d, 2), round(fin + d, 2)
    return round(float(s["start_seconds"]) - objetivo, 2)


CAMBIA = ("atlas_id", "atlas_style", "ia_prompt", "scene_description_es")


def proponer(carpeta, maximo=8, hasta=900):
    """Antes de aprobar: marca planos como fichas (solo texto, no renderiza). Se aprueban o desmarcan en la página."""
    ftl, ff = carpeta / "05-montaje" / "timeline.json", carpeta / "05-montaje" / "fichas.json"
    if not ff.exists():
        extraer(carpeta, maximo, hasta)
    tl, fichas = json.loads(ftl.read_text(encoding="utf-8")), json.loads(ff.read_text(encoding="utf-8"))
    planos = [s for s in tl["visual_timeline"] if s.get("type") == "plano_animado"]
    for s in planos:
        if not (s.get("ficha") or {}).get("directa"):
            restaurar(s)
    import planos_nuevos
    en_mapa = {planos_nuevos._llano(s["ficha"]["detalle"]).split(",")[0] for s in planos if (s.get("ficha") or {}).get("directa") and s["ficha"]["tipo"] == "fecha"}
    ya = {s["ficha"]["tipo"] for s in planos if (s.get("ficha") or {}).get("directa")}
    usados = 0
    import animaciones
    for f in fichas:
        if f["tipo"] in ("personaje", "cita", "capitulo") and not animaciones.permitida(carpeta, f"ficha_{f['tipo']}"):
            continue
        if f["tipo"] in ("personaje", "capitulo", "collage") and f["tipo"] in ya:
            continue        # ya la puso el disparador de la frase
        if f["tipo"] == "personaje" and not fotos_de(carpeta):
            print("  ⚠ ficha de personaje omitida: no hay fotos en fotos_protagonista/")
            continue
        dicho = momento_dicho(carpeta, f)         # el plano entra cuando el audio dice el dato (Whisper), no donde cae
        objetivo = (dicho - 0.2) if dicho is not None else float(f.get("segundo", 0))
        if f["tipo"] == "fecha" and planos_nuevos._llano(f.get("detalle") or "").split(",")[0] in en_mapa and any(
                (s.get("ficha") or {}).get("directa") and abs(float(s["start_seconds"]) - objetivo) <= 15 for s in planos):
            continue        # ese lugar ya tiene su mapa en ese momento
        # un plano con disparador propio (periódico, mapa, año…) no se deja quitar el sitio
        cerca = [s for s in planos if "ficha" not in s and (not s.get("disparador") or (f["tipo"] == "lista" and s["disparador"].startswith("enumera"))) and abs(float(s["start_seconds"]) - objetivo) <= 15]
        if not cerca:
            print(f"  ⚠ sin plano cercano para la ficha {f['tipo']} (seg {f.get('segundo')})")
            continue
        repite = __import__("collections").Counter(x.get("atlas_id") for x in planos)      # a igual cercanía, antes uno que ya sale más veces que uno único
        s = min(cerca, key=lambda s: abs(float(s["start_seconds"]) - objetivo) + (5 if repite[s.get("atlas_id")] < 2 else 0))
        if dicho is not None:
            desfase = _ajustar_en_huecos(tl["visual_timeline"], s, objetivo)
            marca = "✓" if abs(desfase) <= 1.0 else "⚠ DESFASADA"
            print(f"  {marca} ficha {f['tipo']}: el audio lo dice en {dicho:.1f} s; entra en {float(s['start_seconds']):.1f} s ({desfase:+.1f} s)")
        texto = " · ".join(filter(None, [f.get("titulo"), str(f.get("dato") or ""), f.get("detalle"), ", ".join(map(str, f.get("items") or []))]))
        s["plano_antes"] = {k: s.get(k) for k in CAMBIA}
        s.update(ficha=f, atlas_id="ficha", atlas_style=f"Ficha {f['tipo']}", ia_prompt=f"Ficha {f['tipo']}: {texto}",
                 scene_description_es=f"[Ficha {f['tipo']}] {texto}")
        usados += 1
    ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {usados} fichas propuestas en la línea de tiempo")


def restaurar(s):
    if "ficha" in s:
        s.pop("ficha")
        s.update(s.pop("plano_antes", {}))


def tiempos_items(carpeta, f, inicio):
    """Segundo (desde el inicio de la ficha) en que el audio dice cada item; None si no se encuentra."""
    return [None if (m := momento_dicho(carpeta, {"items": [it], "segundo": inicio})) is None else round(m - inicio, 2) for it in (f.get("items") or [])]


def alargar_listas(carpeta, tl):
    """Las fichas de lista y de recorrido pueden durar hasta 12 s: duran hasta que el audio dice el último dato (+ lo que tarda en decirlo).
    Se estiran sobre los huecos de relleno de al lado (los clips `medida_<inicio>_<dur>` que quedan tapados se sacan de clips_order)."""
    import re
    mp = carpeta / "metadata.json"
    meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    orden = list(meta.get("clips_order") or [])
    pp = carpeta / "05-montaje" / "relleno_propuesta.json"          # reparto de huecos (lo deja armar_relleno --propuesta)
    prop = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else []
    fijos = sorted((float(x["start_seconds"]), float(x["end_seconds"])) for x in tl["visual_timeline"] if x.get("type") != "relleno")
    cambio = False
    for s in tl["visual_timeline"]:
        f = s.get("ficha")
        if not f or f.get("tipo") not in ("recorrido", "lista") or not f.get("items"):
            continue
        ini, fin = float(s["start_seconds"]), float(s["end_seconds"])
        ts = [t for t in tiempos_items(carpeta, f, ini) if t is not None]
        if not ts:
            continue
        quiere = min(ini + max(ts) + 2.5, ini + 12)         # último dato dicho + lo que tarda en decirlo
        sig = min((a for a, _ in fijos if a >= fin - 1e-6), default=quiere)
        while fin < quiere - 0.5:
            fila = next((r for r in prop if abs(float(r["inicio"]) - fin) < 0.06), None)
            slot = next((n for n in orden if (m := re.search(r"medida_(\d{6})_(\d{3})", n)) and int(m.group(1)) == round(fin * 10)), None)
            if fila:
                nuevo = round(float(fila["fin"]), 2)
            elif slot:
                nuevo = round(fin + int(re.search(r"medida_\d{6}_(\d{3})", slot).group(1)) / 10, 2)
            else:
                break
            if nuevo > ini + 12 or nuevo > sig + 1e-6:
                break
            if fila:
                prop.remove(fila)
            if slot:
                orden.remove(slot)
            fin, cambio = nuevo, True
        if fin > float(s["end_seconds"]) + 1e-6:
            s["end_seconds"], s["duration"] = round(fin, 2), round(fin - ini, 2)
            print(f"  ↔ ficha {f['tipo']} «{f.get('titulo')}»: ahora dura {fin - ini:.1f} s (el audio dice el último dato a los {max(ts):.1f} s)")
    if cambio:
        if prop is not None and pp.exists():
            pp.write_text(json.dumps(prop, ensure_ascii=False, indent=1), encoding="utf-8")
        meta["clips_order"] = orden
        mp.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def colocar(carpeta):
    """Tras aprobar: anima las fichas aceptadas. Las desmarcadas vuelven a ser el plano animado de antes."""
    ftl, fa = carpeta / "05-montaje" / "timeline.json", carpeta / "05-montaje" / "aprobados.json"
    tl = json.loads(ftl.read_text(encoding="utf-8"))
    fuera = set(json.loads(fa.read_text(encoding="utf-8")).get("yt_ids", [])) if fa.exists() else set()
    for s in tl["visual_timeline"]:
        if s.get("segment_id") in fuera:
            restaurar(s)
    alargar_listas(carpeta, tl)
    con = [s for s in tl["visual_timeline"] if "ficha" in s]
    if con:
        fichas = [{**s["ficha"], "dur": round(float(s["end_seconds"]) - float(s["start_seconds"]), 3),
                   "tiempos": tiempos_items(carpeta, s["ficha"], float(s["start_seconds"]))} for s in con]
        (carpeta / "05-montaje" / "fichas.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=1), encoding="utf-8")
        # solo se vuelven a animar si cambió algo (datos de las fichas, la plantilla o las fotos); si no, se reusan los clips ya hechos
        import hashlib
        plantilla = RAIZ / "atlas_templates" / "fichas.tsx"
        sello = hashlib.sha1(json.dumps([fichas, plantilla.stat().st_size, plantilla.stat().st_mtime_ns, [f.name for f in fotos_de(carpeta)]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        marca = carpeta / "clips" / "fichas" / "_sello.json"
        hechos = all((carpeta / "clips" / "fichas" / f"ficha_{n:04d}.mp4").exists() for n in range(len(con)))
        if hechos and marca.exists() and json.loads(marca.read_text(encoding="utf-8")).get("sello") == sello:
            print("  ✓ fichas sin cambios: se reusan los clips ya animados", flush=True)
        else:
            render(carpeta)
            marca.write_text(json.dumps({"sello": sello}), encoding="utf-8")
        (carpeta / "03-imagenes").mkdir(exist_ok=True)
        for n, s in enumerate(con):
            destino = carpeta / "03-imagenes" / f"plano_animado_{int(s['segment_id']):02d}.mp4"
            shutil.copy2(carpeta / "clips" / "fichas" / f"ficha_{n:04d}.mp4", destino)
            s["clip_path"] = str(destino)
    ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {len(con)} fichas animadas")


def fotos_de(carpeta):
    return sorted(f for f in (carpeta / "fotos_protagonista").glob("*") if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})


def retrato(fotos, destino):
    """Foto para la ficha de personaje: una sola cara, grande, recortada en vertical 10:13 (caras.swift, detector del Mac)."""
    r = subprocess.run(["swift", str(RAIZ / "caras.swift"), *map(str, fotos)], capture_output=True, text=True, timeout=600)
    mejor = None
    for linea in r.stdout.splitlines():
        ruta, *n = linea.split("\t")
        cx, cy, cara, ancho_img, alto_img = map(int, n)
        alto = min(alto_img, int(cara * 3.2), int(ancho_img * 1.3))
        puntos = min(alto, 780) * (cara / alto)          # más resolución y cara más grande = mejor
        if not mejor or puntos > mejor[0]:
            mejor = (puntos, ruta, cx, cy, alto, ancho_img, alto_img)
    if not mejor:
        return False
    _, ruta, cx, cy, alto, ancho_img, alto_img = mejor
    ancho = int(alto / 1.3)
    x0, y0 = max(0, min(ancho_img - ancho, cx - ancho // 2)), max(0, min(alto_img - alto, cy - int(alto * 0.4)))
    return subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", ruta, "-vf", f"crop={ancho}:{alto}:{x0}:{y0}", "-frames:v", "1", str(destino)]).returncode == 0


def look(carpeta):
    """Forma de tarjeta, letra y trama de este video: las menos usadas en los anteriores (repetir el render las conserva)."""
    f = RAIZ / "config" / "looks_usados.json"
    usados = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    import temas_video
    todos, usados = usados, usados.setdefault(temas_video.canal(carpeta), {})   # cuenta por canal
    if str(carpeta) not in usados:
        nuevo = []
        for i in range(3):  # 7 formas, 7 letras, 7 tramas
            previos = [v[i] for v in usados.values()]
            ajenos = [v[i] for n, del_otro in todos.items() if del_otro is not usados for v in del_otro.values()]
            nuevo.append(min(range(7), key=lambda k: (k in previos[-4:], ajenos.count(k), previos.count(k), zlib.crc32(f"{carpeta.name}{i}{k}".encode()))))
        usados[str(carpeta)] = nuevo
        f.write_text(json.dumps(todos, ensure_ascii=False, indent=1), encoding="utf-8")
    return usados[str(carpeta)]


def variar(fichas, semilla):
    """Cada ficha con entrada, diseño, posición, cámara y escritura distintas; no repite hasta agotar las opciones."""
    azar = random.Random(semilla)
    bolsas, turno = {}, {}
    def saca(nombre, n):
        if not bolsas.get(nombre):
            bolsas[nombre] = azar.sample(range(n), n)
        return bolsas[nombre].pop()
    for f in fichas:
        f.update(e=saca("e", 11), v=saca("v" + f["tipo"], 3), pos=saca("pos", 4), cam=saca("cam", 6), r=saca("r", 4))


def render(carpeta):
    fichas = json.loads((carpeta / "05-montaje" / "fichas.json").read_text(encoding="utf-8"))
    trabajo, salida = carpeta / "_trabajo" / "seg_fichas", carpeta / "clips" / "fichas"
    shutil.rmtree(trabajo, ignore_errors=True)
    (trabajo / "public").mkdir(parents=True)
    salida.mkdir(parents=True, exist_ok=True)
    fotos = fotos_de(carpeta)
    h = zlib.crc32(carpeta.name.encode())
    k = 0
    for f in fichas:
        if f["tipo"] == "collage" and fotos and not f.get("foto"):
            foto = fotos[(h + k) % len(fotos)]
            k += 1
            shutil.copy2(foto, trabajo / "public" / f"c{k}{foto.suffix}")
            f["foto"] = f"c{k}{foto.suffix}"
        if f["tipo"] == "personaje" and retrato(fotos, trabajo / "public" / "retrato.jpg"):
            f["foto"] = "retrato.jpg"
        elif f["tipo"] in ("personaje", "cita", "capitulo") and fotos:
            foto = fotos[(h + k) % len(fotos)]
            k += 1
            shutil.copy2(foto, trabajo / "public" / f"c{k}{foto.suffix}")
            f["foto" if f["tipo"] == "personaje" else "fondo"] = f"c{k}{foto.suffix}"
    total = 0
    for f in fichas:
        f["cuadros"], f["desde"] = round(float(f.get("dur", 5)) * 30), total
        total += f["cuadros"]
    import planos_nuevos        # REGLA: si la ficha habla de un lugar (ciudad, país), va un plano de mapa con zoom, no una tarjeta
    modo = h % 3
    for f in fichas:
        if f["tipo"] == "fecha" and not f.get("mapa"):
            lugar = planos_nuevos.lugar_de(f.get("detalle", ""))
            if lugar:
                f["mapa"] = {**planos_nuevos.mapa_lugar(lugar), "modo": modo}      # día, noche, relieve: se turnan
                modo = (modo + 1) % 3
                print(f"  🗺 ficha «{f['titulo']}» → mapa de {lugar['pais'] or lugar['ciudad']} con zoom a {lugar['ciudad']}")
    forma, letra, trama = look(carpeta)
    variar(fichas, h)
    p = PALETAS[h % len(PALETAS)]
    tema = dict(zip(("fondo", "papel", "tinta", "acento", "suave"), p), trama=trama, forma=forma, letra=letra, lado=1 if (h // 15) % 2 else -1)
    import temas_video
    if temas_video.activo(carpeta):
        t = temas_video.tema(carpeta)
        tema.update(css=t["css"], fondo=t["base"], sobre=t["sobre"], papel=t["papel"], tinta=t["tinta"], acento=t["acento"], suave=t["acento"])
    temas = [tema]
    if temas_video.activo(carpeta):         # cada ficha con otro fondo, otro color y otra forma: nada se repite en el video
        antes = temas_video.cuantos_frase(carpeta)
        dis = temas_video.secuencia(carpeta, antes + len(fichas))[antes:]
        temas = []
        for i, t in enumerate(dis):
            tm = dict(zip(("fondo", "papel", "tinta", "acento", "suave"), p), trama=(trama + 3 * i) % 7, forma=(forma + i) % 7,
                      letra=(letra + 2 * i) % 7, lado=1 if (h // 15 + i) % 2 else -1)
            tm.update(css=t["css"], fondo=t["base"], sobre=t["sobre"], papel=t["papel"], tinta=t["tinta"], acento=t["acento"], suave=t["acento"])
            temas.append(tm)
    import estilos      # el estilo copiado de un canal pinta también las fichas
    temas = json.loads(estilos.pintar(json.dumps(temas), carpeta))
    estilos.fotos_en_gris(trabajo / "public", carpeta)
    shutil.copy2(RAIZ / "atlas_templates" / "fichas.tsx", trabajo)
    shutil.copy2(BASE / "package.json", trabajo)
    (trabajo / "node_modules").symlink_to(BASE / "node_modules")
    (trabajo / "index.tsx").write_text(
        'import React from "react";\nimport {Composition, Sequence, AbsoluteFill, registerRoot} from "remotion";\n'
        'import {FichaVista} from "./fichas";\n'
        f"const F = {json.dumps(fichas, ensure_ascii=False)};\nconst T = {json.dumps(temas)};\n"
        "const C = () => <AbsoluteFill>{F.map((f, i) => <Sequence key={i} from={f.desde} durationInFrames={f.cuadros}><FichaVista f={f} t={T[i % T.length]} /></Sequence>)}</AbsoluteFill>;\n"
        f'registerRoot(() => <Composition id="C" component={{C}} durationInFrames={{{total}}} fps={{30}} width={{1920}} height={{1080}} />);\n',
        encoding="utf-8")
    todo = trabajo / "todo.mp4"
    r = subprocess.run(["npx", "remotion", "render", "index.tsx", "C", str(todo), "--overwrite", "--muted", "--bundle-cache=false", "--scale=0.6666666666666666"],
                       cwd=trabajo, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"✗ Render fallido:\n{(r.stderr or r.stdout)[-1500:]}")
    for viejo in salida.glob("ficha_*.mp4"):
        viejo.unlink()
    for n in range(len(fichas)):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(fichas[n]["desde"] / 30), "-i", str(todo), "-frames:v", str(fichas[n]["cuadros"]), "-c:v", "libx264",
                        "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(salida / f"ficha_{n:04d}.mp4")], check=True)
    todo.rename(salida / "muestra_todas.mp4")
    print(f"✓ {len(fichas)} fichas en {salida}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("accion", choices=["extraer", "render", "insertar", "proponer", "colocar"])
    a.add_argument("carpeta", type=pathlib.Path)
    a.add_argument("--max", type=int, default=8)
    a.add_argument("--hasta", type=float, default=900)
    o = a.parse_args()
    c = o.carpeta.resolve()
    if o.accion in ("extraer", "proponer"):
        {"extraer": extraer, "proponer": proponer}[o.accion](c, o.max, o.hasta)
    else:
        {"render": render, "insertar": insertar, "colocar": colocar}[o.accion](c)
