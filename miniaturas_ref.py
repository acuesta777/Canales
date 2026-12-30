"""Grilla de miniaturas de otros videos sobre un personaje, solo como inspiración. Gratis (yt-dlp)."""
import json, pathlib, re, subprocess, tempfile, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from flask import redirect, render_template_string, request
import mis_canales_web, seguimiento_web

CARPETA = pathlib.Path(__file__).parent / "config" / "miniaturas_ref"


def llano(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


ES = set("el la los las un una de del y en que por para con su sus lo al como quien asi vida muerte historia anos murio hijo hija mas fue esta nunca sobre despues adios biografia nadie asi era triste final secreto verdad rico pobre casa familia esposa ya te ahora ultimo mensaje error grande creyo corazon".split())
EN = set("the of and his her he she is was in on to with for how why what who about after from at dies dead life story years old actor movie son daughter never remembering remember breaking news dead heart still breaks hide this anymore biggest mistake nobody believed message final not like are you dumb legendary triggered my your it can't don't just now last first secret truth shocking tragic sad rich poor house family wife".split())


MUSICA = re.compile(r"official (music )?(video|audio)|music video|video oficial|audio oficial|video ?clip oficial|video ?clip\)|videoclip|video musical|clip oficial|lyric|\bletra\b|gorillaz|soundtrack|banda sonora|theme song|\b(song|cancion)\b|karaoke|full album|remix", re.I)


def es_musica(v):
    return bool(MUSICA.search(llano(v["titulo"])) or re.search(r" - topic$|vevo", v.get("canal", "").lower()))


def poner_fechas(videos):
    """Fecha de publicación, pedida a la API de YouTube con cualquier canal conectado (gasta 1 de cuota por cada 50)."""
    faltan = [v for v in videos if "fecha" not in v]
    if not faltan:
        return
    token = next((t for t, _ in map(mis_canales_web.acceso, mis_canales_web.canales()) if t), None)
    if not token:
        return
    try:
        for i in range(0, len(faltan), 50):
            lote = faltan[i:i + 50]
            datos = {x["id"]: x["snippet"]["publishedAt"][:10] for x in mis_canales_web.api(token, "videos", part="snippet", id=",".join(v["id"] for v in lote))}
            for v in lote:
                v["fecha"] = datos.get(v["id"], "")
    except (RuntimeError, OSError):
        pass


def leer_miniaturas(videos):
    """Pone en cada video el texto ESCRITO en su miniatura (lector de macOS); el título puede venir en otro idioma."""
    faltan = [v for v in videos if "texto" not in v]
    lector = pathlib.Path(__file__).parent / "leer_texto"
    if not faltan:
        return
    if not lector.exists():
        subprocess.run(["swiftc", "-O", str(lector) + ".swift", "-o", str(lector)], check=True, timeout=300)

    def bajar(v):
        try:
            r = pathlib.Path(carpeta) / f"{v['id']}.jpg"
            r.write_bytes(urllib.request.urlopen(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", timeout=20).read())
            return str(r), v
        except OSError:
            return None

    with tempfile.TemporaryDirectory() as carpeta:
        with ThreadPoolExecutor(8) as hilos:
            bajadas = dict(filter(None, hilos.map(bajar, faltan)))
        r = subprocess.run([str(lector), *bajadas], capture_output=True, text=True, timeout=300)
        for linea in r.stdout.splitlines():
            ruta, _, texto = linea.partition("\t")
            if ruta in bajadas:
                bajadas[ruta]["texto"] = texto


def idioma_miniatura(v):
    """"es"/"en" según lo escrito en la imagen (el nombre del personaje no cuenta); "" si no trae texto que lo diga."""
    p = re.findall(r"[a-z']+", llano(v.get("texto", "")))
    es = sum(x in ES for x in p) + 2 * bool(re.search(r"[ñ¿¡áéíóú]", v.get("texto", "").lower()))
    en = sum(x in EN for x in p)
    return "es" if es > en else "en" if en > es else ""


def archivo(nombre):
    return CARPETA / (re.sub(r"[^a-z0-9]+", "_", llano(nombre)).strip("_") + ".json")


def buscar(nombre):
    palabras = llano(nombre).split()      # «Miguel Cabrera béisbol»: la última dice el tema, no es el apellido
    temas = {"beisbol", "beisball", "baseball", "futbol", "boxeo", "actor", "actriz", "cantante", "farandula", "pelicula", "mlb"}
    apellido, hallados = ([x for x in palabras if x not in temas] or palabras)[-1], {}
    for q in (nombre, f"{nombre} historia", f"{nombre} story"):       # en español y en inglés
        r = subprocess.run([seguimiento_web.YTDLP, "--flat-playlist", "-J", f"ytsearch30:{q}"], capture_output=True, text=True, timeout=180)
        for v in (json.loads(r.stdout or "{}").get("entries") or []):
            if apellido in llano(v.get("title") or "") and (v.get("duration") or 0) > 180:
                hallados[v["id"]] = {"id": v["id"], "titulo": v["title"], "vistas": v.get("view_count") or 0, "canal": v.get("channel") or "", "url": v.get("channel_url") or (f"https://www.youtube.com/channel/{v['channel_id']}" if v.get("channel_id") else "")}
    for url, c in seguimiento_web.leer().items():                        # y los canales que ya sigues
        for v in c.get("videos", []):
            if apellido in llano(v.get("titulo", "")) and (v.get("dur") or 999) > 180:
                hallados.setdefault(v["id"], {"id": v["id"], "titulo": v["titulo"], "vistas": v.get("vistas", 0), "canal": c.get("nombre", ""), "url": url})
    return sorted(hallados.values(), key=lambda v: -v["vistas"])


PAGINA = """<!doctype html><meta charset=utf-8><title>Miniaturas</title><style>body{background:#0b0d1a;color:#e8eaf6;font:14px system-ui;margin:24px}a{color:#8ab4ff;text-decoration:none}
input[type=text]{background:#131728;color:#fff;border:1px solid #2a3050;border-radius:8px;padding:8px;width:280px}button{background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:8px 14px;cursor:pointer}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px;margin-top:16px}.c{background:#131728;border:2px solid #2a3050;border-radius:12px;padding:8px}.c.si{border-color:#ffd479}.c img{width:100%;border-radius:8px;aspect-ratio:16/9;object-fit:cover}</style>
<h1>Miniaturas de inspiración</h1>
<form><input type=text name=q value="{{q}}" placeholder="Personaje" required> <button>🔎 Buscar</button> {% if q %}<button name=nuevo value=1>↻ Volver a buscar</button>{% endif %}</form>
{% if anteriores %}<p>Buscados: {% for a in anteriores %}<a href="/miniaturas?q={{a|urlencode}}">{{a}}</a>{{ " · " if not loop.last }}{% endfor %}</p>{% endif %}
{% if q %}<p>{{videos|length}} miniaturas, de más a menos vistas. ⭐ guarda las que te gusten. Son de otros: úsalas como idea, no las subas.</p>
<p id=idiomas>{% for k, t in [("", "Todas"), ("es", "Español"), ("en", "Inglés"), ("no", "Sin texto claro")] %}<button type=button data-l="{{k}}">{{t}} ({{videos|selectattr("l", "equalto", k)|list|length if k else videos|length}})</button> {% endfor %} <button id=solo type=button>⭐ Ver solo guardadas</button></p>{% endif %}
<div class=g>{% for v in videos %}<div class="c {{'si' if v.id in guardadas}}" data-l="{{v.l}}"><a href="https://youtu.be/{{v.id}}" target=_blank><img loading=lazy src="https://i.ytimg.com/vi/{{v.id}}/mqdefault.jpg"><br><b>{{v.titulo}}</b></a><br><small>{{"{:,}".format(v.vistas).replace(",", ".")}} vistas{% if v.fecha %} · <b>📅 {{v.fecha[8:]}}-{{v.fecha[5:7]}}-{{v.fecha[:4]}}</b>{% endif %}<br>{% if v.url %}<a href="{{v.url}}" target=_blank>{{v.canal}} ↗</a>{% else %}{{v.canal}}{% endif %}</small><br><button type=button data-id="{{v.id}}">⭐</button></div>{% endfor %}</div>
<script>document.querySelectorAll('[data-id]').forEach(b=>b.onclick=async()=>{const r=await fetch('/miniaturas',{method:'POST',body:new URLSearchParams({q:{{q|tojson}},id:b.dataset.id})});if(r.ok)b.parentElement.classList.toggle('si')});
const s=document.getElementById('solo'),ls=[...document.querySelectorAll('#idiomas [data-l]')];let len='';
function ver(){const g=s&&s.classList.contains('on');document.querySelectorAll('.c').forEach(c=>c.hidden=(g&&!c.classList.contains('si'))||(len&&c.dataset.l!==len));ls.forEach(b=>b.style.background=b.dataset.l===len?'#ffd479':'');ls.forEach(b=>b.style.color=b.dataset.l===len?'#000':'')}
if(s){s.onclick=()=>{const v=s.classList.toggle('on');s.textContent=v?'Ver todas':'⭐ Ver solo guardadas';ver()};ls.forEach(b=>b.onclick=()=>{len=b.dataset.l;ver()});ver()}</script>"""


def vista():
    q = (request.values.get("q") or "").strip()[:80]
    d = json.loads(archivo(q).read_text(encoding="utf-8")) if q and archivo(q).exists() else {"videos": [], "guardadas": []}
    if request.method == "POST":
        if request.headers.get("Origin") not in (None, request.host_url.rstrip("/")) or not q or not archivo(q).exists():
            return "No permitido", 403
        d["guardadas"] = sorted(set(d["guardadas"]) ^ {request.form.get("id", "")})
    elif q and (not d["videos"] or request.args.get("nuevo")):
        d["videos"] = buscar(q) or d["videos"]
    if q:
        if request.method == "GET":
            leer_miniaturas(d["videos"])
            poner_fechas(d["videos"])
        CARPETA.mkdir(parents=True, exist_ok=True)
        archivo(q).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    if request.method == "POST":
        return "ok"
    if request.args.get("nuevo"):
        return redirect("/miniaturas?" + __import__("urllib.parse").parse.urlencode({"q": q}))
    d["videos"] = [v for v in d["videos"] if not es_musica(v)]
    for v in d["videos"]:
        v["l"] = idioma_miniatura(v) or "no"
    return render_template_string(PAGINA, q=q, videos=d["videos"], guardadas=d["guardadas"],
                                  anteriores=sorted(f.stem.replace("_", " ").title() for f in CARPETA.glob("*.json")))
