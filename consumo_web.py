"""Consumo: http://localhost:5097/consumo — solo lo que se puede medir en este Mac (la sirve estilos_web.py)."""
import datetime as dt, json, os, pathlib

from flask import render_template_string, request

RAIZ = pathlib.Path(__file__).resolve().parent
SESIONES = pathlib.Path.home() / ".claude" / "projects"
CACHE = RAIZ / "config" / "consumo_cache.json"
RANGOS = {"hoy": ("Hoy", 0), "semana": ("7 días", 6), "mes": ("30 días", 29), "todo": ("Todo", None)}


def mensajes():
    """Tokens de Claude por mensaje, leídos de las sesiones guardadas. Solo relee los archivos que cambiaron."""
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    nuevo, todos = {}, {}
    for f in SESIONES.rglob("*.jsonl"):
        st, clave = f.stat(), str(f)
        marca = [st.st_size, int(st.st_mtime)]
        if cache.get(clave, {}).get("marca") != marca:
            filas = {}
            with open(f, encoding="utf-8", errors="ignore") as fh:
                for linea in fh:
                    if '"usage"' not in linea:
                        continue
                    try:
                        d = json.loads(linea)
                        m = d["message"]
                        u, modelo = m["usage"], m["model"]
                        dia = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone().date().isoformat()
                    except (ValueError, KeyError, TypeError):
                        continue
                    if modelo.startswith("claude"):
                        filas[m.get("id") or d.get("uuid")] = [dia, modelo, u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0),
                                                               u.get("output_tokens", 0), u.get("cache_read_input_tokens", 0)]
            cache[clave] = {"marca": marca, "filas": filas}
        nuevo[clave] = cache[clave]
        todos.update(cache[clave]["filas"])      # el mismo mensaje copiado en otra sesión cuenta una vez
    CACHE.parent.mkdir(exist_ok=True)
    tmp = CACHE.with_suffix(".tmp")
    tmp.write_text(json.dumps(nuevo), encoding="utf-8")
    os.replace(tmp, CACHE)
    return todos.values()


def guiones(desde):
    """Videos con voz hecha y sus caracteres (por la fecha del mp3)."""
    filas = []
    for txt in RAIZ.glob("*/*/*.txt"):
        mp3 = txt.parent / f"{txt.parent.name}.mp3"
        if txt.stem == txt.parent.name and mp3.exists():
            dia = dt.date.fromtimestamp(mp3.stat().st_mtime)
            if not desde or dia >= desde:
                filas.append((dia, f"{txt.parent.parent.name}/{txt.parent.name}", len(txt.read_text(encoding="utf-8", errors="ignore"))))
    return sorted(filas, reverse=True)


PAGINA = """<!doctype html><meta charset=utf-8><title>Consumo</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:900px}a{color:#cfd4e6;text-decoration:none;padding:6px 14px;border-radius:8px;border:1px solid #2a3354}a.on{background:#2a2160;border-color:#6d4cff}
.c{background:#151b31;border-radius:12px;padding:18px;margin-top:18px}b.n{font-size:30px}table{width:100%;border-collapse:collapse;margin-top:10px}td,th{border-bottom:1px solid #2a3354;padding:7px;text-align:right}td:first-child,th:first-child{text-align:left}small{color:#9aa3bd}</style>
<h1>Consumo</h1>{% for k, v in rangos.items() %}<a class="{{'on' if k==rango}}" href="?rango={{k}}">{{v[0]}}</a> {% endfor %}
<div class=c><h3>Claude</h3><b class=n>{{ n(total) }}</b> tokens<br><small>Todas tus sesiones de Claude Code en este Mac, no solo los videos. Va con tu plan: no es un cobro por token.</small>
<table><tr><th>Modelo</th><th>Entrada</th><th>Salida</th><th>Releído de caché</th></tr>{% for m, v in claude %}<tr><td>{{m}}</td><td>{{n(v[0])}}</td><td>{{n(v[1])}}</td><td>{{n(v[2])}}</td></tr>{% else %}<tr><td colspan=4>Sin datos</td></tr>{% endfor %}</table></div>
<div class=c><h3>Voz (estimado)</h3><b class=n>{{ n(chars) }}</b> caracteres en {{videos|length}} video(s)<br><small>Calculado con el guion de cada video que ya tiene audio. No cuenta las veces que se repitió la voz.</small>
<table><tr><th>Video</th><th>Fecha</th><th>Caracteres</th></tr>{% for d, v, c in videos %}<tr><td>{{v}}</td><td>{{d.strftime('%d-%m')}}</td><td>{{n(c)}}</td></tr>{% endfor %}</table></div>
<div class=c><small>Todavía no se miden: créditos de ai33 y Muapi, búsquedas de Brave, vidIQ y Nexlev.</small></div>"""


def vista():
    rango = request.args.get("rango") if request.args.get("rango") in RANGOS else "mes"
    atras = RANGOS[rango][1]
    desde = None if atras is None else dt.date.today() - dt.timedelta(days=atras)
    claude = {}
    for dia, modelo, entra, sale, cache in mensajes():
        if not desde or dia >= desde.isoformat():
            v = claude.setdefault(modelo, [0, 0, 0])
            v[0] += entra; v[1] += sale; v[2] += cache
    videos = guiones(desde)
    return render_template_string(PAGINA, rangos=RANGOS, rango=rango, claude=sorted(claude.items(), key=lambda x: -x[1][1]), videos=videos,
                                  total=sum(v[0] + v[1] for v in claude.values()), chars=sum(c for _d, _v, c in videos), n=lambda x: f"{x:,}".replace(",", "."))
