"""Cada video saca su propia versión de las plantillas: otros colores y otro movimiento de cámara.
Las fotos y los clips no cambian de color; blancos, negros y grises tampoco."""
import colorsys, json, pathlib, re, threading, zlib

GIROS = (0, 40, 85, 140, 190, 235, 285, 325)
# acercamientos suaves (máx. 3,5 %): más que eso corta los textos de los bordes
CAMARAS = ('scale: String(1 + t * 0.012)', 'scale: String(1.012 - t * 0.012)',
           'scale: "1.012", translate: `${8 - t * 16}px 0`', 'scale: "1.012", translate: `0 ${5 - t * 10}px`',
           'scale: "1.012", rotate: `${-0.2 + t * 0.4}deg`',
           'scale: String(1 + 0.01 * t + 0.012 * Math.min(1, Math.max(0, t - 0.3) / 0.07))',
           'scale: "1.012", translate: `${Math.sin(t * 17) * 3}px ${Math.cos(t * 23) * 3}px`',
           'scale: "1.012", rotate: `${0.2 - t * 0.4}deg`')
# giro completo (barrel roll): solo en un momento fuerte del video
GIRO_COMPLETO = 'rotate: `${-360 * Math.pow(1 - Math.min(1, t / 0.16), 3)}deg`, scale: String(1 + Math.sin(Math.PI * Math.min(1, t / 0.16)) * 0.9 + t * 0.04)'
FUERTE = r"muri[óo]|muerte|arrest|esc[áa]ndalo|demanda|acus|traici|perdi[óo] todo|c[áa]rcel|accidente|divorci"


def plano_fuerte(carpeta, segmento):
    """True solo para el primer plano del video cuya frase es de momento fuerte."""
    tl = pathlib.Path(carpeta) / "05-montaje" / "timeline.json"
    segs = json.loads(tl.read_text())["visual_timeline"] if tl.exists() else []
    for x in sorted(segs, key=lambda x: x["start_seconds"]):
        if x.get("type") == "plano_animado" and not x.get("ficha") and re.search(FUERTE, x.get("covers_text", ""), re.I):
            return int(x["segment_id"]) == int(segmento)
    return False


# cómo entra el plano: desde qué lado (0.4 s). u va de 0 a 1.
ENTRADAS = ('translate: `${(1 - u) * 100}% 0`', 'translate: `${(u - 1) * 100}% 0`',
            'translate: `0 ${(u - 1) * 100}%`', 'translate: `0 ${(1 - u) * 100}%`', 'scale: String(0.6 + 0.4 * u), opacity: u',
            'scale: String(1.6 - 0.6 * u), opacity: u', 'rotate: `${(1 - u) * 18}deg`, scale: String(0.5 + 0.5 * u)',
            'transform: `perspective(1800px) rotateY(${(1 - u) * 90}deg)`', 'transform: `perspective(1800px) rotateX(${(u - 1) * 90}deg)`',
            'filter: `blur(${(1 - u) * 40}px)`, opacity: u', 'clipPath: `inset(0 ${(1 - u) * 100}% 0 0)`',
            'clipPath: `circle(${u * 75}% at 50% 50%)`', 'translate: `${(1 - u) * 100}% ${(1 - u) * 100}%`')

# textura de luz encima, una por video (suave: no tapa textos). t va de 0 a 1.
CAPAS = ('background: "radial-gradient(circle at 50% 50%, transparent 55%, rgba(0,0,0,.55))"',
         'background: `linear-gradient(115deg, transparent ${t * 90 - 20}%, rgba(255,200,120,.20) ${t * 90}%, transparent ${t * 90 + 22}%)`, mixBlendMode: "screen"',
         'background: "repeating-linear-gradient(0deg, rgba(0,0,0,.16) 0px, rgba(0,0,0,.16) 2px, transparent 2px, transparent 6px)"',
         'backgroundImage: "radial-gradient(rgba(255,255,255,.14) 2px, transparent 3px)", backgroundSize: "34px 34px", backgroundPosition: `${t * 90}px ${t * 50}px`',
         'background: `radial-gradient(circle at ${15 + t * 30}% 12%, rgba(255,120,160,.28), transparent 40%), radial-gradient(circle at ${90 - t * 25}% 90%, rgba(90,170,255,.28), transparent 42%)`, mixBlendMode: "screen"',
         'background: "linear-gradient(180deg, rgba(0,0,0,.5), transparent 18%, transparent 82%, rgba(0,0,0,.5))"',
         'backgroundImage: "linear-gradient(rgba(255,255,255,.07) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.07) 1px, transparent 1px)", backgroundSize: "80px 80px", backgroundPosition: `0 ${t * 80}px`')


# comprobadas en espejo. Fuera: las de texto centrado, el periódico, los videos de fondo y #35 y #40 (se descuadran)
CON_ESPEJO = ("#01", "#03", "#05", "#09", "#10", "#11", "#12", "#13", "#14", "#15", "#16", "#18", "#19", "#20", "#21", "#22",
              "#27", "#28", "#31", "#32", "#34", "#36", "#37")


def en_espejo(carpeta, segmento, atlas_id):
    """Cambia de un video a otro y entre dos planos seguidos de la misma animación."""
    return atlas_id in CON_ESPEJO and (zlib.crc32(str(carpeta).encode()) + int(segmento)) % 2 == 1


def capa(nombre):
    return zlib.crc32(f"capa{nombre}".encode()) % len(CAPAS)


REGISTRO = pathlib.Path(__file__).resolve().parent / "_config" / "animaciones_canal.json"
_CANDADO = threading.Lock()


def entrada(carpeta, segmento):
    """Lado por el que entra el plano. Cada canal sigue donde quedó su último plano (registro en _config);
    un plano ya asignado conserva su lado aunque se vuelva a renderizar."""
    carpeta = pathlib.Path(carpeta).resolve()
    meta = carpeta / "metadata.json"
    canal = (json.loads(meta.read_text()).get("canal_yt") if meta.exists() else None) or __import__('nombres').nicho(carpeta)
    with _CANDADO:
        base = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else {}
        c = base.setdefault(canal, {"ultima": -1, "videos": {}})
        puestos = c["videos"].setdefault(carpeta.name, {})
        if str(segmento) not in puestos:
            # se reparten en orden de aparición todos los planos del video que aún no tengan lado
            tl = carpeta / "05-montaje" / "timeline.json"
            segs = json.loads(tl.read_text())["visual_timeline"] if tl.exists() else []
            ids = [int(x["segment_id"]) for x in sorted(segs, key=lambda x: x["start_seconds"]) if x.get("type") == "plano_animado"]
            for i in ids if int(segmento) in ids else [int(segmento)]:
                if str(i) not in puestos:
                    c["ultima"] = puestos[str(i)] = (c["ultima"] + 1) % len(ENTRADAS)
            REGISTRO.parent.mkdir(exist_ok=True)
            REGISTRO.write_text(json.dumps(base, ensure_ascii=False, indent=2))
        return puestos[str(segmento)]


FILTRO = ', filter: "grayscale(1) contrast(1.05)"'


def version(nombre):
    n = zlib.crc32(nombre.encode())
    return GIROS[n % len(GIROS)], (n // len(GIROS)) % len(CAMARAS)


def _girar(r, g, b, grados):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if s < 0.25 or l > 0.92 or l < 0.05:
        return r, g, b
    g = (h * 360 + grados) % 360
    if 68 <= g <= 172:          # pedido del usuario: nada verde, nada rosado. Lo que caiga ahí pasa a azul o a rojo ladrillo
        g = 200 + (g - 68) / 104 * 25
    elif 272 <= g <= 346:
        g = 350 + (g - 272) / 74 * 20
    if l > 0.6 and (g >= 340 or g <= 22):      # un rojo claro se ve rosado: pasa a arena
        g = 34
    return tuple(round(x * 255) for x in colorsys.hls_to_rgb((g % 360) / 360, l, s))


def variar(tsx, giro, camara, gris=False, lado=None, fuerte=False, revelado=None, textura=None, espejo=False):
    """gris: blanco y negro fijo (el periódico, como los de verdad), sin giro de color."""
    if gris:
        giro = 0
    if not gris:
        tsx = re.sub(r"#([0-9a-fA-F]{6})(?![0-9a-zA-Z_])|#([0-9a-fA-F]{6})(?=[0-9a-fA-F]{2}\b)",
                     lambda m: "#%02x%02x%02x" % _girar(*bytes.fromhex(m[1] or m[2]), giro), tsx)
        tsx = re.sub(r"(rgba?\(\s*)(\d+)\s*,\s*(\d+)\s*,\s*(\d+)",
                     lambda m: m[1] + "%d,%d,%d" % _girar(int(m[2]), int(m[3]), int(m[4]), giro), tsx)
    for marca, base in (("export const MetroComp: React.FC = ", "const _Base: React.FC = "),
                        ("export function MetroComp(", "function _Base(")):
        if marca in tsx:
            break
    else:
        return tsx
    dentro = "<_Base />"
    previo = ""
    if revelado is not None:
        previo = (pathlib.Path(__file__).resolve().parent / "atlas_templates" / "revelados.tsx").read_text()
        dentro = "<_Revelado modo={%d} fijo={%s} />" % (revelado, "true" if gris else "false")
        lado = None
    if espejo:      # composición al revés: lo de la izquierda a la derecha, textos y fotos derechos
        previo += (pathlib.Path(__file__).resolve().parent / "atlas_templates" / "espejo.tsx").read_text()
        dentro = "<_Espejo>%s</_Espejo>" % dentro
    return tsx.replace(marca, base) + previo + (
        '\nimport {AbsoluteFill as _Caja, useCurrentFrame as _cuadro} from "remotion";\n'
        "export const MetroComp: React.FC = () => {\n"
        "  const t = Math.min(1, _cuadro() / DURACION_F);\n"
        "  const u = 1 - Math.pow(1 - Math.min(1, _cuadro() / 12), 3);\n"
        f'  return <_Caja style={{{{overflow: "hidden", background: "#000"}}}}><_Caja style={{{{{ENTRADAS[lado] if lado is not None else ""}}}}}>'
        f'<_Caja style={{{{{GIRO_COMPLETO if fuerte else CAMARAS[camara]}{FILTRO if gris else ""}}}}}>{dentro}</_Caja></_Caja>'
        + (f'<_Caja style={{{{pointerEvents: "none", {CAPAS[textura]}}}}} />' if textura is not None else "") + '</_Caja>;\n'
        "};\n")
