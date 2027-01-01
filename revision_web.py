"""Página de la revisión de planos, antes del render: http://localhost:5097/revision (la sirve estilos_web.py). Ver revision_planos.py."""
import json, re

from flask import abort, redirect, render_template_string, request, send_from_directory

import revision_planos as rp

CSS = """<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px auto;max-width:1100px;padding:0 16px}a{color:#8fb7ff}button{font:inherit;color:#fff;background:#25304f;border:0;border-radius:8px;padding:6px 12px;cursor:pointer}
small{color:#9aa3bd}.f{display:flex;gap:14px;background:#141a30;border-radius:12px;padding:12px;margin:10px 0;flex-wrap:wrap}.f img{width:300px;max-width:100%;border-radius:8px;display:block}.f div{flex:1;min-width:240px}.no{opacity:.4}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #2a3354;padding:8px;text-align:left;vertical-align:top}.r{background:#3a2a16;border-radius:12px;padding:12px;margin:12px 0}</style>"""

LISTA = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Revisión</title>""" + CSS + """
<p><a href="/cola">← Cola</a></p><h1>👁 Revisión de los videos</h1><p><small>Es el último paso de armar, antes del render: mira cada plano y cambia los que salieron mal. Nunca frena nada.</small></p>
{% if raiz %}<div class=r><b>🔧 Para arreglar de raíz</b> <small>(salen en 2 videos o más)</small>{% for t, o, n, v in raiz %}<br>{{tipos[t]}} en «{{o}}»: {{n}} veces, en {{v|length}} videos{% endfor %}</div>{% endif %}
<table><tr><th>Video</th><th>Fecha</th><th>Planos</th><th>Fallos</th><th>Tardó</th></tr>{% for r in todas %}<tr><td><a href="/revision/{{r.id}}">{{r.video}}</a></td><td>{{r.fecha}}</td><td>{{r.planos}}</td>
<td>{{cuenta(r)}}{% if r.sin_revisar %} <small>⚠ {{r.sin_revisar|length}} parte(s) sin revisar</small>{% endif %}</td><td>{{(r.tardo/60)|round(1)}} min</td></tr>
{% else %}<tr><td colspan=5>Todavía no hay ninguna.</td></tr>{% endfor %}</table>"""

UNA = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Revisión · {{r.video}}</title>""" + CSS + """
<p><a href="/revision">← Todas las revisiones</a></p><h1>{{r.video}}</h1>
<p><b>{{cuenta}}</b> en {{r.planos}} planos · {{r.fecha}} · tardó {{(r.tardo/60)|round(1)}} min</p>
{% for s in r.sin_revisar %}<p>⚠ Sin revisar: {{s}}</p>{% endfor %}
{% macro carta(f) %}<form method=post class="f{{' no' if f.descartado}}" id=f{{f.n}}><a href="/revision/{{r.id}}/{{f.foto}}" target=_blank><img loading=lazy src="/revision/{{r.id}}/{{f.foto}}"></a>
{% if f.foto2 %}<a href="/revision/{{r.id}}/{{f.foto2}}" target=_blank><img loading=lazy src="/revision/{{r.id}}/{{f.foto2}}"></a>{% endif %}
<div><b>{{mmss(f.ini)}}</b> · {{tipos[f.tipo]}}<br>{{f.que}}<br>{% if f.arreglo %}<b style="color:#4ade80">✅ Ya corregido: {{f.arreglo}}</b><br>{% elif r.antes_del_render and f.tipo != "repetido" %}<b style="color:#fbbf24">⚠ No lo pude corregir: cámbialo en el dashboard</b><br>{% endif %}<small>{{f.origen}}{% if f.texto %} · se oye: «{{f.texto}}»{% endif %}</small><br><br>
<button name=fallo value={{f.n}}>{{'↩ Sí era un fallo' if f.descartado else '✗ No es un fallo'}}</button></div></form>{% endmacro %}
{% for f in otros %}{{carta(f)}}{% endfor %}
{% if rep %}<details class=r{{' open' if not otros}}><summary><b>🔁 {{rep|length}} imágenes salen más de una vez</b> <small>(toca para verlas; las que más se repiten, primero)</small></summary>{% for f in rep %}{{carta(f)}}{% endfor %}</details>{% endif %}"""


def _leer(rid):
    f = rp.HISTORIAL / f"{rid}.json"
    if not re.fullmatch(r"[\w.\- ]+", rid) or not f.exists():
        abort(404)
    return f, json.loads(f.read_text(encoding="utf-8"))


def cuenta(r):
    vivos = [f["tipo"] == "repetido" for f in r["fallos"] if not f.get("descartado") or f.get("arreglo")]
    bien = sum(bool(f.get("arreglo")) for f in r["fallos"])
    fallos, rep = vivos.count(False) - bien, vivos.count(True)
    return " · ".join(([f"{bien} corregido{'s' * (bien != 1)}"] if bien else []) + ([f"{fallos} {'sin corregir' if r.get('antes_del_render') else 'fallo' + 's' * (fallos != 1)}"] if fallos else []) + ([f"{rep} imágenes repetidas"] if rep else [])) or ("sin fallos, pero quedó algo sin revisar" if r["sin_revisar"] else "✅ Todo bien")


def lista():
    todas = rp.revisiones()
    return render_template_string(LISTA, cuenta=cuenta, todas=todas, raiz=rp.de_raiz(todas), tipos=rp.TIPOS)


def una(rid):
    f, r = _leer(rid)
    if request.method == "POST":
        n = request.form.get("fallo", type=int)
        if n is None or not 0 <= n < len(r["fallos"]):
            abort(400)
        if not r["fallos"][n].pop("descartado", False):
            r["fallos"][n]["descartado"] = True
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        return redirect(f"/revision/{rid}#f{n}")
    for n, x in enumerate(r["fallos"]):
        x["n"] = n
    rep = sorted((x for x in r["fallos"] if x["tipo"] == "repetido"), key=lambda x: -x["que"].count(":"))
    return render_template_string(UNA, r=r, cuenta=cuenta(r), rep=rep, otros=sorted((x for x in r["fallos"] if x["tipo"] != "repetido"), key=lambda x: bool(x.get("arreglo"))), tipos=rp.TIPOS, mmss=rp.mmss)


def imagen(rid, nombre):
    _, r = _leer(rid)
    return send_from_directory(rp.RAIZ / r["carpeta"] / "05-montaje" / "revision" / rid.rsplit("__", 1)[1], nombre)


def de_video(rel):
    """Para la página de la cola: {id, cuenta} de la última revisión de ese video, o None."""
    r = next((x for x in rp.revisiones() if x["carpeta"] == rel), None)
    return dict(id=r["id"], cuenta=cuenta(r)) if r else None
