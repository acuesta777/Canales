# Fallos de la prueba desde cero

| Fecha | Paso | Qué pasó | Arreglo |
|---|---|---|---|
| 2026-12-22 | 4 Voz | `listar_voces.py clone` falla si una voz no trae género (None[:7]) | usar `(v.get("gender") or "")[:7]` |
| 2026-12-22 | 2.1 | `historial.py buscar` no detecta Miguel Cabrera (historial lo guarda como "Miguel Cabrera rancho"/"retiro"); `similitud` lo reconoce como serie de 2 y exige --datos-clave y --pregunta | pasar --datos-clave y --pregunta reales a similitud; buscar con el nombre exacto registrado |

## 2026-12-22 · paso 2.1/5.3 · miguel_cabrera_v3
- Qué pasó: `historial.py buscar --personaje miguel_cabrera` dice "sin videos anteriores" aunque el historial de riqueza tiene "Miguel Cabrera rancho" (12-09, Arco 1) y "Miguel Cabrera retiro" (12-13, Arco 3). Esas entradas no tienen canal_yt, y el buscador no las encuentra.
- Arreglo pendiente (genérico): que `buscar` compare también por el nombre con espacios/mayúsculas y por el nicho cuando falta canal_yt.

## 2026-12-22 · paso 2.2 · miguel_cabrera_v3
- Qué pasó: la transcripción local (whisper "small") de un video de 23 min tardó ~20 min y salió con errores de nombres propios (Centodieci, Lagos Sáncler…). Además el subagente buscó la guía "ANÁLISIS DE GUION REFERENTE" en riqueza.md, pero está en la skill (PASO 0b), no ahí.
- Arreglo pendiente (genérico): usar la guía del PASO 0b en el encargo; para ahorrar tiempo, probar un modelo de whisper más rápido o transcribir solo en segundo plano mientras se hace otra cosa; corregir nombres propios con el guion verificado.

## 2026-12-22 · paso 5.3 · miguel_cabrera_v3
- Qué pasó: `historial.py buscar --canal riqueza --personaje "Miguel Cabrera"` vuelve a decir "sin videos anteriores" aunque el historial tiene "Miguel Cabrera rancho" y "retiro". El usuario decidió seguir tratándolo como desde cero ("de aquí en adelante todo se guarda").
- Arreglo pendiente (genérico): comparar nombres sin importar mayúsculas/espacios y por nicho aunque falte canal_yt; registrar este video con `historial.py registrar --canal-yt "clarida Budista"` al terminar.
- Nota (2026-12-22, 6.1): los scripts (voz_opinion.py) buscan <carpeta>.txt; el guion se llamó miguel_cabrera.txt y hubo que renombrarlo a miguel_cabrera_v3.txt. Arreglo genérico: la skill debe decir que el guion se guarda como <nombre_carpeta>.txt.
- Nota (2026-12-22, 6.1): no existe el limpiador de [EDITORIAL]/[TRANSFORMACION] que menciona la skill; lo hice a mano (copia con marcas en guion_marcado.md). Arreglo genérico: crear script limpiar_guion.py o hacer que voz_opinion.py ignore esas líneas.

## 2026-12-22 · paso 6.2 · miguel_cabrera_v3
- Qué pasó: al lanzar srt_single.py, un hook bloqueó con 'PASO 1 INCOMPLETO — corre clips.py primero; clips/ vacía'. Contradice la regla nueva (no cortar clips al principio; se cortan en 8.3 con la línea de tiempo). Además el subagente de 6.2 terminó sin informe y sin SRT.
- Arreglo pendiente (genérico): ajustar el hook para que no exija clips/ antes del SRT, o decidir que clips.py (pool de respaldo) corra antes de 6.2.
- Nota (2026-12-22, 7.1): lancé un subagente para armar la línea de tiempo y la skill dice que NO se delega (armar_todo.py hace todo desde el botón). Además bajó ~100 imágenes web antes de la aprobación. Arreglo: dejar 7.1 en el flujo principal.

## 2026-12-22 · 9.2 Render · hook pre-render da falso bloqueo (Cabrera v3)
- Qué pasó: `~/.claude/pipeline-guard.sh` cuenta como "Flow" todo segmento con `ia_prompt` que no sea `plano_animado`. Los segmentos `imagen_web` también tienen `ia_prompt`, así que dice "Solo 23/61 clips listos" aunque están las 23/23 imágenes de Flow (las 38 `imagen_web` se materializan aparte, no como `flow_XXXX_zp.mp4`).
- Arreglo propuesto (genérico, lo aplica el usuario): en la comprobación del hook excluir `type == 'imagen_web'` (y fichas) al contar `flow_segs`.

## 2026-12-22 · 6.1 Voz · cambio brusco de tono en el min 3:21 (Cabrera v3)
- Qué pasó: `[pain]` al inicio de un párrafo de ~560 caracteres; la voz sostuvo el tono todo el párrafo y "saltó" al pasar al siguiente. 14 de 17 etiquetas del guion cubrían >200 caracteres. Ninguna validación lo detectaba.
- Arreglo (genérico): `validar_guion_tts.py` (función `errores_etiquetas`) y `voz_opinion.py` bloquean si una etiqueta emocional cubre >200 caracteres hasta el fin de la línea; reglas actualizadas en `riqueza.md` y en la skill pipeline. El audio de Cabrera v3 se queda como está (decisión del usuario).

## 2026-12-22 · 9.2 Render · lo renderizado no coincidía con lo que el usuario vio en el dashboard (Cabrera v3, 7:02)
- Qué pasó: el usuario vio en la card #77 `collage_medida_002232_042` (Cabrera jugando); el video salió con `collage_medida_004193_040` (una casa, sin relación con lo narrado). El render usó `metadata.clips_order` guardado a las 14:22 (185 clips, 0 reciclados), idéntico a lo que muestra hoy `/api/render_preview`; lo que vio el usuario era otro orden (página sin recargar o orden reescrito después). No hay registro de qué escribió `clips_order` a las 14:22 (armar_relleno.alternar y /api/cola_auto_approve generan órdenes nuevos con semilla).
- Además: antes del min 15 los 34 huecos YT/collage tenían afinidad <0.30 (25 sin tramo buscado): relleno sin relación con lo narrado.
- Arreglo (genérico): regla dura "el render usa solo lo aprobado en el dashboard" (skill pipeline) + `render.py` se niega a rellenar, saltar o reciclar clips. Pendiente: que el botón de aprobar guarde exactamente el orden visible y mínimo de afinidad antes del min 15.

## 2026-12-22 · 8.1 Fotos · pocas fotos del personaje → relleno con tramos sin relación (Cabrera v3)
- Qué pasó: 26 fotos del usuario; antes del min 15 cada foto sale una vez, así que 25 huecos se llenaron con tramos al azar del video referente (casa, etc.).
- Arreglo (genérico): `fotos_commons.py` baja fotos libres (CC/PD) de Wikimedia Commons con créditos en `licencias.txt`; paso agregado a la skill pipeline (antes de "Aprobar y armar"). Cabrera v3: 38 fotos descargadas (wm_01…wm_38).

## 2026-12-22 · 7.1 Planos · planos cortados antes de acabar su frase (Cabrera v3)
- Qué pasó: `separar_planos` recorta en los bordes de bloques del SRT (que caen a mitad de oración) para cumplir ≥4 s entre planos; 10 de 61 planos terminaron antes de decir lo que muestran (ej. plano 51 termina antes de "Andrew Miller").
- Hecho en Cabrera v3: alargados los 2 que no chocan con reglas (planos 1 y 74). Los otros 8 chocan con la regla de 4 s / piezas ≥3 s / clip contiguo: decide el usuario.
- Pendiente (genérico): que `separar_planos` recorte en fin de ORACIÓN (no de bloque SRT) y avise cuando una regla obliga a cortar a mitad de frase.

## 2026-12-22 · 9.3 Verificar · verificar_render.py contaba todo como Flow (Cabrera v3)
- Qué pasó: "Solo 23/122 clips de flow" y video "con problemas"; los 122 incluían planos animados e imágenes web. Mismo falso positivo que el hook pre-render.
- Arreglo (genérico): solo cuenta segmentos con prompt de Flow y que no sean plano_animado/imagen_web (respaldo `verificar_render.py.pre-imagenweb`). Resultado: 23/23, video aprobado.

## 2026-12-23 · 4.1/9.3 · hook, variante y pregunta no llegaron al historial (Cabrera v3)
- Qué pasó: estaban escritos en estructura.md/angulo.md, pero metadata.json los tenía vacíos y el video no estaba en el historial; el punto "Distinto de los videos anteriores" falló y los próximos no sabían qué se usó.
- Arreglo (genérico): `estructuras.pasar_a_metadata` copia variante/hook/título/pregunta a metadata.json al guardar la estructura; regla en la skill para escribir datos_clave y registrar en el historial al terminar el render. Cabrera v3 registrado (hook C, variante D, T3). Siguiente hook recomendado: E.
