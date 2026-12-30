#!/usr/bin/env python3
"""
fotos_commons.py — Baja fotos LIBRES (CC / dominio público) del personaje desde Wikimedia Commons.
Sin agencias (Getty/AP/Shutterstock), gratis, sin Brave. Anota autor y licencia en licencias.txt.

Uso:
  python3 fotos_commons.py <carpeta> --categoria "Category:Miguel_Cabrera_(baseball)" --nombre "Miguel Cabrera" [--max 40] [--ver]
  --ver   solo lista lo que bajaría, no descarga.

Reglas: solo JPG >=1200x700 con licencia CC/PD; el título del archivo debe llevar el nombre del personaje
(descarta fotos de compañeros); sin recortes duplicados; se guardan a 1920 px de ancho como
<carpeta>/fotos_protagonista/wm_XX_<nombre>.jpg para que render_fotos_protagonista_v2.py las anime.
CC BY / CC BY-SA obligan a dar crédito: queda en licencias.txt y hay que ponerlo en la descripción del video.
"""
import argparse, json, pathlib, re, sys, time, unicodedata, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "pipeline-fotos/1.0 (uso editorial; fotos libres)"}


def api(**p):
    p["format"] = "json"
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=40))


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def candidatas(categoria, nombre):
    miembros = api(action="query", list="categorymembers", cmtitle=categoria, cmlimit=500, cmtype="file")["query"]["categorymembers"]
    titulos = [m["title"] for m in miembros if not re.search(r"crop", m["title"], re.I)]
    filas = []
    for i in range(0, len(titulos), 40):
        d = api(action="query", titles="|".join(titulos[i:i + 40]), prop="imageinfo", iiprop="size|extmetadata|mime|url")
        for p in d["query"]["pages"].values():
            ii = p["imageinfo"][0]
            em = ii["extmetadata"]
            lic = em.get("LicenseShortName", {}).get("value", "?")
            autor = re.sub(r"<[^>]+>", "", em.get("Artist", {}).get("value", "")).strip()[:60]
            filas.append(dict(titulo=p["title"], w=ii["width"], h=ii["height"], mime=ii["mime"], lic=lic, autor=autor, pagina=ii["descriptionurl"]))
    clave = norm(nombre)
    ok = [f for f in filas if f["mime"] == "image/jpeg" and f["w"] >= 1200 and f["h"] >= 700
          and re.match(r"(CC|Public|CC0)", f["lic"]) and clave in norm(f["titulo"])]
    return sorted(ok, key=lambda f: f["titulo"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--categoria", required=True)
    ap.add_argument("--nombre", required=True)
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--ver", action="store_true")
    a = ap.parse_args()
    c = pathlib.Path(a.carpeta).resolve()
    fotos = candidatas(a.categoria, a.nombre)[: a.max]
    print(f"{len(fotos)} fotos libres con '{a.nombre}' en el título")
    if a.ver:
        for f in fotos:
            print(f"  {f['titulo'][5:70]:65} {f['w']}x{f['h']} {f['lic']} | {f['autor']}")
        return
    destino = c / "fotos_protagonista"
    destino.mkdir(exist_ok=True)
    lic = c / "licencias.txt"
    previo = lic.read_text(encoding="utf-8") if lic.exists() else ""
    nuevas = []
    for n, f in enumerate(fotos, 1):
        slug = re.sub(r"[^a-z0-9]+", "_", norm(f["titulo"][5:].rsplit(".", 1)[0]))[:50].strip("_")
        ruta = destino / f"wm_{n:02d}_{slug}.jpg"
        if ruta.exists() or f["pagina"] in previo:
            continue
        url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(f["titulo"][5:]) + "?width=1920"
        try:
            datos = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            print(f"  ⚠ {f['titulo'][5:50]}: {str(e)[:60]}")
            continue
        ruta.write_bytes(datos)
        ruta.with_suffix(".json").write_text(json.dumps({"fuente": "wikimedia_commons", "licencia": f["lic"], "autor": f["autor"],
                                                        "pagina": f["pagina"], "titulo": f["titulo"][5:], "categoria": a.categoria}, ensure_ascii=False, indent=1), encoding="utf-8")
        nuevas.append(f"fotos_protagonista/{ruta.name} | wikimedia_commons | {f['lic']} | {f['autor']} | {f['pagina']}\n")
        print(f"  ✓ {ruta.name} ({len(datos) // 1024} KB) {f['lic']}")
        time.sleep(0.6)
    if nuevas:
        lic.write_text(previo + ("" if previo.endswith("\n") or not previo else "\n") + "".join(nuevas), encoding="utf-8")
    print(f"✓ {len(nuevas)} fotos nuevas en {destino} · créditos en {lic.name} (ponerlos en la descripción del video)")


if __name__ == "__main__":
    main()
