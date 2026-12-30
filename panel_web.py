"""Panel principal: http://localhost:5097/panel — menú a la izquierda, cada página a la derecha (la sirve estilos_web.py)."""
from flask import render_template_string

BASE = "http://localhost"
GRUPOS = [
    ("Producir", [("💡", "Ideas", f"{BASE}:5097/ideas"), ("🖼", "Inspiración", f"{BASE}:5097/miniaturas"), ("➕", "Crear video", f"{BASE}:5097/crear"), ("📁", "Proyectos", f"{BASE}:5097/proyectos"), ("🌙", "Cola", f"{BASE}:5097/cola")]),
    ("Canales", [("🔌", "Conexiones", f"{BASE}:5097/mis-canales"), ("👁", "Seguimiento", f"{BASE}:5097/seguimiento"), ("📊", "Historial", f"{BASE}:5097/historial")]),
    ("Parámetros", [("🎨", "Estilos", f"{BASE}:5097/"), ("🔤", "Títulos", f"{BASE}:5097/estilos-titulos"), ("✨", "Animaciones", f"{BASE}:5097/animaciones"), ("📈", "Consumo", f"{BASE}:5097/consumo")]),
]

PAGINA = """<!doctype html><meta charset=utf-8><title>Panel</title>
<style>*{box-sizing:border-box}body{margin:0;display:flex;height:100vh;background:#0b0e1a;color:#e8eaf2;font:14px system-ui}
nav{width:210px;flex:none;border-right:1px solid #232b47;padding:16px 10px;overflow:auto}h1{font-size:17px;margin:0 8px 14px}
h2{font-size:11px;text-transform:uppercase;color:#7d86a3;margin:18px 8px 6px}a{display:block;padding:9px 12px;border-radius:9px;color:#cfd4e6;text-decoration:none;border:1px solid transparent}
a:hover{background:#171d33}a.on{background:#2a2160;border-color:#6d4cff;color:#fff}main{flex:1;display:flex;flex-direction:column}
header{padding:6px 14px;border-bottom:1px solid #232b47;text-align:right}header a{display:inline;padding:0;color:#8fb7ff;font-size:12px}iframe{flex:1;border:0;width:100%}</style>
<nav><h1>🎬 Mi estudio</h1>{% for grupo, items in grupos %}<h2>{{grupo}}</h2>{% for icono, nombre, url in items %}
<a href="{{url}}" target="vista" data-n="{{nombre}}">{{icono}} {{nombre}}</a>{% endfor %}{% endfor %}</nav>
<main><header><a id=aparte target=_blank>Abrir aparte ↗</a></header><iframe name=vista id=vista></iframe></main>
<script>const ls=[...document.querySelectorAll('nav a')];
function marcar(a){ls.forEach(x=>x.classList.toggle('on',x===a));aparte.href=a.href;location.hash=a.dataset.n}
ls.forEach(a=>a.onclick=()=>marcar(a));
const a=ls.find(x=>x.dataset.n===decodeURIComponent(location.hash.slice(1)))||ls.find(x=>x.dataset.n==="Proyectos");marcar(a);document.getElementById('vista').src=a.href</script>"""


def vista():
    return render_template_string(PAGINA, grupos=GRUPOS)
