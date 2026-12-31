# REGLAS DURAS — Canal YouTube Pipeline

## ⛔ CARGAR /pipeline AL INICIO DE CADA SESIÓN DE PRODUCCIÓN

Antes de producir cualquier video, invocar `/pipeline` para cargar el skill completo en contexto.
El conocimiento destilado vive también en `/Users/anyelocuesta/Downloads/MY SEGUNDO CEREBRO/WIKI/pipeline.md`.

## ⛔ PROMPTS IA — NUNCA CARAS EN PRIMER PLANO

**OBLIGATORIO en todos los arcos, todos los canales, todos los scripts de timeline.**

Los prompts de imagen IA (Flow, muapi, ai33pro) **NUNCA** deben producir caras en primer plano.

**Por qué:** Las caras generadas no se parecen al personaje real. Describir un personaje real puede infringir las políticas de Google Flow.

**Encuadres prohibidos:** `close-up face`, `portrait`, `face shot`, `extreme close-up`, cualquier prompt donde la cara sea el elemento principal.

**Encuadres permitidos:**
- Siluetas: `silhouette of a person`
- Espaldas: `figure seen from behind`
- Planos generales: `wide shot`, `aerial view`, `crowd scene`
- Plano medio bajo: `medium shot from the waist down`
- Solo manos: `hands only`
- Fuera de foco: `figure blurred in background`
- De lejos: `distant figure walking away`

Esto aplica también al `auto_fix_prompts` del `generar_timeline_*.py` — si corrige un prompt hacia primer plano de cara, revertir a plano general.

---

## ⛔ RENOMBRAR SESIÓN AL DETECTAR EL PERSONAJE

**OBLIGATORIO** — en cuanto identifiques el personaje (al abrir la URL o al leer el título del video), llamar inmediatamente:

```
mcp__ccd_session_mgmt__set_session_title(session_id="self", title="<Personaje> — Arco <N> <tipo>")
```

Hacerlo ANTES de cualquier otra acción del pipeline. No esperar al guion. No esperar confirmación del usuario.

---

## ⛔ GUION: ESCRIBIR A LONGITUD CORRECTA EN UN SOLO WRITE

**NUNCA** escribir el guion corto y expandirlo en rondas de edits.
Expandir en rondas cuesta el doble de tokens que escribirlo bien la primera vez.

**Cálculo obligatorio ANTES de abrir el archivo:**
- Arco 1 / Arco 3 PVA: 24,500 chars ÷ bloques = chars por bloque
- **Arco 2: ~50,000 chars (rango válido 45,000–55,000), como los canales de referencia (medido 2026-12-29: 48,000–52,000 chars, ~65 min).** 50,000 ÷ 9 bloques = ~5,500 chars por bloque
  - Arco PVA (9 bloques) = ~2,700 chars por bloque
  - Arco 1 (11 bloques) = ~2,200 chars por bloque
- Escribir cada bloque a esa longitud en el **primer y único Write**
- Margen aceptable: **±10% del total** (para 24,500 → rango válido: 22,050–26,950 chars)
- `wc -m` una sola vez al final — si cae en ese rango, listo. No expandir.

---

## ⛔ FOTOS DEL PROTAGONISTA — CARD CIAN EN EL POOL YT

**Cuando el usuario indique al empezar que tiene fotos del protagonista:**

⛔ **PASO 1 — OBLIGATORIO junto con clips.py, en el mismo mensaje, sin excepción:**

Clasificar con PIL y animar según tamaño — DOS comandos en paralelo:

```python
# Paso 1a — Clasificar con PIL
from PIL import Image
import pathlib, subprocess

fotos_dir = pathlib.Path('veo-folder-1/<personaje>/')
grandes, chicas = [], []
for f in sorted(fotos_dir.iterdir()):
    if f.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'): continue
    img = Image.open(f); w, h = img.size; kb = f.stat().st_size/1024
    (grandes if w>=1000 and h>=700 and kb>=50 else chicas).append(f)
print(f"Grandes: {len(grandes)}, Chicas: {len(chicas)}")
```

- **Grandes** → `zoompan_clip.py` z=1.5 → guardar en `clips/` con prefijo `foto_g_`
- **Chicas** → `render_fotos_protagonista_v2.py` (Ken Burns, fondo cuadriculado) → guardar con prefijo `foto_c_`

```bash
python3 render_fotos_protagonista_v2.py <nicho>/<personaje>/ > logs/fotos_<personaje>.log 2>&1 &
```
Si no se lanza aquí, las fotos NO aparecen en el dashboard. No hay excusa para omitirlo.

⛔ **ANTES de lanzar dashboard.py — construir clips_order en metadata.json:**
```python
import json, pathlib, random
carpeta = pathlib.Path('<nicho>/<personaje>')
tl = json.loads((carpeta/'05-montaje'/'timeline.json').read_text())
flow_before_min3 = sum(1 for s in tl['visual_timeline'] if s.get('source')=='flow' and s.get('start_seconds',0) < 180)
fotos = sorted([f.name for f in (carpeta/'clips'/'fotos').iterdir() if f.suffix=='.mp4'])
yt    = sorted([f.name for f in (carpeta/'clips').iterdir() if f.suffix=='.mp4'])
random.shuffle(yt)
pool_split = max(flow_before_min3, 6)
order = fotos[:pool_split]
for yt_c, foto in zip(yt, fotos[pool_split:]):
    order += [yt_c, foto]
order += yt[len(fotos[pool_split:]):]
meta = json.loads((carpeta/'metadata.json').read_text()) if (carpeta/'metadata.json').exists() else {}
meta['clips_order'] = order
(carpeta/'metadata.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False))
```
→ Fotos al inicio del pool, YT/foto alternados desde el minuto 3.
→ Si se rechaza una foto, reemplazar con otra foto (no con YT).

El timeline.json **NO cambia** — las fotos son clips del pool, no inserts de footage.

**Tres tipos de cards en el dashboard:**
- 🟣 **FLOW** (`#7c3aed`) — imágenes IA generadas con Google Flow (fijas)
- 🩵 **FOTO** (`#00bcd4`) — fotos del protagonista animadas (pool, reordenables)
- 🟠 **YT** (`#ff6b35`) — clips de YouTube del personaje (pool, reordenables)

---

## ⛔ TRANSCRIPT = FUENTE PRIMARIA DEL GUION

**SIEMPRE** descargar y leer el transcript completo con `yt-dlp --write-auto-sub` antes de escribir una línea.
Buscar en internet **solo lo que el transcript no cubra** (cifras de fortuna, fechas no mencionadas).
NUNCA asumir nacionalidad, datos biográficos ni personajes a partir del título del video.

## ⛔ ARCO 10 — RIQUEZA + TRAGEDIA

Script de timeline: `generar_timeline_riqueza_tragedia.py`

Reglas duras:
- Hook = lista propiedades en ráfaga (nombre + ciudad + precio) — estilo Raphael
- LA NOTICIA (tragedia) va en B7 — NUNCA antes del B5
- Triggers de crisis (hospital, icu, ambulance…) solo desde B7 en el timeline
- Título: `"La fortuna de [X] tras conocerse [la terrible noticia / su hospitalización / su muerte]"`
- NO correr validar_arco.py ni validador_guion.py
- **LA NOTICIA puede ser vida triste actual (no solo muerte/enfermedad):** si el video trata de "cómo vive hoy" en condiciones tristes, la tragedia = deterioro económico/social actual. Narrar sin revelar enfermedad no confirmada. NUNCA especular sobre muerte si no está documentada. Si el personaje sigue vivo con vida triste → B7 = "lo que quedó de todo ese lujo / cómo terminó viviendo" sin diagnosticar ni matar al personaje.
- El guion debe seguir el arco 10 de forma explosiva nombrando propiedades y sembrando seeds de la tragedia en los bloques previos a B7, sin revelar la noticia antes de B7.

---

## ⛔ TIMELINE NUEVO — un solo generador (2026-12-29)

La línea de tiempo se arma con `timeline_nuevo.py` (código corta los tramos de 3–8 s → IA etiqueta → reglas deciden el tipo). Documento completo:
**`TIMELINE_NUEVO.md`**. Reglas duras: personas = imagen real (nunca Flow); Flow solo para COSAS y solo con los triggers que el usuario confirmó
para ese arco (`reglas_triggers.py`, `CONFIRMADOS`); **al crear un arco, PREGUNTAR al usuario sus triggers de Flow, nunca copiarlos**; lugar = mapa con
zoom; ningún plano pasa de 8 s (fichas de lista/recorrido, 12 s); un estilo se puede repetir en el mismo video si cambian color, fondo y animación.
