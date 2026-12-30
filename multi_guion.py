"""Varios guiones de una vez: cada ángulo elegido es su PROPIO proyecto (carpeta, ficha 2.3, estructura 4.1 y guion), uno detrás de otro y en segundo plano.
Cada guion usa una forma narrativa distinta. Al terminar se abre el proyecto desde la página para seguir con título, checks y voz."""
import json, pathlib, secrets, threading, time

import escritor_guion
import proyectos_web

RAIZ = pathlib.Path(__file__).resolve().parent
LOTES = RAIZ / "config" / "lotes"
candado = threading.Lock()

# una forma de contar distinta para cada guion del lote (el paso 4.1 además rechaza estructuras parecidas a las ya usadas del canal)
FORMAS = [
    "FORMA NARRATIVA OBLIGATORIA de este guion: INVESTIGACIÓN EN ORDEN CRONOLÓGICO. Cada bloque avanza en el tiempo, de lo primero que se dijo a lo último, y cierra con una pregunta puente al siguiente.",
    "FORMA NARRATIVA OBLIGATORIA de este guion: DOS VERSIONES ENFRENTADAS. Los bloques alternan una versión y la otra, cada una con su fuente, sin tomar partido, hasta un cierre que deja la duda abierta.",
    "FORMA NARRATIVA OBLIGATORIA de este guion: CUENTA REGRESIVA. Abre con el momento más fuerte como pregunta y retrocede por capítulos hasta la pieza que lo explica, que se revela en el último bloque.",
]


def _ruta(lote):
    return LOTES / f"{lote}.json"


def leer(lote):
    f = _ruta(lote)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _guardar(datos):
    with candado:
        LOTES.mkdir(parents=True, exist_ok=True)
        tmp = _ruta(datos["lote"]).with_suffix(".tmp")
        tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(_ruta(datos["lote"]))


def documento(a, video, plan, forma):
    """El mismo documento del ángulo que arma el botón «Elegir este», más la forma narrativa de este guion."""
    bloques = "\n".join(f"{n}. {b['nombre']} ({b['minutos']} min): {b['que_va']}" for n, b in enumerate(plan.get("bloques", []), 1))
    abiertas = "\n".join(f"- {p['pregunta']} (se responde en: {p['se_responde_en']})" for p in plan.get("preguntas_abiertas", []))
    return ("=== ANÁLISIS DEL ÁNGULO ===\n"
            f"Video de referencia: {video.get('titulo', '')} — {video.get('canal', '')}\nÁngulo: {a.get('titulo', '')}\nFrase dura: {a.get('frase') or ''}\n"
            f"Respuesta: {a.get('respuesta') or ''}\nHueco (el ángulo, se juega con la duda sin afirmar): {a.get('hueco') or ''}\nFuentes: {a.get('fuentes') or ''}\n"
            f"Sin confirmar (no afirmarlo): {a.get('riesgo') or ''}\n\nESTRUCTURA\n{bloques}\n\n"
            f"PROMESAS DEL GANCHO (tras la escena inicial: las promesas enumeradas; la frase que las presenta varía entre videos: «Hoy te vamos a revelar…», «Hoy verás…», «Hoy sabrás…»)\n{abiertas}\n\n{forma}\n\n"
            "TODO EL VIDEO GIRA ALREDEDOR DE ESTE ÁNGULO. Lo que alguien dijo o se publicó pero no está confirmado se cuenta siempre como «se rumora» o «según…», nunca como hecho; "
            "no se inventan rumores ni hechos. El narrador NUNCA dice que algo se confirmó o no se confirmó, ni que faltan datos.\n=== FIN DEL ANÁLISIS ===")


def _esperar_paso(cli, pid, clave, nombre):
    time.sleep(2)
    while True:
        s = cli.get(f"/paso/{pid}").get_json()
        if clave not in s.get("corriendo", []):
            if s.get("errores", {}).get(clave):
                raise RuntimeError(f"{nombre}: {s['errores'][clave]}")
            return s
        time.sleep(5)


def _uno(app_cli, lote, i, base, video, angulos):
    import angulo_web
    item, a = lote["items"][i], angulos[i]
    cli = app_cli

    def fase(texto):
        item["fase"] = texto
        _guardar(lote)
    fase("Armando la estructura del ángulo")
    plan = angulo_web.estructura({"id": video["id"], "angulo": a, "otros": [x for x in angulos if x is not a], "canal_mio": base.get("canal", ""),
                                  "arco": base.get("arco", ""), "minutos": int(base.get("minutos") or 24)})
    forma = FORMAS[i % len(FORMAS)]
    e = dict(base, doc=documento(a, video, plan, forma), titulo="", borrador="", aporte="")
    pid = proyectos_web.nuevo()
    item["pid"] = pid
    r = cli.post(f"/carpeta/{pid}", json=e).get_json()
    if r.get("error"):
        raise RuntimeError("Carpeta: " + r["error"])
    item["rel"] = r.get("rel", "")
    fase("Investigando (2.3)")
    r = cli.post(f"/paso/{pid}/angulo", json={"estado": e}).get_json()
    if r.get("error"):
        raise RuntimeError("Investigar: " + r["error"])
    s = _esperar_paso(cli, pid, "angulo", "Investigar")
    r = cli.post(f"/paso/{pid}/angulo?aprobar=1", json={"estado": e, "texto": s.get("textos", {}).get("angulo", "")}).get_json()
    if r.get("error"):
        raise RuntimeError("Aprobar ficha: " + r["error"])
    fase("Proponiendo la estructura (4.1)")
    for intento in range(3):
        r = cli.post(f"/estructura/{pid}", json={"estado": e}).get_json()
        if r.get("error"):
            raise RuntimeError("Estructura: " + r["error"])
        r2 = cli.post(f"/estructura/{pid}?aprobar=1", json={"texto": r["texto"]}).get_json()
        if not r2.get("error"):
            break
        e["doc"] += ("\n\nLA ESTRUCTURA ANTERIOR SE RECHAZÓ: " + r2["error"][:400] + " Propón otra con bloques, hook, variante y título de fórmula DISTINTOS a los ya usados en este canal.")
        fase(f"Estructura rechazada, otro intento ({intento + 2}/3)")
    else:
        raise RuntimeError("Estructura: " + r2["error"][:200])
    fase("Esperando turno para escribir el guion")
    while escritor_guion.estado.get("ocupado"):
        time.sleep(5)
    fase("Escribiendo el guion (varios minutos)")
    cuerpo = {"proyecto": pid, "personaje": e.get("personaje", ""), "arco": e.get("arco", ""), "url": e.get("url", ""), "titulo": "", "virales": e.get("virales", []),
              "documento": e["doc"], "prompt": e.get("prompt", ""), "minutos": int(e.get("minutos") or 24), "opinion": bool(e.get("opinion", True)),
              "ficcion": str(e.get("arco", "")).startswith("2 ") and bool(e.get("ficcion")), "soloclips": bool(e.get("soloclips")), "actual": "", "canal": e.get("canal", "")}
    err = escritor_guion.empezar(cuerpo)
    if err:
        raise RuntimeError("Guion: " + err)
    time.sleep(3)
    while escritor_guion.estado.get("ocupado"):
        item["fase"] = "Escribiendo el guion: " + str(escritor_guion.estado.get("fase", ""))
        _guardar(lote)
        time.sleep(5)
    if escritor_guion.estado.get("error"):
        raise RuntimeError("Guion: " + escritor_guion.estado["error"])
    gen = proyectos_web.leer(pid).get("generado", {})
    guion = gen.get("guion", "")
    if not guion:
        raise RuntimeError("El guion salió vacío")
    e["borrador"], e["aporte"] = guion, gen.get("aporte", "")
    proyectos_web.guardar(pid, "estado", e)
    proyectos_web.carpeta(pid)
    item.update(estado="listo", fase="Listo", guion=guion, caracteres=len(guion), forma=forma.split(":")[1].split(".")[0].strip())
    _guardar(lote)


def _correr(cli, lote, base, video, angulos):
    for i in range(len(angulos)):
        lote["items"][i]["estado"] = "trabajando"
        _guardar(lote)
        try:
            _uno(cli, lote, i, base, video, angulos)
        except Exception as ex:
            lote["items"][i].update(estado="error", fase="Se detuvo", error=str(ex)[:400])
            _guardar(lote)
    lote["terminado"] = True
    _guardar(lote)


def iniciar(app, base, video, angulos, origen=""):
    """base = el formulario de Crear video (canal, arco, personaje, url, minutos…); angulos = los 2-3 elegidos."""
    if not 2 <= len(angulos) <= 3:
        raise ValueError("Elige 2 o 3 ángulos")
    for campo, msg in (("personaje", "el personaje"), ("arco", "el arco"), ("canal", "tu canal"), ("url", "el video de referencia")):
        if not str(base.get(campo, "")).strip():
            raise ValueError(f"Falta {msg}")
    lote = {"lote": secrets.token_hex(4), "origen": origen, "creado": time.strftime("%Y-%m-%d %H:%M"), "terminado": False,
            "items": [{"titulo": a.get("titulo", ""), "estado": "cola", "fase": "En cola", "pid": "", "guion": "", "caracteres": 0, "error": "", "forma": ""} for a in angulos]}
    _guardar(lote)
    threading.Thread(target=_correr, args=(app.test_client(), lote, base, video, angulos), daemon=True).start()
    return lote["lote"]
