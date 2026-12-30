"""Cierre COMÚN de la línea de tiempo para cualquier arco: planos animados, fichas, imágenes, mezcla y relleno.
Lo que se agregue aquí (o a las animaciones) lo toman todos los arcos que lo llamen. Cada arco conserva su guion y sus reglas.
  from cerrar_timeline import cerrar;  segmentos = cerrar(carpeta, segmentos, arco=8)"""
import json, pathlib

import animaciones


def cerrar(carpeta, segmentos, arco, nuevo=False):
    carpeta = pathlib.Path(carpeta).resolve()
    out_file = carpeta / "05-montaje" / "timeline.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    (out_file.parent / "arco.txt").write_text(str(arco))

    try:  # fotos del personaje: solo con una cara clara y recortadas con la cara centrada (que ningún plano la corte)
        fp = carpeta / "fotos_protagonista"
        if fp.exists() and any(fp.iterdir()) and not (carpeta / "fotos_buenas.json").exists():
            import encuadrar_fotos
            encuadrar_fotos.main(str(carpeta))
    except Exception as e:
        print(f"  ⚠ sin revisión de caras en las fotos: {str(e)[:100]}")

    try:  # REGLA DE ARCO: cada arco con SUS triggers; Flow solo para escenas específicas (reglas_triggers.py)
        import reglas_triggers
        segmentos = reglas_triggers.solo_flow_especifico(segmentos, arco)
    except Exception as e:
        print(f"  ⚠ sin regla de triggers por arco: {str(e)[:100]}")
    import agregar_planos
    from agregar_planos import agregar
    if nuevo:       # timeline_nuevo.py ya decidió el tipo de cada tramo: agregar_planos solo da ESTILO a sus planos, no rellena cuotas por minuto
        _guardado = (agregar_planos.POR_MINUTO, agregar_planos.CADA)
        agregar_planos.POR_MINUTO, agregar_planos.CADA = 0, 1e9
    try:
        if not nuevo:       # el timeline nuevo ya trae cada plano con su estilo (tabla de momentos): agregar_planos no pone ni cambia nada
            segmentos = agregar(carpeta, segmentos)
    finally:
        if nuevo:
            agregar_planos.POR_MINUTO, agregar_planos.CADA = _guardado
    if nuevo:       # el estilo de la tabla de momentos manda sobre las reglas de palabras
        import timeline_nuevo
        segmentos = timeline_nuevo.reaplicar_estilos(pathlib.Path(carpeta), segmentos)
    out_file.write_text(json.dumps({"visual_timeline": segmentos}, ensure_ascii=False, indent=2), encoding="utf-8")

    try:  # tiempos por palabra (Whisper): las fichas entran cuando el audio dice el dato
        fw = carpeta / "05-montaje" / "whisper_palabras.json"
        mp3s = [m for m in sorted(carpeta.glob("*.mp3")) if not m.name.startswith("_")]
        if not fw.exists() and mp3s:
            import tiempos_palabras
            tiempos_palabras.escuchar(mp3s[0], fw)
    except Exception as e:
        print(f"  ⚠ sin tiempos por palabra: {str(e)[:100]}")

    if animaciones.permitida(carpeta, "fichas"):
        try:  # fichas de datos del guion en lugar de algunos planos (solo texto; se aprueban en la página)
            import fichas_datos
            fichas_datos.proponer(carpeta)
        except (Exception, SystemExit) as e:
            print(f"  ⚠ sin fichas de datos: {str(e)[:120]}")

    try:  # imágenes reales en los huecos y relleno, para aprobarlos en la página
        import agregar_imagenes, armar_relleno, mezcla_relleno
        if not nuevo:       # en el timeline nuevo las imágenes ya están decididas por tramo; los huecos son para clips de YT
            agregar_imagenes.proponer(carpeta)
            agregar_imagenes.proponer(carpeta, 900)  # después del min 15 no hay planos: imágenes web y clips
        mezcla_relleno.autodetectar(carpeta)
        armar_relleno.propuesta(carpeta)
    except Exception as e:
        print(f"  ⚠ sin imágenes reales en el timeline: {str(e)[:100]}")
    try:  # REGLA: personas nombradas = imagen real (nunca Flow) · dos Flow seguidos no van · ningún plano pasa de 8 s
        import personas_reales
        personas_reales.aplicar(carpeta, colas=not nuevo)
    except Exception as e:
        print(f"  ⚠ sin regla de personas reales: {str(e)[:100]}")
    return json.loads(out_file.read_text(encoding="utf-8"))["visual_timeline"]
