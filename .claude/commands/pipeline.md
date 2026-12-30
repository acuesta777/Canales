---
name: pipeline
description: Produce un video completo para canal de lujo o fútbol. Pasos: guion → TTS → SRT → timeline → Flow/harvester → dashboard → render → subida. Invocar con /pipeline.
---

# Pipeline de Producción — Canales YouTube

---

## 🚀 ARRANCAR NUEVO VIDEO DESDE CELULAR

**Trigger:** cuando el usuario dé un nombre de personaje sin pegar URL (ej: "Carlos Slim", "Bad Bunny", "Shakira").

### Paso A — Buscar el personaje en los dos canales de referencia

Buscar ese nombre en estos dos canales usando el browser:

- `https://www.youtube.com/@LosHechosOcultos/videos`
- `https://www.youtube.com/@RiquezayFama/videos`

Para cada canal: buscar si existe un video sobre ese personaje (título que contenga el nombre). Obtener la URL del video y su thumbnail.

### Paso B — Mostrar miniaturas al usuario

Mostrar un widget con los resultados encontrados:
- Si se encontró en uno o ambos canales: mostrar miniatura + título + canal
- Si no se encontró en ninguno: decirlo y pedir URL directamente

Usar `mcp__visualize__show_widget` con las miniaturas encontradas.

### Paso C — Esperar que el usuario confirme cuál usar como referencia

El usuario dice "ese" / "el de RiquezayFama" / "el otro" o da un número.

### Paso D — Arrancar el pipeline con ese video como referencia

- Usar la URL del video elegido
- Continuar con el flujo normal desde **PASO 1** usando esa URL

---

## LO PRIMERO QUE DEBES HACER
Antes de cualquier otra cosa, leer estos archivos en este orden:
1. `/Users/anyelocuesta/Downloads/Canales/riqueza.md` — manual editorial obligatorio para el guion
2. Si el usuario pegó una URL, **abrirla y leerla** antes de buscar o escribir (evita confundir personas con mismo nombre)
3. Si es canal de fútbol, también leer: `/Users/anyelocuesta/Downloads/Canales/futbol/futbol.md` (prevalece sobre riqueza.md en conflictos)

No escribas ni una sola línea del guion sin haber leído esos archivos primero.

---

## Directorio base
`/Users/anyelocuesta/Downloads/Canales/`

## Claves API
- Muapi: `~/.muapi_key`
- Pexels: `~/.pexels_key`
- Pixabay: `~/.pixabay_key`
- Brave: `~/.brave_key`
- Google CSE key: `~/.google_cse_key` (opcional — 100 búsquedas gratis/día)
- Google CSE cx: `~/.google_cse_cx` (opcional)
- Wikimedia Commons: sin key — siempre disponible gratis
- YouTube OAuth: `_jsonytapi/tokens/<Canal>.pickle`
- YouTube credentials: `_jsonytapi/<Canal>.json`

## Canales configurados
Antes de subir, SIEMPRE listar los canales disponibles y preguntar al usuario cuál usar:
```bash
ls _jsonytapi/*.json | grep -v token | grep -v pickle
```
Mostrar la lista numerada y pedir que elija. **NUNCA asumir canal por defecto.**

## Estructura de carpetas
```
Canales/
├── riqueza.md                        # Manual editorial — LEER SIEMPRE PRIMERO
├── riqueza/<personaje>/              # Canal de lujo
│   ├── <personaje>.txt               # Guion
│   ├── <personaje>.mp3               # Audio TTS
│   ├── <personaje>.srt               # Subtítulos
│   ├── <personaje>_prompts.csv       # Prompts de imagen
│   ├── <personaje>_final.mp4         # Video final
│   ├── clips/                        # Clips YouTube descargados
│   ├── 03-imagenes/                  # Clips de footage (harvester_timeline)
│   ├── 05-montaje/timeline.json      # Timeline de inserts 0-5 min
│   ├── miniatura_1.jpg               # Miniaturas generadas
│   ├── miniatura_2.jpg
│   ├── miniatura_3.jpg
│   ├── upload_pack.json              # Pack de subida YouTube
│   ├── upload_info.json              # ID y fecha subida
│   └── metadata.json                 # Estado del pipeline (leído por dashboard)
├── futbol/<personaje>/               # Canal de fútbol (misma estructura)
├── referencias/<personaje>.jpg       # Foto de referencia para miniatura
├── jsonytapi/<Canal>.json            # Credenciales OAuth YouTube
├── jsonytapi/tokens/<Canal>.pickle   # Token guardado — NUNCA borrar
├── logs/                             # Logs de todos los procesos
├── config/riqueza.json               # Config harvester: source_order, clip_secs, etc.
├── config/futbol.json
└── dashboard.py                      # Panel web → http://localhost:5001
```

---

## PASO 1 — Clips de referencia

### URL única (caso estándar)
```bash
bash run_timeout.sh 900 clips python3 clips.py "<youtube_url>" <nicho>/<personaje>/
```
- SIEMPRE usar `/opt/homebrew/bin/yt-dlp`
- Descarga y corta en clips 5s en `<nicho>/<personaje>/clips/`
- Log: `logs/clips_<personaje>.log`

### URLs múltiples (aplica a TODOS los arcos cuando el usuario pega más de una URL)

Cuando el usuario proporciona varias URLs, el rol de cada una es:

| URL | Rol |
|-----|-----|
| **URL 1 (primera)** | Fuente del transcript + guion. También descargar clips. |
| **URLs 2…N (adicionales)** | Solo clips — no leer transcript. |

Lanzar clips.py para CADA URL en background en paralelo, todas a la misma carpeta `clips/`:
```bash
bash run_timeout.sh 900 clips python3 clips.py "<url_1>" <nicho>/<personaje>/ > logs/clips_<personaje>_u1.log 2>&1 &
bash run_timeout.sh 900 clips python3 clips.py "<url_2>" <nicho>/<personaje>/ > logs/clips_<personaje>_u2.log 2>&1 &
bash run_timeout.sh 900 clips python3 clips.py "<url_3>" <nicho>/<personaje>/ > logs/clips_<personaje>_u3.log 2>&1 &
```
clips.py incluye el ID del video en el nombre de cada clip — sin colisiones entre URLs.

Cuando TODOS los procesos terminen, shuffle final que mezcla clips de todas las fuentes:
```bash
python3 -c "
import pathlib, random
clips_dir = pathlib.Path('<nicho>/<personaje>/clips/')
clips = sorted(clips_dir.glob('*.mp4'))
random.shuffle(clips)
for i, c in enumerate(clips):
    c.rename(clips_dir / f'clip_{i:06d}.mp4')
print(f'Shuffle final: {len(clips)} clips de todas las URLs mezclados')
"
```
Resultado: carpeta `clips/` con clips de TODAS las URLs en orden completamente aleatorio → mezcla de fuentes, rompe patrón de Content ID.

### ⚠️ ANTI-CONTENT ID — SHUFFLE EN EL CORTE
clips.py hace shuffle inmediato dentro de `cut_clips()` justo después de ffmpeg:
- ffmpeg genera `__seg_%06d.mp4` (patrón temporal, un guion)
- Shuffle Fisher-Yates + derangement → renombra a `__seg__%06d.mp4` (doble guion, orden aleatorio)
- trim y rename posteriores trabajan sobre los ya shuffleados
- Al final, segundo shuffle en `shuffle_clips()` → doble mezcla total

**Aunque el proceso muera por timeout después del corte, los clips ya están en orden aleatorio.**

Al crear `metadata.json` manualmente:
- `deleted_yt_clips` y `rejected_yt_clips` → SIEMPRE `{}` (dict), NUNCA `[]` (lista)
- `clips_order` → OMITIR para que el dashboard haga shuffle; si se pone con `sorted()` queda secuencial → Content ID strike

## PASO 2 — Guion

### ⛔ REGLA DURA — SELECCIÓN DE ARCO NARRATIVO ANTES DE ESCRIBIR UNA SOLA LÍNEA

**NUNCA empezar el guion sin que el usuario haya elegido el arco narrativo.**

Antes de escribir el guion, desplegar SIEMPRE esta lista numerada y esperar que el usuario responda con el número:

```
¿Qué arco narrativo usamos para <personaje>?

1. Arco Riqueza — pobreza → ascenso → cima (11 bloques, 24,500–25,500 chars)
2. Arco "Ficción + artistas" — 9 bloques (arcos/arco_2.md)
3. Arco "Porque Vive Así" — por qué un famoso eligió esta vida (9 bloques, 24,500–25,500 chars)
4. Arco "Detrás de Cámaras" — secretos del elenco de una producción icónica (series/, 20,000–22,000 chars)
5. Arco Tragedia — crisis médica (ACV / hospitalización de emergencia) — testigo central, 9 bloques (24,500–25,500 chars)
6. Arco Traición — drama doméstico conyugal, ficción genérica, 13 bloques (24,500–25,500 chars)
7. Arco Legado — épica biográfica de ícono cultural: origen doloroso → ascenso heroico → caídas + traición económica → redención → crepúsculo digno (7 fases, 24,500–25,500 chars)
8. Arco Última Hora — investigación serial episódica: allanamiento / arresto / dinero oculto / funeral / drama judicial — 9 bloques, hook in medias res, tono documental + telenovela (30,000–40,000 chars)
9. Arco Dinastía — video multi-personaje sobre una familia, dúo o grupo donde CADA miembro lleva sus propios clips (hook unificador + N bloques individuales, 25,000–33,000 chars)

Escribe el número y avanzo:
```

- **Arco 1** → leer `riqueza.md` y seguir su estructura
- **Arco 2** → leer `riqueza/arco_narrativo_2.md` y seguir su estructura
- **Arco 3** → leer `riqueza/arco_narrativo_pva.md` y seguir su estructura
- **Arco 4** → leer `series/arco_narrativo_3.md` y seguir su estructura — carpeta `series/<produccion>/`, script `generar_timeline_arco3.py`
- **Arco 5** → leer memory `project_arco_tragedia.md` y seguir su estructura — script `generar_timeline_tragedia.py`, triggers SOLO crisis médica (hospital, ambulancia, UCI, rehabilitación), NUNCA riqueza/lujo
- **Arco 6** → leer memory `project_arco_traicion.md` y seguir su estructura — script `generar_timeline_traicion.py`, triggers domésticos (home_exterior, living_room, bedroom, kitchen, car_interior, etc.), ⛔ NUNCA triggers médicos, ⛔ NUNCA rostros
- **Arco 7** → leer memory `project_arco_legado.md` y seguir su estructura — script `generar_timeline_legado.py`, carpeta `riqueza/<personaje>/`, ⛔ NO correr validar_arco.py, ⛔ NO usar título «Así es/fue la lujosa vida»
- **Arco 8** → seguir la estructura de 9 bloques descrita en la sección **"Arco 8 — Última Hora"** más abajo — script `generar_timeline_ultimahora.py`, carpeta `riqueza/<personaje>/` o `noticias/<personaje>/`, ⛔ NO correr validar_arco.py, ⛔ NO usar título «Así es/fue la lujosa vida»
- **Arco 9** → seguir la sección **"Arco 9 — Dinastía"** más abajo — PASO 1 especial (clips por miembro), guion en archivos separados, script `generar_timeline_dinastia.py`, carpeta `riqueza/<tema>/` (ej: `riqueza/hijos_vicente_fernandez/`), ⛔ NO correr validar_arco.py, ⛔ NO usar título «Así es/fue la lujosa vida»

**Solo cuando el usuario responda con un número → leer el archivo del arco elegido y continuar.**
No proponer arco por defecto ni continuar sin respuesta.

---

### Reglas según el arco elegido

**Si el usuario eligió Arco 1 o Arco 2:**
- Seguir al pie de la letra `riqueza.md` (ya leído)
- Riqueza/Farándula: 24,500–25,500 chars — medir con `wc -m` antes de continuar
- Fútbol: ~16,000 chars
- Título fijo: `"Así fue/es la lujosa vida de X — [tríada extraída del guion]"` máx 100 chars
- Buscar en internet datos reales del personaje antes de escribir
- Guardar en `<nicho>/<personaje>/<personaje>.txt`

**Si el usuario eligió Arco 3 ("Porque Vive Así"):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — usar formato PVA del archivo del arco
- ⛔ NO correr `validador_guion.py` en el PASO 3 — saltarlo completamente
- Longitud: 24,500–25,500 chars — medir con `wc -m`
- Seguir EXACTAMENTE los 9 bloques de `riqueza/arco_narrativo_pva.md` (ya leído)
- Anotar subtipo en línea 1: `[SUBTIPO PVA: A/B/C/D/E]`
- Buscar en internet datos reales del personaje antes de escribir
- Guardar en `<nicho>/<personaje>/<personaje>.txt`

### ⛔ CONFIRMACIÓN OBLIGATORIA ANTES DE ESCRIBIR — ARCO 3

**ANTES de abrir el archivo del guion**, investigar al personaje y mostrar esta ficha de una sola vez. Esperar "sí" antes de escribir una sola palabra del guion:

```
📋 FICHA PVA — <Personaje>

Subtipo: <A/B/C/D/E> — <nombre del subtipo>
Contraste central: <una sola frase — qué tenía vs cómo vive hoy>
Eje del guion: <qué responde el video — la pregunta "¿por qué vive así?">
Dato gancho (B1): <el hecho concreto más sorprendente para abrir>

¿Arranco con este ángulo?
```

Ejemplo real:
```
📋 FICHA PVA — Catherine Siachoque

Subtipo: E — Vida inesperada
Contraste central: tuvo todo en Telemundo durante 20 años, podría tener un emporio, y en cambio vive en Miami sin hijos, casi invisible, con el mismo hombre desde hace 28 años
Eje del guion: ¿por qué alguien con esa fama eligió desaparecer y vivir así?
Dato gancho (B1): Miami, una actriz que llenó pantallas en 60 países, hoy sin Instagram activo, sin marca, sin hijos, sin el lujo que el público esperaría

¿Arranco con este ángulo?
```

**Solo cuando el usuario diga "sí" o "adelante" → empezar a escribir.**

**Si el usuario eligió Arco 4 ("Detrás de Cámaras"):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — usar formato del arco (ver `series/arco_narrativo_3.md`)
- ⛔ NO correr `validador_guion.py` — saltarlo completamente
- Longitud: 20,000–22,000 chars — medir con `wc -m`
- Seguir EXACTAMENTE la estructura de `series/arco_narrativo_3.md` (ya leído)
- Carpeta: `series/<produccion>/` (NO en riqueza/)
- Script de timeline: `generar_timeline_arco3.py series/<produccion>/`
- Buscar en internet datos reales de la producción antes de escribir
- Guardar en `series/<produccion>/<produccion>.txt`

**Si el usuario eligió Arco 5 (Tragedia — Crisis Médica):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — Arco 5 tiene formato propio
- ⛔ NO correr `validador_guion.py` — saltarlo completamente
- ⛔ NO usar `generar_timeline_riqueza.py` — usar SIEMPRE `generar_timeline_tragedia.py`
- Longitud: 24,500–25,500 chars — medir con `wc -m`
- Leer memory `project_arco_tragedia.md` ANTES de escribir una línea
- Elegir UN testigo central (familiar/pareja) antes de comenzar — lleva toda la narrativa
- 9 bloques obligatorios: B1 Hook → B2 Mañana normal → B3 Síntomas → B4 Dos pistas paralelas → B5 Sala de espera + comunicado público → B6 Primer movimiento → B7 Rehabilitación → B8 Pronóstico honesto → B9 Alta + promesa cumplida
- Script de timeline: `generar_timeline_tragedia.py <nicho>/<personaje>/`
- Triggers SOLO: hospital, ambulance, icu, waiting_room, medical_equipment, past_scene, rehabilitation, exit_hospital — NUNCA mansiones, Ferrari, lujo
- Correr `validar_arco.py` ANTES del TTS
- Buscar en internet la crisis médica real del personaje antes de escribir
- Guardar en `<nicho>/<personaje>/<personaje>.txt`

**Si el usuario eligió Arco 6 (Traición — Drama Doméstico):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — el Arco 6 tiene su propio formato de título
- ⛔ NO correr `validador_guion.py` — saltarlo completamente
- ⛔ NO usar `generar_timeline_riqueza.py` ni `generar_timeline_tragedia.py` — usar SIEMPRE `generar_timeline_traicion.py`
- ⛔ NUNCA triggers médicos (hospital, ambulance, ICU) — pertenecen al Arco 5
- ⛔ NUNCA primer plano de rostros en las fotos IA — figuras a lo lejos, siluetas o de espaldas SÍ están permitidas
- ⛔ NUNCA framing de "breaking news" — Arco 6 SIEMPRE en pasado ("aquella mañana", "fue entonces cuando")
- El personaje PUEDE ser real — buscar datos reales antes de escribir
- Si falleció → narrar en pasado con respeto adicional (igual que Framing B del Arco 5)
- Longitud: 24,500–25,500 chars — `wc -m` (13 bloques × ~1,885 chars)
- Leer memory `project_arco_traicion.md` ANTES de escribir una línea

**⛔ OBLIGATORIO ANTES DE ESCRIBIR EL GUION — confirmar con el usuario:**

Presentar SIEMPRE esta confirmación y esperar respuesta antes de escribir una sola línea:

```
Arco 6 detectado. Antes de empezar necesito confirmar dos cosas:

1. VARIANTE:
   A — Protagonista masculino traicionado (título descriptivo)
   B — Protagonista femenina traicionada (título = frase que ella dijo)
   ¿Cuál usamos?

2. TÍTULO — propongo estas opciones según la variante elegida:
   [listar 3 opciones concretas basadas en los datos del personaje]
   ¿Cuál te gusta o quieres ajustar?
```

Solo cuando el usuario confirme variante Y título → empezar el guion.

**Variante A — Protagonista masculino traicionado:**
- Voz narrativa centrada en él
- Antagonista: mujer joven ~28 años, empleada/asistente/chófer
- Título: descriptivo — *"Lo que [nombre] nunca imaginó encontrar en su propia casa"*

**Variante B — Protagonista femenina traicionada:**
- Voz narrativa más introspectiva — centrada en la experiencia emocional de ella
- Antagonista: puede ser hombre O mujer — NO asumir; verificar los datos reales del caso
- Título: **frase dicha por ella entre comillas + contexto**
  - Formato: `"[frase impactante]", [nombre] [verbo] [contexto breve]`
  - Ej: *"¡Ya no lo soporto!", confesó Catherine Fulop, revelando una impactante verdad sobre su marido*
  - Ej: *¡Es hora de decir la verdad! [Nombre] admite que vivir con él fue una pesadilla*
- B12: incluir escena con amiga confidente — "¿Qué necesitas ahora?" / "Necesito recordar quién soy"
- B13 cierre: frase viral de reconstrucción — *"El amor no debe doler más de lo que sana"*

**13 bloques:** B1 Hook → B2 El matrimonio → B3 El tercero → B4 Vida normal → B5 Primera señal → B6 Pistas (3–4) → B7 Confirmación → B8 Evidencia → B9 Confrontación → B10 Cronología completa → B11 Perspectiva del traidor → B12 Separación → B13 Resolución digna
- Script: `generar_timeline_traicion.py <nicho>/<personaje>/`
- Guardar en `<nicho>/<personaje>/<personaje>.txt`

**Si el usuario eligió Arco 7 (Legado — Épica Biográfica):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — Arco 7 tiene su propio formato
- ⛔ NO correr `validador_guion.py` ni `validar_arco.py` — saltarlos completamente
- ⛔ NO usar `generar_timeline_riqueza.py` — usar SIEMPRE `generar_timeline_legado.py`
- ⛔ NO abrir con el pasado glorioso — el hook SIEMPRE abre en la crisis del PRESENTE
- Longitud: 24,500–25,500 chars — `wc -m` (7 fases; F4 y F7 las más largas ~4,500 chars)
- Leer memory `project_arco_legado.md` ANTES de escribir una línea
- Buscar en internet antes de escribir: edad actual, tragedias personales verificadas, fracasos y redempciones, estado económico/de salud actual
- Verificar si el personaje está vivo o falleció (ajusta tono pero no estructura)
- 7 fases obligatorias:
  - F1 Hook: presente + edad + situación límite + dato concreto + secreto prometido + pregunta retórica + mini-CTA
  - F2 Origen: fecha + lugar adverso + defecto físico/social + trauma + primer milagro + apuesta suicida
  - F3 Ascenso: noches en la calle → primer gran papel → sufrimiento físico en rodaje → datos numéricos del éxito
  - F4 Caída: traición económica (cifra exacta) + 2 pérdidas de seres queridos (descripción física) + fracaso humillante + papel rechazado
  - F5 Redención: alguien inesperado creyó + dolor personal = arte + validación formal
  - F6 Hoy: cuerpo como mapa de sacrificio + gestos de despedida + cierra loop del hook
  - F7 Cierre + CTA triple: tesis filosófica + comunidad + suscripción + preguntas comentarios + palabra clave (2 palabras emocionales) + like
- Script de timeline: `generar_timeline_legado.py riqueza/<personaje>/`
- Triggers del timeline: poverty, place, cinema, concert, hospital, illness, press, document, money, interior, accident, romance, funeral
- Carpeta: `riqueza/<personaje>/` (misma estructura que Arco 1)
- Guardar en `riqueza/<personaje>/<personaje>.txt`
- Título formato: «A sus [X] años, [Nombre] [acción presente límite]: [lo que nadie imaginaba]» — CAPS en VERDAD/REAL/NUNCA/NADIE/SECRETO/SILENCIO

---

**Si el usuario eligió Arco 8 (Última Hora — Investigación Serial):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — Arco 8 tiene su propio formato de título
- ⛔ NO correr `validar_arco.py` ni `validador_guion.py` — saltarlos completamente
- ⛔ NO usar `generar_timeline_riqueza.py` — usar SIEMPRE `generar_timeline_ultimahora.py`
- ⛔ NUNCA triggers de lujo (mansión, Ferrari, lujo, joyas) — pertenecen al Arco 1
- ⛔ NUNCA triggers médicos (hospital, ambulance, ICU) del Arco 5 en este arco
- Longitud: 30,000–40,000 chars — `wc -m` (9 bloques × ~3,500–4,500 chars promedio)
- Buscar en internet antes de escribir: datos del caso, fechas, montos, nombres involucrados
- Carpeta: ver reglas de versioning más abajo
- Guardar en `<nicho>/<personaje_vN>/<personaje_vN>.txt`
- Script de timeline: `generar_timeline_ultimahora.py <nicho>/<personaje_vN>/`

### ⛔ REGLA DURA ARCO 8 — MULTI-VIDEO DEL MISMO TEMA (versioning)

El Arco 8 está diseñado para producir N videos del mismo caso. Cada sesión que llega con la misma URL produce un video distinto pero no tan diferente — lo suficiente para que YouTube no lo detecte como copia, no tanto que traicione la noticia.

#### Paso 0 — Detectar si ya existe carpeta del personaje

**AL IDENTIFICAR EL PERSONAJE**, antes de cualquier otra acción:

```bash
ls -d <nicho>/<personaje>*/ 2>/dev/null
```

- Si NO existe ninguna carpeta → crear `<nicho>/<personaje>/` (V1, carpeta base sin sufijo)
- Si existe `<nicho>/<personaje>/` pero NO `<nicho>/<personaje>_v2/` → esta sesión produce la **V2** → carpeta `<nicho>/<personaje>_v2/`
- Si existe hasta `_v2` → esta sesión produce la **V3** → carpeta `<nicho>/<personaje>_v3/`
- Y así sucesivamente: detectar el mayor N existente → crear `_v{N+1}`

**Comunicar siempre al usuario qué versión es:**
```
📋 Versión detectada: V2
   Carpeta base encontrada: riqueza/messi/
   Esta sesión produce:    riqueza/messi_v2/
```

Nunca preguntar — calcular automáticamente y continuar.

#### Reglas de diferenciación entre versiones (guion)

Los hechos del caso son los mismos. Lo que cambia es **el ángulo de entrada y el recorrido narrativo**:

| Bloque | V1 | V2 | V3 |
|--------|----|----|-----|
| **B1 Hook** | La escena más dramática del operativo (puerta, arresto) | La perspectiva de alguien afectado (viuda, testigo, familiar) | El momento en que "todo cambió" — la pieza que destapó el caso |
| **B4 Contexto** | ¿Quién es el acusado? Su ascenso, su fama | ¿Cómo funcionaba la red? El mecanismo interno | ¿Quiénes son los cómplices? Los nombres secundarios |
| **B5 Taxonomía** | Tipos de cómplices / piezas del expediente | Cómo opera el silencio / la fuga en casos de alto perfil | El perfil psicológico del acusado / patrón de comportamiento |
| **B6 Evento central** | El cateo / el operativo / la detención | El careo / la confesión / el momento en que se rompió la lealtad | La cronología completa de la fuga / el dinero / los movimientos |
| **B7 Revelación** | Lo que encontraron (objetos, dinero, evidencia) | Lo que dijo alguien (testimonio, frase clave, traición) | Lo que muestra el expediente (cifras, fechas, nombre en código) |
| **B9 Teaser** | "El próximo video revela los nombres en la libreta" | "El próximo video entra a la confesión completa" | "El próximo video reconstruye cómo salió el dinero del país" |

**Reglas adicionales de diferenciación:**
- La pregunta de comunidad del B9 debe ser DISTINTA en cada versión
- El título NUNCA puede empezar igual que una versión anterior del mismo caso
- El CTA del B3 puede variar el gancho ("esta investigación", "esta serie", "este expediente")
- Puedes usar los mismos datos/cifras pero en contexto distinto — el número $3,000 millones puede aparecer en B2 de V1 y en B6 de V2

**⛔ AUDIO FINGERPRINT — el ángulo diferente protege sin sacrificar viralidad:**
YouTube detecta copia por dos vías: Content ID del video (cubierto con clips/imágenes distintos) Y fingerprint del audio TTS. Si el guion es 95% idéntico, el audio también lo es.
La solución NO es cambiar palabras al azar — eso arruina el guion. La solución es el ángulo distinto por versión (tabla arriba): el mismo caso contado desde otra perspectiva produce frases naturalmente diferentes porque el contexto emocional cambia. V1 describe la puerta rompiéndose. V2 describe a la esposa viendo las noticias. V3 describe al informante que hizo la llamada. Mismos datos, misma carga viral, audio 100% distinto.

#### Reglas de clips para Arco 8

Ver **PASO 1 — URLs múltiples** al inicio del pipeline — aplica igual que en todos los arcos.

**Para versiones V2, V3, etc.** del mismo caso: cada versión descarga sus propias URLs a su propia carpeta `<personaje_vN>/clips/` — nunca compartir clips entre versiones (mismo clip en el mismo segundo = Content ID exacto).

#### Reglas de diferenciación entre versiones (timeline / imágenes Flow)

Flow genera imágenes distintas aunque el prompt sea idéntico — no hay riesgo de duplicado visual entre versiones.

Lo que sí puede variar entre versiones para reforzar diferenciación:
- En V2+, el primer segmento del timeline (t=0) debe usar un trigger DIFERENTE al de V1 (si V1 abrió con `raid`, V2 puede abrir con `mourning` o `place`)
- El order de triggers a lo largo del video puede diferir porque el guion tiene un B1 distinto

No es necesario modificar el script — el guion diferente produce automáticamente un timeline diferente.

**ESTRUCTURA DEL HOOK — ARCO 8 (5 movimientos obligatorios dentro de B1+B2):**

El B1 y B2 juntos forman el hook completo. Deben recorrer estos 5 movimientos en orden:

**M1 — Umbral periodístico** (~600 chars): Entrar por la escena del evento antes de nombrar al protagonista. La puerta del juzgado, el aeropuerto a las 3am, la madrugada del allanamiento. `lugar/momento → tensión → nombre`.
> "A las cuatro y veinte de la mañana del [fecha], en [ciudad], cuarenta agentes rodearon un edificio que nadie en el barrio miraba con sospecha. Usted no sabe lo que encontraron adentro."
Clave: **nunca el nombre primero**. El espectador se planta frente a la escena sin saber de quién es.

**M2 — Lista de impacto periodístico** (~500 chars): Ráfaga de hallazgos/cargos/cifras, cada uno con amplificador de credibilidad. Fórmula: `dato + fuente o contexto` ("según el expediente", "confirmado por tres testigos", "registrado en las cámaras").
> "Ciento veinte millones en efectivo. Veintitrés propiedades registradas a nombre de prestanombres. Cuatro identidades falsas con pasaporte vigente. Y una libreta con nombres que nadie en ese país esperaba ver ahí."
⛔ NUNCA inventar cifras en Arco 8 — usar datos reales o plausibles periodísticamente. La credibilidad es el activo.

**M3 — Enaltecimiento + contraste** (~400 chars): Quién era este personaje públicamente vs lo que acaba de pasar. Logros reales en ráfaga, luego el "y sin embargo".
> "[N] años al frente de [cargo/empresa]. Fotografiado con presidentes. Invitado a Davos. Y sin embargo, esta mañana, esposado."

**M4 — Preguntas + semillas de cierre** (~500 chars): 2–3 preguntas concretas sin respuesta + mínimo 2 semillas con título que prometen datos específicos para el final.
> "¿Cómo operó durante tanto tiempo sin que nadie lo detuviera? ¿Quién firmó las autorizaciones? Quédate hasta el final porque vamos a abrir [el documento que lleva tres años sellado] y [el nombre que aparece en la última página del expediente]."

**M5 — CTA periodístico** (~150 chars): Una sola frase. Anclar en la promesa investigativa, no en el canal.
> "Si te gusta que los casos se investiguen con este nivel de detalle, suscríbete."

---

**9 bloques obligatorios del Arco 8:**
- **B1 GANCHO IN MEDIAS RES** (~3,500 chars): Contiene M1+M2+M3. Arranca en el momento de mayor tensión dramática sin introducción. Primera frase impacta ANTES de que el espectador sepa nada. Nunca empezar con "Hoy te voy a contar".
- **B2 ESCALADA DE STAKES** (~2,500 chars): Contiene M4+M5. "Lo que encontraron dentro cambia todo lo que creías saber." Promete una revelación al final sin revelar aún nada. Sube la apuesta con cifras concretas para anclar credibilidad.
- **B3 CTA INTEGRADO** (~800 chars): Breve, anclado en la promesa investigativa: *"si te gusta que los casos se investiguen con este nivel de detalle, suscríbete"*. No suena a publicidad, suena a contrato con el espectador.
- **B4 CONTEXTO / QUIÉN ES** (~4,000 chars): Presenta al protagonista o al caso desde cero. Datos concretos. Números. Fechas. Establece credibilidad. ¿Quién es esta persona? ¿Cómo llegó aquí? Narrado con detalle pero sin perder la tensión del B1.
- **B5 LAS PIEZAS DEL ROMPECABEZAS / TAXONOMÍA** (~4,500 chars): El canal da su propia taxonomía o análisis (ej: "tres tipos de cómplices", "tres piezas del expediente", "así funciona una red de protección"). Funciona como gancho de autoridad: *"aprende a ver esto con otros ojos"*. Siempre anclar la taxonomía en personas o hechos reales del caso, nunca en concepto abstracto.
- **B6 MECÁNICA DEL EVENTO CENTRAL** (~5,000 chars): La operación, el careo, la última mañana, el operativo. Narrado con detalle cinematográfico. Segunda persona directa. Muchos detalles sensoriales (el pasillo de linóleo frío, los chalecos antibalas, la bata de la empleada). Es el bloque más largo y el que más retiene.
- **B7 EL HALLAZGO / REVELACIÓN** (~4,000 chars): Lo que salió de esa casa. Lo que dijo la promesa. Lo que encontraron enterrado. La máxima tensión del video. Pagar la promesa del B1.
- **B8 IMPLICACIONES / QUÉ SIGUE** (~3,000 chars): Lectura política o emocional del hallazgo. Dos interpretaciones posibles. Deja la pregunta abierta. *"¿Por qué ahora?"*. No cerrar — el espectador debe querer el siguiente video.
- **B9 CIERRE EMOCIONAL + TEASER** (~2,500 chars): Resolución emocional (la promesa cumplida, el legado, la hija). Luego gancho explícito para el siguiente video: *"lo que viene no se lo van a querer perder"* + CTA final (like, suscripción, comentario con pregunta de comunidad).

**Reglas de escritura Arco 8:**
- Tono: documental investigativo + telenovela — serio, intenso, cinematográfico
- Voz: segunda persona directa ("fíjate en este detalle", "piénsalo fríamente", "para que entiendas")
- Preguntas retóricas que se responden solas en la misma oración
- Taxonomías propias del canal (siempre numeradas: "tres tipos", "cuatro piezas")
- Detalles sensoriales concretos en cada escena clave
- Cada bloque termina dejando una pregunta abierta que el siguiente responde
- ⛔ **INTRO ≤ 90 segundos de audio** — presentar el conflicto UNA sola vez y pasar directo a los registros/evidencia. No repetir el mismo gancho (silencio, arresto, rumor) más de una vez en los primeros 4 minutos. Dato real de retención: repetir hooks antes del min 4 baja la duración promedio de vistas de ~9 min a ~7 min.
- ⛔ **Título = hallazgo más sólido, no el rumor** — si el eje central es un rumor que el video desmente, el título NO puede prometer "revelaciones de X". Usar el hecho judicial o el contraste más concreto. La fricción entre promesa del título y desarrollo genera abandono temprano.

**Título formato Arco 8:**
- Formato A (allanamiento/operativo): *"Lo que encontraron [dentro/enterrado/escondido] en la casa de [nombre]: [dato concreto más impactante]"*
- Formato B (arresto/fuga): *"Así cayó [nombre] después de [X] años: [el detalle que nadie esperaba]"*
- Formato C (funeral/muerte): *"El último [día/deseo/adiós] de [nombre]: [la promesa/revelación más impactante]"*
- CAPS en ENTERRADO/ESCONDIDO/CAYÓ/VERDAD/SECRETO/NADIE

---

**Si el usuario eligió Arco 9 (Dinastía — Multi-personaje):**
- ⛔ NO usar el título "Así es/fue la lujosa vida de X" — Arco 9 tiene su propio formato
- ⛔ NO correr `validador_guion.py` ni `validar_arco.py` — saltarlos completamente
- ⛔ NO usar `generar_timeline_riqueza.py` — usar SIEMPRE `generar_timeline_dinastia.py`
- ⛔ NUNCA mezclar clips entre personajes — cada miembro tiene su subcarpeta de clips
- Longitud: 25,000–33,000 chars — `wc -m` del total de todos los TXT
- Seguir EXACTAMENTE la sección **"Arco 9 — Dinastía"** más abajo

---

## Arco 9 — Dinastía (Multi-personaje: familia / dúo / grupo)

Este arco es para videos donde el protagonismo está repartido entre N personas de una misma familia, grupo o dúo. Cada miembro tiene su propio bloque narrativo **y sus propios clips de YouTube**. Los clips del bloque de Alejandro Fernández vienen solo de videos de Alejandro — nunca de Vicente Jr.

### Cuándo usar este arco

- Video sobre los hijos de un artista famoso (ej: "Los 4 hijos de Vicente Fernández")
- Video sobre los integrantes de un grupo musical (ej: "Qué fue de Los Bukis")
- Video sobre una familia artística (ej: "La dinastía Aguilar")
- Video sobre un dúo (ej: "Las Jilguerillas: qué fue de cada una")
- Cualquier video donde el título nombra N personas o "la familia de X"

### Ángulo obligatorio — "¿Cómo viven HOY?"

El gancho del Arco 9 siempre es el contraste entre el legado del patriarca/matriarca y la vida actual de cada miembro. El espectador no quiere una biografía — quiere saber **cómo viven hoy**.

**Fórmula de título:**
- `"Así viven hoy los [N] hijos de [Nombre]: lo que nadie esperaba"`
- `"Mira cómo vive cada hijo de [Nombre] en [año]"`
- `"Los [N] hijos de [Nombre]: [contraste en pocas palabras]"`
- CAPS en NADIE/NUNCA/VERDAD/HOY/ASÍ

El título NO menciona "lujosa vida" — el eje no es la riqueza sino el contraste entre el legado recibido y lo que cada uno hizo con él.

### PASO 1 especial — Clips del video-madre (arranque inmediato)

**Al detectar el Arco 9**, lanzar clips.py con la URL que trajo el usuario a `clips/referencia/` — igual que siempre, sin esperar nada:

```bash
bash run_timeout.sh 900 clips python3 clips.py "<url_referencia>" riqueza/<tema>/clips/referencia/ > logs/clips_referencia.log 2>&1 &
```

Estos clips del video-madre se usan en el **hook y cierre** (donde se habla de la familia/grupo como unidad).

**Los clips de cada miembro se cargan desde el dashboard — no se piden URLs al inicio.**

### Clips por miembro — flujo del dashboard

El dashboard del Arco 9 muestra una sección por cada miembro con su propio pool de clips. Para cada miembro el usuario puede:

1. **Pegar una URL de YouTube** → el dashboard lanza clips.py en background a `clips/<slug_miembro>/` y recarga cuando termina
2. **Subir clips directamente** (drag & drop de mp4) → se guardan en `clips/<slug_miembro>/`
3. **Usar clips ya descargados** si la subcarpeta ya tiene clips de una sesión anterior

El dashboard detecta el estado de cada miembro:
- `🔴 Sin clips` — subcarpeta vacía o inexistente
- `🟡 Descargando...` — clips.py corriendo en background
- `🟢 N clips listos` — subcarpeta con clips disponibles

Mientras el usuario no apruebe todos los miembros con clips suficientes, el botón **"Aprobar todo y renderizar"** permanece deshabilitado.

**Estructura de subcarpetas:**
```
riqueza/<tema>/clips/
├── referencia/        ← video-madre (URL del pipeline)
├── vicentito/         ← cargados desde el dashboard
├── alejandro_fernandez/
├── gerardo_fernandez/
└── vicente_jr/
```

El slug de cada miembro se genera automáticamente del nombre: minúsculas, sin tildes, espacios → guión bajo.

### PASO 2 especial — Guion en archivos separados

**Formato de archivos** (igual que farandula):
```
riqueza/<tema>/
├── 00_HOOK.txt
├── 01_VICENTITO.txt
├── 02_ALEJANDRO_FERNANDEZ.txt
├── 03_GERARDO_FERNANDEZ.txt
├── 04_VICENTE_JR.txt
├── 05_CIERRE.txt
└── miembros.txt          ← lista de nombres en orden, uno por línea
```

### ⛔ CÁLCULO OBLIGATORIO ANTES DE ESCRIBIR UNA SOLA LÍNEA

**Fórmula fija (igual que farandula):**
```
Chars por miembro = (Total objetivo - 2,500 hook - 300 cierre) / N miembros
```

**Tabla de referencia:**
| Nº miembros | Total objetivo | Hook  | Cierre | Por miembro |
|---|---|---|---|---|
| 3  | 25,000 | 2,500 | 300 | ~7,400 |
| 4  | 29,000 | 2,500 | 300 | ~6,550 |
| 5  | 31,000 | 2,500 | 300 | ~5,640 |
| 6  | 33,000 | 2,500 | 300 | ~5,033 |
| 7  | 33,000 | 2,500 | 300 | ~4,314 |
| 8  | 33,000 | 2,500 | 300 | ~3,775 |
| 9  | 33,000 | 2,500 | 300 | ~3,356 |

Mostrar siempre esta ficha al usuario ANTES de empezar:
```
📋 CÁLCULO — <Tema>

Miembros: N
Total objetivo: XX,000 chars (~XX min)
Hook: 2,500 | Cierre: 300
Chars por miembro: ~X,XXX

Orden propuesto:
  01 — [Nombre más conocido]
  02 — [...]
  0N — [Nombre más impactante/sorprendente]

¿Arranco con este orden?
```
Esperar "sí" antes de abrir el primer archivo.

**Verificación bash al terminar cada archivo:**
```bash
# Verificar un TXT individual
wc -m riqueza/<tema>/01_NOMBRE.txt

# Verificar total acumulado
total=0
for f in riqueza/<tema>/0*.txt; do
  chars=$(wc -m < "$f")
  total=$((total + chars))
  printf "%6d | %s\n" $chars "$(basename "$f")"
done
printf "TOTAL: %d chars\n" $total
```

**Si el total está fuera de rango:**
- Bajo el mínimo → expandir los miembros más cortos: agregar dato nuevo, consecuencia no mencionada, o pregunta de comunidad más desarrollada
- Sobre el máximo → recortar los más largos: eliminar contexto que no aporta emoción, comprimir descripciones

### Reglas del guion

**00_HOOK.txt (~2,500 chars) — clips de `clips/referencia/`:**
- Los clips del hook vienen de la URL original que el usuario pegó al iniciar el pipeline — esa URL es la fuente del tema (el video sobre la familia/grupo completo)
- Apertura cinematográfica con el patriarca/matriarca o el origen del legado — sin nombrar todavía a los hijos
- El nombre de la familia/grupo aparece en los primeros 60 segundos
- Promesa explícita: "vas a conocer la historia real de cada uno de los [N] [hijos/integrantes]"
- CTA integrado (suscripción)
- Anticipa al miembro más sorprendente: "y el [número] te va a dejar sin palabras"
- Transición directa al primer miembro — última frase: "Empezamos con [Nombre 1]."

**01...0N_MIEMBRO.txt (chars según cálculo) — clips de `clips/<slug_miembro>/`:**

Cada bloque usa el **ADN del Arco 3 (PVA)** adaptado a la extensión disponible. La pregunta central de cada miembro es siempre: **¿cómo vive hoy / por qué vive así?**

Estructura por bloque (proporcional al espacio disponible):

| Sub-bloque | Contenido | % del bloque |
|---|---|---|
| **Apertura** | Dato gancho — lo más sorprendente de cómo vive hoy, sin contexto previo | ~15% |
| **Legado recibido** | Qué heredó (nombre, dinero, fama, trauma) — muy breve, 2–3 líneas | ~10% |
| **Lo que hizo con ello** | Su carrera, decisiones, ascenso o caída — el desarrollo principal | ~45% |
| **Contraste HOY** | Cómo vive hoy: matrimonio, hijos, dinero, salud, visibilidad — el corazón PVA | ~20% |
| **Siembra + comunidad** | Imagen específica que anticipa al siguiente + pregunta de comentarios | ~10% |

**Cuándo aplicar Arco 3 completo vs ADN de Arco 3:**
- Si el miembro tiene suficiente material (bloque ≥ 5,000 chars) → aplicar los 5 subtipos PVA (A/B/C/D/E) completos
- Si el bloque es corto (< 4,000 chars, ej: 9 hijos) → usar solo el eje contraste (legado recibido vs vida actual) sin los 5 subtipos formales
- En ambos casos: el dato gancho siempre va primero, el contraste HOY nunca se omite

**0N+1_CIERRE.txt (~300 chars):**
- Una sola línea que captura el tema de toda la familia/grupo
- Invitación al siguiente video
- Sin despedidas largas

### Estrategia de orden de miembros

| Posición | Criterio |
|---|---|
| **1** | El más reconocido del grupo — engancha desde el minuto 1 |
| **2 a N-1** | Los más emotivos, polémicos o con datos oscuros — retienen en el bloque medio |
| **N (último)** | El más impactante o el que tiene la historia más inesperada — se anticipa en el hook para retener hasta el final |

Proponer orden al usuario y esperar confirmación antes de escribir.

### PASO 6 especial — Timeline de imágenes Flow

Igual que en arcos 1–8: generar prompts de Flow para los segmentos visuales (hook y momentos clave de cada miembro). Este timeline cubre SOLO las imágenes IA — los clips de YouTube por miembro se asignan en el dashboard.

```bash
python3 generar_timeline_dinastia.py riqueza/<tema>/
```

El script lee `miembros.txt` para saber en qué segundo empieza y termina cada miembro, y genera prompts contextuales para cada segmento. Los segmentos del hook usan estilo general (familia/legado). Los segmentos de cada miembro usan prompts específicos de ese miembro.

**⚠️ Este script aún no existe — crear `generar_timeline_dinastia.py` cuando llegues al PASO 6, adaptando `generar_timeline_riqueza.py` con lectura de `miembros.txt`.**

### PASO 8 especial — Dashboard con clips por miembro

El dashboard del Arco 9 reemplaza el dashboard estándar. Arrancarlo con:

```bash
python3 dashboard_dinastia.py riqueza/<tema>/
# → http://localhost:5001/aprobar/riqueza/<tema>/
```

El dashboard muestra:
- **Sección Hook** — clips de `clips/referencia/` + imágenes Flow del hook
- **Sección por miembro** — pool de clips de `clips/<slug_miembro>/` + campo URL para descargar más + botón de subida directa
- **Sección Cierre** — clips de `clips/referencia/`

Para cada miembro el usuario puede desde el dashboard:
1. Pegar URL de YouTube → el servidor lanza clips.py en background → recarga automática al terminar
2. Arrastrar mp4 directamente → se guarda en la subcarpeta del miembro
3. Aprobar/rechazar clips individuales con el mismo flujo del dashboard estándar

El botón **"Aprobar todo"** solo se activa cuando todos los miembros tienen al menos el mínimo de clips aprobados (calculado por duración del bloque ÷ 7.5s por slot).

**⚠️ `dashboard_dinastia.py` aún no existe — crearlo cuando llegues al PASO 8, adaptando `dashboard.py` + la lógica por sección de `dashboard_farandula_mono.py`.**

### Verificaciones y render

Igual que el pipeline estándar — el render.py lee el `timeline.json` generado por `generar_timeline_dinastia.py` y aplica los mismos parámetros.

### Título formato Arco 9

- Formato familia: **"Los [N] hijos de [Nombre]: [lo que nadie contó]"** — CAPS en NADIE/NUNCA/VERDAD/SECRETO
- Formato grupo: **"Qué fue de [Nombre del grupo]: [el miembro más sorprendente] y más"**
- Formato dúo: **"[Nombre1] y [Nombre2] hoy: [contraste entre los dos]"**
- Máximo 100 chars. Verificar vivo/muerto de cada miembro para usar "es"/"fue" correctamente.

### ⛔ Reglas duras Arco 9

- NUNCA pedir URLs por miembro al inicio — el dashboard es donde se cargan
- NUNCA mezclar clips de un miembro con el bloque de otro en el render
- NUNCA escribir todos los miembros en un solo TXT — un archivo por miembro
- NUNCA asumir orden de miembros sin estrategia de retención (posición 1 = más conocido, posición N = más impactante)
- NUNCA lanzar render hasta que todos los miembros tengan clips aprobados en el dashboard
- El hook y el cierre siempre usan `clips/referencia/` — nunca clips de un miembro específico

---

### ⛔ REGLA DURA ARCO 5 — DETECTAR SI EL PERSONAJE YA FALLECIÓ

**ANTES de escribir una sola línea, verificar si el personaje ya falleció.**

- Si el personaje **está vivo** → aplicar framing de breaking news (sección siguiente)
- Si el personaje **ya falleció** → aplicar framing de homenaje/tributo (ver más abajo)

**Cómo verificar:** buscar en internet `"<nombre> fallecimiento"` o `"<nombre> murió"` antes de elegir el framing.

---

### ⛔ REGLA DURA ARCO 5 — FRAMING SEGÚN ESTADO DEL PERSONAJE

#### A) PERSONAJE VIVO — Framing "HACE MINUTOS" (breaking news)

**SIEMPRE escribir el guion en framing de urgencia extrema: la tragedia acaba de ocurrir hace minutos, no hace días ni semanas.**

**Técnicas obligatorias:**
- El narrador habla como si estuviera dando una noticia de última hora: "Mientras grabamos esto…", "Acabamos de confirmar…", "En estos momentos…", "Hace apenas unos minutos…"
- El testigo central está EN el hospital AHORA MISMO — no "fue al hospital", sino "está ahí en este momento"
- Los médicos están evaluando la situación EN ESTE INSTANTE
- Usar "se rumora", "fuentes cercanas confirman", "circulan versiones" para detalles no oficiales — esto genera intriga y retención
- El espectador debe sentir que si deja de ver el video se va a perder la última actualización
- En B5 (comunicado): el comunicado "acaba de circular hace minutos en redes sociales"

#### B) PERSONAJE FALLECIDO — Framing de homenaje/tributo (pasado)

**NUNCA usar "en este momento", "acaba de ocurrir", "en estos instantes" — el personaje ya no está.**

**Técnicas obligatorias:**
- Todo el guion en tiempo pasado: "aquel día", "cuando ocurrió", "en aquella tarde de…"
- B1 Hook: ancla al momento exacto del fallecimiento conocido — "El [fecha], a las [hora si se sabe], el mundo recibió una noticia que nadie quería escuchar"
- B2–B6: reconstrucción cronológica de lo que pasó desde el inicio de la crisis hasta el desenlace
- B7–B9: el impacto, el duelo, el legado — no hay "recuperación" posible, el arco cierra con la memoria que queda
- Tono: dolor contenido, respeto, nostalgia — NUNCA sensacionalismo ni frases de morbo
- CTA diferente: "¿Cuál es tu recuerdo favorito de [nombre]? Déjalo en los comentarios." (no urgencia, sí comunidad)
- En B8 (pronóstico): "los médicos acaban de hablar con la familia hace momentos"
- En B9 (salida): "mientras terminas de ver este video, la situación sigue desarrollándose"

**Nunca escribir frases como:**
- "Días después…" → reemplazar por "Horas más tarde, según fuentes cercanas…"
- "Una semana después…" → reemplazar por "En las últimas horas…"
- Cualquier referencia a tiempo pasado que enfríe la urgencia

**La sensación correcta:** el espectador siente que está viendo una transmisión en vivo de algo que está pasando AHORA.

---

### ⛔ REGLA DURA ARCO 5 — RETENCIÓN (derivada de métricas reales: retención 4:50 / 19.6%)

**El problema:** CTR alto (el título engancha) pero el espectador abandona alrededor del minuto 5 — exactamente en B2 (la mañana normal). La urgencia del título no fue respondida a tiempo.

#### B1 — "CONFIRMAR + COBERTURA EN VIVO" en los primeros 90 segundos (regla absoluta)

**Ojo:** como la noticia acaba de ocurrir hace minutos, NO se puede entregar un diagnóstico completo — aún no existe. Lo que sí se puede y se DEBE hacer en los primeros 90 segundos es:

1. Ancla temporal (ya existía)
2. **Confirmar lo poco que se sabe**: que está en el hospital, que la situación es grave, los primeros datos que circulan — aunque sean incompletos o no confirmados
3. **Establecer que el video es cobertura en vivo**: "a medida que avance este video iremos trayendo las últimas actualizaciones" → el espectador se queda porque sabe que más datos llegan después
4. Testigo devastado + escena emocional
5. Pivot a B2: "Mientras esperamos más información desde el hospital, aquí está el contexto de quién es [nombre] y cómo comenzó este día que nadie esperaba."

El espectador no necesita la respuesta completa — necesita sentir que su pregunta está siendo **atendida** y que si sigue viendo, llegará más información. Si en B1 no se confirma nada de lo que el título prometió → abandona.

**Lo que NO hacer:** no inventar detalles que "suenen a diagnóstico completo" solo para dar certeza. La incertidumbre real de "aún no sabemos todo" ES la tensión — usarla a favor.

#### B2 — INSERT DE URGENCIA OBLIGATORIO A LA MITAD

B2 no puede ser un flashback tranquilo ininterrumpido. A la mitad del bloque (~50%), insertar UNA frase que reancle al espectador en la emergencia presente:

> "Pero mientras te contamos cómo comenzó ese día, en estos momentos [nombre] sigue bajo observación médica. Las próximas horas serán decisivas."

Esto evita que el espectador sienta que "ya pasó" la urgencia y abandone durante el flashback.

#### B5 — CTA DE COMUNIDAD OBLIGATORIO

Dentro de B5 (el communicado viral — punto de mayor emoción del video), incluir UNA llamada a la acción corta y natural antes del pivot a B6:

> "Si también te acordaste de [nombre] en este momento, deja un comentario con tu recuerdo favorito. Eso es lo que más le llega a su familia en estos momentos."

**Reglas del CTA:**
- Una sola frase, integrada al flujo narrativo — no interrumpe, acompaña la emoción
- Nunca "dale like y suscríbete" — demasiado mecánico para el tono del arco
- Siempre sobre recuerdos o momentos con el protagonista — genera comunidad real
- Máximo 2 líneas — no más

#### B4-B6 — "ACTUALIZACIÓN" MID-VIDEO (minuto ~10-12)

Para videos de 24+ minutos, insertar una frase de "nueva actualización" alrededor del minuto 10-12 (inicio de B5 o transición B4→B5):

> "En estos momentos, mientras su familia espera en el pasillo del hospital, acabamos de recibir una nueva actualización desde adentro."

Esto frena la caída de retención en la parte media del video.

---

## PASO 3 — Validar guion
⛔ **Si el arco elegido fue Arco 3 (PVA), Arco 4 (Detrás de Cámaras) o Arco 5 (Tragedia) → SALTARSE ESTE PASO COMPLETAMENTE. Ir directo al PASO 4.**

```bash
python3 validador_guion.py <nicho>/<personaje>/
```
Verifica arco de riqueza en primeros 10 min. OBLIGATORIO antes de TTS para Arco 1 y Arco 2.
- Si falla: corregir y volver a validar hasta APROBADO

## PASO 4 — TTS
```bash
bash run_timeout.sh 300 tts python3 tts_single.py <nicho>/<personaje>/
```
- Log: `logs/tts_<personaje>.log`

## PASO 5 — SRT
```bash
bash run_timeout.sh 360 srt python3 srt_single.py <nicho>/<personaje>/
```
- Corta MP3 a 10 min antes de subir a AssemblyAI
- Log: `logs/srt_<personaje>.log`

## PASO 6 — Timeline de footage (0–5 min)
```bash
python3 generar_timeline_riqueza.py <nicho>/<personaje>/
# Para fútbol:
python3 generar_timeline_futbol.py <nicho>/<personaje>/
# Para Arco 5 (Tragedia — crisis médica):
python3 generar_timeline_tragedia.py <nicho>/<personaje>/
```
- Genera `05-montaje/timeline.json` con 7-15 inserts específicos en timestamps exactos

### ⚠️ VERIFICACIÓN OBLIGATORIA DESPUÉS DE GENERAR — ANTES DE PASAR AL PASO 7

**REGLA CRÍTICA: el prompt de cada segmento debe ilustrar EXACTAMENTE lo que dice el audio en ese segundo. NUNCA contrastes, NUNCA lujo cuando el audio habla de pobreza.**

Correr este check completo contra el SRT:
```python
python3 -c "
import re, json
from pathlib import Path
srt = Path('<nicho>/<personaje>/<personaje>.srt').read_text()
blocks = re.split(r'\n\n+', srt.strip())
entries = []
for b in blocks:
    lines = b.strip().split('\n')
    if len(lines) < 2: continue
    m = re.match(r'(\d+:\d+:\d+[,\.]\d+)\s*-->\s*(\d+:\d+:\d+[,\.]\d+)', lines[1] if len(lines)>1 else '')
    if not m: continue
    def to_sec(t):
        t = t.replace(',','.')
        h,mi,s = t.split(':')
        return int(h)*3600+int(mi)*60+float(s)
    entries.append((to_sec(m.group(1)), to_sec(m.group(2)), ' '.join(lines[2:])))
tl = json.load(open('<nicho>/<personaje>/05-montaje/timeline.json'))
for seg in tl['visual_timeline']:
    ss, se = seg['start_seconds'], seg['end_seconds']
    audio = ' '.join(e[2] for e in entries if e[1] > ss and e[0] < se)
    mins = int(ss//60); secs = int(ss%60)
    print(f\"SEG {seg['segment_id']:02d} [{mins}:{secs:02d}] AUDIO: {audio[:100]}\")
    print(f\"  PROMPT: {seg['ia_prompt'][:100]}\")
    print()
"
```

Revisar TODOS los segmentos. Si algún prompt no coincide con el audio → corregir `ia_prompt` Y `scene_description_es` del mismo segmento en el JSON ANTES de continuar.

Ejemplos de errores a detectar:
- Audio: "cortaba caña de azúcar" → prompt con hacienda lujosa ❌
- Audio: "durmió en autos ajenos" → prompt con interior lujoso de auto ❌
- Audio: "llegó sin dinero a la capital" → prompt con mansión ❌
- Audio: "sus padres eran..." → prompt con mansión colonial ❌

**Cuando corriges un prompt:** actualizar SIEMPRE los dos campos: `ia_prompt` Y `scene_description_es`.

### ⛔ REGLA DURA — LANZAR TIMELINE APROBACIÓN INMEDIATAMENTE DESPUÉS DE VALIDAR

**Una vez que el check de prompts pasa (todos coinciden con el audio), lanzar el UI de aprobación del timeline SIN PARAR, SIN preguntar, SIN esperar confirmación del usuario.**

```bash
# Matar instancias viejas si existen
lsof -ti:5099,5100,5101,5102,5103,5104,5105 | xargs kill -9 2>/dev/null; sleep 1
# Lanzar UI de aprobación — timeline_approval.py es librería, NO script directo
PYTHONUNBUFFERED=1 python3 -c "
import json, sys, socket
sys.path.insert(0, '.')
from timeline_approval import run_approval

def find_free_port(start=5099):
    for p in range(start, start+50):
        try:
            s = socket.socket(); s.bind(('', p)); s.close(); return p
        except: pass
    return start

carpeta = '<nicho>/<personaje>'
tl = json.load(open(f'{carpeta}/05-montaje/timeline.json'))
segments = tl['visual_timeline']
port = find_free_port(5099)
print(f'Puerto: {port}', flush=True)
print(f'URL: http://localhost:{port}/', flush=True)
approved, fuente = run_approval(segments, '<Personaje>', carpeta=carpeta, port=port)
print(f'Aprobados: {len(approved)}, fuente: {fuente}')
" > logs/timeline_approval_<personaje>.log 2>&1 &
```

⚠️ **La URL correcta es siempre `http://localhost:<puerto>/` — NUNCA incluir `/timeline/...` en la ruta, esa ruta NO existe en Flask.**

Leer el puerto del log: `grep "Puerto:" logs/timeline_approval_<personaje>.log`
Mostrar al usuario: `http://localhost:<puerto>/` (donde `<puerto>` es el valor del log, típicamente 5099+)

**NUNCA lanzar el harvester antes de que el usuario apruebe el timeline en la UI.**
**El harvester se lanza DESPUÉS de que el usuario da OK en la UI de aprobación.**

### ⛔ REGLA DURA — FLUJO CELULAR: SALTAR UI DE APROBACIÓN → PREGUNTAR MUAPI

**Cuando el video fue iniciado desde celular** (usuario dio nombre sin URL):

1. Generar el timeline y validar prompts normalmente (igual que desktop)
2. **NO lanzar la UI de aprobación del timeline** — el usuario no puede abrirla desde el celular
3. En cambio, preguntar directamente en el chat:

> ¿Deseas enviar los segmentos a generar con muapi?

**Si dice SÍ → ejecutar este flujo completo:**

```bash
# Paso A: lanzar harvester con --source ia (muapi, modelo barato)
python3 harvester_timeline.py <nicho>/<personaje>/ --canal <nicho> --source ia
```
- Esperar que termine (procesa TODOS los segmentos del timeline)
- Log: `logs/harvester_<personaje>.log`
- Al terminar verificar N/N clips generados:
  ```bash
  python3 -c "
  import json; from pathlib import Path
  tl = json.load(open('<nicho>/<personaje>/05-montaje/timeline.json'))
  img_dir = Path('<nicho>/<personaje>/03-imagenes')
  found = sum(1 for s in tl['visual_timeline'] if (img_dir/f\"flow_{s['segment_id']:04d}_zp.mp4\").exists())
  print(f'{found}/{len(tl[\"visual_timeline\"])} clips encontrados')
  "
  ```
- Si N/N → arrancar dashboard y mostrar URL ngrok al usuario
- Si no N/N → reportar cuáles faltan, relanzar solo los faltantes con `--desde <seg_id>`

```bash
# Paso B: arrancar dashboard (si no está corriendo)
pkill -f "python3 dashboard.py" 2>/dev/null; sleep 1
PYTHONUNBUFFERED=1 python3 dashboard.py > logs/dashboard.log 2>&1 &
sleep 2

# Paso C: lanzar ngrok y mostrar URL pública
pkill -f "ngrok http 5001" 2>/dev/null; sleep 1
ngrok http 5001 --log=stdout > /tmp/ngrok_dashboard.log 2>&1 &
sleep 4
NGROK_URL=$(grep -oE 'https://[a-z0-9-]+\.ngrok-free\.app' /tmp/ngrok_dashboard.log | head -1)
echo "📱 Dashboard mobile: ${NGROK_URL}/aprobar/<nicho>/<personaje>/"
```

Mostrar al usuario la URL ngrok. El `/aprobar/` detecta celular y redirige a `/mobile/` automáticamente.

**Si dice NO:** continuar con el flujo normal de Flow (PASO 7 estándar — esperar ZIP del usuario).

**Si el usuario pegó URL desde el inicio → flujo normal: sí lanzar UI de aprobación del timeline.**

## PASO 7 — Footage con Google Flow (TODOS los canales usan Flow)

⚠️ **Este paso se lanza SOLO después de que el usuario aprobó el timeline en `http://localhost:<puerto>/`.**

### ⚠️ FIX OBLIGATORIO: ZIP con espacios en el nombre

Los ZIPs de veo-folder-1 siempre tienen espacios (`oct 18 - 16_54.zip`). El regex del guard falla con espacios y deja `03-imagenes/` vacío. **Siempre copiar el ZIP sin espacios antes de pasarlo:**

```bash
# 1. Copiar el ZIP más reciente sin espacios
cp "/Users/anyelocuesta/Downloads/veo-folder-1/oct DD - HH_MM.zip" /tmp/personaje_v1.zip

# 2. Poner la carpeta del personaje AL FINAL (el regex la extrae limpia así)
python3 harvester_timeline.py --canal <nicho> --zip /tmp/personaje_v1.zip <nicho>/<personaje>/
```

Si NO se pasa `--zip`, el harvester detecta el ZIP desde veo-folder-1 automáticamente — pero el path con espacios igual corrompe la extracción del guard. Siempre copiar.

```bash
# Comando sin --zip (el harvester busca el ZIP solo — igual copiar antes):
python3 harvester_timeline.py <nicho>/<personaje>/ --canal <nicho>
```

El harvester sube los prompts a Google Flow y descarga automáticamente los clips generados.

### ⚠️ REGLA CRÍTICA: NUNCA DOS HARVESTERS AL MISMO TIEMPO

Cuando hay múltiples videos en paralelo, **los harvesters DEBEN correr en SERIE**, nunca simultáneamente.

**Razón:** El harvester necesita tiempo exclusivo de generación en Flow. Si dos corren al mismo tiempo se mezclan las imágenes generadas y no se pueden mapear correctamente.

**Protocolo obligatorio para videos en paralelo:**
1. Correr harvester del VIDEO 1 → esperar que descargue todos los clips
2. Confirmar descarga completa del VIDEO 1
3. Solo entonces: correr harvester del VIDEO 2

**Si el harvester termina con "0 generadas":** el proceso de generación no completó. Revisar el log y relanzar.

**Para descarga manual de clips ya generados:**
```python
# yt-dlp → extraer JPEG → zoompan → guardar como flow_{:04d}_zp.mp4
```

### ⚠️ REGLAS CRÍTICAS DE FLOW — LEER ANTES DE TOCAR CUALQUIER CÓDIGO

**Flow genera IMÁGENES ESTÁTICAS (modo Imagegen), NO videos.**
El archivo descargado es siempre 1 frame JPEG en contenedor mp4 (duración: 0.04s).
El harvester extrae el JPEG y lo convierte a zoompan con la duración exacta del segmento.

**Descarga:** SIEMPRE con `/opt/homebrew/bin/yt-dlp --cookies-from-browser brave`. NUNCA curl.
Las URLs `labs.google/fx/api/trpc/media.getMediaUrlRedirect` requieren sesión autenticada.

**Nombre de archivo:** `flow_{seg_id:04d}_zp.mp4` (4 dígitos zero-padded). NUNCA 3 dígitos.

**Zoompan OBLIGATORIO — usar siempre `zoompan_clip.py`:**
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from zoompan_clip import make_zoompan

make_zoompan(Path(jpg_path), Path(out_mp4), dur, index=seg_id)
```
⚠️ NUNCA escribir el comando ffmpeg zoompan inline en ningún script.
⚠️ NUNCA usar `z` incremental (`1+0.15*(on/N)`) — produce zoom 1.0→1.15 imperceptible, se ve como foto estática.
La fórmula correcta es `z=1.5` fijo con pan rotativo a 1920x1080 — está en `zoompan_clip.py`.
Cualquier script nuevo de generación de imágenes (proveedor IA, scraper, etc.) DEBE importar `make_zoompan` desde el primer momento.

Usar `seg.get('ia_prompt') or seg.get('prompt_or_query', '')`.
La clave correcta en el timeline es `ia_prompt`, no `prompt_or_query`.

**NUNCA correr `imagen_clips.py` ni `prompts_single.py`** — eliminados del pipeline. El timeline genera todos los prompts visuales (autos, mansiones, dinero, etc.).

**render.py lee el config** `_config/<nicho>.json` → `harvester.default_source`:
- `"flow"` → busca `flow_{:04d}_zp.mp4` primero
- `"higgsfield"` → busca `hf_{:04d}_zp.mp4` primero
- Todos los canales tienen `"default_source": "flow"` actualmente

**render.py sync block:** los clips de Flow se convierten a ref_fps con `strip_and_trim`.
El fps filter preserva el zoompan (confirmado). Si hay "moov atom not found" en el mp4 final,
es porque hay clips con fps distinto mezclados en el concat — verificar que strip_and_trim se aplica.

### Verificación OBLIGATORIA antes del render
```bash
python3 -c "
import json; from pathlib import Path
tl = json.load(open('<nicho>/<personaje>/05-montaje/timeline.json'))
img_dir = Path('<nicho>/<personaje>/03-imagenes')
found = sum(1 for s in tl['visual_timeline'] if (img_dir/f\"flow_{s['segment_id']:04d}_zp.mp4\").exists())
print(f'{found}/{len(tl[\"visual_timeline\"])} clips encontrados')
"
```
Si no es N/N → no lanzar render.

## PASO 8 — Dashboard de aprobación ⚠️ OBLIGATORIO
**NUNCA saltarse este paso.**

Cuando termina el harvester (PASO 7), arrancar el dashboard si no está corriendo:
```bash
pkill -f "python3 dashboard.py"; sleep 1
PYTHONUNBUFFERED=1 python3 dashboard.py > logs/dashboard.log 2>&1 &
```

### ⛔ REGLA DURA — LEVANTAR NGROK SIEMPRE AL ARRANCAR EL DASHBOARD

Inmediatamente después de lanzar el dashboard, levantar ngrok y mostrar la URL pública:

```bash
# Matar ngrok viejo si existe
pkill -f "ngrok http 5001" 2>/dev/null; sleep 1
# Lanzar ngrok en background
ngrok http 5001 --log=stdout > /tmp/ngrok_dashboard.log 2>&1 &
sleep 3
# Extraer URL pública
NGROK_URL=$(grep -o 'https://[a-z0-9-]*\.ngrok-free\.dev\|https://[a-z0-9-]*\.ngrok-free\.app' /tmp/ngrok_dashboard.log | head -1)
echo "URL pública: $NGROK_URL"
```

Mostrar al usuario **las dos URLs**:
- Local: `http://localhost:5001/aprobar/<nicho>/<personaje>/`
- **Celular (ngrok): `$NGROK_URL/aprobar/<nicho>/<personaje>/`** ← esta es la que se abre desde el gym

### Diseño del dashboard unificado
- **Un solo grid** con Flow (borde morado) y YT (borde naranja) en orden de render intercalados
- **Número `#N` en cada card** — visible en la esquina superior izquierda para identificar al rechazar
- **Paginación de 80** — con botón "Mostrar más" para el resto (evita que Flask se atasque con 300+ preloads)
- `preload="metadata"` — el video carga al pasar el mouse

### Flujo de rechazo — SIEMPRE quirúrgico (nunca recargar el grid completo)
**Flow clips (morado):**
  - NO hay botón "✓ Aprobar" individual — la aprobación es SOLO global con "✓ Aprobar todos"
  - ✗ Rechazar → confirmación "¿Seguro quieres rechazar este clip de Flow?" → si confirma, busca clip YT disponible y lo pone en ese slot
  - El reemplazo se registra en `metadata.json["flow_replaced_by_yt"]`
  - NUNCA va a Flow ni espera generación para reemplazar un clip rechazado — usar clip YT disponible directamente

**YT clips (naranja):**
  1. ✗ Rechazar y reemplazar → busca reemplazo entre clips NO visibles en el grid actual:
     ```js
     const visiblesEnGrid = new Set(
       Array.from(document.querySelectorAll('#unified-timeline [id^="ytrow-"]'))
            .map(el => el.id.replace('ytrow-', ''))
     );
     ```
     ⚠️ Buscar en VISIBLES DEL GRID, no en `_timelineSegments` (todos ya están usados en el timeline)
  2. Reemplaza solo el video/nombre/botón de esa card — el resto del grid no cambia
  3. Guarda en `metadata.json["rejected_yt_clips"]` — render.py los excluye automáticamente

### Aprobar todos
- Botón "✓ Aprobar todos" → llama `/api/footage_approve_all/` → actualiza solo cards Flow visualmente
- **NUNCA llama `cargar()`** — evita re-shuffle de YT que cambia los clips mostrados
- Solo actualiza stats en background con `fetch(/api/footage/).then(renderStats)`

### Estado visual al cargar
- Flow `estado="aprobado"` → muestra "✓ Aprobado" en verde (sin botones Aprobar/Rechazar)
- Flow `estado="pendiente"` → muestra botones

- **NO continuar al render hasta que `/api/footage/<personaje>` devuelva `stats.pendiente == 0`**

### Cómo descargar clips rechazados individualmente
```python
# 1. Identificar cuáles fueron rechazados:
#    python3 -c "import json; m=json.load(open('<nicho>/<per>/metadata.json')); [print(k) for k,v in m['footage'].items() if v.get('estado')=='rechazado']"
# 2. Identificar segment_id del nombre del archivo (flow_0013_zp.mp4 → seg 13)
# 3. Obtener Video_URL de la fila con status=completed
# 4. Descargar con yt-dlp --cookies-from-browser brave
# 5. Extraer frame con ffmpeg → aplicar zoompan con duración del segmento
# 6. Actualizar metadata: estado=pendiente
```

## PASO 9 — Verificación de clips antes del render ⚠️ OBLIGATORIO
```bash
python3 -c "
import json; from pathlib import Path
tl = json.load(open('<nicho>/<personaje>/05-montaje/timeline.json'))
img_dir = Path('<nicho>/<personaje>/03-imagenes')
found = sum(1 for s in tl['visual_timeline'] if (img_dir/f\"flow_{s['segment_id']:04d}_zp.mp4\").exists())
print(f'{found}/{len(tl[\"visual_timeline\"])} clips encontrados por render.py')
"
```
Si no es N/N → los clips no van a aparecer en el video. No lanzar render hasta que sea N/N.

## PASO 10 — Render
```bash
bash run_timeout.sh 3600 render python3 render.py <nicho>/<personaje>/
```
⛔ NUNCA usar `render_timeline.py` para riqueza o fútbol — ese script concatena segmentos seguidos sin timestamps, produce video roto. Solo aplica a Farandula/Secretos.
- Encoding: ultrafast+crf28+128k
- Anti-fingerprint: flip50%+speed±2%+zoom4% — SIN noise ni vignette
- **Orden clips:** `shuffled_cycle(n, ordered=True)` + `build_timeline(..., ordered=bool(_clips_order))` — propagar flag hasta el generador
- **Re-encode SIEMPRE:** todos los clips YT pasan por `apply_effects(clip, dst, flip, ref_fps, ref_w, ref_h)` — NUNCA concat directo. Sin esto los clips a 25fps quedan congelados (timebase mismatch con referencia 30fps)
- **Clips rechazados:** leer AMBAS claves: `deleted_yt_clips` (borrados del dashboard) Y `rejected_yt_clips`
- **Clips reciclados:** van al final; anti-detect agresivo: hflip + vflip30% + hue±8° + gblur + speed±4% + crop asimétrico
- Los clips de footage (timeline.json) se insertan en segundos exactos
- El resto del video usa clips de YouTube en el orden del dashboard
- Salida: `<nicho>/<personaje>/<personaje>_final.mp4`

### Copy a iCloud — MANUAL, después de aprobados
Cuando el usuario confirme que los clips están aprobados, Claude dispara:
```bash
curl -s -X POST http://localhost:5001/api/riq/copy_to_icloud/<nicho>/<personaje>
```
- Si iCloud tiene ≥ clips locales → omite
- Si iCloud tiene < clips locales → borra carpeta y copia todos los nuevos
- Si no existe → crea y copia
**NUNCA automático al cargar la página — esperar confirmación del usuario.**

## PASO 11 — Verificar render
```bash
python3 verificar_render.py <nicho>/<personaje>/
python3 validar_orden_render.py <nicho>/<personaje>/
```
- `verificar_render.py` — verifica nb_frames, duración y peso del archivo
- `validar_orden_render.py` — compara el orden de clips del render contra el aprobado en el dashboard (`clips_order` en metadata.json). ✅ si coinciden, ❌ con posición exacta si hay diferencia.

### ⚠️ BUG SISTÉMICO: `-shortest` corta ~3.5s de audio en riqueza/fútbol

`render.py` acumula ~9ms de error de timebase por segmento. Con ~377 segs → ~3.4s de déficit de video → `-shortest` corta la narración antes de que termine (se pierde el CTA).

**Detectar:** `verificar_render.py` reporta `Δ=Xs`. Si Δ > 1.5s → aplicar fix.

**Fix post-render cuando Δ > 1.5s:**
```bash
# 1. Re-encodear un clip como "tail" con timebase fijo (CRÍTICO: -video_track_timescale 11988)
ffmpeg -y -stream_loop -1 -i <nicho>/<personaje>/clips/ULTIMO.mp4 \
  -t DEFICIT -vf "hflip,hue=h=15,scale=640:360" \
  -r 30000/1001 -video_track_timescale 11988 \
  -c:v libx264 -preset ultrafast -crf 28 -an tail.mp4

# 2. Strip audio del final.mp4
ffmpeg -y -i <personaje>_final.mp4 -an -c:v copy vonly.mp4

# 3. Concat video + tail
printf "file 'vonly.mp4'\nfile 'tail.mp4'" > concat_tail.txt
ffmpeg -y -f concat -safe 0 -i concat_tail.txt -c copy vfull.mp4

# 4. Remux con audio completo
ffmpeg -y -i vfull.mp4 -i <personaje>.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k \
  -t AUDIO_DUR <personaje>_final.mp4
```
⚠️ Sin `-video_track_timescale 11988` en paso 1, el concat produce duración corrupta (~4482s).

## PASO 12 — Pack de subida

⚠️ **ANTES de escribir el título, verificar si el personaje está vivo o muerto:**
- **Vivo → "Así es la lujosa vida de X"**
- **Muerto → "Así fue la lujosa vida de X"**
Buscar en el guion o en internet. Si hay duda, usar "es".


Crear `<nicho>/<personaje>/upload_pack.json`:
```json
{
  "titulo": "Así es/fue la lujosa vida de X — subtítulo",
  "descripcion": "...",
  "tags": ["tag1", "tag2"],
  "timestamps": ["0:00 — Intro", "..."],
  "prompt_miniatura": "...",
  "comentario_fijado": "...",
  "ficha_tecnica": {}
}
```

**Campo `comentario_fijado` — OBLIGATORIO para Arco 5 (Tragedia):**
Generar una pregunta que invite a recordar al protagonista o a compartir un momento que lo marcó como figura pública. Formato: pregunta corta + emoji. Ejemplos:
- "¿Cuál es tu recuerdo favorito de [nombre]? Déjalo en los comentarios 👇"
- "¿Recuerdas la primera vez que escuchaste a [nombre]? Cuéntanos 🎶"
- "¿Qué canción / película / momento de [nombre] nunca vas a olvidar? 💬"

Fijar este comentario en YouTube Studio inmediatamente después de subir el video.

## PASO 13 — Miniaturas ⚠️ NO BLOQUEA LA SUBIDA

**El usuario hace las miniaturas manual en YouTube Studio. NUNCA esperar la miniatura para subir.**

- Saltar este paso completamente y continuar al PASO 14 → PASO 15
- Si el usuario pide miniatura explícitamente, generarla DESPUÉS de subir o en paralelo
- No preguntar por miniatura antes de subir

## PASO 14 — metadata.json
Crear/actualizar `<nicho>/<personaje>/metadata.json`:
```json
{
  "titulo": "...",
  "descripcion": "...",
  "tags": [],
  "estado": "pendiente",
  "youtube_id": null,
  "youtube_url": null,
  "fecha_generacion": "YYYY-MM-DD",
  "fecha_subida": null,
  "canal": "NombreCanal",
  "personaje": "<personaje>",
  "nicho": "<nicho>",
  "privacidad": "private",
  "miniaturas": {"miniatura_1": "pendiente", "miniatura_2": "pendiente", "miniatura_3": "pendiente"},
  "pipeline": {
    "titulo": "completado", "guion": "completado", "audio": "completado",
    "subtitulos": "completado", "imagenes": "completado", "video": "completado",
    "miniaturas": "completado", "youtube": "pendiente"
  }
}
```

## PASO 15 — Subir a YouTube
```bash
# 1. Listar canales disponibles:
ls _jsonytapi/*.json | grep -v token | grep -v pickle
# 2. Mostrar lista numerada al usuario y esperar que elija
# 3. Subir (pasar SOLO el nombre del archivo, sin ruta — el script agrega _jsonytapi/ solo):
python3 youtube_upload.py <nicho>/<personaje>/ --headless --canal <Canal>.json --privacidad private
```
- `containsSyntheticMedia: True` activado automáticamente
- Token guardado en `_jsonytapi/tokens/<Canal>.pickle` — NUNCA borrar
- Después de subir: actualizar metadata.json con youtube_id, youtube_url, fecha_subida, estado=subido
- La miniatura se sube manual desde YouTube Studio — no esperar

---

## Dashboard visual
```bash
# SIEMPRE matar instancias viejas antes de arrancar:
pkill -f "python3 dashboard.py"; sleep 1
PYTHONUNBUFFERED=1 python3 dashboard.py > logs/dashboard.log 2>&1 &
```
- Aprobación de footage: `http://localhost:5001/aprobar/<nicho>/<personaje>/`
- Rechazo de clip: textarea editable solo tras clic en ✗ Rechazar
- NO hay rerun automático — el usuario genera desde la extensión VEO y avisa
- Auto-refresh cada 30 segundos

---

## Reglas críticas

### Guion
- ⛔ SIEMPRE preguntar el arco narrativo (lista 1–7) y esperar número ANTES de escribir el guion
- SIEMPRE leer `riqueza.md` antes de escribir el guion
- SIEMPRE abrir URLs de referencia antes de buscar o escribir
- NUNCA lanzar TTS sin validar longitud del guion con `validador_guion.py`

### Flow — reglas no negociables
- Flow genera IMÁGENES ESTÁTICAS (1 JPEG en mp4 de 0.04s) — NUNCA videos
- Descargar SIEMPRE con `yt-dlp --cookies-from-browser brave` — nunca curl
- Nombre: `flow_{seg_id:04d}_zp.mp4` — 4 dígitos siempre
- Zoompan: SIEMPRE `from zoompan_clip import make_zoompan` — NUNCA ffmpeg inline ni `z` incremental
- Image Prompt de Flow: clave `ia_prompt`, NO `prompt_or_query`
- `imagen_clips.py` y `prompts_single.py` están eliminados del pipeline — no correrlos
- render.py lee `_config/<nicho>.json` para saber el prefijo del clip — no hardcodear

### Dashboard ⚠️ OBLIGATORIO
- SIEMPRE matar dashboard viejo con `pkill -f "python3 dashboard.py"` antes de arrancar uno nuevo
- Después del harvester → SIEMPRE mostrar `http://localhost:5001/aprobar/<nicho>/<personaje>/`
- NO renderizar hasta que todos los clips estén aprobados
- Rechazo = marcar slot como rechazado → buscar clip YT de reemplazo
- Descarga de rechazados: por segment_id → yt-dlp → zoompan → metadata pendiente

### Subida
- NUNCA esperar la miniatura para subir — subir siempre al terminar render
- Pasar SOLO el nombre del archivo JSON al `--canal` (sin ruta, el script agrega `_jsonytapi/`)
- SIEMPRE `--privacidad private`
- SIEMPRE preguntar el canal antes de subir
- NUNCA borrar archivos `.pickle` de tokens OAuth

### General
- SIEMPRE usar `/opt/homebrew/bin/yt-dlp`
- SIEMPRE crear/actualizar `metadata.json`
- Pipeline 100% automático — monitorear cada proceso y lanzar el siguiente en cuanto termina
- Pausas obligatorias: (1) aprobar footage en dashboard, (2) elegir canal — el timeline NO requiere aprobación
- Si un proceso falla, leer el log con `grep -E "ERROR|Traceback|error" logs/<log>.log`
- Timeouts: clips 900s · TTS 300s · SRT 360s · imágenes 900s · render 3600s
- Formato run_timeout.sh: `bash run_timeout.sh <segundos> <etiqueta> <comando...>`

---

## Configurar canal nuevo (OAuth) — solo lo hace el usuario
1. console.cloud.google.com con el Gmail del canal nuevo
2. Crear proyecto → Activar YouTube Data API v3
3. Credenciales → OAuth 2.0 → Desktop app → descargar JSON
4. Pantalla de consentimiento: External + Test user = Gmail del canal
5. Guardar JSON en `jsonytapi/<NombreCanal>.json`
6. Primera subida: Claude captura la URL con `script -q` y se la envía al usuario
7. Usuario abre URL en Chrome con el Gmail del canal y autoriza
8. Token se guarda automáticamente en `jsonytapi/tokens/<NombreCanal>.pickle`
