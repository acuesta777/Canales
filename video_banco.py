"""Video de banco (Pexels y Pixabay, gratis) para los huecos de clip a partir del minuto 15, en vez del video de referencia.
La búsqueda sale de lo que se narra en el hueco; CLIP (local, gratis) elige entre las miniaturas; no se repite ningún video."""
import json, pathlib, random, re, subprocess, urllib.parse, urllib.request

DESDE = 900  # s
TEMAS = (("mansi[oó]n|casa|propiedad|residencia", "luxury mansion"), ("piscina", "luxury pool"), ("rancho|finca|hacienda|campo", "ranch countryside"),
         ("auto|carro|veh[ií]culo|ferrari|lamborghini|mercedes", "sports car"), ("avi[oó]n|jet|vuelo|viaj", "private jet travel"),
         ("contrato|firm[oó]|acuerdo", "signing contract"), ("juez|tribunal|demanda|divorcio|corte|abogad", "courtroom gavel"),
         ("d[oó]lar|millon|fortuna|salario|sueldo|dinero|patrimonio", "counting money dollars"), ("banco|inversi|negocio|empresa", "business office"),
         ("b[eé]isbol|jonr[oó]n|bateo|bate\\b", "baseball stadium"), ("f[uú]tbol|gol\\b|goles", "soccer stadium"),
         ("canci[oó]n|concierto|cantant|disco|m[uú]sica", "concert microphone"), ("pel[ií]cula|cine|actor|actriz|telenovela", "film camera cinema"),
         ("hospital|salud|enfermedad|m[eé]dico", "hospital corridor"), ("ni[ñn]ez|infancia|barrio|pobreza", "latin american neighborhood"),
         ("hijos|familia|boda|esposa|matrimonio", "family walking sunset"), ("premio|trofeo|r[eé]cord|campe[oó]n", "trophy award"),
         ("venezuela|caracas|maracay", "venezuela city"), ("m[eé]xico", "mexico city"), ("miami|florida", "miami aerial"), ("detroit|michigan", "detroit city"))
OTRO = "luxury lifestyle city night"
VARIADOS = (OTRO, "aerial city day", "luxury hotel interior", "highway driving sunset", "ocean coast aerial", "newspaper reading", "walking downtown people")


def consulta(texto, evitar=()):
    """El tema más mencionado en lo narrado, saltando los que acaban de salir."""
    cuentas = sorted(((len(re.findall(p, texto or "", re.I)), -n, q) for n, (p, q) in enumerate(TEMAS)), reverse=True)
    mejor = next((q for c, _n, q in cuentas if c and q not in evitar), None)
    return mejor or next(q for q in VARIADOS if q not in evitar)


def _huella(video):
    """Huella de un fotograma, para no repetir el mismo plano aunque venga con otro código."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(video), "-frames:v", "1", "-vf", "scale=8:8,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    px = r.stdout[:64]
    media = sum(px) / max(len(px), 1)
    return "".join("1" if p > media else "0" for p in px)


def _json(url, cabeceras=None):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **(cabeceras or {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def _key(nombre):
    f = pathlib.Path.home() / nombre
    return f.read_text().strip() if f.exists() else ""


def buscar(q):
    """[{id, url, miniatura, dur}] horizontales de las dos fuentes."""
    out, e = [], urllib.parse.quote(q)
    try:
        for v in _json(f"https://api.pexels.com/videos/search?query={e}&per_page=30&orientation=landscape", {"Authorization": _key(".pexels_key")})["videos"]:
            fs = sorted((f for f in v["video_files"] if 720 <= (f.get("height") or 0) <= 1080), key=lambda f: f["height"])
            if fs:
                out.append(dict(id=f"pexels{v['id']}", url=fs[0]["link"], miniatura=v["image"], dur=v["duration"]))
    except Exception as x:
        print(f"  ⚠ Pexels: {type(x).__name__}")
    try:
        for v in _json(f"https://pixabay.com/api/videos/?key={_key('.pixabay_key')}&q={e}&per_page=30&video_type=film&safesearch=true")["hits"]:
            f = next((v["videos"][t] for t in ("medium", "large", "small") if v["videos"].get(t, {}).get("url")), None)
            if f and f["width"] > f["height"]:
                out.append(dict(id=f"pixabay{v['id']}", url=f["url"], miniatura=f.get("thumbnail", ""), dur=v["duration"]))
    except Exception as x:
        print(f"  ⚠ Pixabay: {type(x).__name__}")
    return out


_busquedas, _orden = {}, {}


def _ordenados(carpeta, q):
    """Candidatos de una consulta, los que más se parecen a ella primero."""
    if q not in _orden:
        c = _busquedas.setdefault(q, buscar(q))
        random.Random(carpeta.name + q).shuffle(c)
        try:
            from clip_semantico import puntuar_imagenes
            tmp = carpeta / "_trabajo" / "banco_mini"
            tmp.mkdir(parents=True, exist_ok=True)
            con = []
            for v in c[:40]:
                f = tmp / f"{v['id']}.jpg"
                try:
                    if not f.exists():
                        req = urllib.request.Request(v["miniatura"], headers={"User-Agent": "Mozilla/5.0"})
                        f.write_bytes(urllib.request.urlopen(req, timeout=15).read())
                    con.append((v, str(f)))
                except Exception:
                    pass
            puntos = puntuar_imagenes([dict(texto=q, rutas=[r for _v, r in con])])[0]
            c = [v for _p, v in sorted(zip(puntos, (v for v, _r in con)), key=lambda x: -x[0])]
        except Exception as x:
            print(f"  ⚠ banco sin ordenar por parecido ({type(x).__name__})")
        _orden[q] = c
    return _orden[q]


def clip(carpeta, inicio, dur, texto):
    """Clip de banco con el largo exacto del hueco, en clips/. Devuelve el nombre o None."""
    carpeta = pathlib.Path(carpeta)
    salida = carpeta / "clips" / f"medida_banco_{int(inicio * 10):06d}_{int(dur * 10):03d}.mp4"
    reg = carpeta / "clips" / "_banco_usados.json"
    usados = json.loads(reg.read_text()) if reg.exists() else {}
    if salida.exists():
        return salida.name
    recientes = [u["tema"] for u in list(usados.values())[-2:]]
    q = consulta(texto, evitar=recientes if len(set(recientes)) == 1 else recientes[-1:] * 0)
    for consulta_q in (q, *VARIADOS):
        for v in _ordenados(carpeta, consulta_q):
            if any(u["id"] == v["id"] for u in usados.values()) or v["dur"] < dur + 0.3:
                continue
            temporal = salida.with_name(f"_tmp_{salida.name}")
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-user_agent", "Mozilla/5.0", "-i", v["url"], "-t", f"{dur + 0.2:.2f}", "-an",
                                "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=30",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(temporal)], capture_output=True, text=True, timeout=300)
            if r.returncode or not temporal.exists():
                temporal.unlink(missing_ok=True)
                continue
            huella = _huella(temporal)
            if any(sum(x != y for x, y in zip(huella, u["huella"])) <= 6 for u in usados.values()):
                temporal.unlink()
                continue
            temporal.replace(salida)
            usados[salida.name] = dict(id=v["id"], tema=consulta_q, huella=huella)
            reg.write_text(json.dumps(usados, indent=1))
            return salida.name
    return None
