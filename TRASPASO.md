# Traspaso — 2026-12-28

## Cómo tratar al usuario
- Español sencillo y corto. No preguntar lo obvio. No inventar ni cambiar lo que pide.
- «La app es el producto»: todo debe funcionar desde la app (http://localhost:5097/crear). En el chat solo programar y probar; no cargar resultados a mano en sus proyectos.
- No publicar ni hacer commit sin que lo pida.

## Dónde está todo
- Carpeta: /Users/anyelocuesta/Downloads/Canales (rama planos-animados, todo sin commit).
- Reiniciar la app: `launchctl kickstart -k gui/$(id -u)/com.canales.estilos`
- Video en curso: José Luis Rodríguez «El Puma», arco 2, canal «Tras la verdad» (1008), proyecto 07fe089d.
  Ángulo que toca: las hijas (Padre + REPUDIO + sus Hijas; «ellas saben lo que hicieron»).
  Siguiente paso: recargar, «Elegir este», «Crear video con esto», «Investigar», título, guion.

## Hecho hoy
- angulo_web.py: ángulos con pleito/frase/respuesta/hueco, palabras de búsqueda fijas, miniatura, orden (familia+conflicto, vistas, puntos),
  estructura con desvíos solo arco 2 y >30 min, promesas «Hoy vas a descubrir» de un solo conflicto, botón Rechazar.
- base_angulos.py → config/temas_ganadores.json: 14 temas de La Verdad de los Famosos con vistas; la búsqueda la usa.
- otros_canales.py → config/canales_referencia.json: referentes por canal propio (desde Seguimiento o enlace) y videos del personaje con miniatura y vistas.
- rotacion.py: frases y rótulos que rotan por canal. Juez de preguntas en el semáforo.
- Reglas de guion (todos los arcos, escritor + validador + semáforo + checklist): no decir «se confirmó / no se confirmó / no hay datos»,
  no defender a nadie; sin confirmar pero dicho por alguien = «se rumora»; sin origen = se quita.
- La marca «ficción» se quita con personas reales (ese modo inventa hechos).

## Sin probar
- Búsqueda de ángulos con canales referentes agregados. Guion completo con las reglas nuevas. Render completo desde carpeta de canal.
- Desde el botón de la app no se ha probado «Rechazar» ni «Buscar otros ángulos» después del último cambio.

## Pendiente
- El usuario va a agregar 2 canales referentes y correr «Buscar otros ángulos».
- Arcos 5, 6, 7, 9 y 10: uno por uno, solo cuando lo diga.
