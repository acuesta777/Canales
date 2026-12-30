"""Mezcla del relleno (los huecos que no cubren Flow ni planos): qué % va en cada tipo.
Valor fijo por defecto en _config/mezcla_relleno.json; cada guion puede cambiarlo en
<carpeta>/05-montaje/mezcla_relleno.json (se edita desde la página de aprobación)."""
import json, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent
TIPOS = ("yt", "collage", "grande", "chica", "fotograma")
NOMBRES = {"yt": "Clip YT", "collage": "YT en collage", "grande": "Foto grande", "chica": "Foto con diseño", "fotograma": "Fotograma animado"}
DEFECTO = {"yt": 25, "collage": 25, "grande": 25, "chica": 25, "fotograma": 10}


def cargar(carpeta=None):
    m = dict(DEFECTO)
    propio = pathlib.Path(carpeta) / "05-montaje" / "mezcla_relleno.json" if carpeta else None
    if carpeta and not propio.exists():
        import estilos
        clonada = estilos.mezcla(carpeta)
    else:
        clonada = {}
    for f in (RAIZ / "_config" / "mezcla_relleno.json",
              pathlib.Path(carpeta) / "05-montaje" / "mezcla_relleno.json" if carpeta else None):
        if f and f.exists():
            m.update({k: float(v) for k, v in json.loads(f.read_text()).items() if k in TIPOS})
    m.update(clonada)
    return m


def guardar(carpeta, mezcla):
    f = pathlib.Path(carpeta) / "05-montaje" / "mezcla_relleno.json"
    f.write_text(json.dumps({k: float(mezcla.get(k, 0)) for k in TIPOS}, indent=1))


def horario(n, mezcla):
    """Tipo de cada casilla de relleno, repartido en el orden más parejo posible (sin rachas largas).
    Un tipo con 0 % no aparece; los porcentajes se normalizan, no hace falta que sumen 100."""
    peso = {t: max(float(mezcla.get(t, 0)), 0) for t in TIPOS}
    total = sum(peso.values()) or 1
    peso = {t: v / total for t, v in peso.items() if v > 0} or {"grande": 1.0}
    cuenta, out = {t: 0 for t in peso}, []
    for i in range(n):
        t = max(peso, key=lambda k: peso[k] * (i + 1) - cuenta[k])
        cuenta[t] += 1
        out.append(t)
    return out


def ajustar(mezcla, hay_yt, hay_grandes, hay_chicas):
    """Lo que no existe no se reparte: sin clips de YT, 0 % en clip y collage; sin fotos, 0 % en fotos."""
    m = {t: float(mezcla.get(t, 0)) for t in TIPOS}
    if not hay_yt:
        m["yt"] = m["collage"] = m["fotograma"] = 0
    if not hay_grandes and not hay_chicas:
        m["grande"] = m["chica"] = 0
    return m


def planeados(carpeta):
    """Antes de aprobar no hay archivos: nombres de lo que se VA a crear, para que la propuesta reserve sus huecos.
    Devuelve (clips_yt, fotos_grandes, fotos_diseño); cada lista sale vacía si no hay de dónde crearlo."""
    c = pathlib.Path(carpeta)
    m = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    hay_ref = m.get("referencia_mp4") or m.get("referencia_url") or m.get("url_referencia")
    yt = [f"pendiente_yt_{n:04d}.mp4" for n in range(400)] if hay_ref else []
    from variantes_foto import _fuentes
    g, ch = _fuentes(c.resolve())
    return yt, [f"foto_g_{n:04d}.mp4" for n in range(len(g))], [f"foto_{n:04d}.mp4" for n in range(len(ch))]


def disponible(carpeta):
    c = pathlib.Path(carpeta)
    yt = [f for f in (c / "clips").glob("*.mp4") if not f.name.startswith(("foto_", "source_", "collage_", "medida_"))]
    from variantes_foto import es_variante
    fotos = [f for f in [*(c / "clips").glob("foto_g_*.mp4"), *(c / "clips" / "fotos").glob("foto_*.mp4")] if not es_variante(f.name)]
    grandes = [f for f in fotos if f.name.startswith("foto_g_")]
    chicas = [f for f in fotos if not f.name.startswith("foto_g_")]
    plan = planeados(c)
    return len(yt) or len(plan[0]), len(grandes) or len(plan[1]), len(chicas) or len(plan[2])


def autodetectar(carpeta, forzar=False):
    """Mezcla propuesta según lo que hay en la carpeta. No pisa una mezcla que el usuario ya cambió (salvo forzar)."""
    f = pathlib.Path(carpeta) / "05-montaje" / "mezcla_relleno.json"
    n_yt, n_g, n_c = disponible(carpeta)
    base = cargar(carpeta)
    m = ajustar(base if not forzar and any(base.values()) else DEFECTO, n_yt >= 10, n_g > 0, n_c > 0)
    if forzar or not f.exists() or not any(json.loads(f.read_text()).values()):
        f.parent.mkdir(parents=True, exist_ok=True)
        guardar(carpeta, m)
    return m, dict(clips_yt=n_yt, fotos_grandes=n_g, fotos_diseno=n_c)
