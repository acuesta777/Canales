#!/usr/bin/env python3
"""Crea variantes de ANIMACIÓN de cada plantilla sin cambiar su diseño. Una sola vez; al armar no cuesta nada.
    python3 variantes.py <carpeta_video> [ids...]      (la carpeta aporta fotos y nombre para probar)
Cada variante se renderiza y su cuadro final se compara con el original: si el diseño cambió, se descarta."""
import json, os, pathlib, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
import generar_clips_remotion as g

IDS = "V02 #01 #03 #05 #07 #08 #09 #10 #11 #12 #13 #14 #15 #16 #18 #19 #20 #21 #22 #23 #26 #27 #28 #31 #32 #34 #35 #36 #37 #40 #42".split()
IDEAS = [
 "ORDEN INVERTIDO: empieza por lo que hoy aparece al final (foto o remate), primero enorme en el centro y después retrocede a su sitio; los títulos se escriben letra por letra como máquina de escribir; el fondo y marcos aparecen de últimos.",
 "POR PIEZAS: el fondo ya está; cada bloque entra solo, uno a la vez y bien separado en el tiempo, cada uno desde un borde distinto con golpe seco; los títulos caen palabra por palabra.",
 "REVELADO: nada vuela ni crece; todo está quieto en su sitio y se va destapando con máscaras (clipPath): barrido diagonal, círculo que se abre sobre la foto, líneas que se dibujan, texto que sube desde una línea oculta.",
 "PLIEGUE 3D: el conjunto se despliega como una hoja o una puerta con rotateX/rotateY y perspectiva, por mitades; luego los contenidos aparecen girando sobre su propio eje, de abajo hacia arriba.",
 "IMPRENTA: la escena se imprime de arriba hacia abajo por franjas horizontales alternas izquierda y derecha; los títulos se estampan como un sello que cae desde muy grande; la foto se revela de gris claro a nítida."]
CUANTAS = {"diario_26": 4, "brillo_03": 3, "vidrush": 3}   # los estilos que más se repiten en un video
FRASE = "Cuatro mil millones de dólares, esa es la cifra que varios medios le atribuyen hoy."


def construir(aid, carpeta, d, forzada=None):
    seg = {"segment_id": 7, "atlas_id": aid, "atlas_style": aid, "duration": 5.0, "covers_text": FRASE, "plano_tipo": "frase",
           "periodico": {"titular": "LA CIFRA QUE VARIOS MEDIOS"}}
    (d / "public").mkdir(parents=True, exist_ok=True)
    if not (d / "node_modules").exists():
        os.symlink(RAIZ / "atlas_templates" / "_base" / "node_modules", d / "node_modules")
    foto = g._pick_foto(seg, carpeta, d / "public")[0]
    # algunas plantillas leen fotos de la carpeta de trabajo del segmento
    pub = carpeta / "_trabajo" / "seg07" / "remotion" / "public"
    pub.mkdir(parents=True, exist_ok=True)
    for nombre in ("retrato.jpg", foto):
        (pub / nombre).write_bytes((d / "public" / foto).read_bytes())
    os.environ.pop("FORZAR_VARIANTE", None)
    if forzada:
        os.environ["FORZAR_VARIANTE"] = str(forzada)
    g.ULTIMA_PLANTILLA = None
    tsx = g.build_tsx(seg, None, foto, carpeta)
    for f in pub.iterdir():   # lo que la plantilla haya dejado para este plano
        if f.is_file():
            (d / "public" / f.name).write_bytes(f.read_bytes())
    return tsx, g.ULTIMA_PLANTILLA


def renderizar(d, tsx, salida):
    # con package.json propio, Remotion usa la copia compartida del navegador y no baja otra
    (d / "package.json").write_text((RAIZ / "atlas_templates" / "_base" / "package.json").read_text())
    (d / "Composition.tsx").write_text(tsx)
    (d / "index.tsx").write_text('import {registerRoot, Composition} from "remotion";\nimport {MetroComp, FPS, DURACION_F} from "./Composition";\n'
        'export const R=()=>(<Composition id="Composition" component={MetroComp} durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080}/>);\nregisterRoot(R);\n')
    r = subprocess.run(["npx", "remotion", "render", "index.tsx", "Composition", str(salida), "--overwrite", "--muted", "--scale=0.3333333333333333",
                        "--timeout=120000", "--bundle-cache=false"], cwd=d, capture_output=True, text=True, timeout=600)
    return "" if r.returncode == 0 else (r.stderr or r.stdout)[-900:]


def parecido(a, b, t):
    r = subprocess.run(["ffmpeg", "-ss", str(t), "-i", str(a), "-ss", str(t), "-i", str(b), "-frames:v", "1", "-lavfi", "ssim", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"All:([\d.]+)", r.stderr)
    return float(m.group(1)) if m else 0.0


def una(plantilla, aid, carpeta, i):
    """plantilla: nombre del .tsx original."""
    destino = RAIZ / "atlas_templates" / "variantes" / pathlib.Path(plantilla).stem / f"v{i + 1}.tsx"
    base = carpeta / "_trabajo" / "variantes" / pathlib.Path(plantilla).stem
    if destino.exists():
        return "ya estaba"
    original = (RAIZ / "atlas_templates" / plantilla).read_text()
    pide = ("Este es un componente Remotion. Reescríbelo cambiando SOLO la animación (cuándo, desde dónde y cómo aparece y se mueve cada cosa). "
            "PROHIBIDO cambiar el diseño: mismos colores, letras, dibujos, tamaños, posiciones finales, textos, props, imports, nombres exportados "
            "y tipos. El último cuadro debe verse idéntico. Úsese useCurrentFrame/interpolate/spring; nada de CSS animations ni Math.random.\n"
            f"Cambio pedido (tiene que notarse a simple vista desde el primer segundo; cambiar solo la dirección o el signo NO sirve): {IDEAS[i % 5]}\n"
            "Toda la animación de entrada TERMINA como máximo en el frame 80: a partir de ahí todos los textos, fotos y sellos están completos y visibles. "
            f"Ningún texto puede quedar cortado ni salirse del cuadro: margen mínimo del 5 % en el cuadro final; si un texto largo no cabe, redúcelo o pártelo en líneas. Responde SOLO con el archivo completo, sin explicaciones.\n\n```tsx\n{original}\n```")
    d = base / f"v{i + 1}"
    error = ""
    for _ in range(2):
        try:
            r = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "low", "--strict-mcp-config", "--setting-sources", "", "--tools", ""],
                               input=pide + error, capture_output=True, text=True, timeout=600, cwd=base).stdout
            m = re.search(r"```\w*\n(.*)```", r, re.S)
            code = (m.group(1) if m else r).strip() + "\n"
            d.mkdir(parents=True, exist_ok=True)
            (d / "propuesta.tsx").write_text(code)
            tsx, _ = construir(aid, carpeta, d, d / "propuesta.tsx")
            falla = renderizar(d, tsx, d / "v.mp4")
            if falla:
                error = f"\n\nTu versión anterior falló: {falla}"
                continue
            fin, medio = parecido(base / "original.mp4", d / "v.mp4", 4.9), parecido(base / "original.mp4", d / "v.mp4", 0.7)
            if fin >= 0.75 and (fin < 0.9 or parecido(base / "original.mp4", d / "v.mp4", 3.9) < 0.9):
                error = "\n\nTu versión anterior no termina a tiempo o el cuadro final no queda igual: todo debe estar completo en el frame 80."
                continue
            if fin < 0.75:
                error = f"\n\nTu versión anterior cambió el diseño (el cuadro final solo se parece {fin:.2f}). Déjalo igual al original."
                continue
            if medio > 0.95:
                error = "\n\nTu versión anterior se anima igual que el original. El cambio de animación debe notarse."
                continue
            if aid == "V02":     # la plantilla sirve a tres planos: probar los otros dos
                for otro in ("V01", "V03"):
                    tsx, _ = construir(otro, carpeta, d, d / "propuesta.tsx")
                    falla = renderizar(d, tsx, d / "otro.mp4")
                    if falla:
                        break
                if falla:
                    error = f"\n\nTu versión anterior falló: {falla}"
                    continue
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(code)
            return f"ok (final {fin:.2f}, inicio {medio:.2f})"
        except Exception as e:
            error = f"\n\nError: {e}"
    return "descartada: " + error.strip()[:120].replace("\n", " ")


def main():
    carpeta = pathlib.Path(sys.argv[1]).resolve()
    ids = sys.argv[2:] or IDS
    tareas = []
    for aid in ids:     # construir va en serie: usa una variable de entorno
        tmp = carpeta / "_trabajo" / "variantes" / ("id" + aid.strip("#"))
        try:
            tsx, plantilla = construir(aid, carpeta, tmp)
        except Exception as e:
            print(aid, "no se pudo construir:", e, flush=True)
            continue
        if not plantilla:
            print(aid, "sin plantilla en archivo", flush=True)
            continue
        base = carpeta / "_trabajo" / "variantes" / pathlib.Path(plantilla).stem
        (base / "public").mkdir(parents=True, exist_ok=True)
        if not (base / "node_modules").exists():
            os.symlink(RAIZ / "atlas_templates" / "_base" / "node_modules", base / "node_modules")
        construir(aid, carpeta, base)
        os.environ["FORZAR_VARIANTE"] = str(RAIZ / "atlas_templates" / plantilla)
        tsx, _ = construir(aid, carpeta, base, RAIZ / "atlas_templates" / plantilla)
        falla = renderizar(base, tsx, base / "original.mp4")
        if falla:
            print(aid, plantilla, "el original no renderiza en la prueba:", falla[-200:], flush=True)
            continue
        nombre = pathlib.Path(plantilla).stem
        desde = sum(map(ord, nombre)) % 5      # cada estilo arranca en una coreografía distinta
        tareas += [(plantilla, aid, (desde + k) % 5) for k in range(CUANTAS.get(nombre, 2))]
    print(len(tareas), "variantes por crear", flush=True)

    def hacer(t):
        plantilla, aid, i = t
        t0 = time.time()
        print(aid, plantilla, f"v{i + 1}", una(plantilla, aid, carpeta, i), f"{time.time() - t0:.0f}s", flush=True)

    # las variables de entorno son del proceso: cada variante corre en su propio proceso
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex:
        list(ex.map(_hacer, [(t, str(carpeta)) for t in tareas]))


def _hacer(arg):
    (plantilla, aid, i), carpeta = arg
    t0 = time.time()
    print(aid, plantilla, f"v{i + 1}", una(plantilla, aid, pathlib.Path(carpeta), i), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    import os, shutil, subprocess   # que el Mac no entre en reposo mientras trabaja
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-ims", "-w", str(os.getpid())])
    main()
