# 📺 MANUAL DE GUIONES — CANAL DE YOUTUBE

> Este manual tiene lo COMÚN a todos los arcos. La apertura cinematográfica, el arco maestro y sus variantes y el banco de revelaciones están en `~/.claude/skills/pipeline/arcos/manual_riqueza.md` (solo arcos 1, 2 y 10). Lo técnico, en `riqueza_tecnico.md`.
## Sistema completo para producir guiones virales de biografías y lujo

---

## 1. DESCRIPCIÓN DEL CANAL

- **Nicho:** Cómo vivieron / cómo viven personajes famosos de la época de oro y celebridades actuales: su fortuna, mansiones, ranchos, propiedades, autos, amores y vida privada.
- **Público objetivo:** +50 años, México y Estados Unidos (hispano y latino).
- **Tono:** Pausado, emotivo, nostálgico, cálido. Nunca apresurado. El narrador es un acompañante que cuenta la historia con calma.
- **Idioma:** Español neutro, entendible en México y EE.UU.
- **Plataforma:** YouTube — videos narrados con TTS (Text-to-Speech), sin locución humana propia.

---

## 2. TIPO DE SUJETO — LEER LA URL PRIMERO

Antes de escribir una sola línea del guion, identificar si el sujeto es una persona, un dúo o un grupo:

| Tipo | Criterio | Enfoque del guion |
|---|---|---|
| **Persona** | Un solo individuo | Fortuna, vida, propiedades, drama personal — igual que siempre |
| **Dúo** | Dos personas que trabajan juntas (Las Jilguerillas, Pimpinela, Los Panchos) | Cuánto valían JUNTOS, cómo vivían cada uno, dinámica entre los dos |
| **Grupo** | Tres o más integrantes (Grupo Exterminador, Los Bukis, Bronco) | Cuánto generó el grupo como unidad, el integrante económicamente dominante lleva más peso pero siempre dentro del frame del grupo |

### Regla de la primera frase según tipo:
- Persona: "¿Cuánto valía realmente [Nombre]?..."
- Dúo: "¿Cuánto valían juntas [Nombre1] y [Nombre2]?..." o "¿Cuánto llegó a valer el dúo más querido de [país/género]?..."
- Grupo: "¿Cuánto llegó a valer [Grupo] en su mejor momento?..."

### Título según tipo:
- Persona fallecida: **Así fue la lujosa vida de [Nombre] — [tríada]**
- Persona viva: **Así es la lujosa vida de [Nombre] — [tríada]**
- Dúo/Grupo fallecido/disuelto: **Así fue la lujosa vida de [Nombre del grupo] — [tríada]**
- Dúo/Grupo activo: **Así es la lujosa vida de [Nombre del grupo] — [tríada]**

---

## 2b. BANCO DE FÓRMULAS DE TÍTULO — ROTATIVAS (anti-desmonetización)

### OPCIÓN A — Canal referente (recomendada)
Antes de elegir fórmula, correr el analizador de canal referente para detectar patrones virales actuales:
```bash
python3 /Users/anyelocuesta/Downloads/Canales/fetch_titulos_referente.py "<url_canal_referente>"
```
Con los patrones detectados, generar 10+ títulos originales para el personaje. El usuario elige uno.
Registrar como `titulo_formula: "REF-[canal]"` en historial.

### OPCIÓN B — Fórmulas fijas T1–T5

### ⛔ REGLA DURA
"Repeated titles" es el patrón más penalizado (30% de canales caídos). El problema no es el nombre del personaje — es que todos los títulos del canal tienen la misma estructura. YouTube detecta el patrón de título igual que detecta el patrón de audio.

**Nunca usar la misma fórmula dos videos seguidos.** Consultar el historial antes de elegir:
```bash
python3 /Users/anyelocuesta/Downloads/Canales/historial.py siguiente --canal <nicho> --campo titulo
```
Registrar en `metadata.json` como `"titulo_formula": "T1"` (o T2–T5).

---

#### FÓRMULA T1 — "Así fue/es la vida" (la clásica del canal)
> **Así fue/es la lujosa vida de [Nombre] — [tríada extraída del guion]**

- Fallecido: *Así fue* / Vivo: *Así es*
- La tríada son los 3 momentos más icónicos del guion en 4–6 palabras
- Ejemplos: "el gol, la droga y la redención" / "la fama, el exilio y el regreso"
- Límite: 100 caracteres

---

#### FÓRMULA T2 — "¿Cuánto valía?" (pregunta + dato sorprendente)
> **¿Cuánto valía realmente [Nombre]? — [dato que contradice la imagen pública]**

- Funciona mejor cuando hay una cifra de fortuna sorprendente o poco conocida
- El dato después del — debe ser concreto, no vago ("la fortuna que nadie imaginó" ❌ / "los 40 millones que nadie contó" ✅)
- Ejemplos: "¿Cuánto valía realmente Lola Beltrán? — los ranchos, los autos y la deuda que nadie vio"

---

#### FÓRMULA T3 — "Lo que nadie contó" (el secreto)
> **[Nombre]: lo que nadie contó sobre [aspecto sorprendente de su vida]**

- Funciona mejor cuando hay una revelación de vida personal, una pérdida económica oculta o una contradicción irresistible
- El "aspecto sorprendente" debe poder verificarse — no inventar
- Ejemplos: "Cantinflas: lo que nadie contó sobre la fortuna que sus hijos nunca recibieron"

---

#### FÓRMULA T4 — "De [origen] a [cima]" (el contraste)
> **[Nombre]: de [origen humilde concreto] a [cima concreta] — [dato que lo hace único]**

- Funciona mejor cuando los orígenes del personaje son muy contrastantes con su cima
- Ambos extremos deben ser concretos — ciudad, oficio, cifra, fecha
- Ejemplos: "Pedro Infante: de carpintero en Mazatlán a la mansión más cara del cine mexicano"

---

#### FÓRMULA T5 — "La verdad sobre" (la revelación directa)
> **La verdad sobre [Nombre]: [revelación central del guion en 6–10 palabras]**

- Funciona mejor cuando el video responde una pregunta que el público lleva años haciéndose
- La revelación debe ser la CONTRADICCIÓN IRRESISTIBLE del Bloque 8
- Ejemplos: "La verdad sobre Vicente Fernández: el rancho que nunca fue del todo suyo"

---

### Reglas generales del título (aplican a todas las fórmulas)
- Límite: 100 caracteres (límite de YouTube) — medir con `echo -n "título" | wc -c`
- El nombre del personaje siempre en su forma más conocida — no usar nombre completo si el artístico es más famoso
- No usar mayúsculas en todo el título — solo la primera letra y nombres propios
- No usar emojis ni símbolos especiales — YouTube los indexa mal en búsqueda hispana

---

## 3. LONGITUD Y MEDICIÓN

| Parámetro | Valor |
|---|---|
| Duración objetivo | 27–28 minutos (NO menos) |
| Caracteres objetivo | 24,500 – 25,500 |
| Rango seguro | Apuntar a ~25,000–25,500 para no bajar de 27 min |
| Velocidad TTS del canal | ≈ 900 caracteres por minuto |
| Herramienta de medición | wc -m archivo.txt — SIEMPRE medir, NUNCA estimar |

NUNCA entregar un guion sin medirlo primero con wc -m.

---

## 4. EL HOOK (GANCHO DE APERTURA)

### ⛔ REGLA DURA ANTI-DESMONETIZACIÓN — BANCO DE HOOKS ROTATIVOS

YouTube penaliza "repeated hooks and intros" (16% de canales caídos). El problema no es el contenido del hook — es que todos los videos del canal abren con el mismo patrón de apertura. La solución es rotar entre 5 tipos radicalmente distintos.

**Antes de escribir el hook**, consultar `metadata.json` del último video del canal:
```bash
cat <nicho>/<ultimo_personaje>/metadata.json | grep hook_tipo
```
Elegir un tipo DIFERENTE al del video anterior. Registrar el elegido en `metadata.json` del video actual como `"hook_tipo": "X"` antes de continuar.

**Nunca repetir el mismo tipo dos videos seguidos en el mismo canal.**

---

#### TIPO A — Escena de diálogo (dos personas hablan)
El espectador entra en medio de una conversación real o reconstruida. El nombre del personaje NO aparece en las primeras 3 frases.

> "—¿Y si te digo que tenemos el dinero para comprarlo todo?
> —¿Todo?
> —Todo.
> Esa conversación ocurrió en [ciudad], [año]. Ninguno de los dos hombres en esa habitación imaginaba lo que vendría después."

**Cuándo usar:** cuando el personaje tiene un socio, una rivalidad, una negociación o una traición documentada. Funciona especialmente en Arco 6 y Arco 8, pero también en Arco 1 cuando hay conflicto económico.

---

#### TIPO B — Dato estadístico brutal (el número que desafía lo que el espectador cree)
Abrir con una cifra tan concreta y sorprendente que el espectador no puede no procesar.

> "Ciento cuarenta y siete millones de pesos. Eso es lo que [Nombre] ganó en un solo año — el mismo año en que declaró ante el fisco que sus ingresos eran de ochenta mil."

**Cuándo usar:** cuando hay una cifra de fortuna, deuda, ganancia o pérdida que contrasta fuertemente con la imagen pública del personaje. Funciona mejor cuando el contraste es numérico y verificable.

---

#### TIPO C — Pregunta directa (el narrador habla de frente al espectador)
Sin introducción, sin escena previa. El narrador interpela al espectador como si lo conociera.

> "¿Sabías que [Nombre] nunca fue dueño de la casa en la que vivió veinte años? Mucha gente lo sabe. Muy poca sabe por qué."

**Cuándo usar:** cuando el personaje es muy conocido por el público objetivo y hay un dato sorpresivo que contradice lo que todos dan por hecho. Funciona mejor en personas icónicas del cine o la música donde el espectador cree que ya sabe todo.

---

#### TIPO D — Contraste temporal (entonces y ahora, cortado)
Dos imágenes en contraste directo, sin transición explicativa. El espectador une los puntos.

> "[Ciudad], [año]. [Nombre] no tenía para el autobús.
> [Ciudad], [año + 15]. Su rancho en [lugar] tenía piscina climatizada, dos helipuertos y un zoológico privado con [animal específico].
> Lo que pasó entre esas dos fechas es lo que muy poca gente conoce en detalle."

**Cuándo usar:** cuando hay un cambio de vida dramático y verificable — de la pobreza a la riqueza, de la fama al olvido, del éxito al escándalo. El contraste debe poder expresarse en dos imágenes concretas.

---

#### TIPO E — Anécdota inesperada (historia corta y específica que nadie conoce)
Una historia pequeña, con nombre propio, lugar y detalle sensorial. No es un gran logro — es un momento que revela algo esencial del personaje.

> "En [año], [Nombre] fue a recoger su [premio/pago/cosa concreta] a [lugar específico]. Cuando abrió el sobre, había [dato inesperado]. No dijo nada. Lo guardó en el bolsillo y se fue caminando."

**Cuándo usar:** cuando hay un dato de investigación propio o poco conocido, especialmente algo que no aparece en el video de referencia. Es el hook más difícil de escribir pero el que más diferencia al canal porque nadie más lo tiene.

---

#### Registro obligatorio en metadata.json
Después de elegir el tipo, agregar al `metadata.json` del video:
```json
"hook_tipo": "A",
"hook_tipo_descripcion": "Escena de diálogo — conversación entre [Nombre] y su representante"
```
El dashboard lee este campo para mostrar historial de hooks por canal y detectar repeticiones.

---

---

### ⛔ REGLA DURA — ANATOMÍA DEL GANCHO (6 trabajos en 30 segundos)

**Fuente: "El Gancho — Fundamentos" (Growth & Discovery en YouTube)**

Todo hook cumple 6 trabajos en este orden exacto. No son opcionales:

| Tiempo | Trabajo | Qué hace |
|--------|---------|----------|
| 0–3 s | **CONFIRMAR** | Repetir UN elemento del título — no la frase completa. «Sí, es el video que pensabas.» |
| 3–10 s | **ABRIR** | Instalar la tensión. Este es el corazón del gancho. Escena o dato concreto. |
| 5–15 s | **PONER EN JUEGO** | Qué se gana o se pierde. Acá va el gatillo emocional (ver tabla abajo). |
| 10–20 s | **PROMETER** | Qué se lleva concretamente el espectador si se queda. |
| Antes de 30 s | **MOSTRAR POR QUÉ NOSOTROS** | No un currículum — una demostración: «tenemos el video, tenemos el audio, tenemos el testigo». |
| A los 30 s | **ENTREGAR ALGO** | Si todavía no recibió nada concreto, la promesa empieza a oler mal. |

**El error más común: hacer el trabajo 1 (confirmar) cinco veces seguidas.**

---

### Los 8 gatillos emocionales — elegir UNO por hook

La curiosidad abre la puerta. La emoción hace que el espectador pase. El gatillo se coloca en el trabajo "PONER EN JUEGO" (5–15 s):

| Gatillo | Qué dispara | Frase ejemplo |
|---------|------------|---------------|
| **Pérdida** | Lo que ya está perdiendo sin saberlo | «Cada vez que te cambian las góndolas, gastás 20% más sin darte cuenta.» |
| **Injusticia** | Algo está mal y alguien se beneficia | «Es legal. Y por eso es peor.» |
| **Asombro** | Algo que no debería ser posible | «Lo aplastás y vuelve solo a su forma.» |
| **Error propio** | Lo hiciste mal y no lo sabías | «Lo hice durante seis años. Estaba equivocado.» |
| **Pertenencia** | Esto es para los que son como el espectador | «Si tenés menos de mil suscriptores, este video no te sirve.» |
| **Lo que no se dice** | Información de adentro | «Esto lo sabe todo el que trabajó ahí. Nadie lo dice afuera.» |
| **Alivio** | No era tu culpa | «No es que seas desordenado. El sistema está diseñado así.» |
| **Esperanza concreta** | Se arregla, y muestro cómo | «Se soluciona en veinte minutos y no hay que comprar nada.» |

**El gatillo más fuerte: PÉRDIDA.** Perder duele más que ganar lo mismo. Reformular hacia pérdida siempre que sea honesto:
- ❌ «Cómo ahorrar diez horas por semana» → ✅ «Estás perdiendo diez horas por semana y no te diste cuenta.»

---

### Las 3 formas de matar la curiosidad

1. **Muy vago** — «No vas a creer lo que pasó» — no puede imaginar nada, es lo mismo que trivia.
2. **Muy explícito** — «Te explico que te cambian las góndolas para que camines más» — ya está contestado. Se va.
3. **Sin apuestas** — «¿Sabías que los supermercados cambian los productos de lugar?» — dato curioso, se comparte y se olvida. No hay nada del espectador en juego.

**El test del gancho:** leerlo a alguien y preguntarle «¿qué creés que va a pasar?». Si no puede arriesgar nada → muy vago. Si acierta seguro → muy explícito.

---

### ⛔ PALABRAS PROHIBIDAS EN EL HOOK

Eliminar siempre. Los hechos generan los adjetivos — nunca al revés:

❌ `increíble · impactante · brutal · loquísimo · alucinante · tremendo · fascinante · sorprendente · épico · extraordinario`

Reemplazar con: **un número · un objeto · una hora · algo que alguien dijo · algo que se puede ver**

**DECLARAR** ❌ vs **MOSTRAR** ✅:
- ❌ «Fue una situación increíble, realmente impactante. No lo podíamos creer.»
- ✅ «Nadie habló durante veinte segundos. Después alguien se rió, pero mal.»

---

### La escalera de la especificidad — el gancho vive en el nivel 4 y 5

Cada escalón agrega un dato. Los hooks malos se quedan en el 2:

1. Vago — «Perdió plata.»
2. + el cómo — «Perdió plata contratando mal.»
3. + a quién — «Perdió plata contratando mal a un editor.»
4. ✅ + cuánto y qué pasó — «Perdió catorce mil dólares contratando mal a un editor que entregó dos videos en tres meses.»
5. ✅✅ + el detalle — «Perdió catorce mil dólares contratando mal a un editor que entregó dos videos en tres meses. El segundo llegó un martes a las 3:40 de la mañana, con el audio medio segundo adelantado.»

---

### Escena, no resumen — cómo abrir con historia

Lo mínimo para que algo sea una historia: **alguien + quiere algo + algo se lo impide**.

Sin obstáculo → es un hecho, no una historia. La audiencia no tiene nada que resolver.

Fórmula de apertura con escena (4 datos, 20 segundos):
1. **Lugar y año** — anclan la escena físicamente
2. **Persona y acción** — alguien concreto haciendo algo concreto
3. **Cortar la escena a propósito** — interrumpir antes de resolver la tensión
4. **La explicación viene después** — primero la rareza, después el porqué

Ejemplo (Johnny Harris):
> «Miami, 1973. Un ejecutivo de un banco de las Bahamas está volando para ir a una cita. —Esperá — mejor dejo que lo cuente Adam, mi productor, que estuvo tres meses investigando esto.»

---

### Estructura de bucles — máximo dos deudas abiertas

Abrir un bucle → cerrarlo → abrir el siguiente. Nunca más de dos deudas abiertas al mismo tiempo.

- ✅ **Cadena**: abrir un bucle, cerrarlo, abrir el siguiente. Funciona.
- ❌ **Racimo**: abrir cinco cosas al principio y no cerrar ninguna. Deja de ser intriga, pasa a ser desorden.

Los bucles se cierran de forma audible: «Y volviendo a Miami, 1973…». El espectador tiene que darse cuenta de que le estás pagando.

---

### Pero / Por lo tanto — no «Y entonces»

Entre dos momentos del guion, si se puede poner «y entonces», la historia está muerta. Cada momento tiene que ir unido al anterior por **«pero»** o **«por lo tanto»**:

- ❌ «Probé la primera herramienta. Y entonces probé la segunda. Y entonces la tercera.»
- ✅ «Probé la primera y funcionó. **Pero** al exportar me borró el archivo. **Por lo tanto** busqué otra. **Pero** las que no usan ese formato salen diez veces más caras.»

Cada «pero» es un gancho en miniatura. Así el guion entero sigue generando tensión después del minuto uno.

---

### MOVIMIENTO 5 — SIN PEDIDO EN EL ARRANQUE (cambiado 2026-12-22, guía Sen6 de CTA)

Después de las semillas se arranca la biografía directo. **Nada de "suscríbete, dale like, comparte y campanita":** se pide antes
de dar, todo junto y sin razón. Los pedidos van así, uno por momento y con palabras distintas en cada video:

1. **Tras la primera revelación cumplida:** una pregunta fácil de contestar ("¿Cuál le habrías quitado: la casa o los autos? Escribe una palabra").
2. **En la segunda mitad, tras cumplir lo que promete el título:** la suscripción, sola y con un motivo concreto del canal.
3. **Cierre:** sin despedida. Frase que confirma, lo que queda abierto, y UN video que lo resuelve (si ya existe en el canal; si no, una pregunta).

Cada pedido va justo después de un giro, nunca en medio de un relato.

⚡ **REGLA DE RETENCIÓN (datos reales del canal, se mantiene):** dentro de los primeros 60 segundos el espectador recibe UN dato
concreto e impactante (cifra, fecha, hecho verificable), no preguntas retóricas solas. Ningún pedido antes de ese dato.

---

## 4a. PASO 2a — REGLA DE TRANSFORMACIÓN MÍNIMA (obligatorio antes de escribir)

### El problema
El pipeline arranca leyendo el transcript del video de referencia. Si el guion resultante usa los mismos datos en el mismo orden sin agregar fuentes externas, YouTube lo detecta como "minimal transformation" — el 18% de canales caídos en noviembre 2026.

### La regla
**Al menos 3 bloques del guion deben contener información que el video de referencia NO menciona.** No basta con reescribir con otras palabras — debe ser un dato diferente, una fuente diferente o un ángulo diferente.

### Cómo verificarlo ANTES de escribir

Leer el transcript del video de referencia y anotar en la cabecera del .txt:

```
[TRANSFORMACION]
Bloque con dato nuevo 1: Bloque ___ — [qué agrega que no está en el referencia]
Bloque con dato nuevo 2: Bloque ___ — [qué agrega]
Bloque con dato nuevo 3: Bloque ___ — [qué agrega]
Fuente de los datos nuevos: búsqueda web / Wikipedia / Google Trends / comentarios YT
[/TRANSFORMACION]
```

Este bloque se elimina en el PASO 4 junto con [EDITORIAL] y [TRENDS].

### Las 5 fuentes de contenido original válidas

| Fuente | Cómo se usa |
|---|---|
| **Búsqueda web** | Datos de fortuna, propiedades, relaciones que no aparecen en el video de referencia |
| **Wikipedia** | Fechas, lugares, nombre completo, discografía, filmografía — contrastar con el transcript |
| **Google Trends / People Also Ask** | Preguntas del público que el video de referencia no responde (ya cubierto en PASO 2b) |
| **Comentarios del video de referencia** | Datos que la audiencia menciona que el video no cubre — oro puro |
| **Otros videos del mismo personaje** | Datos de un video diferente que el video de referencia no tocó |

### Qué NO cuenta como transformación

- Reescribir la misma frase con sinónimos
- Cambiar el orden de los párrafos dentro del mismo bloque
- Agregar adjetivos o descripciones poéticas a un dato ya presente
- Extender con relleno una anécdota que ya estaba en el transcript

### Checklist de verificación (antes de escribir una sola línea)

```
[ ] Leí el transcript completo del video de referencia
[ ] Identifiqué los datos que SÍ están en el transcript
[ ] Encontré al menos 3 datos que NO están en el transcript para agregar
[ ] Anoté el [TRANSFORMACION] en la cabecera del .txt
[ ] Al menos 1 de los 3 datos nuevos viene de búsqueda web (no de memoria)
```

⛔ Si no puedes encontrar 3 datos nuevos en 10 minutos de búsqueda → buscar en los comentarios del video de referencia o en un segundo video del mismo personaje. Nunca arrancar el guion sin los 3 datos nuevos identificados.

---

## 4b. PASO 2b — GOOGLE TRENDS (obligatorio antes de escribir el guion)

Este paso va DESPUÉS de elegir el arco narrativo y ANTES de escribir una sola línea del guion. No bloquea el pipeline — si no encuentras preguntas útiles en 5 minutos, continúas igual.

### Qué buscar

Abrir en el browser: `https://trends.google.com/trends/explore?q=<nombre+del+personaje>&geo=US-TX,MX`

Revisar dos secciones:
1. **"Consultas relacionadas" → filtrar por "En aumento"** — preguntas que la gente busca ahora y que tienen poca competencia
2. **"Temas relacionados" → filtrar por "En aumento"** — ángulos que están ganando tracción esta semana

### Criterio de selección

Elegir 1–2 preguntas que cumplan las tres condiciones:
- El video de referencia **no las responde bien** (o no las menciona)
- Tienen un dato concreto verificable como respuesta (no es especulación)
- Son preguntas que el público objetivo (+50, México/EE.UU.) genuinamente no sabe responder

⛔ Si la pregunta no tiene respuesta con dato concreto → descartarla. No usar preguntas que solo se pueden responder con "nadie lo sabe" o con rumores.

### Dónde van en el guion

Las preguntas seleccionadas se convierten en el contenido de los bloques `[EDITORIAL]`:

| Pregunta de Trends | Posición en el guion |
|---|---|
| Primera pregunta (la más fuerte) | [EDITORIAL] posición 2 — Bloque 6 o 7 (mitad del video, el punto más frío de retención) |
| Segunda pregunta (si existe) | [EDITORIAL] posición 3 — Bloque 8 (antes del cierre) |

La lógica: el espectador que llegó buscando esa pregunta en Google llega al minuto 15 del video y la escucha respondida con datos reales → retención máxima en el momento más crítico.

### Formato de registro

Antes de escribir el guion, anotar en el .txt (fuera del guion, en la cabecera del archivo) las preguntas elegidas:

```
[TRENDS]
Pregunta 1: ¿Por qué [Nombre] no dejó herencia?
Respuesta con dato: [dato verificado]
Posición: EDITORIAL-2 / Bloque 7

Pregunta 2: ¿Con quién vivía [Nombre] al final de su vida?
Respuesta con dato: [dato verificado]
Posición: EDITORIAL-3 / Bloque 8
[/TRENDS]
```

El limpiador de metadata del PASO 4 elimina estos bloques `[TRENDS]` junto con `[EDITORIAL]` y `[ARCO]` antes de enviar al TTS.

### Qué pasa si Trends no muestra nada útil

Dos alternativas en orden de prioridad:
1. **Google "People Also Ask"** — buscar el nombre del personaje en Google y ver las preguntas del bloque "La gente también pregunta". Son las más buscadas realmente.
2. **YouTube comments del video de referencia** — leer los 20 primeros comentarios. Las preguntas que hace la audiencia ahí son exactamente lo que Trends también va a mostrar, pero en tiempo real.

Si ninguna alternativa da preguntas útiles en 5 minutos → continuar sin el paso 2b. No es obligatorio cuando no hay material.

### Por qué esto protege contra desmonetización

YouTube clasifica el contenido según si "satisface la intención de búsqueda". Un video que responde una pregunta real de Trends con datos concretos recibe la señal de "contenido original que aporta valor" — lo opuesto al "generic recap format" que está siendo penalizado. La pregunta de Trends no va solo en el título: va respondida con datos en el cuerpo del guion. Eso es lo que marca la diferencia.

---

## 6. FÓRMULA GANADORA DE RETENCIÓN

Validada con datos reales: el guion de Miguel Aceves Mejía logró 13 minutos de retención promedio.

### Los 15 elementos que retienen (9 originales + 6 de canal documental):

1. HOOK MULTI-ANZUELO: Fortuna primero + 4-5 preguntas-loop distintas.

2. REVELACIÓN DE CHOQUE temprana (primeros 3–4 min):
   Un dato imposible o contrastante. Ejemplos:
   - "La voz más hermosa de México era de un tartamudo"
   - "Abandonó el programa más visto del mundo en plena cima"
   - "A solo 3 minutos de morir sobre el ring"

3. PAYOFFS DIFERIDOS: Prometer fortuna/secreto al inicio y resolverlos tarde.
   Frases: "Como veremos más adelante...", "Ya llegaremos a eso...", "En un momento te cuento por qué..."

4. ARCO DE SUPERACIÓN: De la pobreza/humildad a la cima. Clave para el público +50.

5. CONFLICTO ENTRE CELEBRIDADES: Real y atribuido. Muy adictivo.
   Ejemplos: pleito con María Félix, rivalidad Cien Caras vs Rayo Junior, romance secreto con Julio Iglesias.

6. CLÍMAX EMOCIONAL CON CONTRASTE:
   - El pueblo lo amó / la industria lo abandonó
   - La fama total / la soledad total
   - La gloria en pantalla / el dolor oculto en casa

7. ESCENAS VISUALES FUERTES (aptas para b-roll):
   Narrar escenas que se puedan ilustrar: un entierro, una arena llena, un ring, un cementerio a medianoche.

8. RE-GANCHOS CADA 2–3 MINUTOS — usar FUNCIONES, no frases comodín:
   Las frases genéricas de la lista de abajo están gastadas y delatan guion de IA. Usar la FUNCIÓN correspondiente con datos concretos del personaje:

   | Función | Cuándo | Cómo escribirla (con datos, nunca genérica) |
   |---|---|---|
   | **renovar-la-promesa** | Min 1–2 y mitad del video | Nombrar lo concreto que falta ("todavía no llegamos al rancho que nadie vio") — nunca "lo mejor viene ahora" |
   | **subir-la-apuesta** | Cambio de bloque grande (~cada 3–5 min) | Mostrar la escalada con el dato: "eso eran 28 giras; ahora vienen los 200 millones" |
   | **pregunta-puente** | Cierre de cada bloque | La pregunta sale del dato recién dado, no de una fórmula ("si llegó a tanto, ¿qué hizo con ese dinero?") |
   | **giro** | Al menos uno por tercio | Dejar que el dato haga el giro — sin prólogo ("y aquí es donde todo cambió") |
   | **cabo-suelto** | Plantar en primer 10%, pagar entre 40% y el final | Plantar como dato concreto ("guardá esta fecha: 1968") y cobrar con las mismas palabras |

   ⛔ FRASES PROHIBIDAS (gastadas — si aparecen, reescribir con función + dato concreto):
   - ~~"Pero lo que descubrió después fue aún más impactante"~~
   - ~~"Presta atención a esto, porque aquí viene lo increíble"~~
   - ~~"Y aquí es donde su historia da un giro que nadie esperaba"~~
   - ~~"Pero lo verdaderamente asombroso está por venir"~~
   - ~~"Lo más importante todavía estaba por llegar"~~
   - ~~"Y todavía hay algo más"~~
   - ~~"Pero eso no es lo peor"~~

   Cerrar cada bloque apuntando al siguiente con la pregunta-puente o el cabo suelto — NUNCA en plano.

9. CODA DE REDENCIÓN + CTA CON PREGUNTA:
   - Después del clímax triste, terminar con el legado, los homenajes, la paz final.
   - El CTA siempre cierra con una pregunta directa para disparar comentarios.
   - Ejemplo: "¿Cuál de sus canciones es la que más te llegó al corazón?"

---

### 🆕 ELEMENTOS DE RETENCIÓN — TÉCNICAS DE CANAL DOCUMENTAL

10. NARRADOR CON IDENTIDAD FIJA:
    El narrador de riqueza es un acompañante cálido, pero debe tener frases características propias que se repitan en cada video — como una firma que el espectador reconoce y espera.
    Frases características del canal (usar en todos los videos):
    - *"Lo que muy poca gente sabe es que..."*
    - *"Aquí es donde la historia de [Nombre] se pone interesante."*
    - *"Los números hablan, pero lo que hay detrás de ellos habla más fuerte."*
    - *"Y eso, como veremos en un momento, lo cambió todo."*
    Nunca variar el tono base: siempre cálido, pausado, nunca condescendiente.

11. LENGUAJE DE INVESTIGACIÓN para datos sensibles:
    En vez de solo "se estima" o "según reportes", usar frases que suenen a investigación periodística sin inventar fuentes.
    - ❌ *"se dice que tenía una mansión"*
    - ✅ *"según registros de la época, la propiedad estaba valuada en..."*
    - ✅ *"contratos que circularon en la prensa de aquel año confirman que..."*
    - ✅ *"personas cercanas a su círculo describieron en entrevistas que..."*
    Esto eleva el tono de chisme a investigación — retiene al público adulto que no confía en el chisme pero sí en "documentos".

12. SECRETO COMO MOTOR EN LA SEGUNDA MITAD:
    El BEAT 8 (conflicto/revelación) suele ser predecible. Para videos donde el personaje tiene un secreto real: prometérselo al espectador en el hook y no revelarlo hasta los últimos 5–7 minutos.
    Técnica: mencionar el secreto de forma críptica en el minuto 2, luego decir *"Eso lo entenderemos mejor cuando lleguemos al capítulo más oscuro de su historia"* — y no volver a él hasta casi el final.
    Aplica especialmente en: divorcios misteriosos, fortunas que desaparecieron, hijos desconocidos, retiros abruptos.

13. CIERRE SIN REDENCIÓN cuando el personaje no la merece:
    La coda de redención no es obligatoria. Para personajes que traicionaron, robaron o abandonaron — terminar sin redención genera más comentarios de debate que el cierre cálido habitual.
    Ejemplo de cierre sin redención: *"Hoy vive en [lugar]. No ha dado entrevistas en [N] años. Algunos dicen que encontró paz. Los que lo conocieron de cerca dicen otra cosa."*
    Usar en: máximo 1 de cada 4 videos — mantener variedad.

14. FECHAS Y LUGARES ULTRA ESPECÍFICOS en todo el guion:
    Cada dato de propiedad, cada momento biográfico, debe tener año y lugar concreto.
    - ❌ *"una mansión en las afueras de la ciudad"*
    - ✅ *"una propiedad en Tlalpan, registrada en 1971 a nombre de su hermano"*
    - ❌ *"en sus años de mayor éxito"*
    - ✅ *"entre 1968 y 1974, cuando el peso todavía valía algo"*
    El público +50 reconoce esas épocas y esos lugares — activa la memoria personal, que es la forma más fuerte de retención emocional.

15. CIERRE AMBIGUO + PREGUNTA DE DEBATE (variante del CTA):
    Alternar entre el CTA nostálgico habitual y un cierre que deje al espectador en duda y lo obligue a opinar.
    - CTA nostálgico (habitual): *"¿Cuál de sus canciones es la que más te llegó al corazón?"*
    - CTA de debate (variante): *"¿Crees que tomó la decisión correcta al final?"* / *"¿Lo habrías perdonado?"*
    El CTA de debate genera más comentarios largos — mejor señal para el algoritmo.

---

### 🆕 TÉCNICAS VIRALES — VALIDADAS CON 1.4M VISTAS EN UNA SEMANA

16. OBJETO-SÍMBOLO CON BOOKENDING:
    Antes de escribir, elegir un objeto cotidiano con nombre propio que el personaje usaba en su vida real (un apodo para el dinero, un sombrero que regalaba, una frase que decía en casa). Nombrarlo en las primeras 3 líneas del guion de forma enigmática — sin explicar qué significa todavía. El último párrafo del cierre vuelve exactamente a ese objeto, con el significado completamente transformado por todo lo que el espectador ya sabe.

    Cómo ejecutarlo:
    - **Apertura:** el objeto aparece sin contexto ("Eso era lo que [Nombre] llamaba [X].") — el espectador no entiende aún.
    - **Cuerpo:** el objeto se menciona 1-2 veces más como detalle biográfico real.
    - **Cierre:** se vuelve a él con la misma imagen del principio, resignificada por el arco completo.

    Ejemplo de referencia: "Los tamales" (Ramón Valdés llamaba así a los dólares de las giras). El video abre con esa frase, cierra con exactamente esa frase — pero al final el espectador ya sabe que esos tamales no alcanzaron para nada.

    Resultado: el espectador que no llegó al final no entendió el video. Retención forzada.

---

17. LA PREGUNTA MAESTRA ÚNICA:
    Antes de escribir el guion, formular UNA sola pregunta que lo estructure todo. No es una pregunta del hook — es la pregunta que justifica la existencia del video. Debe formularse en el primer minuto y no responderse hasta el Bloque 8 o el cierre.

    Cómo elegirla: tiene que ser una pregunta que el espectador lleva años sin respuesta sin saberlo. No "¿cuánto ganaba?" sino "¿qué quedó de todo eso cuando murió?". No "¿cómo fue su vida?" sino "¿por qué lo abandonaron todos al final?".

    Reglas:
    - Una sola pregunta, no dos ni tres.
    - Debe poder responderse con un dato concreto (no con "fue muy feliz").
    - La respuesta debe sorprender o contradecir lo que el espectador esperaba.
    - Se enuncia textualmente en el hook: *"Esa es la pregunta que este video va a responder."*
    - No se responde parcialmente en el cuerpo — el espectador debe esperar hasta casi el final.

    Diferencia con las preguntas del Movimiento 2: las preguntas del hook son múltiples anzuelos parciales. La pregunta maestra es el eje narrativo completo. Ambas coexisten — las preguntas del Movimiento 2 retienen en el medio, la pregunta maestra retiene hasta el final.

---

18. INVENTARIO PROMETIDO CON LISTA NOMBRADA:
    En el primer tercio del guion (entre el Bloque 2 y 3), después de haber establecido el patrimonio del personaje, dar una lista de exactamente 3 ítems concretos con nombres propios y decirle al espectador que los guarde. Al Bloque 8 o en el cierre, revisarlos uno por uno.

    Fórmula exacta:
    > *"Guardá estas tres cosas: [ítem 1], [ítem 2] y [ítem 3]. Cuando lleguemos al final de su vida, vamos a volver a buscarlas."*

    Reglas:
    - Los 3 ítems deben ser objetos o elementos concretos del patrimonio, no conceptos ("la mansión de Coyoacán", "el auto que nadie vio manejar", "los dólares de las giras").
    - Al cobrar la lista, nombrarlos en el mismo orden: "¿Se acuerdan de [ítem 1]? Acá está lo que pasó."
    - Al menos uno de los tres debe tener una respuesta sorprendente o triste — que contradiga lo que el espectador esperaba.

    Por qué funciona: el espectador siente que tiene una tarea activa (recordar 3 cosas), no solo esperar algo vago. Eso activa atención sostenida y no navegación pasiva.

    Se combina perfectamente con el Objeto-símbolo (técnica 16): uno de los 3 ítems puede ser el objeto-símbolo que ya nombraste en la apertura.

---

19. MICROPREGUNTAS DE DEBATE MID-VIDEO:
    Insertar 1-2 preguntas de decisión concreta en el cuerpo del guion, entre el Bloque 4 y el Bloque 7. No son el CTA del final — son preguntas que activan el debate en plena narración, cuando el espectador ya tiene contexto suficiente para opinar.

    Cómo escribirlas:
    - Siempre sobre una decisión concreta que el personaje tomó: irse, quedarse, perdonar, rechazar una oferta.
    - Pedir la opinión con una pregunta de dos lados: *"¿Hizo bien [Nombre] en [decisión]? Dejalo en los comentarios."*
    - Nunca sobre la carrera o la música — siempre sobre decisiones de vida (una ruptura, un retiro, una traición, rechazar dinero).
    - Máximo 2 por guion — más interrumpe el flujo.

    Dónde ubicarlas:
    - Primera: en el Bloque 4-5, justo después del momento de mayor éxito del personaje.
    - Segunda (opcional): en el Bloque 6-7, justo antes del conflicto o caída.

    Ejemplo de referencia: "¿Ramón tenía razón en irse o debería haberse quedado? Dejalo en los comentarios." — aparece a mitad del video, no al final. Genera debate antes de que el espectador decida si termina de ver o no.

    Resultado: comentarios llegan mientras el video todavía está en reproducción — señal muy fuerte para el algoritmo de YouTube.

---

## 7. REGLAS DE ENTREGA DEL GUION

| Regla | Descripción |
|---|---|
| Formato de entrega | Texto limpio dentro de un bloque de código. Solo se copia la narración. |
| Sin etiquetas de metadata | Nada de [música], títulos de bloque, comentarios ni [VERIFICAR] dentro del texto. |
| Etiquetas emocionales AI33 | SÍ se incluyen — son narración, no metadata. Ver sección 7b. |
| Listo para TTS | Al copiar el bloque de código, se pega directo al sintetizador de voz. |
| Separación de bloques | Solo saltos de línea / párrafos. Nada que haya que borrar. |
| Fuera del bloque | Las opciones de título, las cifras a verificar y el conteo de caracteres van FUERA del bloque. |

---

## 7b. ETIQUETAS EMOCIONALES AI33 — REGLA OBLIGATORIA EN TODOS LOS ARCOS

El motor TTS de AI33 acepta etiquetas emocionales que modifican el tono de la voz. **Deben insertarse en el guion al escribirlo**, no después.

### Lista completa de etiquetas disponibles

| Etiqueta | Emoción | Cuándo usarla en farándula |
|---|---|---|
| `[affection]` | Ternura, afecto | Infancia, familia, orígenes humildes, momentos tiernos |
| `[amusement]` | Diversión, ironía | Contrastes inesperados, anécdotas graciosas |
| `[anger]` | Enojo, indignación | Traiciones, estafas, injusticias, escándalos |
| `[awe]` | Asombro | Cifras de riqueza, logros históricos, revelaciones impactantes |
| `[confusion]` | Confusión | Contradicciones, algo que no tiene sentido |
| `[contempt]` | Desprecio | Crítica de comportamiento repudiable |
| `[curiosity]` | Curiosidad | Preguntas retóricas — ¿Por qué? ¿Cómo? ¿Qué pasó? |
| `[desire]` | Ambición, anhelo | Cuando el personaje quería algo desesperadamente |
| `[fear]` | Miedo, tensión | Momentos de crisis, amenazas, peligro |
| `[joy]` | Alegría | Triunfos, logros, momentos felices |
| `[pain]` | Dolor, tristeza | Pérdidas, enfermedades, muertes |
| `[sadness]` | Melancolía | Declive, final de una era, nostalgia |

### Reglas de uso

1. **La etiqueta va al INICIO de la frase**, nunca en medio: `[awe] Ganó 50 millones en un año.` ✅  `Ganó [awe] 50 millones` ❌
2. **Máximo 1 etiqueta cada 4-5 oraciones** — si se abusa pierde el efecto.
3. **⛔ El tono dura hasta el FIN DEL PÁRRAFO (la línea), no solo la frase.** Por eso la etiqueta va en UNA frase corta (máx. 200 caracteres hasta el final de la línea) y lo que sigue va en OTRA línea. Si se pone al inicio de un párrafo largo, la voz sostiene ese tono todo el párrafo y al cambiar de línea "salta" de golpe (pasó en Cabrera v3, min 3:21). `validar_guion_tts.py` y `voz_opinion.py` se niegan a generar si alguna etiqueta cubre >200 caracteres.
⛔ **REGLA DURA: `[disgust]`, `[embarrassment]`, `[surprise]` y `[anger]` NO se usan en ningún guion (suenan infantiles). Solo etiquetas de la tabla de arriba. `[pain]` únicamente sobre palabras que el personaje dice, entre comillas.**

4. **Las etiquetas se rotan entre videos** — no siempre `[awe]` en el hook. Un video puede arrancar con `[curiosity]`, otro con `[joy]`, otro con `[awe]`.
5. **Signos de interrogación** → siempre `[curiosity]` o `[confusion]` según tono.
6. **Signos de exclamación** → `[awe]`, `[anger]` o `[joy]` según contexto.

### Ejemplo de uso correcto en un bloque
```
[curiosity] ¿Cuánto llegó a valer realmente Roberto Durán en su mejor momento?
La respuesta sorprende hasta a sus fanáticos más fieles.
[awe] En los años ochenta, cuando el dinero fluía como el agua, Durán acumuló una fortuna estimada en 25 millones de dólares.
Mansiones en Panamá, autos de lujo, y una vida que parecía sacada de una película.
[pain] Pero lo que muy pocos saben es que gran parte de esa fortuna desapareció en silencio.
```

### ⛔ IMPORTANTE: las etiquetas emocionales NO se eliminan antes del TTS
El limpiador del PASO 4 elimina `[EDITORIAL]`, `[ARCO]`, `[BLOQUE]` — metadatos técnicos.
Las etiquetas emocionales `[awe]`, `[anger]`, etc. son parte de la narración y **deben llegar al TTS sin tocar**.

---

## 8. REGLAS DE CONTENIDO Y LEGALIDAD

### Para cifras y datos:
- Usar SIEMPRE: "se estima", "según reportes", "según fuentes especializadas", "aproximadamente".
- Citar la fuente cuando existe (periodista, medio, organización).
- Nunca inventar un número exacto sin ninguna base.
- Si no hay datos: "nunca han circulado cifras oficiales" + estimación razonada.

### Para temas sensibles (maltrato, relaciones, conflictos):
- Atribuir SIEMPRE: "según ha contado la propia [Nombre]", "según reveló en entrevistas", "circularon rumores que nunca fueron confirmados".
- No presentar como hechos afirmaciones que son testimonios o rumores.
- Esto protege contra difamación y reclamos.

### Lo que NO se inventa:
- Propiedades específicas (dirección, precio exacto) que no existen en ninguna fuente.
- Colecciones de autos atribuidas a personas que no las tienen documentadas.
- Empresas o negocios que no existen.
- Relaciones o hijos que no están documentados.

### Lo que SÍ se puede:
- Describir con detalle sensorial propiedades que SÍ están documentadas.
- Estimar fortuna con base en logros reales (álbumes, películas, giras, salarios conocidos).
- Exagerar el tono narrativo sin inventar hechos duros.
- Usar "se dice que", "según reportes", "se le atribuye" para propiedades con base en fuentes de entretenimiento.

---

## 9. TONO Y ESTILO NARRATIVO

### Características del tono:
- Pausado: frases de longitud media-larga, con respiración natural.
- Emotivo: conectar cada dato con una emoción humana (orgullo, nostalgia, dolor, admiración).
- Nostálgico: apelar a la memoria del público +50. "Aquellos años en que las familias se reunían frente al televisor..."
- Cálido: el narrador es un amigo que cuenta una historia, no un reportero frío.
- Nunca sensacionalista: la emoción surge del relato bien contado.

### Frases de transición entre bloques:
Las frases de transición deben salir del dato recién contado, no ser comodines. Usar estas FUNCIONES con contenido concreto del personaje:

- **Pregunta-puente** (cierre de bloque): "Si ganaba tanto, ¿por qué en [año] no quedaba nada?" — la pregunta viene del último dato dado.
- **Renovar-la-promesa** (minuto 1–2 y mitad): "Todavía no llegamos a [dato concreto que prometiste en el hook]."
- **Subir-la-apuesta** (entre bloques grandes): "[Dato A] fue solo el principio. Lo que vino después fue [dato B con cifra]."
- **Cabo-suelto** (plantar en primeros minutos, cobrar más tarde): "Guardá esa fecha: [año]. Vamos a volver a ella."
- **Opinión del narrador** (1–2 veces por guion): "Lo que más llama la atención de todo esto..." — específico, con motivo real.
- **Voz con postura — OBLIGATORIA cada 2–3 bloques:** el narrador emite un juicio propio con frase de postura. No es opinión vacía — es la lectura del narrador sobre lo que acaba de contar, con el dato concreto detrás. Frases de postura válidas: *"Yo creo que ahí está la clave."* / *"Lo que más llama la atención de todo esto es..."* / *"Creo que ese día [Nombre] entendió algo que cambió todo."* / *"Y eso, me parece, es lo que separa esta historia de todas las demás."* — Mínimo 3 por guion, distribuidas en los bloques 3, 6 y 8. Esto diferencia el video de Wikipedia narrada y es lo que genera que el espectador sienta que hay un narrador real con criterio propio.

### ⛔ REGLA DURA ANTI-DETECCIÓN-IA — COLOQUIALISMOS LATINOAMERICANOS

YouTube detecta guiones "tipo LLM" por ausencia de modismos propios. **Obligatorio insertar expresiones coloquiales** del español latinoamericano en al menos 1 de cada 3 bloques.

**Expresiones válidas para el nicho riqueza (Colombia/Panamá/Venezuela):**
- En lugar de "se convirtió en" → "terminó siendo", "acabó siendo", "quedó como"
- En lugar de "sin embargo" → "pero eso sí", "ahora bien", "lo que pasa es que"
- En lugar de "es importante destacar" → "lo que llama la atención es", "y acá viene lo curioso"
- En lugar de "en ese momento" → "en ese entonces", "pa' ese tiempo", "en aquellos años"
- En lugar de "obtuvo grandes resultados" → "le fue de maravilla", "le salió redondo", "no le fue nada mal"
- Comparaciones locales: "más conocido que el aguardiente", "llegó más lejos que un volador"
- Muletillas de narrador real: "y mira que", "lo que nadie esperaba era", "y ahí fue cuando"

**⛔ Palabras prohibidas por sonar LLM:** "cabe destacar", "es de resaltar", "en el contexto de", "de manera significativa", "a lo largo de su trayectoria", "el cual", "lo cual", "en dicho".

### ⛔ REGLA DURA ANTI-DESMONETIZACIÓN — BLOQUES EDITORIALES [EDITORIAL]

YouTube penaliza la "narración de baja originalidad" y la "voz IA sin aporte propio". La solución no es cambiar la voz — es hacer que el narrador tome posición en momentos concretos.

**Obligatorio: mínimo 3 bloques [EDITORIAL] por guion**, ubicados en:
- **Posición 1 — Bloque 2 o 3** (primeros 10 minutos): establece que hay un narrador con criterio, no solo un recitador de datos.
- **Posición 2 — Bloque 6 o 7** (mitad del video): justo cuando el espectador decide si sigue o no.
- **Posición 3 — Bloque 8** (antes del cierre): da el veredicto del narrador sobre toda la historia.

**Qué es un bloque [EDITORIAL]:**
El narrador abandona la descripción y emite un juicio propio, una lectura que solo puede venir de alguien que ha pensado en la historia — no de una enciclopedia.

Fórmulas válidas:
- *"Y aquí está lo que muy poca gente se detiene a pensar: [juicio concreto sobre la decisión o el dato recién contado]."*
- *"Lo que más me llama la atención de todo esto no es [el hecho obvio] — es [la lectura no obvia]."*
- *"Creo que ese momento dice más de [Nombre] que cualquier propiedad o contrato que firmó."*
- *"Hay algo en esta historia que el dinero no explica. Y es [observación humana concreta]."*
- *"Si uno lo piensa fríamente, [dato] no es un logro — es una advertencia."*

**Reglas del bloque [EDITORIAL]:**
- Marcar con `[EDITORIAL]` en el .txt para que sea rastreable antes del TTS (el limpiador de metadata del PASO 4 elimina estos tags junto con `[ARCO]`, `[BLOQUE]`, etc. — verificar que el regex incluya `\[EDITORIAL\]`)
- Mínimo 3 oraciones por bloque — no puede ser una sola frase
- Debe referirse al dato inmediatamente anterior — nunca una opinión genérica flotante
- No puede contradecir hechos verificables del personaje
- No puede ser moraleja forzada ("y esto nos enseña que...") — eso está en la lista de frases prohibidas

**Verificación antes de TTS:**
```bash
grep -c "\[EDITORIAL\]" <nicho>/<personaje>/<personaje>.txt
# Debe devolver 3 o más. Si devuelve menos → no lanzar TTS.
```

---

⛔ TRANSICIONES PROHIBIDAS — delatan IA y están gastadas:
~~"Y aquí es donde su historia da un giro que nadie esperaba"~~
~~"Pero lo verdaderamente asombroso está por venir"~~
~~"Presta atención, porque aquí viene lo que más sorprende"~~
~~"Y entonces ocurrió algo que reveló la verdad detrás del mito"~~
~~"Pero antes de llegar a ese capítulo"~~ (sin dato que lo justifique)

---

## 10. FLUJO DE TRABAJO CON EL USUARIO

1. El usuario envía el personaje + el guion viral de referencia (de otro canal que ya funcionó).
2. El escritor extrae lo mejor: gancho, datos clave, anécdotas fuertes, momentos emotivos.
3. El escritor completa con investigación real (búsqueda en internet cuando sea necesario).
4. El escritor entrega:
   - 2–3 opciones de título (formato del canal)
   - Guion completo en bloque de código limpio
   - Conteo de caracteres (medido con wc -m)
   - Cifras/datos a verificar (FUERA del bloque, en texto normal)

---

## 11. ANALÍTICAS REALES DEL CANAL

| Métrica | Valor típico | Video exitoso (Rayo de Jalisco) |
|---|---|---|
| Vistas primeras horas | 100–140 | 272 |
| CTR | 5.5% – 6.5% | 10.3% |
| Duración promedio de vista | — | 8:28 min |
| Retención % (video de 33 min) | — | 25.37% |
| Fuente de vistas | — | 85% por recomendación |

### Conclusiones operativas:
- El título + miniatura funcionan muy bien (CTR 10.3%). No cambiar la fórmula.
- La retención a media parte es el punto débil. Por eso se acortó a 27–28 min y se agregaron re-anzuelos.
- El 85% de recomendación confirma que el algoritmo premia la narración histórica/nostálgica.
- Fijar un comentario propio con la pregunta del CTA para arrancar la conversación en cada video.

---

---

## 11b. TRIGGERS DE TIMELINE — SEGÚN TIPO DE PERSONAJE

Los triggers del timeline se eligen según el perfil del personaje. No mezclar categorías.

### Personajes narco / cartel:
`hospital`, `icu`, `ambulance`, `arrest`, `cartel`, `prison`, `extradition`, `gunshot`, `funeral`, `raid`

### Celebridades / deportistas / empresarios (USA y México):
`divorce`, `bankruptcy`, `scandal`, `accident`, `lawsuit`, `comeback`, `retirement`, `addiction`, `betrayal`, `fire_sale`, `sold`, `foreclosure`, `ban`, `suspension`, `death_family`, `rehab`, `exile`

### Artistas de época de oro (cine/TV/música):
`death`, `illness`, `farewell_tour`, `sold_out`, `award`, `farewell`, `exile_dictatorship`, `return`, `last_recording`

**Regla:** al abrir un personaje nuevo, identificar su categoría y usar SOLO los triggers de esa lista en `generar_timeline_riqueza.py`. Nunca poner triggers de narco en un video de celebridades.

---

## 13. CHECKLIST ANTES DE ENTREGAR CADA GUION

**Checklist del Hook (nuevo formato obligatorio):**
- ¿La apertura abre con lugar + fecha real + escena sensorial — sin nombrar al artista?
- ¿La fecha de apertura es concreta y verificable — no "en sus años de gloria"?
- ¿El nombre del artista NO aparece antes de los 30–40 segundos?
- ¿La cifra de fortuna aparece en la Parte 2 del hook con "se estima" / "según reportes"?
- ¿Hay exactamente 4 revelaciones numeradas ("Primero… Segundo… Tercero… Y la cuarta")?
- ¿Las 4 revelaciones vienen del Banco de Revelaciones (Sección 12) — no inventadas libres?
- ¿Cada revelación es de una categoría distinta del Banco — no 2 de la misma?
- ¿La cuarta revelación es la más incómoda o contrastante?
- ¿El hook cierra con payoff diferido ("quédate hasta el final...")?

**Checklist de payoffs (coherencia hook → guion):**
- ¿La revelación 1 (contraste/dato imposible) se responde en el Bloque 8?
- ¿La revelación 2 (dinero oculto) se responde en el Bloque 6?
- ¿Las revelaciones 3 y 4 (pérdida/drama + personas) se responden en el Bloque 7?
- ¿Ninguna revelación prometida en el hook se responde antes del Bloque 6?

**Checklist base:**
- ¿Hay una revelación de choque antes del minuto 3–4 (dato imposible o brutalmente contrastante)?
- ¿Hay re-anzuelos cada 2–3 min a lo largo del guion?
- ¿Cada bloque cierra apuntando al siguiente — nunca en plano?
- ¿Las cifras usan "se estima" / "según reportes"?
- ¿Los temas sensibles están atribuidos a la persona o a fuentes?
- ¿No se inventaron bienes, propiedades ni relaciones falsas?
- ¿El CTA tiene una pregunta directa para disparar comentarios?
- ¿Se midió con wc -m y cae entre 24,500–25,500 caracteres?
- ¿El texto está limpio (sin etiquetas) en un bloque de código?

**Checklist de retención:**
- ¿El narrador usó al menos 2 frases características del canal (elemento 10)?
- ¿Los datos de propiedad/fortuna tienen año y lugar específico — no solo "se estima"?
- ¿Si el personaje tiene un lado oscuro — el cierre es sin redención o con ambigüedad?
- ¿El CTA es una pregunta concreta que el espectador pueda responder en 1–2 palabras?

**Checklist de retención — mapa de re-ganchos (NUEVO):**
- Mapear el minuto de cada re-gancho del guion. ¿Hay algún hueco mayor a 3 minutos sin renovar la promesa, abrir una pregunta o cambiar de bloque? Si sí → 🔴 agregar re-gancho funcional antes del TTS.
- ¿Hay un cabo suelto plantado en los primeros 2 minutos y cobrado entre el 40% y el final? Si no → agregar uno con dato concreto del personaje.
- ¿El dato más fuerte / más impactante del guion está en el último tercio (después del 65%)? Si está antes → moverlo o agregar uno más fuerte al final.
- ¿El cierre tiene tipo definido? Usar uno de: (a) círculo — volver a la escena del hook resignificada; (b) dilema — pregunta donde las dos respuestas son defendibles; (c) moraleja concreta — una imagen del video, no enseñanza genérica. Combinar con CTA corto.

**Checklist anti-desmonetización (NUEVO — verificar antes de TTS):**
- ¿Se registró `hook_tipo` en `metadata.json` y es distinto al del video anterior del canal?
- ¿`grep -c "\[EDITORIAL\]"` devuelve 3 o más en el .txt? Si no → no lanzar TTS.
- ¿Los 3 bloques [EDITORIAL] están en posiciones diferentes (primeros 10 min / mitad / antes del cierre)?
- ¿Ningún [EDITORIAL] es moraleja genérica — cada uno tiene un dato concreto detrás?
- ¿Se corrió el PASO 2b (Google Trends / People Also Ask)? Si encontró preguntas útiles → ¿están respondidas en Bloque 6–7 y/o Bloque 8?
- ¿El bloque `[TRENDS]` de la cabecera del .txt tiene al menos 1 pregunta con dato verificado? (Si no hubo material útil en Trends, esto puede quedar vacío — no bloquea.)
- ⛔ **¿El guion tiene etiquetas emocionales AI33?** Verificar con `grep -cE '\[(awe|anger|affection|amusement|curiosity|pain|sadness|joy|fear|contempt|desire|confusion)\]' <personaje>.txt` — debe devolver **5 o más**. Si devuelve menos → agregar etiquetas antes del TTS. Un guion sin expresiones emocionales es señal de producción en serie.
- ⛔ **¿El target de chars fue consultado?** Verificar que se corrió `python3 historial.py target_chars --canal <canal> --arco <N>` antes de escribir. El guion debe medir con `wc -m` dentro del rango del arco y diferir ≥2,000 chars de los últimos 5 videos del mismo canal+arco. Videos con la misma duración son el patrón más fácil de detectar algorítmicamente.
- ⛔ **¿Los clips tienen duración variable?** Los clips de YouTube se deben cortar con duraciones individuales aleatorias (no todos iguales). Un canal donde todos los clips duran exactamente 5s es una firma técnica de producción automatizada.
- ⛔ **¿El hook cumple la anatomía de 6 trabajos?** Verificar antes de lanzar TTS:
  1. ¿Los primeros 3 segundos confirman el tema del título (una sola vez, sin saludar)?
  2. ¿Hay una tensión concreta instalada antes del segundo 10?
  3. ¿Se puso en juego un gatillo emocional (pérdida/injusticia/asombro/error/pertenencia/secreto/alivio/esperanza)?
  4. ¿Hay una promesa concreta de lo que el espectador se lleva?
  5. ¿Antes del segundo 30 aparece una demostración de por qué NOSOTROS contamos esto?
  6. ¿A los 30 segundos el espectador ya recibió algo concreto (un dato, una cifra, una escena completa)?
  - Si falla 2 o más → reescribir el hook antes del TTS.
- ⛔ **¿El hook usa PALABRAS PROHIBIDAS?** Buscar con: `grep -iE '(increíble|impactante|brutal|loquísimo|alucinante|tremendo|fascinante|sorprendente|épico|extraordinario)' <personaje>.txt | head -5` — si hay resultados en los primeros 500 caracteres → reemplazar por hechos concretos (número, objeto, hora, cita, algo visible) antes del TTS.
- ⛔ **¿Las transiciones usan "Pero / Por lo tanto" en lugar de "Y entonces"?** Buscar con: `grep -ic "y entonces\|y luego entonces\|y de esta forma" <personaje>.txt` — si devuelve más de 5 → reescribir esas transiciones para crear tensión en lugar de lista.

- ⛔ **¿El guion tiene coloquialismos latinoamericanos?** Buscar con: `grep -ic "lo que pasa es que\|lo que llama la atención\|en ese entonces\|pa' ese tiempo\|le fue de maravilla\|y mira que\|lo que nadie esperaba\|ahí fue cuando" <personaje>.txt` — debe devolver **3 o más**. Si devuelve menos → repasar el guion y sustituir frases LLM genéricas por expresiones coloquiales antes del TTS.
- ⛔ **¿El guion tiene PALABRAS LLM PROHIBIDAS?** Buscar con: `grep -ic "cabe destacar\|es de resaltar\|en el contexto de\|de manera significativa\|a lo largo de su trayectoria\|el cual\|lo cual\|en dicho" <personaje>.txt` — si devuelve más de 3 → reemplazar antes del TTS.

**Checklist anti-IA (5 patrones más frecuentes en este nicho):**
- ¿Aparece "jugó un papel crucial/fundamental"? → reemplazar con qué hizo exactamente.
- ¿Aparece "dejó una huella imborrable" o "marcó un antes y un después"? → nombrar quién lo copió, qué cambió.
- ¿Hay tríos de adjetivos ("misterioso, fascinante y aterrador")? → dejar uno solo y preciso.
- ¿Aparece "y aquí es donde todo cambia/cambió"? → decir el hecho directamente.
- ¿El cierre tiene moraleja forzada ("y así nos recuerda que...")? → cerrar con imagen o dato concreto.

---

## 14. GLOSARIO RÁPIDO

| Término | Significado |
|---|---|
| Hook | Gancho de apertura (primeros ~2 min del video) |
| Loop | Pregunta o promesa que "abre" curiosidad y se cierra más tarde |
| Payoff | El cierre de un loop: cuando cumples la promesa |
| Re-anzuelo | Mini-hook a media parte para retener al espectador |
| CTA | Call to Action: invitación a comentar, dar like y suscribirse |
| TTS | Text-to-Speech: el sintetizador de voz que graba el guion |
| wc -m | Comando de terminal para contar caracteres de un archivo |
| CTR | Click-Through Rate: % de personas que hacen clic al ver la miniatura |
| Retención % | % del video que los espectadores ven en promedio |
| B-roll | Imágenes de apoyo que se ponen sobre la narración |
| Se estima | Frase que protege al canal cuando no hay cifra oficial exacta |
| Atribuido | Dato presentado como testimonio de alguien, no como hecho propio |

---

Archivo creado: julio 2026 | Versión 2.0

---

## ⛔ REGLA DURA — el guion no narra la investigación (2026-12-24)
Lo no confirmado se cuenta como «se rumora», «según tal medio» o «se dice», o se quita. Nunca «no encontré», «yo no he visto», «no hay un documento que…», «no hay hechos nuevos»: eso es interno y va en el informe, no en el guion.

## ⛔ REGLA DURA — sin verificar no se dice (2026-12-26)
Los datos sin verificar NO se dicen; como mucho un rumor que aporte a la historia, dicho UNA sola vez en todo el video como «se rumora», sin volver sobre él. Manda sobre las secciones anteriores. Vale también para el ángulo y el título: nunca «mitos», «lo que nadie comprobó» ni «de verdad».
