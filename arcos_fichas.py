"""arcos_fichas.py — Lo que la pestaña «Validar arco» decide por arco y se guarda aparte del código.
  config/arcos_fichas.json: {"<arco>": {"nombre", "minutos", "tipo_gancho", "fecha", "medido"}}
Un arco con ficha usa su largo y su forma de gancho; los arcos sin ficha siguen como estaban. Siempre se guarda copia antes de cambiar."""
import json, pathlib, shutil, time

RAIZ = pathlib.Path(__file__).resolve().parent
ARCHIVO = RAIZ / "config" / "arcos_fichas.json"
COPIAS = RAIZ / "config" / "arcos_validar" / "_backup"


def todas():
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else {}
    except Exception:
        return {}


def de(arco):
    return todas().get(str(arco or "").split(" ")[0], {})


def minutos(arco):
    try:
        return int(de(arco).get("minutos") or 0)
    except Exception:
        return 0


def tipo_gancho(arco):
    return de(arco).get("tipo_gancho") or ""


def guardar(arco, **campos):
    """Une `campos` a la ficha del arco. Copia el archivo anterior a config/arcos_validar/_backup/."""
    n = str(arco).split(" ")[0]
    datos = todas()
    if ARCHIVO.exists():
        COPIAS.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ARCHIVO, COPIAS / f"arcos_fichas_{time.strftime('%Y%m%d_%H%M%S')}.json")
    ficha = datos.get(n, {})
    ficha.update({k: v for k, v in campos.items() if v not in (None, "")})
    ficha["fecha"] = time.strftime("%Y-%m-%d")
    datos[n] = ficha
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return ficha


def siguiente_numero(arcos_conocidos):
    nums = [int(k) for k in list(arcos_conocidos) + list(todas()) if str(k).isdigit()]
    return str(max(nums + [0]) + 1)
