"""canales_web.py — Una ficha por canal: referentes con sus vistas, ángulo elegido, ángulos de reserva y títulos.
Se sirve en http://localhost:5097/canales (estilos_web.py). Datos en config/canales/<canal>.json.
La investigación (buscar referentes, proponer ángulos y títulos) la escribe Claude en ese mismo archivo."""
import json, pathlib, re, statistics, subprocess, time

from flask import abort, redirect, render_template_string, request

import clonar_estilo

RAIZ = pathlib.Path(__file__).resolve().parent
CARPETA = RAIZ / "config" / "canales"
ETIQUETAS = {"Probado": "casi igual a uno que ya funcionó (ojo con calcarlo)", "Variante": "tema que funciona, con un ángulo nuevo",
             "Fresco": "ángulo que nadie cubre: más riesgo"}


def partir(linea):
    """"Variante: Título" → ("Variante", "Título"); sin etiqueta → ("", título)."""
    marca, sep, resto = linea.partition(": ")
    return (marca, resto) if sep and marca in ETIQUETAS else ("", linea)


def canales():
    hallados = set()
    for f in (RAIZ / "_jsonytapi").glob("*.json"):
        try:
            if {"installed", "web"} & set(json.loads(f.read_text(encoding="utf-8"))):
                hallados.add(f.stem)
        except Exception:
            pass
    return sorted(hallados | {f.stem for f in CARPETA.glob("*.json")}, key=str.lower)


def leer(canal):
    f = CARPETA / f"{canal}.json"
    base = {"tema": "", "referentes": [], "angulo": "", "reserva": [], "titulos": [], "investigado": ""}
    return {**base, **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}


def guardar(canal, datos):
    CARPETA.mkdir(parents=True, exist_ok=True)
    (CARPETA / f"{canal}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def medir(url):
    """Vistas de los últimos 30 videos (solo datos, no descarga nada)."""
    r = subprocess.run(["/opt/homebrew/bin/yt-dlp", "--flat-playlist", "--playlist-end", "30", "--print", "%(channel,playlist_uploader)s\t%(view_count)s",
                        url.rstrip("/").removesuffix("/videos") + "/videos"], capture_output=True, text=True, timeout=120)
    filas = [l.split("\t") for l in r.stdout.splitlines() if "\t" in l]
    vistas = [int(v) for _n, v in filas if v.isdigit()]
    if not vistas:
        return None
    nombre = next((n for n, _v in filas if n != "NA"), url.rsplit("@", 1)[-1])
    return {"nombre": nombre, "url": url, "mediana": int(statistics.median(vistas)), "maximo": max(vistas), "videos": len(vistas),
            "fecha": time.strftime("%Y-%m-%d")}


def corto(n):
    n = int(n or 0)
    return f"{n / 1e6:.1f} M" if n >= 1e6 else f"{n / 1e3:.0f} K" if n >= 1e3 else str(n)


def registro():
    """Todos los canales con su código (1001, 1002…), estado y descripción. El código se da una vez y no cambia."""
    fichas = {c: leer(c) for c in canales()}
    siguiente = max([f.get("codigo", 1000) for f in fichas.values()] + [1000]) + 1
    for c, f in fichas.items():
        if not f.get("codigo"):
            f["codigo"], siguiente = siguiente, siguiente + 1
            guardar(c, f)
    return sorted(({"nombre": c, "codigo": f["codigo"], "estado": f.get("estado", "activo"), "descripcion": f.get("descripcion", ""), "nicho": f.get("nicho", "")}
                   for c, f in fichas.items()), key=lambda x: x["codigo"])


def codigo(canal):
    """Código del canal por nombre (sin importar mayúsculas); None si no existe."""
    return next((x["codigo"] for x in registro() if x["nombre"].lower() == (canal or "").strip().lower()), None)


def api():
    """Crear un canal o cambiar su estado y descripción (desde «Crear video»)."""
    if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")):
        abort(403)
    d = request.get_json(silent=True) or {}
    nombre = " ".join(str(d.get("nombre", "")).split())
    existente = next((c for c in canales() if c.lower() == nombre.lower()), None)
    if d.get("accion") == "crear":
        if not nombre or len(nombre) > 60 or nombre.startswith(".") or set(nombre) & set('/\\:"<>'):
            return {"error": "Escribe un nombre sin / \\ : \" < >"}
        if existente:
            return {"error": f"Ya existe el canal «{existente}» ({codigo(existente)})"}
        registro()                      # primero los que ya estaban, para que conserven los códigos más bajos
        guardar(nombre, leer(nombre))
        existente = nombre
    elif not existente:
        abort(404)
    ficha = leer(existente)
    if d.get("estado") in ("activo", "inactivo"):
        ficha["estado"] = d["estado"]
    if "descripcion" in d:
        ficha["descripcion"] = str(d["descripcion"]).strip()[:200]
    if "nicho" in d and re.fullmatch(r"[a-z-]{0,30}", str(d["nicho"])):
        ficha["nicho"] = str(d["nicho"])
    guardar(existente, ficha)
    return next(x for x in registro() if x["nombre"] == existente)


PAGINA = """<!doctype html><meta charset=utf-8><title>Canales</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:900px}a{color:#8fb7ff}input,select,button,textarea{font:inherit;color:#fff}
select,input,textarea{padding:10px;border-radius:8px;border:1px solid #333a55;background:#151a2c;box-sizing:border-box}textarea{width:100%}
button{background:#6d4cff;border:0;border-radius:8px;padding:10px 18px;cursor:pointer}.s{background:#25304f;padding:4px 10px;font-size:13px}
table{width:100%;border-collapse:collapse;margin:10px 0}td,th{border-bottom:1px solid #2a3354;padding:8px;text-align:left}
.a{background:#1d2b22;padding:10px;border-radius:8px}.e{border:2px solid #2fd39a;border-radius:12px;padding:12px}h3{margin:26px 0 8px}small{color:#9aa3bd}.t{display:flex;gap:8px;margin:6px 0}.t select{width:130px}.t input{flex:1}.Probado{color:#f0b429}.Variante{color:#4ecdc4}.Fresco{color:#2fd39a}b.Fresco{color:#7ee081}</style>
<p><a href="/">← Estilos</a></p><h1>Canales</h1>
{% if aviso %}<p class=a>{{aviso}}</p>{% endif %}
<p><select onchange="location='/canales?canal='+encodeURIComponent(this.value)">{% for c in lista %}<option {{'selected' if c==canal}}>{{c}}</option>{% endfor %}</select>
<small>{{ 'Investigado el '+d.investigado if d.investigado else 'Sin investigar: pide en el chat «investiga el canal '+canal+'»' }}</small></p>
<form method=post><input type=hidden name=canal value="{{canal}}">
<h3>De qué trata</h3><input name=tema style="width:100%" value="{{d.tema}}" placeholder="Ej.: riqueza de peloteros, en español">
<h3>Ángulo elegido</h3><div class=e><textarea name=angulo rows=4>{{d.angulo}}</textarea></div>
<h3>Ángulos de reserva <small>(uno por línea)</small></h3><textarea name=reserva rows=5>{{d.reserva|join('\\n')}}</textarea>
<h3>Títulos</h3>
<p><small>{% for e, q in etiquetas.items() %}<b class={{e}}>{{e}} · {{titulos|selectattr(0,'equalto',e)|list|length}}</b> {{q}}<br>{% endfor %}</small></p>
{% for marca, texto in titulos + [('',''),('',''),('','')] %}<div class=t><select name=marca class="{{marca}}" onchange="this.className=this.value"><option value="">—</option>
{% for e in etiquetas %}<option {{'selected' if e==marca}}>{{e}}</option>{% endfor %}</select><input name=titulo value="{{texto}}" placeholder="Título nuevo"></div>{% endfor %}
<p><button name=accion value=guardar>Guardar</button></p>
<h3>Canales de referencia ({{d.referentes|length}})</h3>
<table><tr><th>Canal</th><th>Vistas típicas</th><th>Su mejor video</th><th></th></tr>
{% for r in d.referentes %}<tr><td><a href="{{r.url}}" target=_blank>{{r.nombre}}</a></td><td>{{corto(r.mediana)}}</td><td>{{corto(r.maximo)}}</td>
<td><button class=s name=quitar value="{{r.url}}">Quitar</button></td></tr>{% endfor %}</table>
<input name=url size=50 placeholder="https://www.youtube.com/@canal"> <button name=accion value=anadir>Añadir referente</button></form>"""


def vista():
    lista = canales()
    if not lista:
        return "No hay canales configurados en _jsonytapi."
    canal = request.values.get("canal")
    canal = canal if canal in lista else lista[0]
    if request.method == "POST":
        if request.form.get("canal") not in lista:
            abort(400)
        datos, aviso = leer(canal), "Guardado"
        datos["tema"], datos["angulo"] = request.form.get("tema", "").strip(), request.form.get("angulo", "").strip()
        datos["reserva"] = [l.strip() for l in request.form.get("reserva", "").splitlines() if l.strip()]
        datos["titulos"] = [f"{m}: {x.strip()}" if m in ETIQUETAS else x.strip()
                            for m, x in zip(request.form.getlist("marca"), request.form.getlist("titulo")) if x.strip()]
        if quitar := request.form.get("quitar"):
            datos["referentes"] = [r for r in datos["referentes"] if r["url"] != quitar]
        elif request.form.get("accion") == "anadir":
            url = request.form.get("url", "").strip()
            ficha = medir(url) if clonar_estilo.CANAL.match(url) else None
            if ficha:
                datos["referentes"] = sorted([r for r in datos["referentes"] if r["url"] != url] + [ficha], key=lambda r: -r["mediana"])
                aviso = f"Añadido {ficha['nombre']}"
            else:
                aviso = "No pude leer ese canal: revisa la dirección (el resto quedó guardado)"
        guardar(canal, datos)
        return redirect(f"/canales?canal={canal}&aviso={aviso}")
    d = leer(canal)
    return render_template_string(PAGINA, lista=lista, canal=canal, d=d, corto=corto, etiquetas=ETIQUETAS, titulos=[partir(x) for x in d["titulos"]], aviso=request.args.get("aviso", ""))
