---
name: feedback-zip-ultimo-sin-preguntar
description: Si el ZIP más reciente cuadra con el total de segmentos, usarlo sin preguntar. No mostrar botones V1/V2.
metadata:
  type: feedback
---

ZIP más reciente que cuadra con N segmentos → usarlo directamente, sin preguntar al usuario.

**Why:** El usuario ya eligió ese ZIP al generarlo; preguntar es ruido innecesario.

**How to apply:** Cuando el ZIP más reciente tiene exactamente N imágenes == N segmentos del timeline, proceder con harvester inmediatamente. Solo preguntar si hay 2+ ZIPs que cuadran Y el más reciente NO es uno de ellos.
