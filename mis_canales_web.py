"""Pestaña «Mis canales»: estado de la conexión OAuth de cada canal de _jsonytapi, reconectar y ver rendimiento."""
import base64, glob, hashlib, json, pathlib, secrets, shutil, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from flask import redirect, render_template_string, request

D = pathlib.Path(__file__).parent / "_jsonytapi"
PERMISOS = ["https://www.googleapis.com/auth/" + p for p in ("youtube.upload", "youtube", "yt-analytics.readonly")]
PENDIENTES = {}                                   # state -> (canal, verificador)
# los tokens son objetos de la librería de Google: se leen y escriben con un Python que la tenga
PY = next((p for p in [sys.executable, *sorted(glob.glob("/opt/homebrew/bin/python3.[0-9]*"), reverse=True)]
           if not p.endswith("config") and subprocess.run([p, "-c", "import google.oauth2.credentials"], capture_output=True).returncode == 0), sys.executable)
LEER = "import pickle,sys,json;c=pickle.load(open(sys.argv[1],'rb'));print(json.dumps([c.refresh_token,c.client_id,c.client_secret,c.token_uri,list(c.scopes or [])]))"
GUARDAR = ("import pickle,sys,json;from google.oauth2.credentials import Credentials as C;d=json.load(sys.stdin);"
           "pickle.dump(C(token=d['token'],refresh_token=d['refresh'],token_uri=d['uri'],client_id=d['id'],client_secret=d['secreto'],scopes=d['permisos']),open(sys.argv[1],'wb'))")


def canales():
    return sorted(p.stem for p in D.glob("*.json"))


def pedir(url, datos=None, token=None):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(datos).encode() if datos else None,
                               headers={"Authorization": "Bearer " + token} if token else {})
    try:
        with urllib.request.urlopen(r, timeout=30) as x:
            return json.load(x)
    except urllib.error.HTTPError as e:
        x = json.load(e).get("error", "")
        raise RuntimeError(x.get("message", "") if isinstance(x, dict) else x)


def acceso(canal):
    """(token de acceso, permisos) o (None, motivo)."""
    f = D / "tokens" / f"{canal}.pickle"
    if not f.exists():
        return None, "Sin conectar"
    try:
        refresh, cid, secreto, uri, permisos = json.loads(subprocess.run([PY, "-c", LEER, str(f)], capture_output=True, text=True, check=True).stdout)
        t = pedir(uri, {"grant_type": "refresh_token", "refresh_token": refresh, "client_id": cid, "client_secret": secreto})
        return t["access_token"], permisos
    except RuntimeError as e:
        return None, "Revocada o vencida" if "invalid_grant" in str(e) else str(e)
    except Exception as e:
        return None, f"No se pudo comprobar ({type(e).__name__})"


def api(token, recurso, **q):
    return pedir(f"https://www.googleapis.com/youtube/v3/{recurso}?" + urllib.parse.urlencode(q), token=token)["items"]


def rendimiento(token):
    canal = api(token, "channels", part="contentDetails", mine="true")[0]
    ids = [i["contentDetails"]["videoId"] for i in api(token, "playlistItems", part="contentDetails", maxResults=25,
                                                       playlistId=canal["contentDetails"]["relatedPlaylists"]["uploads"])]
    videos = api(token, "videos", part="snippet,statistics,status", id=",".join(ids)) if ids else []
    ret, aviso = {}, ""
    if ids:
        try:
            r = pedir("https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode(dict(
                ids="channel==MINE", startDate="2005-01-01", endDate=time.strftime("%Y-%m-%d"), dimensions="video",
                metrics="views,averageViewDuration,averageViewPercentage", filters="video==" + ",".join(ids), maxResults=25, sort="-views")), token=token)
            ret = {f[0]: (f"{int(f[2]) // 60}:{int(f[2]) % 60:02d}", f"{f[3]:.0f}%") for f in r.get("rows", [])}
        except RuntimeError as e:
            aviso = f"Sin retención: {e}"
    filas = [{"id": v["id"], "titulo": v["snippet"]["title"], "fecha": v["snippet"]["publishedAt"][:10], "estado": v["status"]["privacyStatus"],
              "vistas": int(v["statistics"].get("viewCount", 0)), "likes": v["statistics"].get("likeCount", "—"),
              "comentarios": v["statistics"].get("commentCount", "—"), "ret": ret.get(v["id"], ("—", "—"))} for v in videos]
    return filas, aviso


ESTILO = """<!doctype html><meta charset=utf-8><title>Conexiones</title><style>body{background:#0b0d1a;color:#e8eaf6;font:15px system-ui;margin:24px}
a{color:#8ab4ff}.c{background:#131728;border:1px solid #2a3050;border-radius:12px;padding:14px 18px;margin:10px 0;max-width:760px}
button{background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:6px 14px;cursor:pointer}td,th{padding:6px 10px;border-bottom:1px solid #2a3050;text-align:left}</style>"""

LISTA = ESTILO + """<h1>Conexiones</h1>{% if aviso %}<div class=c>{{aviso}}</div>{% endif %}
{% for n,c in filas %}<div class=c><b>{{n}}</b> — {% if c.ok %}🟢 Conexión activa{% else %}🔴 {{c.motivo}}{% endif %}
{% if c.yt %}<p>{{c.yt}} · {{c.subs}} suscriptores · {{c.vistas}} vistas · {{c.videos}} videos · <a href="/mis-canales?ver={{n|urlencode}}">Ver rendimiento</a></p>{% endif %}
{% if c.falta %}<p>⚠️ Falta el permiso de estadísticas: reconéctalo.</p>{% endif %}
<form method=post><input type=hidden name=canal value="{{n}}"><button>{{ 'Volver a conectar' if c.ok else 'Conectar' }}</button> <button type=button data-u="{{enlace(n)}}" onclick="copiar(this)">📋 Copiar enlace</button>{% if c.ok %} <button name=accion value=analizar {{'disabled' if n in ap.EN_CURSO}}>{{ '⏳ Analizando… (recarga en unos minutos)' if n in ap.EN_CURSO else '🧠 Analizar rendimiento' }}</button>{% endif %}</form>{% if ap.ERRORES.get(n) %}<p>⚠️ {{ap.ERRORES[n]}}</p>{% endif %}{% if ap.leer(n) %}<details><summary>Lecciones para el guion</summary><pre style="white-space:pre-wrap;font:14px system-ui">{{ap.leer(n)}}</pre></details>{% endif %}</div>{% endfor %}
<script>function copiar(b){navigator.clipboard.writeText(b.dataset.u).then(()=>{b.textContent='✅ Copiado';setTimeout(()=>b.textContent='📋 Copiar enlace',2500)})}</script>"""

DETALLE = ESTILO + """<p><a href=/mis-canales>← Conexiones</a></p><h1>{{n}}</h1>{% if aviso %}<div class=c>{{aviso}}</div>{% endif %}
<table><tr><th>Video<th>Fecha<th>Estado<th>Vistas<th>Likes<th>Coment.<th>Duración vista<th>% visto</tr>
{% for v in filas %}<tr><td><a href="https://youtu.be/{{v.id}}" target=_blank>{{v.titulo}}</a><td>{{v.fecha}}<td>{{v.estado}}<td>{{v.vistas}}<td>{{v.likes}}<td>{{v.comentarios}}<td>{{v.ret[0]}}<td>{{v.ret[1]}}</tr>{% endfor %}</table>"""


def estado(n):
    token, info = acceso(n)
    if not token:
        return {"ok": False, "motivo": info}
    c = {"ok": True, "falta": PERMISOS[2] not in info}
    try:
        x = api(token, "channels", part="snippet,statistics", mine="true")[0]
        s = x["statistics"]
        c.update(yt=x["snippet"]["title"], subs=s.get("subscriberCount", "—"), vistas=s.get("viewCount", "—"), videos=s.get("videoCount", "—"))
    except (RuntimeError, IndexError, KeyError) as e:
        c.update(yt="Sin datos: " + str(e)[:120], subs="—", vistas="—", videos="—")
    return c


def url_google(n):
    cfg = json.loads((D / f"{n}.json").read_text())["installed"]
    clave, verif = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    PENDIENTES[clave] = (n, verif)
    reto = base64.urlsafe_b64encode(hashlib.sha256(verif.encode()).digest()).rstrip(b"=").decode()
    return "https://accounts.google.com/o/oauth2/auth?" + urllib.parse.urlencode(dict(
        response_type="code", client_id=cfg["client_id"], redirect_uri="http://localhost:5097/mis-canales/volver", scope=" ".join(PERMISOS),
        prompt="consent select_account", access_type="offline", state=clave, code_challenge=reto, code_challenge_method="S256"))


def vista():
    import aprendizajes
    if request.method == "POST":
        if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")) or (n := request.form.get("canal")) not in canales():
            return "No permitido", 403
        if request.form.get("accion") == "analizar":
            threading.Thread(target=aprendizajes.analizar, args=(n,), daemon=True).start()
            time.sleep(1)
            return redirect("/mis-canales")
        return redirect(url_google(n))
    if (n := request.args.get("ver")) in canales():
        token, info = acceso(n)
        try:
            filas, aviso = rendimiento(token) if token else ([], info)
        except (RuntimeError, IndexError, KeyError) as e:
            filas, aviso = [], str(e)
        return render_template_string(DETALLE, n=n, filas=filas, aviso=aviso)
    return render_template_string(LISTA, filas=[(n, estado(n)) for n in canales()], aviso=request.args.get("aviso", ""), enlace=url_google, ap=aprendizajes)


def volver():
    def fin(texto):
        return redirect("/mis-canales?" + urllib.parse.urlencode({"aviso": texto}))
    pendiente = PENDIENTES.pop(request.args.get("state", ""), None)
    if not pendiente or "code" not in request.args:
        return fin("No se conectó: " + request.args.get("error", "la solicitud venció, dale otra vez a Conectar"))
    n, verif = pendiente
    cfg = json.loads((D / f"{n}.json").read_text())["installed"]
    try:
        t = pedir(cfg["token_uri"], {"code": request.args["code"], "client_id": cfg["client_id"], "client_secret": cfg["client_secret"],
                                     "redirect_uri": "http://localhost:5097/mis-canales/volver", "grant_type": "authorization_code", "code_verifier": verif})
        f = D / "tokens" / f"{n}.pickle"
        if f.exists():
            shutil.copy2(f, f"{f}.bak_{time.strftime('%Y%m%d_%H%M%S')}")
        subprocess.run([PY, "-c", GUARDAR, str(f)], check=True, capture_output=True, text=True, input=json.dumps(dict(
            token=t["access_token"], refresh=t["refresh_token"], uri=cfg["token_uri"], id=cfg["client_id"], secreto=cfg["client_secret"], permisos=t["scope"].split())))
    except Exception as e:
        return fin(f"No se conectó {n}: {type(e).__name__} {str(e)[:100] if isinstance(e, RuntimeError) else ''}")
    return fin(f"{n} quedó conectado.")


import aprendizajes     # al final: aprendizajes usa las funciones de arriba
