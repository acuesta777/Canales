"""Planos animados por piezas, sin IA: el aspecto de cada estilo es fijo y la construcción se sortea en CADA corrida.
Segundos por plano. Usa atlas_templates/piezas.tsx."""
import json, os, pathlib, random, re, subprocess, threading, unicodedata

RAIZ = pathlib.Path(__file__).resolve().parent
OPCIONES = {"entrada": 12, "disposicion": 5, "texto": 6, "camara": 8, "mov": 6, "remate": 4}

def _p(fondo, tinta, acento, letra, adorno, panel=None, **kw):
    return dict(fondo=fondo, tinta=tinta, acento=acento, letra=letra, adorno=adorno, panel=panel, **kw)

GRIS = "grayscale(1) contrast(1.08)"
SEPIA = "grayscale(1) sepia(.45)"
PIELES = {
    "#01": _p("radial-gradient(circle at 30% 20%,#2b2a6e,#0b0a2a)", "#ffffff", "#ffc94d", "sans", "estrellas"),
    "#03": _p("radial-gradient(circle at 20% 90%,#0e3a6b,#050c24 70%)", "#e8f4ff", "#35e0ff", "sans", "rejilla", brillo=True),
    "#05": _p("linear-gradient(#f7d9a8,#8ec9d6)", "#12343b", "#e2603b", "sans", "poligonos"),
    "#08": _p("#e9e0c6", "#5a4628", "#c0392b", "mono", "curvas"),
    "#09": _p("#f4efe2", "#1c1c1c", "#c8321e", "serif", "papel"),
    "#10": _p("#c4552e", "#f1eadb", "#111010", "cartel", "papel"),
    "#11": _p("#0d0f14", "#f2f2f2", "#ff7a59", "sans", "curvas"),
    "#12": _p("#5b3b22", "#f3e6cc", "#d9774b", "serif", "hilos"),
    "#13": _p("#23493a", "#f4f4ea", "#f7d54a", "mano", "tiza", marco="8px solid #f4f4ea", filtro="grayscale(.8)"),
    "#14": _p("#12407a", "#ffffff", "#8fd0ff", "mono", "rejilla", marco="3px dashed #ffffff"),
    "#15": _p("#1f1f24", "#1d3fa8", "#f2d22e", "mano", "renglones", panel="#f6f3e8"),
    "#16": _p("#f1eade", "#1f3a68", "#c98a3c", "serif", "manchas"),
    "#18": _p("#efe6d2", "#161412", "#b3261e", "serif", "manchas", filtro=GRIS),
    "#19": _p("radial-gradient(circle,#ffd9a0,#8a3b12)", "#1a0a02", "#5c1300", "serif", "capas", filtro=SEPIA),
    "#20": _p("#e8dcc4", "#2b3a55", "#d1495b", "sans", "poligonos"),
    "#21": _p("linear-gradient(#f6c28b,#e07a5f)", "#2d2a32", "#3d5a80", "sans", "capas"),
    "#22": _p("#a9713f", "#22201c", "#c0392b", "mano", "papel", panel="#ffe879"),
    "#23": _p("#f5f5f0", "#0f0f0f", "#e63946", "cartel", "trama", filtro=GRIS, marco="10px solid #0f0f0f"),
    "#26": _p("radial-gradient(circle,#5a3a1e,#1c1008)", "#1d160e", "#9e1b14", "serif", "papel", panel="radial-gradient(circle,#efdfb2,#cfae6e)", filtro=SEPIA, marco="4px solid #1d160e"),
    "#27": _p("#e9dfc9", "#14110d", "#8c2f1b", "serif", "trama", filtro=GRIS, marco="8px solid #14110d"),
    "#28": _p("#efe6d0", "#111111", "#d8342a", "sans", "poligonos"),
    "#31": _p("radial-gradient(circle,#ff6ad5,#5b1e8c)", "#fff3b0", "#3ef0c9", "cartel", "rayos"),
    "#32": _p("#0a0f24", "#f4ecd4", "#d9b45b", "serif", "estrellas"),
    "#34": _p("#0b0710", "#ffe9ff", "#ff2bd6", "cartel", "lineas", brillo=True, marco="6px solid #19f0ff"),
    "#35": _p("linear-gradient(110deg,#000,#2a2a2a)", "#f1f1f1", "#b8b8b8", "serif", "lluvia", filtro=GRIS),
    "#36": _p("#14062b", "#fff06a", "#ff4d2e", "mono", "rejilla", filtro="sepia(1) saturate(5) hue-rotate(-40deg)"),
    "#37": _p("linear-gradient(#1a0b3b,#ff5e8a)", "#ffffff", "#31e8ff", "cartel", "horizonte", brillo=True),
    "#40": _p("#03120a", "#5dff8a", "#b6ffca", "mono", "lineas", brillo=True, filtro="grayscale(1) sepia(1) hue-rotate(60deg) saturate(3)"),
    "#42": _p("#000000", "#e8ffff", "#ffdf3d", "mono", "particulas", brillo=True),
    "V01": _p("#7fc4bd", "#10233d", "#ffb000", "sans", "papel", marco="12px solid #ffffff"),
    "V02": _p("#7fc4bd", "#10233d", "#d8342a", "sans", "confeti", marco="8px solid #ffffff"),
    "V03": _p("#f2c14e", "#1b1b1b", "#c0392b", "sans", "trama", panel="#fff8e7"),
}

_candado, _usados = threading.Lock(), {}


def sortear():
    """Cada pieza sale de una baraja: no se repite hasta agotarse; el orden cambia en cada corrida."""
    az = random.SystemRandom()
    with _candado:
        out = {}
        for k, n in OPCIONES.items():
            if not _usados.get(k):
                _usados[k] = az.sample(range(n), n)
            out[k] = _usados[k].pop()
        out["semilla"] = az.randrange(1, 10 ** 6)
    return out


def disponible(seg):
    return not seg.get("ficha") and seg.get("atlas_id") in PIELES


def render(seg, carpeta, out_mp4, foto, titular, piel=None, reparto=None):
    carpeta, out_mp4 = pathlib.Path(carpeta).resolve(), pathlib.Path(out_mp4).resolve()
    d = carpeta / "_trabajo" / f"piezas{seg['segment_id']}"
    (d / "public").mkdir(parents=True, exist_ok=True)
    if not (d / "node_modules").exists():
        os.symlink(RAIZ / "atlas_templates" / "_base" / "node_modules", d / "node_modules")
    (d / "Composition.tsx").write_text((RAIZ / "atlas_templates" / "piezas.tsx").read_text())
    (d / "index.tsx").write_text('''import React from "react";
import {registerRoot, Composition} from "remotion";
import {MetroComp} from "./Composition";
registerRoot(() => <Composition id="Composition" component={MetroComp as any} durationInFrames={150} fps={30} width={1920} height={1080}
  defaultProps={{frames: 150} as any} calculateMetadata={({props}: any) => ({durationInFrames: props.frames})} />);
''')
    if foto:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(foto), "-vf", "scale=1100:-2", str(d / "public" / "foto.jpg")], check=True)
    # difuminado y grano se hacen una vez aquí: calcularlos en cada cuadro multiplica el tiempo
    if foto:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(foto), "-vf", "scale=240:-2,gblur=sigma=5,eq=brightness=-0.12",
                        str(d / "public" / "fondo.jpg")], check=True)
    if not (d / "public" / "grano.png").exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=gray:s=660x372,noise=alls=60:allf=u", "-frames:v", "1",
                        str(d / "public" / "grano.png")], check=True)
    cabecera = ""
    if seg.get("atlas_id") == "#26":
        m = re.search(r"Diario [A-ZÁÉÍÓÚ]\w+( [A-ZÁÉÍÓÚ]\w+)?|El [A-ZÁÉÍÓÚ]\w+", seg.get("covers_text", ""))
        cabecera = m.group(0) if m and m.group(0).startswith("Diario") else "El Diario"
    titular = re.sub(r"(\s+(en|de|del|a|al|con|por|para|y|o|que|el|la|los|las|un|una|su|sus|se|sin|muy|es|no|lo|propias))+$", "",
                     titular.replace("…", "").strip(" .,;:"), flags=re.I)
    par = reparto or sortear()
    if reparto and foto:   # diseño propio: el hueco se elige según la forma de la foto
        from PIL import Image
        with Image.open(d / "public" / "foto.jpg") as im:
            prop = im.width / im.height
        pos = par["disposicion"]
        if prop < 1.1 and pos in (2, 3):
            pos -= 2       # vertical o casi cuadrada: a un lado, nunca arriba o abajo
        if prop > 1.9 and pos in (0, 1, 4):
            pos = 2 + pos % 2   # muy ancha: arriba o abajo
        if pos == 4 and not 0.85 <= prop <= 1.2:
            pos = 0        # el círculo solo sirve si la foto es casi cuadrada
        par = dict(par, disposicion=pos, prop=round(prop, 4))
    props = dict(par, grande=bool(seg.get("texto_grande")), titular=titular.strip(" .,;:"), cabecera=cabecera, foto="foto.jpg" if foto else "",
                 piel=piel or PIELES[seg["atlas_id"]], frames=round(float(seg.get("duration", 6.0)) * 30))
    r = subprocess.run(["npx", "remotion", "render", "index.tsx", "Composition", str(out_mp4), "--props=" + json.dumps(props),
                        "--overwrite", "--muted", "--bundle-cache=false", "--timeout=180000", "--scale=0.6666666666666666"], cwd=d, capture_output=True, text=True, timeout=600)
    if r.returncode:
        return False, r.stderr[-400:]
    return True, "piezas " + "-".join(str(par[k]) for k in OPCIONES)
