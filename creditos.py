#!/usr/bin/env python3
"""creditos.py <carpeta> — Créditos de las fotos web usadas en la línea de tiempo, para la descripción.
Lee el .json que fuentes_gratis.py deja junto a cada foto. Avisa de las fotos sin licencia conocida."""
import json, pathlib, re, sys

LIBRES = ("cc0", "public domain", "dominio público", "pd", "pexels", "pixabay")


def creditos(carpeta):
    """(bloque de texto para la descripción, fotos usadas sin licencia conocida)."""
    carpeta = pathlib.Path(carpeta)
    tl = carpeta / "05-montaje" / "timeline.json"
    if not tl.exists():
        return "", []
    lineas, sin_licencia, pruebas = [], [], []
    for seg in json.loads(tl.read_text(encoding="utf-8")).get("visual_timeline", []):
        img = seg.get("imagen")
        if not img or not img.startswith("web_candidatas/"):
            continue
        ficha = (carpeta / img).with_suffix(".json")
        d = json.loads(ficha.read_text(encoding="utf-8")) if ficha.exists() else {}
        lic = d.get("licencia", "")
        pruebas.append(f"{img} | {d.get('fuente', '?')} | {lic or 'SIN LICENCIA CONOCIDA'} | {d.get('autor', '')} | {d.get('pagina', '')}")
        if not lic:
            sin_licencia.append(img)
        elif not lic.lower().startswith(LIBRES):  # las libres no piden crédito
            linea = "• " + " — ".join(x for x in (d.get("titulo"), d.get("autor") or "autor no indicado", lic, d.get("pagina")) if x)
            if linea not in lineas:
                lineas.append(linea)
    # fotos libres bajadas de Wikimedia Commons (fotos_commons.py): su ficha .json está junto a la foto
    commons = {}
    for ficha in sorted((carpeta / "fotos_protagonista").glob("wm_*.json")):
        d = json.loads(ficha.read_text(encoding="utf-8"))
        lic = d.get("licencia", "")
        pruebas.append(f"fotos_protagonista/{ficha.stem}.jpg | {d.get('fuente', '?')} | {lic or 'SIN LICENCIA CONOCIDA'} | {d.get('autor', '')} | {d.get('pagina', '')}")
        if not lic:
            sin_licencia.append(f"fotos_protagonista/{ficha.stem}.jpg")
        elif not lic.lower().startswith(LIBRES):
            commons.setdefault(d.get("categoria", ""), set()).add(f"{re.sub(r'<[^>]+>', '', d.get('autor') or 'autor no indicado').strip()} ({lic})")
    for cat, autores in commons.items():  # una línea por categoría: la descripción de YouTube tiene tope de 5000 caracteres
        lineas.append("• Fotos de Wikimedia Commons: " + "; ".join(sorted(autores))
                      + (f". Archivos: https://commons.wikimedia.org/wiki/{cat}" if cat else ""))
    if pruebas:  # prueba de licencias, por si llega un reclamo
        (carpeta / "licencias.txt").write_text("\n".join(sorted(set(pruebas))) + "\n", encoding="utf-8")
    bloque = "Créditos de imágenes (recortadas y animadas):\n" + "\n".join(lineas) if lineas else ""
    return bloque, sorted(set(sin_licencia))


def con_creditos(descripcion, carpeta, limite=5000):
    """La descripción con los créditos al final, sin pasar del límite de YouTube."""
    bloque, _ = creditos(carpeta)
    if not bloque or bloque in descripcion:
        return descripcion
    return descripcion[:limite - len(bloque) - 2].rstrip() + "\n\n" + bloque


if __name__ == "__main__":
    bloque, sin = creditos(sys.argv[1])
    print(bloque or "Ninguna foto usada pide crédito.")
    if sin:
        print(f"\n⚠️  {len(sin)} fotos usadas sin licencia conocida (pueden tener dueño):")
        print("\n".join("  " + x for x in sin))
