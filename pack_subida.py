#!/usr/bin/env python3
"""pack_subida.py — Deja en la carpeta del video el pack de subida (upload_pack.json + upload_pack.md): título, descripción
con capítulos y créditos, tags y comentario fijado. Si ya hay uno, no lo toca.
  python3 pack_subida.py <carpeta>"""
import json, pathlib, shutil, subprocess, sys, time

from creditos import con_creditos

CEREBRO = pathlib.Path.home() / "Downloads" / "MY SEGUNDO CEREBRO" / "RAW"

PEDIDO = """Eres quien prepara la subida a YouTube de un video en español. Devuelve SOLO un JSON válido, sin nada más, con:
"titulo" (máx. 100 caracteres, con el nombre del personaje, sin prometer nada que el guion no cuente),
"descripcion" (texto plano sin markdown: 2 párrafos, luego "Capítulos:" con líneas "m:ss Nombre" empezando en 0:00, y una línea final que invite a suscribirse),
"tags" (lista de 10 a 15), "comentario_fijado" (una pregunta corta con un emoji).
Reglas: solo datos que estén en el guion; lo no probado se dice «se rumora» o «se le atribuye»; si la persona está viva usa «es», si murió «fue»;
no narres la investigación. Los capítulos salen de los tiempos del guion de abajo.

"""


def guion_con_tiempos(c):
    """El SRT resumido a una línea cada ~20 s con su minuto; sin SRT, el guion a secas."""
    srt = next(iter(sorted(c.glob("*.srt"), key=lambda f: f.stem != c.name)), None)
    if not srt:
        txt = c / f"{c.name}.txt"
        return txt.read_text(encoding="utf-8") if txt.exists() else ""
    lineas, ultimo = [], -99
    for bloque in srt.read_text(encoding="utf-8").strip().split("\n\n"):
        p = bloque.splitlines()
        if len(p) < 3:
            continue
        h, m, s = p[1].split(" ")[0].split(",")[0].split(":")
        seg = int(h) * 3600 + int(m) * 60 + int(s)
        if seg - ultimo >= 20:
            lineas.append(f"[{seg // 60}:{seg % 60:02d}]")
            ultimo = seg
        lineas.append(" ".join(p[2:]))
    return " ".join(lineas)


def leer(carpeta):
    f = pathlib.Path(carpeta) / "upload_pack.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    except ValueError:
        return None


def generar(carpeta):
    c = pathlib.Path(carpeta).resolve()
    if leer(c):
        return leer(c)
    guion = guion_con_tiempos(c)
    if not guion:
        raise RuntimeError("no hay guion ni subtítulos para armar el pack")
    r = subprocess.run(["claude", "-p", "--model", "sonnet", "--strict-mcp-config", "--setting-sources", "", "--tools", ""],
                       input=PEDIDO + "GUION:\n" + guion, capture_output=True, text=True, timeout=600, cwd=c)
    try:
        pack = json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])
        pack["titulo"], pack["descripcion"], pack["tags"] = pack["titulo"].strip()[:100], pack["descripcion"].strip(), list(pack["tags"])
        try:      # el título que el usuario aprobó en el paso 3.1 manda sobre el de la IA
            aprobado = json.loads((c / "metadata.json").read_text(encoding="utf-8")).get("titulo", "").strip()
            if aprobado:
                pack["titulo"] = aprobado[:100]
        except (OSError, ValueError):
            pass
    except (ValueError, KeyError, AttributeError, TypeError):
        raise RuntimeError("la IA no devolvió un pack válido: " + (r.stdout or r.stderr).strip()[:150])
    pack["descripcion"] = con_creditos(pack["descripcion"], c)
    import ficcion
    if ficcion.es(c):
        pack["descripcion"] = ficcion.DESCRIPCION + "\n\n" + pack["descripcion"]
    pack["estado"] = "Pack listo. NO se ha subido."
    md = (f"# Pack de subida — {c.name}\n\n## Título\n{pack['titulo']}\n\n## Descripción\n{pack['descripcion']}\n\n"
          f"## Tags\n{', '.join(pack['tags'])}\n\n## Comentario fijado\n{pack.get('comentario_fijado', '')}\n")
    for nombre, texto in (("upload_pack.json", json.dumps(pack, ensure_ascii=False, indent=2)), ("upload_pack.md", md)):
        destino = c / nombre
        if destino.exists():      # uno dañado: se aparta, no se borra
            subprocess.run(["chflags", "nouchg", str(destino)])
            destino.rename(c / f"{nombre}.anterior-{int(time.time())}")
        destino.write_text(texto, encoding="utf-8")
        if shutil.which("chflags"):
            subprocess.run(["chflags", "uchg", str(destino)])
    if CEREBRO.is_dir() and not (c / "05-montaje" / "prueba_cola").exists():
        copia = CEREBRO / f"{time.strftime('%Y-%m-%d')}-pack-subida-{c.name}.md"
        if not copia.exists():
            copia.write_text(md, encoding="utf-8")
    return pack


if __name__ == "__main__":
    print(json.dumps(generar(sys.argv[1]), ensure_ascii=False, indent=2))
