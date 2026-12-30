#!/usr/bin/env python3
"""Prueba una plantilla del Atlas sin tocar el timeline: saca fotogramas sueltos.
Uso: python3 probar_plantilla.py <carpeta> <atlas_id> "<texto que se narra>" [fotogramas...]  -> PNG en la carpeta temporal indicada"""
import json, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import generar_clips_remotion as g

carpeta = pathlib.Path(sys.argv[1]).resolve()
aid, texto = sys.argv[2], sys.argv[3]
cuadros = [int(x) for x in sys.argv[4:]] or [60, 140]
seg = dict(segment_id=9999, type="plano_animado", atlas_id=aid, covers_text=texto, duration=5.0, plano_tipo="frase", atlas_style="prueba", **json.loads(__import__("os").environ.get("SEG_EXTRA", "{}")))
tsx = g.build_tsx(seg, None, None, carpeta)
d = pathlib.Path(tempfile.mkdtemp(prefix="prueba_"))
(d / "Composition.tsx").write_text(tsx)
(d / "index.tsx").write_text('import {registerRoot, Composition} from "remotion";\nimport {MetroComp, FPS, DURACION_F} from "./Composition";\n'
    'registerRoot(()=>(<Composition id="Composition" component={MetroComp} durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080}/>));\n')
(d / "node_modules").symlink_to(g.TEMPLATES_DIR / "_base" / "node_modules")
shutil.copy2(g.TEMPLATES_DIR / "_base" / "package.json", d / "package.json")
for c in cuadros:
    r = subprocess.run(["npx", "remotion", "still", "index.tsx", "Composition", f"{d}/f{c}.png", f"--frame={c}", "--scale=0.5"], cwd=d, capture_output=True, text=True)
    print(f"frame {c}:", "ok" if r.returncode == 0 else r.stderr[-600:], d / f"f{c}.png")
