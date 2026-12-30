"""Estilos de títulos: http://localhost:5097/estilos-titulos — guardas canales y en «Crear video» eliges de cuál copiar el estilo."""
import json
import pathlib
import re

from flask import jsonify, redirect, render_template_string, request

import pasos_web

ARCHIVO = pathlib.Path(__file__).resolve().parent / "config" / "estilos_titulos.json"


def lista():
    return json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else []


def guardar(datos):
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def anadir(url):
    titulos = [l.split(" vistas | ", 1) for l in pasos_web.titulos_canal(url).splitlines() if " vistas | " in l]
    url = re.sub(r"/(videos|shorts|streams|featured)$", "", url.strip().split("?")[0].rstrip("/"))
    mejores = sorted(titulos, key=lambda t: int(t[0]) if t[0].isdigit() else 0, reverse=True)[:4]
    nuevo = {"url": url, "nombre": url.rsplit("/", 1)[-1], "ejemplos": [t for _, t in mejores]}
    guardar([nuevo] + [c for c in lista() if c["url"] != url])


PAGINA = """<!doctype html><meta charset=utf-8><title>Estilos de títulos</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;max-width:760px;margin:24px auto;padding:0 16px}.caja{background:#121728;border:1px solid #232b47;border-radius:14px;padding:18px;margin-top:18px}
input{width:100%;box-sizing:border-box;background:#151b31;color:#e8eaf2;border:1px solid #2a3354;border-radius:8px;padding:9px;font:inherit}button{background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:9px 14px;margin-top:8px;cursor:pointer}li{margin:4px 0}</style>
<h1>Estilos de títulos</h1>
<div class=caja><form method=post>Canal de YouTube<input name=url placeholder="https://www.youtube.com/@nombre" required><button>➕ Guardar canal</button></form>{% if error %}<p>⛔ {{error}}</p>{% endif %}</div>
{% for c in canales %}<div class=caja><b>{{c.nombre}}</b><br><small>Sus títulos con más vistas:</small><ul>{% for t in c.ejemplos %}<li>{{t}}</li>{% endfor %}</ul>
<form method=post><input type=hidden name=borrar value="{{c.url}}"><button>🗑 Quitar</button></form></div>{% else %}<p>Todavía no hay canales guardados.</p>{% endfor %}"""


def vista():
    error = ""
    if request.method == "POST":
        try:
            if request.form.get("borrar"):
                guardar([c for c in lista() if c["url"] != request.form["borrar"]])
            else:
                anadir(request.form["url"])
            return redirect("/estilos-titulos")
        except Exception as e:
            error = str(e)[:200]
    return render_template_string(PAGINA, canales=lista(), error=error)


def datos():
    return jsonify(lista())
