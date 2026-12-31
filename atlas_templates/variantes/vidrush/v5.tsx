// Collage de archivo, año gigante y etiqueta de color (estilos tomados como referencia de VidRush)
import React from "react";
import {AbsoluteFill, Easing, Img, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {loadFont as mont} from "@remotion/google-fonts/Montserrat";
import {loadFont as oswald} from "@remotion/google-fonts/Oswald";

const M = mont("normal", {weights: ["900"]}).fontFamily;
const O = oswald("normal", {weights: ["500", "700"]}).fontFamily;
const cubre: React.CSSProperties = {width: "100%", height: "100%", objectFit: "cover"};
const ease = {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic)} as const;
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// Imprenta: sello que cae desde muy grande y golpea el papel
const sello = (f: number, d: number, desde = 6): React.CSSProperties => {
  const base = interpolate(f, [d, d + 8], [desde, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  const golpe = interpolate(f, [d + 8, d + 11, d + 17], [0, -0.07, 0], clamp);
  return {
    scale: String(base + golpe),
    rotate: `${interpolate(f, [d, d + 8], [-8, 0], clamp)}deg`,
    opacity: interpolate(f, [d, d + 3], [0, 1], clamp),
  };
};

// Imprenta: franjas de papel que se retiran alternando izquierda y derecha, de arriba hacia abajo
const Prensa: React.FC<{f: number}> = ({f}) => {
  const n = 12;
  const alto = 1080 / n;
  return (
    <AbsoluteFill style={{overflow: "hidden", pointerEvents: "none"}}>
      {Array.from({length: n}).map((_, i) => {
        const p = interpolate(f, [i * 2, i * 2 + 14], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
        const dir = i % 2 ? 1 : -1;
        return <div key={i} style={{position: "absolute", left: 0, top: i * alto, width: 1920, height: alto + 1, background: "#efe8d6", borderBottom: "2px solid #1a1a1a55", translate: `${dir * p * 1920}px 0`}} />;
      })}
    </AbsoluteFill>
  );
};

// video: clip de YouTube; si no hay, la foto del personaje
const Fondo: React.FC<{video: string; style: React.CSSProperties}> = ({video, style}) => {
  const f = useCurrentFrame();
  return video.endsWith(".mp4") ? <OffthreadVideo muted src={staticFile(video)} style={style} /> : <Img src={staticFile(video)} style={{...style, objectPosition: "50% 20%", scale: String(1.02 + f * 0.0006)}} />;   // la foto se acerca despacio
};

const Afiche: React.FC<{foto: string; arriba: string; grande: string; abajo: string; color: string; tinta: string}> = (p) => (
  <div style={{width: 340, height: 760, background: p.color, color: p.tinta, fontFamily: O, textAlign: "center", boxShadow: "0 30px 60px #0009", display: "flex", flexDirection: "column", padding: 18, boxSizing: "border-box"}}>
    <div style={{fontSize: 36, fontWeight: 700, letterSpacing: 2}}>{p.arriba}</div>
    <div style={{fontSize: Math.min(92, 560 / Math.max(p.grande.length, 1)), fontWeight: 700, lineHeight: 1.05}}>{p.grande}</div>
    <div style={{flex: 1, margin: "10px 0", overflow: "hidden"}}><Img src={staticFile(p.foto)} style={{...cubre, filter: "grayscale(1) contrast(1.15)"}} /></div>
    <div style={{fontSize: 30, fontWeight: 500}}>{p.abajo}</div>
  </div>
);

const Collage: React.FC<{video: string; izq?: any; der?: any; fondo?: string}> = ({video, izq, der, fondo = "#7c1f24"}) => {
  // el marco ocupa el sitio del afiche que falte
  const marcoIzq = izq ? 480 : 140;
  const marcoAncho = 1920 - marcoIzq - (der ? 480 : 140);
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = interpolate(f, [24, 58], [1, 0], ease);
  const b = interpolate(f, [24, 58], [1.8, 1], ease);
  return (
    <AbsoluteFill style={{backgroundColor: fondo, backgroundImage: "linear-gradient(#ffffff22 2px, transparent 2px), linear-gradient(90deg, #ffffff22 2px, transparent 2px)", backgroundSize: "70px 70px"}}>
      <AbsoluteFill style={{scale: String(interpolate(f, [0, 135], [1, 1.06]))}}>
        {izq && <div style={{position: "absolute", left: 90, top: 160, rotate: "-2deg"}}>
          <div style={sello(f, 34)}><Afiche {...izq} color="#e8b62c" tinta="#7c1f24" /></div>
        </div>}
        {der && <div style={{position: "absolute", right: 90, top: 160, rotate: "2deg"}}>
          <div style={sello(f, 42)}><Afiche {...der} color="#ece6d6" tinta="#c2233a" /></div>
        </div>}
        <div style={{position: "absolute", left: marcoIzq, top: 90, width: marcoAncho, height: 900, background: "#111", padding: 20, boxSizing: "border-box", boxShadow: "0 40px 90px #000c"}}>
          <Fondo video={video} style={{...cubre, filter: `sepia(.55) contrast(1.1) grayscale(${g}) brightness(${b})`}} />
        </div>
      </AbsoluteFill>
      <Prensa f={f} />
    </AbsoluteFill>
  );
};

// Seis formas de armar la cifra: 0 letras · 1 contador · 2 caída · 3 billetes · 4 marcador · 5 cheque (todas se estampan como sello)
const Anio: React.FC<{video: string; anio: string; unidad?: string; forma?: number}> = ({video, anio, unidad, forma = 0}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const tam = Math.min(380, 2200 / anio.length);
  const letras = anio.split("");
  const caja = (hijos: React.ReactNode, color = "#fff") => (
    <AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", fontFamily: M, fontSize: tam, whiteSpace: "pre", color, textShadow: "0 12px 50px #000a"}}>{hijos}</AbsoluteFill>
  );
  const etiqueta = (top: number, color = "#ffd24a") => unidad ? <div style={{position: "absolute", top, width: "100%", textAlign: "center", fontFamily: M, fontSize: Math.min(110, 1650 / (unidad.length * 0.85)), letterSpacing: 14, color, textShadow: "0 8px 30px #000c"}}>{unidad}</div> : null;
  const estampa = (hijos: React.ReactNode) => <AbsoluteFill style={sello(f, 32)}>{hijos}</AbsoluteFill>;
  let cuerpo: React.ReactNode;
  if (forma === 1) {
    cuerpo = estampa(<>{caja(<span style={{fontVariantNumeric: "tabular-nums"}}>{anio}</span>)}
      <div style={{position: "absolute", left: 560, top: 730, height: 16, borderRadius: 8, background: "#ffd24a", width: 800}} />{etiqueta(780)}</>);
  } else if (forma === 2) {
    cuerpo = estampa(<>{caja(letras.map((c, i) => <span key={i} style={{display: "inline-block"}}>{c}</span>))}{etiqueta(760)}</>);
  } else if (forma === 3) {
    cuerpo = <>{Array.from({length: 22}).map((_, i) => { const x = (i * 397) % 1900; const y = ((i * 233 + f * (9 + (i % 5) * 2)) % 1400) - 200;
      return <div key={i} style={{position: "absolute", left: x, top: y, width: 190, height: 90, borderRadius: 10, background: "#c9b27a", border: "8px solid #e6d6a8", rotate: `${(i * 47 + f * 3) % 360}deg`, fontFamily: M, fontSize: 52, color: "#2f6b52", textAlign: "center", lineHeight: "74px"}}>$</div>; })}
      {estampa(<>{caja(<span style={{display: "inline-block"}}>{anio}</span>)}{etiqueta(760)}</>)}</>;
  } else if (forma === 4) {
    const t = Math.min(300, 1600 / letras.length);
    cuerpo = estampa(<><AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", gap: 14, fontFamily: O, fontWeight: 700}}>
      {letras.map((c, i) => c === " " ? <div key={i} style={{width: 30}} /> : <div key={i} style={{width: t * 0.8, height: t * 1.25, background: "linear-gradient(#22262e 49%, #000 49%, #000 51%, #1a1d24 51%)", borderRadius: 18, color: "#ffd24a", fontSize: t, textAlign: "center", lineHeight: `${t * 1.22}px`, transform: "perspective(900px) rotateX(0deg)", boxShadow: "0 20px 40px #0009"}}>{c}</div>)}
    </AbsoluteFill>{etiqueta(800)}</>);
  } else if (forma === 5) {
    cuerpo = estampa(<AbsoluteFill style={{justifyContent: "center", alignItems: "center"}}>
      <div style={{width: 1500, height: 660, background: "#f4efdc", border: "18px double #b08a3c", borderRadius: 20, rotate: "-2deg", boxShadow: "0 40px 90px #000a", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", fontFamily: M, color: "#1f3b2d"}}>
        <div style={{fontSize: Math.min(300, 1900 / anio.length), lineHeight: 1.1}}>{anio}</div>
        <div style={{width: 1200, height: 6, background: "#1f3b2d", opacity: 0.4}} />
        {unidad ? <div style={{fontSize: Math.min(92, 1250 / (unidad.length * 0.85)), letterSpacing: 10, marginTop: 24}}>{unidad}</div> : null}
      </div></AbsoluteFill>);
  } else {
    cuerpo = estampa(<>{caja(letras.map((c, i) => <span key={i}>{c}</span>))}{etiqueta(760)}</>);
  }
  const g = interpolate(f, [22, 56], [1, 0], ease);
  const b = interpolate(f, [22, 56], [0.9, 0.32], ease);
  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <Fondo video={video} style={{...cubre, scale: String(interpolate(f, [0, 105], [1.02, 1.12])), filter: `grayscale(${g}) brightness(${b})`}} />
      {cuerpo}
      <Prensa f={f} />
    </AbsoluteFill>
  );
};

const Etiqueta: React.FC<{video: string; texto: string; color: string}> = ({video, texto, color}) => {
  const f = useCurrentFrame();
  const g = interpolate(f, [20, 54], [1, 0], ease);
  const b = interpolate(f, [20, 54], [1.9, 1], ease);
  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <Fondo video={video} style={{...cubre, filter: `grayscale(${g}) brightness(${b})`}} />
      <div style={{position: "absolute", bottom: 110, width: "100%", display: "flex", justifyContent: "center"}}>
        <div style={{background: color, borderRadius: 18, padding: "18px 44px", fontFamily: O, fontWeight: 700, fontSize: Math.min(88, 3000 / texto.length), color: "#fff", whiteSpace: "pre", boxShadow: "0 18px 40px #0008", ...sello(f, 34, 7)}}>
          {texto}
        </div>
      </div>
      <Prensa f={f} />
    </AbsoluteFill>
  );
};
