# Planos animados: reglas para cualquier video

Leer antes de integrar a /pipeline. Todavía es un generador aparte.

## Archivos
- `agregar_planos.py`: `generar_timeline_riqueza.py` lo llama solo; pone planos en los huecos sin tocar los Flow.
- `generar_timeline_atlas.py`: tabla de triggers y estilos (ya no se usa para hacer el timeline).
- `generar_clips_remotion.py <nicho>/<personaje> --seg N`: renderiza un plano.
- `montar_planos.py <nicho>/<personaje>/`: monta el video con la locución.
- `atlas_templates/`: una plantilla por estilo. El diseño vive aquí.

## Reglas
- Usar el prompt real del Atlas SEN6 (web) adaptado al segmento. Nunca inventarlo.
- Todo genérico: sirve para cualquier guion y personaje.
- 4 planos por minuto, separados, sin repetir estilo cercano.
- Duración según lo que se dice, máximo 10 s. El plano empieza en la frase que lo activa.
- Sin trigger de plano ni de Flow: se deja libre para clip de YouTube.
- Fotos: carpeta del personaje; si no hay, API de Brave (revisar persona y derechos).
- Con foto: #16, #18 (retrato en tinta), #21, #22, #23, #26.
- Titular del diario (#26): corto y de lo que se oye en ese segmento.

## Falta para integrar
- Integrado solo en riqueza. Cuando quede bien, llevarlo a todos los arcos de /pipeline.
- Redactar los titulares de los #26 que avise `agregar_planos.py`.
- Crear o revisar contra el prompt real: #03, #07, #09, #11, #13, #35.

## Estilos del Atlas (2026-12-19)
Los 19 estilos pedidos ya tienen plantilla en atlas_templates/ y están conectados en generar_clips_remotion.py (_tsx_con_foto) y agregar_planos.py (TEMAS / NUEVOS). Pendiente: elegir la foto según la frase (hoy rota por número de segmento), bajar la frecuencia de Diario Antiguo, titulares de #26 y llevarlo a los demás arcos.

## Elegir el plano por segmento
`05-montaje/planos_elegidos.json` manda sobre las reglas. Tras generar el timeline, Claude lee cada plano y escribe
`{"<segundo de inicio>": {"atlas_id": "#31", "foto": "<archivo>", "motivo": "...", "titular": "solo #26, máx 32"}}`
(tolerancia 4 s, solo estilos de CON_PLANTILLA), y vuelve a generar. Sin archivo, decide `elegir()` por tema y uso.
Los planos mandan sobre Flow: si un minuto no llega a 4, se quita el Flow necesario.
