#!/usr/bin/env python3
"""Kit visual propio por video: cada video sale con sus fondos, marcos y colores (cualquier canal y personaje).

  python3 kit_video.py <carpeta_del_video>              elige el kit y enmarca sus planos animados (copias nuevas)
  python3 kit_video.py <carpeta_del_video> --aplicar    además el timeline usa las copias
  python3 kit_video.py <carpeta_del_video> --quitar     vuelve a los planos originales
  opciones: --maximo N (prueba con N planos) · --otro (elige un kit distinto)
armar_todo.py lo corre solo (quita antes de armar, aplica al final). Solo aplica marcos si metadata.json trae "kit_visual": true.
"""
import argparse, json, pathlib, random, re, subprocess, sys, zlib

RAIZ = pathlib.Path(__file__).resolve().parent
USADOS = RAIZ / "config" / "kits_usados.json"
FONDOS = ["cuadricula", "foquitos", "madera", "espiral", "carteles", "cortina", "bokeh", "cuaderno"]
# ventana donde va el video, en 1920x1080
MARCOS = {"gafete": (320, 190, 1280, 720), "casete": (370, 141, 1420, 798), "ficha": (290, 120, 1340, 754),
          "televisor": (175, 156, 1366, 768), "polaroid": (320, 100, 1280, 720), "marquesina": (300, 210, 1320, 742),
          "boleto": (185, 162, 1344, 756)}


def leer(p, defecto):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defecto


def guion_de(carpeta):
    propio = carpeta / f"{carpeta.name}.txt"
    otros = [p for p in carpeta.glob("*.txt") if p.stat().st_size > 1000]
    p = propio if propio.exists() else max(otros, key=lambda x: x.stat().st_size, default=None)
    return p.read_text(encoding="utf-8") if p else __import__('nombres').sin_codigo(carpeta.name).replace('_', ' ')


def elegir_kit(carpeta, evitar):
    usados = leer(USADOS, {})
    recientes = [f"{k['fondos']} {k['marcos']}" for n, k in list(usados.items())[-4:] if n != str(carpeta)]
    pide = (f"Diseña el kit visual de UN video según su personaje y su historia (objetos de su vida y oficio).\n"
            f"Fondos disponibles: {FONDOS}\nMarcos disponibles: {list(MARCOS)}\n"
            f"No repitas las combinaciones de los últimos videos: {recientes}\n{evitar}"
            'Responde SOLO JSON: {"fondos":[3],"marcos":[3],"paleta":{"fondo":"#hex oscuro","papel":"#hex claro",'
            '"acento":"#hex vivo","tinta":"#hex muy oscuro"},"etiqueta":"máx 22 letras, nombre o apodo",'
            '"palabras":[6 palabras cortas de su mundo]}\n\nGUION:\n' + guion_de(carpeta)[:6000])
    r = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "low", "--strict-mcp-config", "--setting-sources", "",
                        "--tools", "", "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=300)
    m = re.search(r"\{.*\}", r.stdout, re.S)
    k = json.loads(m.group(0)) if m else {}
    azar = random.Random(zlib.crc32(carpeta.name.encode()))
    fondos = [f for f in dict.fromkeys(k.get("fondos", [])) if f in FONDOS]
    marcos = [x for x in dict.fromkeys(k.get("marcos", [])) if x in MARCOS]
    fondos += azar.sample([f for f in FONDOS if f not in fondos], max(0, 3 - len(fondos)))
    marcos += azar.sample([x for x in MARCOS if x not in marcos], max(0, 3 - len(marcos)))
    paleta = {"fondo": "#1d1430", "papel": "#f2ead8", "acento": "#d9572b", "tinta": "#1a1410"}
    paleta.update({c: v for c, v in (k.get("paleta") or {}).items() if c in paleta and re.fullmatch(r"#[0-9a-fA-F]{6}", str(v))})
    kit = {"fondos": fondos[:3], "marcos": marcos[:3], "paleta": paleta,
           "etiqueta": str(k.get("etiqueta") or __import__('nombres').sin_codigo(carpeta.name).replace('_', ' '))[:22],
           "palabras": [str(p) for p in k.get("palabras", [])][:6] or [carpeta.name.split("_")[0]]}
    usados.pop(str(carpeta), None)
    usados[str(carpeta)] = kit
    USADOS.write_text(json.dumps(usados, ensure_ascii=False, indent=1), encoding="utf-8")
    return kit


def render(trabajo, kit):
    """Los 3 fondos en bucle y los 3 marcos: se dibujan una sola vez por video."""
    (trabajo / "index.tsx").write_text('''import React from "react";
import {Composition, registerRoot, getInputProps} from "remotion";
import {Fondo, Marco} from "./kit";
const p: any = getInputProps();
registerRoot(() => (<>
  <Composition id="Fondo" component={() => <Fondo {...p} />} width={1920} height={1080} fps={30} durationInFrames={150} />
  <Composition id="Marco" component={() => <Marco {...p} />} width={1920} height={1080} fps={30} durationInFrames={1} />
</>));
''')
    (trabajo / "kit.tsx").write_text((RAIZ / "atlas_templates" / "kit.tsx").read_text())
    # sin package.json Remotion no encuentra su navegador y se baja otra copia en la carpeta
    (trabajo / "package.json").write_text((RAIZ / "atlas_templates" / "_base" / "package.json").read_text())
    enlace = trabajo / "node_modules"
    if not enlace.exists():
        enlace.symlink_to(RAIZ / "atlas_templates" / "_base" / "node_modules")

    def npx(*a, props):
        r = subprocess.run(["npx", "remotion", *a, "--props=" + json.dumps(props), "--scale=0.6666666666666666", "--overwrite", "--timeout=180000"],
                           cwd=trabajo, capture_output=True, text=True, timeout=900)
        if r.returncode:
            sys.exit(f"✗ Remotion: {(r.stderr or r.stdout)[-800:]}")

    hecho = trabajo / "hecho.json"
    piezas = [trabajo / f"fondo_{f}.mp4" for f in kit["fondos"]] + [trabajo / f"marco_{m}.png" for m in kit["marcos"]]
    if leer(hecho, None) == kit and all(p.exists() for p in piezas):
        return
    for f in kit["fondos"]:
        npx("render", "index.tsx", "Fondo", f"fondo_{f}.mp4", "--muted", props={"tipo": f, "paleta": kit["paleta"], "palabras": kit["palabras"]})
    for m in kit["marcos"]:
        x, y, w, h = MARCOS[m]
        npx("still", "index.tsx", "Marco", f"marco_{m}.png", "--image-format=png",
            props={"tipo": m, "paleta": kit["paleta"], "etiqueta": kit["etiqueta"], "v": {"x": x, "y": y, "w": w, "h": h}})
    hecho.write_text(json.dumps(kit, ensure_ascii=False), encoding="utf-8")


def componer(clip, fondo, marco, png, salida):
    x, y, w, h = (round(n * 2 / 3 / 2) * 2 for n in MARCOS[marco])
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)],
                         capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(fondo), "-i", str(clip), "-i", str(png),
                    "-filter_complex", f"[1:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30[c];"
                    f"[0:v][c]overlay={x}:{y}:eof_action=repeat[a];[a][2:v]overlay=0:0,format=yuv420p[v]",
                    "-map", "[v]", "-t", dur, "-r", "30", "-an", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", str(salida)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--quitar", action="store_true")
    ap.add_argument("--otro", action="store_true")
    ap.add_argument("--maximo", type=int)
    a = ap.parse_args()
    carpeta = pathlib.Path(a.carpeta).resolve()
    ftl = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(ftl.read_text(encoding="utf-8"))
    planos = [s for s in tl["visual_timeline"] if s.get("type") == "plano_animado"]
    for s in planos:  # siempre se parte del original: repetir la orden no pone marco sobre marco
        if "clip_sin_kit" in s:
            s["clip_path"] = s.pop("clip_sin_kit")
    if a.quitar:
        ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
        print("✓ planos originales restaurados")
        return
    if leer(carpeta / "metadata.json", {}).get("kit_visual") is not True:
        ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Marcos apagados (cada video ya tiene diseño propio). Para usarlos: \"kit_visual\": true en metadata.json")
        return
    if not any(s.get("clip_path") and pathlib.Path(s["clip_path"]).exists() for s in planos):
        print("Sin planos animados renderizados: no hay nada que enmarcar")
        return
    trabajo = carpeta / "kit"
    trabajo.mkdir(exist_ok=True)
    anterior = leer(USADOS, {}).get(str(carpeta))
    kit = anterior if anterior and not a.otro else elegir_kit(carpeta, f"Que sea distinto de este: {anterior}\n" if anterior else "")
    print("Kit:", ", ".join(kit["fondos"]), "|", ", ".join(kit["marcos"]), "|", kit["etiqueta"])
    render(trabajo, kit)
    hechos = [s for s in planos if s.get("clip_path") and pathlib.Path(s["clip_path"]).exists()][:a.maximo]
    for i, s in enumerate(hechos):
        fondo, marco = kit["fondos"][i % 3], kit["marcos"][(i + i // 3) % 3]  # 9 combinaciones antes de repetir
        salida = trabajo / f"{pathlib.Path(s['clip_path']).stem}_kit.mp4"
        componer(s["clip_path"], trabajo / f"fondo_{fondo}.mp4", marco, trabajo / f"marco_{marco}.png", salida)
        if a.aplicar:
            s["clip_sin_kit"], s["clip_path"] = s["clip_path"], str(salida)
    if a.aplicar:
        ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {len(hechos)} planos en {trabajo}" + (" (timeline actualizado)" if a.aplicar else " (timeline sin tocar)"))


if __name__ == "__main__":
    main()
