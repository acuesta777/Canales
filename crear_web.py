"""Crear video: http://localhost:5097/crear — llenas los datos y sale el texto para pegar en una sesión nueva de Claude Code."""
import re

from flask import jsonify, redirect, render_template_string, request

import animaciones
import angulo_web
import canales_web
import checklist_web
import escritor_guion
import motor_web
import pasos_web
import estilos
import proyectos_web
import voz_web

PAGINA = """<!doctype html><meta charset=utf-8><title>Crear video</title>
<style>body{background:#0b0e1a;color:#e8eaf2;font:15px system-ui;margin:24px;max-width:760px;margin:24px auto}h1{text-align:center}.pasos{display:flex;justify-content:space-between;margin-bottom:26px;color:#7d86a3;font-size:12px;text-transform:uppercase;text-align:center}
.pasos b{display:block;margin:0 auto 6px;width:34px;height:34px;line-height:34px;border-radius:50%;background:#1b2138}.pasos .on{color:#b9a8ff}.pasos .on b{background:#6d4cff;color:#fff}
.caja{background:#121728;border:1px solid #232b47;border-radius:14px;padding:18px;margin-top:18px}h3{margin:0}h3 i{display:inline-block;width:26px;height:26px;line-height:26px;text-align:center;border-radius:50%;background:#6d4cff;font-style:normal;font-size:13px;margin-right:8px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin-top:14px}.g label{margin:0;border:2px solid #25304f;border-radius:12px;overflow:hidden;cursor:pointer;color:#e8eaf2}
.g label:has(input:checked){border-color:#2fd39a}.g img,.g .sin{width:100%;aspect-ratio:16/9;object-fit:cover;display:flex;align-items:center;justify-content:center;background:#1b2138}.g span{display:block;padding:8px}.g small,.info small{display:block;color:#9aa3bd;font-size:12px;margin-top:4px}
.sel{display:flex;gap:14px;align-items:center;margin-top:14px}.sel>img,.sel>.sin{width:190px;flex:none;aspect-ratio:16/9;object-fit:cover;border-radius:10px;display:flex;align-items:center;justify-content:center;background:#1b2138}.info{flex:1}.sel button{margin:0;background:#25304f}.g[hidden]{display:none}.chips{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px}.chips label,.chips .no{margin:0;border:1px solid #2a3354;border-radius:20px;padding:7px 14px;font-size:13px;cursor:pointer;color:#9aa3bd}.chips label:has(input:checked){border-color:#6d4cff;color:#fff}.chips input{display:none}.chips .no{opacity:.45;cursor:default}.chips label:has(input[type=checkbox])::before{content:'○ '}.chips label:has(input[type=checkbox]:checked)::before{content:'● ';color:#8f75ff}.tabs{display:flex;margin-top:18px;border-bottom:1px solid #2a3354}.tabs label{flex:1;margin:0;text-align:center;padding:10px;cursor:pointer;font-size:14px}.tabs label:has(input:checked){color:#fff;border-bottom:2px solid #8f75ff}.tabs input{display:none}.voces{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}.voz{border:2px solid #25304f;border-radius:12px;padding:10px}.voz:has(input:checked){border-color:#2fd39a}.voz.no{opacity:.45}.voz label{margin:0;color:#e8eaf2}.voz small{display:block;color:#9aa3bd;min-height:16px}.voz audio{width:100%;height:32px;margin-top:6px}#lista_chk{margin-top:12px;font-size:14px;line-height:1.8}#revisar{background:#25304f}.viral,#aporte,#doc{margin-top:8px;height:110px}#otroguion{margin-top:8px;background:#25304f;padding:7px 14px}[hidden]{display:none!important}.chips i{width:1px;height:20px;background:#2a3354}label{display:block;margin-top:14px;color:#9aa3bd;font-size:13px}
input,select,textarea{width:100%;box-sizing:border-box;background:#151b31;color:#e8eaf2;border:1px solid #2a3354;border-radius:8px;padding:9px;font:inherit}input[type=checkbox]{width:auto}
input[type=range]{padding:0}textarea{height:190px}#prompt{height:110px}#borrador{height:420px}.paso{height:130px;margin:8px 0 16px}#estructura{height:260px;margin-top:8px}#aviso_arco{white-space:pre-wrap;color:#ffd479;font-size:13px}button:disabled{opacity:.4;cursor:default}#logvoz{white-space:pre-wrap;font-size:12px;color:#9aa3bd}#audios audio{width:100%;margin-bottom:8px}button{font:inherit;color:#fff;background:#6d4cff;border:0;border-radius:8px;padding:10px 18px;margin-top:14px;cursor:pointer}</style>
<div class=pasos><div class=on><b>1</b>Detalles</div><div><b>2</b>Línea de tiempo</div><div><b>3</b>Dashboard</div><div><b>4</b>Video</div></div>
<h1>¿Qué quieres crear?</h1>
<p style="text-align:center"><small><span id=dir></span> Se guarda solo · <a style="color:#8fb7ff" href="/crear?p=nuevo">➕ Nuevo video</a> · <a style="color:#8fb7ff" href="/proyectos">📁 Proyectos</a></small></p>
<div class=caja><h3><i>1</i>Estilo</h3><small>Mira la muestra y elige cómo quieres que se vea. Formato horizontal 16:9.</small>
<div class=sel><div id=muestra class=sin>El de siempre</div><div class=info><b id=nombre>Normal del arco</b><small id=resumen>El estilo propio del arco, sin clonar ningún canal.</small></div><button type=button id=cambiar>Cambiar</button></div>
<div class=chips><label><input type=radio name=formato checked> ▭ Horizontal 16:9</label><span class=no title="Tu pipeline todavía no hace videos verticales">▯ Vertical 9:16 (todavía no)</span><i></i>
<label><input type=checkbox id=musica checked> Música de fondo</label><label><input type=checkbox id=efectos checked> Efectos de sonido</label></div>
<div id=lista class=g hidden>
<label><div class=sin>El de siempre</div><span><input type=radio name=est value="" checked> <b>Normal del arco</b><small>El estilo propio del arco.</small></span></label>
{% for e in fichas %}<label><img src="/img/{{e.slug}}.jpg"><span><input type=radio name=est value="{{e.slug}}"> <b>{{e.canal}}</b><small>{{e.resumen}}</small></span></label>{% endfor %}</div></div>
<div class=caja><h3><i>2</i>Video</h3>
<label>Canal</label><div class=chips id=chips_canal>{% for x in registro %}<label data-canal="{{x.nombre}}" title="{{x.descripcion}}" data-codigo="{{x.codigo}}" data-nicho="{{x.nicho}}" {% if x.estado != 'activo' %}hidden{% endif %}><input type=radio name=canal value="{{x.nombre}}">{{x.codigo}} · {{x.nombre}}</label>{% endfor %}</div>
<details id=admin_canales><summary>⚙ Crear o administrar canales</summary>
<p><input id=nc_nombre placeholder="Nombre del canal nuevo" maxlength=60><input id=nc_desc placeholder="Descripción (de qué trata)" maxlength=200><select id=nc_nicho>{% for n in nichos %}<option>{{n}}</option>{% endfor %}</select><button type=button id=nc_crear>➕ Crear canal</button> <small id=nc_msg></small></p>
{% for x in registro %}<div class=fila_canal data-canal="{{x.nombre}}" style="display:flex;gap:8px;align-items:center;margin:6px 0"><b style="min-width:220px">{{x.codigo}} · {{x.nombre}}</b><input class=c_desc value="{{x.descripcion}}" placeholder="Descripción" maxlength=200 style="flex:1;margin:0"><select class=c_nicho title="Tipo de video" style="width:auto;margin:0"><option value="">Tipo de video…</option>{% for n in nichos %}<option {{'selected' if x.nicho == n}}>{{n}}</option>{% endfor %}</select><select class=c_estado style="width:auto;margin:0"><option value=activo>Activo</option><option value=inactivo {% if x.estado == 'inactivo' %}selected{% endif %}>Inactivo</option></select></div>{% endfor %}
<small>Los inactivos (por ejemplo, desmonetizados) no salen arriba, pero conservan su historial.</small></details>
<div hidden><label>Tipo de video</label><select id=nicho>{% for n in nichos %}<option>{{n}}</option>{% endfor %}</select></div>
<label>Personaje o tema</label><input id=personaje placeholder="Ej.: Carlos Slim">
<p><small id=carpeta_prev></small></p>
<label>Arco</label><select id=arco><option value="">Elige…</option>{% for k, v in arcos.items() %}<option value="{{k}} — {{v}}">Arco {{k}} — {{v}}</option>{% endfor %}</select>
<label id=caja_intro hidden><input id=intro type=checkbox checked> Poner la intro del arco 8</label>
<label id=caja_ficcion hidden><input id=ficcion type=checkbox checked> Historia de ficción (inventada; si no, artistas reales)</label>
<label><input id=opinion type=checkbox checked> Mi opinión al final (si la apagas, no se escribe ni se graba)</label>
<label>Video de referencia (de aquí salen los clips)</label><div id=refs><small>Escribe el personaje y busco en tu carpeta de iCloud.</small></div>
<textarea id=url hidden></textarea>
<div id=elegidos></div><small id=precorte></small><input id=pegar placeholder="Pega aquí un enlace de YouTube y pulsa Enter">
<label><input id=soloclips type=checkbox checked> Usar el video solo para clips (más rápido: no lo transcribe; se salta 2.2)</label>
<label>Carpeta con fotos del protagonista (opcional)</label><input id=fotos placeholder="/Users/…/Downloads/fotos"></div>
<div class=caja><h3><i>3</i>Datos del guion</h3>
<p><a id=verhist target=_blank style="color:#8fb7ff" hidden>📊 Ver estructuras ya usadas en este canal ↗</a></p>
<p><small>El guion siempre lo escribo yo. Los datos y el orden salen del video de los clips; los guiones virales (opcionales) solo dan gancho y ritmo.</small></p>
<label>Duración: <b id=vm>24</b> min</label><input id=minutos type=range min=10 max=70 value=24>
<small id=durinfo></small> <button type=button id=otradur>🎲 Otra duración</button><input type=checkbox id=durfijada hidden>
<label><input id=prueba type=checkbox> Canal de prueba (15 a 17 minutos)</label>
<label><input id=corta type=checkbox> ⚡ Prueba corta de 10 minutos (solo para probar el proceso, no se publica)</label>
</div>
<div class=caja><h3><i>4</i>Investigación (pasos 2.1 a 2.3)</h3>
<div id=opciones_ang style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0"><button type=button data-op=video>🎬 Partir de un video viral</button><button type=button data-op=doc>📄 Pegar mi documento analizado</button><button type=button data-op=viral>✍ Pegar un guion viral</button></div>
<div data-panel=video>
{{panel_angulo|safe}}
</div>
<div data-panel=doc hidden>
<label>Documento / hueco encontrado (opcional; tu análisis de lo que nadie está contando)</label><textarea id=doc placeholder="Pega aquí tu documento. Si el canal ya está investigado, se llena con su ángulo."></textarea>
</div>
<div data-panel=viral hidden>
<div id=virales><textarea class=viral placeholder="Opcional: pega aquí un guion viral que te inspire"></textarea><button type=button id=otroguion>+ Añadir otro guion</button> <small>De cada uno leo solo el principio: no hace falta pegarlo entero.</small></div>
</div>
<script>{const bs=[...document.querySelectorAll('#opciones_ang button')],ver=o=>{for(const b of bs)b.style.background=b.dataset.op===o?'#6d4cff':'#25304f';for(const d of document.querySelectorAll('[data-panel]'))d.hidden=d.dataset.panel!==o};
for(const b of bs)b.onclick=e=>{e.preventDefault();ver(b.dataset.op)};ver('video')}</script>
<small>«Hacer» trabaja, tú revisas y «Aprobar» guarda el paso.</small>
<p>📚 <b>2.1 · Historial y parecido con videos anteriores</b>: lo reviso yo solo <span id="m_historial"></span> <span id=alerta></span></p>
<div id=paso22>{% for k, n, t, b in pasos if k == "referente" %}<label>{{n}} · {{t}} <span id="m_{{k}}"></span></label><button type=button data-h="{{k}}">{{b}}</button> <button type=button data-a="{{k}}">✅ Aprobar</button> <span id="f_{{k}}"></span><textarea class=paso id="t_{{k}}"></textarea>{% endfor %}</div><p id=sin22 hidden><small>2.2 · Analizar el video referente: no hace falta, el video es solo para clips.</small></p>
<details id=paso23 style="margin:12px 0"><summary style="cursor:pointer"><b>2.3 · Ficha completa del ángulo</b> (ábrela después de elegir el ángulo)</summary>
{% for k, n, t, b in pasos if k == "angulo" %}<label>{{n}} · {{t}} <span id="m_{{k}}"></span></label><button type=button data-h="{{k}}">{{b}}</button> <button type=button data-a="{{k}}">✅ Aprobar</button> <span id="f_{{k}}"></span><textarea class=paso id="t_{{k}}"></textarea>{% endfor %}
</details>
</div>
<div class=caja><h3><i>5</i>Estructura, narrador y arranque (paso 4.1)</h3>
<label>Estructura (primero se aprueba, como en el pipeline)</label><button type=button id=proponer>🧱 Proponer estructura</button> <span id=fase3></span>
<p id=aviso_arco></p><textarea id=estructura placeholder="Aquí aparece la tabla de bloques; puedes corregirla antes de aprobar"></textarea><button type=button id=aprobar>✅ Aprobar estructura</button>
</div>
<div class=caja><h3><i>6</i>Guion (paso 5.1)</h3>
<label>Tu prompt (puedes cambiarlo; la cifra de palabras sigue a la barra)</label><textarea id=prompt>Créame un guion de unas 3792 palabras. Gancho de 15 a 20 segundos muy llamativo que deje una pregunta abierta, buenos cliffhangers y buena retención. Información real: puedes dramatizar, no mentir. Un pedido de suscripción con un motivo ligado al contenido en la primera parte y al final recomienda otro video en pantalla.</textarea>
<button type=button id=escribir>✨ Escribir guion</button> <span id=fase></span>
<label>Guion (puedes corregirlo aquí)</label><textarea id=borrador placeholder="Aquí aparece el guion"></textarea><small id=cuenta></small>
</div>
<div class=caja><h3><i>7</i>Validar, check list, tu aporte y semáforo (pasos 5.2 a 5.4)</h3>
{{ espectador|safe }}
{% for k, n, t, b in pasos if k == "validar" %}<label>{{n}} · {{t}} <span id="m_{{k}}"></span></label><button type=button data-h="{{k}}">{{b}}</button> <button type=button data-a="{{k}}">✅ Aprobar</button> <span id="f_{{k}}"></span><textarea class=paso id="t_{{k}}"></textarea>{% endfor %}
<label>5.3 · Check list antidesmonetización</label><button type=button id=revisar style="display:none">✅ Revisar check list</button><small>Se revisa sola cada vez que el guion cambia.</small><div id=lista_chk></div>
<label>Tu aporte (te sugiero uno al escribir el guion; cámbialo con tus palabras y apruébalo)</label><textarea id=aporte placeholder="Aparece después del guion"></textarea>
<label><input id=apruebo type=checkbox> Lo apruebo: va al final del guion</label> <button type=button id=otroaporte>↻ Otra sugerencia</button> <span id=fase2></span>
{% for k, n, t, b in pasos if k == "semaforo" %}<label>{{n}} · {{t}} <span id="m_{{k}}"></span></label><button type=button data-h="{{k}}">{{b}}</button> <button type=button data-a="{{k}}">✅ Aprobar</button> <span id="f_{{k}}"></span><textarea class=paso id="t_{{k}}"></textarea>{% endfor %}
<p><b>Lo que falta:</b> <span id=faltan>—</span></p>
</div>
<div class=caja><h3><i>8</i>Título (paso 3.1, después del guion)</h3>
<label>Título del video (opcional; si no, te propongo varios)</label><input id=titulo placeholder="Ej.: La vida secreta de Carlos Slim">
<label>Estilo de títulos</label><input type=hidden id=canaltit>
<div class=sel><div class=info><b id=ct_nombre>El de siempre</b><small id=ct_ej>Sin copiar a ningún canal.</small></div><button type=button id=ct_cambiar>Cambiar</button></div>
<div id=ct_lista hidden></div>
{% for k, n, t, b in pasos if k == "titulos" %}<label>{{n}} · {{t}} <span id="m_{{k}}"></span></label><button type=button data-h="{{k}}">{{b}}</button> <button type=button data-a="{{k}}">✅ Aprobar</button> <span id="f_{{k}}"></span><textarea class=paso id="t_{{k}}"></textarea>{% endfor %}
</div>
<div class=caja><h3><i>9</i>Voz (pasos 6.1 y 6.2)</h3>
<small>Proveedor: ai33 {{ '· lista' if clave else '· ⛔ falta la clave' }}</small>
<p id=vozmsg><small>Elige primero el canal.</small></p><div class=voces>{% for n, v in voces.items() %}<div class=voz data-v="{{v}}"><label><input type=radio name=voz value="{{v}}" disabled> <b>Voz {{n}}</b></label><small></small><audio controls preload=none src="/voz/{{n}}"></audio></div>{% endfor %}</div><label for=voz_codigo>…o escribe el código de la voz que quieres usar</label><input id=voz_codigo placeholder="Ej.: fishaudio_xxxxxxxx · elevenlabs_xxxxxxxx · clone_1234567" autocomplete=off style="font-family:monospace"><small id=voz_codigo_msg>Si escribes un código, manda sobre las 6 voces de arriba. Se habilita con el guion escrito y el canal elegido.</small><br><small>Corre el paso 6.1 del pipeline: check list primero; gasta créditos de ai33.</small><br><div id=ajustes style="margin:10px 0;padding:10px;border:1px solid #2c3550;border-radius:8px"><b>🎚 Velocidad de la voz</b> <small>(se envía a ai33 al grabar y en la prueba; si no la mueves, varía sola entre 0,98 y 1,05)</small>
<label for=v_speed>Velocidad: <b id=l_speed>automática</b></label><input type=range id=v_speed min=0.7 max=1.2 step=0.01 value=1 data-t=0>
<button type=button id=v_reset>↺ Reset: velocidad normal (1,00)</button><br><small id=v_nota>Es el único control que tiene ai33 para voces Fish (como su web). La prueba tarda ~2 minutos: un solo audio con las 4 preguntas del gancho, numeradas y con expresión.</small></div>
<button type=button id=gprueba disabled>🧪 Generar prueba</button> <span id=fprueba></span><div id=vprueba></div>
<button type=button id=gcinco disabled>🎧 Escuchar 5 minutos</button> <span id=fcinco></span><div id=vcinco></div>
<div id=p5 style="margin:8px 0"><button type=button id=gusar5 style="display:none">▶ Seguir los pasos con este audio de 5 min (prueba)</button> <button type=button id=gsalir5 style="display:none">↩ Volver al video completo</button> <span id=fp5></span></div>
<p id=resumen_voz style="margin:10px 0;padding:8px;background:#1b2238;border-radius:6px"><small>Elige canal y voz para ver el resumen.</small></p>
<button type=button id=gvoz disabled>🎙 Generar voz</button> <span id=fase4></span><pre id=logvoz></pre><div id=audios></div><div id=vozrara></div>
</div>
<div class=caja><h3><i>10</i>Armar el video</h3><small>Escucha el audio del paso 9 y elige <b>un</b> camino:<br><b>🌙 Cola nocturna:</b> todo se hace al procesar la cola: línea de tiempo, imágenes, clips, planos y render.<br><b>✋ Manual:</b> arma todo ahora de una vez (línea de tiempo, imágenes, clips y planos). Al terminar te avisa: abres el dashboard, revisas y renderizas tú.</small><br>
<p style="margin:6px 0"><label><input type=checkbox id=marcoflow checked> 🖼 Marco en las imágenes de Flow (fondo que cambia, recuadro de tamaño variable y etiqueta arriba)</label> <span id=fmarco></span></p>
<p style="margin:6px 0"><label><input type=checkbox id=filtraclips> 🚫 Filtrar clips que contengan:</label> <input id=filtratexto placeholder="Ej.: carros de lujo, casas, relojes" style="max-width:420px" disabled> <span id=ffiltra></span><br><small>Apagada: se usan todos los clips del video de referencia que sirvan. Encendida: se quitan solo los que muestren lo que escribas.</small></p>
<button type=button id=armarya disabled>✋ Armar todo ahora</button> <button type=button id=arehacer hidden>🔁 Repartir planos otra vez</button> <button type=button id=detarmar hidden style="background:#7a1020">⏹ Detener</button> <button type=button id=azip hidden>📦 Procesar ZIP de Flow</button> <a id=adash hidden target=_blank style="color:#8fb7ff;font-weight:700">🎬 Abrir dashboard</a> <button type=button id=alinea disabled>🎞 Ver línea de tiempo</button> <span id=fase7></span><pre id=pasosarmar style="white-space:pre-wrap;margin:6px 0 0;font:inherit;font-size:.9em"></pre>
<p style="margin:8px 0 0"><span id=cflow style="display:none"><button type=button id=cprompts>📋 Copiar prompts de Flow</button> <button type=button id=cverif>🔎 Verificar ZIP</button></span> <button type=button id=dcola disabled>🌙 Dejar en cola</button> <button type=button id=pcola disabled>▶ Procesar cola</button> <button type=button id=otrovideo hidden>➕ Crear otro video</button> <a style="color:#8fb7ff" href="/cola">🌙 Ver cola</a> <span id=fcola></span></p><pre id=rcola style="white-space:pre-wrap;margin:6px 0 0;font:inherit;font-size:.9em"></pre>
<div id=semvideo style="margin:12px 0 0"></div><div id=gcola style="margin:14px 0 0"></div></div>
<div class=caja><h3><i>11</i>Seguir en Claude</h3><label>Texto para pegar en una sesión nueva</label><textarea id=texto readonly></textarea>
<button id=copiar>📋 Copiar</button> <span id=ok></span></div>
<script>const $=i=>document.getElementById(i);
let ocupado=false;
const mins=()=>$('corta').checked?10:$('prueba').checked?16:+$('minutos').value;
const virales=()=>[...document.querySelectorAll('.viral')].map(x=>x.value.trim()).filter(Boolean);
$('otroguion').onclick=()=>{if(document.querySelectorAll('.viral').length>=5)return;const c=document.querySelector('.viral').cloneNode();c.value='';c.addEventListener('input',armar);$('otroguion').before(c);c.focus()};
const val=n=>(n==='voz'&&$('voz_codigo')&&$('voz_codigo').value.trim())||(document.querySelector('[name='+n+']:checked')||{}).value||'';
function armar(){
  $('caja_intro').hidden=!$('arco').value.startsWith('8 ');
  $('caja_ficcion').hidden=!$('arco').value.startsWith('2 ');
  ['aporte','apruebo','otroaporte'].forEach(i=>$(i).disabled=!$('opinion').checked);
  const corta=$('corta').checked;$('minutos').disabled=$('prueba').checked||corta;$('vm').textContent=corta?'10':$('prueba').checked?'15–17':$('minutos').value;
  const min=mins();$('prompt').value=$('prompt').value.replace(/[0-9][0-9.]* palabras/,min*{{palabras}}+' palabras');
  const b=$('borrador').value.trim(),n=b?b.split(/\\s+/).length:0;const ch=b.length;$('cuenta').style.color=n&&Math.abs(ch-min*1000)>min*1000*.12?'#ff6b6b':'';$('cuenta').textContent=n?ch.toLocaleString('es')+' caracteres · '+n+' palabras · unos '+Math.round(ch/1000)+' min (meta: '+(min*1000).toLocaleString('es')+' caracteres)'+(Math.abs(ch-min*1000)>min*1000*.12?' ⚠ NO cumple la meta: pulsa «'+(ch<min*1000?'Expandir':'Recortar')+' los bloques»':''):'';
  if(!ocupado)$('escribir').textContent=!n?'✨ Escribir guion':Math.abs(ch-min*1000)>min*1000*.12?'↔ '+(ch<min*1000?'Expandir':'Recortar')+' los bloques a '+min+' min':'✨ Escribir otro';
  const l=['/pipeline','Personaje: '+$('personaje').value.trim(),'Arco: '+$('arco').value,'Canal: '+val('canal'),'Video de referencia: '+$('url').value.trim().split('\\n').join(' | ')];
  if(!b)l.push('Guion: lo escribes tú. Datos: del video de referencia de los clips. Los guiones virales de abajo, si hay, solo para gancho y ritmo.',
    $('prueba').checked?'Duración: canal de prueba, 15 a 17 minutos':'Duración: '+$('minutos').value+' minutos (no es canal de prueba)');
  else l.push('Guion: borrador escrito desde el panel, va abajo. Revísalo contra las reglas del arco y el check list antes de la voz (datos incluidos).',
    $('prueba').checked?'Duración: canal de prueba, 15 a 17 minutos':'Duración: '+$('minutos').value+' minutos');
  if(val('voz'))l.push('Voz (ai33): '+val('voz')+(fijas[val('canal')]?' — la fija de este canal':' — guardarla como la fija de este canal en _config/voces_canales.json'));
  if($('doc').value.trim())l.push('--- DOCUMENTO / HUECO A CUBRIR (el guion sigue este ángulo) ---',$('doc').value.trim());
  if($('fotos').value.trim())l.push('Fotos del protagonista: '+$('fotos').value.trim());
  if($('titulo').value.trim())l.push('Título: '+$('titulo').value.trim());
  const e=val('est');
  if(e)l.push('Estilo clonado (aplicar con estilos.elegir al crear la carpeta): '+e);
  if(corta){const i=l.findIndex(x=>x.includes('Duración:'));const d='Duración: PRUEBA CORTA de 10 minutos para probar el proceso. No publicar ni registrar en el historial.';
    if(i<0)l.push(d);else l[i]=l[i].replace(/Duración:.*/,d)}
  if(dir)l.splice(1,0,'Carpeta ya creada: '+dir+' (usa esa, no crees otra; los datos están dentro)');
  const off=['musica','efectos'].filter(i=>!$(i).checked);
  if(off.length)l.push('Sonido (escribir sonido.json en la carpeta del video): {'+off.map(i=>'"'+i+'": false').join(', ')+'}');
  ['musica','efectos'].forEach(i=>localStorage.setItem(i,$(i).checked));
  virales().forEach((v,i)=>l.push('--- GUION VIRAL '+(i+1)+' (inspirarse, no copiar) ---',v.split(/\\s+/).slice(0,600).join(' ')));
  if($('arco').value.startsWith('8 ')&&!$('intro').checked)l.push('Intro del arco 8: NO (metadata.json "intro": false). No generarla ni concatenarla.');
  if($('arco').value.startsWith('2 '))l.push($('ficcion').checked?'Modo ficción: SÍ (metadata.json "ficcion": true). Todo inventado, nadie real.':'Modo artistas reales: solo hechos con fuente citable.');
  if(!$('opinion').checked)l.push('Mi opinión al final: NO (metadata.json "opinion": false). No sugerirla, no escribirla ni grabarla.');
  if($('opinion').checked&&$('apruebo').checked&&$('aporte').value.trim())l.push('--- MI APORTE (va en el guion, con mis palabras) ---',$('aporte').value.trim());
  if(b)l.push('--- GUION (borrador) ---',b);
  $('texto').value=l.join('\\n');$('ok').textContent='';
}
$('cambiar').onclick=()=>{const l=$('lista');l.hidden=!l.hidden;$('cambiar').textContent=l.hidden?'Cambiar':'Cerrar'};
document.querySelectorAll('[name=est]').forEach(r=>r.addEventListener('change',()=>{const c=r.closest('label'),m=c.querySelector('img,.sin').cloneNode(true);m.id='muestra';$('muestra').replaceWith(m);
  $('nombre').textContent=c.querySelector('b').textContent;$('resumen').textContent=c.querySelector('small').textContent;$('lista').hidden=true;$('cambiar').textContent='Cambiar';armar()}));
['musica','efectos'].forEach(i=>$(i).checked=localStorage.getItem(i)!=='false');
document.querySelectorAll('input,select,textarea:not(#texto)').forEach(e=>e.addEventListener('input',armar));armar();
async function seguir(){
  const s=await (await fetch('/guion-ia')).json();
  if(s.ocupado){ocupado=true;$('escribir').disabled=true;$('fase').textContent='⏳ '+s.fase;setTimeout(seguir,4000);return}
  const venia=ocupado;ocupado=false;$('escribir').disabled=false;$('fase').textContent=s.error?'⛔ '+s.error:'';
  armar();
  if(venia){const antes=$('borrador').value.length,g=(await (await fetch('/proyecto/'+PID)).json()).generado,meta=mins()*1000,k=x=>x.toLocaleString('es');
    if(g&&g.n&&g.n!==aplicado){cargarGenerado(g);const n=$('borrador').value.length;
      $('fase').textContent='✅ Terminó: ahora tiene '+k(n)+' caracteres (antes '+k(antes)+', meta '+k(meta)+')'+(Math.abs(n-meta)>meta*.12?' ⚠ todavía fuera de la meta, pulsa de nuevo':' ✔ dentro de la meta')}
    else if(!s.error)$('fase').textContent='⚠ Terminó pero NO llegó un guion nuevo (se interrumpió): sigue en '+k(antes)+' caracteres. Pulsa de nuevo.'}}
$('otroaporte').onclick=async()=>{
  if(!$('borrador').value.trim()){$('fase2').textContent='Primero escribe el guion';return}
  $('fase2').textContent='⏳ Pensando…';$('otroaporte').disabled=true;
  const r=await (await fetch('/guion-ia',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({solo_aporte:true,guion:$('borrador').value,anterior:$('aporte').value})})).json();
  $('otroaporte').disabled=false;$('fase2').textContent=r.error?'⛔ '+r.error:'';
  if(r.aporte){$('aporte').value=r.aporte;$('apruebo').checked=false;armar()}};
$('escribir').onclick=async()=>{
  const min=mins();
  if(!await crearCarpeta())return;
  const r=await (await fetch('/guion-ia',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({soloclips:$('soloclips').checked,proyecto:PID,personaje:$('personaje').value,arco:$('arco').value,url:$('url').value.trim(),
    titulo:$('titulo').value,virales:virales(),documento:$('doc').value,prompt:$('prompt').value,minutos:min,opinion:$('opinion').checked,ficcion:$('arco').value.startsWith('2 ')&&$('ficcion').checked,actual:$('escribir').textContent.startsWith('↔')?$('borrador').value:''})})).json();
  if(r.error){$('fase').textContent='⛔ '+r.error;return}
  ocupado=true;seguir()};
const angulos={{angulos|tojson}},fijas={{fijas|tojson}};
function voces(){
  const c=val('canal'),mia=fijas[c];
  document.querySelectorAll('.voz').forEach(d=>{const r=d.querySelector('input'),dueño=Object.keys(fijas).find(k=>fijas[k]===d.dataset.v);
    r.disabled=!c||!$('borrador').value.trim()||(mia?d.dataset.v!==mia:!!dueño);r.checked=!r.disabled&&mia?d.dataset.v===mia:(r.checked&&!r.disabled);
    d.classList.toggle('no',!!c&&r.disabled);d.querySelector('small').textContent=dueño?(dueño===c?'✓ la voz de este canal':'la usa '+dueño):''});
  {const vc=$('voz_codigo');vc.disabled=!c||!$('borrador').value.trim()||!!mia;if(mia){vc.value='';vc.placeholder='Este canal ya tiene su voz fija: '+mia}
   const ok=!vc.value.trim()||/^[A-Za-z0-9_-]{6,80}$/.test(vc.value.trim());vc.style.outline=ok?'':'2px solid #ff5252';
   $('voz_codigo_msg').textContent=!ok?'⛔ El código solo lleva letras, números, guion y guion bajo (mín. 6).':vc.value.trim()?'✅ Se usará este código: '+vc.value.trim()+(c?' (quedará como la voz fija de este canal)':''):'Si escribes un código, manda sobre las 6 voces de arriba. Se habilita con el guion escrito y el canal elegido.'}
  $('vozmsg').firstElementChild.textContent=!$('borrador').value.trim()?'🔒 Se habilita cuando el guion esté escrito.':!c?'Elige primero el canal.':mia?'Este canal ya tiene su voz; se usa siempre la misma.':'Este canal no tiene voz todavía: elige una. Las de otros canales no se comparten.';armar()}
document.querySelectorAll('[name=canal]').forEach(r=>r.addEventListener('change',voces));
const verHist=()=>{const c=document.querySelector('input[name=canal]:checked'),a=document.getElementById('verhist');a.hidden=!c;if(c)a.href='/historial?canal='+encodeURIComponent(c.value.trim().toLowerCase())};
document.addEventListener('change',e=>{if(e.target.name==='canal')verHist()});setTimeout(verHist,800);setTimeout(verHist,2500);
$('borrador').addEventListener('input',voces);$('voz_codigo').addEventListener('input',()=>{voces();armar()});
document.querySelectorAll('[name=canal]').forEach(r=>r.addEventListener('change',()=>{const d=$('doc');
  if(!d.value.trim()||d.value===d.dataset.auto){d.value=d.dataset.auto=angulos[r.value]||'';armar()}}));
async function revisar(){
  if(!$('borrador').value.trim()){$('lista_chk').textContent='';return}
  $('lista_chk').textContent='⏳ Revisando el check list…';$('revisar').disabled=true;
  const r=await (await fetch('/checklist-borrador',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({proyecto:PID,estado:foto(),guion:$('borrador').value,
    opinion:$('opinion').checked,aporte:$('opinion').checked&&$('apruebo').checked?$('aporte').value.trim():'',arco:$('arco').value,personaje:$('personaje').value})})).json();
  mirarVoz();$('revisar').disabled=false;
  const caja=$('lista_chk');caja.textContent='';
  if(r.error){caja.textContent='⛔ '+r.error;return}
  const h=document.createElement('b'),mal=r.filas.filter(f=>f[1]===false).length;const falta=r.filas.filter(f=>f[1]===null).length,bien=r.filas.filter(f=>f[1]===true).length;
  h.textContent=(mal?'❌ ':'✅ ')+'Check list: '+bien+' en orden'+(mal?', '+mal+' SIN CUMPLIR (abajo en rojo)':'')+(falta?', '+falta+' se revisan más adelante':'')+(mal?'':'. Todo lo revisable está bien.');
  h.style.cssText='display:block;margin:8px 0;padding:8px 12px;border-radius:6px;font-size:15px;color:#fff;background:'+(mal?'#c62828':'#2e7d32');caja.append(h);
  r.filas.forEach(([p,ok,d])=>{const e=document.createElement('div');e.textContent=(ok===true?'✅ ':ok===false?'❌ ':'⏳ ')+p+' — '+d;caja.append(e)})}
$('revisar').onclick=revisar;$('borrador').addEventListener('change',revisar);$('apruebo').addEventListener('change',revisar);
sessionStorage.crearPid='{{pid}}';
const PID='{{pid}}',CAMPOS=['canaltit','nicho','titulo','doc','personaje','arco','url','fotos','minutos','prompt','borrador','aporte'],MARCAS=['durfijada','soloclips','prueba','apruebo','musica','efectos','intro','opinion','ficcion'],RADIOS=['canal','voz','est'];
let aplicado=0,pendiente=null;
function foto(){const e={aplicado,virales:[...document.querySelectorAll('.viral')].map(x=>x.value)};
  CAMPOS.forEach(i=>e[i]=$(i).value);MARCAS.forEach(i=>e[i]=$(i).checked);RADIOS.forEach(n=>e[n]=val(n));e.voz=val('voz');e.voz_ajustes=ajustes();return e}
const salvar=()=>fetch('/proyecto/'+PID,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(foto())});
function cargarGenerado(g){
  if(!g||!g.n||g.n===aplicado)return;aplicado=g.n;$('borrador').value=g.guion||'';
  if(g.aporte){$('aporte').value=g.aporte;$('apruebo').checked=false}armar();voces();salvar();revisar();if(window.mirarEspectador)mirarEspectador()}
function marcar(n,v){const r=[...document.querySelectorAll('[name='+n+']')].find(x=>x.value===v);if(r){r.checked=true;r.dispatchEvent(new Event('change'))}}
var dir='';
function ponerDir(r){dir=r||'';$('dir').textContent=dir?'📂 '+dir+' ·':''}
async function crearCarpeta(){
  const r=await (await fetch('/carpeta/'+PID,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(foto())})).json();
  if(r.error){$('ok').textContent=$('fase').textContent='⛔ '+r.error;return false}ponerDir(r.rel);armar();return true}
let reloj;
const refs=()=>$('url').value.split('\\n').map(x=>x.trim()).filter(Boolean);
async function buscarRef(){
  const q=$('personaje').value.trim(),d=$('refs');
  if(q.length<3){d.innerHTML='<small>Escribe el personaje y busco en tu carpeta de iCloud.</small>';return}
  const r=await (await fetch('/referencias?q='+encodeURIComponent(q))).json();
  d.innerHTML='';const s=document.createElement('small');
  s.textContent=r.error||(r.videos.length?'✅ Hay '+r.videos.length+' en iCloud. Marca uno o varios:':'❌ No hay ningún video de «'+q+'» en iCloud: pega una URL abajo.');d.append(s);
  r.videos.forEach(v=>{const l=document.createElement('label'),i=document.createElement('input');i.type='checkbox';i.checked=refs().includes(v.ruta);
    i.onchange=()=>i.checked?sumarRefs([v.ruta]):ponerRefs(refs().filter(x=>x!==v.ruta));l.append(i,' '+v.nombre+' ');
    const b=document.createElement('button');b.type='button';b.textContent='▶ Ver';l.append(b);d.append(l);
    b.onclick=ev=>{ev.preventDefault();const ya=l.nextElementSibling;
      if(ya&&ya.tagName==='VIDEO'){ya.remove();b.textContent='▶ Ver';return}
      const p=document.createElement('video');p.controls=true;p.autoplay=true;p.muted=true;p.style.cssText='display:block;width:320px;max-width:100%;border-radius:8px;margin:4px 0 10px';
      p.src='/referencia-video?f='+encodeURIComponent(v.ruta);l.after(p);b.textContent='✕ Cerrar'}})}
$('personaje').addEventListener('input',()=>{clearTimeout(reloj);reloj=setTimeout(buscarRef,600)});
async function abrir(){
  const d=await (await fetch('/proyecto/'+PID)).json(),e=d.estado||{};
  CAMPOS.forEach(i=>{if(e[i]!==undefined&&e[i]!=='')$(i).value=e[i]});MARCAS.forEach(i=>{if(e[i]!==undefined)$(i).checked=e[i]});
  (e.virales||[]).forEach((v,i)=>{if(i&&v)$('otroguion').click();const c=document.querySelectorAll('.viral');if(v)c[c.length-1].value=v});
  aplicado=e.aplicado||0;marcar('canal',e.canal);if(e.voz_ajustes)[['speed','speed']].forEach(([i,k])=>{const x=$('v_'+i);if(x&&e.voz_ajustes[k]!==undefined){x.value=e.voz_ajustes[k];x.dataset.t='1';$('l_'+i).textContent=x.value}});if(e.voz){marcar('voz',e.voz);if(![...document.querySelectorAll('[name=voz]')].some(x=>x.value===e.voz))$('voz_codigo').value=e.voz}if(e.est)marcar('est',e.est);
  ponerDir((d.carpeta||{}).rel);armar();cargarGenerado(d.generado);voces();revisar();
  ['input','change','click'].forEach(t=>document.addEventListener(t,()=>{clearTimeout(pendiente);pendiente=setTimeout(salvar,800)}));
  seguir();mirarVoz();mirarPasos();buscarRef();pintarRefs();
  if(sessionStorage.heredar){const h=JSON.parse(sessionStorage.heredar);delete sessionStorage.heredar;
    $('nicho').value=h.nicho;$('personaje').value=h.personaje;if(h.canal)marcar('canal',h.canal);
    $('arco').value=h.arco;$('arco').dispatchEvent(new Event('change',{bubbles:true}));$('minutos').value=h.minutos;$('minutos').dispatchEvent(new Event('input',{bubbles:true}));buscarRef();salvar()}
  if(sessionStorage.canalNuevo){marcar('canal',sessionStorage.canalNuevo);scrollTo(0,+sessionStorage.alto_crear);delete sessionStorage.canalNuevo;salvar()}}
// lo elegido se ve como lista con ✕; la caja #url sigue guardando el valor pero ya no se muestra
async function mirarCorte(){try{const r=await(await fetch('/precorte/'+PID)).json();$('precorte').textContent=r.texto}catch(e){}}
setInterval(mirarCorte,10000);setTimeout(mirarCorte,1500);
function pintarRefs(){const d=$('elegidos');d.innerHTML='';const n=refs().length;
  if(n){const t=document.createElement('small');t.textContent=n===1?'✅ Los clips de YouTube salen SOLO de este video:':'⚠ Los clips salen de '+n+' videos. Quita con ✕ los que no quieras:';d.append(t)}
  refs().forEach(r=>{const l=document.createElement('div'),b=document.createElement('button');
  l.style.cssText='display:flex;gap:8px;align-items:center;margin:4px 0;word-break:break-all';
  b.type='button';b.textContent='✕';b.title='Quitar';b.style.cssText='margin:0;padding:2px 10px';
  b.onclick=()=>ponerRefs(refs().filter(x=>x!==r));l.append(b,r.startsWith('/')?r.split('/').pop():r);d.append(l)})}
function ponerRefs(v){$('url').value=v.join('\\n');$('url').dispatchEvent(new Event('input',{bubbles:true}));buscarRef()}
// un video nuevo no se suma en silencio: se pregunta si reemplaza al que ya estaba
function sumarRefs(v){const a=refs().filter(x=>!v.includes(x));
  ponerRefs(a.length&&confirm('Ya tienes '+a.length+' video(s) para los clips.\\n\\nAceptar = usar SOLO el nuevo\\nCancelar = usar también el anterior')?v:[...a,...v])}
const pegar=()=>{const v=$('pegar').value.trim().split(' ').filter(Boolean);if(v.length){$('pegar').value='';sumarRefs(v)}};
$('pegar').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();pegar()}});$('pegar').addEventListener('change',pegar);
$('url').addEventListener('input',pintarRefs);
// otro personaje: fuera los videos del anterior (corregir una letra del nombre no los borra)
const palabras=t=>t.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g,'').split(' ').filter(x=>x.length>2);
let antesPersonaje='';
let palabraAnterior='';
$('personaje').addEventListener('focus',()=>{antesPersonaje=palabraAnterior=$('personaje').value});
$('personaje').addEventListener('change',()=>{const a=palabras(antesPersonaje),n=palabras($('personaje').value);antesPersonaje=$('personaje').value;
  if(!a.length||!n.length||a.some(x=>n.includes(x)))return;
  if(['titulo','borrador','doc','estructura'].some(i=>$(i)&&$(i).value.trim()))proyectoAparte($('personaje').value);
  else if(refs().length)ponerRefs([])});
// otro personaje con trabajo hecho: el proyecto anterior queda como estaba y el nuevo empieza limpio
async function proyectoAparte(nuevo){
  sessionStorage.heredar=JSON.stringify({personaje:nuevo,canal:val('canal'),nicho:$('nicho').value,arco:$('arco').value,minutos:$('minutos').value});
  clearTimeout(pendiente);$('personaje').value=antesPersonaje=palabraAnterior;await salvar();clearTimeout(pendiente);location.href='/crear?p=nuevo'}
abrir();
const json=async(u,b)=>(await fetch(u,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:undefined)).json();
$('proponer').onclick=async()=>{
  if(!$('personaje').value.trim()||!$('arco').value||!val('canal')){$('fase3').textContent='⛔ Falta personaje, arco o canal';return}
  $('proponer').disabled=true;$('fase3').textContent='⏳ Armando la estructura (un par de minutos)…';
  const r=await json('/estructura/'+PID,{estado:foto()});$('proponer').disabled=false;$('fase3').textContent=r.error?'⛔ '+r.error:'Revísala y apruébala';
  if(r.texto){$('aviso_arco').textContent=r.aviso||'';$('estructura').value=r.texto;ponerDir(r.rel);armar()}};
$('aprobar').onclick=async()=>{
  const r=await json('/estructura/'+PID+'?aprobar=1',{texto:$('estructura').value});$('fase3').textContent=r.error?'⛔ '+r.error:'✅ Estructura aprobada y guardada';if(!r.error)revisar()};
async function mirarPasos(){
  const s=await json('/paso/'+PID);
  document.querySelectorAll('button[data-h]').forEach(b=>{const k=b.dataset.h,va=s.corriendo.includes(k);
    b.disabled=va;const t=$('t_'+k);if(s.textos[k]&&t.dataset.v!==s.textos[k]&&!va){t.value=t.dataset.v=s.textos[k]}
    if(va)$('f_'+k).textContent='⏳ Trabajando (puede tardar varios minutos)…';else if(s.errores[k])$('f_'+k).textContent='⛔ '+s.errores[k];else if($('f_'+k).textContent.startsWith('⏳'))$('f_'+k).textContent='Revísalo y aprueba'});
  {const ap=document.querySelector('[data-a=validar]'),hecho=!!s.validar_aprobado;if(ap){ap.disabled=!!hecho;ap.title=hecho?'Ya está aprobado y el guion no cambió desde la validación':''}
   if(hecho&&!$('f_validar').textContent.startsWith('✅ Se aplicaron'))$('f_validar').textContent='✅ Todo en orden: nada más que corregir. Si cambias el guion, vuelve a validar.'}
  {const b3=document.getElementById('aplicar_sem'),ap=document.querySelector('[data-a=semaforo]');if(b3){b3.disabled=!s.semaforo_hay_cambios;b3.title=s.semaforo_hay_cambios?'':(s.semaforo_vigente?'No hay nada que cambiar':'El guion cambió desde el último semáforo: pulsa «Pasar semáforo» otra vez')}
   if(ap){const hecho=!!s.semaforo_aprobado;ap.disabled=!!hecho;if(hecho&&!$('f_semaforo').textContent.startsWith('✅ Se aplicaron'))$('f_semaforo').textContent='✅ Semáforo aprobado y el guion no cambió desde entonces.'}}
  {const b2=document.getElementById('aplicar_corr');if(b2){const ok=!!s.validar_hay_cambios;b2.disabled=!ok;b2.title=ok?'':(s.validar_vigente?'No hay nada que corregir':'El guion cambió desde la última validación: pulsa «Validar hechos» otra vez')}}
  $('alerta').textContent=s.alerta||'';
  const n={{ numeros|tojson }};for(const k in n)$('m_'+k).textContent=s.hechos.includes(n[k])?'✅':'';
  $('faltan').textContent=s.faltan.length?s.faltan.join(' · '):(dir?'nada hasta la voz':'—');
  if(s.corriendo.length)setTimeout(mirarPasos,6000)}
document.querySelectorAll('[data-h]').forEach(b=>b.onclick=async()=>{const k=b.dataset.h;
  if(!$('personaje').value.trim()||!$('arco').value||!val('canal')){$('f_'+k).textContent='⛔ Falta personaje, arco o canal';return}
  b.disabled=true;$('f_'+k).textContent='⏳ Trabajando…';$('f_'+k).style.cssText='';if(k==='validar'||k==='semaforo'){$('t_'+k).value='';$('t_'+k).dataset.v='';const ap=document.getElementById(k==='validar'?'aplicar_corr':'aplicar_sem');if(ap)ap.disabled=true}const r=await json('/paso/'+PID+'/'+k,{estado:foto()});
  if(r.error){$('f_'+k).textContent='⛔ '+r.error;b.disabled=false;return}await crearCarpeta();mirarPasos()});
document.querySelectorAll('[data-a]').forEach(b=>b.onclick=async()=>{const k=b.dataset.a;
  const r=await json('/paso/'+PID+'/'+k+'?aprobar=1',{estado:foto(),texto:$('t_'+k).value});
  $('f_'+k).textContent=r.error?'⛔ '+r.error:'✅ Aprobado';
  if(r.guion){$('borrador').value=r.guion;armar();voces();salvar();revisar()}mirarPasos();mirarVoz()});
function toastRojo(t){let d=$('toastrojo');if(!d){d=document.createElement('div');d.id='toastrojo';d.style.cssText='position:fixed;top:12px;left:50%;transform:translateX(-50%);z-index:9999;max-width:760px;background:#7a1020;color:#fff;border:2px solid #ff5a6e;border-radius:10px;padding:14px 18px;font-size:16px;box-shadow:0 6px 30px #000a;cursor:pointer';d.onclick=()=>d.remove();document.body.append(d)}d.textContent=t+'   (clic para cerrar)'}
new MutationObserver(ms=>{for(const m of ms){const el=m.target.nodeType==3?m.target.parentElement:m.target;if(!el||el.id==='toastrojo')continue;const t=(el.textContent||'').trim();
  if(el.tagName==='SPAN'&&/^(⛔|🚨)/.test(t)&&el.dataset.ult!==t){el.dataset.ult=t;toastRojo(t)}}}).observe(document.body,{subtree:true,childList:true,characterData:true});
async function mirarVoz(){
  const s=await json('/generar-voz/'+PID);
  if(s.estructura&&!$('estructura').value)$('estructura').value=s.estructura;
  $('gvoz').disabled=s.ocupado||s.bloqueo!=='';$('alinea').disabled=!s.linea;$('alinea').dataset.r=s.rel||'';
  mirarCola();mirarArmado(s);$('logvoz').textContent=s.ocupado||!s.ok?s.log:'';
  $('fase4').textContent=s.ocupado?(s.mp3?'✅ Voz ya grabada · ⏳ Calculando los tiempos del audio, espere…':'⏳ Grabando la voz, espere…'):s.ok?'✅ Voz lista: escúchala y elige en el paso 10':s.bloqueo?'🔒 '+s.bloqueo:s.log?'⛔ No se generó: mira el detalle':s.bloqueo===undefined?'🔒 Faltan los pasos de arriba':'';
  const lista=s.audios||[],marca=JSON.stringify(lista);
  if($('audios').dataset.v!==marca){$('audios').dataset.v=marca;$('audios').innerHTML='';
    lista.forEach(a=>{const l=document.createElement('label'),p=document.createElement('audio');l.textContent=a.nombre;p.controls=true;p.preload='none';
      p.src='/audio/'+PID+'?f='+encodeURIComponent(a.f)+'&v='+a.v;$('audios').append(l,p)})}
  if((s.ok&&!s.ocupado)||(s.ocupado&&s.mp3))mirarRara();else{$('vozrara').innerHTML='';delete $('vozrara').dataset.v}
  clearTimeout(relojVoz);if(s.ocupado||(s.armado||{}).vivo)relojVoz=setTimeout(mirarVoz,5000)}
let relojVoz,relojRara;
// Párrafos donde la voz cambia de tono: aviso y botón para regrabar solo ese párrafo. Nunca detiene nada.
const mmss=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
async function mirarRara(){clearTimeout(relojRara);const s=await json('/voz-rara/'+PID),caja=$('vozrara');
  if(s.revisando||s.grabando||(s.listo&&!s.tramos.length&&!s.fallo&&caja.dataset.v===undefined))relojRara=setTimeout(mirarRara,s.grabando?5000:3000);
  const marca=JSON.stringify(s);if(caja.dataset.v===marca)return;caja.dataset.v=marca;caja.innerHTML='';
  const pon=(p,tag,txt,css)=>{const e=document.createElement(tag);if(txt)e.textContent=txt;if(css)e.style.cssText=css;p.append(e);return e};
  (s.partes||[]).forEach(t=>pon(caja,'p','⚠ '+t+'.','margin:8px 0;color:#ffd479'));if(!s.listo)return;
  if(s.revisando){pon(caja,'small','🔎 Revisando si la voz cambia de tono…');return}
  if(s.fallo){pon(caja,'small','No pude revisar el tono de la voz: '+s.fallo);return}
  if(s.cambiados)pon(caja,'p','✅ '+s.cambiados+' párrafo(s) cambiado(s) en el audio.'+(s.video?' El video que ya estaba hecho sigue con la voz de antes: hay que renderizarlo otra vez.':''),'margin:8px 0');
  if(!s.tramos.length){if(!s.cambiados&&!(s.partes||[]).length)pon(caja,'small','✅ La voz no cambia de tono en ningún párrafo.');return}
  pon(caja,'p','⚠ La voz suena distinta en '+s.tramos.length+' tramo(s). Escúchalos: puedes regrabar solo ese párrafo o dejarlo así. No detiene nada.','margin:12px 0 6px;color:#ffd479');
  if(s.aviso)pon(caja,'p',s.aviso,'color:#ff8a8a;margin:6px 0');
  s.tramos.forEach(t=>{const d=pon(caja,'div','','border:1px solid #6b5520;border-radius:8px;padding:10px;margin:8px 0');
    pon(d,'b','⏱ '+mmss(t.desde)+' a '+mmss(t.hasta));pon(d,'p',t.texto,'white-space:pre-wrap;margin:6px 0;max-height:130px;overflow:auto;font-size:14px');
    const oir=(nombre,cual,v)=>{pon(d,'small',nombre);const a=pon(d,'audio','','display:block;width:100%;margin:4px 0 8px');a.controls=true;a.preload='none';a.src='/voz-rara-audio/'+PID+'?id='+t.id+'&cual='+cual+'&v='+v};
    oir('Como está ahora','antes',t.desde);
    if(t.nuevo){oir('Con el párrafo nuevo','nuevo',t.nuevo);if(t.sigue_aguda)pon(d,'p','⚠ El nuevo también suena agudo: escúchalo antes de usarlo.','color:#ffd479;margin:4px 0')}
    if(t.error)pon(d,'p','⛔ '+t.error,'color:#ff8a8a;margin:4px 0');
    if(t.grabando){pon(d,'p','⏳ Grabando este párrafo, tarda uno o dos minutos…','margin:4px 0');return}
    const nota=pon(d,'span',''),boton=(txt,accion,pregunta)=>{const b=pon(d,'button',txt,'margin:4px 8px 0 0');b.type='button';b.disabled=!!s.grabando;
      b.onclick=async()=>{if(pregunta&&!confirm(pregunta))return;d.querySelectorAll('button').forEach(x=>x.disabled=true);const r=await json('/voz-rara/'+PID,{id:t.id,accion});
        if(r.error){nota.textContent='⛔ '+r.error+' ';d.querySelectorAll('button').forEach(x=>x.disabled=false);return}
        caja.dataset.v='';if(accion==='usar')mirarVoz();else mirarRara()}};
    if(t.nuevo)boton('✅ Usar el nuevo','usar');
    if(t.sin_corte)pon(d,'small','No hay una pausa limpia donde cortar: este tramo no se puede regrabar suelto. ');
    else boton(t.nuevo||t.error?'🎙 Grabar otra vez':'🎙 Regrabar este párrafo','grabar','¿Grabar otra vez solo este párrafo?\\n\\n'+t.letras+' caracteres. Gasta créditos de ai33.\\nEl audio del video no cambia hasta que pulses «Usar el nuevo».');
    boton('Dejarlo así','ignorar')})}
(async()=>{const r=await json('/marco-flow/'+PID);if(r&&r.carpeta)$('marcoflow').checked=r.activo})();
{const ver=r=>{$('filtraclips').checked=!!r.texto;$('filtratexto').value=r.texto;$('filtratexto').disabled=!r.texto},
 guardaF=async()=>{const on=$('filtraclips').checked,r=await json('/filtrar-clips/'+PID,{texto:on?$('filtratexto').value.trim():''});$('ffiltra').textContent=!r.carpeta?'⛔ Primero crea la carpeta del video':r.rearmar?'⚠ Guardado, pero este video ya estaba armado: pulsa «🔁 Repartir planos otra vez» para aplicarlo':r.texto?'✅ Guardado: se aplica al armar, a mano o en la cola nocturna':on?'Escribe qué quieres quitar':'⏸ Apagado: no se filtra nada'};
(async()=>{const r=await json('/filtrar-clips/'+PID);if(r&&r.carpeta)ver(r)})();
$('filtraclips').onchange=()=>{$('filtratexto').disabled=!$('filtraclips').checked;if($('filtraclips').checked)$('filtratexto').focus();guardaF()};$('filtratexto').onchange=guardaF}
$('marcoflow').onchange=async()=>{const r=await json('/marco-flow/'+PID,{activo:$('marcoflow').checked});$('fmarco').textContent=r.carpeta?(r.activo?'✅ Encendido: se aplica en el render':'⏸ Apagado: las imágenes de Flow van sin marco'):'⛔ Primero crea la carpeta del video';if(!r.carpeta)$('marcoflow').checked=true};
let zipOk=false,nflow=0;
async function mirarCola(){const s=await json('/cola-paso/'+PID);pintarCola(s);$('semvideo').innerHTML=s.sem&&!s.activo?'<small>Este video:</small><br>'+semaforo(s.sem,true):'';nflow=s.flow||0;$('cflow').style.display=nflow&&!s.activo?'':'none';$('cprompts').textContent='📋 Copiar prompts de Flow ('+nflow+')';
  $('dcola').disabled=!s.lista||s.activo;$('armarya').disabled=!s.lista||s.activo;$('pcola').disabled=!s.pendientes||s.corriendo;$('pcola').textContent=s.corriendo?'⚙️ La cola está corriendo':'▶ Procesar cola ('+(s.pendientes||0)+' pendiente'+(s.pendientes==1?'':'s')+')';
  $('otrovideo').hidden=!s.activo;
  if(s.activo)$('fcola').textContent='🌙 '+s.estado;}
let msgGrilla='';
const SEM={verde:['🟢','Listo para la cola','#4ade80'],amarillo:['🟡','Se puede procesar','#fbbf24'],rojo:['🔴','Falta algo','#f87171']};
const semaforo=(s,todo)=>{if(!s)return '';const e=t=>String(t||'').replace(/[&<>"]/g,x=>'&#'+x.charCodeAt(0)+';'),x=SEM[s.color],c=s.cosas.filter(k=>todo||k[0]!=='verde');
  return '<b style="color:'+x[2]+'">'+x[0]+' '+x[1]+'</b>'+c.map(k=>'<br><small>'+(todo?SEM[k[0]][0]+' ':'')+e(k[1])+'</small>').join('')};
function pintarCola(s){const e=t=>String(t||'').replace(/[&<>"]/g,x=>'&#'+x.charCodeAt(0)+';'),f=s.filas||[],bot=(a,p,t)=>'<button type=button data-'+a+'="'+e(p)+'" style="padding:4px 8px;font-size:13px;white-space:nowrap">'+t+'</button>',td='padding:7px 6px;border-bottom:1px solid #2a3354;vertical-align:top;text-align:left';
  let h='<b>🌙 En la cola ('+f.length+')</b>';
  if(!f.length)h+='<br><small>No hay videos pendientes. Al pulsar «Dejar en cola» aparece aquí.</small>';
  else{h+='<table style="width:100%;border-collapse:collapse;margin-top:6px;font-size:.9em"><tr>'+['#','Video','Estado','Prompts','ZIP',''].map(x=>'<th style="'+td+'">'+x+'</th>').join('')+'</tr>'+f.map((v,i)=>{const n=e(v.video);
    return '<tr'+(v.pid?' data-abrir="'+e(v.pid)+'" title="Abrir este video"':'')+' style="'+(v.pid===PID?'background:#1b2238;':'')+(v.pid?'cursor:pointer':'')+'"><td style="'+td+'">'+(i+1)+'</td><td style="'+td+'">'+(v.pid&&v.pid!==PID?'<a style="color:#8fb7ff" href="/crear?p='+e(v.pid)+'">'+n+'</a>':n)+(v.pid===PID?' <small>(este)</small>':'')+'<br><small>'+e(v.canal)+' · '+e(v.agregado)+'</small></td><td style="'+td+'">'+(v.sem?semaforo(v.sem):'⚙️ En proceso<br><small>'+e(v.va)+'</small>')+'</td><td style="'+td+'">'+(v.flow?(v.pid?bot('prompts',v.pid,'📋 Copiar ('+v.flow+')'):v.flow):v.sabe?'<small>Sin Flow</small>':'<small>⏳</small>')+'</td><td style="'+td+'">'+(!v.flow?'<small>—</small>':v.zip&&v.estado==='pendiente'?bot('zip',v.pid,'📦 Procesar ZIP'):'✅ <small>Listo</small>')+'</td><td style="'+td+'">'+(v.pid&&v.estado==='pendiente'?bot('modificar',v.pid,'✏️ Modificar'):'')+'</td></tr>'}).join('')+'</table>';
    h+='<div id=fgrilla style="margin:6px 0">'+e(msgGrilla)+'</div>';const z=f.filter(v=>v.sem&&v.sem.color==='rojo').length;if(z)h+='<small style="color:#f87171">'+(z==1?'1 video en rojo: la cola se lo salta':z+' videos en rojo: la cola se los salta')+' hasta que tenga lo que falta.</small><br>';
    if(s.pendientes)h+='<small>'+(!s.corriendo?'Los pendientes empiezan cuando pulses «Procesar cola».':s.de_uno?'⚠ Ahora corre un solo video. Cuando termine, pulsa «Procesar cola» para seguir con los pendientes.':'Al terminar uno sigue solo con el siguiente.')+'</small>'}
  if($('gcola').dataset.h!==h){$('gcola').dataset.h=h;$('gcola').innerHTML=h}}
$('gcola').onclick=async ev=>{const m=ev.target.closest('[data-modificar]'),f=ev.target.closest('[data-abrir]');const pr=ev.target.closest('[data-prompts]'),zi=ev.target.closest('[data-zip]');
  if(pr){pr.disabled=true;msgGrilla=await copiarPrompts(pr.dataset.prompts);await mirarCola();return}
  if(zi){zi.disabled=true;zi.textContent='⏳ Revisando…';const r=await json('/cola-paso/'+zi.dataset.zip+'/verificar',{});msgGrilla=(r.ok?'✅ ':'⛔ ')+r.mensaje;await mirarCola();return}
  if(!f||ev.target.closest('a'))return;
  const id=f.dataset.abrir;
  if(m){if(!confirm('Este video sale de la cola para que lo cambies. No se borra nada. Al terminar, pulsa «Dejar en cola» otra vez. ¿Seguir?'))return;
    m.disabled=true;const r=await json('/cola-paso/'+id+'/quitar',{});if(!r.ok){$('fcola').textContent='⛔ '+r.mensaje;mirarCola();return}}
  if(id===PID){if(m){$('fcola').textContent='✏️ Fuera de la cola: cambia lo que quieras y pulsa «Dejar en cola».';mirarCola()}scrollTo(0,0);return}
  clearTimeout(pendiente);if($('personaje').value.trim()||$('titulo').value.trim()||$('borrador').value.trim())await salvar();      // una página en blanco no deja un borrador vacío
  history.scrollRestoration='manual';location.href='/crear?p='+id};
const copiarPrompts=async id=>{const r=await json('/cola-paso/'+id+'/prompts',{});let ok=true;try{await navigator.clipboard.writeText(r.text)}catch(e){const t=document.createElement('textarea');t.value=r.text;document.body.appendChild(t);t.select();ok=document.execCommand('copy');t.remove()}
  return ok?'✅ '+r.count+' prompts copiados: pégalos en Flow y descarga el ZIP':'⛔ No se pudo copiar'};
$('cprompts').onclick=async()=>{$('fcola').textContent=await copiarPrompts(PID)};
$('cverif').onclick=async()=>{$('fcola').textContent='⏳ Verificando el ZIP…';const r=await json('/cola-paso/'+PID+'/verificar',{});zipOk=!!r.ok;$('fcola').textContent=(r.ok?'✅ ':'⛔ ')+r.mensaje;mirarCola()};
$('otrovideo').onclick=async()=>{const b=$('otrovideo');b.disabled=true;b.textContent='⏳ Guardando…';clearTimeout(pendiente);
  try{await salvar()}catch(e){b.disabled=false;b.textContent='➕ Crear otro video';$('fcola').textContent='⛔ No se pudo guardar este video: no abro otro';return}
  delete sessionStorage.heredar;delete sessionStorage.canalNuevo;history.scrollRestoration='manual';scrollTo(0,0);location.href='/crear?p=nuevo'};      // proyecto aparte, en blanco y desde arriba
$('pcola').onclick=async()=>{if(!confirm('¿Procesar la cola ahora? Hace los videos pendientes uno tras otro (tarda). Deja el Mac encendido y enchufado.'))return;$('pcola').disabled=true;
  await fetch('/cola',{method:'POST',body:new URLSearchParams({accion:'correr'}),redirect:'manual'});$('fcola').textContent='⚙️ Cola corriendo. Mira el avance en 🌙 Ver cola; te avisa al terminar cada video.';setTimeout(mirarCola,3000)};
$('dcola').onclick=async()=>{$('dcola').disabled=true;const r=await json('/cola-paso/'+PID+'/dejar',{});$('fcola').textContent=(r.ok?'✅ ':'⛔ ')+r.mensaje;$('rcola').textContent=(r.resumen||[]).join(String.fromCharCode(10));mirarCola()};
const ICO={listo:'✅','falló':'❌',corriendo:'⏳',espera:'▫️'};
function mirarArmado(s){const a=s.armado||{},f=a.fallos||[];armandoAhora=!!a.vivo;armadoHecho=!a.vivo&&!!a.tareas&&!f.length;
  $('detarmar').hidden=!a.vivo;$('arehacer').hidden=!!a.vivo||!s.linea;if(!a.vivo)$('detarmar').disabled=false;$('azip').hidden=a.vivo||!a.falta_flow;
  const fin=!a.vivo&&a.paso==='Terminado';$('adash').hidden=!fin||!s.linea;$('adash').href='http://localhost:5001/aprobar/'+(s.rel||'')+'/';
  $('fase7').textContent=a.vivo?'⏳ Armando: '+(a.paso||'')+' ('+(a.hechos||0)+'/'+(a.total||1)+')':a.detenido?'⏹ Detenido. La voz y el guion siguen guardados.':f.length?'⛔ '+f.join(' · '):fin&&a.falta_flow?'⏸ Todo armado menos '+a.falta_flow+' imágenes de Flow: copia los prompts, descarga el ZIP y pulsa «Procesar ZIP de Flow»':fin?'✅ Todo armado: abre el dashboard, revisa y renderiza':'';
  const tt=a.tiempos||{},dur=n=>{const x=tt[n];return x&&(x[1]||a.vivo)?' — '+enMin((x[1]||Date.now()/1000)-x[0])+(x[1]?'':'…'):''},tv=Object.values(tt),
    total=tv.length?String.fromCharCode(10)+'⏱ Total: '+enMin((a.vivo?Date.now()/1000:Math.max(...tv.map(x=>x[1]||x[0])))-Math.min(...tv.map(x=>x[0]))):'';
  $('pasosarmar').textContent=(a.tareas||[]).length?a.tareas.map(t=>(ICO[t[1]]||'')+' '+t[0]+dur(t[0])).join(String.fromCharCode(10))+total+(a.conteo||[]).map(x=>String.fromCharCode(10)+x).join(''):''}
function enMin(s){s=Math.max(0,Math.round(s));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' min'}
let armandoAhora=false,armadoHecho=false;
const armarManual=async d=>{$('armarya').disabled=true;$('fase7').textContent='⏳ Arrancando…';const r=await json('/armar-manual/'+PID,d);if(r.error){$('fase7').textContent='⛔ '+r.error;mirarCola();return}setTimeout(mirarVoz,1500)};
$('armarya').onclick=()=>{if(confirm(armadoHecho?'Este video ya está armado. ¿Armarlo otra vez?':'¿Armar todo ahora? Línea de tiempo, imágenes, clips y planos. Tarda; te avisa al terminar.'))armarManual({})};
$('arehacer').onclick=()=>{if(confirm('¿Repartir otra vez los planos animados? Agrega planos donde faltan y arma solo lo nuevo. Se queda todo lo que ya está hecho: voz, clips, imágenes y planos.'))armarManual({rehacer:true})};
$('azip').onclick=()=>armarManual({zip:true});
$('detarmar').onclick=async()=>{if(!confirm('¿Detener el armado? Lo que va a medias se guarda en _backup. La voz y el guion no se tocan.'))return;
  $('detarmar').disabled=true;$('fase7').textContent='⏹ Deteniendo…';const r=await json('/armar-detener/'+PID,{});await mirarVoz();if(r.error)$('fase7').textContent='⛔ '+r.error};
$('alinea').onclick=async()=>{const rel=$('alinea').dataset.r;let r=await json('/proyecto-abrir/linea',{rel});
  if(r.ocupada&&r.puede_cerrar&&confirm(r.mensaje+'\\n\\n¿Cerrar esa y abrir la de este video?\\n(Lo que no hayas guardado de esa aprobación se pierde.)'))r=await json('/proyecto-abrir/linea',{rel,reemplazar:true});
  $('fase7').textContent=(r.ok?'':'⛔ ')+r.mensaje};
const AJ=[['speed','l_speed','automática']];
function ajustes(){const o={};[['speed','speed']].forEach(([i,k])=>{const x=$('v_'+i);if(x&&x.dataset.t==='1')o[k]=x.value});return o}
function textoAjustes(){const a=ajustes();const p=[];p.push('velocidad '+(a.speed||'automática (0,98–1,05)'));return p.join(' · ')}
function resumenVoz(){const v=val('voz'),c=val('canal'),n=$('borrador').value.length,m=Math.round(n/1000);
  $('resumen_voz').innerHTML=v?'<small><b>Voz:</b> <code>'+v+'</code> · <b>Canal:</b> '+(c||'—')+'<br><b>Ajustes:</b> '+textoAjustes()+'<br><b>Guion:</b> '+n.toLocaleString('es')+' caracteres (≈ '+m+' min de audio)</small>':'<small>Elige canal y voz para ver el resumen.</small>';
  $('gprueba').disabled=!v||!$('borrador').value.trim();if(!cincoOcupado)$('gcinco').disabled=!v||!$('borrador').value.trim()}
AJ.forEach(([i,l,d])=>{const x=$('v_'+i);x.oninput=()=>{x.dataset.t='1';$(l).textContent=x.value;resumenVoz();salvar()}});
$('v_reset').onclick=()=>{AJ.forEach(([i,l,d])=>{const x=$('v_'+i);x.value=x.defaultValue;x.dataset.t='1';$(l).textContent=x.value});resumenVoz();salvar()};
document.addEventListener('change',e=>{if(e.target.name==='voz'||e.target.name==='canal')resumenVoz()});$('voz_codigo').addEventListener('input',resumenVoz);$('borrador').addEventListener('input',resumenVoz);setInterval(resumenVoz,3000);
let cincoOcupado=false;
async function mirarCinco(){const s=await json('/voz-cinco/'+PID);cincoOcupado=!!s.ocupado;$('gcinco').disabled=cincoOcupado||!val('voz');
  const i=s.info||{},m=i.segundos?Math.floor(i.segundos/60)+':'+String(i.segundos%60).padStart(2,'0'):'';
  $('fcinco').textContent=s.ocupado?'⏳ Grabando los primeros minutos del guion (puede tardar varios minutos)…':s.ok===false?'⛔ ai33 dio error y NO se reintentó. Revisa el historial en la web de ai33. Detalle: '+(s.log||'').split('\\n').slice(-3).join(' '):i.segundos?'✅ Listo':'';
  const marca=JSON.stringify(i)+'';if($('vcinco').dataset.m!==marca){$('vcinco').dataset.m=marca;$('vcinco').innerHTML='';
   if(i.segundos){const h=document.createElement('small'),p=document.createElement('audio');h.textContent='Primeros '+m+' min · '+i.caracteres.toLocaleString('es')+' caracteres del guion tal cual · '+i.ajustes;
    p.src='/voz-prueba-audio/'+PID+'?f=cinco.mp3&v='+s.v;p.controls=true;p.preload='metadata';p.style.display='block';p.style.width='100%';p.style.margin='8px 0';$('vcinco').append(h,p)}}
  $('gusar5').style.display=((i.segundos&&!s.prueba5&&!s.ocupado)||s.prueba5_pendiente)?'':'none';$('gusar5').textContent=s.prueba5_pendiente?'▶ Reintentar los pasos con el audio de 5 min':'▶ Seguir los pasos con este audio de 5 min (prueba)';$('gsalir5').style.display=s.prueba5?'':'none';
  if(s.prueba5)$('fp5').textContent='🧪 MODO PRUEBA: los pasos siguientes usan el audio de 5 minutos, no el video completo';else if(!$('fp5').dataset.msg)$('fp5').textContent='';
  if(s.ocupado)setTimeout(mirarCinco,5000)}
$('gusar5').onclick=async()=>{if(!confirm('¿Seguir los pasos siguientes con el audio de 5 minutos?\\n\\nSe usa ese audio y ese texto como si fueran la voz del video: tiempos, línea de tiempo, imágenes y render saldrán de solo 5 minutos.\\nLo que haya en la carpeta se guarda en _backup y puedes volver con «Volver al video completo».'))return;
  $('gusar5').disabled=true;const r=await json('/voz-cinco-usar/'+PID,{});$('gusar5').disabled=false;$('fp5').dataset.msg='';if(r.error){$('fp5').dataset.msg='1';$('fp5').textContent='⛔ '+r.error;return}mirarCinco();mirarVoz()};
$('gsalir5').onclick=async()=>{if(!confirm('¿Volver al video completo?\\n\\nLo hecho con el audio de 5 minutos se guarda en _backup y se restauran los archivos de antes.'))return;
  const r=await json('/voz-cinco-salir/'+PID,{});$('fp5').dataset.msg='';if(r.error){$('fp5').dataset.msg='1';$('fp5').textContent='⛔ '+r.error;return}mirarCinco();mirarVoz()};
$('gcinco').onclick=async()=>{if(!val('voz')){$('fcinco').textContent='⛔ Elige una voz o escribe su código';return}
  if(!confirm('¿Grabar los primeros 5 minutos del guion?\\n\\nVoz: '+val('voz')+'\\nAjustes: '+textoAjustes()+'\\nTexto: unos 5.000 caracteres del guion tal cual (≈ 5 min)\\n\\nGasta créditos de ai33 (más que la prueba corta).'))return;
  $('gcinco').disabled=true;cincoOcupado=true;const r=await json('/voz-cinco/'+PID,{estado:foto(),ajustes:ajustes()});if(r.error){$('fcinco').textContent='⛔ '+r.error;cincoOcupado=false;$('gcinco').disabled=false;return}mirarCinco()};
mirarCinco();
async function mirarPrueba(){const s=await json('/voz-prueba/'+PID);
  $('fprueba').textContent=s.ocupado?'⏳ Grabando las frases de prueba (1–2 minutos)…':s.ok===false?'⛔ ai33 dio error y NO se reintentó. Revisa el historial en la web de ai33. Detalle: '+(s.log||'').split('\\n').slice(-3).join(' '):s.lista&&s.lista.items?'✅ Prueba lista':'';
  $('gprueba').disabled=s.ocupado||!val('voz');
  const it=(s.lista&&s.lista.items)||[],marca=JSON.stringify(it)+s.v;if($('vprueba').dataset.m!==JSON.stringify(it)){$('vprueba').dataset.m=JSON.stringify(it);$('vprueba').innerHTML='';
   if(it.length){const h=document.createElement('small'),p=document.createElement('audio'),ol=document.createElement('ol');h.textContent='Ajustes usados: '+s.lista.ajustes+' · suenan en este orden:';
    p.src='/voz-prueba-audio/'+PID+'?f=1.mp3&v='+s.v;p.controls=true;p.preload='none';p.style.display='block';p.style.margin='8px 0';
    it.forEach(a=>{const li=document.createElement('li');li.textContent=a.emocion+' — «'+a.frase+'»';ol.append(li)});
    const b=document.createElement('button');b.type='button';b.textContent='▶ Escuchar test';b.onclick=()=>{p.currentTime=0;p.play()};$('vprueba').append(h,document.createElement('br'),b,p,ol)}}
  if(s.ocupado)setTimeout(mirarPrueba,4000)}
$('gprueba').onclick=async()=>{if(!val('voz')){$('fprueba').textContent='⛔ Elige una voz o escribe su código';return}
  $('gprueba').disabled=true;const r=await json('/voz-prueba/'+PID,{estado:foto(),ajustes:ajustes()});if(r.error){$('fprueba').textContent='⛔ '+r.error;$('gprueba').disabled=false;return}mirarPrueba()};
mirarPrueba();
$('gvoz').onclick=async()=>{
  if(!$('borrador').value.trim()||!val('voz')||($('opinion').checked&&!$('apruebo').checked)){$('fase4').textContent='⛔ Falta el guion, la voz o aprobar tu aporte';return}
  if(!confirm('¿SEGURO que quieres generar la voz?\\n\\nVoz: '+val('voz')+'\\nCanal: '+(val('canal')||'—')+'\\nAjustes: '+textoAjustes()+'\\nGuion: '+$('borrador').value.length.toLocaleString('es')+' caracteres (≈ '+Math.round($('borrador').value.length/1000)+' min)\\nSe graba en 2 partes y se unen solas.\\n\\nGasta créditos de ai33 (voz), OpenRouter (línea de tiempo) y puede gastar de Brave (imágenes). Después arma sola la línea de tiempo.'))return;
  const r=await json('/generar-voz/'+PID,{estado:foto()});if(r.error){$('fase4').textContent='⛔ '+r.error;return}mirarVoz()};
$('copiar').onclick=async()=>{
  const falta=[['el personaje',$('personaje').value],['el arco',$('arco').value],['el canal',val('canal')],...($('borrador').value.trim()?[['la voz',val('voz')]]:[]),['la URL',$('url').value]];
  const no=falta.filter(x=>!x[1].trim()).map(x=>x[0]);
  if(no.length){$('ok').textContent='⛔ Falta '+no.join(', ');return}
  if(!await crearCarpeta())return;
  $('texto').select();(navigator.clipboard?navigator.clipboard.writeText($('texto').value):Promise.reject()).catch(()=>document.execCommand('copy'));$('ok').textContent='✅ Copiado'};const ver22=()=>{const s=document.getElementById('soloclips').checked;document.getElementById('paso22').hidden=s;document.getElementById('sin22').hidden=!s};document.getElementById('soloclips').addEventListener('change',ver22);setInterval(ver22,1000);
let antesT='';const verTitulos=()=>{const a=document.getElementById('t_titulos'),i=document.getElementById('titulo');if(!a||a.value===antesT)return;antesT=a.value;
let d=document.getElementById('elegir');if(!d){d=document.createElement('div');d.id='elegir';a.after(d)}d.textContent='';
a.value.split('\\n').forEach(l=>{const m=l.match(/^\\s*\\d+[.)]\\s*(.+)$/);if(!m)return;const s=m[1].replace(/\\*\\*/g,'').replace(/^\\|[^|]*\\|\\s*(?:\\|[^|]*\\|\\s*)?/,'').replace(/^T\\d+\\s*[—–:|-]\\s*/,'').replace(/\\s*\\(T\\d+[^)]*\\)\\s*$/,'').replace(/^[«"]|[»"]$/g,'').trim();
const b=document.createElement('button');b.type='button';b.textContent=s;b.style.cssText='display:block;width:100%;text-align:left;margin:4px 0';
b.onclick=()=>{i.value=s;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));[...d.children].forEach(x=>x.textContent=x.textContent.replace(/^✔ /,''));b.textContent='✔ '+s;};d.appendChild(b)})};
setInterval(verTitulos,800);
let CT=[],ctAntes=null;const ctId=i=>document.getElementById(i);
const ctVer=()=>{const v=ctId('canaltit').value;if(v===ctAntes)return;ctAntes=v;const c=CT.find(x=>x.url===v);ctId('ct_nombre').textContent=c?c.nombre:(v||'El de siempre');ctId('ct_ej').textContent=c?'Ej.: '+(c.ejemplos[0]||''):'Sin copiar a ningún canal.'};
ctId('ct_cambiar').onclick=async()=>{const l=ctId('ct_lista');l.hidden=!l.hidden;ctId('ct_cambiar').textContent=l.hidden?'Cambiar':'Cerrar';if(l.hidden)return;CT=await (await fetch('/estilos-titulos.json')).json();l.textContent='';
[{url:'',nombre:'El de siempre',ejemplos:[]},...CT].forEach(c=>{const b=document.createElement('button');b.type='button';b.textContent=c.nombre+(c.ejemplos[0]?' — '+c.ejemplos[0]:'');b.style.cssText='display:block;width:100%;text-align:left;margin:4px 0';
b.onclick=()=>{const i=ctId('canaltit');i.value=c.url;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));l.hidden=true;ctId('ct_cambiar').textContent='Cambiar';ctAntes=null;ctVer()};l.appendChild(b)});
const a=document.createElement('a');a.href='/estilos-titulos';a.target='_blank';a.textContent='➕ Añadir o quitar canales';a.style.color='#8fb7ff';l.appendChild(a)};
fetch('/estilos-titulos.json').then(r=>r.json()).then(d=>{CT=d;ctAntes=null;ctVer()});setInterval(ctVer,800);
const durId=i=>document.getElementById(i);
const canalApi=async d=>(await fetch('/canal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).json();
document.querySelectorAll('.fila_canal').forEach(f=>{const nombre=f.dataset.canal,chip=[...document.querySelectorAll('#chips_canal label')].find(l=>l.dataset.canal===nombre);
  f.querySelector('.c_estado').addEventListener('change',async e=>{const r=await canalApi({nombre,estado:e.target.value});chip.hidden=r.estado!=='activo';
    const radio=chip.querySelector('input');if(chip.hidden&&radio.checked){radio.checked=false;radio.dispatchEvent(new Event('change',{bubbles:true}))}});
  f.querySelector('.c_desc').addEventListener('change',async e=>{const r=await canalApi({nombre,descripcion:e.target.value});chip.title=r.descripcion})});
// el canal trae su nicho, y con los dos ya se sabe en qué carpeta queda
const chipDe=()=>document.querySelector('input[name=canal]:checked')?.closest('label');
const verCarpeta=()=>{const c=chipDe(),p=durId('personaje').value.normalize('NFKD').replace(/[^\\x00-\\x7f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_+|_+$/g,'');
  const slug=t=>t.normalize('NFKD').replace(/[^\\x00-\\x7f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_+|_+$/g,'');
  durId('carpeta_prev').textContent=!c?'📁 Elige el canal para saber la carpeta.':!p?'📁 Escribe el personaje para saber la carpeta.':'📁 Carpeta nueva: '+slug(c.querySelector('input').value)+'/'+p+'_c'+c.dataset.codigo};
document.querySelectorAll('input[name=canal]').forEach(x=>x.addEventListener('change',()=>{const n=chipDe()?.dataset.nicho;if(n)durId('nicho').value=n;verCarpeta()}));
durId('personaje').addEventListener('input',verCarpeta);durId('nicho').addEventListener('change',verCarpeta);setTimeout(verCarpeta,1200);
document.querySelectorAll('.fila_canal').forEach(f=>f.querySelector('.c_nicho').addEventListener('change',async e=>{const chip=[...document.querySelectorAll('#chips_canal label')].find(l=>l.dataset.canal===f.dataset.canal);
  chip.dataset.nicho=(await canalApi({nombre:f.dataset.canal,nicho:e.target.value})).nicho;if(chip.querySelector('input').checked&&chip.dataset.nicho){durId('nicho').value=chip.dataset.nicho;durId('nicho').dispatchEvent(new Event('change',{bubbles:true}))}}));
durId('nc_crear').onclick=async()=>{const r=await canalApi({accion:'crear',nombre:durId('nc_nombre').value,descripcion:durId('nc_desc').value,nicho:durId('nc_nicho').value});
  if(r.error){durId('nc_msg').textContent='⛔ '+r.error;return}
  await salvar();sessionStorage.canalNuevo=r.nombre;sessionStorage.alto_crear=scrollY;location.reload()};
const sugerirDur=async()=>{const c=document.querySelector('input[name=canal]:checked');if(!c){durId('durinfo').textContent='Elige el canal y te sugiero la duración.';return}
const r=await (await fetch('/duracion?canal='+encodeURIComponent(c.value))).json(),b=durId('minutos');b.value=r.minutos;durId('durfijada').checked=true;
b.dispatchEvent(new Event('input',{bubbles:true}));b.dispatchEvent(new Event('change',{bubbles:true}));
durId('durinfo').textContent='Sugerida al azar (21 a 30). '+(r.anteriores.length?'Últimas del canal: '+r.anteriores.join(', ')+' min.':'El canal no tiene videos guardados.')};
document.querySelectorAll('input[name=canal]').forEach(x=>x.addEventListener('change',()=>{if(!durId('durfijada').checked)sugerirDur()}));
durId('otradur').onclick=sugerirDur;
// al elegir arco, el selector arranca en la duración de ese arco; después se puede mover
const DUR_ARCO={{minutos_arco|tojson}};
durId('arco').addEventListener('change',()=>{const m=DUR_ARCO[durId('arco').value.split(' ')[0]];if(m){const b=durId('minutos');b.value=m;b.dispatchEvent(new Event('input',{bubbles:true}))}});durId('minutos').addEventListener('input',()=>{durId('durfijada').checked=true});
const enviarGuion=document.getElementById('escribir').onclick;
document.getElementById('escribir').onclick=()=>{const v=i=>document.getElementById(i).value.trim(),radio=n=>(document.querySelector('input[name='+n+']:checked')||{}).value;
const bloques=v('estructura').split(String.fromCharCode(10)).filter(l=>l.startsWith('| B')&&!l.startsWith('| B |')).map(l=>l.split('|')[2].split(':')[0].trim());
const filas=[['Personaje',v('personaje')],['Arco',v('arco')],['Canal',radio('canal')||'⚠ sin elegir'],['Duración',mins()+' min'],['Título','después del guion'],['Estilo',document.getElementById('nombre').textContent],
['Estructura',bloques.length?bloques.length+' bloques: '+bloques.join(' → '):'aprobada'],['Clips',v('url').split(String.fromCharCode(10)).filter(x=>x.trim()).map(x=>x.split('/').pop()).join(', ')||'⚠ sin video']];
let d=document.getElementById('resumenenvio');if(!d){d=document.createElement('dialog');d.id='resumenenvio';d.style.cssText='background:#121728;color:#e8eaf2;border:1px solid #6d4cff;border-radius:14px;padding:20px;width:min(520px,90vw)';document.body.appendChild(d)}
d.textContent='';const h=document.createElement('h3');h.textContent='Confirma antes de escribir';d.appendChild(h);
filas.forEach(([a,b])=>{const f=document.createElement('div');f.style.cssText='display:flex;gap:12px;padding:8px 0;border-bottom:1px solid #232b47';const n=document.createElement('span');n.textContent=a;n.style.cssText='width:90px;flex:none;color:#8b93b5';const x=document.createElement('b');x.textContent=b;f.append(n,x);d.appendChild(f)});
const pie=document.createElement('div');pie.style.cssText='display:flex;gap:10px;justify-content:flex-end;margin-top:14px';
const no=document.createElement('button');no.type='button';no.textContent='Cancelar';no.style.background='#25304f';no.onclick=()=>d.close();
const si=document.createElement('button');si.type='button';si.textContent='Enviar guion';si.onclick=()=>{d.close();enviarGuion()};si.disabled=true;si.style.opacity=.4;pie.append(no,si);
const av=document.createElement('p');av.style.color='#ffd479';av.textContent='Comprobando los pasos…';d.appendChild(av);
fetch('/pendientes?p='+PID).then(r=>r.json()).then(r=>{const falta=r.falta||(!radio('canal')?'Falta elegir el canal':!v('url')?'Falta el video de referencia':'');av.textContent=falta?'⛔ '+falta+(falta.includes('3.1')?' — elige un título en la sección 8.':''):'✅ Todo listo';si.disabled=!!falta;si.style.opacity=falta?.4:1}).catch(()=>{av.textContent='⛔ No pude comprobar los pasos; refresca la página'});d.appendChild(pie);d.showModal()};
const okT=document.querySelector('[data-a=titulos]');okT.style.display='none';
// 5.2: primero el informe; el guion solo cambia si confirmas
{const ap=document.querySelector('[data-a=validar]');ap.textContent='✅ Aprobar sin cambiar el guion';const b2=document.createElement('button');b2.type='button';b2.textContent='✅ Aplicar las correcciones al guion';ap.after(b2);b2.id='aplicar_corr';$('borrador').addEventListener('input',()=>{b2.disabled=true;b2.title='El guion cambió: pulsa «Validar hechos» otra vez'});
 b2.onclick=async()=>{const r=await json('/paso/'+PID+'/validar?aprobar=1&aplicar=1',{estado:foto(),texto:$('t_validar').value});const antes=$('borrador').value.length;$('f_validar').textContent=r.error?'⛔ '+r.error:(r.guion?'✅ Aprobado y correcciones aplicadas al guion':'✅ Aprobado (no había guion corregido que aplicar)');
  const cam=$('t_validar').value.split('\\n').filter(l=>l.trim().startsWith('• «')).map(l=>l.trim());
  if(r.guion){$('borrador').value=r.guion;armar();voces();salvar();revisar();$('f_validar').textContent='✅ Se aplicaron '+cam.length+' cambios con éxito ('+antes.toLocaleString('es')+' → '+r.guion.length.toLocaleString('es')+' caracteres).';$('f_validar').style.cssText='color:#69f0ae;font-weight:700';
    const n=r.guion.length,meta=mins()*1000,k=x=>x.toLocaleString('es');
    if(n<meta*.88){$('f_validar').textContent+=' · ⚠ EL GUION QUEDÓ MÁS CORTO: '+k(antes)+' → '+k(n)+' caracteres (meta '+k(meta)+', faltan '+k(meta-n)+'). Pulsa «Expandir los bloques» en la sección 6.';
      $('f_validar').style.cssText='color:#ff5252;font-weight:700';const ex=$('escribir');ex.style.outline='3px solid #ff5252'}}mirarPasos();mirarVoz()}}
document.querySelectorAll('#t_validar,#t_semaforo').forEach(t=>t.style.cssText+=';height:380px');
// 5.4 semáforo: remata lo pendiente; muestra el estado final y los cambios sueltos, y solo cambia el guion si confirmas
{const ap=document.querySelector('[data-a=semaforo]');ap.textContent='✅ Aprobar sin cambiar el guion';const b3=document.createElement('button');b3.type='button';b3.textContent='✅ Aplicar los cambios del semáforo';ap.after(b3);b3.id='aplicar_sem';
 $('borrador').addEventListener('input',()=>{b3.disabled=true;b3.title='El guion cambió: pulsa «Pasar semáforo» otra vez'});
 b3.onclick=async()=>{const antes=$('borrador').value.length,cam=$('t_semaforo').value.split('\\n').filter(l=>l.trim().startsWith('• «')).map(l=>l.trim());
  const r=await json('/paso/'+PID+'/semaforo?aprobar=1&aplicar=1',{estado:foto(),texto:$('t_semaforo').value});const f=$('f_semaforo');
  if(r.error){f.textContent='⛔ '+r.error;f.style.cssText='color:#ff5252;font-weight:700'}
  else if(r.guion){$('borrador').value=r.guion;armar();voces();salvar();revisar();f.textContent='✅ Se aplicaron '+cam.length+' cambios con éxito ('+antes.toLocaleString('es')+' → '+r.guion.length.toLocaleString('es')+' caracteres).';f.style.cssText='color:#69f0ae;font-weight:700'}
  else f.textContent='✅ Aprobado (no había cambios que aplicar)';mirarPasos();mirarVoz()}}
// Lo interno lo hace la app sola: ficha 2.3, estructura 4.1 y prompt. Se ven, pero no se editan ni tienen botones.
['t_angulo','estructura','prompt'].forEach(id=>{const e=document.getElementById(id);if(e){e.readOnly=true;e.style.opacity='.65';e.style.cursor='default'}});
document.querySelectorAll('[data-h=angulo],[data-a=angulo],#proponer,#aprobar').forEach(b=>b.style.display='none');
[['paso23 summary b',' 🔒 la app lo hace sola'],['#fase3',' 🔒 la app lo hace sola']].forEach(([q,t])=>{const e=document.querySelector(q.startsWith('#')?q:'#'+q);if(e&&!e.textContent.includes('🔒'))e.textContent+=t});

document.getElementById('titulo').addEventListener('change',e=>{if(e.target.value.trim()){okT.disabled=false;okT.click()}});
</script>
<script src="/espectador.js"></script>"""


def vista():
    pid = request.args.get("p", "")
    if not re.fullmatch(r"[0-9a-f]{8}", pid):
        if pid:         # «➕ Nuevo video»: en blanco
            return redirect("/crear?p=" + proyectos_web.nuevo())
        # sin nada (menú): vuelve al que tenías abierto en esta pestaña; si no había, en blanco
        return "<script>location.replace('/crear?p='+(sessionStorage.crearPid||'nuevo'))</script>"
    return render_template_string(PAGINA, espectador=__import__("revisor_espectador").CAJA, arcos=animaciones.ARCOS, minutos_arco=animaciones.MINUTOS, canales=canales_web.canales(), registro=canales_web.registro(), panel_angulo=angulo_web.PANEL, pid=pid, pasos=pasos_web.PASOS, numeros={p[0]: p[1] for p in pasos_web.PASOS}, nichos=proyectos_web.NICHOS, fichas=estilos.todos(), palabras=escritor_guion.PALABRAS_MIN,
                                  angulos={c: canales_web.leer(c)["angulo"] for c in canales_web.canales()},
                                  voces=voz_web.VOCES, fijas=voz_web.asignadas(), clave=voz_web.con_clave())


def guion_ia():
    if request.method == "POST":
        d = request.get_json() or {}
        if d.get("solo_aporte"):
            try:
                return jsonify(aporte=escritor_guion.sugerir(d.get("guion", ""), d.get("anterior", "")), error="")
            except Exception as e:
                return jsonify(error=str(e)[:300])
        return jsonify(error=escritor_guion.empezar(d))
    return jsonify(escritor_guion.estado)


def checklist():
    d = request.get_json() or {}
    try:
        if d.get("proyecto"):
            proyectos_web.guardar(d["proyecto"], "estado", d["estado"])
            c = motor_web.carpeta_de(d["proyecto"])
            if c and (c / "estructura.md").exists():
                proyectos_web.carpeta(d["proyecto"])
                filas = checklist_web.revisar_carpeta(c)
                if all(ok is not False for _, ok, _d in filas) and (c / "PASOS.md").exists():
                    pasos_web.marcar(c, "5.3")
                return jsonify(filas=filas, error="")
        return jsonify(filas=checklist_web.revisar(d.get("guion", ""), d.get("aporte", ""), d.get("arco") or "1", d.get("personaje") or "borrador", d.get("opinion", True)), error="")
    except Exception as e:
        return jsonify(filas=[], error=str(e)[:300])
