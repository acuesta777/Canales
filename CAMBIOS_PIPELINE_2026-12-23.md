# Cambios del pipeline — prueba Cabrera v3 (2026-12-22 / 23)
Leer junto a `CAMBIOS_PIPELINE_2026-12-21.md`. Todo es genérico (vale para cualquier personaje). Fallos y causas: `PRUEBA_FALLOS.md`.

## Reglas duras nuevas (también en `~/.claude/skills/pipeline/SKILL.md`)
1. **El render usa SOLO lo aprobado en el dashboard** (`clips_order`). `render.py` se niega si falta algo, si hay reciclados o imágenes de relleno. Claude nunca toca `clips_order`; antes de renderizar compara `/api/render_preview/<carpeta>` con `clips_order`, después `render_used_order.json`.
2. **Etiquetas de emoción AI33 cortas**: una frase, máx. 200 caracteres hasta fin de línea. `validar_guion_tts.errores_etiquetas` y `voz_opinion.revisar` bloquean si no (causó el cambio de tono a las 3:21).
3. **Check list antidesmonetización: si falla un punto no se avanza** (voz ni render). Solo se salta con `checklist_exento` en el metadata de un video, por orden expresa del usuario (hoy solo Cabrera v3). Mostrarlo siempre como lista ✅/❌.
4. **Descripción del pack de subida: siempre con créditos** de fotos (CC BY / CC BY-SA). `creditos.con_creditos(descripcion, carpeta)`; fuente = fichas `.json` junto a cada foto (`wm_*.json`), NO `licencias.txt` (se reescribe).
5. **Lo usado queda registrado en cuanto se aprueba la estructura (4.1)**: `python3 estructuras.py <carpeta> --guardar` (bloques, variante, hook, título, pregunta → historial + metadata.json). Al terminar el render: `historial.py registrar … --datos-clave … --version <n>`.
6. **El historial no se borra ni se achica** (`historial.guardar` se niega; `HISTORIAL_PERMITIR_BORRAR=1` solo el usuario). Copias con fecha y hora, candado `chflags uchg`, en `~/.claude/historial_pipeline/respaldos/` e iCloud; diario 3:15 (`com.anyelocuesta.historial-respaldo`). Viejos aparte en `historial_viejo_hasta_2026-12-22.json`.
7. **`upload_pack.json` es permanente**: copia legible `upload_pack.md` y copia en el segundo cerebro (`RAW/<fecha>-pack-subida-<personaje>.md`); los dos de la carpeta con candado. No subir sin orden del usuario (subida privada por defecto).
8. **`borrar-proyectos-mes`** solo borra carpetas con mp4 Y `upload_info.json` (subidas); nunca un video sin subir.

## Arreglos en scripts
- `armar_relleno.py`: antes del min 15, si no hay tramo YT buscado para el hueco, el relleno es FOTO del personaje (no tramos al azar del referente); `propuesta` reserva huecos para fotos nuevas.
- `fotos_commons.py` (nuevo): baja fotos libres de Wikimedia Commons (`--categoria`, `--nombre`), con ficha `.json` y crédito. Se corre ANTES de "Aprobar y armar" si hay pocas fotos.
- `generar_clips_remotion.py`: el caché del plano comprueba que el mp4 dure lo que su hueco; si el plano se alargó, lo vuelve a renderizar.
- `timeline_approval.py`: cada fila de la tabla tiene su propio número (los huecos ya no repiten el del siguiente segmento).
- `pasos.py`: el control de pasos se detiene en el paso del render aunque se llame "Check list final en verde y render".
- `verificar_render.py` y `~/.claude/pipeline-guard.sh`: cuentan como Flow solo segmentos con prompt y que no sean `plano_animado`/`imagen_web` (falso "Solo 23/122").
- `creditos.py`: lee fichas de Commons y agrupa por autor/licencia (tope 5000 caracteres).
- `estructuras.py`: `pasar_a_metadata` y `--guardar`.
- Respaldos `.pre-*` / `.bak` de cada script modificado junto al original.

## Pendiente (sin arreglar)
- `separar_planos` recorta en bordes de bloques SRT (a mitad de frase): 8 planos de Cabrera v3 siguen cortándose antes de acabar; hace falta recortar en fin de ORACIÓN y avisar si una regla obliga a cortar.
- El botón de aprobar del dashboard debe guardar exactamente el orden visible.
- Afinidad mínima CLIP para clips YT antes del min 15; avisar en 1.4 si el referente no cubre el guion.
- Cabrera v3: 37 imágenes web sin licencia conocida; subida pendiente; miniatura la hace el usuario.

## 2026-12-23 — Rótulos de origen y fecha
- `rotulos.py`: rótulo por imagen (IMAGEN ILUSTRATIVA / FOTO; las de IA sin rótulo) y FECHA cuando el audio dice día y mes.
- `render.py`: le pasa a `rotulos.poner` lo que sale en pantalla y sus tiempos.
- Probado con 2 imágenes sueltas; falta un render completo.
