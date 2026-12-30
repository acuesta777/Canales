# Fixes y mejoras del skill plano_animado (Remotion)
> Pendiente de integrar al pipeline cuando esté todo aprobado

---

## 1. Fondo: video en lugar de imagen
- Usar `<Video src={staticFile("fondo.mp4")} muted loop />` en Composition.tsx
- El video de Pinterest (`assets/fondo_animado.mp4`) debe re-encodearse con ffmpeg a H.264 yuv420p antes de copiarlo al `public/`
- Remotion no soporta HLS/streams — siempre re-encodear:
  ```bash
  ffmpeg -y -i input.mp4 -c:v libx264 -crf 20 -preset fast -pix_fmt yuv420p -an \
    -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080" fondo.mp4
  ```
- El `fondo.mp4` se debe copiar **DESPUÉS** de `setup_remotion_project()` porque el setup puede recrear el `public/`
- Video global: `assets/fondo_animado.mp4` — copiarlo al `public/` de cada seg

## 2. Overlay oscuro sobre el fondo
- Agregar `<div style={{ position:"absolute", inset:0, background:"rgba(0,0,0,0.52)" }} />` entre el fondo y el SVG
- En Composition.tsx, justo antes del `<svg>`

## 3. Movimiento de cámara pronunciado (Ken Burns con pulso)
- Zoom +22% en cada beat (antes era +8% acumulativo suave)
- Pull-back de 7% entre beats
- tx/ty alternados para dinamismo
- handheld: dx±3.5px, dy±2.8px, rot±0.12deg (antes era la mitad)
- Lógica en `generar_camera_tsx()` — ver sección `kb_keys`

## 4. Ease in/out con movimiento real
- **noir_detective**: slide desde x=-500 con `Easing.out(Easing.cubic)`, sale deslizando derecha
- **tipo_cinetica**: scale 0→1 con `Easing.out(Easing.back)` (overshoot), sale con scale+fade
- **post_its (TextoGrande)**: slideY desde abajo + scale con back easing, `Easing` debe estar importado en `Piezas.tsx`
  - Fix crítico: `import { interpolate, useCurrentFrame, Easing } from "remotion"` en PIEZAS_TSX

## 5. Título "EXPEDIENTE" quitado del noir_detective
- El noir_detective tenía un header fijo con "E X P E D I E N T E" — eliminado

## 6. Fondo correcto por segmento
- Con `--force`, reemplazar el fondo desde `03-imagenes/` usando `seg_id % len(imgs)`
- Si hay `assets/fondo_animado.mp4`, usarlo como fondo global para todos los segs

## 7. PENDIENTE: espacio vacío al inicio del clip
- **Problema**: beats sincronizados al SRT aparecen tarde (ej: t=4.46s) dejando fondo vacío
- **Solución incorrecta intentada**: normalizar t_ins[0]=1.0s → mueve el espacio al final
- **Solución correcta pendiente**: ajustar `start_seconds` del segmento en el timeline
  - Mover `start_seconds -= (primer_beat_t - 1.0)` y `duration += (primer_beat_t - 1.0)`
  - Así el clip empieza 1s antes del primer beat en el audio real
  - Implementar en `generar_timeline_riqueza.py` al detectar segmentos `type=plano_animado`

## 8. Race condition al renderizar en paralelo
- El `--force` con múltiples estilos en paralelo corrompe `World.tsx` porque todos escriben al mismo directorio
- **Siempre renderizar estilos en SECUENCIA**, no en paralelo

---

## Estado actual del skill
- Archivo principal: `generar_plano_animado.py`
- Video de fondo global: `assets/fondo_animado.mp4` (Pinterest, re-encodeado)
- Estilos disponibles: `noir_detective`, `tipo_cinetica`, `mapa_transporte`, `post_its`, `three_globo`
- Auto-detección de estilo: `_detectar_estilo()` por keywords en los beats
