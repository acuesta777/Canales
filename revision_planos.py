#!/usr/bin/env python3
"""revision_planos.py — último paso de ARMAR, antes del render: mira cada plano ya hecho y, si salió mal, lo cambia ahí mismo.

  python3 revision_planos.py <carpeta> --corregir     revisa y corrige (lo llama armar_todo.py)
  python3 revision_planos.py <carpeta>                solo mira los planos, sin cambiar nada
  python3 revision_planos.py <carpeta> video.mp4      solo mira un video ya renderizado

1. Un fotograma de cada card, sacado de su propio clip, más el letrero que irá encima.
2. Dos agentes miran todos los planos (uno la imagen, otro los textos); CLIP local encuentra las fotos que se repiten.
3. Otro agente comprueba cada marca en grande y en tres momentos: solo cuenta lo que él confirma.
4. Cada fallo confirmado se corrige con las mismas piezas del botón «Rechazar» del dashboard, y solo los planos cambiados se vuelven a mirar (hasta 2 vueltas).
Nunca frena el armado. Lo cambiado se guarda aparte (no se borra). Página: http://localhost:5097/revision · historial en config/revisiones/.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
HISTORIAL = RAIZ / "config" / "revisiones"
PARECIDO = 0.87      # parecido CLIP desde el que dos planos se comparan de cerca
TIPOS = {"cabeza": "✂️ Cabeza o cara cortada", "encimado": "🔠 Texto encimado", "texto": "🔤 Texto cortado o mal escrito", "rotulo": "🪪 Letrero de otra persona", "no_va": "🖼 La imagen no va con lo que se dice",
         "ajeno": "🏷 Logo o subtítulo de otro canal", "feo": "🌫 Borroso, vacío o deformado", "cerca": "🔁 Repetido muy seguido", "repetido": "🔁 Plano repetido", "automatico": "🤖 Lo vio el validador"}

REGLAS = """- "cabeza": a una persona en primer término le falta la frente, los ojos o media cara por el recorte. Una persona de espaldas, de lado o lejos NO cuenta.
- "encimado": una cifra, un rótulo o un título tapa o choca con OTRO texto. (Un número gigante sobre una foto es a propósito: NO cuenta.)
- "texto": una palabra se sale de la pantalla, quedó cortada o está pegada contra el borde de su papel o marco (sin aire arriba), o tiene una falta clara. Un texto que todavía se está escribiendo o apareciendo NO cuenta.
- "no_va": la imagen contradice o no tiene nada que ver con la narración (otro tema, otro lugar, un objeto absurdo). El protagonista o su familia de relleno SÍ vale en cualquier frase. Un lazo de luto o «Q.E.P.D.» solo cuenta si en la foto aparece únicamente el protagonista y está vivo; si la frase o la búsqueda es de la persona que murió, está bien.
- "ajeno": el logo, la marca de agua o los subtítulos de otro canal están PEGADOS encima de la imagen (por ejemplo, el logo de una tele en una esquina). Lo que forma parte de la escena NO cuenta: micrófonos, carteles, pantallas del escenario, el fondo de un evento.
- "rotulo": el letrero le pone a la persona de la foto un nombre o un dato que es de OTRA (por ejemplo, «edad al morir» sobre la foto de alguien que no es el que murió). Usa la frase y el origen del plano para saber de quién es cada cosa. Un letrero con el nombre, el parentesco («LA MADRE») o la edad de otra persona sobre una foto, un collage o un clip del protagonista SIEMPRE cuenta. Un titular de periódico o una frase que solo MENCIONA a otra persona no cuenta, salvo que haga creer que le pasó al protagonista (su muerte, su edad).
- "feo": casi vacío o negro, muy borroso, deformado, o con un hueco evidente donde iba una imagen."""


# dos lectores por hoja, cada uno con lo suyo: con uno solo para todo, en cada pasada se le escapaba algo distinto
MIRADAS = (("cabeza", "ajeno", "feo"), ("encimado", "texto", "rotulo", "no_va"))
_reglas = lambda tipos: "\n".join(l for l in REGLAS.splitlines() if l.split('"')[1] in tipos)


def mmss(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def _duracion(video):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]))


def planos(carpeta, video=None):
    """Las cards del dashboard, que son los planos del render en el mismo orden. -> [{n, ini, fin, origen, archivo, texto, mirar, letrero, seg, clase, clip}]
    Sin video, cada plano se mira en su propio clip (antes del render)."""
    import descripciones_cards, rotulos
    from dashboard import app, BASE_DIR
    cards = app.test_client().get(f"/api/render_preview/{carpeta.relative_to(BASE_DIR.resolve())}").get_json()["segments"]
    tl = json.loads((carpeta / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))
    f = carpeta / "05-montaje" / "tramos.json"
    frases = [(t["inicio"], t["fin"], t["texto"]) for t in json.loads(f.read_text(encoding="utf-8"))] if f.exists() else \
             [(s["start_seconds"], s["end_seconds"], s.get("covers_text", "")) for s in tl["visual_timeline"]]
    import numeros
    try:
        cifras = numeros.sin_pisar(tl.get("numeros") or [], tl)
    except Exception:
        cifras = tl.get("numeros") or []
    try:
        rots = rotulos.lista_rotulos(carpeta)[1] or []
        cifras = rotulos.numeros_sin_repetir(cifras, rots)
    except Exception:
        rots = tl.get("rotulos") or []
    letreros = [(x["t"], x["fin"], " · ".join(y for y in (x.get("titulo") or x.get("texto", ""), x.get("texto") if x.get("titulo") else x.get("unidad")) if y)) for x in [*cifras, *rots]]
    largo, out = _duracion(video or next(carpeta.glob("*.mp3"))), []
    for i, c in enumerate(cards):
        a, b = c["t_start"] if i else 0, cards[i + 1]["t_start"] if i + 1 < len(cards) else min(c["t_end"], largo)
        if b - a < 0.3:
            continue
        seg = next((s for s in tl["visual_timeline"] if abs(s["start_seconds"] - c["t_start"]) < 0.1), {}) if c["type"] != "yt_clip" else {}
        archivo = str(c.get("clip") or c.get("clip_rel") or "")
        origen = seg.get("atlas_style") or {"imagen_real_x": "Foto del protagonista", "imagen_web": "Foto de internet"}.get(seg.get("type")) or \
            ("Collage de video" if archivo.startswith("collage") else "Clip de video" if c["type"] == "yt_clip" else "Imagen")
        en = [(max(a, x), min(b, y), que) for x, y, que in letreros if min(b, y) - max(a, x) > 0.8]
        mirar = sum(en[0][:2]) / 2 if en else a + (b - a) * .7
        out.append(dict(n=len(out) + 1, ini=round(a, 2), fin=round(b, 2), origen=origen, archivo=seg.get("imagen") or archivo, mirar=round(mirar, 2),
                        letrero=en[0][2] if en else "", seg=seg.get("segment_id"), clase=seg.get("type") or ("relleno" if c["type"] == "yt_clip" else "flow"),
                        clip=None if video else str(descripciones_cards.ruta(carpeta, archivo) if c["type"] == "yt_clip" else carpeta / (c.get("clip_rel") or f"03-imagenes/{archivo}")),
                        texto=" ".join(t for x, y, t in frases if min(b, y) - max(a, x) > 0.3)[:260]))
    extra = largo - out[-1]["fin"]
    if video and extra > 1 and (carpeta / "cita.mp4").exists():      # el clip de la entrevista se mete al final y corre lo que viene después
        import entrevistas
        t = entrevistas.momento(carpeta / f"{carpeta.name}.srt")
        for p in out:
            if t is not None and p["ini"] >= t - .1:
                for k in ("ini", "fin", "mirar"):
                    p[k] = round(p[k] + extra, 2)
    return out


def foto(video, t, destino, ancho):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={ancho}:-2", "-q:v", "3", str(destino)], check=True, timeout=120)
    if not pathlib.Path(destino).exists():
        raise RuntimeError(f"no pude sacar la imagen del {mmss(t)}")
    return str(destino)


def sacar(p, video, t, destino, ancho):
    """El plano `p` en el segundo `t` del video: del video terminado o, antes del render, de su propio clip."""
    if video:
        return foto(video, t, destino, ancho)
    if "largo" not in p:
        p["largo"] = _duracion(p["clip"])
    return foto(p["clip"], max(0, min(t - p["ini"], p["largo"] - .2)), destino, ancho)


def hoja(celdas, columnas, ancho, destino):
    """celdas: [(rótulo, ruta)]"""
    from PIL import Image, ImageDraw
    alto = ancho * 9 // 16
    h = Image.new("RGB", (ancho * columnas, (alto + 30) * ((len(celdas) + columnas - 1) // columnas)), "black")
    lapiz = ImageDraw.Draw(h)
    for i, (rotulo, ruta) in enumerate(celdas):
        x, y = i % columnas * ancho, i // columnas * (alto + 30)
        im = Image.open(ruta).convert("RGB"); im.thumbnail((ancho, alto))
        h.paste(im, (x, y + 30)); lapiz.text((x + 6, y + 4), rotulo, fill="yellow", font_size=20)
    h.save(destino, quality=88)
    return str(destino)


def _ia(pide, carpeta_tmp):
    """Responde un JSON. Plan del usuario, sin créditos aparte. Un segundo intento si no contesta bien."""
    fallo = ""
    for _ in range(2):
        try:
            r = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "low", "--strict-mcp-config", "--setting-sources", "", "--tools", "Read", "--allowedTools", "Read",
                                "--add-dir", str(carpeta_tmp)], input=pide, capture_output=True, text=True, timeout=300, cwd=carpeta_tmp)
            return json.loads(re.search(r"\{.*\}", r.stdout, re.S).group(0))
        except (subprocess.TimeoutExpired, AttributeError, ValueError) as e:
            fallo = str(e)[:100]
    raise RuntimeError(f"la IA no respondió: {fallo}")


def _lecciones():
    """Lo que el usuario marcó como «No es fallo», para no repetirlo."""
    malas = [f"- {f['tipo']}: {f['que']}" for r in revisiones() for f in r["fallos"] if f.get("descartado")][:12]
    return "\nEl dueño del canal dijo que estas marcas NO eran fallos; no marques cosas así:\n" + "\n".join(malas) if malas else ""


def _quien(carpeta):
    """Para saber de quién es cada foto sin mirar caras: el plano ya dice si es del protagonista."""
    try:
        import identidad
        f = json.loads((carpeta / "05-montaje" / "identidad.json").read_text(encoding="utf-8"))
        return f"\nEl protagonista del video es {identidad.completo(f)}. Los planos «Foto del protagonista», los collages y los clips de video casi siempre lo muestran a él."
    except Exception:
        return ""


def _encima(p, video):
    return f" (encima irá el letrero «{p['letrero']}», que todavía no se ve)" if p["letrero"] and not video else ""


def _mirar(lote, tipos, video, tmp, lecciones):
    ruta = hoja([x for p in lote for x in [(f"#{p['n']}  {mmss(p['ini'])}", p["foto"])] + ([(f"#{p['n']} un poco despues", p["foto_b"])] if "foto_b" in p and tipos[0] == "cabeza" else [])], 3, 520, tmp / f"hoja_{lote[0]['n']}_{tipos[0]}.jpg")
    r = _ia(f"Lee la imagen {ruta}. Son planos numerados de un documental de YouTube ya terminado, con la frase que se oye en cada uno. Marca SOLO los que tengan un fallo que un "
            f"espectador notaría. La mayoría están bien, pero míralos uno por uno, sin saltarte ninguno. Busca solo esto:\n{_reglas(tipos)}\nNo intentes reconocer a nadie por la cara. Los marcos, collages, periódicos, mapas y fondos oscuros son el estilo del canal.{lecciones}\n"
            'Responde SOLO este JSON: {"fallos": [{"n": 12, "tipo": "%s", "que": "qué se ve mal, corto y en español sencillo"}]}\n\n' % tipos[0]
            + "\n".join(f"#{p['n']} [{p['origen']}]{_encima(p, video)} «{p['texto']}»" for p in lote), tmp)
    validos = {p["n"] for p in lote}
    return [f for f in r["fallos"] if f.get("n") in validos and f.get("tipo") in tipos]


def _confirmar(lote, video, tmp, lec=""):
    """Mira en grande y en tres momentos lo que marcó el otro. -> los que confirma"""
    salen = []
    for p, f in lote:
        d = p["fin"] - p["ini"]
        celdas = [(f"{mmss(t)}", sacar(p, video, t, tmp / f"c_{p['n']}_{f['tipo']}_{k}.jpg", 960)) for k, t in enumerate((p["ini"] + d * .35, p["mirar"], p["ini"] + d * .92))]
        salen.append(hoja(celdas, 1, 900, tmp / f"conf_{p['n']}_{f['tipo']}.jpg"))
    r = _ia("Otro revisor marcó estos planos de un documental como fallidos. Compruébalos tú: cada imagen es UN plano en tres momentos seguidos (es una animación: lo que aún está apareciendo en el primero "
            f"no es un fallo). Confirma solo si el fallo se ve claro y un espectador lo notaría. Ante la duda, no.\nQué significa cada tipo:\n{REGLAS}\n{lec}\n\n"
            + "\n".join(f"{i + 1}. imagen {ruta} · {p['origen']} · tipo {f['tipo']}: {f['que']} {_encima(p, video)} · se oye: «{p['texto']}»" for i, ((p, f), ruta) in enumerate(zip(lote, salen)))
            + '\n\nResponde SOLO este JSON: {"1": {"si": true, "que": "qué se ve mal, una frase corta en español sencillo"}, "2": {"si": false}}', tmp)
    return [(p, dict(f, que=str(r[str(i + 1)].get("que") or f["que"])[:220])) for i, (p, f) in enumerate(lote) if (r.get(str(i + 1)) or {}).get("si") is True]


def _grupos_iguales(todos, tmp):
    """Grupos de planos con la misma foto o la misma toma: [[índices]]. CLIP (sobre el centro: el marco y el fondo despistan) elige las parejas parecidas y la IA las compara."""
    import clip_semantico
    from PIL import Image
    centros = []
    for p in todos:
        im = Image.open(p["foto"]); w, h = im.size
        im.crop((int(w * .22), int(h * .2), int(w * .78), int(h * .85))).save(tmp / f"z{p['n']:04d}.jpg")
        centros.append(str(tmp / f"z{p['n']:04d}.jpg"))
    parejas = [(a, b) for a, b, _ in clip_semantico.parecidas(centros, PARECIDO) if b - a > 1]
    if len(parejas) > 210:
        print(f"  {len(parejas)} parejas parecidas: comparo las 210 más parecidas", flush=True)
        parejas = parejas[:210]
    nombre = lambda a, b: f"{todos[a]['n']}-{todos[b]['n']}"

    def comparar(lote):
        ruta = hoja([x for a, b in lote for x in ((f"pareja {nombre(a, b)}", todos[a]["foto"]), ("", todos[b]["foto"]))], 4, 390, tmp / f"par_{nombre(*lote[0])}.jpg")
        r = _ia(f"Lee la imagen {ruta}. Son parejas de planos de un mismo video, dos parejas por fila: cada pareja es la imagen con su número y la que tiene a la derecha. Di cuáles parejas muestran la MISMA "
                "fotografía o la MISMA toma (misma escena, ropa, postura y gesto), aunque cambien el marco, el fondo, el color o el recorte, de modo que el espectador piense «esto ya lo vi». Si solo comparten "
                "el diseño, o es la misma persona en otra foto, NO. Dos carteles solo de texto cuentan únicamente si dicen lo mismo con el mismo color.\n"
                'Responde SOLO este JSON: {"iguales": ["12-40"]}', tmp)
        return [(a, b) for a, b in lote if nombre(a, b) in r["iguales"]]
    with ThreadPoolExecutor(5) as ex:
        ok = [x for l in ex.map(comparar, [parejas[i:i + 6] for i in range(0, len(parejas), 6)]) for x in l]
    jefe = list(range(len(todos)))

    def de(i):
        while jefe[i] != i:
            i = jefe[i]
        return i
    for a, b in ok:
        x, y = sorted((de(a), de(b)))
        jefe[y] = x
    grupos = {}
    for i in range(len(todos)):
        grupos.setdefault(de(i), []).append(i)
    return [g for g in grupos.values() if len(g) > 1]


def mirar(carpeta, video=None, solo=None, avisa=print, tmp=None):
    """Mira los planos y devuelve (planos, [(plano, {tipo, que, otra?})], sin_revisar). solo: inicios de los planos a mirar (los recién cambiados)."""
    t0, sin = time.time(), []
    todos = planos(carpeta, video)
    if solo is not None:
        todos = [p for p in todos if p["ini"] in solo]
    vivos = [p for p in todos if video or pathlib.Path(p["clip"]).exists()]
    sin += [f"el {mmss(p['ini'])} no tiene su clip" for p in todos if p not in vivos and p["clase"] != "flow"]      # las de Flow llegan después, con su ZIP
    todos = vivos
    with ThreadPoolExecutor(4) as ex:
        for p, f in zip(todos, ex.map(lambda p: sacar(p, video, p["mirar"], tmp / f"p{p['n']:04d}.jpg", 640), todos)):
            p["foto"] = f
        mueven = [p for p in todos if p["clase"] == "relleno" and "medida_foto" not in p["archivo"] and "fotograma" not in p["archivo"]]      # en un video la cabeza puede salirse a mitad del plano
        for p, f in zip(mueven, ex.map(lambda p: sacar(p, video, p["ini"] + (p["fin"] - p["ini"]) * (.2 if p["mirar"] - p["ini"] > (p["fin"] - p["ini"]) / 2 else .85), tmp / f"q{p['n']:04d}.jpg", 640), mueven)):
            p["foto_b"] = f
    avisa(f"  {len(todos)} planos, fotogramas listos ({time.time() - t0:.0f} s)")
    lec = _quien(carpeta) + _lecciones()

    def sin_caerse(que, fn, *a):
        try:
            return fn(*a)
        except Exception as e:
            sin.append(f"{que}: {str(e)[:120]}")
            return []
    with ThreadPoolExecutor(8) as ex:
        rep = ex.submit(sin_caerse, "planos repetidos", _grupos_iguales, todos, tmp) if solo is None else None
        lotes = [todos[i:i + 9] for i in range(0, len(todos), 9)]
        marcas = [m for l in ex.map(lambda x: sin_caerse(f"planos del {mmss(x[0][0]['ini'])} al {mmss(x[0][-1]['fin'])}", _mirar, *x, video, tmp, lec), [(l, t) for l in lotes for t in MIRADAS]) for m in l]
        avisa(f"  {len(marcas)} dudosos ({time.time() - t0:.0f} s)")
        donde = {p["n"]: i for i, p in enumerate(todos)}
        grupos = rep.result() if rep else []
        for m in list(marcas):      # la misma foto con el mismo fallo suele salir en otro minuto: se comprueban todas
            if m["tipo"] in ("cabeza", "ajeno"):
                for g in grupos:
                    if donde[m["n"]] in g:
                        marcas += [dict(m, n=todos[i]["n"]) for i in g if not any(x["n"] == todos[i]["n"] and x["tipo"] == m["tipo"] for x in marcas)]
        dudas = [(todos[donde[m["n"]]], m) for m in marcas]
        malos = [x for l in ex.map(lambda l: sin_caerse(f"comprobar el {mmss(l[0][0]['ini'])}", _confirmar, l, video, tmp, lec), [dudas[i:i + 4] for i in range(0, len(dudas), 4)]) for x in l]
    for g in grupos:      # una línea por foto, no una por cada vez
        veces = [mmss(todos[i]["ini"]) for i in g]
        malos.append((todos[g[1]], dict(tipo="repetido", que=f"la misma imagen sale {len(g)} veces: {', '.join(veces)}", otra=todos[g[0]], grupo=[todos[i] for i in g])))
    return todos, malos, sin


def _clave(carpeta):
    rel = str(carpeta.relative_to(RAIZ))
    clave = f"{rel.replace('/', '__')}__{time.strftime('%Y%m%d_%H%M%S')}"
    d = carpeta / "05-montaje" / "revision" / clave.rsplit("__", 1)[1]
    d.mkdir(parents=True, exist_ok=True)
    return rel, clave, d


def _ficha(p, m, fotos, **mas):
    """Un fallo para la página, con su captura guardada."""
    img = f"{p['n']:04d}_{m['tipo']}.jpg"
    shutil.copy(p["foto"], fotos / img)
    f = dict(ini=p["ini"], fin=p["fin"], tipo=m["tipo"], que=m["que"], origen=p["origen"], archivo=p["archivo"], texto=p["texto"], foto=img, **mas)
    if "otra" in m:
        f["foto2"] = f"{p['n']:04d}_antes.jpg"
        shutil.copy(m["otra"]["foto"], fotos / f["foto2"])
    return f


def _guardar(rel, clave, nombre, planos_n, t0, fallos, sin, **mas):
    res = dict(id=clave, carpeta=rel, video=nombre, fecha=time.strftime("%d-%m-%Y %H:%M"), planos=planos_n, tardo=round(time.time() - t0),
               fallos=sorted(fallos, key=lambda f: f["ini"]), sin_revisar=sin, **mas)
    HISTORIAL.mkdir(parents=True, exist_ok=True)
    (HISTORIAL / f"{clave}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def revisar(carpeta, video=None, avisa=print):
    """Solo mira; no cambia nada."""
    carpeta, t0 = pathlib.Path(carpeta).resolve(), time.time()
    rel, clave, fotos = _clave(carpeta)
    with tempfile.TemporaryDirectory(prefix="revision_") as d:
        todos, malos, sin = mirar(carpeta, video, None, avisa, pathlib.Path(d).resolve())
        return _guardar(rel, clave, pathlib.Path(video).name if video else carpeta.name, len(todos), t0, [_ficha(p, m, fotos) for p, m in malos], sin)


# ───────────────────────── corregir ─────────────────────────

def _otra_foto(carpeta, p, mala):
    """Una card con foto del protagonista lleva otra foto suya, la que menos ha salido."""
    import agregar_imagenes as ag, fotos_reparto, reemplazos_cards as rc
    from variantes_foto import _fuentes
    tl_p, tl = rc._cargar(carpeta)
    s = next(x for x in tl["visual_timeline"] if x["segment_id"] == p["seg"])
    vieja = pathlib.Path(s.get("imagen") or "")
    if mala:
        fotos_reparto.marcar_mala(carpeta, vieja)
    nueva, _ = fotos_reparto.elegir(carpeta, [f for l in _fuentes(carpeta) for f in l if f.name != vieja.name], p["ini"])
    sal = pathlib.Path(s.get("clip_path") or carpeta / "03-imagenes" / f"imagen_{s['type']}_{s['segment_id']}.mp4")
    tmp = sal.with_name("_n_" + sal.name)
    if not ag._clip_desde_imagen(nueva, tmp, s["duration"]):
        tmp.unlink(missing_ok=True)
        return ""
    rc._apartar(carpeta, sal)
    tmp.replace(sal)
    s.update(imagen=str(nueva.relative_to(carpeta)), clip_path=str(sal))
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        import enmarcar_flow
        enmarcar_flow.enmarcar_web(carpeta)
    except Exception:
        pass
    return "puse otra foto suya"


def _otro_relleno(carpeta, p, mala):
    """Una card de relleno: otro tramo donde sale el protagonista u otra foto suya, con el mismo marco (el botón «Rechazar» del dashboard)."""
    import fotos_reparto
    from dashboard import app, BASE_DIR
    viejo = p["archivo"]
    dentro = viejo.removeprefix("collage_").removeprefix("fotograma_")
    if mala and (x := fotos_reparto.registro(carpeta).get(dentro)):
        fotos_reparto.marcar_mala(carpeta, x["foto"])
    meta_p = carpeta / "metadata.json"
    r = app.test_client().post(f"/api/riq/nuevo_collage/{carpeta.relative_to(BASE_DIR.resolve())}",
                               json={"clip": viejo, "t": p["ini"], "visible_clips": json.loads(meta_p.read_text(encoding="utf-8"))["clips_order"]}).get_json() or {}
    if not r.get("ok"):
        return ""
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["clips_order"] = [r["name"] if x == viejo else x for x in meta["clips_order"]]
    meta.setdefault("rejected_yt_clips", {})[viejo] = "rechazado"
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return "puse otra foto suya" if "medida_foto" in r["name"] else "puse otro tramo donde sale"


def _sin_letrero(carpeta, p):
    """Quita el letrero que caía sobre ese plano y la cifra grande que el letrero tapaba (si no, al quitarlo sale la cifra)."""
    import reemplazos_cards as rc
    tl_p, tl = rc._cargar(carpeta)
    antes = tl.get("rotulos") or []
    queda = [r for r in antes if not (r["t"] < p["fin"] - .3 and r["fin"] > p["ini"] + .3 and r.get("titulo", "") in p["letrero"])]
    nums = tl.get("numeros") or []
    sin = [n for n in nums if not (n["t"] < p["fin"] - .3 and n["fin"] > p["ini"] + .3)]
    if len(queda) == len(antes) and len(sin) == len(nums):
        return ""
    tl["rotulos"], tl["numeros"] = queda, sin
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"quité el letrero «{p['letrero']}»"


def arreglar(carpeta, p, tipo):
    """-> qué hizo, en una frase; "" si no se pudo."""
    import reemplazos_cards as rc
    mala = tipo in ("ajeno", "feo")      # el fallo está en la propia foto: no vuelve a salir
    if p["letrero"] and tipo in ("rotulo", "encimado") and (hecho := _sin_letrero(carpeta, p)):
        return hecho
    if p["clase"] == "relleno":
        return _otro_relleno(carpeta, p, mala)
    if p["clase"] == "imagen_real_x":
        return _otra_foto(carpeta, p, mala)
    if p["clase"] == "imagen_web":
        if rc.imagen_web(carpeta, p["seg"]).get("ok"):
            return "puse otra imagen"
        return "puse la frase en grande" if rc.textos(carpeta, [p["seg"]]).get("ok") else ""
    if p["clase"] == "plano_animado":
        if tipo not in ("rotulo", "no_va"):
            r = rc.plano(carpeta, p["seg"])
            if r.get("ok"):
                return f"lo rehíce con otro estilo ({r.get('estilo')})"
        return "puse la frase en grande, sin foto" if rc.textos(carpeta, [p["seg"]]).get("ok") else ""
    return ""      # imagen de Flow: la cambia el usuario


def corregir(carpeta, avisa=print, vueltas=2):
    """Revisa todos los planos, arregla los que salieron mal y vuelve a mirar solo esos."""
    os.environ["REVISION_ARMANDO"] = "1"      # reemplazos_cards no cambia nada mientras se arma; esto ES parte del armado
    carpeta, t0 = pathlib.Path(carpeta).resolve(), time.time()
    rel, clave, fotos = _clave(carpeta)
    for f in (carpeta / "05-montaje" / "timeline.json", carpeta / "metadata.json"):      # por si hay que volver atrás
        shutil.copy(f, fotos / f"antes_{f.name}")
    fichas, sin, solo, total = [], [], None, 0
    for vuelta in range(vueltas + 1):
        with tempfile.TemporaryDirectory(prefix="revision_") as d:
            todos, malos, s = mirar(carpeta, None, solo, avisa, pathlib.Path(d).resolve())
            total = total or len(todos)
            sin += s
            cambiar = {}
            for p, m in malos:
                if m["tipo"] != "repetido":
                    cambiar.setdefault(p["ini"], (p, []))[1].append(m)
                    continue
                fichas.append(_ficha(p, m, fotos))
                # repetida a menos de 2 minutos: se cambia la segunda si es relleno. Más lejos es normal: las fotos son las que son
                for a, b in zip(m["grupo"], m["grupo"][1:]):
                    if b["ini"] - a["ini"] < 120 and b["clase"] == "relleno":
                        cambiar.setdefault(b["ini"], (b, []))[1].append(dict(tipo="cerca", que=f"la misma imagen acababa de salir en el {mmss(a['ini'])}", otra=a))
            solo = set()
            for ini, (p, ms) in sorted(cambiar.items()):
                hecho = ""
                if vuelta < vueltas:
                    try:
                        hecho = arreglar(carpeta, p, next((m["tipo"] for m in ms if m["tipo"] in ("ajeno", "feo")), ms[0]["tipo"]))
                    except Exception as e:
                        sin.append(f"no pude cambiar el {mmss(ini)}: {str(e)[:120]}")
                avisa(f"  {mmss(ini)} {TIPOS[ms[0]['tipo']]}: {hecho or 'no lo pude arreglar'} ({time.time() - t0:.0f} s)")
                for m in ms:
                    fichas.append(_ficha(p, dict(m, tipo=m["tipo"]), fotos, arreglo=hecho) | {"vuelta": vuelta})
                if hecho:
                    solo.add(ini)
        if not solo:
            break
    return _guardar(rel, clave, carpeta.name, total, t0, fichas, sin, antes_del_render=True)


def revisiones():
    """Todas, la más nueva primero."""
    out = []
    for f in HISTORIAL.glob("*.json"):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return sorted(out, key=lambda r: r["id"].rsplit("__", 1)[1], reverse=True)


def de_raiz(todas):
    """Fallos que salen en 2 videos distintos o más (última revisión de cada video). -> [(tipo, origen, veces, videos)]"""
    ultima = {}
    for r in todas:
        ultima.setdefault(r["carpeta"], r)
    veces, videos = Counter(), {}
    for r in ultima.values():
        for f in r["fallos"]:
            if not f.get("descartado"):
                k = (f["tipo"], f["origen"]); veces[k] += 1; videos.setdefault(k, set()).add(r["carpeta"])
    return sorted(((*k, n, sorted(videos[k])) for k, n in veces.items() if len(videos[k]) > 1), key=lambda x: -x[2])


if __name__ == "__main__":
    c = pathlib.Path(sys.argv[1]).resolve()
    decir = lambda t: print(t, flush=True)
    r = corregir(c, decir) if "--corregir" in sys.argv else revisar(c, pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None, decir)
    otros = [f for f in r["fallos"] if f["tipo"] != "repetido"]
    print(f"👁 {r['planos']} planos en {r['tardo']} s · {sum(bool(f.get('arreglo')) for f in otros)} corregidos · {sum(not f.get('arreglo') for f in otros)} sin corregir · {len(r['fallos']) - len(otros)} imágenes repetidas")
    for f in otros:
        print(f"  {mmss(f['ini'])} {TIPOS[f['tipo']]} [{f['origen']}]: {f['que']}" + (f" → {f['arreglo']}" if f.get("arreglo") else ""))
    for s in r["sin_revisar"]:
        print("  ⚠ sin revisar —", s)
