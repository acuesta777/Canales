"""Barras de colores de lo ya usado en cada canal (solo el historial actual). Se sirve en http://localhost:5097/historial (estilos_web.py). Solo lee."""
import collections, hashlib, html, json, pathlib, re, subprocess

import animaciones, historial

RAIZ = pathlib.Path(__file__).resolve().parent
def color(valor):
    """El mismo valor, siempre el mismo color."""
    n = int(hashlib.md5(str(valor).lower().encode()).hexdigest()[:8], 16)
    return f"hsl({n * 137 % 360},62%,{42 + n % 3 * 7}%)"


def barra(trozos):
    """trozos: [(texto, valor_para_color, peso, detalle)]"""
    out = []
    for texto, valor, peso, detalle in trozos:
        estilo = f"flex:{peso};background:{color(valor) if valor else '#262c44'}"
        out.append(f'<i style="{estilo}" title="{html.escape(detalle)}">{html.escape(texto)}</i>')
    return f'<div class=b>{"".join(out)}</div>'


def base(nombre):
    """miguel_cabrera_v3 / miguel_cabrera_arco8 → miguel_cabrera"""
    return re.sub(r"(_v\d+|_arco\d+|_integrado|_c\d{4}\w*)+$", "", re.sub(r"\W+", "_", nombre.lower()).strip("_"))


def meta_de(carpeta):
    m = RAIZ / carpeta / "metadata.json"
    return json.loads(m.read_text(encoding="utf-8")) if carpeta and m.exists() else {}


def carpeta_de(v, estructuras, usadas):
    """Carpeta de un video ya registrado: mismo personaje y, si se sabe, mismo arco y versión."""
    yo, version = base(v.get("personaje", "")), int(v.get("version") or 1)
    cand = [e["video"] for e in estructuras if base(e["video"].split("/")[-1]) == yo and e["video"] not in usadas]
    cand = [c for c in cand if str(meta_de(c).get("arco") or v.get("arco")) == str(v.get("arco"))]
    exacta = [c for c in cand if (version > 1 and c.endswith(f"_v{version}")) or (version == 1 and not re.search(r"_v\d+$", c))]
    return (exacta or cand or [""])[-1]


def videos():
    """[video] del historial actual (y lo aprobado sin renderizar), en orden de fecha."""
    actual = historial.cargar()
    estructuras = actual.get("estructuras", [])
    out, con_carpeta = [], set()
    for v in actual.get("videos", []):
        carpeta = carpeta_de(v, estructuras, con_carpeta)
        con_carpeta.add(carpeta)
        out.append({**v, "carpeta": carpeta, "origen": ""})
    for e in estructuras:
        if e["video"] not in con_carpeta:
            meta = RAIZ / e["video"] / "metadata.json"
            m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
            out.append({**m, **e, "canal": m.get("nicho") or e.get("nicho") or e["canal"], "canal_yt": m.get("canal_yt") or e["canal"],
                        "personaje": base(e["video"].split("/")[-1]).replace("_", " ").title(), "carpeta": e["video"], "origen": "sin renderizar",
                        "hook_tipo": m.get("hook"), "arco": m.get("arco")})
    for v in out:
        est = next((e for e in estructuras if e["video"] == v["carpeta"]), None)
        v["bloques"] = est["bloques"] if est else []
        v["duracion_s"] = v.get("duracion_s") or (est or {}).get("duracion_s")
    return sorted(out, key=lambda v: str(v.get("fecha", "")))


def duracion(v):
    """Segundos de audio: lo guardado en el historial; si aún no está, del mp3 de la carpeta."""
    if v.get("duracion_s"):
        return v["duracion_s"]
    c = RAIZ / v["carpeta"] if v["carpeta"] else None
    mp3 = c / f"{c.name}.mp3" if c else None
    if mp3 and mp3.exists():
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)], capture_output=True, text=True)
        if r.returncode == 0:
            return round(float(r.stdout))
    return 0


def reloj(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def pagina(elegido=""):
    canales = collections.defaultdict(list)
    for v in videos():
        canales[(v.get("canal_yt") or v.get("canal") or "sin canal").strip().lower()].append(v)
    orden = sorted(canales, key=lambda c: str(canales[c][-1].get("fecha", "")), reverse=True)
    elegido = elegido.strip().lower()
    if elegido and elegido not in canales:      # canal pedido sin videos: decirlo, no mostrar otro
        canales[elegido] = []
        orden.append(elegido)
    elegido = elegido or (orden[0] if orden else "")
    cuerpo = []
    if elegido:
        lista = canales[elegido]
        opciones = "".join(f'<option value="{html.escape(c)}"{" selected" if c == elegido else ""}>{html.escape(c.title())}</option>' for c in orden)
        cuerpo.append(f'<form>Canal: <select name=canal onchange="this.form.submit()">{opciones}</select></form><section><h2>Estructura de cada video <small>en orden: el nuevo queda abajo</small></h2>')
        durs = [duracion(v) for v in lista]
        if not lista:
            cuerpo.append("<p class=n>Todavía no hay videos de este canal: cualquier estructura es nueva.</p>")
        for n, v in enumerate(lista):
            d = durs[n]
            # misma regla que historial.py: menos de 3 % de diferencia = demasiado parecidos
            cerca = [f"{lista[i].get('personaje')} ({reloj(x)})" for i, x in enumerate(durs) if i != n and x and d and abs(x - d) <= 0.03 * d]
            tiempo = f"<span>⏱ {reloj(d)}</span>" if d else "<span>⏱ sin audio</span>"
            if cerca:
                tiempo += f'<span style="background:#8a2432">⚠ casi igual a {html.escape(", ".join(cerca))}</span>'
            nota = f" <small>({v['origen']})</small>" if v["origen"] else ""
            arco = str(v.get("arco") or "")
            chip = f'<span style="background:{color("arco" + arco)}">Arco {html.escape(arco)} · {animaciones.ARCOS.get(arco, "")}</span>' if arco else "<span>sin arco</span>"
            cuerpo.append(f"<h4>{html.escape(str(v.get('personaje')))} {chip}{tiempo} <small>{v.get('fecha', '')}</small>{nota}</h4>")
            largo = 100 * d / max(durs) if d else 100     # el más largo del canal ocupa todo el ancho
            cuerpo.append(f'<div style="width:{largo:.1f}%">' + barra([(b["titulo"], b["tipo"], max(b["chars"], 1), f"{b['titulo']} · {b['chars']} letras") for b in v["bloques"]]) + "</div>" if v["bloques"]
                          else "<p class=n>Sin estructura guardada.</p>")
        cuerpo.append("</section>")
    return ("""<!doctype html><meta charset=utf-8><title>Historial por canal</title><style>
body{background:#0b0e1a;color:#e8eaf2;font:14px system-ui;margin:24px}a{color:#8fb7ff}section{border:1px solid #2a3354;border-radius:10px;padding:16px;margin:16px 0}
h2{margin:0 0 12px}select{font:inherit;padding:6px 10px;border-radius:8px;background:#151a2c;color:#e8eaf2;border:1px solid #2a3354}h3{margin:20px 0 4px;color:#8a93ad}h4{margin:14px 0 6px}h4 span{font-size:12px;font-weight:500;padding:2px 10px;border-radius:20px;margin:0 6px;background:#262c44}small,.n{color:#8a93ad;font-weight:400;font-size:12px}
.f{display:flex;align-items:center;gap:10px;margin:4px 0}.f>b{width:120px;flex:none;font-weight:500}.b{display:flex;flex:1;gap:2px;height:28px;border-radius:6px;overflow:hidden;min-width:0}
.b i{font-style:normal;min-width:6px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:12px;line-height:28px;text-align:center;color:#fff}</style>
<p><a href="/">← Estilos</a> · <a href="/animaciones">Animaciones por arco</a></p><h1>Lo que ya se usó, por canal</h1>
<p class=n>Mismo color = el mismo bloque; el ancho = cuánto del guion ocupa; el largo de la barra = duración del video. ⚠ = duración con menos de 3 % de diferencia. Pasa el mouse por un color para ver el detalle.</p>""" + ("".join(cuerpo) or "<p>Todavía no hay videos.</p>"))
