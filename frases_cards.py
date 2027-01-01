#!/usr/bin/env python3
"""frases_cards.py — de qué habla la voz en el momento de cada card, en pocas palabras, para comprobar de un vistazo que la imagen cuadra.

  python3 frases_cards.py <carpeta>        resume las frases de todas las cards (o solo las que lleguen por stdin, una lista JSON)
Queda en 05-montaje/frases_cards.json: {frase exacta: resumen}. Si cambia el corte de una card, cambia su frase y se resume de nuevo.
"""
import bisect, json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
LOTE, CONTEXTO = 45, 6


def frases(carpeta, ventanas):
    """Las palabras que se oyen en cada (inicio, fin); una palabra es de la card donde cae su mitad."""
    import timeline_segmentar
    pal = timeline_segmentar.palabras(carpeta)
    mitad = [(a + b) / 2 for a, b, _t in pal]
    return [" ".join(t for _a, _b, t in pal[bisect.bisect_left(mitad, a):bisect.bisect_left(mitad, b)]) for a, b in ventanas]


def leer(carpeta):
    try:
        return json.loads((pathlib.Path(carpeta) / "05-montaje" / "frases_cards.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _pregunta(quien, antes, lote):
    return (f"Guion narrado de un documental sobre {quien}, partido en trozos seguidos. Di DE QUÉ HABLA cada trozo numerado, en 4 a 10 palabras: quién, qué y dónde "
            "(ejemplo: «las hijas de José Luis en la playa», «el cantante anuncia su trasplante de pulmón»).\n"
            "- Si el trozo dice «ella», «eso» o está cortado a media idea, resuélvelo con los trozos de alrededor.\n"
            "- Conserva los nombres, lugares, años y montos que diga ESE trozo. No adelantes lo que se dice en otro ni inventes nada.\n"
            "- Si es una pregunta o una duda, que se note («¿quién…?», «duda sobre…»): no la conviertas en un hecho.\n"
            'Responde SOLO un JSON con todos los números: {"1": "…", "2": "…"}\n\n'
            + ("Lo que se dijo justo antes (solo contexto): " + " ".join(antes) + "\n\n" if antes else "")
            + "\n".join(f"[{n}] {t}" for n, t in enumerate(lote, 1)))


def resumir(carpeta, lista):
    """lista: las frases de las cards, en orden. Resume las que falten."""
    import identidad
    carpeta = pathlib.Path(carpeta).resolve()
    lista, d = [t for t in lista if t.strip()], leer(carpeta)
    lotes = [(k, lista[k:k + LOTE]) for k in range(0, len(lista), LOTE) if any(t not in d for t in lista[k:k + LOTE])]
    if not lotes:
        return 0
    quien = identidad.quien(carpeta)

    def uno(x):
        k, lote = x
        for _ in range(2):
            try:
                r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                                    "--system-prompt", "Respondes solo JSON."], input=_pregunta(quien, lista[max(0, k - CONTEXTO):k], lote),
                                   capture_output=True, text=True, timeout=180)
                v = json.loads(re.search(r"\{.*\}", r.stdout, re.S).group(0))
                return {lote[int(n) - 1]: str(t).strip()[:110] for n, t in v.items() if str(n).isdigit() and 1 <= int(n) <= len(lote) and str(t).strip()}
            except Exception as e:
                error = str(e)[:120]
        print(f"  ⚠ {len(lote)} frases sin resumir: {error}", flush=True)
        return {}
    with ThreadPoolExecutor(6) as ex:
        nuevas = {t: r[0].upper() + r[1:] for h in ex.map(uno, lotes) for t, r in h.items()}
    f = carpeta / "05-montaje" / "frases_cards.json"
    f.with_suffix(".tmp").write_text(json.dumps({**nuevas, **leer(carpeta)}, ensure_ascii=False, indent=0), encoding="utf-8")
    f.with_suffix(".tmp").replace(f)
    print(f"  Frases de las cards resumidas: {len(nuevas)}", flush=True)
    return len(nuevas)


_lanzado = {}


def al_dia(carpeta, lista):
    """Desde el dashboard: resume en segundo plano lo que falte (como mucho una vez cada 3 minutos por video). True = aún faltan."""
    import time
    carpeta, d = pathlib.Path(carpeta).resolve(), leer(carpeta)
    if all(t in d for t in lista if t.strip()):
        return False
    if time.time() - _lanzado.get(carpeta, 0) >= 180:
        _lanzado[carpeta] = time.time()
        with open(RAIZ / "logs" / "frases_cards.log", "a") as log:
            p = subprocess.Popen([sys.executable, __file__, str(carpeta), "-"], cwd=RAIZ, stdin=subprocess.PIPE, stdout=log, stderr=log, start_new_session=True)
            p.stdin.write(json.dumps(lista).encode())
            p.stdin.close()
    return True


def de_un_video(carpeta):
    """Las frases de todas las cards de un video recién armado: planos fijos + huecos de relleno."""
    import armar_relleno, timeline_segmentar
    carpeta = pathlib.Path(carpeta).resolve()
    tl = json.loads((carpeta / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    fijos = [(s["start_seconds"], s["end_seconds"]) for s in tl]
    fin = timeline_segmentar.duracion_audio(carpeta, timeline_segmentar.palabras(carpeta))
    return frases(carpeta, sorted(fijos + [(x[0], x[1]) for x in armar_relleno.casillas(carpeta, fin, fijos)]))


if __name__ == "__main__":
    resumir(sys.argv[1], json.load(sys.stdin) if sys.argv[2:] == ["-"] else de_un_video(sys.argv[1]))
