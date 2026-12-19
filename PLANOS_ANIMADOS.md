# Planos animados: reglas para cualquier video

Leer antes de integrar a /pipeline. Todavía es un generador aparte.

## Archivos
- `generar_timeline_atlas.py`: elige dónde va cada plano.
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
- El generador de timeline debe solo AGREGAR planos sobre el timeline de /pipeline, sin rehacerlo ni rellenar con Flow.
- Crear o revisar contra el prompt real: #03, #07, #09, #11, #13, #35.
