#!/usr/bin/env python3
"""panel_pasos.py — Panel con los pasos del video en curso, para tenerlo al lado del chat. http://localhost:5098
Muestra el PASOS.md modificado más recientemente y se refresca solo. Solo lee."""
import html, http.server, pathlib, re, threading
import estructuras, historial
from pasos import LINEA, nombre

RAIZ = pathlib.Path(__file__).resolve().parent


COLORES = "#e63946 #f4a261 #2a9d8f #457b9d #8d6cab #e9c46a #6a994e #d1495b #3d5a80 #bc6c25 #7f8c8d".split()


def _color(tipo):
    orden = [t for t, _p in estructuras.TIPOS]
    return COLORES[orden.index(tipo) % len(COLORES)] if tipo in orden else "#7f8c8d"


def _barra(bloques) -> str:
    total = sum(b["chars"] for b in bloques) or 1
    partes = ""
    for b in bloques:
        pct = 100 * b["chars"] / total
        texto = html.escape(b["titulo"]) if pct >= 11 else f"{pct:.0f}%"
        partes += f"<i style='width:{pct:.2f}%;background:{_color(b['tipo'])}' title='{html.escape(b['titulo'])} · {pct:.0f}%'>{texto}</i>"
    return f"<div class=comp>{partes}</div>"


def barra_guion(carpeta) -> str:
    """Barra de la estructura propuesta y, debajo, las de los últimos videos del mismo canal."""
    bloques = estructuras.leer(carpeta)
    if not bloques:
        return ""
    total = sum(b["chars"] for b in bloques) or 1
    leyenda = "".join(f"<div class=b><b style='background:{_color(b['tipo'])}'></b><span>{n}. {html.escape(b['titulo'])}</span><em>{round(100 * b['chars'] / total)}%</em></div>"
                      for n, b in enumerate(bloques, 1))
    guion = carpeta / f"{carpeta.name}.txt"
    real = f" · escrito: {len(guion.read_text(encoding='utf-8')):,}" if guion.exists() else " · sin escribir"
    yo, canal = f"{carpeta.parent.name}/{carpeta.name}", estructuras.canal_de(carpeta)
    previas = [e for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo][-estructuras.ULTIMOS:]
    anteriores = "".join(f"<p>{html.escape(e['video'].split('/')[-1].replace('_', ' '))} · {e['fecha']}</p>{_barra(e['bloques'])}" for e in reversed(previas))
    return (f"<h2>Estructura propuesta</h2>{_barra(bloques)}<p>plan: {total:,} caracteres{real}</p>{leyenda}"
            f"<h2>Últimas usadas en este canal</h2>{anteriores or '<p>Todavía no hay otras guardadas.</p>'}")


_cache, _corriendo = {}, set()


def _calcular(carpeta, firma):
    import checklist_monetizacion
    try:
        _cache[carpeta] = (firma, checklist_monetizacion.revisar(carpeta, "render" if (carpeta / f"{carpeta.name}.mp3").exists() else "guion"))
    except Exception as e:
        _cache[carpeta] = (firma, [("No se pudo revisar", False, str(e)[:150])])
    _corriendo.discard(carpeta)


def momento_check(carpeta) -> bool:
    """Solo dos momentos: guion escrito y sin voz todavía, o ya en montaje/render (secciones 9 en adelante)."""
    if not (carpeta / f"{carpeta.name}.mp3").exists():
        return True
    seccion = 0
    for l in (carpeta / "PASOS.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"### (\d+)\.", l):
            seccion = int(m.group(1))
        elif (m := LINEA.match(l)) and m.group(1).strip() == "":
            return seccion >= 9
    return True


def check_list(carpeta) -> str:
    """Check list antidesmonetización. Se recalcula en segundo plano solo cuando cambia algún archivo del video."""
    if not (carpeta / f"{carpeta.name}.txt").exists() or not momento_check(carpeta):
        return ""
    firma = tuple((carpeta / f).stat().st_mtime if (carpeta / f).exists() else 0
                  for f in (f"{carpeta.name}.txt", "guion_marcado.md", "opinion.md", "metadata.json", "estructura.md"))
    viejo = _cache.get(carpeta)
    if (not viejo or viejo[0] != firma) and carpeta not in _corriendo:
        _corriendo.add(carpeta)
        threading.Thread(target=_calcular, args=(carpeta, firma), daemon=True).start()
    if not viejo:
        return "<h2>Check list antidesmonetización</h2><p>⏳ revisando…</p>"
    fallan = sum(not ok for _p, ok, _d in viejo[1])
    estado = f"<div class=mal>⛔ No se puede avanzar: faltan {fallan}</div>" if fallan else "<div class=bien>✅ Se puede avanzar</div>"
    meta = carpeta / "metadata.json"
    if fallan and meta.exists() and "checklist_exento" in meta.read_text(encoding="utf-8"):
        estado = "<div class=bien>⚠ Este video avanza por orden tuya; el candado aplica desde el próximo</div>"
    filas = "".join(f"<div class=paso>{'✅' if ok else '❌'} {html.escape(p)}{'' if ok else '<br><small>' + html.escape(d) + '</small>'}</div>" for p, ok, d in viejo[1])
    return "<h2>Check list antidesmonetización</h2>" + estado + filas


def pagina() -> str:
    archivos = sorted(RAIZ.glob("*/*/PASOS.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not archivos:
        cuerpo = "<h1>Sin video en curso</h1><p>Aparecerá cuando se cree la lista.</p>"
    else:
        p, grupos = archivos[0], []
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.startswith("### "):
                grupos.append((l[4:], []))
            elif (m := LINEA.match(l)) and grupos:
                texto = re.sub(r"<!--.*?-->| \(.*?\)", "", m.group(2)).strip()
                grupos[-1][1].append((m.group(1).strip().lower(), texto))
        total = sum(len(g[1]) for g in grupos)
        hechos = sum(e != "" for _, g in grupos for e, _t in g)
        actual = next((i for i, (_, g) in enumerate(grupos) if any(e == "" for e, _t in g)), None)
        cuerpo = (f"<h1>{html.escape(__import__('nombres').sin_codigo(p.parent.name).replace('_', ' ').title())}</h1>"
                  f"<div class=barra><i style='width:{100 * hechos // max(total, 1)}%'></i></div><p>{hechos} de {total}</p>")
        marcado = False
        for i, (titulo, pasos) in enumerate(grupos):
            listo = all(e for e, _t in pasos)
            cuerpo += f"<details {'open' if i == actual else ''}><summary>{'✅' if listo else '▶' if i == actual else '⬜'} {html.escape(re.sub(r"(\d+\. )(\w)(.*)", lambda x: x[1] + x[2] + x[3].lower(), titulo))}</summary>"
            for e, t in pasos:
                ahora = e == "" and not marcado
                marcado = marcado or ahora
                icono = "✅" if e == "x" else "➖" if e == "-" else "▶" if ahora else "⬜"
                cuerpo += f"<div class='paso{' ahora' if ahora else ''}'>{icono} {html.escape(t)}</div>"
            cuerpo += "</details>"
        cuerpo += barra_guion(p.parent)
        cuerpo = cuerpo.replace("<details", check_list(p.parent) + "<details", 1)  # arriba, bien a la vista
    return ("<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=4><title>Pasos del video</title><style>"
            ":root{color-scheme:light dark}body{font:15px -apple-system,sans-serif;margin:16px;max-width:720px}h1{font-size:19px;margin:0 0 8px}"
            ".barra{height:8px;background:#8884;border-radius:4px}.barra i{display:block;height:8px;background:#2a9d5c;border-radius:4px}"
            "details{border-top:1px solid #8884;padding:8px 0}summary{font-weight:600;cursor:pointer}.paso{padding:4px 0 4px 18px}"
            ".ahora{font-weight:700;background:#f0b42933;border-radius:6px}h2{font-size:16px;margin:18px 0 8px}.comp{display:flex;height:30px;border-radius:6px;overflow:hidden}.comp i{font:600 11px/30px -apple-system,sans-serif;color:#fff;text-align:center;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.b{display:flex;gap:8px;align-items:center;padding:2px 0;font-size:13px}.b b{width:11px;height:11px;border-radius:3px;flex:none}.b span{flex:1}.b em{font-style:normal;opacity:.7}.mal,.bien{font-weight:700;padding:8px;border-radius:6px}.mal{background:#e6394633}.bien{background:#2a9d5c33}</style>" + cuerpo)


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        datos = pagina().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 5098), H).serve_forever()
