"""Galería de estilos clonados: http://localhost:5097/  (opcional ?video=nicho/carpeta)."""
import pathlib, re, subprocess, sys, time, urllib.error, urllib.request
from urllib.parse import quote, urlsplit

from flask import Flask, Response, abort, redirect, render_template_string, request, send_from_directory, jsonify

import revision_web, revisor_espectador, validar_arco_web, angulo_web, animaciones, clonar_estilo, estilos, historial_visual, parametros_guion, canales_web, cola_web, panel_web, consumo_web, crear_web, voz_web, proyectos_web, referencias_web, motor_web, pasos_web, seguimiento_web, grupos_web, ideas_web, mis_canales_web, miniaturas_ref

RAIZ = pathlib.Path(__file__).resolve().parent
LOG = RAIZ / "logs" / "clonar_estilo.log"
app = Flask(__name__)
proceso = None


def videos():
    hallados = [p.parent for p in RAIZ.glob("*/*/metadata.json") if not p.parent.parent.name.startswith((".", "_"))]
    return [f"{p.parent.name}/{p.name}" for p in sorted(hallados, key=lambda p: -p.stat().st_mtime)]


@app.before_request
def solo_local():       # que ninguna otra página web pueda disparar descargas ni cambiar la elección
    if request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
        abort(403)
    origen = request.headers.get("Origin")
    if request.method == "POST" and origen and origen != request.host_url.rstrip("/"):
        abort(403)


PAGINA = """<!doctype html><meta charset=utf-8><title>Estilos clonados</title>
{% if corriendo %}<meta http-equiv=refresh content=20>{% endif %}
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:28px}input,select,button{font:inherit;padding:10px;border-radius:8px;border:1px solid #333a55;background:#151a2c;color:#fff}
button{background:#6d4cff;border:0;cursor:pointer}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;margin:18px 0}
.c{border:2px solid #25304f;border-radius:14px;overflow:hidden;background:#121728;display:block;cursor:pointer}.c:has(input:checked){border-color:#2fd39a}
.c img{width:100%;aspect-ratio:16/9;object-fit:cover}.c div{padding:12px}small{color:#9aa3bd;display:block;margin-top:6px}a{color:#8fb7ff}.a{background:#1d2b22;padding:10px;border-radius:8px}</style>
<h1>Estilos clonados</h1>
<p><a href="/guion">✍ Antes de escribir</a> · <a href="/validar-arco">🔎 Validar arco</a> · <a href="/canales">📺 Canales</a> · <a href="/cola">🌙 Cola</a> · <a href="/revision">👁 Revisión</a> · <a href="/seguimiento">👁 Seguimiento</a> · <a href="/grupos">🗂 Grupos</a> · <a href="/animaciones">⚙ Animaciones por arco</a> · <a href="/historial">📊 Historial por canal</a></p>
<form method=post action=/clonar><input name=url size=60 placeholder="https://www.youtube.com/@canal" required> <button {{'disabled' if corriendo}}>Clonar canal</button></form>
{% if corriendo or log %}<pre class=a>{{ 'Clonando… (unos minutos)\n' if corriendo }}{{log}}</pre>{% endif %}
{% if aviso %}<p class=a>{{aviso}}</p>{% endif %}
<form method=post action=/usar><p>Video: <select name=video onchange="location='/?video='+encodeURIComponent(this.value)">
{% for v in videos %}<option {{'selected' if v==video}}>{{v}}</option>{% endfor %}</select>
<button>Usar en este video (máximo 2)</button></p><div class=g>
{% for e in fichas %}<label class=c><img src="/img/{{e.slug}}.jpg"><div><input type=checkbox name=estilo value="{{e.slug}}" {{'checked' if e.slug in elegidos}}> <b>{{e.canal}}</b>
<small>{{e.resumen}}</small><small>Video {{e.visual.video_archivo}}% · fotos {{e.visual.foto_real}}% · animación {{e.visual.animacion}}% · B/N {{e.ritmo.pct_blanco_y_negro}}%</small>
<small>{{e.color}}</small><small><a href="{{e.url}}" target=_blank>{{e.url}}</a></small><button form=borrar name=slug value="{{e.slug}}" style="background:#4a2030;margin-top:10px" onclick="return confirm('¿Borrar el estilo {{e.slug}}?')">Borrar estilo</button></div></label>{% endfor %}</div></form><form id=borrar method=post action=/borrar></form>
<script>document.querySelectorAll('[name=estilo]').forEach(c=>c.onchange=()=>{if(document.querySelectorAll('[name=estilo]:checked').length>2){c.checked=false;alert('Máximo 2 estilos')}})</script>"""


@app.get("/")
def inicio():
    lista = videos()
    video = request.args.get("video") if request.args.get("video") in lista else (lista[0] if lista else "")
    corriendo = proceso is not None and proceso.poll() is None
    log = "\n".join(LOG.read_text(encoding="utf-8").splitlines()[-6:]) if LOG.exists() else ""
    return render_template_string(PAGINA, fichas=estilos.todos(), videos=lista, video=video, corriendo=corriendo, log=log,
                                  elegidos=[e["slug"] for e in estilos.de_video(RAIZ / video)] if video else [], aviso=request.args.get("aviso", ""))


@app.post("/clonar")
def clonar():
    global proceso
    url = request.form.get("url", "").strip()
    if not clonar_estilo.CANAL.match(url):
        return redirect("/?aviso=Esa dirección no es de un canal de YouTube")
    if proceso is None or proceso.poll() is not None:
        LOG.parent.mkdir(exist_ok=True)
        proceso = subprocess.Popen([sys.executable, "-u", str(RAIZ / "clonar_estilo.py"), url], stdout=LOG.open("w"), stderr=subprocess.STDOUT, cwd=RAIZ)
    return redirect("/")


@app.post("/usar")
def usar():
    video = request.form.get("video", "")
    if video not in videos():
        abort(400)
    n = estilos.elegir(RAIZ / video, request.form.getlist("estilo"))
    return redirect(f"/?video={video}&aviso=Guardado para {video}: {', '.join(n) or 'sin estilo clonado'}")


@app.post("/borrar")
def borrar():
    slug = request.form.get("slug", "")
    if slug not in [e["slug"] for e in estilos.todos()]:
        abort(400)
    papelera = estilos.CARPETA / "borrados"     # no se destruye: se aparta y se puede recuperar
    papelera.mkdir(exist_ok=True)
    for f in (estilos.CARPETA / f"{slug}.json", estilos.CARPETA / f"{slug}.jpg"):
        if f.exists():
            f.replace(papelera / f.name)
    return redirect(f"/?aviso=Estilo borrado: {slug} (quedó en config/estilos/borrados)")


TABLA = """<!doctype html><meta charset=utf-8><title>Animaciones por arco</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:14px system-ui;margin:24px}a{color:#8fb7ff}table{border-collapse:collapse}td,th{border:1px solid #2a3354;padding:6px 10px;text-align:center}
thead th{position:sticky;top:0;background:#151a2c;cursor:pointer}td:first-child{text-align:left}tr:hover{background:#151a2c}input{width:18px;height:18px}
button{font:inherit;background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:10px 18px;cursor:pointer;margin:12px 0}.n{color:#8a93ad;font-size:12px}</style>
<p><a href="/">← Estilos</a></p><h1>Animaciones por arco</h1><p>Marcada = ese arco puede usarla. Clic en el título de una columna: marca o desmarca toda.</p>
{% if aviso %}<p>✅ {{aviso}}</p>{% endif %}<form method=post><button>Guardar</button><table><thead><tr><th>Animación</th>
{% for a, n in arcos.items() %}<th data-a="{{a}}">Arco {{a}}<br>{{n}}{% if a not in conectados %}<br><span class=n>sin conectar</span>{% endif %}</th>{% endfor %}</tr></thead>
{% for i, n in filas.items() %}<tr><td>{{n}} <span class=n>{{i}}</span></td>{% for a in arcos %}<td><input type=checkbox name="a{{a}}" value="{{i}}" {{'checked' if i not in off[a]}}></td>{% endfor %}</tr>{% endfor %}{% for i, n in fuera.items() %}<tr style="opacity:.55"><td><s>{{n}}</s> <span class=n>{{i}} · descartada</span></td>{% for a in arcos %}<td><input type=checkbox disabled></td>{% endfor %}</tr>{% endfor %}
</table><button>Guardar</button></form>
<script>document.querySelectorAll('th[data-a]').forEach(h=>h.onclick=()=>{const c=[...document.querySelectorAll(`[name=a${h.dataset.a}]`)],v=!c.every(x=>x.checked);c.forEach(x=>x.checked=v)})</script>"""


@app.route("/animaciones", methods=["GET", "POST"])
def tabla():
    if request.method == "POST":
        animaciones.guardar({a: set(request.form.getlist(f"a{a}")) for a in animaciones.ARCOS})
        return redirect("/animaciones?aviso=Guardado")
    return render_template_string(TABLA, arcos=animaciones.ARCOS, conectados=animaciones.CONECTADOS, filas=animaciones.nombres(), fuera=animaciones.descartadas(),
                                  off={a: animaciones.apagadas(a) for a in animaciones.ARCOS}, aviso=request.args.get("aviso", ""))


app.add_url_rule("/validar-arco", "validar_arco", view_func=validar_arco_web.vista)
app.add_url_rule("/validar-arco/lista", "validar_arco_lista", view_func=validar_arco_web.lista)
app.add_url_rule("/validar-arco/datos", "validar_arco_datos", view_func=validar_arco_web.datos)
app.add_url_rule("/validar-arco/analizar", "validar_arco_analizar", view_func=validar_arco_web.analizar, methods=["POST"])
app.add_url_rule("/validar-arco/aplicar", "validar_arco_aplicar", view_func=validar_arco_web.aplicar, methods=["POST"])
app.add_url_rule("/validar-arco/redactar", "validar_arco_redactar", view_func=validar_arco_web.redactar, methods=["POST"])
app.add_url_rule("/validar-arco/guardar-archivo", "validar_arco_guardar", view_func=validar_arco_web.guardar_archivo, methods=["POST"])
app.add_url_rule("/espectador.js", "espectador_js", view_func=revisor_espectador.guion_js)
app.add_url_rule("/espectador/<pid>", "espectador", view_func=revisor_espectador.api, methods=["GET", "POST"])
app.add_url_rule("/espectador/<pid>/<accion>", "espectador_accion", view_func=revisor_espectador.api, methods=["POST"])
app.add_url_rule("/guion", "guion", view_func=parametros_guion.vista, methods=["GET", "POST"])


app.add_url_rule("/angulo/<accion>", "angulo_api", view_func=angulo_web.api, methods=["POST"])
app.add_url_rule("/canal", "canal_api", view_func=canales_web.api, methods=["POST"])
app.add_url_rule("/canales", "canales", view_func=canales_web.vista, methods=["GET", "POST"])


app.add_url_rule("/precorte/<pid>", "precorte", view_func=__import__("precorte").vista)
app.add_url_rule("/revision", "revision", view_func=revision_web.lista)
app.add_url_rule("/revision/<rid>", "revision_una", view_func=revision_web.una, methods=["GET", "POST"])
app.add_url_rule("/revision/<rid>/<nombre>", "revision_imagen", view_func=revision_web.imagen)
app.add_url_rule("/cola", "cola", view_func=cola_web.vista, methods=["GET", "POST"])
app.add_url_rule("/miniaturas", "miniaturas", view_func=miniaturas_ref.vista, methods=["GET", "POST"])
app.add_url_rule("/mis-canales", "mis_canales", view_func=mis_canales_web.vista, methods=["GET", "POST"])
app.add_url_rule("/mis-canales/volver", "mis_canales_volver", view_func=mis_canales_web.volver)
app.add_url_rule("/seguimiento", "seguimiento", view_func=seguimiento_web.vista, methods=["GET", "POST"])


app.add_url_rule("/grupos", "grupos", view_func=grupos_web.vista, methods=["GET", "POST"])
app.add_url_rule("/panel", "panel", view_func=panel_web.vista)


app.add_url_rule("/consumo", "consumo", view_func=consumo_web.vista)


app.add_url_rule("/crear", "crear", view_func=crear_web.vista)


app.add_url_rule("/guion-ia", "guion_ia", view_func=crear_web.guion_ia, methods=["GET", "POST"])


app.add_url_rule("/voz/<nombre>", "voz", view_func=voz_web.muestra)


app.add_url_rule("/checklist-borrador", "checklist_borrador", view_func=crear_web.checklist, methods=["POST"])


app.add_url_rule("/proyectos", "proyectos", view_func=proyectos_web.vista)
app.add_url_rule("/proyecto/<pid>", "proyecto", view_func=proyectos_web.api, methods=["GET", "POST"])


app.add_url_rule("/carpeta/<pid>", "carpeta", view_func=proyectos_web.api_carpeta, methods=["POST"])


app.add_url_rule("/estructura/<pid>", "estructura", view_func=motor_web.estructura, methods=["POST"])
app.add_url_rule("/generar-voz/<pid>", "generar_voz", view_func=motor_web.generar_voz, methods=["GET", "POST"])
app.add_url_rule("/audio/<pid>", "audio", view_func=motor_web.audio)
import voz_rara_web
app.add_url_rule("/voz-rara/<pid>", "voz_rara", view_func=voz_rara_web.estado, methods=["GET", "POST"])
app.add_url_rule("/voz-rara-audio/<pid>", "voz_rara_audio", view_func=voz_rara_web.audio)
import voz_prueba
app.add_url_rule("/voz-prueba/<pid>", "voz_prueba", view_func=voz_prueba.prueba, methods=["GET", "POST"])
app.add_url_rule("/voz-cinco/<pid>", "voz_cinco", view_func=voz_prueba.cinco_ruta, methods=["GET", "POST"])
app.add_url_rule("/marco-flow/<pid>", "marco_flow", view_func=proyectos_web.marco_flow, methods=["GET", "POST"])
app.add_url_rule("/filtrar-clips/<pid>", "filtrar_clips", view_func=proyectos_web.filtrar_clips, methods=["GET", "POST"])
app.add_url_rule("/voz-cinco-usar/<pid>", "voz_cinco_usar", view_func=voz_prueba.usar_cinco, methods=["POST"])
app.add_url_rule("/voz-cinco-salir/<pid>", "voz_cinco_salir", view_func=voz_prueba.salir_cinco, methods=["POST"])
app.add_url_rule("/voz-prueba-audio/<pid>", "voz_prueba_audio", view_func=voz_prueba.prueba_audio)


app.add_url_rule("/paso/<pid>", "paso", view_func=pasos_web.api)
app.add_url_rule("/paso/<pid>/<clave>", "paso_hacer", view_func=pasos_web.api, methods=["POST"])


app.add_url_rule("/proyecto-archivo/<tipo>/<nicho>/<nombre>", "proyecto_archivo", view_func=proyectos_web.archivo)
app.add_url_rule("/proyecto-ocultar", "proyecto_ocultar", view_func=proyectos_web.ocultar, methods=["POST"])
app.add_url_rule("/proyecto-retomar", "proyecto_retomar", view_func=proyectos_web.retomar, methods=["POST"])


app.add_url_rule("/proyecto-abrir/<que>", "proyecto_abrir", view_func=proyectos_web.abrir, methods=["POST"])


app.add_url_rule("/armar-detener/<pid>", "armar_detener", view_func=motor_web.armar_detener, methods=["POST"])
app.add_url_rule("/armar-manual/<pid>", "armar_manual", view_func=motor_web.armar_manual, methods=["POST"])
app.add_url_rule("/cola-paso/<pid>", "cola_paso", view_func=motor_web.cola_estado, methods=["GET"])
app.add_url_rule("/cola-paso/<pid>/prompts", "cola_paso_prompts", view_func=motor_web.cola_prompts, methods=["POST"])
app.add_url_rule("/cola-paso/<pid>/verificar", "cola_paso_verificar", view_func=motor_web.cola_verificar, methods=["POST"])
app.add_url_rule("/cola-paso/<pid>/quitar", "cola_paso_quitar", view_func=motor_web.cola_quitar, methods=["POST"])
app.add_url_rule("/cola-paso/<pid>/dejar", "cola_paso_dejar", view_func=motor_web.cola_dejar, methods=["POST"])


app.add_url_rule("/referencias", "referencias", view_func=referencias_web.vista)


app.add_url_rule("/referencia-video", "referencia_video", view_func=referencias_web.ver)


import titulos_web


@app.get("/pendientes")
def pendientes():
    return jsonify(falta=crear_web.escritor_guion.pasos_pendientes({"proyecto": request.args.get("p", "")}))


@app.get("/duracion")
def duracion():
    import estructuras
    m, usados = estructuras.duracion_sugerida(request.args.get("canal", ""))
    return jsonify(minutos=m, anteriores=usados)
app.add_url_rule("/estilos-titulos", "estilos_titulos", view_func=titulos_web.vista, methods=["GET", "POST"])
app.add_url_rule("/estilos-titulos.json", "estilos_titulos_json", view_func=titulos_web.datos)


@app.get("/historial")
def historial_colores():
    return historial_visual.pagina(request.args.get("canal", ""))


@app.get("/img/<nombre>")
def imagen(nombre):
    return send_from_directory(estilos.CARPETA, nombre)


def dash(ruta):
    """Miniaturas, subida y registro del dashboard (5001) desde la pestaña Proyectos, sin abrirlo aparte."""
    origen = request.headers.get("Origin")
    if (origen and urlsplit(origen).netloc != request.host) or request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    if not re.fullmatch(r"logs|video/[\w-]+/[\w-]+/miniatura/[123]|api/(approve|reject)_thumbnail|api/(upload|regen_thumbnail|upload_status)/[\w-]+/[\w-]+|api/regen_status/[\w-]+/[\w-]+/[123]", ruta):
        abort(404)
    pedido = urllib.request.Request("http://127.0.0.1:5001/" + quote(ruta), data=request.get_data() if request.method == "POST" else None,
                                    headers={"Content-Type": "application/json"}, method=request.method)
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            return Response(r.read(), r.status, content_type=r.headers.get("Content-Type"))
    except urllib.error.HTTPError as e:
        return Response(e.read(), e.code, content_type=e.headers.get("Content-Type"))
    except OSError:
        return {"ok": False, "error": "El dashboard (5001) no responde"}, 502


app.add_url_rule("/dash/<path:ruta>", "dash", view_func=dash, methods=["GET", "POST"])


app.add_url_rule("/ideas", "ideas", view_func=ideas_web.vista, methods=["GET", "POST"])

if __name__ == "__main__":
    seguimiento_web.en_fondo(seguimiento_web.ronda)   # revisa los canales seguidos cada 5 h
    seguimiento_web.en_fondo(mis_canales_web.aprendizajes.ronda)   # lecciones de cada canal, cada 7 días
    app.run(host="127.0.0.1", port=5097, threaded=True)
