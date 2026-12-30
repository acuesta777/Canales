#!/usr/bin/env python3
"""
pasos.py — Control de la LISTA MAESTRA del pipeline. La lista vive en la skill (única fuente).

  python3 pasos.py iniciar <carpeta>   crea <carpeta>/PASOS.md (o añade pasos nuevos sin tocar lo marcado)
  python3 pasos.py estado  <carpeta>   muestra qué falta antes del render

Marcar: [x] hecho · [-] no aplica: motivo (el motivo es obligatorio). render.py llama a exigir().
"""
import pathlib, re, sys

SKILL = pathlib.Path.home() / ".claude" / "skills" / "pipeline" / "SKILL.md"
LINEA = re.compile(r"^- \[( |x|X|-)\] (.+?)\s*$")


def nombre(t: str) -> str:
    """Texto del paso sin su número, para que renumerar no borre lo marcado."""
    return re.sub(r"^\d+(\.\d+)?[a-z]?\s+", "", t)


def es_el_paso(marcado: str, paso: str) -> bool:
    """Mismo paso (con o sin nota al final). "Personaje" NO es "Personaje repetido…"."""
    a, b = nombre(marcado), nombre(paso)
    return a == b or (a.startswith(b) and a[len(b):].lstrip().startswith(("—", "<!--", "no aplica", "· no aplica")))


def lista_maestra() -> list:
    s = SKILL.read_text(encoding="utf-8")
    bloque = s.split("LISTA MAESTRA", 1)[1].split("\n---", 1)[0]
    return [m.group(2) for m in map(LINEA.match, bloque.splitlines()) if m]


def _base(texto: str) -> str:
    return texto.split(" — no aplica:")[0].split(" · no aplica:")[0].split(" no aplica:")[0].strip(" —·")


def leer(carpeta) -> list:
    p = pathlib.Path(carpeta) / "PASOS.md"
    if not p.exists():
        return []
    return [(m.group(1).lower(), m.group(2)) for m in map(LINEA.match, p.read_text(encoding="utf-8").splitlines()) if m]


def faltan(carpeta) -> list:
    """Pasos anteriores al render sin marcar, ausentes, o 'no aplica' sin motivo."""
    marcados = leer(carpeta)
    out = []
    for paso in lista_maestra():
        if "render" in nombre(paso).lower():   # el paso del render (p. ej. "Check list final en verde y render") no es requisito de sí mismo
            break
        fila = next(((m, t) for m, t in marcados if es_el_paso(t, paso)), None)
        if fila is None or fila[0] == " ":
            out.append(paso)
        elif fila[0] == "-" and not re.search(r"no aplica:\s*\S", fila[1]):
            out.append(paso + "  (marcado 'no aplica' sin motivo)")
    return out


def iniciar(carpeta):
    """Escribe PASOS.md agrupado como la skill, conservando lo ya marcado."""
    p = pathlib.Path(carpeta) / "PASOS.md"
    ya = leer(carpeta)
    bloque = SKILL.read_text(encoding="utf-8").split("LISTA MAESTRA", 1)[1].split("\n---", 1)[0]
    out, nuevas = ["# Pasos del video", "", "[x] hecho · [-] no aplica: motivo"], 0
    for linea in bloque.splitlines():
        if linea.startswith("### "):
            out += ["", linea]
            continue
        m = LINEA.match(linea)
        if not m:
            continue
        fila = next(((e, t) for e, t in ya if es_el_paso(t, m.group(2))), None)
        if fila:
            out.append(f"- [{fila[0]}] {m.group(2)}{nombre(fila[1])[len(nombre(m.group(2))):]}")
        else:
            out.append(f"- [ ] {m.group(2)}")
            nuevas += 1
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{p}: {nuevas} pasos sin marcar nuevos")


def exigir(carpeta, argv=()):
    """Sale con error si faltan pasos. --sin-pasos lo salta (solo si el usuario lo pide)."""
    if "--sin-pasos" in argv:
        print("⚠️  Control de pasos SALTADO (--sin-pasos)")
        return
    f = faltan(carpeta)
    if not f:
        print("✓ Lista de pasos completa")
        return
    print(f"\n⛔ RENDER BLOQUEADO — {len(f)} paso(s) sin marcar en {pathlib.Path(carpeta) / 'PASOS.md'}:")
    for x in f:
        print(f"   · {x}")
    print(f"\n   Crear/actualizar la lista: python3 pasos.py iniciar {carpeta}\n")
    sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("iniciar", "estado"):
        sys.exit(__doc__)
    if sys.argv[1] == "iniciar":
        iniciar(sys.argv[2])
    else:
        f = faltan(sys.argv[2])
        print("\n".join(f) if f else "completa")
