"""Página de la cola: http://localhost:5097/cola (la sirve estilos_web.py)."""
import json, re, subprocess, sys, time
from urllib.parse import urlsplit

from flask import Response, abort, redirect, render_template_string, request

import cola_noche
import pack_subida
import revision_web
import validador_visual

PAGINA = """<!doctype html><meta charset=utf-8><title>Cola</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:1500px}dialog{background:#141a30;color:#e8eaf2;border:1px solid #2a3354;border-radius:12px;width:min(760px,92vw)}dialog::backdrop{background:#000a}textarea,select{font:inherit;width:100%;box-sizing:border-box;background:#0b0e1a;color:#e8eaf2;border:1px solid #2a3354;border-radius:8px;padding:8px}td select{width:auto;font-size:13px;padding:3px;margin-bottom:4px}a{color:#8fb7ff}button{font:inherit;color:#fff;background:#6d4cff;border:0;border-radius:8px;padding:10px 18px;cursor:pointer}
button.s{background:#25304f;padding:4px 10px;font-size:13px}table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #2a3354;padding:9px;text-align:left;vertical-align:top}.a{background:#1d2b22;padding:10px;border-radius:8px}small{color:#9aa3bd}tr.mal td{background:#3a1620;border-bottom-color:#ff5c6c}tr.mal td:first-child{box-shadow:inset 4px 0 #ff5c6c}</style>
<p><a href="/">← Estilos</a></p><h1>Cola de videos</h1>
{% if aviso %}<p class=a>{{aviso}}</p>{% endif %}
<form method=post onsubmit="const b=event.submitter;if(b&&b.name=='subir'){const f=b.closest('td'),c=f.querySelector('[data-canal]'),p=f.querySelector('[data-priv]');if(!c.value){alert('Elige el canal');event.preventDefault()}else if(!confirm('¿Subir '+b.dataset.mp4+' al canal '+c.selectedOptions[0].text+' como '+p.selectedOptions[0].text+'?'))event.preventDefault()}"><button name=accion value=correr>▶ Correr ahora</button> <small>Toma solo los pendientes. Deja el Mac encendido y enchufado.</small>
<p>{% for valor, texto in [("", "Todos"), ("pendiente", "⏳ Pendientes"), ("corriendo", "⚙️ En proceso"), ("listo", "✅ Procesados"), ("falló", "❌ Con error")] %}<button type=button class=s data-estado="{{valor}}">{{texto}} ({{ (cola|selectattr("estado", "equalto", valor)|list if valor else cola)|length }})</button> {% endfor %}</p>
<table><tr><th>Video</th><th>Estado</th><th>Inicio</th><th>Fin</th><th>Duración</th><th>Dashboard</th><th>Pack de subida</th><th>Subir al canal</th><th>Log</th><th></th></tr>
{% for v in cola %}<tr data-fila="{{v.estado}}"{% if v.estado=='falló' %} class=mal{% endif %}><td>{{v.carpeta}}<br><small>en cola {{v.agregado}}</small></td>
<td>{{ {'pendiente':'⏳','corriendo':'⚙️','listo':'✅','falló':'❌'}[v.estado] }} {{ 'procesado' if v.estado=='listo' else v.estado }}<br><small>{{v.detalle}}</small>{% for l in v.avance %}<br><small style="color:#8fd18f">{{l}}</small>{% endfor %}{% if v.revision %}<br><a href="/revision/{{v.revision.id}}">👁 {{v.revision.cuenta}}</a>{% endif %}{% if v.visual %}<details><summary><small>👁 Revisión visual</small></summary>{% for l in v.visual %}<small>{{l}}</small><br>{% endfor %}</details>{% endif %}</td>
<td>{{v.inicio or "—"}}</td><td>{{v.terminado or "—"}}</td><td>{{v.duracion or ("va "+v.lleva if v.lleva else "—")}}</td>
<td>{% if v.estado in ('listo','falló') %}<a href="http://localhost:5001/aprobar/{{v.carpeta}}/" target=_blank>Consultar dashboard →</a>{% else %}<small>al procesar</small>{% endif %}</td>
<td>{% if v.pack %}<button type=button class=s onclick="document.getElementById('p{{loop.index}}').showModal()">📋 Ver y copiar</button>
<dialog id=p{{loop.index}}><h3>{{v.carpeta}}</h3>{% for nombre, texto, filas in [('Título',v.pack.titulo,2),('Descripción',v.pack.descripcion,12),('Tags',v.pack.tags|join(', '),3),('Comentario fijado',v.pack.comentario_fijado or '',2)] %}
<p>{{nombre}} <button type=button class=s onclick="navigator.clipboard.writeText(this.parentNode.nextElementSibling.value);this.textContent='✓ Copiado'">Copiar</button></p><textarea readonly rows={{filas}}>{{texto}}</textarea>{% endfor %}
<p><button type=button class=s onclick="this.closest('dialog').close()">Cerrar</button></p></dialog>
{% elif v.estado in ('listo','falló') %}<button class=s name=pack value="{{v.carpeta}}" onclick="this.textContent='Creando… (1 min)'">Crear pack</button>{% else %}<small>al procesar</small>{% endif %}</td>
<td>{% if v.subido %}✅ <a href="{{v.subido.youtube_url}}" target=_blank>Subido</a><br><small>{{v.subido.canal}} · {{v.subido.privacidad}}</small>
{% elif v.subiendo %}⏳ Subiendo…<br><a href="/cola?subida={{v.carpeta}}" target=_blank><small>ver avance</small></a>
{% elif v.estado=='listo' and v.pack and v.mp4 %}<select data-canal name="canal:{{v.carpeta}}"><option value="">— elige canal —</option>{% for c in canales %}<option value="{{c}}">{{c[:-5]}}</option>{% endfor %}</select><br>
<select data-priv name="priv:{{v.carpeta}}"><option value=private>Privado</option><option value=unlisted>No listado</option><option value=public>Público</option></select>
<button class=s name=subir value="{{v.carpeta}}" data-mp4="{{v.mp4}}">Subir</button>{% if v.log_subida %}<br><a href="/cola?subida={{v.carpeta}}" target=_blank><small>último intento (no subió)</small></a>{% endif %}
{% else %}<small>{{ 'sin video _final.mp4' if v.estado=='listo' and not v.mp4 else 'cuando esté listo y con pack' }}</small>{% endif %}</td>
<td><a href="/cola?log={{v.carpeta}}" target=_blank>Ver log</a></td>
<td>{% if v.estado in ('listo','falló') %}<button class=s name=rehacer value="{{v.carpeta}}">Volver a hacer</button> {% endif %}{% if v.estado == 'pendiente' %}<button class=s name=procesar value="{{v.carpeta}}" onclick="return confirm('¿Procesar SOLO este video ahora? Tarda. Deja el Mac encendido y enchufado.')">▶ Procesar</button> {% endif %}{% if v.estado != 'corriendo' %}<button class=s name=quitar value="{{v.carpeta}}">Quitar</button>{% endif %}</td></tr>
{% else %}<tr><td colspan=10>Vacía. Entra un video con «🌙 Dejar en cola» en su página de aprobación.</td></tr>{% endfor %}</table></form>
<p><small>Subir al canal usa las credenciales guardadas en _jsonytapi. Solo aparecen los canales ya autorizados. Nada se sube si no pulsas «Subir».</small></p>
<script>{const bs=[...document.querySelectorAll('[data-estado]')],ver=e=>{for(const f of document.querySelectorAll('[data-fila]'))f.hidden=!!e&&f.dataset.fila!==e;for(const b of bs)b.style.background=b.dataset.estado===e?'#6d4cff':''};for(const b of bs)b.onclick=()=>ver(b.dataset.estado);const q=sessionStorage.cf;sessionStorage.removeItem('cf');const hay=e=>document.querySelector('[data-fila='+e+']');ver(q!==undefined&&q!==null?q:hay('corriendo')?'corriendo':hay('pendiente')?'pendiente':'');
if(hay('corriendo'))setInterval(()=>{sessionStorage.cf=(bs.find(b=>b.style.background)||{dataset:{estado:''}}).dataset.estado;location.reload()},5000)}</script>
{% if activos %}<script>setInterval(()=>{if(!document.querySelector('dialog[open]')&&!document.activeElement.matches('select'))location.replace('/cola')},20000)</script>{% endif %}"""

SUBIDAS = {}      # carpeta -> proceso de youtube_upload.py en marcha


def canales():
    """Solo los que ya tienen credencial y token guardados: sin token habría que autorizar en el navegador."""
    d = cola_noche.RAIZ / "_jsonytapi"
    return [f.name for f in sorted(d.glob("*.json")) if (d / "tokens" / f"{f.stem}.pickle").exists()]


def ruta_subida(rel):
    return cola_noche.RAIZ / "logs" / f"subida_{rel.replace('/', '_')}.log"


def subiendo(rel):
    return rel in SUBIDAS and SUBIDAS[rel].poll() is None


def avance(v):
    """Qué está haciendo ahora un video que corre: paso del armado (hechos/total y cuáles van), última línea del diario y hace cuánto se movió."""
    c = cola_noche.RAIZ / v["carpeta"]
    partes = []
    for modo, nombre in (("armar", "Armando"), ("zip", "Animando Flow")):
        f = c / "05-montaje" / f"estado_{modo}.json"
        try:
            e = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if e.get("corriendo") and time.time() - f.stat().st_mtime < 3600:
            partes.append(f"{nombre}: {e.get('hechos', 0)}/{e.get('total', '?')} pasos hechos" + (f" · ahora: {e['paso']}" if e.get("paso") else ""))
    log = cola_noche.ruta_log(v["carpeta"])
    if log.exists():
        lineas = [l.strip() for l in log.read_text(encoding="utf-8", errors="ignore").splitlines() if l.strip()]
        if lineas:
            ultima = re.sub(r"^\[[^\]]*\]\s*", "", lineas[-1])
            partes.append("último: " + ultima[:130])
        quieto = time.time() - log.stat().st_mtime
        partes.append(f"🟢 trabajando (se movió hace {int(quieto)} s)" if quieto < 180 else f"⚠ sin movimiento hace {int(quieto // 60)} min (puede estar en un paso largo)")
    return partes


def vista():
    cola_noche.cortadas()
    if pedido := request.args.get("log"):
        if pedido not in [v["carpeta"] for v in cola_noche.leer()]:
            abort(404)
        f = cola_noche.ruta_log(pedido)
        return Response(f.read_text(encoding="utf-8", errors="ignore") if f.exists() else "Todavía no hay nada anotado.", mimetype="text/plain")
    if pedido := request.args.get("subida"):
        if pedido not in [v["carpeta"] for v in cola_noche.leer()]:
            abort(404)
        f = ruta_subida(pedido)
        return Response(f.read_text(encoding="utf-8", errors="ignore") if f.exists() else "Todavía no hay nada anotado.", mimetype="text/plain")
    if request.method == "POST":
        origen = request.headers.get("Origin")
        if origen and urlsplit(origen).netloc != request.host:      # nadie de otra página puede subir ni borrar
            abort(403)
        cola = cola_noche.leer()
        listas = {v["carpeta"] for v in cola if v["estado"] in ("listo", "falló")}
        if r := request.form.get("rehacer"):
            cola_noche.poner(r, estado="pendiente", detalle="Se vuelve a hacer")
            aviso = "Puesto otra vez en pendiente: pulsa Correr"
        elif q := request.form.get("quitar"):
            cola_noche.quitar(q)
            aviso = "Quitado de la cola"
        elif (rel := request.form.get("pack")) in listas:
            try:
                pack_subida.generar(cola_noche.RAIZ / rel)
                aviso = "Pack creado y guardado en la carpeta del video"
            except Exception as e:
                aviso = f"No pude crear el pack: {e}"
        elif (rel := request.form.get("subir")) in listas:
            canal, priv = request.form.get(f"canal:{rel}"), request.form.get(f"priv:{rel}")
            c = cola_noche.RAIZ / rel
            if canal not in canales() or priv not in ("private", "unlisted", "public"):
                aviso = "Elige un canal autorizado y la visibilidad"
            elif subiendo(rel) or (c / "upload_info.json").exists() or not pack_subida.leer(c):
                aviso = "Ese video ya se subió, se está subiendo o no tiene pack"
            else:
                with open(ruta_subida(rel), "w") as log:
                    SUBIDAS[rel] = subprocess.Popen([sys.executable, str(cola_noche.RAIZ / "youtube_upload.py"), str(c), "--headless", "--canal", canal, "--privacidad", priv],
                                                    cwd=cola_noche.RAIZ, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
                aviso = f"Subiendo a {canal[:-5]}. Mira el avance en la columna."
        elif (p := request.form.get("procesar")):
            if not any(v["carpeta"] == p and v["estado"] == "pendiente" for v in cola):
                aviso = "Ese video ya no está pendiente"
            elif falta := cola_noche.espera(cola_noche.RAIZ / p):
                aviso = "Todavía se está haciendo su línea de tiempo: espera unos minutos" if falta == "linea" else "Ese video está en rojo: mira en la grilla del paso 10 qué le falta"
            elif any(v["estado"] == "corriendo" for v in cola):
                aviso = "La cola está corriendo ahora: espera a que termine para procesar otro"
            else:
                with open(cola_noche.RAIZ / "logs" / "cola_noche.log", "a") as log:
                    subprocess.Popen([sys.executable, str(cola_noche.RAIZ / "cola_noche.py"), "correr", p], cwd=cola_noche.RAIZ, stdout=log, stderr=log, start_new_session=True)
                aviso = f"Procesando solo {p}. Te aviso con una notificación al terminar."
        elif request.form.get("accion") == "correr" and not any(v["estado"] == "pendiente" for v in cola):
            aviso = "No hay videos pendientes"
        elif request.form.get("accion") == "correr" and all(cola_noche.espera(cola_noche.RAIZ / v["carpeta"]) in ("zip", "falta") for v in cola if v["estado"] == "pendiente"):
            aviso = "Todos los pendientes están en rojo: mira en la grilla del paso 10 qué les falta"
        elif request.form.get("accion") == "correr":
            with open(cola_noche.RAIZ / "logs" / "cola_noche.log", "a") as log:   # proceso propio: sigue aunque se cierre la página
                subprocess.Popen([sys.executable, str(cola_noche.RAIZ / "cola_noche.py"), "correr"], cwd=cola_noche.RAIZ, stdout=log, stderr=log, start_new_session=True)
            aviso = "Corriendo. Te aviso con una notificación al terminar cada video."
        else:
            aviso = "No hice nada"
        return redirect(f"/cola?aviso={aviso}")
    cola = cola_noche.leer()
    for v in cola:
        v["lleva"] = cola_noche.duracion(time.time() - v["inicio_seg"]) if v["estado"] == "corriendo" and v.get("inicio_seg") else ""
    for v in cola:
        v["avance"] = avance(v) if v["estado"] == "corriendo" else []
        if v["estado"] == "pendiente" and (falta := cola_noche.espera(cola_noche.RAIZ / v["carpeta"])):
            v["detalle"] = "Haciendo su línea de tiempo…" if falta == "linea" else "🔴 Falta su ZIP de Flow (se procesa en la grilla del paso 10)" if falta == "zip" else "🔴 Le falta algo (míralo en la grilla del paso 10)"
        v["revision"] = revision_web.de_video(v["carpeta"])
        v["visual"] = validador_visual.leer_aviso(cola_noche.RAIZ / v["carpeta"]) if v["estado"] in ("listo", "falló") else []
    for v in cola:
        c = cola_noche.RAIZ / v["carpeta"]
        v["pack"] = pack_subida.leer(c)
        info = c / "upload_info.json"
        v["subido"] = json.loads(info.read_text(encoding="utf-8")) if info.exists() else None
        finales = list(c.glob("*_final.mp4"))
        v["mp4"] = finales[0].name if len(finales) == 1 else ""
        v["subiendo"], v["log_subida"] = subiendo(v["carpeta"]), ruta_subida(v["carpeta"]).exists()
    return render_template_string(PAGINA, canales=canales(), cola=cola, activos=any(v["estado"] in ("corriendo", "pendiente") for v in cola), aviso=request.args.get("aviso", ""))
