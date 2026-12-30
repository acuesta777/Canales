# Cambios al pipeline de videos (21 dic 2026)

## Para quien llega de cero
El pipeline produce videos sin cara (narración con voz clonada + imágenes y clips) para canales de YouTube. Video de prueba:
Omar Vizquel. La meta de estos cambios: que los videos no parezcan hechos en serie (YouTube desmonetiza lo repetitivo),
gastar menos y saber qué funciona.

Carpeta de trabajo: `/Users/anyelocuesta/Downloads/Canales`. Los pasos están documentados en `~/.claude/skills/pipeline/SKILL.md`.

## 1. Cómo se produce ahora un video (orden)
1. **Ideas:** buscador de miniaturas y 14 títulos (3 probados, 5 variantes, 6 frescos) con su justificación. Tú apruebas.
2. **Estructura:** antes de escribir ves la tabla de bloques (%, caracteres), la ficha del narrador y el arranque del guion. Tú apruebas.
3. **Guion, voz y subtítulos**, como antes.
4. **Planos animados** solo en los primeros 15 minutos.
5. **Relleno:** imágenes web, clips y collage.
6. **Revisión** en la página de aprobación (puerto 5099), render y subida.
7. **A los 3 días:** anotar impresiones. **Cada lunes** hay un recordatorio para descargar métricas.

## 2. Imagen y video
| Cambio | Detalle |
|---|---|
| Sin planos animados después del minuto 15 | Renderizar 122 planos tardó 43 min. Desde ahí: imágenes, clips y collage. |
| 5 estilos de plano nuevos | Mapa de metro, gráfico editorial, campo de flujo, arte de hilos, teatro de sombras. Solo si el texto lo pide; para videos nuevos. |
| Clips cortados según el audio | Tú pasas 1 URL; se elige el mejor tramo para cada hueco antes del minuto 15. Si nada cuadra, usa un clip normal. |
| Juez de visión (Claude) | Revisa esos clips: marca de agua, persona equivocada, imagen real. Usa tu login (`claude auth login`), gasta poca cuota. |
| Sin Getty, AP, Shutterstock ni otros bancos | Bloqueados en las búsquedas y los tres paneles. Es un filtro por dirección y créditos incrustados: no garantiza que las demás fotos estén libres de derechos. |

```bash
python3 clips_buscados.py <nicho>/<personaje> --urls <url> --solo-fuentes
python3 armar_relleno.py <nicho>/<personaje> --propuesta
python3 juez_vision.py <nicho>/<personaje> --solo-buscados --personaje "<Nombre>" --aplicar
python3 armar_relleno.py <nicho>/<personaje> --propuesta
```

## 3. Ideas y análisis
| Herramienta | Qué hace |
|---|---|
| `buscador_miniaturas.py` | Videos del último trimestre por tema e idioma y cuántas veces superan la media de su canal. Gratis. |
| `perfil_estilo.py <url o mp4>` | Cortes por minuto, duración de plano y color de un referente. Guía; el relleno no lo usa solo. |

```bash
python3 buscador_miniaturas.py --buscar "es:<tema>" "en:<tema traducido>"
open miniaturas_ideas/index.html
```

## 4. Control para no repetirse y medir
- `historial.py similitud`: compara un video nuevo con los anteriores (regla 90/70/50 y controles de serie).
- `historial.py` guarda ahora impresiones a los 3 días, miniatura y duración. Avisa de miniatura repetida y de 4 videos seguidos con menos de 100 impresiones.
- La descripción se limpia de asteriscos y símbolos antes de subir.

## 5. Estado del video de Vizquel
- Relleno: 217 huecos, todos cubiertos.
- Se rehicieron las 35 imágenes web con el filtro de agencias: **7 quedaron sin imagen** y **9 con poco parecido** al texto. Revisarlas en la página (botón "Buscar otra (Brave)", gasta créditos).
- 5 clips cortados según el audio, antes del minuto 15.
- **Pendiente:** el ZIP de Flow (0 de 30 clips) bloquea el render.

## 6. Sin probar
- Render completo con todo esto.
- `clips_buscados.py` con archivos propios (`--videos-dir`) o con una URL aún no descargada.
- `perfil_estilo.py` descargando desde una URL.
- Guardar impresiones de un video real subido.
- El buscador de miniaturas solo se probó con un tema; se cuelan videos ajenos al nicho.

Hay copias de respaldo de la línea de tiempo y de las imágenes anteriores en la carpeta del video.
Nada se ha publicado ni se ha hecho commit.

## Añadido el 22 de diciembre
- **Fichas de datos** (`fichas_datos.py`, paso 6e): fecha, lista, cifras, recorrido, collage y pregunta con datos del guion.
- **Sin planos después del minuto 15** ya está en el código (antes solo estaba escrito).
- **Prueba desde cero:** ver "MODO PRIMERA PRUEBA" en la skill del pipeline; los fallos se anotan en `PRUEBA_FALLOS.md`.

## Más cambios del 22 de diciembre (leer antes de producir)
- **Orden de pasos nuevo** (skill, "LISTA MAESTRA"): arco → personaje → canal → video de referencia → fotos; una pregunta corta por mensaje.
  Panel de pasos al lado: `panel_pasos.py` (http://localhost:5098) con la barra de estructura del guion.
- Pasos sin intervención → subagente, y se marcan al comprobarlos. Los clips NO se cortan al principio (paso 8.3, por segmento).
- **Duración del guion:** `historial.py target_chars --canal <nicho> --canal-yt "<canal>"`, mínimo ~21 min, compara por canal.
  El historial se copia a iCloud con una copia por día.
- **Fotos web:** Wikimedia, Openverse, DuckDuckGo (personaje) y Pexels/Pixabay (genéricas). Licencia junto a cada foto;
  `creditos.py` arma los créditos y `licencias.txt`; `youtube_upload.py` los añade a la descripción.
- **CTA** (`riqueza.md`, Movimiento 5): nada en el arranque; pregunta tras la 1ª revelación; suscripción en la 2ª mitad; cierre sin despedida.
- **Ganchos y giros:** 10 formas de arranque rotando, 5 preguntas antes de aprobarlo, un giro por bloque. Retención a 30 s: `historial.py actualizar --retencion-30s`.
- **Música:** riqueza tiene 10 pistas (ai33pro). Arreglado el fallo de `musica_banco.py generar`.
- **Zumbidos:** 5 en `assets/sfx/zumbidos/`, rotan en `efectos.py`; el orden cambia en cada video.
- Sin probar todavía: un video completo con todo esto, y la subida real.
- **Página de aprobación (5099):** botones "Aprobar y armar" y "Procesar último ZIP" (`armar_todo.py`). Probados solo en simulación.
- La propuesta reserva huecos de todos los tipos antes de aprobar; "Aprobar y armar" corta primero el video de referencia.
- Relleno variable 3–7 s, clips cortados a la medida del hueco, y ningún clip de YT en huecos < 3 s. El render ahora incluye clips/google y clips/yt.
- Fichas de datos conectadas a la línea de tiempo, a la aprobación y al botón de armar.
- Collages del relleno: lámina fija por diseño (8 diseños, Remotion still) + clip encima con ffmpeg (armar_relleno._collage). ~2 s por collage en vez de 24 s o más.
- El enlace del dashboard siempre lleva el personaje (url_dashboard.py); botón en la página de aprobación.
- Orden: ZIP de Flow solo va a segmentos flow; dashboard y render usan el mismo reparto que la aprobación (casillas); filas numeradas 1..N; imagen web no encontrada se quita.
- Candado antidesmonetización: checklist_monetizacion.py; render.py no renderiza si falla.
- Check list en la ventana de pasos; candado en voz (tts_single, tts_ai84, voz_opinion) y render, para riqueza/futbol. Cabrera v3 exento por orden del usuario.
- Ventana de pasos: el check list solo sale tras el guion (sin voz) y al final (sección 9+).
- estructuras.py: estructura por canal en historial (+iCloud), check list bloquea >=80% de parecido.
- Resumen vigente al inicio de la skill del pipeline (LEER PRIMERO).
- Carpetas de trabajo (segNN, seg_fichas, seg_collage, seg_fotos) ahora van dentro de <personaje>/_trabajo/.
- video_banco.py: Pexels/Pixabay desde el min 15 en lugar del video de referencia.
- Guion sin párrafo de aclaración: regla en la skill y punto en el check list.
- rotulos.py: rótulo de una línea arriba a la izquierda para no tapar planos.
- numeros.py: sin cifras grandes sobre planos ni fichas.
- numeros.py: sobre planos solo si no repite el dato; más chica y arriba.
- agregar_imagenes.py: la imagen vertical hace zoom durante todo su hueco (antes quedaba quieta desde 3,3 s).
- Arranque y miniatura: regla en la skill, 2 puntos nuevos en el check list y quitado 'fuentes cercanas' sin fuente.
- numeros.py: el signo de dólar ya no se repite debajo del monto.
- Menciones con imagen, rótulo y recuadro de la opinión, voz por bloques con revisión de tono.
- agregar_planos.py: estilos sin usar, una vez cada uno después del minuto 15.
- estilo_cine.py: estilo por canal en Flow y miniaturas (skill prompt-cine).
- variar.py: golpe de zoom, cámara en mano, órbita y giro completo (momento fuerte).
- Planos V04 mapa, V05 muñeco, V06 comparación (planos_nuevos.py).
- Mapa V04 con países reales; V05 con personaje articulado. Skill sen6-infografia instalada.
- Cifra gigante con 6 formas que se turnan (atlas_templates/vidrush.tsx).
- fuentes_gratis.py: DuckDuckGo solo como último recurso.

## 2026-12-22 — Biblioteca de Prompt Guion (complemento de riqueza.md y del arco)
- `estructuras.py <carpeta>`: propone 3 estructuras (13 de 20 llegan a 21 min), las que el canal usa menos.
- `guion_biblioteca.py <carpeta>`: 3 ganchos, 2 cierres, retención y ritmo. Anotar en estructura.md `Estructura base:`, `Gancho base:`, `Cierre base:`.
- `guion_biblioteca.py <carpeta> --revisar`: muletillas, patrones de IA contables, palabras sensibles, frases de más de 30 palabras.
- Check list del guion: bloquea la voz con más de 2 muletillas de IA o clichés. Lo demás solo avisa.
- Antes de escribir leer anti-ia.md y politicas-youtube.md de Prompt Guion; después revisar a mano lo que el programa no detecta.

## 2026-12-22 — Recorrido continuo (V07)
- `tramo_continuo.py <carpeta>` lee `05-montaje/recorrido.json` y mete en la línea de tiempo un mapa sin cortes que dura lo que la narración del recorrido (sin máximo) (3 ciudades o más, uno por video). Se renderiza solo con los demás planos.

## 2026-12-22 — PDF "Vicios y Clichés de Redacción AI"
- `guion_biblioteca.py --revisar` suma: clichés de enganche y restos de chat (bloquean), y avisos de verbo ser reemplazado, bombo, folleto, adverbios, autoridad sin nombre, apertura de tendencia, moraleja, puente, staccato y ritmo plano. Regla "dato o tijera".

## 2026-12-23 — Mapa ilustrado variable (V07)
- Whisper (local, modelo small) ubica cada ciudad en el segundo exacto del audio; la ruta sale antes para llegar al nombrarla.
- Detección en el .srt: 3+ ciudades → V07 (borrador `recorrido_propuesto.json`); 2 → V04 o #07, uno por video y sin repetir ciudades del V07.
- `mapa_estilos.py` + nueva `atlas_templates/tramo_continuo.tsx`: 8 estilos, 5 cámaras, 4 rutas, 3 fichas, 3 entradas y 5 enfoques de dibujo, rotando por canal (historial.json, clave "mapas").
- Fondo y dibujos con ai33 (~550 créditos por imagen; mínimo 2 por video). Cada parada de `recorrido.json` admite `dibujo`.

## 2026-12-23 — Tiempos reales por palabra
- `tiempos_palabras.py`: Whisper local (small) alineado con el texto del .srt; lo usa `generar_timeline_atlas.palabras` (planos, cifras, rótulos). Se cachea por video.

## 2026-12-23 — Clonador de estilo de canales
- `clonar_estilo.py <url canal>` → `config/estilos/`; galería `estilos_web.py` en http://localhost:5097/; hasta 2 estilos por video (`estilos.py`). Se aplica a prompts Flow, animaciones preferidas, tema del mapa y mezcla de relleno.
- La galería permite borrar estilos (van a config/estilos/borrados) y la portada es una sola foto representativa. 4 clonados: fahrtenbuch, der_feuerwaffen_tresor, die_arbeiterjahre, everything_fender_us.

## 2026-12-23 — Cierre común y animaciones por arco
- `cerrar_timeline.py` (arcos 1 y 8). `animaciones.py` + tabla en http://localhost:5097/animaciones.
- Pendiente: conectar arcos 2, 3, 5, 6, 7, 9 y 10.

## 2026-12-23 — Arco 8 al día
- Sección "ARCO 8 USA TODO EL PIPELINE NUEVO" en la skill.
- Arreglado: la intro se sumaba dos veces al timeline; srt_single tomaba los mp3 que empiezan con "_"; el nombre en pantalla incluía "Arco8".
- Check list: arco 8 pide 2 editoriales. prompt-cine: estilo de noticia sin lujo en arco 8.
- Sin verificar: check "Estructura distinta" con los 9 bloques fijos del arco 8; corrida real completa.
- Arco 8: `estructuras.py --guardar` registra variante X/Y y fórmula de título; `historial.py siguiente` los cuenta antes del render.

## 2026-12-23 — Historial por canal en colores
- http://localhost:5097/historial (`historial_visual.py`, solo lee). Se levanta con `python3 estilos_web.py`.

## 2026-12-23 — Duración del audio
- `srt_single.py` la guarda en el historial (`estructuras.anotar_duracion`). La página /historial la muestra y avisa si dos videos del canal difieren menos de 3 %.

## 2026-12-23 — Video de prueba corto
- La skill pregunta siempre «¿canal de prueba?» (paso 1.3b). Sí: `"video_prueba": 16` y `target_chars --minutos-prueba 16` (15-17 min). No cambia el mínimo de 21 min del resto.

## 2026-12-23 — Ahorro de tokens
- La skill /pipeline se partió: reglas y check list de cada arco en `~/.claude/skills/pipeline/arcos/arco_N.md`. Copia: SKILL.md.antes-recorte-2026-12-23. Reglas de ahorro arriba en la skill.

## 2026-12-23 — Manual separado
- riqueza.md quedó con lo común; `arcos/manual_riqueza.md` (arcos 1, 2, 10); `riqueza_tecnico.md`. Copia: riqueza.md.antes-separar-2026-12-23. Regla: cambio para todos = lo común + revisar todos los arcos.
