# Notas técnicas y personajes antiguos (salieron de riqueza.md). No hace falta leerlo para escribir.

## 15. FLUJO TTS AUTOMÁTICO

Después de generar y guardar el guion, Claude ejecuta automáticamente el audio sin intervención del usuario.

### Estructura de carpetas
```
/Users/anyelo/Downloads/Canales/
  ├── riqueza.md                   ← este manual
  ├── tts_single.py                ← script TTS principal
  └── nombre_personaje/
        ├── nombre_personaje.txt        ← guion completo
        ├── nombre_personaje_test.txt   ← párrafo corto de prueba (~300 chars)
        └── nombre_personaje.mp3        ← audio generado
```

### Comandos TTS
```bash
# Enviar guion completo a producción:
python3 /Users/anyelo/Downloads/Canales/tts_single.py /Users/anyelo/Downloads/Canales/personaje/

# Enviar solo el _test.txt para probar antes de gastar créditos:
python3 /Users/anyelo/Downloads/Canales/tts_single.py /Users/anyelo/Downloads/Canales/personaje/ test
```

### SRT (transcripción con marcas de tiempo)
- **Proveedor:** AssemblyAI (más barato — ~$0.17 por episodio de 27 min)
- **Script:** `python3 srt_single.py /ruta/personaje/`
- **Flujo:** upload MP3 → transcript_id → polling cada 10s → descarga SRT
- **API key:** `~/.assemblyai_key`
- **Guardar como:** `personaje/personaje.srt`
- **Corte:** el MP3 se corta a **10 minutos** antes de subir a AssemblyAI
- **NO usar Whisper** — CPU-only, tarda horas sin GPU
- **NO usar AI33 STT** — cuesta 3,852 créditos (~10x más caro)

### Provider primario: AI33
- **API:** `https://api.ai33.pro`
- **Endpoint TTS:** `POST /v3/text-to-speech` (FormData multipart, NO JSON)
- **Campos form:** `text`, `voice_id` (con prefijo `elevenlabs_`), `speed`, `with_transcript`
- **Polling:** `GET /v3/task/{task_id}` con header `xi-api-key`
- **Audio URL:** en `response.metadata.audio_url` cuando `status == "done"`
- **Credenciales:** `~/.ai33_key` y `~/.ai33_voice_id`

### Provider fallback: AI84
- **API:** `https://api.ai84.pro`
- **Endpoint TTS:** `POST /v2/text-to-speech` (mismo patrón FormData)
- **Polling:** `GET /v2/task/{task_id}`
- **Credenciales:** `~/.ai84_key` y `~/.ai84_voice_id`

### Voice ID activo
- ID base: `pNInz6obpgDQGcFmaJgB` (ElevenLabs)
- Con prefijo en AI33/AI84: `elevenlabs_pNInz6obpgDQGcFmaJgB`
- Guardado en: `~/.ai33_voice_id` y `~/.ai84_voice_id`

### Comportamiento automático
1. Claude genera el TXT y lo guarda en la carpeta del personaje.
2. Claude lanza `tts_single.py` en background.
3. El script detecta el archivo .txt principal (excluye _test).
4. Intenta AI33 primero; si falla o timeout → cambia a AI84 automáticamente.
5. Descarga el MP3 en la misma carpeta que el TXT.
6. Flujo completo sin intervención del usuario.

### Workflow para nuevo personaje (desde cero — 1 sola URL) — PIPELINE 100% AUTOMÁTICO
1. Usuario pega **una URL de YouTube** (video de referencia del personaje).
2. Claude extrae título → deduce nombre del personaje → crea `Canales/personaje/`.
3. Claude lanza `clips.py` con la URL → descarga MP4 → corta clips 5s → guarda en `personaje/clips/`.
4. Claude genera guion desde internet (24,500–25,500 chars) → guarda `personaje/personaje.txt`.
5. Claude valida con `validador_guion.py` → ajusta si es necesario.
6. Claude lanza `tts_single.py` → descarga `personaje/personaje.mp3`.
7. Claude lanza `srt_single.py` → transcribe MP3 con AssemblyAI → guarda `personaje/personaje.srt`.
8. Claude lanza `prompts_single.py` → genera `personaje/personaje_prompts.csv` con 4 prompts 16:9.
9. Claude lanza `imagen_clips.py` → genera 4 imágenes con AI33 (krea-2-medium, ~1,456 créditos) → las descarga → las anima con zoom/pan → guarda `personaje/imagenes/1.mp4…4.mp4`. **Sin pausa. Sin intervención del usuario.**
10. Claude lanza `render.py` → video final `personaje/personaje_final.mp4`.
11. Claude lanza `verificar_render.py` → confirma duración, audio y clips de imagen.
12. Claude entrega pack completo de subida: título, descripción, tags, timestamps, prompt miniatura, ficha técnica.

**Sin pausas manuales.** Claude ejecuta todo sin pedir confirmación salvo error grave.

### Scripts disponibles
| Script | Uso |
|---|---|
| `tts_single.py <carpeta> [test]` | Genera MP3 desde TXT via AI33 (fallback AI84) |
| `srt_single.py <carpeta>` | Genera SRT desde MP3 via AssemblyAI |
| `clips.py <url> <carpeta>` | Descarga video YouTube → corta clips 5s |
| `prompts_single.py <carpeta>` | Analiza SRT → genera CSV con 4 prompts de imagen 16:9 |
| `imagen_clips.py <carpeta> [--model MODEL]` | Genera 4 imágenes con AI33 + zoom/pan → imagenes/1-4.mp4 |
| `animar_clips.py <carpeta>` | Convierte imágenes manuales en imagenes/ a MP4 zoom/pan |
| `render.py <carpeta>` | Renderiza video final: clips + imágenes animadas + audio |
| `verificar_render.py <carpeta>` | Verifica duración, streams y clips de imagen en el final.mp4 |

### AI33 Image API — modelos disponibles (16:9)
| Modelo | Créditos/img | 4 imgs | Notas |
|---|---|---|---|
| `krea-2-medium` | 364 | ~1,456 | **Principal** — mejor calidad/precio |
| `flux-2-pro` | 364 | ~1,456 | Fallback 1 |
| `gpt-image-2` | 370 | ~1,480 | Fallback 2 |
| `gemini-3.1-flash-lite-image` | 414 | ~1,656 | Fallback 3 |
| `krea-2-large` | 728 | ~2,912 | Premium |

Resiliencia automática: si modelo falla → prueba hasta 3 modelos distintos → si todos fallan → simplifica prompt y reintenta.

### ⚠️ prompts_single.py requiere ~/.anthropic_key
- El script llama a Claude API (Haiku) para análisis semántico del SRT
- Si no existe `~/.anthropic_key`, el script falla con error
- **Solución actual:** Claude analiza el SRT directamente en la conversación y genera los 4 prompts manualmente — mismo resultado, sin costo de API key
- **Workaround en producción:** `echo 'sk-ant-...' > ~/.anthropic_key` con una key válida de Anthropic
- Los prompts generados manualmente se guardan igualmente en el CSV para que `render.py` los use

### Notas de render.py
- Audio MP3 determina la duración total del video final
- Clips en `clips/` no llevan audio (`-an` siempre)
- Imágenes animadas en `imagenes/1.mp4, 2.mp4...` duran 6s, sin audio
- Si `imagenes/` no existe o está vacía → renderiza solo con clips (fallback automático)
- Efectos por clip: flip horizontal 50%, zoom 4%, grano TV (noise=9), variación brillo/saturación
- Imágenes se insertan en los segundos exactos del CSV (seg_inicio)
- Resolución final: la mejor disponible (idealmente 1080p; para futuros personajes siempre intentar descargar 1080p)
- **Anti-fingerprinting (Content ID):** cada clip recibe: zoom 4%, crop asimétrico 1–3px por lado (dimensiones pares forzadas con `trunc`), velocidad ±2% (`setpts`), hflip 50% de los clips, brillo/saturación aleatorios, grano TV noise=9. Las imágenes animadas NO reciben efectos (no son clips de YouTube).
- **FPS racional exacto:** siempre usar `"30000/1001"` (string) como fps de referencia, NUNCA el decimal `29.97`. El decimal desalinea timestamps y ffmpeg descarta todos los frames de imagen en el concat → bug de imagen congelada.
- **Duraciones reales por clip:** `build_timeline()` mide cada clip con ffprobe en lugar de usar duración promedio, evita desincronía de timestamps.
- **Carpeta `imagenes/`:** se crea automáticamente en render.py aunque esté vacía. Si está vacía → renderiza solo con clips.

---

## 16. PERSONAJES PRODUCIDOS (historial de guiones)

| Personaje | Tipo | Caracteres | Observaciones |
|---|---|---|---|
| Mil Máscaras | Luchador | ~30,400 | Primera versión, hook revisado |
| Alma Delfina | Actriz telenovela | ~30,600 | Historia de amor y desaparición |
| Miguel Aceves Mejía | Cantante ranchero | ~30,055 | 13 min retención VALIDADO |
| Margarita Rosa de Francisco | Actriz Colombia | ~30,087 | Imperio del talento |
| Lupita Ferrer | Actriz Venezuela | ~30,137 | Celos y renuncia en la cima |
| Yolanda del Río | Cantante ranchera | ~30,002 | Pionera + leyenda del cementerio |
| Rayo de Jalisco | Luchador/Dinastía | ~30,071 | CTR 10.3% · arranque explosivo |
| Amparo Grisales | Actriz/Jueza Colombia | ~30,001 | Salario millonario · autos · amores |
| Grecia Colmenares | Actriz Venezuela | ~24,503 | NUEVO formato 27–28 min |
| Pernell Roberts | Actor western EEUU | ~24,354 | Nuevo formato · Adam Cartwright |
| Leif Erickson | Actor western EEUU | 24,541 | John Cannon / El Gran Chaparral · Variante D |
| Carlos Reinoso | Futbolista chileno | 24,582 | Club América · Estadio Azteca · Variante D |

### Notas sobre Carlos Reinoso
- Carpeta: `/Users/anyelo/Downloads/Canales/carlos_reinoso/`
- Guion: `carlos_reinoso.txt` (24,582 chars — dentro del rango)
- Puntos clave: hook fortuna → barrio humilde Santiago de Chile 1950 → Club América 1969–1980 → casi una década en Estadio Azteca → final del siglo América vs Chivas 1984 → adicciones durante dirección técnica → redención y legado
- Variante D (Drama primero)
- Video final: `carlos_reinoso_final.mp4` (188 MB, 25.7 min)
- 4 imágenes animadas en: 00:05 (Estadio Azteca), 02:30 (barrio humilde Santiago B&W), 09:00 (futbolista trofeo), 17:00 (hombre mirando por ventana)
- Prompts: `carlos_reinoso_prompts.csv` — 4 entradas corregidas manualmente (personaje de fútbol, no rancho/mansión)
- Título: "Así fue la lujosa vida de Carlos Reinoso — el gol, la caída y la redención"

### Notas sobre Leif Erickson
- Carpeta: `/Users/anyelo/Downloads/Canales/leif_erickson/`
- Guion: `leif_erickson.txt` (24,541 chars — dentro del rango)
- Test: `leif_erickson_test.txt` (~271 chars)
- Puntos clave del guion: fortuna hook → origen Alameda CA → WWII (Navy, 2 Purple Hearts, USS Missouri) → El Gran Chaparral NBC 1967–1971 → Frances Farmer (casado 1934, divorciado 1942) → muerte hijo 1971 → muerte enero 1986 cáncer a los 74 años
- Variante D (Drama primero)
- Audio: pendiente de generación (API en pruebas)

### Notas sobre Lila Morillo
- Carpeta: `/Users/anyelo/Downloads/Canales/lila_morillo/`
- Personaje viva: "Así es la lujosa vida de..."
- Guion: `lila_morillo.txt` (25,136 chars)
- Variante D (Drama primero) — relación El Puma primero
- Key: mansión Miami 2300m², Ferrari California T, BMW X5, Mercedes E Cabriolet, Jaguar XF
- Video final: `lila_morillo_final.mp4` (228 MB, 26.3 min) — 4 imágenes insertadas
- Título: "Así es la lujosa vida de Lila Morillo — la mansión en Miami, el Puma y el perdón"
- Prompts CSV: 00:05 mansión Miami, 00:44 billetes dólar, 01:49 pareja artistas TV años 70, 02:13 auto deportivo descapotable lujo

### Notas sobre Lilibeth Morillo
- Carpeta: `/Users/anyelo/Downloads/Canales/lilibeth_morillo/`
- Personaje viva: "Así es la lujosa vida de..."
- Guion: `lilibeth_morillo.txt` (24,654 chars)
- Variante D (Drama primero) — distanciamiento El Puma
- Key: Rolls-Royce Phantom, Lamborghini Aventador naranja, mansión Florida waterfront con muelle privado
- Video final: `lilibeth_morillo_final.mp4` (213 MB, 25.3 min) — 4 imágenes insertadas
- Título: "Así es la lujosa vida de Lilibeth Morillo — el Rolls, el Puma y su propia gloria"
- Prompts CSV: 00:05 mansión Florida orillas del agua, 00:20 Rolls-Royce Phantom negro Beverly Hills, 02:07 trofeo dorado gala TV latinoamericana, 02:51 mujer café piscina amanecer

### Notas sobre Cantinflas
- Carpeta: `/Users/anyelo/Downloads/Canales/cantinflas/`
- Personaje fallecido (1993): "Así fue la lujosa vida de..."
- Guion: `cantinflas.txt` (23,029 chars — ligeramente bajo, ~27 min)
- Variante D (Drama primero) — misterio de los $70 millones primero
- Key: $1.5M/año en los 50s, mansión Acapulco $13M, Hacienda La Purísima 400ha, rancho 800ha, avión privado, colección arte, Globo de Oro, Chaplin lo llamó "el mejor comediante vivo"
- Gancho central: 70 millones desaparecidos → banco solo tenía 13,000 pesos
- Video final: `cantinflas_final.mp4` (29 MB, ~25 min)
- Título: "Así fue la lujosa vida de Cantinflas — Chaplin, el Globo de Oro y los 70 millones perdidos"
- Prompts CSV: 00:05 mansión Acapulco vista al mar, 00:46 bóveda bancaria vacía billetes dólar, 01:19 carpa de circo Ciudad de México años 30, 02:03 niño bolero Tepito principios siglo XX

---

## 17. NOTIFICACIONES TELEGRAM

Configurado para avisar al celular cuando termina cada render.

- **Token:** guardado en `~/.telegram_token`
- **Chat ID:** guardado en `~/.telegram_chat_id`
- **Integrado en:** `render.py` → función `_telegram_notify()` al final de main()
- **Función:** al terminar el render envía mensaje con nombre del archivo, duración y tamaño
- **Sin dependencias externas:** usa solo `urllib` (stdlib Python)

---

## 18. NOTAS TÉCNICAS RENDER.PY (lecciones aprendidas)

### Problema del preset y velocidad
- **NUNCA usar `-preset fast`** en `apply_effects()` — con 363 clips tarda horas
- **Siempre usar `-preset ultrafast`** en todos los ffmpeg calls del render
- **NO añadir `scale=1280:720` en `apply_effects()`** — escalar cada clip individualmente multiplica el tiempo por 363
- **NO añadir `scale=1280:720` en el concat final** — escalar 25 min de video completo también tarda mucho
- **Solución:** dejar que el video salga en la resolución nativa de los clips (640x360 si YouTube no da más). El usuario puede escalar en CapCut si necesita 1080p.

### Resolución de los clips
- YouTube bloquea alta calidad sin PO Token → clips suelen quedar en 640x360
- clips.py intenta: cookies Chrome + web client → tv_embedded → web_creator → best fallback
- La resolución 640x360 es aceptable para YouTube, el algoritmo no penaliza

### Punto de parada acordado con el usuario
- Claude **solo se detiene** cuando muestra los 4 prompts de imagen (widget con botón copiar)
- Luego de que el usuario confirma que los clips están en `imagenes/`, Claude renderiza sin más preguntas
- No preguntar nada salvo algo muy importante

### Limpieza de carpetas temp
- Los renders cancelados dejan carpetas en `/var/folders/.../T/render_*/` con cientos de clips
- Limpiarlas antes de re-renderizar: `rm -rf /var/folders/.../T/render_*/`
- El render activo siempre tiene la carpeta más reciente (usar `ls -dt | head -1`)

---

## 19. HERRAMIENTAS IMPLEMENTADAS EN SESIÓN JULIO 2026

### run_timeout.sh
- **Ubicación:** `/Users/anyelo/Downloads/Canales/run_timeout.sh`
- **Problema resuelto:** macOS no tiene el comando `timeout` (de GNU coreutils)
- **Solución:** background process + watcher con `sleep` + `kill`
- **Uso:** `bash run_timeout.sh <segundos> <etiqueta> <comando...>`
- **Timeouts acordados:**
  - TTS (AI33 API): 300s
  - SRT (AssemblyAI): 360s
  - Cortar clips (clips.py): 900s
  - Render (render.py): 3600s
- **Al timeout:** mata el proceso, envía Telegram + macOS alert, sale con código 124

### timing.py
- **Ubicación:** `/Users/anyelo/Downloads/Canales/timing.py`
- **Propósito:** registrar tiempo de cada paso del pipeline y mostrar tabla resumen al final
- **Uso:**
  ```bash
  python3 timing.py start <carpeta> <paso>   # al iniciar el paso
  python3 timing.py end   <carpeta> <paso>   # al terminar
  python3 timing.py report <carpeta>         # tabla resumen al final
  ```
- **Pasos registrados:** descargar_audio, hacer_guion, tts_audio, cortar_clips, srt_transcripcion, prompts_imagen, renderizar_video
- **Guarda:** `<carpeta>/timing.json`

### srt_single.py (corrección crítica)
- **Fix aplicado:** el glob excluye archivos `_src` y `_test` y ordena con `sorted()`
- **Línea crítica:** `mp3s = sorted([f for f in char_folder.glob("*.mp3") if "_test" not in f.name and "_src" not in f.name])`
- **Problema original:** tomaba `raul_velasco_src.mp3` en lugar de `raul_velasco.mp3`

### Flujo de alertas
- Notificaciones Telegram + macOS en 2 momentos:
  1. Cuando se muestran los 4 prompts de imagen (parada obligatoria)
  2. Cuando termina el render

### Verificación post-lanzamiento
- Después de lanzar cualquier proceso en background, esperar 30s y leer el log
- Confirmar que el archivo correcto está siendo procesado ANTES de reportar al usuario
- Si hay error → reportar inmediatamente y corregir

---

## 20. FORMATO CSV PROMPTS DE IMAGEN

- **Archivo:** `<personaje>/<personaje>_prompts.csv`
- **Campos:** `seg_inicio,prompt`
- **seg_inicio:** timestamp HH:MM:SS donde se inserta la imagen en el video
- **Estilo de prompts:** en inglés, "Cinematic hyperrealistic photo of...", escenas específicas del guion
- **Inserción:** render.py lee el CSV y en cada timestamp reemplaza 6 segundos del video con la imagen animada
- **Imágenes van en:** `<personaje>/imagenes/1.mp4`, `2.mp4`, `3.mp4`, `4.mp4`
