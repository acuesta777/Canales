#!/usr/bin/env python3
"""Validador de fotos web. Corre SIEMPRE antes de animarlas (agregar_imagenes y web_relleno).
1) Si la búsqueda es el personaje → foto de la carpeta del usuario (fotos_protagonista / imagenes_reales).
2) Sin repetidas (huella visual). 3) Sin malas: Claude mira la hoja de contactos.
Si un momento se queda sin foto válida, la tarjeta se quita y el relleno pone clip de YT."""
import hashlib, json, pathlib, re, subprocess, tempfile
from PIL import Image, ImageDraw, ImageOps

EXT = {".jpg", ".jpeg", ".png", ".webp"}


def huella(ruta):
    im = ImageOps.grayscale(Image.open(ruta)).resize((9, 8))
    p = list(im.getdata())
    return sum(1 << i for i, (y, x) in enumerate((y, x) for y in range(8) for x in range(8)) if p[y * 9 + x] > p[y * 9 + x + 1])


def parecida(h, usadas):
    return any(bin(h ^ u).count("1") <= 8 for u in usadas)


def mias(carpeta):
    return sorted(p for d in ("fotos_protagonista", "imagenes_reales") for p in (carpeta / d).glob("*") if p.suffix.lower() in EXT)


def juzgar(carpeta, items):
    """items = [(ruta, búsqueda, narración)] -> [True/False]. Con memoria en 05-montaje/fotos_validadas.json."""
    memo_p = carpeta / "05-montaje" / "fotos_validadas.json"
    memo = json.loads(memo_p.read_text()) if memo_p.exists() else {}
    claves = [f"{hashlib.md5(pathlib.Path(r).read_bytes()).hexdigest()}|{q}|v2" for r, q, _ in items]
    nuevos = [i for i, k in enumerate(claves) if k not in memo]
    import threading
    from concurrent.futures import ThreadPoolExecutor
    candado = threading.Lock()

    def mirar(lote):
        with tempfile.TemporaryDirectory() as d:
            hoja = Image.new("RGB", (1600, 330 * ((len(lote) + 3) // 4)), "black")
            lapiz = ImageDraw.Draw(hoja)
            for n, i in enumerate(lote):
                im = Image.open(items[i][0]).convert("RGB"); im.thumbnail((400, 300))
                x, y = n % 4 * 400, n // 4 * 330
                hoja.paste(im, (x, y + 30)); lapiz.text((x + 6, y + 6), f"#{n + 1}", fill="yellow", font_size=20)
            ruta = pathlib.Path(d) / "hoja.jpg"
            hoja.save(ruta, quality=85)
            pide = (f"Lee la imagen {ruta}. Son fotos numeradas para un video documental. Di cuáles SIRVEN. Rechaza: la que no tiene que ver "
                    "con su búsqueda o su narración (p. ej. un equipo deportivo o un letrero cualquiera), texto o logotipo suelto, captura "
                    "de pantalla, marca de agua grande, borrosa o ilegible, y la que según su origen (título de la página) es de OTRA persona con el mismo nombre. No intentes reconocer a nadie por la cara. "
                    "Si la búsqueda es una COSA y no una persona ni un lugar, sé estricto: solo sirve si quien la ve un segundo, sin leer nada, entiende qué cosa es. "
                    "Rechaza la caja, el empaque o el anuncio de una marca, el producto de tienda o catálogo sobre fondo blanco, el folleto, la infografía y el gráfico con texto.\n"
                    'Responde SOLO un JSON: {"1": true, "2": false}\n\n'
                    + "\n".join(f"#{n + 1} búsqueda: {items[i][1]} | narración: {items[i][2][:160]} | origen: {origen(items[i][0])[0][:110] or 'sin título'}" for n, i in enumerate(lote)))
            r = subprocess.run(["claude", "-p", "--model", "sonnet", "--strict-mcp-config", "--setting-sources", "", "--tools", "Read",
                                "--allowedTools", "Read", "--add-dir", d], input=pide, capture_output=True, text=True, timeout=600, cwd=d)
            m = re.search(r"\{[^{}]*\}", r.stdout, re.S)
            if not m:
                raise RuntimeError(f"el validador de fotos no respondió: {(r.stdout or r.stderr)[:200]}")
            with candado:
                for n, ok in json.loads(m.group(0)).items():
                    if 0 < int(n) <= len(lote):
                        memo[claves[lote[int(n) - 1]]] = bool(ok)
                memo_p.write_text(json.dumps(memo, indent=1))

    with ThreadPoolExecutor(4) as ex:      # cada hoja de 12 fotos es una espera de red: 4 a la vez
        list(ex.map(mirar, [nuevos[i:i + 12] for i in range(0, len(nuevos), 12)]))
    return [memo.get(k, False) for k in claves]


from identidad import llano as _llano


def _tramo(carpeta, s):
    f = carpeta / "05-montaje" / "tramos.json"
    if not f.exists():
        return {}
    return next((t for t in json.loads(f.read_text(encoding="utf-8")) if abs(t["inicio"] - s["start_seconds"]) < 0.6), {})


def es_cosa(carpeta, s):
    return _tramo(carpeta, s).get("que") == "cosa"


PARENTESCO = r"hij[oa]s?|herman[oa]s?|madre|padre|mama|papa|espos[oa]s?|novi[oa]s?|pareja|amante|niet[oa]s?|sobrin[oa]s?|ti[oa]s?|prim[oa]s?|abuel[oa]s?|suegr[oa]s?|cunad[oa]s?|viud[oa]"


def nombres_propios(termino, ficha):
    """Nombres con mayúscula que no son del protagonista: «Oswaldo José Luis Rodríguez» → {oswaldo}; «madre del joven» → {} (no dice quién es)."""
    import identidad
    suyo = set(_llano(identidad.completo(ficha)).split())
    return {n for w in re.findall(r"[^\W\d_]+", str(termino or "")) if w[0].isupper() and not w.isupper() and len(w) > 2
            for n in _llano(w).split() if n not in suyo and not re.fullmatch(PARENTESCO + "|relacion|familia|foto", n)}


def _familiares(carpeta, ficha):
    """{nombre propio: búsqueda con su parentesco, o ""} de los familiares que la línea de tiempo reconoció en algún momento del video."""
    f, out = carpeta / "05-montaje" / "tramos.json", {}
    for t in json.loads(f.read_text(encoding="utf-8")) if f.exists() else []:
        if t.get("que") == "persona" and t.get("persona") == "familiar":
            q = t.get("busqueda", "")
            propios = nombres_propios(q, ficha)
            for n in propios:      # «Oswaldo hermano de…» dice qué es Oswaldo; «madre de Juan José…» no dice qué es Juan José
                if not out.get(n):
                    out[n] = q if len(propios) == 1 and re.search(rf" {n} .*?({PARENTESCO}) de ", _llano(q)) else ""
    return out


def tipo_persona(carpeta, s):
    """«familiar», «otra» o "" (una cosa, un lugar o el protagonista), según lo que marcó la línea de tiempo. Quien es familiar en un momento
    lo es en todos: la IA marcaba a Oswaldo «familiar» una vez y «otra» la siguiente, y ahí se colaba un tocayo."""
    import identidad
    t = _tramo(carpeta, s)
    tipo = t.get("persona", "") if t.get("que") == "persona" and t.get("persona") in ("familiar", "otra") else ""
    if tipo == "otra":
        ficha = identidad.ficha(carpeta)
        propios = nombres_propios(t.get("busqueda") or s.get("busqueda", ""), ficha)
        if propios and propios <= set(_familiares(carpeta, ficha)):
            return "familiar"
    return tipo


def con_contexto(termino, tipo, ficha):
    """Un familiar nunca se busca solo por su nombre: «Juan José Rodríguez» trae a cualquiera; va con el parentesco y con el protagonista
    completo: «Juan José hijo de José Luis Rodríguez El Puma el cantante». El protagonista, igual: nombre, apodo y oficio."""
    import identidad
    if tipo == "protagonista":
        return identidad.completo(ficha)
    if tipo == "otra" and len(nombres_propios(termino, ficha)) < 2:      # solo un nombre de pila, o ninguno («madre del joven»): sin el protagonista sale cualquiera
        falta = [x for x in (ficha["nombre"], ficha["apodo"], ficha["oficio"]) if x and _llano(x) not in _llano(termino)]
        return " ".join([termino, *falta])
    if tipo != "familiar":
        return termino
    if _llano(ficha["nombre"]) not in _llano(termino):
        termino += f" {'' if re.search(r'(hij|herman|madre|padre|espos|novi|pareja|niet|sobrin)[a-z]*( de)?$', _llano(termino).strip()) else 'familia '}de {ficha['nombre']}".replace(" de de ", " de ")
    for x in (ficha["apodo"], ficha["oficio"]):
        if x and _llano(x) not in _llano(termino):
            termino += f" {x}"
    return termino


def exigencia(termino, tipo, ficha):
    """Prueba (título, página) → ¿esa página habla de ESTA persona? Un familiar: tiene que nombrar al protagonista Y al familiar. None = no se exige nada."""
    import identidad
    if tipo == "protagonista":
        return lambda titulo, pagina: identidad.es_de_el(ficha, titulo, pagina)
    if tipo not in ("familiar", "otra"):
        return None
    suyo = set(_llano(identidad.completo(ficha)).split()) | {"de", "del", "la", "el", "los", "las", "y", "su", "con", "familia", "relacion", "foto"}
    propias = [w for w in _llano(termino).split() if w not in suyo and len(w) > 2]
    nombres = nombres_propios(termino, ficha)

    def ok(titulo, pagina):
        t = _llano(f"{titulo} {pagina}")
        nombra = [w for w in propias if re.search(rf" {w}(s|es)? ", t)]
        if tipo == "otra":
            if len(nombres) >= 2:      # nombre y apellido propios
                return all(re.search(rf" {n} ", t) for n in nombres) and (len(nombra) == len(propias) or identidad.es_de_el(ficha, titulo, pagina))
            return bool(propias) and len(nombra) == len(propias) and identidad.es_de_el(ficha, titulo, pagina)      # si no, la página tiene que hablar también del protagonista
        return identidad.es_de_el(ficha, titulo, pagina) and (bool(nombra) or not propias)
    return ok


def origen(ruta):
    """(título, página) de donde salió una foto bajada."""
    f = pathlib.Path(ruta).with_suffix(".json")
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d.get("titulo", ""), d.get("pagina", "")
    except (OSError, ValueError):
        return "", ""


def unir_busquedas(carpeta, terminos, nombre, completo=""):
    """{término: término común}. La misma persona o cosa dicha de varias formas («Juan José hijo de…», «Juan José Rodríguez») se busca UNA vez.
    Claude agrupa; queda en 05-montaje/busquedas_web.json. Si no responde, cada término va por su cuenta."""
    f = carpeta / "05-montaje" / "busquedas_web.json"
    mapa = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    faltan = sorted({t for t in terminos if t not in mapa and t != nombre})
    if len(faltan) > 1:
        pide = (f"Video documental sobre {nombre}. Estos son términos para buscar fotos. Agrupa los que piden LO MISMO (la misma persona, el mismo objeto o lugar) "
                "y da a cada uno el término de búsqueda común: corto, con nombre completo si se sabe. "
                f"De un FAMILIAR el término común SIEMPRE lleva su nombre, el parentesco y al protagonista: «Nombre del familiar + hijo/hija/hermano… de {completo or nombre}». "
                "NUNCA juntes personas distintas (madre, hijo, hija y hermano son personas distintas); "
                "un término con dos personas va aparte. Si dudas, deja el término como está. Nunca uses solo el nombre del protagonista para otra persona.\n"
                "Responde SOLO un JSON {término original: término común} con TODOS los términos.\n\n"
                + json.dumps(sorted(set(faltan) | set(mapa.values())), ensure_ascii=False))
        try:
            r = subprocess.run(["claude", "-p", "--model", "sonnet", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                                "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=180)
            nuevo = json.loads(re.search(r"\{.*\}", r.stdout, re.S).group(0))
            for t in faltan:
                v = str(nuevo.get(t) or "").strip()
                mapa[t] = v if v and v.lower() != nombre.lower() else t
            f.write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e:
            print(f"  ⚠ no se pudieron juntar las búsquedas repetidas ({str(e)[:80]}): va cada una por su cuenta")
    return mapa


def compartir(carpeta, webs, nombre, todas=False):
    """Las tarjetas que piden lo mismo usan las mismas candidatas (mismo prefijo). Un video con fotos ya bajadas conserva las suyas."""
    import agregar_imagenes as ag
    cand = carpeta / "web_candidatas"
    nuevas = [s for s in webs if todas or (s.get("busqueda") != nombre or not mias(carpeta)) and not s.get("cand") and not list(cand.glob(f"i{s['segment_id']}_?.jpg"))]
    import identidad
    ficha = identidad.ficha(carpeta) if nuevas else {}
    parientes = _familiares(carpeta, ficha) if nuevas else {}
    for s in nuevas:      # «Oswaldo José Luis Rodríguez» → «Oswaldo hermano de José Luis Rodríguez», que es como lo dijo el guion en otro momento
        propios = nombres_propios(s["busqueda"], ficha)
        if len(propios) == 1 and tipo_persona(carpeta, s) and not re.search(rf" ({PARENTESCO}) ", _llano(s["busqueda"])):
            s["busqueda"] = parientes.get(next(iter(propios))) or s["busqueda"]
    mapa = unir_busquedas(carpeta, [s["busqueda"] for s in nuevas], nombre, identidad.completo(ficha) if nuevas else "")
    for s in nuevas:
        tipo = "protagonista" if s["busqueda"] == nombre else tipo_persona(carpeta, s)
        comun = con_contexto(mapa.get(s["busqueda"], s["busqueda"]), tipo, ficha)
        if tipo:
            s["persona"] = tipo
        s["busqueda"] = comun
        s["cand"] = "i" + str(10 ** 8 + int(hashlib.md5(comun.lower().encode()).hexdigest(), 16) % 10 ** 8)
    for s in webs:
        ag._prefijo(s)


def bajar(carpeta, webs, nombre):
    """Fotos gratis de cada búsqueda distinta, 6 búsquedas a la vez. Lo que piden varios momentos trae más fotos (hasta 10)."""
    import collections, fuentes_gratis
    from concurrent.futures import ThreadPoolExecutor
    cand = carpeta / "web_candidatas"
    cand.mkdir(exist_ok=True)
    import identidad
    ficha = identidad.ficha(carpeta)
    veces, uno = collections.Counter(s["cand"] for s in webs), {}
    for s in webs:
        if s.get("busqueda") != nombre and not list(cand.glob(f"{s['cand']}_?.jpg")) and not (cand / f"{s['cand']}_nada").exists():
            uno.setdefault(s["cand"], s)

    def traer(s):
        try:
            r = fuentes_gratis.buscar(s["busqueda"], cand, s["cand"], min(20 if s.get("persona") else 10, 5 + 2 * veces[s["cand"]]), personaje="" if s.get("mencion") else nombre,
                                      exige=exigencia(s["busqueda"], s.get("persona", ""), ficha))
            if not r:
                (cand / f"{s['cand']}_nada").touch()      # no se vuelve a buscar en este video
        except Exception as e:
            print(f"  ⚠ búsqueda web falló ({s.get('busqueda', '')[:40]}): {str(e)[:60]}")
    if uno:
        print(f"  {len(uno)} búsquedas para {len(webs)} momentos", flush=True)
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(traer, uno.values()))


def _brave_persona(carpeta, s, usadas):
    """Respaldo de pago para una persona nombrada: busca en Brave, Claude juzga y se queda la primera buena no repetida."""
    import agregar_imagenes as ag
    from buscar_imagenes import brave_search, score_result, download, get_key
    cand = carpeta / "web_candidatas"
    pre = ag._prefijo(s)
    import identidad
    exige = exigencia(s["busqueda"], s.get("persona", ""), identidad.ficha(carpeta))
    rutas = sorted(cand.glob(f"{pre}_b?.jpg"))
    if not rutas and (cand / f"{pre}_bnada").exists():      # ya se preguntó por esta persona y no hubo: no se gasta otro crédito
        return None
    if not rutas:
        try:
            res = [r for r in brave_search(s["busqueda"], get_key(), 40) if score_result(r) >= 0 and (not exige or exige(r.get("title"), r.get("url")))][:10]
        except Exception as e:
            print(f"  ⚠ Brave falló ({s['busqueda']}): {str(e)[:80]}"); return None
        def una(kr):
            try:
                download(kr[1]["properties"]["url"], cand / f"{pre}_b{kr[0]}.jpg")
                (cand / f"{pre}_b{kr[0]}.json").write_text(json.dumps(dict(fuente="brave", autor="", licencia="", pagina=kr[1].get("url", ""), titulo=kr[1].get("title", "")), ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(una, enumerate(res)))
        rutas = sorted(cand.glob(f"{pre}_b?.jpg"))
        if not rutas:
            (cand / f"{pre}_bnada").touch()
    rutas = [r for r in rutas if min(Image.open(r).size) >= 600]
    if not rutas:
        return None
    items = [(r, s["busqueda"], s.get("covers_text", "")) for r in rutas]
    for r, ok in zip(rutas, juzgar(carpeta, items)):
        if ok and not parecida(huella(r), usadas):
            s["fuente_imagen"] = "brave"
            return r
    return None


def validar(carpeta, tl, ensayo=False, brave=True):
    """Deja en cada tarjeta imagen_web una foto válida y no repetida, o quita la tarjeta.
    ensayo: solo adelanta el trabajo (fotos bajadas y juicios guardados) sobre una copia; no toca los clips."""
    from generar_clips_remotion import _nombre_personaje
    from clip_semantico import puntuar_imagenes
    carpeta = pathlib.Path(carpeta).resolve()
    nombre = _nombre_personaje(carpeta)
    webs = [s for s in tl["visual_timeline"] if s.get("type") == "imagen_web"]
    if not webs:
        return
    compartir(carpeta, webs, nombre)
    bajar(carpeta, webs, nombre)
    propias = mias(carpeta)
    import identidad
    ficha = identidad.ficha(carpeta)
    listas = []
    for s in webs:
        web = sorted((carpeta / "web_candidatas").glob(f"{s['cand']}_?.jpg"))
        if s.get("persona") in ("familiar", "otra"):      # también las bajadas antes: si su página no confirma quién es, no se usa
            exige = exigencia(s["busqueda"], s["persona"], ficha)
            web = [r for r in web if exige(*origen(r))]
        listas.append(propias if s.get("busqueda") == nombre and propias else web)
    opciones = {}
    for s, lista, puntos in zip(webs, listas, puntuar_imagenes([dict(texto=s["covers_text"], rutas=[str(r) for r in l]) for s, l in zip(webs, listas)])):
        opciones[id(s)] = [r for _, r in sorted(zip(puntos, lista), key=lambda x: -x[0])]
    usadas = [huella(carpeta / s["imagen"]) for s in tl["visual_timeline"]
              if s.get("type") == "imagen_real_x" and s.get("imagen")]
    # se miran las 3 que mejor van con la frase; las siguientes, solo para los momentos que se quedaron sin foto
    veredicto, elegida, huellas = {}, {}, {}
    marca = lambda r: huellas.setdefault(r, huella(r))
    while True:
        pide = {}
        for s in webs:
            if id(s) not in elegida:
                for r in [r for r in opciones[id(s)] if (r, s["busqueda"]) not in veredicto and not parecida(marca(r), usadas)][:3]:
                    pide.setdefault((r, s["busqueda"]), s.get("covers_text", ""))
        if pide:
            items = [(r, q, t) for (r, q), t in pide.items()]
            veredicto.update({(r, q): ok for (r, q, _), ok in zip(items, juzgar(carpeta, items))})
        for s in webs:
            if id(s) not in elegida:
                r = next((r for r in opciones[id(s)] if veredicto.get((r, s["busqueda"])) and not parecida(marca(r), usadas)), None)
                if r:
                    elegida[id(s)] = r
                    usadas.append(marca(r))
        if not pide:
            break
    quitar = []
    _quitar = (lambda f: None) if ensayo else (lambda f: f.unlink(missing_ok=True))
    for s in webs:
        buena = elegida.get(id(s))
        if not buena and s.get("busqueda") == nombre:        # reserva: otra foto de la carpeta, aunque encaje menos
            buena = next((r for r in propias if not parecida(huella(r), usadas)), None)
        sal = carpeta / "03-imagenes" / f"imagen_imagen_web_{s['segment_id']}.mp4"
        if not buena and es_cosa(carpeta, s):      # un objeto sin foto clara: se dice con letras grandes, no con una foto parecida
            import plano_texto
            if ensayo or plano_texto.convertir(carpeta, tl, s):
                _quitar(sal)
                continue
        if not buena and s.get("origen") == "personas_reales":
            # persona nombrada: la gratis no la halló → Brave (gasta créditos); si tampoco, foto del protagonista (nunca un clip cualquiera)
            buena = _brave_persona(carpeta, s, usadas) if brave else None
            if not buena:
                libre = next((r for r in propias if not parecida(huella(r), usadas)), None)
                if libre:
                    usadas.append(huella(libre)); _quitar(sal)
                    s.update(type="imagen_real_x", source="manual", imagen=str(libre.relative_to(carpeta)), fuente_imagen="carpeta",
                             ia_prompt=f"foto del protagonista (no se halló: {s.get('busqueda', '')})")
                    s.pop("clip_path", None)
                    print(f"  ↪ «{s.get('busqueda', '')}»: sin foto buena, va el protagonista")
                    continue
        if not buena:
            quitar.append(s); _quitar(sal); continue
        if id(s) not in elegida:
            usadas.append(huella(buena))
        rel = str(buena.relative_to(carpeta))
        if s.get("imagen") != rel:
            _quitar(sal); s.pop("clip_path", None)
            s["imagen"] = rel
            s["fuente_imagen"] = "carpeta" if buena in propias else s.get("fuente_imagen") or "gratis"
    tl["visual_timeline"] = [s for s in tl["visual_timeline"] if s not in quitar]
    print(f"Fotos web validadas: {len(webs) - len(quitar)} buenas, {len(quitar)} sin foto válida (van con clip de YT)")
