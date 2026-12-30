#!/usr/bin/env python3
"""
buscador_miniaturas.py — Miniaturas que están rindiendo en un tema (gratis, yt-dlp). GENÉRICO.

  python3 buscador_miniaturas.py --buscar "es:fortuna de famosos" "en:celebrity net worth story" [--meses 3] [--top 24]
                                 [--candidatos 40] [--salida CARPETA]

Cada --buscar es idioma:consulta (la traducción la pone quien lo corre). Por video: vistas, fecha y cuántas veces
supera la MEDIANA de su canal. Sale salida/index.html. Las miniaturas son de otros: solo para inspirarse, no copiar.
"""
import argparse, concurrent.futures as cf, datetime as dt, html, json, pathlib, statistics, subprocess, urllib.parse, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent
YT = "/opt/homebrew/bin/yt-dlp"


def yt_json(*args, timeout=180):
    r = subprocess.run([YT, "--no-warnings", "-J", *args], capture_output=True, text=True, timeout=timeout)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}


def buscar(consulta, n):
    # búsqueda de YouTube ya filtrada a "este año" (sp): sin esto salen videos viejos y casi nada reciente
    url = "https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": consulta, "sp": "EgIIBQ=="})
    d = yt_json("--flat-playlist", "--playlist-end", str(n), url)
    return [e for e in d.get("entries", []) if e and (e.get("duration") or 0) > 90 and e.get("view_count")]   # sin shorts


def detalle(v):
    try:
        d = yt_json(f"https://youtu.be/{v['id']}", "--skip-download")
        v["fecha"], v["canal"], v["canal_id"] = d.get("upload_date"), d.get("channel"), d.get("channel_id")
    except Exception:
        pass
    return v


def mediana_canal(cid):
    try:
        d = yt_json("--flat-playlist", "--playlist-end", "30", f"https://www.youtube.com/channel/{cid}/videos")
        v = [e["view_count"] for e in d.get("entries", []) if e and e.get("view_count")]
        return statistics.median(v) if len(v) >= 5 else None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--buscar", nargs="+", required=True, help='idioma:consulta')
    ap.add_argument("--meses", type=float, default=3)
    ap.add_argument("--candidatos", type=int, default=40, help="resultados por consulta")
    ap.add_argument("--top", type=int, default=24)
    ap.add_argument("--salida", default=str(RAIZ / "miniaturas_ideas"))
    a = ap.parse_args()
    out = pathlib.Path(a.salida); (out / "img").mkdir(parents=True, exist_ok=True)
    corte = (dt.date.today() - dt.timedelta(days=int(a.meses * 30.4))).strftime("%Y%m%d")

    cand = {}
    for q in a.buscar:
        idioma, _, texto = q.partition(":")
        res = buscar(texto, a.candidatos)
        print(f"[{idioma}] {texto}: {len(res)} videos")
        for v in res:
            cand.setdefault(v["id"], {"id": v["id"], "titulo": v.get("title"), "vistas": v["view_count"], "idioma": idioma})
    # la fecha exige abrir cada video: solo los de más vistas
    lista = sorted(cand.values(), key=lambda v: -v["vistas"])[: a.top * 4]
    with cf.ThreadPoolExecutor(6) as ex:
        lista = list(ex.map(detalle, lista))
    lista = [v for v in lista if (v.get("fecha") or "") >= corte]
    print(f"{len(lista)} de los últimos {a.meses} meses")
    canales = {v["canal_id"] for v in lista if v.get("canal_id")}
    with cf.ThreadPoolExecutor(6) as ex:
        med = dict(zip(canales, ex.map(mediana_canal, canales)))
    for v in lista:
        m = med.get(v.get("canal_id"))
        v["x_media"] = round(v["vistas"] / m, 1) if m else None
    lista.sort(key=lambda v: (-(v["x_media"] or 0), -v["vistas"]))
    lista = lista[: a.top]

    tarjetas = []
    for v in lista:
        img = out / "img" / f"{v['id']}.jpg"
        for calidad in ("maxresdefault", "hqdefault"):
            try:
                urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{v['id']}/{calidad}.jpg", img)
                break
            except Exception:
                pass
        x = f"<b>{v['x_media']}x su media</b>" if v["x_media"] else ""
        f = v["fecha"]
        tarjetas.append(f'<a href="https://youtu.be/{v["id"]}" target="_blank"><img src="img/{v["id"]}.jpg">'
                        f'<p>{html.escape(v["titulo"] or "")}</p><small>{v["idioma"]} · {html.escape(v.get("canal") or "")} · '
                        f'{v["vistas"]:,} vistas · {f[6:]}/{f[4:6]}/{f[:4]} {x}</small></a>')
    (out / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Miniaturas que rinden</title><style>body{font:14px sans-serif;background:#111;color:#eee;"
        "display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;padding:14px}a{color:inherit;text-decoration:none}"
        "img{width:100%;border-radius:8px}p{margin:6px 0}b{color:#ff6b6b}</style>" + "".join(tarjetas), encoding="utf-8")
    json.dump(lista, open(out / "resultados.json", "w"), ensure_ascii=False, indent=1)
    print(f"listo: {len(lista)} → {out / 'index.html'}")
    for v in lista[:6]:
        print(f"  {v['x_media']}x · {v['vistas']:,} · [{v['idioma']}] {v['titulo'][:60]}")


if __name__ == "__main__":
    main()
