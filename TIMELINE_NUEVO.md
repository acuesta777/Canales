# TIMELINE NUEVO — cómo se arma la línea de tiempo (2026-12-29)

Un solo generador para todos los arcos: `timeline_nuevo.py`. Reemplaza a los `generar_timeline_<arco>.py` **arco por arco**: un arco lo usa
en cuanto sus triggers de Flow están **confirmados por el usuario** (`reglas_triggers.CONFIRMADOS`). Hoy: **arco 2**. Los demás siguen con su
generador de siempre hasta que el usuario diga sus triggers. Los archivos viejos no se borran (regla del proyecto).

## Por qué se cambió (lo que estaba mal)
| Antes | Problema |
|---|---|
| La IA (Gemini) inventaba el inicio y fin de cada segmento al leer lotes de 90 s del SRT | Tiempos que no coinciden con el audio; segmentos de 10–11 s; nadie decidía la duración con criterio |
| El generador buscaba solo **triggers** (dinero, lugar, funeral…) y cada uno daba una imagen de **Flow**; lo demás eran huecos | Flow mandaba: salía desde el segundo 11 y los clips de YT no aparecían hasta el minuto 3 |
| La lista de triggers estaba escrita a mano dentro del prompt (16 triggers, marca «Caxando Famosos», «7–15 momentos») | La IA no leía la tabla de triggers del arco; gastaba segmentos que luego se descartaban |
| Un `generar_timeline_*.py` por arco, con sus propios triggers copiados | Triggers inventados/copiados entre arcos |
| `agregar_planos.py` rellenaba cuotas de planos por minuto y hasta quitaba Flow/imágenes para hacer sitio | Desordenaba lo ya decidido |

## El proceso nuevo
```
SRT/audio ──► PASO 1  timeline_segmentar.py   CÓDIGO corta en tramos de 3–8 s  (los segundos NUNCA los decide la IA)
          ──► PASO 2  timeline_etiquetar.py   IA etiqueta cada tramo (qué es lo más importante que mostrar)
          ──► PASO 3  timeline_nuevo.py       REGLAS fijas deciden tipo, duración final y variedad
          ──► PASO 4  cerrar_timeline.cerrar  planos con estilo, fichas, relleno de clips de YT, personas reales
```

### Paso 1 — cortar el audio (código, `timeline_segmentar.py`)
- Entrada: `05-montaje/whisper_palabras.json` (tiempo exacto de cada palabra); si no existe, el `.srt` repartido por palabras.
- Se corta **solo donde termina una frase** (punto, `?`, `!`, `…`) o hay una pausa ≥ 0,55 s; si no hay otro sitio, en coma o pausa ≥ 0,22 s.
- Cada tramo dura **3–8 s**. Una idea larga se parte en tramos seguidos; una corta se une con su vecino. El tramo llega hasta el inicio de la
  palabra siguiente (la pausa cuenta dentro del tramo). Tramos **contiguos**: cubren todo el audio, de 0 al final.
- **Duración (quién decide):** el código, por la idea (una frase = un tramo). RITMO: objetivos que se alternan `[4.5, 6.5, 3.8, 7.0, 5.0, 6.0]` s,
  así nunca salen tres tramos mecánicamente iguales.
- Prueba (Puma): 67 tramos, 3,1–7,9 s, media 5,4 s, 0 fuera de rango.

### Paso 2 — etiquetar (IA, `timeline_etiquetar.py`)
La IA (Claude haiku, suscripción; lotes de 30 tramos; caché en `05-montaje/etiquetas_tramos.json`) NO toca segundos. Por tramo responde:

| Campo | Valores |
|---|---|
| `que` (lo más importante a mostrar; prioridad en este orden) | `persona` · `lugar` · `fecha_cifra` · `cosa` · `hecho` · `idea` |
| `persona` | `protagonista` · `familiar` · `otra` |
| `busqueda` | lo que se escribiría en Google Imágenes («hijo de José Luis Rodríguez El Puma») |
| `escena` + `prompt` | solo si describe una escena de la **lista de Flow del arco**; el prompt en inglés describe **solo COSAS** |

### Paso 3 — tipo, duración y variedad (reglas, `timeline_nuevo.py`)
| Etiqueta | Tipo |
|---|---|
| escena de la lista de Flow del arco | **Flow** (solo cosas, nunca personas) |
| persona = protagonista | su **foto real** (`fotos_protagonista/`, sin repetir) |
| persona familiar/otra · cosa | **imagen web** buscada (gratis; Brave de respaldo; si no, foto del protagonista) |
| lugar · fecha_cifra | **plano animado** (mapa con zoom, ficha, estilo del Atlas) |
| hecho · idea | **hueco = clip de YT en marco** (lo llena el relleno) |

- **Duración por tipo:** un mapa o una ficha necesitan ≥ 6 s para leerse: toman tiempo del tramo siguiente si a este le quedan ≥ 3 s.
- **Variedad:** nunca dos del mismo tipo seguidos ni dos imágenes fijas pegadas; entre imágenes entra un clip de YT, así que **los clips de YT
  aparecen desde el segundo 0** (no desde el minuto 3).
- Prueba (Puma, 6 min): 31 segmentos — 13 imágenes web, 11 planos, 7 fotos del protagonista, 0 Flow (el guion no tiene escena específica) y
  25 huecos para clips de YT; 0 repetidos pegados; ninguno > 8 s; el primer clip de YT cae en el segundo 8.

### Paso 4 — cierre común (`cerrar_timeline.cerrar(..., nuevo=True)`)
- `agregar_planos` solo da **estilo** a los planos del paso 3 (cuota por minuto desactivada); sin relleno de planos ni de imágenes web propio.
- Fichas de datos (`fichas_datos.proponer`): una ficha de **lugar** sale como **mapa con zoom** (`planos_nuevos.lugar_de/mapa_lugar`).
- `armar_relleno.propuesta`: reparte los huecos entre clips de YT y fotos.
- `personas_reales.aplicar(colas=False)`: dos Flow seguidos no van; ningún plano pasa de 8 s (lo que sobra queda hueco para un clip).

## Reglas de usuario que viven en el código
1. **Triggers de Flow por arco (`reglas_triggers.py`)**: cada arco declara SUS triggers; solo los de `FLOW[arco]` van con Flow. **Al crear un
   arco (o su primer video) se PREGUNTA al usuario cuáles son; nunca se copian de otro arco.** `CONFIRMADOS` = arcos ya confirmados. Los demás se
   usan provisionales y cada corrida lo avisa con ⛔.
   - **Arco 2 (confirmado):** `funeral, accident, hospital, illness, poverty`. Válidos del arco: los 16 de riqueza.
2. **Flow = cosas, nunca personas.** El prompt de Flow no lleva siluetas, dolientes, médicos, manos ni multitudes; si trae gente, el segmento
   pasa a imagen real (`reglas_triggers.PERSONAS`).
3. **Personas = imagen real, nunca Flow** (protagonista, esposa, hijos, hermanos…). Búsqueda siempre con el nombre del protagonista y su apodo
   («hijo de José Luis Rodríguez El Puma»). Gratis (Wikimedia/DuckDuckGo) → si ninguna sirve, **Brave** → si tampoco, **foto del protagonista**
   (`validar_fotos._brave_persona`); nunca un clip cualquiera.
4. **Ningún plano pasa de 8 s; tramos de 3 a 8 s.**
5. **El estilo de un plano SÍ se puede repetir en el mismo video, con otros colores y otra animación** (pedido del usuario, 30-12-2026), y con 3 planos distintos en medio. Solo los de foto con frase (`timeline_nuevo.repetibles`); cine negro, cuaderno y mapas, una vez. El periódico sale hasta 4 veces, cada una con otra página (ver abajo).
6. **Lugar = plano de mapa con zoom** (no una tarjeta de texto).
7. **Imágenes de Flow van en marco** con fondo/color/diseño distinto por imagen (`marco_flow.py`, `enmarcar_flow.py`, conectado a `render.py`).
8. El ZIP de Flow se salta si todos los Flow del timeline ya tienen su imagen animada (`armar_todo.flow_listo`).

## Dónde se conecta en la app
`motor_web.armar_linea` (botón «Armar línea de tiempo» / paso 7.1): si el arco está en `reglas_triggers.CONFIRMADOS` corre `timeline_nuevo.py`;
si no, el `generar_timeline_<arco>.py` de siempre. Después corre `mejorar_prompts.py` (solo toca los Flow).

## Archivos
| Archivo | Para qué |
|---|---|
| `timeline_nuevo.py` | orquesta los 4 pasos; `python3 timeline_nuevo.py <carpeta>` |
| `timeline_segmentar.py` | paso 1 (código) |
| `timeline_etiquetar.py` | paso 2 (IA) |
| `reglas_triggers.py` | triggers por arco, lista de Flow, `CONFIRMADOS`, filtro de personas en prompts |
| `personas_reales.py` | personas → imagen real, sin Flow seguidos, planos ≤ 8 s |
| `cerrar_timeline.py` | cierre común (parámetro `nuevo`) |
| `motor_web.py` | elige el generador por arco |
| `validar_fotos.py` | juez de fotos + respaldo Brave/protagonista |
| `planos_nuevos.py`, `atlas_templates/fichas.tsx`, `fichas_datos.py` | mapa con zoom para lugares |
| Copias de lo anterior | `_backup/*_antes_*.py` |

## Qué NO está hecho / no se probó (honesto)
- **«Tele vieja» entre clips de YT:** pendiente. Los marcos de clips de YT e imágenes web ya existen (ver «Marcos» abajo) pero solo se probaron con un clip suelto, no en un render completo.
- **Triggers de Flow de los demás arcos** (1, 3, 5, 6, 7, 8, 9, 10, 12…): pendientes de que el usuario los diga; hasta entonces usan su generador viejo.
- El generador nuevo se probó en una **copia del Puma** (`pruebas/tl_nuevo_puma/`, solo hasta el timeline); **no** se probó desde el botón de la app, ni el
  armado ni el render con él, ni con un video nuevo de punta a punta.
- `mejorar_prompts.py` con cero Flow: sin probar.
- El Puma real (`tras_la_verdad/jose_luis_rodriguez_c1008`) conserva su timeline anterior (parchado a mano); su ZIP de Flow trae más imágenes de las que usa.
- La etiqueta de la IA puede equivocarse (p. ej. un tramo de «idea» que era «hecho»); se corrige con el botón «Buscar otra» o editando `05-montaje/etiquetas_tramos.json`.
- Duraciones por tipo (imagen 3–5, clip 5–8, mapa/ficha ≥ 6) son propuesta, no medidas en un video de referencia.

## Estilo del plano animado por MOMENTO (2026-12-30)
`momentos_planos.py` (tabla aprobada por el usuario): momento → estilos que encajan (viaje, monto, fecha, cita, lista, comparación, secreto, giro, pregunta).
La IA solo etiqueta el `momento` de cada tramo (paso 2); `timeline_nuevo.estilos_por_momento` elige el primer estilo de la lista que no se usó en el video y lo
guarda en `05-montaje/planos_elegidos.json`, que `agregar_planos` ya respeta. Un tramo con momento lleva plano; sin momento (ni lugar/fecha) queda clip de YT.
Probado en la copia del Puma: 10 planos con estilo de la tabla. Observación: la IA marca muchos «pregunta» y «comparación» (8 y 8): puede estar siendo generosa.

## Marcos de clips YT e imágenes web (render.py, 2026-12-30)
Con los planos (render card por card) y `marco_flow` encendido: **todo clip de YT** va dentro de un marco (claqueta «TOMA n») con fondo/color/estilo distinto;
**las imágenes web** van en marco el **80 %**; el 20 % sin marco solo si es foto grande (≥1000×700 y ≥50 KB); una foto chica siempre va en marco.
Los fondos no repiten combinación estilo×color con los de Flow (hay 48 combinaciones; en un video con más de 48 marcos se repiten). Solo actúa en el
render con planos; sin planos el render sigue como antes. Prueba: un clip real enmarcado (claqueta TOMA 4, fondo verde); render completo sin probar.

## Corrección (2026-12-30): el estilo viaja dentro del plano
`agregar_planos` movía los planos y perdía el estilo de la tabla (solo 2 de 13 coincidían). Ahora `timeline_nuevo.plano_con_estilo` crea cada plano COMPLETO
(atlas_id, prompt, título…) con el estilo de la tabla, y en modo nuevo `cerrar_timeline` NO llama a `agregar_planos`. Un plano sin estilo libre en la tabla
para su momento queda clip de YT. Las fichas de datos (fecha, cifras, collage, recorrido) mandan sobre el estilo de la tabla donde coinciden.
Puma: 11 planos, 7 con estilo de la tabla + 4 fichas. El relleno deja huecos para clips de YT desde el segundo 0 (`armar_relleno`, si existe `tramos.json`).

## Relleno 80/20, collages con diseño y rótulos (2026-12-30)
- **Relleno:** 80 % «YT en collage» / 20 % YT normal a pantalla completa (`mezcla_relleno.json`; `timeline_nuevo` lo escribe si no existe). Las fotos ya son segmentos del timeline.
- **Collage (`collage_marcos.py`):** clip dentro de un marco sobre un fondo oscuro que cambia en cada uno: 8 fondos (cuadrícula, pececitos, puntos, rayas, rombos, ondas, estrellas, escamas) × 7 paletas oscuras (sin rosa ni verde) × 7 marcos
  (foquitos amarillos, neón, polaroid, cinta de película, doble borde, tele, simple), tamaño y posición distintos. Dos seguidos no repiten fondo, marco ni color. Solo con timeline nuevo (`tramos.json`).
- **YT normal:** sin marco (el collage ya trae el suyo). Para enmarcarlo también: `"marco_yt": true` en metadata.json (render.py).
- **Rótulos (`rotulos_ia.py` + `rotulos.py`):** texto estilo «tercio inferior» (franja de claqueta + nombre + línea pequeña) abajo a la izquierda, en el segundo EXACTO en que se menciona
  una persona (o su parentesco resuelto con nombres del guion: «las hijas» → LILIANA Y LILIBETH), un año, una fecha o un monto. La IA elige qué rotular y la palabra ancla; el código pone el segundo con los tiempos por palabra de Whisper.
  Cada ≥ 9 s, 3,5 s de duración, ninguno sobre planos/fichas. Se guarda en `05-montaje/rotulos_ia.json`; `rotulos.poner` lo usa al renderizar (si hay `tramos.json`).
- **Sin probar:** render completo con rótulos y collages. Observación: algunos clips de YT traen subtítulos quemados y el anti-huella (hflip) los deja al revés.

## Modo prueba (audio de 5 min) — qué se acelera
- Se detecta solo: existe `_modo_prueba_5min.json` (botón de la app), `metadata.video_prueba/prueba_corta`, o el audio dura < 10 min (`armar_todo.es_prueba`).
- Del video de referencia solo se usan los **primeros 3 min** (`PRUEBA_SEG = 180`, variable `CLIPS_HASTA`): `clips.py` descarga con `--download-sections` y corta solo ahí; `clips_buscados.py` recodifica/descarga solo ese tramo; `armar_relleno.a_medida` elige tramos dentro de esos 3 min.
- Solo se cortan los clips que piden los huecos (+25 %), y el relleno no pasa de `huecos + 10 %` (antes +150 s).
- Imágenes web: las búsquedas de candidatas se bajan en paralelo (6 a la vez) antes de elegir con CLIP.
- Mezcla del relleno editable en el encabezado del dashboard 5001 (`/api/riq/mezcla/<carpeta>`).

## Logo y subtítulos del video de referencia (se tapan al cortar)
- `clip_texto.analizar_referencia(video, carpeta)` mira 16 fotogramas de la franja de subtítulos UNA vez por video (guarda `05-montaje/referencia_limpieza.json`): modo `todo` (≥40 % de fotogramas con texto → se tapa la franja en todos los clips), `algunos` (a ratos → solo los clips que los traen, `tapar_en_sitio`), `ninguno`.
- La marca de agua (arriba a la derecha) se tapa siempre. El blur va DENTRO del ffmpeg que corta (`clips.cut_clips`, `armar_relleno.a_medida`, `clips_buscados`): cero pasadas extra y los clips ya salen limpios en las cards del dashboard.
- `clips/_limpios_desde.txt` marca desde cuándo los clips salen limpios; `clip_texto.limpiar` (collage/render) no los vuelve a tapar. Clips viejos siguen pasando por `limpiar`.

## Dashboard = render (marco de las imágenes web)
- Antes el marco de las imágenes web se ponía solo al renderizar: la card del dashboard mostraba la foto sin marco y el video salía con fondo. Ahora `enmarcar_flow.enmarcar_web(carpeta)` lo pone al crear la card (al final de `agregar_imagenes.materializar`, tras reemplazar una imagen y al inicio del render).
- El clip sin marco queda en `03-imagenes/_sin_marco/` (+ `.json` con el diseño); el render ya no vuelve a enmarcar esos clips. Regla 80/20 (20 % sin marco solo si la foto es grande) en `web_va_enmarcada`.
- Las imágenes de Flow hacen lo mismo: `enmarcar_flow.enmarcar_flow_cards` (después de animar el ZIP en `armar_todo.procesar_zip` y al inicio del render); el render no repite el marco si existe `03-imagenes/_sin_marco/<clip>.json`. (Sin probar con Flow real: el Puma no tiene.)
- Rótulos sobre las cards: `/api/riq/rotulos/<carpeta>` (`rotulos.lista`, los mismos que pone el render) y el dashboard los dibuja sobre cada card que los cruza, con «sale en M:SS». Los voltea al azar del render (anti-huella) NO se muestran en las cards, a propósito.
- Sin cifras repetidas: si un rótulo (abajo a la izquierda) ya dice una cifra («53 AÑOS / EDAD DEL FALLECIDO») en el mismo momento en que `numeros.py` pintaría esa cifra grande, se quita la cifra grande y queda el rótulo (`rotulos.numeros_sin_repetir`, usado en `numeros.poner` y en el dashboard). Las cards del dashboard muestran también las cifras grandes que sí quedan («▶ cifra a los M:SS»).
- Marco «televisor» (`collage_marcos.py`, `_televisor`): televisor de tubo dibujado con código (madera oscura, pantalla redonda con brillo y viñeta, perillas, rejilla, antena, patas). No está en la rotación normal: `plan(n, semilla, televisores=5)` lo pone 5 veces en un video de ~40 min (separados, nunca en el primer collage, cada uno distinto en madera, perillas, fondo y color); `armar_relleno` pasa `televisores=1` cuando el video es prueba. Los collages de reemplazo suelto (`plan(1)`) nunca lo usan.
- Fotograma animado (`fotograma_animado.py`): tipo de relleno nuevo, `fotograma` en la mezcla (`mezcla_relleno.TIPOS`, defecto 10 %). Toma el fotograma más nítido de un clip YT (limpio, sin negros ni quemados), le aplica el anti-huella y lo anima con zoom 1.5 + paneo (`zoompan_clip`). Sale como `clips/fotos/collage_fotograma_<clip>.mp4` (+ `.json` con `"fotograma": true`); en el dashboard se ve como «🎞 FOTOGRAMA ANIMADO». Rechazarlo da otro fotograma. El panel «Mezcla del relleno» (dashboard y página de aprobación) lo muestra con su %.
- **Foto o video** (2027-01-01, `clip_movimiento.py`): mide si en el clip se mueve alguien una vez descontado el zoom y el paneo (fotos ≈ 0; video > 0,8). El fotograma animado sale SOLO de clips que ya son una foto, y ese clip no se vuelve a usar; si al turno le toca un video de verdad, se queda como video y el fotograma pasa al próximo clip-foto. Igual en el botón «Rechazar».
- **De 1 clip, hasta 3 planos** (2027-01-01, `tramos_protagonista.repetido`): solo cuando se acaban los tramos nuevos, un clip del protagonista vuelve a salir en una forma que no haya usado (collage, normal y, la última, una foto suya animada), más de cerca y a 5 min o más de las otras veces. Primero los que menos han salido. Si su primera salida fue una foto animada, no se repite. La forma de cada uno queda en `clips/_tramos_formas.json`.
- **De qué habla la voz en cada card** (2027-01-01, `frases_cards.py`): línea amarilla «🎙 …» en todas las cards del dashboard, resumen de 4 a 10 palabras de lo que se oye en ese tramo (Haiku, con los tramos de alrededor como contexto); al tocarla sale la frase exacta. Se calcula al final del armado y, si falta, el dashboard la pide en segundo plano. Caché: `05-montaje/frases_cards.json`.
- Clips quietos: `clip_estatico.py` anima como foto los clips que son una foto con zoom (poco movimiento Y el último fotograma = el primero con zoom/paneo); un video con poco movimiento (entrevista) no se toca. Corre en collages y en `armar_relleno.animar_estaticos`.
- Fichas de lista y recorrido (`fichas_datos.alargar_listas`): pueden durar hasta 12 s. Duran hasta que el audio dice el último dato (Whisper) + lo que tarda en decirlo, tapando los huecos de relleno de al lado (sus `medida_<inicio>_<dur>` salen de `clips_order`). En el recorrido, la línea llega a cada punto cuando el audio lo dice y se mueve todo el tiempo de la ficha (`atlas_templates/fichas.tsx`, `f.tiempos`); no se anima rápido y queda quieta.

## Regla dura: la imagen nunca se adelanta al audio (2026-12-30)
La búsqueda de imagen de cada tramo solo puede usar lo que **ese tramo dice** (más nombres propios, años, meses y palabras de ayuda como «entrevista» o «mapa»).
Si la IA pone algo que el tramo no dice (ejemplo: el tramo dice «una sigla de tres letras» y la IA buscó «prueba de ADN»), el código descarta la búsqueda y el tramo queda como «idea».
Lo hace `timeline_etiquetar.palabras_inventadas()` en el paso 2, para todos los arcos y guiones (no depende del prompt). Las siglas ya dichas en los 6 tramos anteriores se permiten.

## Reglas tras la primera prueba en cola (2026-12-30) — para todos los videos
- **Nada de texto en espejo:** `clip_texto.puede_voltear(clip)` mira 2 fotogramas por segundo; si se leen 2 letras seguidas, el clip NO se voltea (ni hflip ni vflip). Ante la duda o un error, no se voltea. La usan
  `render.py` (también los reciclados), `render_dinastia.py`, `render_timeline.py`, `render_futbol.py`, los collages (`armar_relleno.alterar_para`) y los fondos de los planos (`generar_clips_remotion`).
- **Televisores del video de referencia:** `tele_referencia.py` detecta con CLIP (local) los segundos en que el referente ya trae un televisor dibujado; `clips.py`, `clips_buscados.py` y `a_medida` no los usan.
- **Cupo de televisores nuestros (5 por video, 1 en prueba):** `collage_marcos.plan(inicio=, saltar=)` los pone en turnos que sí se usan (antes podían caer en un turno de lámina con fotos y no salir).
- **Láminas con fotos:** `armar_relleno.FONDOS` ya no tiene verde.
- **Verificador:** el peso mínimo va con la duración (1,25 MB por minuto, tope 50 MB) y solo cuenta como Flow lo que tiene `source: flow`. La cola ya no mezcla el check list del guion con los motivos del fallo.

## Validador visual del video terminado (`validador_visual.py`, 2026-12-30)
- Corre solo al final de `render.py` (botón del dashboard o cola) y mira un fotograma por segundo. **Avisa con el minuto; no frena ni cambia el video.**
- Texto al revés: lee cada fotograma en espejo; si ahí salen palabras de los guiones que no salen al derecho, está volteado. Televisores: cuenta contra el cupo (5; 1 en prueba). Fondos verdes o rosados: borde liso de ese color.
- Resultado en `05-montaje/validacion_visual.json`; se ve en la página de la cola («👁 Revisión visual») y en el log del render. Si una revisión falla, sale «sin revisar»: nunca se da por buena.
- A mano: `python3 validador_visual.py <carpeta> [video.mp4]`. Todo local, sin créditos.
- Límites: no lee letras muy pequeñas, borrosas o decoradas, ni juzga si la imagen encaja con el audio.

## Búsquedas con identidad y texto en grande (2026-12-30)
- `identidad.py`: ficha en `05-montaje/identidad.json` (nombre, apodo, oficio, tocayos), corregible a mano. La usan `validar_fotos.py`, `agregar_imagenes.py`, `web_relleno.py`, `clips_buscados.py`, `buscar_clip_yt.py`, `angulo_web.py`, `generar_clips_remotion.py` y `reemplazos_cards.py`.
- Una foto de un familiar solo entra si su página nombra al protagonista y al familiar. No reconoce caras: mirar siempre el dashboard.
- `plano_texto.py`: objeto sin foto clara → plano animado con el texto en grande (`texto_grande` en el segmento).
- Dashboard: «🔎 Corregir fotos equivocadas» (`reemplazos_cards.corregir`) repasa todo; «✗ Rechazar» usa las mismas reglas en una card. Lo quitado va a `03-imagenes/_rechazados`.
- El check list ya no incluye el tono de la voz.
- **Sin probar todavía:** un armado nuevo completo con esto y los clips de YouTube por oficio.

## Qué clips del video de referencia se usan (2027-01-01; manda sobre lo de antes)

- **Casilla «🚫 Filtrar clips que contengan»** (paso 10 de la app; `metadata.json` → `filtrar_clips`). Apagada por defecto: no se filtra ningún objeto en ningún arco. Encendida: el juez de imágenes mira el video de referencia una vez (`05-montaje/clips_filtrados.json`) y quita solo lo escrito. También vale para los clips buscados y el botón «Rechazar».
- **Cuándo:** el corte empieza al elegir el video de referencia (`precorte.py`) y corta todo, sin filtrar. Al crear la carpeta (`armar_todo.py cortar`) y al guardar la casilla (`armar_todo.py analizar`) se adelanta el análisis del video. El filtro se aplica en «Llenar huecos», que es el mismo paso a mano y en la cola. Si la casilla cambia después de armar, la cola vuelve a armar y la página pide «Repartir planos otra vez» (`filtro_usado` en metadata.json).
- **Orden por hueco** (`armar_relleno.gente_a_medida`): tramo nuevo del protagonista → otro tramo del video (lugar o cosa; 1 de cada 3 huecos empieza por ahí) → uno suyo ya usado una vez, a 5 min o más y acercado (`tramos_protagonista.repetido`) → foto. Desde el min 15 solo suyos y 1 de cada 3 huecos es foto.
- **Protagonista** = vale de lado, con gafas, de joven o de lejos. Solo se descarta el tramo cuya cara principal es claramente de otro.
- **Letreros:** los logos o paredes de un evento ya no cuentan como letrero ajeno; solo el texto puesto por el editor.
- Arcos de riqueza: tramos al azar, salvo que se escriba algo en la casilla.
- Prueba (Puma, 162 huecos): de 68 clips y 94 fotos a 141 clips y 21 fotos.

## Personas, rótulos y letreros ajenos (2026-12-31)
- **Personas sin comprobar no salen** (`validar_fotos.py`): quien es «familiar» en un momento lo es en todo el video y se busca con su parentesco («Oswaldo hermano de…»). Si solo hay un nombre de pila o ninguno («madre del joven»), la página de la foto tiene que hablar también del protagonista; con nombre y apellido propios basta con que nombre a esa persona. Las fotos bajadas antes también pasan esta prueba. Sin foto comprobada va una foto del protagonista.
- **Periódico: 4 páginas distintas que van rotando** (31-12-2026; `atlas_templates/diario_26_mas.tsx`, `_pagina_periodico`): clásica, tabloide negro, recorte sobre la mesa y portada con ejemplares detrás. Con el tope de 4 por video, ninguna se repite.
- **Foto del periódico con la cabeza entera**: `leer_caras` encuentra la cara y `recorte_con_cara` recorta a la medida de cada página; la foto donde no cabe la cabeza se descarta. Si no se pueden leer las caras, va el encuadre hacia arriba de siempre.
- **La cifra grande no va sobre planos llenos de texto** (`numeros.sin_pisar`, render y dashboard): fichas de capítulo, personaje, pregunta y cita, periódico, pizarrón, Año Gigante y Cine Negro.
- Caras de todas las fotos: `caras_todas.swift` (lo usa `encuadrar_fotos.py`; `caras.swift` es de `fichas_datos.py`, otro formato).
- **Rótulo con el nombre de otra persona**: solo sobre una foto buscada para ella, con página que la confirme y que no sea una foto del protagonista solo (`rotulos.sin_nombre_ajeno`, caras en `05-montaje/caras_rotulos.json`). Si no, el rótulo no se pone. Fechas, cifras y el protagonista no cambian.
- **Letreros escritos en el video ajeno** («¡Adiós al Puma!»): `letreros.py` lee el video de referencia (~45 s, una vez, `05-montaje/letreros.json`) y esos tramos no se cortan, ni en el relleno ni en los clips buscados. No cuentan el logo ni la franja de subtítulos si van en todo el video.
- El relleno ya no repite un tramo que usó un clip buscado (`tramos_protagonista._buscados`). Si se acaban los tramos, va una foto del protagonista.

## Marcos variados y rótulos que rotan (2026-12-31)
- **`marcos.py` manda en todos los marcos** (imágenes web, Flow, fotogramas y collages de YT). 27 familias (foquitos, marquesina, guirnalda, trenza, cuerda, cadena, neón, madera, dorado, puntadas, estampilla, papel rasgado, telón…) y 11 fondos. La claqueta cambia de sitio: arriba, abajo, izquierda, derecha o abierta. Sustituye a los 3 marcos con barra arriba de `marco_flow.py`.
- **Mismo marco con mismo fondo: máximo 2 por video, la segunda con otro color.** Hay un solo reparto por video (`marcos.para_video`), con turnos por uso, para que no se repitan entre ellos. Se mantienen los 5 televisores. Los foquitos parpadean.
- Una card ya enmarcada conserva su diseño; solo las nuevas o cambiadas toman uno libre. Para ver todos: `python3 marcos.py --hoja salida.png foto.jpg`.
- **Rótulos (`rotulos.py`)**: entran deslizándose (0,35 s), duran 4,5 s y se desvanecen (0,6 s). Rotan: abajo izquierda → abajo derecha → abajo centro → arriba centro (`LUGARES`). No se meten en un plano animado ni pisan al siguiente.
- **Saltos de voz**: `verificar_voz.revisar_tono(mp3)` los encuentra (unos 6 s). En el Puma: 13:13–13:17 (con [sadness]) y 22:58–23:14 (sin ninguna etiqueta). Es fallo del motor de voz, no otra voz. El paso 9 lo avisa y deja regrabar (abajo).

## Voz que cambia de tono: aviso y botón (paso 9, 2026-12-31)
- `voz_rara.py` compara el tono de cada párrafo con el normal del video (unos segundos por video, `_regrabar/revision.json`). Se salta tu opinión. **Solo avisa**: no detiene nada; en el resumen de la cola sale con ⚠.
- «🎙 Regrabar este párrafo»: manda SOLO ese texto a ai33, una vez, con la voz y velocidad del video y **sin etiqueta de emoción**. No reintenta. «✅ Usar el nuevo» lo pega; el audio de antes queda en `_backup/voz_antes_de_regrabar_*`.
- El párrafo nuevo se ajusta a la misma duración del viejo y el mp3 conserva su fecha: subtítulos, línea de tiempo y planos siguen valiendo. Si no cabe (más de 15 % más largo), avisa y no lo pega.
- Si el video ya estaba renderizado, hay que renderizarlo otra vez.
- Probado en una copia con la grabación simulada; falta la primera grabación real.

## La voz se graba en 2 partes (2026-12-31)
- `voz_opinion.en_dos` corta el guion por la mitad, entre párrafos y sin separar una pregunta de su respuesta. Se mandan 2 envíos a ai33, uno detrás de otro, con la misma voz y velocidad (`_partes_voz/velocidad.txt`), y se unen con la pausa normal y el mismo volumen. Con tu opinión en medio ya eran 2 partes y así sigue.
- Si falla la segunda, la primera queda guardada y no se vuelve a pagar. No se reintenta nada solo.
- Apenas llega el audio se revisa el tono (`voz_rara.agudos`): aviso en pantalla y notificación en la Mac con los minutos, y también si una parte suena distinta de la otra. **Solo avisa.** Con los tiempos listos aparece el párrafo exacto y su botón.
- No cambia: la prueba de 5 minutos (un envío) ni Dinastía (por bloques).

## Disparadores directos (`disparadores.py`, 2026-12-31)

Planos que salen por lo que DICE la frase; los detecta el código, no la IA. Se reparten antes de decidir el tipo de cada tramo, eligiendo los mejores de todo el video.

| Plano | Qué lo dispara | Máx. |
|---|---|---|
| Diario Antiguo (periódico) | se habla de una noticia: prensa, radio, TV, redes, «anunciaron», «titular»… El titular sale de las palabras de esa frase y tiene que contar algo que pasó | 4 |
| Mapa con zoom | se nombra una ciudad o un país (aspecto de mapa real: día, noche o arena) | 5, el mismo lugar 2 |
| Año Gigante | un monto de dinero o un año | 4 |
| Recorrido en Mapa / Mapa de Transporte | viaje con origen y destino en la misma frase | 1 y 1 |
| Comparación (barras) | dos cifras de lo mismo enfrentadas en la frase | 1 |
| Clase en Pizarrón | se cuentan cosas («dos verbos: …», «4 cosas»). Si hay ficha de lista de la IA, manda la lista | 2 |
| Ficha de personaje | se nombra al protagonista con su oficio, en los primeros minutos | 1 |
| Ficha de capítulo | cambio de etapa («hay que volver a…», «años después», «al final») | 3 |
| Ficha de collage | cantidad con lo que cuenta («28 años de silencio») | 2 |
| Plano Técnico / Topográfico / Collage de Archivo | casa con lugar o tamaño / llegar a la cima / infancia y comienzos | 1 cada uno |

Reglas: Flow manda siempre; dos directos nunca van seguidos; un plano con disparador no se deja quitar el sitio por una ficha de la IA; lo apagado en la página de animaciones no sale.
Colores de los planos (`variar._girar`): lo que caiga en verde o rosado pasa a azul, ladrillo o arena. Fondo de los planos con video: si el arco no es de riqueza, solo tomas con gente comprobada; si no hay, foto del protagonista.
Año Gigante: lo que manda es el número; no importa que tape la cara, y la imagen de atrás va siempre oscura y casi sin color. Debajo se escribe la cantidad completa («MIL $», «MILLONES DE DISCOS»): `agregar_planos.unidad`.
Recorrido en Mapa: mismo aspecto de mapa real que el mapa con zoom (día, noche, arena). Al cambiar una plantilla hay que cambiar también sus copias en `atlas_templates/variantes/<plantilla>/`.

## Revisión de planos ANTES del render (`revision_planos.py`, 31-12-2026)

Última etapa de armar («Revisar y corregir planos», `armar_todo.py`), a mano y en la cola. Ya no corre después del render.

1. Saca un fotograma de cada clip ya hecho (dos en los tramos de video) y sabe qué letrero irá encima.
2. Dos agentes buscan fallos, CLIP busca fotos repetidas y otro agente comprueba cada marca en grande. Solo cuenta lo confirmado.
3. Corrige en el acto: relleno → otra foto o tramo; letrero de otra persona → se quita; plano animado → otro estilo o la frase en grande; foto de internet → otra. Las imágenes de Flow no las cambia: avisa.
4. Vuelve a mirar solo lo cambiado, hasta 2 vueltas. Nunca frena. Copia del timeline y metadata de antes en `05-montaje/revision/<fecha>/antes_*`.

La misma foto a menos de 2 minutos se cambia; más lejos solo se anota.
De raíz: `fotos_reparto.py` da siempre la foto que menos ha salido (y acercada cuando vuelve); `rotulos_ia.py` dice de quién es cada dato (`de`) y `rotulos.py` quita los de otra persona sobre el protagonista; en `piezas.tsx` la foto cede sitio al título.
Página: `/revision` (también enlazada en `/cola`). Historial: `config/revisiones/`. «No es un fallo» enseña al revisor a no marcarlo otra vez.

## Corte por temas: reglas para asignar los planos (las dicta el usuario; EN DISEÑO, aún sin programar)
Corte en prueba: `timeline_temas.py` (tema → subtema → pedazo de 3 a 8 s, con detalle, búsqueda y validador). La app todavía usa el corte de antes. Van en orden de prioridad:

1. **Personas, lo primero** (2027-01-01). Si la voz habla de una persona (las hijas, la esposa, el hermano…), en ese pedazo sale ESA persona. De dónde se saca, en este orden:
   1. un clip de YouTube donde salga ella (analizando los clips);
   2. si no hay, una imagen web suya;
   3. si tampoco, cualquier clip de YouTube al azar.
   **Orden entre personas (2027-01-01): primero el PROTAGONISTA y después solo su gente CERCANA** (hijos, hermanos, esposas y exesposas). El abogado, el representante y otros conocidos
   de paso NO se buscan: no se van a encontrar y no importan para la historia; ese pedazo sigue con las demás reglas. Si alguien cercano no tiene foto comprobada, sale el protagonista sin rótulo.
   **SOLO cuando se dice el nombre (2027-01-01):** la foto de una persona sale únicamente si la voz dice su nombre, su apodo o su parentesco con el protagonista («José Luis Rodríguez», «El Puma»,
   «el hijo del Puma», «las hijas del cantante»). «El cantante», «el joven» o «él» NO cuentan: todo el video habla de él y su foto lo recargaría. Esos pedazos quedan para las demás reglas.
   Si se nombra al protagonista y a un cercano, va la foto donde salen los dos.
2. **Cosas y sitios que se pueden ver, después de las personas** (2027-01-01; las ciudades y países van en el punto 5). Si la voz habla de algo que se puede ver (una mansión, un carro, una cartera, un hospital…), en ese pedazo se muestra ESO.
   **Siempre relacionadas con el PROTAGONISTA (2027-01-01):** su casa, su carro, su yate, su reloj, el hospital donde estuvo, la cárcel donde estuvo preso. Si la cosa es de otro (el carro del abogado), NO va.
   Qué se identifica: casas (mansión, rancho, apartamento), transporte (carro, yate, avión), objetos de valor (cartera, reloj, joyas) y sitios donde le pasó algo (hospital, cárcel, iglesia, cementerio, hotel).
   Tiene que ser real en la historia, no una forma de hablar («suena a puerta cerrada»).
   **Nada de objetos genéricos (2027-01-01, corregido por el usuario):** solo cosas como las de sus ejemplos (mansión, carro, cartera, hospital). NO se ilustran micrófonos, cámaras, celulares, estudios de televisión,
   mesas, periódicos ni cajas de ADN porque la frase los mencione. Si el guion no nombra nada de ese tipo, este paso queda VACÍO y los pedazos siguen libres (así quedó en el Puma).
   Mismo orden: clip de YouTube donde se vea → imagen web → imagen de Flow (punto 3) → si no aparece nada, cualquier clip de YouTube al azar (no pasa nada).
3. **Flow, solo si no se encontró ni en clips ni en la web** (2027-01-01).
   - NO: imágenes genéricas (un documento…) ni al protagonista: nunca se va a parecer. Tampoco a otra persona real (misma razón).
   - SÍ: una escena concreta de lo que cuenta la voz, aunque lleve una persona cualquiera («un niño jugando al fútbol»), sin cara en primer plano (CLAUDE.md).
   - **Doble validación:** (a) no se encontró ni en clips ni en la web Y (b) esa escena está entre los disparadores de Flow confirmados de ese arco (`reglas_triggers.py`).
     Si falta una de las dos, NO se genera el prompt: clip de YouTube al azar. Ejemplo: no hay foto de la mansión, pero «mansión» no es disparador del arco → no hay prompt.
4. **Clip de YouTube: normal o en collage** (2027-01-01). Se mantiene la mezcla del usuario (80 % collage / 20 % normal), pero se elige por el clip, no al azar:
   - Normal (pantalla completa): muestra justo lo que dice la voz, se mueve de verdad, se ve nítido y limpio, o es un momento fuerte.
   - Collage: relleno al azar, foto con zoom, borroso, vertical, con letreros, o frase de paso.
   - Nunca dos normales seguidos. Si hay más buenos que el 20 %, van normales los que mejor cuadran con la voz. Un clip repetido sale en otra forma.
5. **Lugares geográficos, después de personas y cosas** (2027-01-01). Dos casos, según lo que cuente la voz:
   - **Un lugar solo** (ciudad, país o región): **Mapa con zoom**, y solo ese. Ejemplo: el video abre con «Bogotá, Colombia».
   - **Un cambio de lugar** (viaje, mudanza, gira): un plano de **recorrido**: Recorrido en Mapa, Mapa de Transporte, Recorrido continuo (3 ciudades o más) o ficha de recorrido.
     Ejemplo: «vivió en Venezuela y se mudó para España». Nunca un recorrido para un lugar solo.
   Un hospital o una mansión no son lugar geográfico: punto 2.
6. **Montos y años, después de los lugares** (2027-01-01). Si la voz dice una cantidad de dinero o un año, sale **Año Gigante** con esa cifra.
   - **Si la frase habla del PROTAGONISTA y trae un año o un monto, gana el año o el monto** (confirmado por el usuario). Detrás va una foto del protagonista, oscura y apagada, para que resalte la cifra.
   - Con otra persona (hijas, esposa, hermano…) sigue mandando el punto 1: sale la persona.
   - Supuesto, avisado al usuario: con un lugar pasa igual, el mapa le gana al protagonista.
7. **Noticias, después de montos y años** (2027-01-01). Si la voz cuenta algo que se publicó o salió en un medio, o cualquier hecho que pueda ser una noticia (una muerte, una demanda, una boda, un anuncio…), sale el plano animado **Diario Antiguo**.
   **Una respuesta o la versión de alguien NO es noticia (2027-01-01):** «no hablo de eso» o «habló de un infarto, según su propia versión» no van en periódico. Tampoco un titular que adelante lo que se revela después.
   - Solo hechos que cuenta el guion, con el nombre de la persona y el titular de ese hecho; nunca una noticia inventada.

**Sin límites por video** (pedido del usuario, 2027-01-01): mapas, recorridos, Año Gigante y Diario Antiguo salen todas las veces que la voz lo pida, sin tope ni segundos de separación. A cambio, cada vez cambia el estilo (diseño, color, fondo y animación).
Se mantiene lo acordado en el plan: no se repite el mismo plano dentro de un mismo subtema. Al programarlo, quitar `TOPE` y `SEP_IGUAL` (`disparadores.py`) solo para el corte por temas.
8. **Plano Técnico** (2027-01-01, confirmado). Casa, mansión o finca con su lugar o su tamaño: primero se muestra la mansión (punto 2). El Plano Técnico sale si no se encuentra foto ni clip, o para variar cuando ya se mostró la mansión; eso lo decide la app.
9. **Los demás planos, después de las noticias** (el usuario dijo que sí a aplicarlo), en este orden: ficha de personaje (presenta al protagonista) · ficha de capítulo (cambia de etapa) · ficha de collage (cantidad con lo que cuenta) · Collage de Archivo (infancia, comienzos, recuerdos) · Mapa Topográfico (llegó a la cima).
10. **Gráfico Editorial, con prioridad** (2027-01-01). Todo lo que se pueda dibujar con una línea que sube o baja va con este plano, antes que Año Gigante: «pasó de un contrato de 100 a un millón», ventas, fortuna, deudas, fama que sube o se cae.
   - Le gana a montos y años (punto 6) y a noticias (punto 7); personas que no son el protagonista, cosas y lugares siguen antes.
   - Comparación (barras) queda para dos cifras de cosas o personas distintas («él ganaba 100 y ella un millón»).
   - POR HACER en la plantilla (`editorial_09.tsx`): hoy la curva es fija, siempre sube igual y no escribe las cifras. Tiene que empezar y terminar en las cifras que dice la voz, y poder bajar.
11. **Todo lo que se pueda enumerar: Cuaderno con Birome** (2027-01-01), justo después de las noticias y antes de los planos del punto 9. La Clase en Pizarrón ya no es para enumerar: punto 13.
12. **Pared de Post-its** (2027-01-01), justo después del Cuaderno con Birome. El usuario no dijo para qué frases; se usa como hoy (`momentos_planos.py`): cuando la voz repite una frase textual que alguien dijo. POR CONFIRMAR.
   **Corregido (2027-01-01):** lleva IMÁGENES (hasta 5 fotos), no papelitos de texto. Va cuando la voz junta varias cosas o personas de la historia en una frase, o hace un repaso de ellas, y se llena con fotos del PERSONAJE. Las frases textuales ya no van aquí: pasan a los planos de texto (Tipografía Cinética y Campo de Flujo: usuario, 2027-01-01). Campo de Flujo solo muestra UNA palabra de hasta 12 letras; la frase entera va en Tipografía Cinética.
13. **Clase en Pizarrón: todo lo que se pueda poner a manera de explicación** (2027-01-01), después de la Pared de Post-its. La voz explica qué es algo, qué significa, cómo funciona o por qué pasa.
   **Criterio (2027-01-01):** la frase enseña algo que vale para cualquiera, no solo para esta historia: qué es algo, qué significa una palabra, cómo funciona o por qué. No cuentan los hechos, las citas, las preguntas ni las opiniones. Si la explicación queda partida en dos pedazos o repite una cercana, no va.

Prueba de estas reglas (sin programar en la app): `python3 timeline_planos.py <corte.json> <salida.json>`. Personas y cosas: dentro de un subtema, si ya se mostraron y hay otro plano posible, va ese otro; si no, salen otra vez con otra imagen.

14. **Misterio, golpe fuerte y pregunta, al final** (2027-01-01, confirmado): solo donde encajen, en lo que quedaba en clip, y **cada plano libre sale al menos una vez** si hay dónde.
    - Golpe fuerte: Página de Manga, Arcade Vectorial, Cartel de Neón · Misterio: Cine Negro, Cámara Térmica, Teatro de Sombras · Pregunta: Brillo Tech, Synthwave.
    - **Mínimo una vez (usuario, 2027-01-01):** Origami, Tinta Sumi-e, Cámara Térmica, Cartel de Neón, Synthwave y Arcade Vectorial; el que no encontró sitio sale una vez después del minuto 10. Tinta Sumi-e lleva foto y nombre del protagonista: solo en frases sobre él, nunca junto a una muerte.
    - Reflexión (la agregué yo para los tres planos sin uso): Acuarela, Origami, Arte de Hilos.
    - Para variar los demás: mostrar texto → Tipografía Cinética, Campo de Flujo · cifra → Año Gigante, Terminal de Fósforo, Carta Estelar, Etiqueta de Color (solo precios) · enumerar → Birome, Afiche Bauhaus · explicar → Pizarrón, Ciencia Vectorial.
    - Estos de ambiente nunca van pegados a otro plano animado: siempre un clip o una imagen a cada lado.

15. **Relleno** (2027-01-01; `timeline_relleno.py`, función `asignar()`, vale para cualquier personaje; aún sin conectar a la app): lo que queda libre lleva clips de YouTube, collages, fotos web y fotogramas. Solo asigna.
    - La IA empareja la descripción de cada frase con la de cada clip o foto; el código reparte en varias pasadas y lo que quedó mal se vuelve a preguntar solo con lo que le sirve.
    - `confunde()`: nada de gente contenta, besos ni fiesta en una muerte; el protagonista joven no sale cuando se habla de otro joven; su pareja no sale donde se habla de otra mujer; la foto de una ciudad solo si se nombra la ciudad o se da la noticia de la muerte.
    - Cantando solo si la frase habla de su carrera, el público o la música (baja mucho en la elección, no está prohibido).
    - Un clip hasta 3 veces y una foto hasta 2, siempre en otra forma y a 5 minutos o más. Nunca dos normales ni dos fotos seguidas.
    - Por cada video se pasa `otros` (nombres del reparto), `mujer` y `aspecto` del protagonista. Falta probarlo con otro personaje.
