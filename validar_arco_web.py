"""validar_arco_web.py — Pestaña «Validar arco» (http://localhost:5097/validar-arco).
Eliges un arco (o creas uno nuevo), pegas canales de referencia y la app:
  1) baja los subtítulos originales y MIDE su estructura (medir_referentes.py),
  2) compara contra lo que usamos hoy en ese arco,
  3) propone cambios; tú aprobas «Aplicar» y se guardan en config/arcos_fichas.json (con copia),
  4) opcionalmente redacta los bloques del arco con IA y, si te gustan, los guarda en el archivo del arco (con copia).
Nada se aplica solo."""
import json, pathlib, re, shutil, threading, time

from flask import jsonify, request

import animaciones, arcos_fichas, medir_referentes, reglas_gancho

RAIZ = pathlib.Path(__file__).resolve().parent
DATOS = RAIZ / "config" / "arcos_validar"
ARCHIVOS_ARCO = pathlib.Path.home() / ".claude" / "skills" / "pipeline" / "arcos"
_estado = {}          # arco -> {"ocupado": bool, "log": str}
_cerrojo = threading.Lock()


def arcos():
    d = dict(animaciones.ARCOS)
    for k, f in arcos_fichas.todas().items():
        d.setdefault(k, f.get("nombre") or f"Arco {k}")
    return dict(sorted(d.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 999))


def _num(a):
    return str(a or "").split(" ")[0]


def _datos(n):
    f = DATOS / f"{n}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _guardar(n, d):
    DATOS.mkdir(parents=True, exist_ok=True)
    (DATOS / f"{n}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _nuestro(n):
    import escritor_guion
    return {"caracteres": escritor_guion.minutos_de({"arco": n}) * 1000, "afirmativas": reglas_gancho.afirmativas(n),
            "tipo": reglas_gancho.tipo(n)}


def filas(n, r):
    """Cuadro «ellos vs. nosotros»: (qué, ellos, nosotros, estado)."""
    nu = _nuestro(n)
    af = nu["afirmativas"]
    nom = (reglas_gancho.TIPOS.get(nu["tipo"]) or {}).get("nombre") or "sin regla de gancho"
    v, N = r["videos"], r["videos"]
    ch = r["caracteres"]
    ok_largo = abs(nu["caracteres"] - ch) <= 0.1 * ch
    out = [
        ("Largo del guion (caracteres)", f"{ch:,.0f} (rango {r['caracteres_rango'][0]:,}–{r['caracteres_rango'][1]:,}) ≈ {r['minutos']:.0f} min", f"{nu['caracteres']:,} (±10 %)", "✅" if ok_largo else "❌"),
        ("Dónde cae la promesa", f"{r['promesa_pct']} % del video" if r["promesa_pct"] is not None else "no la encontré", "primeros 5.000 caracteres" if af else "no se mide", "ℹ️"),
        ("Puente «para entender…, hay que volver a…»", f"{r['con_puente']} de {N} videos", "se exige" if af else "no se exige", "✅" if (r["con_puente"] >= 0.6 * N) == af else "❌"),
        ("Forma del gancho", "promesas afirmativas" if (r["preguntas_2500"] or 0) <= 1 else "con preguntas", nom, "✅" if ((r["preguntas_2500"] or 0) <= 1) == af else "❌"),
        ("Preguntas (¿) en los primeros 2.500 caracteres", f"mediana {r['preguntas_2500']}", "pocas" if af else "mín. 4", "✅" if ((r["preguntas_2500"] or 0) <= 1) == af else "❌"),
        ("Preguntas (¿) en todo el guion", f"mediana {r['preguntas']} (rango {r['preguntas_rango'][0]}–{r['preguntas_rango'][1]})", "pocas" if af else "mín. 10", "✅" if ((r["preguntas"] or 0) <= 10) == af else "❌"),
        ("Pedido de suscripción", f"{r['con_suscripcion']} de {N} videos la mencionan", "no se pide" if af else "se pide antes de la mitad", "✅" if (r["con_suscripcion"] <= 0.25 * N) == af else "❌"),
        ("Cierre que le habla a quien escucha", f"{r['con_cierre']} de {N} videos", "se exige" if af else "cierre manda a otro video", "✅" if (r["con_cierre"] >= 0.6 * N) == af else "❌"),
        ("Frase media / frases cortas (≤8 palabras)", f"{r['frase_media']} palabras / {r['frases_cortas_pct']} %", "8 a 22 palabras", "✅" if 8 <= (r["frase_media"] or 0) <= 22 else "❌"),
        ("Texto repetido entre sus videos", f"{r['repeticion_pct']} %" if r["repeticion_pct"] is not None else "—", "tope 2 %", "ℹ️"),
    ]
    return [list(x) for x in out]


def _hilo(n, fuentes, cuantos):
    est = _estado[n]
    log = lambda m: est.__setitem__("log", est["log"] + str(m) + "\n")
    try:
        informe = medir_referentes.analizar(fuentes, cuantos, DATOS / n / "subs", log)
        informe["filas"] = filas(n, informe["resumen"])
        d = _datos(n)
        d.update(fuentes=fuentes, cuantos=cuantos, informe=informe)
        _guardar(n, d)
        log(f"✅ Listo: {informe['resumen']['videos']} videos medidos")
    except Exception as ex:
        log(f"⛔ {str(ex)[:400]}")
    finally:
        est["ocupado"] = False


def lista():
    return jsonify(arcos=arcos(), fichas=arcos_fichas.todas())


def datos():
    n = _num(request.args.get("arco"))
    d = _datos(n)
    est = _estado.get(n, {"ocupado": False, "log": ""})
    arch = ARCHIVOS_ARCO / f"arco_{n}.md"
    nu = _nuestro(n) if n in arcos() else {}
    import checklist_arco
    try:
        cl, cada = (checklist_arco.revisar(n) if n in arcos() else []), checklist_arco.EN_CADA_VIDEO
    except Exception as ex:
        cl, cada = [("Error", "No se pudo revisar", "❌", str(ex)[:200], "")], []
    return jsonify(checklist=cl, cada_video=cada, ocupado=est["ocupado"], log=est["log"], fuentes=d.get("fuentes", []), cuantos=d.get("cuantos", 8), informe=d.get("informe"),
                   ficha=arcos_fichas.de(n), nuestro=nu, archivo_existe=arch.exists(),
                   archivo=arch.read_text(encoding="utf-8") if arch.exists() else "", borrador=d.get("borrador", ""))


def analizar():
    b = request.get_json() or {}
    n = _num(b.get("arco"))
    fuentes = [u.strip() for u in b.get("fuentes", []) if u.strip().startswith(("http://", "https://"))]
    if not fuentes:
        return jsonify(error="Pega al menos un canal o video de referencia (empieza con https://)")
    cuantos = min(12, max(3, int(b.get("cuantos") or 8)))
    with _cerrojo:
        if any(e["ocupado"] for e in _estado.values()):
            return jsonify(error="Ya hay un análisis en marcha; espera a que termine")
        if n == "nuevo":
            nombre = (b.get("nombre") or "").strip()
            if len(nombre) < 3:
                return jsonify(error="Ponle nombre al arco nuevo")
            n = arcos_fichas.siguiente_numero(arcos())
            arcos_fichas.guardar(n, nombre=nombre)
            animaciones.ARCOS[n] = nombre
            animaciones.MINUTOS.setdefault(n, 30)
        elif n not in arcos():
            return jsonify(error="Ese arco no existe")
        _estado[n] = {"ocupado": True, "log": ""}
    d = _datos(n)
    d.update(fuentes=fuentes, cuantos=cuantos)
    _guardar(n, d)
    threading.Thread(target=_hilo, args=(n, fuentes, cuantos), daemon=True).start()
    return jsonify(error="", arco=n)


def aplicar():
    """Guarda en la ficha del arco lo que la medición propone (largo y forma de gancho)."""
    n = _num((request.get_json() or {}).get("arco"))
    inf = _datos(n).get("informe")
    if not inf:
        return jsonify(error="Primero analiza los canales de referencia")
    c = inf["propuesta"]["cambios"]
    if not c:
        return jsonify(error="La medición no propone ningún cambio automático para este arco")
    ficha = arcos_fichas.guardar(n, minutos=c.get("minutos"), tipo_gancho=c.get("tipo_gancho"), medido=f"{inf['resumen']['videos']} videos, {inf['fecha']}")
    if ficha.get("minutos"):
        animaciones.MINUTOS[n] = ficha["minutos"]
    inf["filas"] = filas(n, inf["resumen"])
    d = _datos(n)
    d["informe"] = inf
    _guardar(n, d)
    return jsonify(error="", ficha=ficha)


def redactar():
    """Borrador de los bloques del arco, con IA, a partir de lo medido y de ejemplos de los referentes. No guarda nada en el arco."""
    n = _num((request.get_json() or {}).get("arco"))
    d = _datos(n)
    inf = d.get("informe")
    if not inf:
        return jsonify(error="Primero analiza los canales de referencia")
    subs = sorted((DATOS / n / "subs").glob("*.txt"))[:3]
    ej = "\n\n".join(f"--- Ejemplo {i + 1}: inicio y final ---\n{t[:1700]}\n[...]\n{t[-600:]}" for i, t in enumerate(f.read_text(encoding="utf-8") for f in subs))
    actual = ARCHIVOS_ARCO / f"arco_{n}.md"
    pide = (f"Arco «{arcos().get(n, n)}». Medición de {inf['resumen']['videos']} videos de canales de referencia:\n{json.dumps(inf['resumen'], ensure_ascii=False)}\n"
            f"Notas: {' '.join(inf['propuesta']['notas'])}\n\n"
            f"Archivo actual del arco (puede no existir):\n{actual.read_text(encoding='utf-8') if actual.exists() else '(no existe)'}\n\n{ej}\n\n"
            "Escribe el archivo del arco en español, en markdown, con: (1) una tabla «Bloque | % de la duración | Qué hace» de 8 a 10 bloques que describa la estructura de estos ejemplos "
            "(gancho, promesa, puente, cuerpo, prueba, cierre); marca como «estimado» los porcentajes que la medición no cubre; (2) una lista corta de reglas (escenas con fecha/hora/lugar, cabos abiertos, cierre, qué NO hacer). "
            "Copia la TÉCNICA, nunca los hechos ni frases de los ejemplos. Si el arco trata personas reales, solo hechos con fuente. Máx. 450 palabras. Solo el markdown.")
    import escritor_guion
    try:
        txt = escritor_guion.claude(pide, "Eres un analista de guiones de YouTube de alta retención.", 600)
    except Exception as ex:
        return jsonify(error=str(ex)[:300])
    d["borrador"] = txt
    _guardar(n, d)
    return jsonify(error="", texto=txt)


def guardar_archivo():
    b = request.get_json() or {}
    n, txt = _num(b.get("arco")), (b.get("texto") or "").strip()
    if not n.isdigit() or n not in arcos() or len(txt) < 200:
        return jsonify(error="Falta el arco o el texto es muy corto")
    ARCHIVOS_ARCO.mkdir(parents=True, exist_ok=True)
    f = ARCHIVOS_ARCO / f"arco_{n}.md"
    if f.exists():
        c = DATOS / "_backup"
        c.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, c / f"arco_{n}_{time.strftime('%Y%m%d_%H%M%S')}.md")
    cabecera = "> **Antes de escribir:** la duración y la referencia salen de `parametros.json` (ventana 5097/guion) y mandan sobre cualquier cifra.\n\n"
    f.write_text(txt if txt.startswith(">") else cabecera + txt, encoding="utf-8")
    return jsonify(error="", ruta=str(f))


PAGINA = """<!doctype html><meta charset=utf-8><title>Validar arco</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:1000px}input,select,button,textarea{font:inherit}
select,input,textarea{box-sizing:border-box;padding:10px;border-radius:8px;border:1px solid #333a55;background:#151a2c;color:#fff}
textarea{width:100%}button{background:#6d4cff;color:#fff;border:0;border-radius:8px;padding:11px 20px;cursor:pointer;margin:10px 8px 0 0}button:disabled{opacity:.5;cursor:wait}
.sec{background:#121728;border:1px solid #25304f;border-radius:12px;padding:14px;margin:14px 0}h3{margin:6px 0 8px}small,.m{color:#9aa3bd}a{color:#8fb7ff}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #25304f;padding:7px 8px;text-align:left;vertical-align:top;font-size:14px}th{color:#9aa3bd}
pre{background:#0f1424;padding:10px;border-radius:8px;white-space:pre-wrap;max-height:200px;overflow:auto}.a{background:#1d2b22;padding:10px;border-radius:8px}.e{background:#33191f;padding:10px;border-radius:8px}</style>
<p><a href="/">← Estilos</a> · <a href="/crear">Crear</a></p>
<h2>🔎 Validar arco</h2>
<p class=m>Elige un arco (o crea uno nuevo), pega los canales de referencia y la app mide su estructura, la compara con la nuestra y propone cambios. Nada se aplica sin tu OK.</p>
<div class=sec><h3>1. Arco y canales de referencia</h3>
<select id=arco></select> <input id=nombre placeholder="Nombre del arco nuevo" style="display:none;width:260px">
<p><textarea id=fuentes rows=4 placeholder="Un canal o video por línea. Ej.: https://www.youtube.com/@Canal/videos"></textarea></p>
<label>Videos por canal: <select id=cuantos><option>5</option><option selected>8</option><option>10</option><option>12</option></select></label>
<button id=bgo>🔎 Analizar referencias</button> <small>Tarda unos minutos: baja los subtítulos con pausas de 6 s para que YouTube no bloquee.</small>
<div id=msg></div><pre id=log style="display:none"></pre></div>
<div id=checklist></div>
<div id=informe></div>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
async function api(u,b){const r=await fetch(u,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{});return r.json()}
let tmr=null;
function aviso(t,mal){$('msg').innerHTML=t?`<p class="${mal?'e':'a'}">${esc(t)}</p>`:''}
async function lista(sel){const d=await api('/validar-arco/lista');const a=$('arco');a.innerHTML='';
 for(const [k,v] of Object.entries(d.arcos))a.add(new Option(`Arco ${k} — ${v}`+(d.fichas[k]&&d.fichas[k].tipo_gancho?' ✓ medido':''),k));
 a.add(new Option('➕ Crear arco nuevo…','nuevo'));if(sel)a.value=sel;cargar()}
async function cargar(){const n=$('arco').value;$('nombre').style.display=n=='nuevo'?'':'none';
 if(n=='nuevo'){$('fuentes').value='';$('informe').innerHTML='';$('checklist').innerHTML='<div class=sec><p class=m>Al crearlo aparece aquí su check list con lo que le falta.</p></div>';$('log').style.display='none';return}
 const d=await api('/validar-arco/datos?arco='+encodeURIComponent(n));
 if(!$('fuentes').dataset.n||$('fuentes').dataset.n!=n){$('fuentes').value=(d.fuentes||[]).join('\\n');$('fuentes').dataset.n=n}
 $('cuantos').value=d.cuantos||8;$('bgo').disabled=d.ocupado;
 pintarLista(n,d);
 $('log').style.display=d.log?'':'none';$('log').textContent=d.log;$('log').scrollTop=1e9;
 if(d.ocupado){clearTimeout(tmr);tmr=setTimeout(cargar,4000);return}
 informe(n,d)}
function pintarLista(n,d){const l=d.checklist||[],mal=l.filter(x=>x[2]=='❌').length,av=l.filter(x=>x[2]=='⚠️').length;let g='';
 let h=`<div class=sec><h3>✅ Check list del arco ${esc(n)}</h3><p class="${mal?'e':'a'}">${mal?`Faltan ${mal} puntos obligatorios.`:'Completo: se puede producir.'}${av?` Hay ${av} avisos.`:''}</p><table>`;
 for(const x of l){if(x[0]!=g){g=x[0];h+=`<tr><th colspan=3>${esc(g)}</tr>`}h+=`<tr><td>${x[2]} ${esc(x[1])}<td>${esc(x[3])}<td class=m>${esc(x[4])}</tr>`}
 h+='</table></div><div class=sec><h3>Lo que la app revisa en cada video</h3><table>'+(d.cada_video||[]).map(x=>`<tr><td>${esc(x[0])}<td>${esc(x[1])}</tr>`).join('')+'</table></div>';
 $('checklist').innerHTML=h}
function informe(n,d){const i=d.informe;if(!i){$('informe').innerHTML='';return}
 const r=i.resumen,p=i.propuesta,c=p.cambios||{};
 let h=`<div class=sec><h3>2. Ellos vs. nosotros <small>(${r.videos} videos medidos, ${esc(i.fecha)})</small></h3><table><tr><th>Qué se mide<th>Referentes<th>Nuestro hoy<th></tr>`;
 for(const f of i.filas)h+=`<tr><td>${esc(f[0])}<td>${esc(f[1])}<td>${esc(f[2])}<td>${f[3]}</tr>`;
 h+='</table></div>';
 h+=`<div class=sec><h3>3. Qué propongo</h3>`;
 if(Object.keys(c).length)h+=`<p>${c.minutos?`Largo objetivo: <b>${c.minutos} min (≈${(c.minutos*1000).toLocaleString('es')} caracteres)</b>. `:''}${c.tipo_gancho?`Gancho: <b>${esc(c.tipo_gancho.replace('_',' '))}</b>.`:''}</p>`;
 else h+='<p>Sin cambios automáticos.</p>';
 h+=(p.notas||[]).map(x=>`<p class=m>• ${esc(x)}</p>`).join('');
 if(d.ficha&&d.ficha.fecha)h+=`<p class=a>Ya aplicado el ${esc(d.ficha.fecha)}: ${d.ficha.minutos||'—'} min, gancho ${esc(d.ficha.tipo_gancho||'sin cambio')}.</p>`;
 h+=`<button id=bap ${Object.keys(c).length?'':'disabled'}>✅ Aplicar al arco</button><button id=bre>✍ Redactar los bloques con IA</button></div>`;
 h+=`<div class=sec id=bl style="display:${(d.borrador||d.archivo)?'':'none'}"><h3>4. Bloques del arco (archivo arco_${esc(n)}.md)</h3><small>${d.borrador?'Borrador de la IA (editable). Tu archivo actual queda con copia.':'Archivo actual del arco (editable).'}</small>
  <textarea id=txt rows=16>${esc(d.borrador||d.archivo)}</textarea><button id=bgu>💾 Guardar como archivo del arco</button></div>`;
 h+=`<div class=sec><h3>Videos medidos</h3><table><tr><th>Video<th>Caracteres<th>Promesa %<th>Puente %<th>¿ en 2.500<th>Cierre</tr>`+
  i.videos.map(v=>`<tr><td>${esc(v.titulo||v.id).slice(0,70)}<td>${v.caracteres.toLocaleString('es')}<td>${v.promesa_pct??'—'}<td>${v.puente_pct??'—'}<td>${v.preguntas_2500}<td>${v.cierre?'✅':'—'}</tr>`).join('')+'</table></div>';
 $('informe').innerHTML=h;
 $('bap').onclick=async()=>{if(!confirm(`Aplicar al arco ${n}: largo ${c.minutos||'—'} min y gancho ${c.tipo_gancho||'sin cambio'}? (queda copia del archivo anterior)`))return;
  const x=await api('/validar-arco/aplicar',{arco:n});aviso(x.error||'Aplicado: ya lo usan el escritor y el semáforo (sin reiniciar).',!!x.error);cargar()};
 $('bre').onclick=async()=>{$('bre').disabled=true;aviso('Redactando… (1 a 2 minutos)');const x=await api('/validar-arco/redactar',{arco:n});$('bre').disabled=false;
  if(x.error){aviso(x.error,true);return}aviso('Borrador listo: léelo y edítalo antes de guardar.');cargar()};
 if($('bgu'))$('bgu').onclick=async()=>{if(!confirm(`Guardar este texto como archivo del arco ${n}? (queda copia del anterior)`))return;
  const x=await api('/validar-arco/guardar-archivo',{arco:n,texto:$('txt').value});aviso(x.error||'Guardado en '+x.ruta,!!x.error)}}
$('arco').onchange=()=>{$('fuentes').dataset.n='';cargar()};
$('bgo').onclick=async()=>{const n=$('arco').value;aviso('');
 const x=await api('/validar-arco/analizar',{arco:n,nombre:$('nombre').value,cuantos:$('cuantos').value,fuentes:$('fuentes').value.split('\\n')});
 if(x.error){aviso(x.error,true);return}await lista(x.arco);}
lista()
</script>"""


def vista():
    return PAGINA
