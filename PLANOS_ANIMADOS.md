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

## Frase en pantalla
En `planos_elegidos.json`, `frase` (idea corta y completa, sacada de lo que se oye) manda sobre el recorte automático del #10. El nombre en pantalla sale de la carpeta sin `_vN` ni `_integrado`.

## Foto siempre
Todo plano lleva foto del personaje. Sin fotos en `fotos_protagonista/` (o `imagenes/`) el render se bloquea. Toda plantilla nueva debe aceptar la prop `foto`.

## Llamados a la acción
Si el segmento pide suscripción/like, el plano es siempre #03 y muestra "Dale like · Suscríbete · Campanita".

## Estilos descartados
#17 Vitral y #29 Ukiyo-e (lo ve infantil): no usar en videos nuevos. Lista en `DESCARTADOS` de `agregar_planos.py`.

## Repetición de estilos
Un estilo no vuelve antes de 12 planos (`DISTANCIA`), aunque venga pedido en `planos_elegidos.json`.

## Estilos tomados de VidRush (plantilla `atlas_templates/vidrush.tsx`)
No son del Atlas; el usuario los aprobó con la demo.
- **V01 Collage de Archivo:** clip YT en marco y dos afiches con fotos. Frases de infancia, época, historia, debut.
- **V02 Año Gigante:** un año o un monto de dinero; muestra solo el número ("25 - 27"). Los conteos de premios ("4 guantes de oro, 3 de plata") van a Cuaderno (#15) o Pizarrón (#13).
- **V03 Etiqueta de Color:** solo si se dice una cifra con su nombre ("11 guantes de oro").
Usan clips de `clips/` que no estén en el relleno y quedan anotados en `05-montaje/clips_en_planos.json`.
`planos_elegidos.json` puede fijar el texto con `frase`.

## Reglas del 2026-12-20
- Noticias (#26): el diario entra cuando se menciona la noticia; el titular (máx. 32) solo usa palabras que se oyen en el segmento; automático si no hay uno escrito.
- Diario siempre en blanco y negro (sin giro de color).
- Montos y años: número grande (V02/V01); la regla de repetición no los quita.
- Desactivados (no borrados): #17 Vitral, #29 Ukiyo-e, #30 Art Déco.
- Un plano ya renderizado no se vuelve a renderizar: para aplicar cambios de plantilla hay que mover su mp4.
- Cifras habladas (`numeros.py`, lo llama render.py): se pintan sobre lo que esté en pantalla al oírse; la lista queda en timeline.json -> "numeros" (borrarla para recalcular). No se repiten sobre los planos V01/V02.
- #33 Agujero Negro desactivado.
- Relleno de huecos en partes iguales: YT normal, foto grande con zoompan, YT en collage, foto chica/vertical con diseño (armar_relleno.py).
- Efectos de sonido (`efectos.py`, lo llama render.py): zumbido al entrar cada plano, y en la cinética (#10) uno por palabra (el usuario rechazó golpe y pop).
- Entrada de cada plano (variar.py): izquierda, derecha, arriba, abajo o acercamiento; va en secuencia por canal y queda en _config/animaciones_canal.json.
- Rótulos (`rotulos.py`, lo llama render.py): parentescos con nombre y fuentes; lista en timeline.json -> "rotulos".

## Lugares = mapa (regla de raíz, 2026-12-29)
Una ficha de fecha cuyo `detalle` es un lugar real («Pereira, Colombia») NO sale como tarjeta: sale un MAPA del país con zoom a la ciudad,
con la fecha arriba y el lugar abajo (`fichas_datos.render` → `planos_nuevos.lugar_de` / `mapa_lugar` → `MapaFicha` en `atlas_templates/fichas.tsx`).
Solo cuenta como lugar si trae país («Ciudad, País») o si el texto es un país. Para dos lugares se usa el recorrido V04.
