"""Estilos clonados (config/estilos/*.json) y cuáles usa cada video (máximo 2): 05-montaje/estilos_elegidos.json."""
import json, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent
CARPETA = RAIZ / "config" / "estilos"


def todos():
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(CARPETA.glob("*.json"))]


def elegir(video, slugs):
    validos = [s for s in slugs if (CARPETA / f"{s}.json").name in {f.name for f in CARPETA.glob("*.json")}][:2]
    destino = pathlib.Path(video) / "05-montaje" / "estilos_elegidos.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(validos), encoding="utf-8")
    return validos


def de_video(video):
    """Las fichas elegidas para el video (lista vacía si no eligió ninguna)."""
    f = pathlib.Path(video) / "05-montaje" / "estilos_elegidos.json"
    if not f.exists():
        return []
    fichas = {x["slug"]: x for x in todos()}
    return [fichas[s] for s in json.loads(f.read_text(encoding="utf-8")) if s in fichas]


def juntar(video, clave):
    """Unión sin repetir de una lista (planos, temas_mapa) entre los estilos elegidos."""
    return list(dict.fromkeys(x for e in de_video(video) for x in e.get(clave, [])))


def mezcla(video):
    """Mezcla de relleno según lo que muestran los canales: video -> clips de YT y collage; fotos -> grandes y con diseño."""
    fichas = de_video(video)
    if not fichas:
        return {}
    media = lambda k: sum(float(e.get("visual", {}).get(k, 0)) for e in fichas) / len(fichas)
    clips, fotos = media("video_archivo"), media("foto_real") + media("documento") + media("imagen_ia")
    if not clips + fotos:
        return {}
    c = round(100 * clips / (clips + fotos))
    c = min(max(c, 20), 70)           # siempre queda algo de cada cosa
    return {"yt": round(c / 2), "collage": c - round(c / 2), "grande": round((100 - c) / 2), "chica": 100 - c - round((100 - c) / 2)}
