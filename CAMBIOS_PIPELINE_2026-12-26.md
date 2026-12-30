# Cambios del 26-12-2026 (panel en http://localhost:5097/panel; reiniciar: `python3 instalar_arranque.py reiniciar`)

## Guion
- Lo no verificado NO se dice; como mucho un rumor, una sola vez («se rumora»). Nada de ángulos o títulos de «verificación», «mitos» o «lo que nadie comprobó» (`escritor_guion.SIN_NOTAS`, `ideas_web.py`, SKILL del pipeline, `riqueza.md`).
- Antes de escribir se leen las lecciones del canal: `config/aprendizajes/<canal>.md`.

## Rendimiento (`aprendizajes.py`)
- Cada 7 días analiza cada canal conectado. Solo videos subidos desde el 26-12-2026 (`DESDE`), públicos y con 3 días o más. Los videos viejos NO se analizan.
- La retención necesita «YouTube Analytics API» activada en el proyecto de Google de cada canal (clarida Budista: ya).
- El CTR no sale por la API: el usuario pasa capturas de Studio (título, impresiones, CTR). Pendiente: guardarlas y usarlas en el reporte cuando mande la primera.

## Canales (`mis_canales_web.py`, menú «Conexiones»)
- Estado de cada conexión, reconectar, «Copiar enlace» (se pega en incógnito o en el perfil del canal, en esta misma Mac) y rendimiento por video.
- Solo clarida Budista (canal «Cazador Historias») está reconectado. Si se caen cada 7 días: el proyecto está en modo «Prueba».
- `youtube_upload.py` se relanza solo con el Python que tiene las librerías de Google.
- Subido hoy como privado: María Gabriela (cola), https://youtu.be/YGX-tiUVqhA; sin miniatura y sin monetización.

## Panel
- Menú: Producir (Ideas, Crear video, Proyectos, Cola) · Canales (Conexiones, Seguimiento, Historial) · Parámetros (Estilos, Títulos, Animaciones, Consumo).
- Proyectos: botones Todos / En proceso / Completado; la tarjeta dice el paso. «Crear guion» abre el borrador que ya exista.
- Seguimiento: filtro por tema e idioma, idioma corregible en cada tarjeta, suscriptores leídos de la página si YouTube bloquea.

## Render
- Arco 8: `recuadro_audio.py` pone onda y transcripción mientras suena la intro (etiqueta «ÚLTIMA HORA»). El proyecto de CapCut no lo incluye. No probado en un render completo.
