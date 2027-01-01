"""Qué animaciones puede usar cada arco (_config/animaciones_arcos.json guarda solo las APAGADAS: lo nuevo nace encendido).
Se edita en http://localhost:5097/animaciones."""
import ast, json, pathlib, re

RAIZ = pathlib.Path(__file__).resolve().parent
CONFIG = RAIZ / "_config" / "animaciones_arcos.json"
ARCOS = {"1": "Riqueza", "2": "Ficción + artistas", "3": "Por qué vive así", "5": "Tragedia", "6": "Traición",
         "7": "Legado", "8": "Última hora", "9": "Dinastía", "10": "Riqueza + tragedia",
         "11": "Momentos cómicos", "12": "Lo que México cosecha", "13": "Lo que dijeron en privado"}
# duración con la que arranca el selector (minutos, del rango de cada arco); el usuario la puede mover
MINUTOS = {"1": 29, "2": 60, "3": 28, "5": 30, "6": 29, "7": 31, "8": 40, "9": 32, "10": 30, "11": 20, "12": 10, "13": 12}
try:        # arcos creados o medidos en la pestaña «Validar arco»
    import arcos_fichas
    for _k, _f in arcos_fichas.todas().items():
        ARCOS.setdefault(_k, _f.get("nombre") or f"Arco {_k}")
        if _f.get("minutos"):
            MINUTOS[_k] = int(_f["minutos"])
except Exception:
    pass
CONECTADOS = {"1", "2", "8", "12", "14"}          # arcos que pasan por cerrar_timeline.py


def nombres():
    """{id: nombre} de todas las animaciones, leídas de las tablas del pipeline: una nueva aparece sola."""
    out = {}
    for archivo in ("agregar_planos.py", "planos_nuevos.py", "generar_timeline_atlas.py"):
        for n in ast.walk(ast.parse((RAIZ / archivo).read_text(encoding="utf-8"))):
            if isinstance(n, (ast.Tuple, ast.List)) and len(n.elts) >= 2:
                a, b = (getattr(x, "value", None) for x in n.elts[:2])
                if isinstance(a, str) and isinstance(b, str) and re.fullmatch(r"#\d\d|V\d\d", b) and not re.fullmatch(r"#\d\d|V\d\d", a):
                    out.setdefault(b, a)
    import agregar_planos
    ids = agregar_planos.CON_PLANTILLA - set(agregar_planos.DESCARTADOS)
    out = {i: out.get(i, i) for i in sorted(ids)}
    out["V07"] = "Recorrido continuo (mapa)"
    out["fichas"] = "Fichas de datos"
    out.update(ficha_personaje="Ficha de personaje", ficha_cita="Cita a máquina", ficha_capitulo="Franja de capítulo")
    return out


def descartadas():
    """{id: nombre} de las que no le gustan al usuario: se muestran desmarcadas y no se pueden encender desde la página."""
    import agregar_planos
    nombre = {i: n for n, i, _ in agregar_planos.NUEVOS}
    nombre["#21"] = "Diorama de Papel"
    return {i: nombre.get(i, i) for i in sorted(agregar_planos.DESCARTADOS)}


def apagadas(arco):
    if not arco or not CONFIG.exists():
        return set()
    return set(json.loads(CONFIG.read_text(encoding="utf-8")).get(str(arco), []))


def guardar(encendidas):
    """encendidas: {arco: {ids marcados}}"""
    todos = set(nombres())
    CONFIG.parent.mkdir(exist_ok=True)
    CONFIG.write_text(json.dumps({a: sorted(todos - set(encendidas.get(a, ()))) for a in ARCOS}, ensure_ascii=False, indent=1), encoding="utf-8")


def arco_de(carpeta):
    c = pathlib.Path(carpeta)
    f = c / "05-montaje" / "arco.txt"
    if f.exists():
        return f.read_text().strip()
    m = c / "metadata.json"
    return str(json.loads(m.read_text(encoding="utf-8")).get("arco") or "") if m.exists() else ""


def permitida(carpeta, aid):
    return aid not in apagadas(arco_de(carpeta))
