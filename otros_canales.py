"""Canales de referencia por arco (se ponen desde la app) y lo que ellos, y el canal del video elegido, ya publicaron del personaje."""
import json, pathlib, re, subprocess, unicodedata, urllib.parse

ARCHIVO = pathlib.Path(__file__).parent / "config" / "canales_referencia.json"
YT = "/opt/homebrew/bin/yt-dlp"


def llano(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c))


def _yt(*args, segundos=90):
    try:
        return subprocess.run([YT, "--extractor-args", "youtube:lang=es", *args], capture_output=True, text=True, timeout=segundos).stdout.splitlines()
    except subprocess.TimeoutExpired:
        return []


def _datos():
    return json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else {}


def arco_de(canal):
    """Los referentes son de cada canal mío."""
    return str(canal or "").strip().lower()


def seguidos():
    f = ARCHIVO.parent / "seguimiento.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return sorted(({"url": u, "nombre": x.get("nombre") or u} for u, x in d.items()), key=lambda c: c["nombre"].lower())


def canales(arco, agregar="", quitar=""):
    """Lista de canales del arco; agrega (enlace, @usuario o nombre) o quita uno."""
    datos, n = _datos(), arco_de(arco)
    if not n:
        raise ValueError("Elige primero tu canal")
    lista = datos.setdefault(n, [])
    agregar = str(agregar or "").strip()
    ya = next((c for c in seguidos() if c["url"] == agregar), None)
    if ya:
        if ya["url"] not in [c["url"] for c in lista]:
            lista.append(ya)
    elif agregar:
        if agregar.startswith("@"):
            agregar = "https://www.youtube.com/" + agregar
        if "youtu" in agregar:
            destino = agregar.split("?")[0].rstrip("/")
            if "/watch" not in agregar and "youtu.be/" not in agregar and not destino.endswith("/videos"):
                destino += "/videos"
            destino = agregar if "/watch" in agregar else destino
        else:
            destino = "ytsearch1:" + agregar
        campos = "%(channel_url,playlist_channel_url)s|%(channel,playlist_channel)s"
        sale = _yt("--flat-playlist", "-I", "1", "--print", campos, destino)
        url, _, nombre = (sale[0] if sale else "").partition("|")
        if not url.startswith("http"):
            raise ValueError("No encontré ese canal: pega el enlace del canal")
        if url not in [c["url"] for c in lista]:
            lista.append({"url": url, "nombre": nombre})
    if quitar:
        datos[n] = lista = [c for c in lista if c["url"] != quitar]
    if agregar or quitar:
        ARCHIVO.parent.mkdir(exist_ok=True)
        ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return lista


def origen(video_id):
    """El canal del video que se eligió."""
    sale = _yt("--skip-download", "--print", "%(channel_url)s|%(channel)s", "https://youtu.be/" + video_id)
    url, _, nombre = (sale[0] if sale else "").partition("|")
    return {"url": url, "nombre": nombre, "propio": True} if url.startswith("http") else None


def limpiar(nombres):
    """Quita lo que va entre paréntesis y separa el apodo entre comillas: «José Luis Rodríguez "El Puma" (cantante…)» → nombre, apodo."""
    salida = []
    for n in nombres:
        n = re.sub(r"\(.*?\)", " ", str(n))
        apodos = re.findall(r"[\"“”'‘’«»]([^\"“”'‘’«»]{3,30})[\"“”'‘’«»]", n)
        base = re.sub(r"[\"“”'‘’«»][^\"“”'‘’«»]*[\"“”'‘’«»]", " ", n)
        for x in [" ".join(base.split())] + [" ".join(a.split()) for a in apodos]:
            if len(x) > 3 and x not in salida:
                salida.append(x)
    return salida


def videos(nombres, arco, video_id):
    """nombres: como se conoce al personaje. Devuelve sus videos en el canal elegido y en los del arco, por vistas."""
    nombres = limpiar(nombres)
    propio = origen(video_id)
    lista = ([propio] if propio else []) + [c for c in _datos().get(arco_de(arco), []) if not propio or c["url"] != propio["url"]]
    claves = [llano(n) for n in nombres if len(n) > 3]
    salida = []
    for c in lista:
        vistos = {video_id}
        for nombre in nombres[:4]:
            busca = c["url"] + "/search?query=" + urllib.parse.quote(nombre)
            for l in _yt("--flat-playlist", "-I", "1:20", "--print", "%(id)s|%(view_count)s|%(title)s", busca):
                i, v, t = (l.split("|", 2) + ["", ""])[:3]
                if t and i not in vistos and any(re.search(r"\b" + re.escape(k) + r"\b", llano(t)) for k in claves):
                    vistos.add(i)
                    salida.append({"id": i, "titulo": t, "vistas": int(v) if v.isdigit() else 0, "canal": c["nombre"], "propio": bool(c.get("propio"))})
    return {"videos": sorted(salida, key=lambda x: -x["vistas"]), "canales": [c["nombre"] for c in lista]}
