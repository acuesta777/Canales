"""Bloqueo de agencias de fotos (Getty, AP, Shutterstock y otros bancos de pago). Lo usan todas las búsquedas de imágenes."""
import urllib.parse

# en cualquier parte de la URL (imagen o página de origen)
EN_URL = ("gettyimages", "shutterstock", "apimages", "alamy", "istockphoto", "dreamstime", "123rf",
          "depositphotos", "vectorstock", "freepik", "pngtree")
# dominios completos (y sus subdominios)
DOMINIOS = ("getty.edu.invalid", "apnews.com", "ap.org")
# créditos incrustados (EXIF/IPTC/XMP): delatan una foto de agencia republicada en otra web
EN_ARCHIVO = (b"getty images", b"gettyimages", b"shutterstock", b"associated press", b"ap photo", b"apimages")


def url_de_agencia(*urls) -> bool:
    for u in urls:
        u = (u or "").lower()
        if any(x in u for x in EN_URL):
            return True
        host = urllib.parse.urlparse(u).hostname or ""
        if any(host == d or host.endswith("." + d) for d in DOMINIOS):
            return True
    return False


def archivo_de_agencia(datos: bytes) -> bool:
    d = datos.lower()
    return any(x in d for x in EN_ARCHIVO)
