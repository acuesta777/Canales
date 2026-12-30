"""El check list antidesmonetización sobre el borrador de «Crear video»: usa checklist_monetizacion.revisar, el mismo del pipeline."""
import json, pathlib, tempfile

import checklist_monetizacion

# necesitan la carpeta del video con estructura aprobada: los comprueba la sesión
DESPUES = {"Distinto de los videos anteriores": "se comprueba en la sesión, con la estructura aprobada",
           "Estructura distinta en este canal": "se comprueba en la sesión, con la estructura aprobada"}


def validador(c):
    """PASO 3 del pipeline (arcos 1 y 2): (cumple, detalle), o None si no aplica o no hay guion."""
    import contextlib, io, json, pathlib, re
    import validador_guion
    c = pathlib.Path(c)
    meta = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    if str(meta.get("arco", "")).split(" ")[0] not in ("1",) or not (c / f"{c.name}.txt").exists():
        return None
    minutos = 0
    for f in (pathlib.Path(__file__).resolve().parent / "config" / "proyectos").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        rel = (d.get("carpeta") or {}).get("rel")
        if rel and pathlib.Path(rel).name == c.name:
            minutos = int(d.get("estado", {}).get("minutos") or 0)
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        errores = validador_guion.validar(c, minutos * 930 or None)
    fallos = [re.sub(r"\x1b\[[0-9;]*m|✗", "", l).strip() for l in salida.getvalue().splitlines() if "✗" in l and "RECHAZADO" not in l]
    return not errores, "; ".join(fallos) or "aprobado"


def revisar_carpeta(c):
    """Sobre la carpeta real (ya con estructura aprobada) se comprueban también los puntos de historial."""
    filas = checklist_monetizacion.revisar(c, "guion")
    v = validador(c)
    if v:
        filas = list(filas) + [("Validador de guion del pipeline (arco narrativo, gancho, re-anzuelos)", v[0], v[1])]
    return [(p, bool(ok), str(d)) for p, ok, d in filas] + [("La voz no cambia a otra", None, "al grabar la voz"), ("Licencias de fotos guardadas", None, "antes del render")]


def revisar(guion, aporte, arco, personaje, opinion=True):
    """[(punto, True/False/None si toca después, detalle)]"""
    with tempfile.TemporaryDirectory() as tmp:
        c = pathlib.Path(tmp) / "riqueza" / "borrador"
        c.mkdir(parents=True)
        (c / "borrador.txt").write_text(guion + ("\n\n" + aporte if aporte else ""), encoding="utf-8")
        (c / "opinion.md").write_text(aporte, encoding="utf-8")
        (c / "metadata.json").write_text(json.dumps({"arco": arco.split(" ")[0], "personaje": personaje, "opinion": bool(opinion)}), encoding="utf-8")
        filas = checklist_monetizacion.revisar(c, "guion")
    out = [(p, None, DESPUES[p]) if p in DESPUES else (p, bool(ok), "apruébala abajo" if p.startswith("Tu opinión") and not aporte and opinion else str(d)) for p, ok, d in filas]
    return out + [("La voz no cambia a otra", None, "al grabar la voz"), ("Licencias de fotos guardadas", None, "antes del render")]
