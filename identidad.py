#!/usr/bin/env python3
"""QUIÉN es el protagonista: nombre + apodo + oficio, para que ninguna búsqueda traiga a un tocayo (Roberto Carlos el cantante / el futbolista).
Vale para todos los videos. Se averigua una vez con el guion y queda en 05-montaje/identidad.json (se puede corregir a mano ahí).
  quien(carpeta)            → «José Luis Rodríguez El Puma el cantante»: lo que se escribe en TODA búsqueda suya o de su familia
  es_de_el(ficha, texto)    → ¿ese título o esa página habla de él y no de un tocayo?
Uso: python3 identidad.py <carpeta>"""
import json, pathlib, re, sys, threading, unicodedata, urllib.parse

_candado = threading.Lock()


def llano(t):
    t = unicodedata.normalize("NFKD", urllib.parse.unquote(str(t or "")).lower())
    return " " + re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip() + " "


def averiguar(nombre, titulo="", texto=""):
    """Pregunta a Claude. Lanza error si no responde."""
    import escritor_guion
    r = escritor_guion.claude(
        "Di quién es el protagonista de este video, para buscar sus fotos y videos en internet sin confundirlo con otra persona que se llame igual. JSON:\n"
        '{"apodo": "el nombre artístico o apodo con que TODOS lo conocen, el que usa el título, el guion o la prensa, con su artículo («El Puma»); vacío si no tiene o si es igual al nombre", '
        '"oficio": "su oficio principal con artículo: el cantante, la actriz, el beisbolista, el nadador, el político…", '
        '"pistas": ["6 a 12 palabras sueltas que saldrían en una noticia sobre él y no sobre un tocayo: oficio y sinónimos, disciplina, grupo o equipo, programa"], '
        '"tocayo": "SOLO si existe de verdad otro famoso con ese mismo nombre: quién es («Roberto Carlos da Silva, futbolista del Real Madrid»); si no te consta, vacío", '
        '"tocayos": ["2 a 5 palabras que delatan a ESE tocayo y nunca saldrían hablando del protagonista («futbolista», «real madrid»); lista vacía si no hay tocayo"], '
        '"videos": ["4 búsquedas cortas de YouTube, SIN su nombre, para verlo en acción según su oficio: cantante → «en vivo», «concierto»; futbolista → «goles», «mejores jugadas»; político → «discurso», «entrevista»"]}\n\n'
        f"NOMBRE: {nombre}\nTÍTULO: {titulo}\nGUION:\n{texto[:6000]}", "Respondes solo JSON válido, en español.", 180)
    d = json.loads(r[r.index("{"):r.rindex("}") + 1])
    if not str(d.get("tocayo") or "").strip():
        d["tocayos"] = []
    return {"nombre": nombre, "tocayo": str(d.get("tocayo") or "").strip(), "apodo": str(d.get("apodo") or "").strip(), "oficio": str(d.get("oficio") or "").strip(),
            **{k: [str(x).strip() for x in d.get(k) or [] if str(x).strip()] for k in ("pistas", "tocayos", "videos")}}


def ficha(carpeta):
    from generar_clips_remotion import _nombre_personaje
    carpeta = pathlib.Path(carpeta).resolve()
    nombre, f = _nombre_personaje(carpeta).strip(), carpeta / "05-montaje" / "identidad.json"
    with _candado:
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("nombre") == nombre:
                return d
        meta = json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")) if (carpeta / "metadata.json").exists() else {}
        guion = carpeta / f"{carpeta.name}.txt"
        texto = guion.read_text(encoding="utf-8") if guion.exists() else ""
        titulo = f"{meta.get('titulo', '')} {meta.get('pregunta', '')}"
        try:
            d = averiguar(nombre, titulo, texto)
        except Exception as e:      # sin guardar: la próxima vez se vuelve a preguntar
            print(f"  ⚠ no se pudo averiguar apodo y oficio de {nombre} ({str(e)[:80]}): se usa solo lo que dice el guion")
            import personas_reales
            mote = next((a for a in personas_reales._alias(texto.splitlines(), nombre) if llano(a) in llano(titulo)), "")
            return {"nombre": nombre, "apodo": mote, "oficio": "", "pistas": [], "tocayos": [], "videos": []}
        if llano(d["apodo"]) in llano(nombre):
            d["apodo"] = ""
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  Protagonista: {d['nombre']} · {d['apodo'] or 'sin apodo'} · {d['oficio']}")
        return d


def completo(d):
    return " ".join(x for x in (d["nombre"], d["apodo"], d["oficio"]) if x)


def quien(carpeta):
    return completo(ficha(carpeta))


def es_de_el(d, *textos):
    """Lo nombra por su apodo, o por su nombre completo con algo de su oficio; y no lleva señas de un tocayo."""
    t = llano(" ".join(map(str, textos)))
    if any(llano(x) in t for x in d["tocayos"]):
        return False
    pila = [w for w in llano(d["nombre"]).split() if len(w) > 2]
    suyas = sum(f" {w} " in t for w in pila)
    if d["apodo"]:
        if not d["tocayos"] and llano(d["apodo"]) in t:
            return True
        if f" {llano(d['apodo']).split()[-1]} " in t and suyas >= (2 if len(pila) <= 2 else 1):      # «El Rey» solo no dice nada: con su nombre, sí
            return True
    if llano(d["nombre"]) not in t:
        return False
    return not d["tocayos"] or any(llano(p) in t for p in [*d["pistas"], *d["oficio"].split()[-1:]])      # sin tocayo famoso, el nombre completo basta


if __name__ == "__main__":
    print(json.dumps(ficha(sys.argv[1]), ensure_ascii=False, indent=1), "\n→", quien(sys.argv[1]))
