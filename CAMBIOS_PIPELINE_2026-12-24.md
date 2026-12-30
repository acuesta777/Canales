# Cambios del pipeline — 2026-12-24 (sesión «Prueba de planos animados»)

Sin commit (rama `planos-animados`). Páginas: `python3 estilos_web.py` → http://localhost:5097. Dashboard 5001.

## 1. Antes de escribir el guion — `parametros_guion.py` (5097/guion)
Barra de 15 a 50 min y de dónde sacar la información viral (video de los clips, otra URL, guion pegado o ninguna).
Guarda `<carpeta>/parametros.json`. Manda sobre el rango del arco (`historial.py target_chars --minutos N`). Todos los arcos.

## 2. Animaciones nuevas (vistas en un video de Jim, diseño propio) — `fichas_datos.py`, `atlas_templates/fichas.tsx`
Ficha de personaje (solo protagonista; necesita fotos_protagonista; `caras.swift` elige una foto con una sola cara),
cita a máquina (solo si la frase está tal cual en el guion) y franja de capítulo. Fila propia en 5097/animaciones.
No se ha probado en un video completo.

## 3. CapCut — `exportar_capcut.py`
Clips en el orden del dashboard, voz, música y zumbidos en pistas aparte; sin cifras ni rótulos.
`render.py` lo guarda solo en `<carpeta>/capcut/` con «Abrir en CapCut.command» (para apelaciones a YouTube).
Botón «Exportar a CapCut» en el dashboard. La prueba de 2 min se vio bien; el proyecto completo con sonido no se ha abierto.

## 4. Borrado mensual — `borrar_proyectos_viejos.py`
Ya no borra la carpeta entera: conserva capcut/, los archivos que usa, textos y voz; borra el resto (video final incluido).
Si no puede guardar el montaje, no toca nada. Probado en carpeta temporal.

## 5. Canales — `canales_web.py` (5097/canales, `config/canales/<canal>.json`)
Ángulo elegido (se revisa a mano), reservas, títulos con etiqueta Probado/Variante/Fresco y referentes con vistas.
La investigación se pide en el chat («investiga el canal X»). Ningún canal investigado todavía.

## 6. Cola «hazlo cuando me vaya» — `cola_noche.py`, `cola_web.py` (5097/cola)
Página de aprobación → «🌙 Dejar en cola» (error y no guarda si falta ZIP de Flow o video de referencia).
«▶ Correr ahora» o «corre la cola»: armar → ZIP → **aprueba el dashboard solo** → render. Estados pendiente / procesado / falló,
«Consultar dashboard» y «Ver log» por fila. SOLO en la cola; fuera de ella todo sigue manual.
Probada en simulación; falta una corrida real.

## 7. En todo render
No deja que el Mac entre en reposo (tapa abierta). `render.py` anota la música en `05-montaje/musica.txt`.

## 8. Antes, el mismo día
Rótulos de origen y fecha (ver CAMBIOS_PIPELINE_2026-12-23.md).

## Pendiente / ojo
- Botón viejo «🌙 Cola nocturna» del dashboard: quitado el 2026-12-24.
- Corrida real de la cola, ver la música en CapCut, probar las tres fichas en un video.

- Panel principal con todo: http://localhost:5097/panel (`panel_web.py`).
- Arranque automático de 5097, 5001 y 5098: `python3 instalar_arranque.py [quitar|reiniciar]`; tras cambiar código de una página, «reiniciar». Registros en ~/Library/Logs/canales.
- Página Consumo (tokens de Claude y caracteres de voz): 5097/consumo (`consumo_web.py`).
- Página «Crear video» (arma el texto para pegar en una sesión nueva): 5097/crear (`crear_web.py`).
- Crear video: botones de formato, música y efectos; `sonido.json` por video apaga música/efectos en render y CapCut.
- Crear video: «Escribir guion» (`escritor_guion.py`, claude -p sin herramientas) deja un borrador editable según la barra; la sesión lo revisa antes de la voz.
- Crear video: casilla de documento/hueco (se llena con el ángulo del canal) y aporte sugerido después del guion.
- Crear video: sección Voz (solo ai33); la voz fija del canal sale marcada.
- Crear video: check list antidesmonetización visible bajo el borrador (`checklist_web.py`).
- Crear video: check list antidesmonetización visible bajo el borrador (`checklist_web.py`).
- Cada video de «Crear video» se guarda solo (config/proyectos, /crear?p=id) y sale en 5097/proyectos.
- Crear video: crea la carpeta del video (<nicho>/<personaje>[_vN]) y guarda dentro; voz bloqueada hasta que hay guion.
- Crear video conectado al pipeline (`motor_web.py`): proponer/aprobar estructura, guion con arco+riqueza.md, «Generar voz» (voz_opinion.py con check list).
- Crear video: pasos 1-6 completos (PASOS.md, fotos, historial, referente, ficha, títulos, narrador/arranque, validación, semáforo, intro arco 8, SRT).
- Proyectos (5097/proyectos): tarjetas con filtros, carpetas por canal, ver/descargar/dashboard; «quitar» no borra archivos.
- Proyectos: cada tarjeta abre línea de tiempo (5099), dashboard y CapCut.
- Crear video: un reproductor por audio (completo, intro, opinión, cada tramo).
- Crear video: 7.1 automático tras la voz (generar_timeline del arco + mejorar_prompts); «Dejar en cola» marca 7.2.
- Camino manual: Armar marca 7.2 y 8.1-8.4, ZIP marca 8.5, render desde dashboard marca 9.1.
- Prueba corta = 10 min: subtítulos aceptan audio corto y no se registra en el historial.
- Crear video: referencia desde iCloud/yt por nombre del personaje (mp4 → referencia_mp4; texto con Whisper local); si no hay, URL.
- Varios videos de referencia (casilla, uno por línea; metadata «referencias»); armar_todo corta todos.
- Crear video reordenado en el orden del pipeline.
- 2.1 lo hace la página sola; mismo personaje: bloques < 50% contra todos sus videos del canal.
- 2.3 recibe los ángulos ya contados del personaje y propone otro.
- Casilla «solo para clips»: no transcribe, salta 2.2, el guion sale de la ficha del ángulo.
- 3.1: canal de estilo por URL; no repite la forma de títulos anteriores (bloquea al aprobar).
- Estilos de títulos en pantalla aparte (/estilos-titulos); en Crear video solo se elige.
- Escritor de la página usa biblioteca de ganchos/anti-IA/políticas; validador_guion (arcos 1-2) en check list y antes de la voz.
- El escritor, títulos, estructura y pasos de la página leen en vivo las reglas de guion de pipeline/SKILL.md.
- Duración sugerida al azar (21-30) lejos de las últimas del canal; botón Otra duración.
- «Escribir guion» no arranca si faltan pasos 1.1–4.1.
- Resumen de confirmación (Cancelar / Enviar) antes de escribir el guion.
- Respaldo diario a iCloud (respaldo.py, 22:00, 30 copias, sin claves).
- Elegir un título lo aprueba solo (3.1).
- Títulos parecidos a uno ya usado se reescriben solos antes de mostrarse.

- Etiquetas [disgust], [embarrassment] y [surprise] prohibidas en todo guion (reglas, escritor y validador de voz).
