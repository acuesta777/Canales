#!/usr/bin/env python3
"""Huecos sin buen clip: busca una imagen en la web (Brave), elige la que mejor encaja con lo narrado (CLIP)
y la anima con zoompan. Solo se usa si gana al mejor clip del video por un margen."""
import json, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from buscar_imagenes import brave_search, score_result, download, get_key
from clip_semantico import puntuar_imagenes
from zoompan_clip import make_zoompan

UMBRAL = 0.20   # el mejor clip del video queda por debajo: se intenta con una imagen web
MARGEN = 0.03   # la imagen web debe ganarle al clip por esto
VACIAS = set("""de la el los las un una unos unas y o a en con por para que se su sus lo le les al del es era fue
ser son como mas pero sin sobre entre cuando donde este esta eso esto todo toda todos ya muy mi me te nos ha han
había tenía hay más también porque hasta desde cada solo sólo aunque luego ese esa""".split())


MINUS = {"de", "del", "la", "los", "las", "el", "y", "en"}


def entidades(texto, nombre):
    """Nombres propios del texto (lugares, equipos, personas, instituciones), tal como se buscarían en la web.
    Une palabras con mayúscula y sus conectores ("Indios de Cleveland"); ignora el inicio de frase y al protagonista."""
    propias = set((nombre.lower().split()[:-1] or nombre.lower().split()))     # el apellido se queda: «Hugo Chávez» es otra persona
    out = []
    for m in re.finditer(r"(?<![\wáéíóúñ])[A-ZÁÉÍÓÚÑ][\wáéíóúñ]{2,}(?:\s+(?:(?:de|del|la|los|las|y)\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)*", texto):
        ini = texto[:m.start()].rstrip()
        if not ini or ini[-1] in ".!?¿¡":  # empieza una frase: la mayúscula no dice nada
            primera = m.group(0).split()
            if len(primera) == 1:
                continue
        pal = [w for w in m.group(0).split() if w.lower() not in propias]
        frase = " ".join(pal).strip()
        if len(frase) > 3 and frase.lower() not in MINUS and frase not in out:
            out.append(frase)
    return out


def consulta(nombre, texto):
    """Si se habla del personaje, se busca solo su nombre completo; si es un lugar u objeto, sin el nombre."""
    pila = nombre.split()[:-1] or nombre.split()          # nombres de pila: el apellido solo puede ser un familiar
    alusion = r"\b(ella|es hij[oa] de|mujer más rica|hombre más rico|su (?:fortuna|patrimonio|historial|carrera|vida))\b"   # hablan de él sin nombrarlo
    if re.search(alusion, texto, re.I) or any(re.search(rf"\b{re.escape(p)}\b", texto, re.I) for p in pila):
        return nombre
    ents = entidades(texto, nombre)
    if ents:
        return " ".join(ents[:2])
    return nombre


MAX_BUSQUEDAS = 12  # tope por video: cada búsqueda en Brave gasta créditos


def es_concreto(texto, nombre):
    """Solo se busca en la web si el hueco nombra algo que se pueda mostrar: un lugar, una persona, un equipo,
    una institución."""
    return bool(entidades(texto, nombre))


def completar(carpeta, textos, puntajes, nombre, plan=None):
    carpeta = pathlib.Path(carpeta)
    cand, destino = carpeta / "web_candidatas", carpeta / "clips" / "fotos"
    cand.mkdir(exist_ok=True); destino.mkdir(parents=True, exist_ok=True)
    key, pedidos, huecos, busquedas = get_key(), [], [], 0
    for j, (t, p) in enumerate(zip(textos, puntajes)):
        if (plan[j] != "yt" if plan and j < len(plan) else j % 4 != 0) or not t or max(p.values()) >= UMBRAL or not es_concreto(t, nombre):  # j%4==0: turno de clip YT en armar_relleno
            continue
        rutas = sorted(cand.glob(f"s{j:04d}_*.jpg"))
        if not rutas:
            if busquedas >= MAX_BUSQUEDAS:
                continue
            busquedas += 1
            try:
                import identidad
                que = consulta(nombre, t)
                suya = identidad.ficha(carpeta) if que == nombre else None      # el protagonista: con apodo y oficio, y sin tocayos
                res = [r for r in brave_search(identidad.completo(suya) if suya else que, key, 30) if score_result(r) >= 0
                       and (not suya or identidad.es_de_el(suya, r.get("title"), r.get("url")))][:6]
            except Exception as e:
                print(f"  ⚠ Brave falló en hueco {j}: {str(e)[:80]}"); continue
            for k, r in enumerate(res):
                try:
                    download(r["properties"]["url"], cand / f"s{j:04d}_{k}.jpg")
                except Exception:
                    pass
            rutas = sorted(cand.glob(f"s{j:04d}_*.jpg"))
            time.sleep(1.1)
        if rutas:
            pedidos.append(dict(texto=t, rutas=[str(r) for r in rutas])); huecos.append((j, rutas, max(p.values())))
    usados = {}
    if pedidos:
        import validar_fotos
        vistas = [validar_fotos.huella(carpeta / s["imagen"]) for s in json.loads((carpeta / "05-montaje" / "timeline.json").read_text())["visual_timeline"]
                  if s.get("type") in ("imagen_web", "imagen_real_x") and s.get("imagen") and (carpeta / s["imagen"]).exists()]
        items = [(r, consulta(nombre, p["texto"]), p["texto"]) for p in pedidos for r in p["rutas"]]
        sirve = {str(i[0]): ok for i, ok in zip(items, validar_fotos.juzgar(carpeta, items))}
        for (j, rutas, mejor_clip), fila in zip(huecos, puntuar_imagenes(pedidos)):
            from PIL import Image
            for idx in sorted(range(len(fila)), key=lambda i: -fila[i]):
                w, h = Image.open(rutas[idx]).size
                if fila[idx] < mejor_clip + MARGEN:
                    break
                if not sirve.get(str(rutas[idx])) or validar_fotos.parecida(validar_fotos.huella(rutas[idx]), vistas):
                    continue
                if w >= h and w >= 800 and h >= 600:
                    sal = destino / f"web_{j:04d}.mp4"
                    if sal.exists() or make_zoompan(rutas[idx], sal, 5.0, direction="down"):
                        usados[j] = sal.name
                        vistas.append(validar_fotos.huella(rutas[idx]))
                    break
    for n, j in enumerate(sorted(usados)):  # tope: la web toma la mitad; en el resto queda el mejor clip de YT
        if n % 2:
            del usados[j]
    print(f"  Web: {len(usados)} huecos con imagen buscada ({len(huecos)} intentados)")
    return usados
