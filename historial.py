#!/usr/bin/env python3
"""
historial.py — Fuente de verdad central del pipeline.
Registra hook_tipo, variante_orden, arco y canal de cada video producido.
Permite consultar qué se usó antes para forzar rotación.

Uso:
  python3 historial.py consultar --canal riqueza
  python3 historial.py registrar --canal riqueza --personaje cantinflas --arco 1 --hook B --variante D
  python3 historial.py siguiente --canal riqueza --campo hook
  python3 historial.py siguiente --canal riqueza --campo variante
  python3 historial.py reporte --canal riqueza
"""

import re
import unicodedata
import json, os
import argparse
import sys
from pathlib import Path
from datetime import date

BASE = Path(__file__).parent
# Ubicación permanente — sobrevive borrado/reorganización de la carpeta Canales
HISTORIAL_PATH = Path.home() / ".claude" / "historial_pipeline" / "_historial.json"
HISTORIAL_PATH.parent.mkdir(parents=True, exist_ok=True)
# Rangos de chars por arco: (min, max)
# Slots de 2500 chars garantizan que dos videos del mismo canal+arco no caigan en la misma "banda" de duración
RANGOS_CHARS = {
    "1":  (20000, 32500),  # Arco Riqueza          → 21:38 – 35:10  (7 slots)
    "2":  (25000, 35000),  # Arco La Mujer         → 27:03 – 37:52  (6 slots)
    "3":  (19000, 31000),  # Arco PVA              → 20:33 – 33:32  (7 slots)
    "4":  (17000, 27000),  # Arco Detrás Cámaras   → 18:23 – 29:13  (6 slots)
    "5":  (21000, 33000),  # Arco Tragedia         → 22:43 – 35:42  (7 slots)
    "6":  (20000, 32000),  # Arco Traición         → 21:38 – 34:37  (7 slots)
    "7":  (22000, 34000),  # Arco Legado           → 23:48 – 36:47  (7 slots)
    "8":  (28000, 44000),  # Arco Última Hora      → 30:18 – 47:37  (9 slots)
    "9":  (22000, 36000),  # Arco Dinastía         → 23:48 – 38:57  (8 slots)
    "10": (21000, 33000),  # Arco Riqueza+Trag     → 22:43 – 35:42  (7 slots)
    "14": (32000, 40000),  # Arco ¿Por qué lo hizo? → ~36,000 aprobados
}
MIN_DIFF_CHARS = 2000  # Diferencia mínima entre dos videos del mismo canal+arco (últimos 5)
SLOT_SIZE = 2000       # Tamaño de cada "cubo" de duración — ~2 minutos de diferencia

# Backup automático en iCloud — se sincroniza sin intervención manual
ICLOUD_PATH = Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs" / "historial_pipeline" / "_historial.json"

VARIANTES_ARCO8 = ["X", "Y"]
VARIANTE_ARCO8_NOMBRES = {
    "X": "Stakes primero (default)",
    "Y": "Contexto primero (V2/V3)",
}
TITULOS_ARCO8 = ["A8-A", "A8-B", "A8-C", "A8-D", "A8-E"]
TITULO_ARCO8_NOMBRES = {
    "A8-A": "Lo que encontraron (allanamiento)",
    "A8-B": "Así cayó (arresto/fuga)",
    "A8-C": "El último día (muerte)",
    "A8-D": "¿Qué escondía? (pregunta directa)",
    "A8-E": "Cifra impactante",
}
TITULOS = ["T1", "T2", "T3", "T4", "T5", "T10-A", "T10-B", "T3-A", "T3-B", "T3-C"]
TITULO_NOMBRES = {
    "T1":    "Así fue/es la lujosa vida",
    "T2":    "¿Cuánto valía realmente?",
    "T3":    "Lo que nadie contó",
    "T4":    "De [origen] a [cima]",
    "T5":    "La verdad sobre",
    "T10-A": "La fortuna de X tras la noticia",
    "T10-B": "X: logro y noticia trágica",
    "T3-A":  "¿Por qué vive así pese a N logros? La VERDADERA razón",
    "T3-B":  "La Casa de X en Ciudad — La HUMILDE vida a sus N años",
    "T3-C":  "Nadie ESPERABA que X viviera así a pesar de logro",
}
TITULOS_ARCO3 = ["T3-A", "T3-B", "T3-C"]
TITULOS_ARCO5 = ["T5-A", "T5-B", "T5-C"]
HOOKS_ARCO5 = ["A", "B", "C"]
HOOK_ARCO5_NOMBRES = {
    "A": "Testigo entregando noticia (voz rota, cámara)",
    "B": "Imagen viral circulando (redes)",
    "C": "Testigo llegando al hospital (urgencias)",
}
TITULOS_ARCO6 = ["T6-A1", "T6-A2", "T6-B1", "T6-B2"]
HOOKS_ARCO6 = ["X", "Y", "Z"]
HOOK_ARCO6_NOMBRES = {
    "X": "Objeto revelador (teléfono, documento, mensaje)",
    "Y": "Momento cotidiano que rompe (cena, rutina)",
    "Z": "Voz del narrador interpelando al espectador",
}
TITULOS_ARCO7 = ["T7-A", "T7-B", "T7-C"]
HOOKS_ARCO7 = ["P", "Q", "R"]
HOOK_ARCO7_NOMBRES = {
    "P": "El cuerpo como evidencia (físico primero)",
    "Q": "La imagen viral reciente (visual primero)",
    "R": "La pregunta directa al espectador (filosófico primero)",
}
TITULOS_ARCO2 = ["T2-A", "T2-B", "T2-C"]
TITULOS_ARCO4 = ["T4-A", "T4-B", "T4-C"]
HOOKS_ARCO4 = ["I", "J", "K"]
HOOK_ARCO4_NOMBRES = {
    "I": "La fecha + decisión que cambió todo (decisión de producción)",
    "J": "La revelación del actor menos esperado (sorpresa de casting)",
    "K": "El dato de audiencia o dinero desconocido (economía de producción)",
}
HOOKS_ARCO2 = ["F", "G", "H"]
HOOK_ARCO2_NOMBRES = {
    "F": "La imagen estática (visual primero — lo que el ojo no capta)",
    "G": "La frase que no dijo (lo no dicho como gancho)",
    "H": "El dato de poder inesperado (poder real como apertura)",
}
TITULOS_ARCO9 = ["T9-A", "T9-B", "T9-C"]
HOOKS_ARCO9 = ["D1", "D2", "D3"]
HOOK_ARCO9_NOMBRES = {
    "D1": "El nombre que lo explica todo (legado como carga)",
    "D2": "El contraste entre miembros (divergencia como gancho)",
    "D3": "El dato más sorprendente del último miembro (misterio como anzuelo)",
}
HOOKS = ["A", "B", "C", "D", "E"]
HOOK_NOMBRES = {
    "A": "Escena de diálogo",
    "B": "Dato estadístico brutal",
    "C": "Pregunta directa",
    "D": "Contraste temporal",
    "E": "Anécdota inesperada",
}
VARIANTES = ["A", "B", "C", "D", "E"]
VARIANTE_NOMBRES = {
    "A": "Refugio primero",
    "B": "Biografía primero",
    "C": "Éxito primero",
    "D": "Drama primero",
    "E": "Emotiva",
}


def cargar():
    if HISTORIAL_PATH.exists():
        return json.loads(HISTORIAL_PATH.read_text())
    return {}


RESPALDOS_LOCAL = HISTORIAL_PATH.parent / "respaldos"
RESPALDOS_ICLOUD = ICLOUD_PATH.parent / "respaldos"


def _conteo(d):
    return len(d.get("videos", [])), len(d.get("estructuras", []))


def respaldar(contenido=None):
    """Copia con fecha y hora, en dos lugares (local e iCloud). NUNCA se sobrescribe ni se borra una copia:
    cada archivo queda con el candado de macOS (chflags uchg), que impide borrarlo o cambiarlo por accidente."""
    import subprocess, time
    if contenido is None:
        if not HISTORIAL_PATH.exists():
            return []
        contenido = HISTORIAL_PATH.read_text()
    nombre = f"_historial_{time.strftime('%Y-%m-%d_%H%M%S')}.json"
    hechos = []
    for carpeta in (RESPALDOS_LOCAL, RESPALDOS_ICLOUD):
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            ultimo = max(carpeta.glob("_historial_*.json"), default=None, key=lambda f: f.name)
            if ultimo and ultimo.read_text() == contenido:
                continue   # nada cambió desde la última copia
            destino = carpeta / nombre
            destino.write_text(contenido)
            subprocess.run(["chflags", "uchg", str(destino)], capture_output=True)
            hechos.append(str(destino))
        except Exception:
            pass   # iCloud no disponible: la copia local queda
    return hechos


def guardar(data):
    # El historial NO se puede achicar: si el que se va a guardar tiene menos videos o estructuras que el actual, no se escribe.
    # Solo el usuario puede saltarlo (variable HISTORIAL_PERMITIR_BORRAR=1); antes se hace una copia.
    if HISTORIAL_PATH.exists():
        try:
            antes, ahora = _conteo(json.loads(HISTORIAL_PATH.read_text())), _conteo(data)
        except Exception:
            antes, ahora = (0, 0), (0, 0)
        if (ahora[0] < antes[0] or ahora[1] < antes[1]) and os.environ.get("HISTORIAL_PERMITIR_BORRAR") != "1":
            raise SystemExit(f"⛔ El historial no se puede borrar: tenía {antes[0]} videos y {antes[1]} estructuras, "
                             f"lo que se iba a guardar tiene {ahora[0]} y {ahora[1]}. No se guardó nada.")
        respaldar()   # copia del estado anterior antes de cambiarlo
    contenido = json.dumps(data, ensure_ascii=False, indent=2)
    HISTORIAL_PATH.write_text(contenido)
    respaldar(contenido)
    try:
        ICLOUD_PATH.parent.mkdir(parents=True, exist_ok=True)
        ICLOUD_PATH.write_text(contenido)
    except Exception:
        pass  # iCloud no disponible — continuar sin error


def _persona(nombre):
    import estructuras
    t = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", estructuras.persona(re.sub(r"[^a-z0-9/]+", "_", t).strip("_")))


def con_los_de_la_app(data):
    """Los videos registrados a mano + los hechos en la app, que solo dejaban su orden de bloques en «estructuras»:
    sin esto, gancho, orden, título, datos y pregunta de un video de la app no se comparaban con los siguientes."""
    videos = list(data.get("videos", []))
    ya = {(_persona(v.get("personaje") or ""), v.get("fecha")) for v in videos}
    for e in data.get("estructuras", []):
        rel = e.get("video", "")
        f = BASE / rel / "metadata.json"
        try:
            m = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except ValueError:
            m = {}
        m = {**m, **{k: v for k, v in (e.get("formula") or {}).items() if v}}
        if not m.get("arco") or (_persona(rel), e.get("fecha")) in ya:
            continue
        videos.append({"fecha": e.get("fecha"), "canal": e.get("nicho") or m.get("nicho") or rel.split("/")[0], "canal_yt": e.get("canal"),
                       "personaje": m.get("personaje") or rel.split("/")[-1], "arco": str(m["arco"]), "hook_tipo": m.get("hook") or m.get("hook_tipo"),
                       "variante_orden": m.get("variante_orden"), "variante_arco8": e.get("variante_arco8"), "titulo_formula": e.get("titulo_formula") or m.get("titulo_formula"),
                       "datos_clave": m.get("datos_clave") or [], "pregunta_unica": m.get("pregunta"), "video": rel})
    return sorted(videos, key=lambda v: str(v.get("fecha") or ""))


def videos_del_canal(data, canal):
    return [v for v in con_los_de_la_app(data) if v.get("canal") == canal]


def siguiente_rotacion(usados_recientes, opciones):
    """Devuelve la opción que lleva más tiempo sin usarse."""
    if not usados_recientes:
        return opciones[0]
    for opcion in opciones:
        if opcion not in usados_recientes:
            return opcion
    # Todas usadas: devolver la menos reciente
    for opcion in reversed(opciones):
        if opcion == usados_recientes[-1]:
            continue
        return opcion
    return opciones[0]


def cmd_version(args):
    """Detecta qué versión es el próximo video de este personaje en este canal."""
    data = cargar()
    videos = videos_del_canal(data, args.canal)
    anteriores = [v for v in videos if v.get("personaje","").lower() == args.personaje.lower()]
    version = len(anteriores) + 1
    if version == 1:
        b4 = "B4 COMPLETO (~4,000 chars) — presentar al personaje desde cero"
    elif version == 2:
        b4 = "B4 CONDENSADO (~2,000 chars) — párrafo breve + dato nuevo que V1 no mencionó"
    else:
        b4 = f"B4 MÍNIMO (~800 chars) — solo gancho de continuidad, enlazar a videos anteriores"

    print(f"\n  Personaje: {args.personaje} | Canal: {args.canal}")
    print(f"  Videos anteriores del mismo personaje: {len(anteriores)}")
    print(f"  ✅ Esta es la VERSIÓN {version}")
    print(f"  📋 B4 recomendado: {b4}\n")


def cmd_consultar(args):
    data = cargar()
    videos = videos_del_canal(data, args.canal)
    if not videos:
        print(f"Sin historial para canal '{args.canal}'.")
        return
    print(f"\n{'─'*60}")
    print(f"  Historial canal: {args.canal}  ({len(videos)} videos)")
    print(f"{'─'*60}")
    print(f"  {'Fecha':<12} {'Personaje':<22} {'Arco':<6} {'Hook':<4} {'Variante':<10}")
    print(f"  {'─'*10} {'─'*20} {'─'*4} {'─'*4} {'─'*8}")
    for v in videos[-20:]:
        hook = v.get('hook_tipo', '?')
        variante = v.get('variante_orden', '?')
        print(f"  {v.get('fecha','?'):<12} {v.get('personaje','?'):<22} {str(v.get('arco','?')):<6} {hook:<4} {variante}")
    print(f"{'─'*60}\n")


def cmd_siguiente(args):
    data = cargar()
    videos = videos_del_canal(data, args.canal)
    campo = args.campo
    if campo in ("variante_arco8", "titulo_arco8"):   # también lo aprobado (estructura) que aún no se renderizó
        desde = videos[-1].get("fecha", "") if videos else ""
        videos = videos + [e for e in data.get("estructuras", []) if args.canal.lower() in (e.get("nicho", ""), e.get("canal"))
                           and e.get("fecha", "") >= desde and (e.get("variante_arco8") or e.get("titulo_formula"))]

    if campo == "hook":
        recientes = [v.get("hook_tipo") for v in videos[-5:] if v.get("hook_tipo")]
        siguiente = siguiente_rotacion(recientes, HOOKS)
        print(f"\n  Últimos hooks usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_NOMBRES[siguiente]}\n")
    elif campo == "variante":
        recientes = [v.get("variante_orden") for v in videos[-5:] if v.get("variante_orden")]
        siguiente = siguiente_rotacion(recientes, VARIANTES)
        print(f"\n  Últimas variantes usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente} — {VARIANTE_NOMBRES[siguiente]}\n")
    elif campo == "titulo":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula") and not v.get("titulo_formula","").startswith("A8")]
        siguiente = siguiente_rotacion(recientes, TITULOS)
        print(f"\n  Últimas fórmulas de título usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente} — {TITULO_NOMBRES[siguiente]}\n")
    elif campo == "variante_arco8":
        recientes = [v.get("variante_arco8") for v in videos[-5:] if v.get("variante_arco8")]
        siguiente = siguiente_rotacion(recientes, VARIANTES_ARCO8)
        print(f"\n  Últimas variantes Arco 8 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente} — {VARIANTE_ARCO8_NOMBRES[siguiente]}\n")
    elif campo == "titulo_arco8":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("A8")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO8)
        print(f"\n  Últimas fórmulas Arco 8 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente} — {TITULO_ARCO8_NOMBRES[siguiente]}\n")
    elif campo == "titulo_arco3":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T3-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO3)
        print(f"\n  Últimas fórmulas Arco 3 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente} — {TITULO_NOMBRES[siguiente]}\n")
    elif campo == "hook_arco5":
        recientes = [v.get("hook_arco5") for v in videos[-5:] if v.get("hook_arco5")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO5)
        print(f"\n  Últimos hooks Arco 5 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO5_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco5":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T5-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO5)
        print(f"\n  Últimas fórmulas Arco 5 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    elif campo == "hook_arco6":
        recientes = [v.get("hook_arco6") for v in videos[-5:] if v.get("hook_arco6")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO6)
        print(f"\n  Últimos hooks Arco 6 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO6_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco6":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T6-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO6)
        print(f"\n  Últimas fórmulas Arco 6 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    elif campo == "hook_arco7":
        recientes = [v.get("hook_arco7") for v in videos[-5:] if v.get("hook_arco7")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO7)
        print(f"\n  Últimos hooks Arco 7 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO7_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco7":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T7-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO7)
        print(f"\n  Últimas fórmulas Arco 7 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    elif campo == "hook_arco4":
        recientes = [v.get("hook_arco4") for v in videos[-5:] if v.get("hook_arco4")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO4)
        print(f"\n  Últimos hooks Arco 4 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO4_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco4":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T4-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO4)
        print(f"\n  Últimas fórmulas Arco 4 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    elif campo == "hook_arco2":
        recientes = [v.get("hook_arco2") for v in videos[-5:] if v.get("hook_arco2")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO2)
        print(f"\n  Últimos hooks Arco 2 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO2_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco2":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T2-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO2)
        print(f"\n  Últimas fórmulas Arco 2 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    elif campo == "hook_arco9":
        recientes = [v.get("hook_arco9") for v in videos[-5:] if v.get("hook_arco9")]
        siguiente = siguiente_rotacion(recientes, HOOKS_ARCO9)
        print(f"\n  Últimos hooks Arco 9 usados ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendado: {siguiente} — {HOOK_ARCO9_NOMBRES.get(siguiente,'')}\n")
    elif campo == "titulo_arco9":
        recientes = [v.get("titulo_formula") for v in videos[-5:] if v.get("titulo_formula","").startswith("T9-")]
        siguiente = siguiente_rotacion(recientes, TITULOS_ARCO9)
        print(f"\n  Últimas fórmulas Arco 9 usadas ({args.canal}): {recientes}")
        print(f"  ✅ Siguiente recomendada: {siguiente}\n")
    else:
        print(f"Campo desconocido: {campo}. Usar 'hook', 'variante', 'titulo', 'titulo_arco8' o 'titulo_arco3'.")


def cmd_registrar(args):
    data = cargar()
    if "videos" not in data:
        data["videos"] = []

    # Parsear datos_clave: acepta --datos-clave "dato1|dato2|dato3"
    datos_clave = []
    if getattr(args, "datos_clave", None):
        datos_clave = [d.strip() for d in args.datos_clave.split("|") if d.strip()]

    entrada = {
        "fecha": args.fecha if hasattr(args, "fecha") and args.fecha else str(date.today()),
        "canal": args.canal,          # nicho: riqueza, futbol, series...
        "canal_yt": getattr(args, "canal_yt", None),  # canal YouTube real: ExpedientesDelPoder
        "personaje": args.personaje,
        "arco": args.arco,
        "hook_tipo": args.hook.upper() if args.hook else None,
        "variante_orden": args.variante.upper() if args.variante else None,
        "titulo_formula": args.titulo.upper() if args.titulo else None,
        "variante_arco8": args.variante_arco8.upper() if getattr(args, "variante_arco8", None) else None,
        "version": int(args.version) if getattr(args, "version", None) else None,
        "datos_clave": datos_clave,
        "char_count": int(args.char_count) if getattr(args, "char_count", None) else None,
        "pregunta_unica": getattr(args, "pregunta", None),
        "miniatura": _huella_miniatura(getattr(args, "miniatura", None)),
        "duracion_s": int(args.duracion) if getattr(args, "duracion", None) else None,
    }
    data["videos"].append(entrada)
    guardar(data)
    canal_yt_str = f" | canal_yt={args.canal_yt}" if getattr(args, "canal_yt", None) else ""
    print(f"\n  ✅ Registrado: {args.personaje} | canal={args.canal}{canal_yt_str} | arco={args.arco} | hook={args.hook} | variante={args.variante}")
    if datos_clave:
        print(f"  📌 Datos clave guardados: {len(datos_clave)}")
    print()


def cmd_buscar(args):
    """Busca videos anteriores del mismo personaje en TODOS los canales."""
    data = cargar()
    todos_los_videos = data.get("videos", [])
    personaje_norm = args.personaje.lower().strip()
    canal_actual = args.canal

    canal_yt_actual = getattr(args, "canal_yt", None)

    # Separar: mismo canal_yt (si disponible) o mismo canal nicho vs otros
    def es_mismo_canal(v):
        if canal_yt_actual and v.get("canal_yt"):
            return v.get("canal_yt") == canal_yt_actual
        return v.get("canal") == canal_actual

    mismo_canal = [
        v for v in todos_los_videos
        if v.get("personaje", "").lower().strip() == personaje_norm
        and es_mismo_canal(v)
    ]
    otros_canales = [
        v for v in todos_los_videos
        if v.get("personaje", "").lower().strip() == personaje_norm
        and not es_mismo_canal(v)
    ]

    if not mismo_canal and not otros_canales:
        print(f"\n  ✅ Sin videos anteriores de '{args.personaje}' en ningún canal. Puedes continuar.\n")
        return

    from datetime import date as _date, datetime as _datetime
    hoy = _date.today()

    def tiempo_relativo(fecha_str):
        try:
            delta = hoy - _datetime.strptime(fecha_str, "%Y-%m-%d").date()
            años = delta.days // 365
            meses = (delta.days % 365) // 30
            return f"hace {años} año{'s' if años!=1 else ''}, {meses} mes{'es' if meses!=1 else ''}" if años > 0 else f"hace {meses} mes{'es' if meses!=1 else ''}"
        except Exception:
            return fecha_str

    def imprimir_video(v, i, prefijo=""):
        fecha_str = v.get("fecha", "desconocida")
        print(f"  {'─'*54}")
        print(f"  {prefijo}Video #{i} — {fecha_str} ({tiempo_relativo(fecha_str)})")
        canal_yt = v.get("canal_yt", "")
        canal_str = f"{v.get('canal','?')} → {canal_yt}" if canal_yt else v.get('canal','?')
        print(f"    Canal:    {canal_str}")
        print(f"    Arco:     {v.get('arco','?')}")
        print(f"    Hook:     {v.get('hook_tipo','?')}  |  Variante: {v.get('variante_orden','?')}")
        print(f"    Título:   {v.get('titulo_formula','?')}")
        datos = v.get("datos_clave", [])
        if datos:
            print(f"    Datos cubiertos:")
            for d in datos:
                print(f"      • {d}")
        else:
            print(f"    ⚠️  Sin datos_clave registrados")

    # ── MISMO CANAL ──────────────────────────────────────────────
    if mismo_canal:
        print(f"\n{'🚨'*20}")
        print(f"  ❌ BLOQUEADO — PERSONAJE YA PRODUCIDO EN ESTE CANAL")
        print(f"{'🚨'*20}")
        print(f"  Canal actual: {canal_actual}  |  Personaje: {args.personaje}\n")
        for i, v in enumerate(mismo_canal, 1):
            imprimir_video(v, i)
        print(f"\n  {'─'*54}")
        print(f"  ¿Qué hacer?")
        print(f"    1 → Cambiar arco narrativo (datos completamente distintos)")
        print(f"    2 → Mismo arco, ángulo diferente (datos distintos a los listados)")
        print(f"    3 → Descartar — este personaje ya está cubierto en este canal")
        print(f"    4 → Continuar igual (tengo una razón específica documentada)")
        print(f"  {'─'*54}\n")

    # ── OTROS CANALES ─────────────────────────────────────────────
    if otros_canales:
        canales_encontrados = list({v.get('canal') for v in otros_canales})
        print(f"\n{'⚠️ '*15}")
        print(f"  ⚠️  ADVERTENCIA — PERSONAJE PRODUCIDO EN OTRO CANAL")
        print(f"{'⚠️ '*15}")
        print(f"  Personaje: {args.personaje}")
        print(f"  Encontrado en: {', '.join(canales_encontrados)}\n")
        for i, v in enumerate(otros_canales, 1):
            imprimir_video(v, i)
        print(f"\n  {'─'*54}")
        print(f"  Puedes producir este video en '{canal_actual}' SI:")
        print(f"    ✅ Usas un subtipo/arco diferente al listado arriba")
        print(f"    ✅ Los datos_clave son distintos a los cubiertos en el otro canal")
        print(f"    ✅ No subes en la misma semana que el otro canal")
        print(f"  {'─'*54}")

        # Sugerencia de stacking — Ángulo C (dos personajes conocidos)
        nombre = args.personaje.strip()
        print(f"\n  💡 SUGERENCIA — STACKING (Ángulo C)")
        print(f"  En lugar de un video solo sobre '{nombre}',")
        print(f"  considera combinarlo con otro personaje del mismo nicho:")
        print(f"    Ejemplo: '{nombre} y [otro personaje] — [trait compartido]'")
        print(f"  Esto genera un video nuevo sin repetir contenido ya producido.")
        print(f"  Arco recomendado para stacking: Arco 9 (Dinastía) o Arco 1 con dúo.")
        print(f"  {'─'*54}\n")


def cmd_arco(args):
    """Verifica si el arco elegido se repite 3+ veces seguidas en los últimos videos del canal."""
    data = cargar()
    videos = videos_del_canal(data, args.canal)
    arco_nuevo = str(args.arco)

    # Últimos N videos con arco registrado
    recientes = [v for v in videos if v.get("arco")][-10:]

    if not recientes:
        print(f"\n  ✅ Sin historial de arcos en '{args.canal}'. Puedes usar Arco {arco_nuevo}.\n")
        return

    # Contar cuántos videos seguidos (desde el más reciente) tienen el mismo arco
    racha_actual = 0
    for v in reversed(recientes):
        if str(v.get("arco")) == arco_nuevo:
            racha_actual += 1
        else:
            break

    # Distribución de arcos en los últimos 10
    from collections import Counter
    dist = Counter(str(v.get("arco")) for v in recientes)

    print(f"\n  📊 VERIFICACIÓN DE ARCO — canal: {args.canal}")
    print(f"  {'─'*50}")
    print(f"  Arco elegido: {arco_nuevo}")
    print(f"  Racha actual de Arco {arco_nuevo}: {racha_actual} video{'s' if racha_actual != 1 else ''} seguido{'s' if racha_actual != 1 else ''}")
    print(f"\n  Últimos {len(recientes)} videos por arco:")
    for arco, count in sorted(dist.items(), key=lambda x: -x[1]):
        barra = "█" * count
        marca = " ← elegido" if arco == arco_nuevo else ""
        print(f"    Arco {arco:>2} — {count:>2} videos  {barra}{marca}")

    print(f"  {'─'*50}")

    if racha_actual >= 3:
        print(f"\n  ⚠️  ALERTA: Arco {arco_nuevo} aparece {racha_actual} veces seguidas.")
        print(f"  Riesgo de patrón detectado por YouTube.")
        print(f"  Recomendación: intercalar un arco distinto antes de continuar.")
        arcos_disponibles = [str(a) for a in range(1, 11) if str(a) != arco_nuevo]
        menos_usados = sorted(arcos_disponibles, key=lambda a: dist.get(a, 0))[:3]
        print(f"  Arcos menos usados en este canal: {', '.join(menos_usados)}")
        print(f"\n  Opciones:")
        print(f"    1 → Cambiar a otro arco (recomendado)")
        print(f"    2 → Continuar con Arco {arco_nuevo} (tengo razón específica)")
    elif racha_actual == 2:
        print(f"\n  🟡 AVISO: Arco {arco_nuevo} ya se usó 2 veces seguidas.")
        print(f"  Un video más con este arco activará la alerta.")
        print(f"  Puedes continuar — solo ten en cuenta el próximo.\n")
    else:
        print(f"\n  ✅ Sin problema de repetición. Puedes usar Arco {arco_nuevo}.\n")



MINIMO_CHARS = 19500  # ≈ 21 minutos como mínimo (lo pidió el usuario)


def cmd_target_chars(args):
    """Sorte un target de chars para el nuevo guion que no colisione con los últimos 5 del mismo canal+arco."""
    import random
    data = cargar()
    arco_key = str(args.arco)

    if arco_key not in RANGOS_CHARS:
        print(f"\n  ⚠️  Arco {arco_key} no tiene rango definido. Usando 24000-26000 por defecto.\n")
        lo, hi = 24000, 26000
    else:
        lo, hi = RANGOS_CHARS[arco_key]

    # Largos de los últimos 5 videos del canal (cualquier arco). Si el historial no tiene char_count,
    # se mide el guion en disco (<nicho>/<carpeta>/<carpeta>.txt).
    def clave(t):
        return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(t).lower()))

    guiones = {clave(f.parent.name): f for f in Path(__file__).resolve().parent.glob("*/*/*.txt") if f.stem == f.parent.name}

    def largo(v):
        if v.get("char_count"):
            return v["char_count"]
        f = guiones.get(clave((v.get("video") or v.get("personaje") or "").split("/")[-1]))
        return len(f.read_text(encoding="utf-8", errors="ignore")) if f else None

    videos = videos_del_canal(data, args.canal)
    if args.canal_yt:  # por canal de YouTube, aunque el video sea de otro nicho
        videos = [v for v in con_los_de_la_app(data) if clave(v.get("canal_yt") or "") == clave(args.canal_yt)]
    previos = [n for n in map(largo, videos) if n and n > 8000]
    ultimos_5 = previos[-5:]

    lo = max(lo, MINIMO_CHARS)
    if getattr(args, "minutos_prueba", None):   # video de prueba (solo si el usuario lo pide): ~900 letras por minuto
        centro = args.minutos_prueba * 900
        lo, hi = centro - 900, centro + 900
        print(f"\n  ⏱ Duración elegida: {args.minutos_prueba} min")
    # Cualquier número del rango (no saltos fijos) que se separe de los anteriores
    candidatos = range(lo, hi + 1, 50)
    libres = [c for c in candidatos if all(abs(c - prev) >= MIN_DIFF_CHARS for prev in ultimos_5)]
    if libres:
        target = random.choice(libres) + random.randint(-49, 49)
        target = min(max(target, lo), hi)
        fuente = "libre"
    else:
        target = max(candidatos, key=lambda c: min(abs(c - prev) for prev in ultimos_5))
        fuente = "forzado (elegido el más alejado)"

    def fmt(secs):
        m = int(secs // 60)
        s = int(secs % 60)
        return f"{m}:{s:02d}"

    dur = target / 15.4  # ~15.4 chars/seg a speed 1.00
    dur_lo = lo / 15.4
    dur_hi = hi / 15.4

    print(f"\n  🎯 TARGET DE CHARS — canal: {args.canal_yt or args.canal} | Arco {arco_key}")
    print(f"  {'─'*54}")
    print(f"  Rango del arco:    {lo:,} – {hi:,} chars  ({fmt(dur_lo)} – {fmt(dur_hi)})")
    if ultimos_5:
        print(f"  Últimos 5 usados:  {[f'{c:,}' for c in ultimos_5]}")
    else:
        print(f"  Últimos 5 usados:  ninguno todavía")
    print(f"  {'─'*54}")
    print(f"  ✅ TARGET: {target:,} chars  (~{fmt(dur)})  [{fuente}]")
    print(f"  {'─'*54}")
    print(f"  Escribe el guion apuntando a {target:,} chars.")
    print(f"  Usa 'wc -m <personaje>.txt' al terminar para verificar.")
    if fuente.startswith("forzado"):
        print(f"\n  ⚠️  AVISO: Este canal usa mucho el Arco {arco_key}. Considera variar el arco.")
    print()


def _huella_miniatura(ruta):
    """Devuelve {"archivo", "md5"} de la miniatura (o None). Permite detectar miniaturas repetidas."""
    if not ruta:
        return None
    import hashlib, os
    ruta = os.path.expanduser(ruta)
    if not os.path.isfile(ruta):
        print(f"⚠️ miniatura no encontrada: {ruta}")
        return {"archivo": ruta, "md5": None}
    return {"archivo": os.path.basename(ruta), "md5": hashlib.md5(open(ruta, "rb").read()).hexdigest()}


def cmd_actualizar(args):
    """Actualiza campos de un video ya registrado (youtube_id, score, etc.)."""
    data = cargar()
    videos = data.get("videos", [])
    encontrado = False
    for v in videos:
        if v.get("personaje") == args.personaje and v.get("canal") == args.canal:
            if args.youtube_id:
                v["youtube_id"] = args.youtube_id
                print(f"✅ youtube_id actualizado: {args.youtube_id}")
            if args.score is not None:
                v["score"] = args.score
                print(f"✅ score actualizado: {args.score}")
            if getattr(args, "miniatura", None):
                v["miniatura"] = _huella_miniatura(args.miniatura)
                print(f"✅ miniatura registrada: {v['miniatura']['archivo']}")
                md5 = v["miniatura"].get("md5")
                dup = [x["personaje"] for x in videos if x is not v and x.get("canal") == args.canal and md5 and (x.get("miniatura") or {}).get("md5") == md5]
                if dup:
                    print(f"⚠️ misma miniatura exacta que: {', '.join(dup)}")
            if getattr(args, "duracion", None):
                v["duracion_s"] = int(args.duracion)
                print(f"✅ duracion_s: {v['duracion_s']}")
                cerca = [x["personaje"] for x in videos if x is not v and x.get("canal") == args.canal and x.get("duracion_s") and abs(x["duracion_s"] - v["duracion_s"]) <= 0.03 * v["duracion_s"]]
                if len(cerca) >= 3:
                    print(f"🟡 {len(cerca)} videos del canal con duración casi idéntica (±3 %): varía la duración.")
            if args.retencion_30s is not None:
                v["retencion_30s"] = args.retencion_30s
                previos = [x["retencion_30s"] for x in videos if x is not v and x.get("canal") == args.canal and x.get("retencion_30s") is not None][-5:]
                media = f" (media de los {len(previos)} anteriores: {sum(previos) / len(previos):.0f} %)" if previos else ""
                print(f"✅ retención a 30 s: {args.retencion_30s:.0f} %{media}")
            if args.impresiones_3d is not None:
                v["impresiones_3d"] = args.impresiones_3d
                n = args.impresiones_3d
                print(f"✅ impresiones_3d: {n} → " + ("🟢 excelente (>1000)" if n > 1000 else "🟢 bueno (>500)" if n > 500 else "🟡 flojo (<500)"))
                previos = [x.get("impresiones_3d") for x in videos if x.get("canal") == args.canal and x.get("impresiones_3d") is not None]
                if len(previos) >= 4 and all(i < 100 for i in previos[-4:]):
                    print("⚠️ 4 videos seguidos con <100 impresiones: el canal no arranca. No sigas produciendo aquí; cambia de canal o revisa nicho.")
            encontrado = True
            break
    if not encontrado:
        print(f"❌ No se encontró {args.personaje} en canal {args.canal}")
        return
    guardar(data)


def cmd_reporte(args):
    data = cargar()
    videos = videos_del_canal(data, args.canal)
    if not videos:
        print(f"Sin historial para canal '{args.canal}'.")
        return

    from collections import Counter
    hooks = Counter(v.get("hook_tipo") for v in videos if v.get("hook_tipo"))
    variantes = Counter(v.get("variante_orden") for v in videos if v.get("variante_orden"))
    arcos = Counter(str(v.get("arco")) for v in videos if v.get("arco"))

    print(f"\n{'═'*50}")
    print(f"  REPORTE — Canal: {args.canal}  ({len(videos)} videos totales)")
    print(f"{'═'*50}")
    print("\n  Hooks más usados:")
    for k, n in hooks.most_common():
        barra = "█" * n
        print(f"    {k} ({HOOK_NOMBRES.get(k,'?')}): {barra} {n}")
    print("\n  Variantes más usadas:")
    for k, n in variantes.most_common():
        barra = "█" * n
        print(f"    {k} ({VARIANTE_NOMBRES.get(k,'?')}): {barra} {n}")
    print("\n  Arcos más usados:")
    for k, n in arcos.most_common():
        barra = "█" * n
        print(f"    Arco {k}: {barra} {n}")
    print(f"\n{'═'*50}\n")


def _tokens(texto):
    import re
    return {w for w in re.findall(r"[a-z0-9áéíóúñ]+", (texto or "").lower()) if len(w) > 3}


def similitud_videos(a, b):
    """0-1: cuánto se parecen dos videos del mismo canal (arco, hook, orden, fórmula de título y datos clave)."""
    ejes = {"arco": 0.25, "hook": 0.20, "variante": 0.15, "titulo": 0.20}
    iguales = {
        "arco": str(a.get("arco")) == str(b.get("arco")),
        "hook": (a.get("hook_tipo") or "").upper() == (b.get("hook_tipo") or "").upper() and bool(a.get("hook_tipo")),
        "variante": (a.get("variante_orden") or "").upper() == (b.get("variante_orden") or "").upper() and bool(a.get("variante_orden")),
        "titulo": (a.get("titulo_formula") or "").upper() == (b.get("titulo_formula") or "").upper() and bool(a.get("titulo_formula")),
    }
    ta, tb = _tokens(" ".join(a.get("datos_clave") or [])), _tokens(" ".join(b.get("datos_clave") or []))
    datos = len(ta & tb) / len(ta | tb) if ta and tb else 0.0
    score = sum(w for k, w in ejes.items() if iguales[k]) + 0.20 * datos
    return score, [k for k, v in iguales.items() if v] + (["datos_clave"] if datos >= 0.25 else [])


def _norm(t):
    return " ".join(_tokens(t))


def _misma_serie(nuevo_nombre, previo_nombre, serie=None):
    """¿Son videos del mismo personaje/tema? Por --serie (texto contenido en el nombre) o por ≥2 palabras en común."""
    a, b = _tokens(nuevo_nombre.replace("_", " ")), _tokens(previo_nombre.replace("_", " "))
    if serie:
        return serie.lower().replace("_", " ") in previo_nombre.lower().replace("_", " ")
    return len(a & b) >= 2 or (len(a) == 1 and a <= b) or (len(b) == 1 and b <= a)


def _hecho_repetido(h, otros):
    t = _tokens(h)
    return bool(t) and any(len(t & _tokens(o)) / len(t) >= 0.5 for o in otros)


def _texto_guion(canal, personaje, video=None):
    """Guion de un video ya hecho: <canal>/<carpeta>/<carpeta>.txt (o el .txt más grande de la carpeta)."""
    raiz = Path(__file__).resolve().parent
    if video and (propio := raiz / video / f"{video.split('/')[-1]}.txt").exists():      # hecho en la app: se sabe su carpeta exacta
        return propio.read_text(errors="ignore")
    slug = personaje.lower().replace(" ", "_")
    for c in sorted(raiz.glob("*/" + slug + "*"), key=lambda p: p.name):
        if c.is_dir() and __import__('nombres').nicho(c) == canal:
            t = c / f"{c.name}.txt"
            if t.exists():
                return t.read_text(errors="ignore")
            txt = [f for f in c.glob("*.txt") if "prompt" not in f.name]
            if txt:
                return max(txt, key=lambda f: f.stat().st_size).read_text(errors="ignore")
            srt = sorted(c.glob("*.srt"))
            if srt:   # respaldo: lo narrado, sin números ni tiempos
                import re
                return " ".join(l for l in srt[0].read_text(errors="ignore").splitlines() if l.strip() and not l.strip().isdigit() and "-->" not in l)
    return None


def _frases5(texto):
    pal = [w for w in __import__("re").findall(r"[a-záéíóúñ0-9]+", texto.lower())]
    return {" ".join(pal[i:i + 5]) for i in range(max(len(pal) - 4, 0))}


def _recursos(carpeta):
    """Fotos del protagonista (por contenido) y tramos de YouTube buscados: lo que no debería repetirse entre videos de la misma serie."""
    import hashlib
    c = Path(carpeta)
    fotos = {hashlib.md5(f.read_bytes()).hexdigest() for f in (c / "fotos_protagonista").glob("*") if f.is_file()} if (c / "fotos_protagonista").is_dir() else set()
    tramos = {f.stem for f in (c / "clips" / "google").glob("buscado_*.mp4")} if (c / "clips" / "google").is_dir() else set()
    return fotos, tramos


def cmd_similitud(args):
    """Evalúa si un video nuevo es demasiado parecido a los anteriores del canal. Dos capas:
    1) FÓRMULA (regla 90/70/50): arco, hook, orden, título y datos clave; en racha del mismo arco el tope baja (90 → 70 → 50 %).
    2) SERIE (mismo personaje/tema: --serie o ≥2 palabras en común): hechos repetidos (>40 %), pregunta única repetida o ausente,
       guion copiado (frases de 5 palabras, --guion) y fotos/tramos reutilizados (--carpeta). Código de salida 1 si algo falla."""
    data = cargar()
    previos = videos_del_canal(data, args.canal)
    if getattr(args, "carpeta", None):   # el video ya registrado no se compara consigo mismo
        _yo = Path(args.carpeta).name.lower()
        _rel = f"{Path(args.carpeta).resolve().parent.name}/{Path(args.carpeta).resolve().name.removesuffix('_cola')}"
        previos = [v for v in previos if (v.get("personaje") or "").lower().replace(" ", "_") != _yo and v.get("video") != _rel]
    nuevo = {"arco": args.arco, "hook_tipo": args.hook, "variante_orden": args.variante, "titulo_formula": args.titulo,
             "datos_clave": [d.strip() for d in (args.datos_clave or "").split("|") if d.strip()]}
    racha = 0
    for v in reversed(previos):
        if str(v.get("arco")) == str(args.arco):
            racha += 1
        else:
            break
    tope = [0.90, 0.70, 0.50][min(racha, 2)]
    fallos = []
    print(f"\n  Canal {args.canal}: racha del arco {args.arco} = {racha} video(s) seguidos → tope de parecido {int(tope*100)} %")
    for v in previos[-args.ultimos:]:
        sc, ejes = similitud_videos(nuevo, v)
        marca = "⚠" if sc > tope else "✓"
        print(f"  {marca} {sc*100:3.0f} %  vs {v.get('personaje')} ({v.get('fecha')})  coincide en: {', '.join(ejes) or '—'}")
        if sc > tope:
            fallos.append(f"fórmula {sc*100:.0f} % > {tope*100:.0f} % vs {v.get('personaje')}: cambia hook, variante de orden o fórmula de título (`siguiente --campo hook|variante|titulo`)")

    if args.personaje:
        serie = [v for v in previos if _misma_serie(args.personaje, v.get("personaje") or "", args.serie)]
        print(f"\n  Serie «{args.serie or args.personaje}»: {len(serie)} video(s) anteriores del mismo personaje/tema")
        if serie:
            hechos_prev = [d for v in serie for d in (v.get("datos_clave") or [])]
            rep = [d for d in nuevo["datos_clave"] if _hecho_repetido(d, hechos_prev)]
            if nuevo["datos_clave"]:
                pct = len(rep) / len(nuevo["datos_clave"])
                print(f"  {'⚠' if pct > 0.40 else '✓'} hechos repetidos: {len(rep)}/{len(nuevo['datos_clave'])} ({pct*100:.0f} %, tope 40 %)" + (f" → {'; '.join(rep)[:140]}" if rep else ""))
                if pct > 0.40:
                    fallos.append("más del 40 % de los datos clave ya salieron en otro video de la serie: busca información nueva")
            else:
                print("  ⚠ sin --datos-clave no se puede medir cuánta información es nueva")
                fallos.append("falta --datos-clave")
            preguntas = [v.get("pregunta_unica") for v in serie if v.get("pregunta_unica")]
            if not args.pregunta:
                print("  ⚠ falta --pregunta: ¿qué pregunta responde este video que los otros de la serie no?")
                fallos.append("falta --pregunta (obligatoria en una serie)")
            else:
                par = max(((len(_tokens(args.pregunta) & _tokens(q)) / max(len(_tokens(args.pregunta) | _tokens(q)), 1), q) for q in preguntas), default=(0, ""))
                print(f"  {'⚠' if par[0] > 0.5 else '✓'} pregunta única: parecido máx {par[0]*100:.0f} % con las anteriores" + (f" («{par[1][:60]}»)" if par[0] > 0.5 else ""))
                if par[0] > 0.5:
                    fallos.append("la pregunta de este video es casi la de otro de la serie")
            if args.guion:
                nuevo_t = Path(args.guion).read_text(errors="ignore")
                if args.guion.endswith(".srt"):
                    nuevo_t = " ".join(l for l in nuevo_t.splitlines() if l.strip() and not l.strip().isdigit() and "-->" not in l)
                fn = _frases5(nuevo_t)
                for v in serie:
                    t = _texto_guion(args.canal, v.get("personaje") or "", v.get("video"))
                    if not t or not fn:
                        continue
                    com = len(fn & _frases5(t)) / len(fn)
                    print(f"  {'⚠' if com > 0.25 else '✓'} guion: {com*100:.0f} % de las frases ya estaban en el de «{v.get('personaje')}» (tope 25 %)")
                    if com > 0.25:
                        fallos.append(f"guion repite {com*100:.0f} % del de {v.get('personaje')}")
            if args.carpeta:
                f_n, t_n = _recursos(args.carpeta)
                for v in serie:
                    raiz = Path(__file__).resolve().parent
                    for c in [raiz / v["video"]] if v.get("video") else sorted((raiz / args.canal).glob((v.get("personaje") or "x").lower().replace(" ", "_") + "*")):
                        if c.is_dir() and c.resolve() != Path(args.carpeta).resolve():
                            f_p, t_p = _recursos(c)
                            ff, tt = f_n & f_p, t_n & t_p
                            if ff or tt:
                                print(f"  ⚠ reutiliza {len(ff)} foto(s) y {len(tt)} tramo(s) buscado(s) de {c.name}")
                                fallos.append(f"reutiliza recursos de {c.name}: cambia las fotos/tramos")
    if fallos:
        print("\n  ⚠ NO pasa:")
        for f in dict.fromkeys(fallos):
            print(f"    - {f}")
        print()
        sys.exit(1)
    print("\n  ✅ Dentro de los topes: se puede producir.\n")


def main():
    parser = argparse.ArgumentParser(description="Historial central del pipeline")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("respaldar", help="copia fechada del historial (local + iCloud), con candado")
    p_consultar = sub.add_parser("consultar")
    p_consultar.add_argument("--canal", required=True)

    p_siguiente = sub.add_parser("siguiente")
    p_siguiente.add_argument("--canal", required=True)
    p_siguiente.add_argument("--campo", required=True, choices=["hook", "variante", "titulo", "titulo_arco2", "titulo_arco3", "titulo_arco4", "titulo_arco5", "titulo_arco6", "titulo_arco7", "titulo_arco8", "titulo_arco9", "variante_arco8", "hook_arco2", "hook_arco4", "hook_arco5", "hook_arco6", "hook_arco7", "hook_arco9"])

    p_registrar = sub.add_parser("registrar")
    p_registrar.add_argument("--pregunta", help="pregunta única que responde el video (obligatoria en una serie)")
    p_registrar.add_argument("--miniatura", help="ruta de la miniatura (guarda huella md5)")
    p_registrar.add_argument("--duracion", type=int, help="duración final en segundos")
    p_registrar.add_argument("--canal", required=True, help="Nicho: riqueza, futbol, series...")
    p_registrar.add_argument("--canal-yt", dest="canal_yt", required=False, help="Canal YouTube real: ExpedientesDelPoder, CazandoFamosos...")
    p_registrar.add_argument("--personaje", required=True)
    p_registrar.add_argument("--arco", required=True)
    p_registrar.add_argument("--hook", required=False)
    p_registrar.add_argument("--variante", required=False)
    p_registrar.add_argument("--titulo", required=False)
    p_registrar.add_argument("--variante-arco8", dest="variante_arco8", required=False)
    p_registrar.add_argument("--version", required=False, help="Número de versión del video (1, 2, 3...)")
    p_registrar.add_argument("--fecha", required=False, help="Fecha del video YYYY-MM-DD (por defecto: hoy)")
    p_registrar.add_argument("--char-count", dest="char_count", required=False,
                             help="Número de caracteres del guion final (output de wc -m)")
    p_registrar.add_argument("--datos-clave", dest="datos_clave", required=False,
                             help="5 datos únicos del guion separados por | (propiedad, cifra, anécdota, quiebre, contraste)")

    p_version = sub.add_parser("version")
    p_version.add_argument("--canal", required=True)
    p_version.add_argument("--personaje", required=True)

    p_buscar = sub.add_parser("buscar")
    p_buscar.add_argument("--canal", required=True, help="Nicho: riqueza, futbol...")
    p_buscar.add_argument("--canal-yt", dest="canal_yt", required=False, help="Canal YouTube real (para comparación exacta)")
    p_buscar.add_argument("--personaje", required=True)

    p_target = sub.add_parser("target_chars")
    p_target.add_argument("--canal", required=True)
    p_target.add_argument("--canal-yt", dest="canal_yt", help="canal de YouTube: compara solo con sus videos")
    p_target.add_argument("--arco", required=True, type=int, choices=list(range(1, 11)))
    p_target.add_argument("--minutos-prueba", "--minutos", dest="minutos_prueba", type=int, help="duración elegida por el usuario (manda sobre el rango del arco)", choices=range(13, 51))

    p_arco = sub.add_parser("arco")
    p_arco.add_argument("--canal", required=True)
    p_arco.add_argument("--arco", required=True, type=int, choices=list(range(1, 11)))

    p_sim = sub.add_parser("similitud", help="Regla 90/70/50: compara un video nuevo con los últimos del canal")
    p_sim.add_argument("--canal", required=True)
    p_sim.add_argument("--arco", required=True)
    p_sim.add_argument("--hook")
    p_sim.add_argument("--variante")
    p_sim.add_argument("--titulo", help="fórmula T1-T5")
    p_sim.add_argument("--datos-clave", dest="datos_clave", help='"dato1|dato2|..."')
    p_sim.add_argument("--ultimos", type=int, default=4)
    p_sim.add_argument("--personaje", help="personaje/tema del video nuevo: activa los controles de serie")
    p_sim.add_argument("--serie", help="texto que identifica la serie (ej. raphael) si los nombres no coinciden solos")
    p_sim.add_argument("--pregunta", help="pregunta que responde ESTE video y no los otros de la serie")
    p_sim.add_argument("--guion", help="ruta del guion nuevo (.txt) para compararlo con los anteriores")
    p_sim.add_argument("--carpeta", help="carpeta del video nuevo: detecta fotos/tramos reutilizados")

    p_reporte = sub.add_parser("reporte")
    p_reporte.add_argument("--canal", required=True)

    p_actualizar = sub.add_parser("actualizar", help="Actualizar un campo de un video ya registrado")
    p_actualizar.add_argument("--personaje", required=True)
    p_actualizar.add_argument("--miniatura", help="ruta de la miniatura (guarda huella md5)")
    p_actualizar.add_argument("--duracion", type=int, help="duración final en segundos")
    p_actualizar.add_argument("--canal",     required=True)
    p_actualizar.add_argument("--youtube-id", dest="youtube_id", help="ID del video en YouTube (ej: dQw4w9WgXcQ)")
    p_actualizar.add_argument("--score",     type=float, help="Score de rendimiento calculado")
    p_actualizar.add_argument("--impresiones-3d", dest="impresiones_3d", type=int, help="Impresiones a los 3 días (YouTube Studio)")

    p_actualizar.add_argument("--retencion-30s", dest="retencion_30s", type=float, help="%% que sigue a los 30 s (YouTube Studio)")

    args = parser.parse_args()
    if args.cmd == "respaldar":
        h = respaldar()
        print("✓ Respaldo:", *h, sep="\n  ") if h else print("Sin cambios desde el último respaldo")
    elif args.cmd == "consultar":
        cmd_consultar(args)
    elif args.cmd == "siguiente":
        cmd_siguiente(args)
    elif args.cmd == "registrar":
        cmd_registrar(args)
    elif args.cmd == "version":
        cmd_version(args)
    elif args.cmd == "buscar":
        cmd_buscar(args)
    elif args.cmd == "target_chars":
        cmd_target_chars(args)
    elif args.cmd == "arco":
        cmd_arco(args)
    elif args.cmd == "similitud":
        cmd_similitud(args)
    elif args.cmd == "reporte":
        cmd_reporte(args)
    elif args.cmd == "actualizar":
        cmd_actualizar(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
