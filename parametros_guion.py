"""parametros_guion.py — Ventana antes de escribir: barra de duración y de dónde sacar la información viral.
Se sirve en http://localhost:5097/guion (estilos_web.py). Guarda <carpeta>/parametros.json."""
import json, pathlib

from flask import abort, redirect, render_template_string, request

RAIZ = pathlib.Path(__file__).resolve().parent
LETRAS_MIN = 1000     # 1 minuto = 1000 caracteres (10 mil caracteres = 10 minutos)
FUENTES = {"clips": "Del mismo video o URL que uso para los clips", "url": "De otro video viral (pego la URL)",
           "texto": "De un guion que pego aquí", "ninguna": "Sin referencia: solo investigación"}


def carpetas():
    hallados = {p.parent for n in ("metadata.json", "PASOS.md") for p in RAIZ.glob(f"*/*/{n}") if not p.parent.parent.name.startswith((".", "_"))}
    return [f"{p.parent.name}/{p.name}" for p in sorted(hallados, key=lambda p: -p.stat().st_mtime)]


def leer(carpeta, nombre):
    f = carpeta / nombre
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


PAGINA = """<!doctype html><meta charset=utf-8><title>Antes de escribir</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:640px}input,select,button,textarea{font:inherit}
select,input[type=url],textarea{width:100%;box-sizing:border-box;padding:10px;border-radius:8px;border:1px solid #333a55;background:#151a2c;color:#fff}
.f{display:flex;gap:16px;align-items:center}input[type=range]{flex:1;accent-color:#4a35ff}b.m{font-size:22px;min-width:80px;text-align:right}
small{color:#9aa3bd}label.r{display:block;padding:6px 0}button{background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:12px 22px;cursor:pointer;margin-top:14px}
.a{background:#1d2b22;padding:10px;border-radius:8px}h3{margin:22px 0 8px}</style>
<h2>Antes de escribir el guion</h2>
{% if aviso %}<p class=a>✅ {{aviso}}</p>{% endif %}
<form method=post>
<select name=video onchange="location='/guion?video='+encodeURIComponent(this.value)">{% for v in videos %}<option {{'selected' if v==video}}>{{v}}</option>{% endfor %}</select>
<h3>Longitud</h3>
<div class=f><input type=range name=minutos min=15 max=50 value="{{minutos}}" oninput="ver(this.value)"><b class=m id=m></b></div>
<small id=d></small>
<h3>¿De dónde saco la información que ya fue viral?</h3>
{% for k, t in fuentes.items() %}<label class=r><input type=radio name=fuente value={{k}} {{'checked' if k==fuente}} onchange="campos()"> {{t}}</label>{% endfor %}
<input type=url name=url id=url placeholder="https://www.youtube.com/watch?v=…" value="{{url}}">
<textarea name=texto id=texto rows=8 placeholder="Pega aquí el guion o la transcripción">{{texto}}</textarea>
<button>Guardar</button></form>
<script>
function ver(v){m.textContent=v+' min';d.textContent='≈ '+(v*{{letras}}).toLocaleString('es')+' caracteres · '+Math.round(v*{{letras}}/5.8/100)*100+' palabras'+(v<21?' · menos de 21 min: solo para canal de prueba':'')}
function campos(){const f=document.querySelector('[name=fuente]:checked').value;url.style.display=f=='url'?'':'none';texto.style.display=f=='texto'?'':'none'}
ver(document.querySelector('[name=minutos]').value);campos()
</script>"""


def vista():
    lista = carpetas()
    if not lista:
        return "Todavía no hay ningún video: primero elige el personaje."
    video = request.values.get("video")
    video = video if video in lista else lista[0]
    carpeta = RAIZ / video
    guardado = leer(carpeta, "parametros.json")
    aviso = request.args.get("aviso", "")
    if request.method == "POST":
        if request.form.get("video") not in lista:
            abort(400)
        minutos = min(50, max(15, request.form.get("minutos", 25, type=int)))
        fuente = request.form.get("fuente") if request.form.get("fuente") in FUENTES else "clips"
        url, texto = request.form.get("url", "").strip(), request.form.get("texto", "").strip()
        if fuente == "url" and not url.startswith(("https://", "http://")):
            return redirect(f"/guion?video={video}&aviso=Falta la URL: no se guardó")
        if fuente == "texto":
            if not texto:
                return redirect(f"/guion?video={video}&aviso=Falta pegar el guion: no se guardó")
            (carpeta / "referencia_guion.txt").write_text(texto, encoding="utf-8")
        datos = {"minutos": minutos, "caracteres": minutos * LETRAS_MIN, "fuente": fuente, "url": url if fuente == "url" else ""}
        (carpeta / "parametros.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        return redirect(f"/guion?video={video}&aviso=Guardado: {minutos} min. Ya puedes volver al chat y escribir listo")
    prueba = leer(carpeta, "metadata.json").get("video_prueba")
    ref = carpeta / "referencia_guion.txt"
    return render_template_string(PAGINA, videos=lista, video=video, aviso=aviso, fuentes=FUENTES, letras=LETRAS_MIN,
                                  minutos=guardado.get("minutos") or prueba or 25, fuente=guardado.get("fuente", "clips"),
                                  url=guardado.get("url", ""), texto=ref.read_text(encoding="utf-8") if ref.exists() else "")
