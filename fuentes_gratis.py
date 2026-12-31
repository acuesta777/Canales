"""Imágenes de la web SIN gastar créditos: Wikimedia Commons (sin llave); DuckDuckGo (sin licencia) solo como último recurso.
Brave queda solo para el botón "Buscar otra" de la página de aprobación."""
import html, json, pathlib, re, subprocess, sys, urllib.parse, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
from agencias import url_de_agencia, archivo_de_agencia
UA = {"User-Agent": "Mozilla/5.0 (canales-pipeline)"}


def _limpio(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", str(t or "")))).strip()[:80]


def openverse(termino, n=6):
    """Archivos abiertos (sin llave). Solo licencias que permiten uso comercial y modificar."""
    url = ("https://api.openverse.org/v1/images/?license=cc0,pdm,by,by-sa&mature=false&page_size=%d&q=%s"
           % (n, urllib.parse.quote(termino)))
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20))["results"]
    except Exception:
        return []
    out = []
    for x in d:
        lic = x.get("license", "")
        nombre = {"cc0": "CC0", "pdm": "Dominio público"}.get(lic, f"CC {lic.upper()} {x.get('license_version') or ''}".strip())
        out.append(dict(url=x["url"], w=x.get("width") or 0, h=x.get("height") or 0, fuente="openverse",
                        autor=_limpio(x.get("creator")), licencia=nombre, pagina=x.get("foreign_landing_url", ""),
                        titulo=_limpio(x.get("title"))))
    return [c for c in out if not url_de_agencia(c["url"], c["pagina"])]


def wikimedia(termino, n=6):
    url = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=%d&prop=imageinfo"
           "&iiprop=url%%7Csize%%7Cmime%%7Cextmetadata&iiurlwidth=1600&format=json&gsrsearch=%s" % (n, urllib.parse.quote(termino)))
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20)).get("query", {}).get("pages", {})
    except Exception:
        return []
    out = []
    for p in d.values():
        i = p.get("imageinfo", [{}])[0]
        if i.get("mime", "").startswith("image/jp") or i.get("mime") == "image/png":
            m = i.get("extmetadata", {})
            out.append(dict(url=i.get("thumburl") or i["url"], w=i.get("width", 0), h=i.get("height", 0), fuente="wikimedia",
                            autor=_limpio(m.get("Artist", {}).get("value")), pagina=i.get("descriptionurl", ""),
                            licencia=_limpio(m.get("LicenseShortName", {}).get("value")),
                            titulo=_limpio(p.get("title", "").removeprefix("File:").rsplit(".", 1)[0])))
    return out


def ddg(termino, n=8):
    """A veces responde vacío por ir muy seguido: se espera y se pregunta otra vez."""
    for espera in (0, 3, 8):
        __import__("time").sleep(espera)
        if r := _ddg(termino, n):
            return r
    return []


def _ddg(termino, n):
    cod = ("import json,sys\nfrom ddgs import DDGS\n"
           "r=DDGS().images(sys.argv[1], max_results=int(sys.argv[2]))\n"
           "print(json.dumps([dict(url=x['image'],pagina=x.get('url',''),titulo=x.get('title',''),w=int(x.get('width') or 0),h=int(x.get('height') or 0)) for x in r]))")
    try:
        r = subprocess.run([str(RAIZ / ".venv_clip" / "bin" / "python"), "-c", cod, termino, str(n)],
                           capture_output=True, text=True, timeout=60)
        return [dict(x, fuente="duckduckgo") for x in json.loads(r.stdout) if not url_de_agencia(x["url"], x.get("pagina"))]
    except Exception:
        return []


def _llave(nombre):
    f = pathlib.Path.home() / f".{nombre}_key"
    return f.read_text().strip() if f.exists() else ""


def pexels(termino, n=6):
    """Banco libre y sin crédito: casas, autos, ciudades, dinero. No tiene famosos."""
    if not _llave("pexels"):
        return []
    url = "https://api.pexels.com/v1/search?per_page=%d&orientation=landscape&locale=es-ES&query=%s" % (n, urllib.parse.quote(termino))
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, Authorization=_llave("pexels"))), timeout=20))
    except Exception:
        return []
    return [dict(url=x["src"]["large2x"], w=x["width"], h=x["height"], fuente="pexels", autor=x.get("photographer", ""),
                 licencia="Pexels (libre)", pagina=x.get("url", ""), titulo=_limpio(x.get("alt"))) for x in d.get("photos", [])]


def pixabay(termino, n=6):
    if not _llave("pixabay"):
        return []
    url = ("https://pixabay.com/api/?key=%s&image_type=photo&orientation=horizontal&lang=es&safesearch=true&per_page=%d&q=%s"
           % (_llave("pixabay"), max(n, 3), urllib.parse.quote(termino[:100])))
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20))
    except Exception:
        return []
    return [dict(url=x["largeImageURL"], w=x.get("imageWidth", 0), h=x.get("imageHeight", 0), fuente="pixabay", autor=x.get("user", ""),
                 licencia="Pixabay (libre)", pagina=x.get("pageURL", ""), titulo=_limpio(x.get("tags"))) for x in d.get("hits", [])]


NUMERAL = "0123456789acdefghijklmnopqrstuvwxyz"      # un solo signo por candidata (los demás las buscan con _?); sin «b», que es la marca de Brave
LADO_MAX = 2000      # lado mayor máximo de una imagen descargada


def buscar(termino, destino, prefijo, n=6, personaje="", exige=None):
    """Descarga hasta n candidatas a destino/<prefijo>_k.jpg. Devuelve [(ruta, fuente)].
    exige(título, página): si se da, solo entran las fotos cuya página habla de la persona buscada (validar_fotos.exigencia)."""
    from PIL import Image
    import io
    destino = pathlib.Path(destino); destino.mkdir(parents=True, exist_ok=True)
    # una de cada fuente por turno, para que ninguna llene sola los n cupos
    # Si la búsqueda nombra al personaje: archivos abiertos y web. Si es genérica (casa, auto, ciudad): bancos libres primero.
    nombra = any(t in termino.lower() for t in personaje.lower().split() if len(t) > 2)
    listas = [wikimedia(termino, n), openverse(termino, n)]
    if personaje and not nombra:
        listas = [pexels(termino, n), pixabay(termino, n), openverse(termino, n), wikimedia(termino, n)]
    vistas = set()
    out = []

    def candidatas():
        """Primero las fuentes libres; DuckDuckGo (sin licencia) solo si de ellas no salió ninguna."""
        for i in range(max(map(len, listas), default=0)):
            yield from (l[i] for l in listas if i < len(l))
        if not out:
            yield from ddg(termino, 60 if exige else n + 4)

    for c in candidatas():
        if c["url"] in vistas or vistas.add(c["url"]):
            continue
        if len(out) >= n:
            break
        if exige and not exige(c.get("titulo", ""), c.get("pagina", "")):
            continue
        try:
            datos = urllib.request.urlopen(urllib.request.Request(c["url"], headers=UA), timeout=20).read()
            if url_de_agencia(c["url"]) or archivo_de_agencia(datos):
                continue
            im = Image.open(io.BytesIO(datos)).convert("RGB")
            if min(im.size) < 600:
                continue
            if max(im.size) > LADO_MAX:
                im.thumbnail((LADO_MAX, LADO_MAX), Image.LANCZOS)      # el video es de 1920×1080: más píxeles solo hacen lento todo
            ruta = destino / f"{prefijo}_{NUMERAL[len(out)]}.jpg"
            im.save(ruta, quality=90)
            # autor y licencia junto a la foto: creditos.py los usa para la descripción
            ruta.with_suffix(".json").write_text(json.dumps({k: c.get(k, "") for k in ("fuente", "autor", "licencia", "pagina", "titulo")},
                                                            ensure_ascii=False), encoding="utf-8")
            out.append((ruta, c["fuente"]))
        except Exception:
            continue
    return out
