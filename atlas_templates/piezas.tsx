// Motor por piezas: cada estilo tiene su aspecto fijo (PIELES); cada corrida combina otra entrada,
// disposición, forma de escribir, cámara, movimiento de la foto, remate y adorno.
import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random, getInputProps} from "remotion";
import {loadFont as playfair} from "@remotion/google-fonts/PlayfairDisplay";
import {loadFont as caveat} from "@remotion/google-fonts/Caveat";
import {loadFont as inter} from "@remotion/google-fonts/Inter";
import {loadFont as anton} from "@remotion/google-fonts/Anton";
import {loadFont as mono} from "@remotion/google-fonts/SpaceMono";

// solo se descarga la letra que usa este plano
const CARGA: Record<string, () => string> = {
  serif: () => playfair("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily,
  mano: () => caveat("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily,
  sans: () => inter("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily,
  cartel: () => anton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily,
  mono: () => mono("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily,
};
const FUENTE = (CARGA[(getInputProps() as any)?.piel?.letra] || CARGA.sans)();

export type Piel = {fondo: string; panel?: string; tinta: string; acento: string; letra: string; adorno: string; filtro?: string; brillo?: boolean; marco?: string};
export type Props = {titular: string; foto: string; cabecera: string; piel: Piel; frames: number; semilla: number;
  prop?: number; grande?: boolean; entrada: number; disposicion: number; texto: number; camara: number; mov: number; remate: number};

const lim = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// adornos propios de cada estilo, siempre en movimiento
const Adorno: React.FC<{tipo: string; c: string; a: string; semilla: number}> = ({tipo, c, a, semilla}) => {
  const f = useCurrentFrame();
  const {durationInFrames: n} = useVideoConfig();
  const r = (k: string) => random(`${semilla}-${k}`);
  const xs = (m: number) => Array.from({length: m}, (_, i) => i);
  const dib = interpolate(f, [0, n * 0.7], [1, 0], lim);
  let hijos: React.ReactNode = null;
  if (tipo === "estrellas" || tipo === "particulas" || tipo === "nieve" || tipo === "confeti")
    hijos = xs(tipo === "confeti" ? 60 : 110).map((i) => {
      const v = 0.3 + r("v" + i) * (tipo === "estrellas" ? 0.2 : 2);
      const x = (r("x" + i) * 1920 + (tipo === "particulas" ? f * v * 2 : Math.sin(f / 20 + i) * 8)) % 1920;
      const y = (r("y" + i) * 1080 + (tipo === "confeti" || tipo === "nieve" ? f * v * 3 : 0)) % 1080;
      return tipo === "confeti" ? <rect key={i} x={x} y={y} width={14} height={8} fill={i % 2 ? a : c} transform={`rotate(${f * v * 4} ${x} ${y})`} />
        : <circle key={i} cx={x} cy={y} r={1 + r("r" + i) * 3} fill={i % 7 ? c : a} opacity={0.3 + 0.6 * Math.abs(Math.sin(f / 14 + i))} />;
    });
  else if (tipo === "rejilla")
    hijos = <g stroke={c} strokeWidth={1.5} opacity={0.28}>
      {xs(25).map((i) => <line key={"v" + i} x1={i * 80 + ((f * 0.6) % 80)} y1={0} x2={i * 80 + ((f * 0.6) % 80)} y2={1080} />)}
      {xs(15).map((i) => <line key={"h" + i} x1={0} y1={i * 80 + ((f * 0.6) % 80)} x2={1920} y2={i * 80 + ((f * 0.6) % 80)} />)}
    </g>;
  else if (tipo === "horizonte")
    hijos = <g stroke={a} strokeWidth={3} opacity={0.8}>
      <circle cx={960} cy={720 - Math.min(f, 60)} r={260} fill={c} stroke="none" opacity={0.55} />
      {xs(9).map((i) => { const y = 760 + Math.pow(((i + (f % 20) / 20) / 9), 2) * 320; return <line key={i} x1={0} y1={y} x2={1920} y2={y} />; })}
      {xs(21).map((i) => <line key={"p" + i} x1={960 + (i - 10) * 60} y1={760} x2={960 + (i - 10) * 260} y2={1080} />)}
    </g>;
  else if (tipo === "renglones")
    hijos = <g>{xs(16).map((i) => <line key={i} x1={0} y1={90 + i * 66} x2={1920 * interpolate(f, [i, i + 18], [0, 1], lim)} y2={90 + i * 66} stroke={c} strokeWidth={2} opacity={0.3} />)}
      <line x1={150} y1={0} x2={150} y2={1080} stroke={a} strokeWidth={3} opacity={0.6} /></g>;
  else if (tipo === "curvas")
    hijos = xs(12).map((i) => <path key={i} d={`M -50 ${100 + i * 90} C 500 ${i * 90 - 60 + Math.sin(f / 25 + i) * 70}, 1300 ${260 + i * 90 + Math.cos(f / 30 + i) * 70}, 1970 ${80 + i * 90}`}
      fill="none" stroke={i % 4 ? c : a} strokeWidth={2.5} opacity={0.4} pathLength={1} strokeDasharray={1} strokeDashoffset={dib} />);
  else if (tipo === "hilos")
    hijos = xs(46).map((i) => <line key={i} x1={r("a" + i) * 1920} y1={r("b" + i) < 0.5 ? 0 : 1080} x2={r("c" + i) * 1920} y2={r("d" + i) * 1080}
      stroke={i % 3 ? c : a} strokeWidth={1.6} opacity={0.35} pathLength={1} strokeDasharray={1} strokeDashoffset={interpolate(f, [i, i + 30], [1, 0], lim)} />);
  else if (tipo === "rayos")
    hijos = <g transform={`rotate(${f * 0.25} 960 540)`}>{xs(18).map((i) => <path key={i} d="M960 540 L1010 -900 L910 -900 Z" fill={i % 2 ? c : a} opacity={0.16} transform={`rotate(${i * 20} 960 540)`} />)}</g>;
  else if (tipo === "manchas" || tipo === "trama")
    hijos = tipo === "manchas"
      ? xs(9).map((i) => <circle key={i} cx={r("x" + i) * 1920} cy={r("y" + i) * 1080} r={interpolate(f, [i * 3, i * 3 + 50], [0, 130 + r("r" + i) * 220], lim)} fill={i % 2 ? c : a} opacity={0.16} />)
      : xs(16 * 9).map((i) => <circle key={i} cx={(i % 16) * 128 + 40} cy={Math.floor(i / 16) * 128 + 40} r={6 + 12 * Math.abs(Math.sin(f / 18 + (i % 16) / 3))} fill={c} opacity={0.14} />);
  else if (tipo === "poligonos")
    hijos = xs(48).map((i) => { const x = (i % 12) * 175 - 40, y = 700 + Math.floor(i / 12) * 110 + Math.sin(f / 22 + i) * 18;
      return <polygon key={i} points={`${x},${y} ${x + 190},${y - 60 - r("h" + i) * 90} ${x + 230},${y + 130}`} fill={i % 3 ? c : a} opacity={0.12 + r("o" + i) * 0.22} />; });
  else if (tipo === "capas")
    hijos = xs(4).map((i) => <path key={i} transform={`translate(${Math.sin(f / 40 + i) * 26 * (i + 1) - 60} ${interpolate(f, [i * 4, i * 4 + 20], [300, 0], lim)})`}
      d={`M0 ${760 + i * 80} Q 500 ${620 + i * 80 + r("q" + i) * 160} 1000 ${770 + i * 70} T 2040 ${720 + i * 80} V 1200 H 0 Z`} fill={i % 2 ? c : a} opacity={0.3 + i * 0.15} />);
  return (
    <AbsoluteFill>
      <svg width={1920} height={1080}>
        {hijos}
        <image href={staticFile("grano.png")} x={-(f % 5) * 12} y={-(f % 3) * 12} width={1980} height={1116} preserveAspectRatio="none" opacity={tipo === "papel" || tipo === "tiza" ? 0.2 : 0.07} />
        {tipo === "lluvia" && xs(120).map((i) => { const x = r("x" + i) * 2100, y = (r("y" + i) * 1200 + f * 38) % 1200 - 80;
          return <line key={i} x1={x} y1={y} x2={x - 14} y2={y + 60} stroke="#fff" strokeWidth={1.5} opacity={0.25} />; })}
        {tipo === "lineas" && <g opacity={0.25}>{xs(108).map((i) => <rect key={i} x={0} y={i * 10 + (f % 10)} width={1920} height={3} fill="#000" />)}</g>}
      </svg>
    </AbsoluteFill>
  );
};

export const MetroComp: React.FC<Props> = (p) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const n = p.frames, t = f / n, P = p.piel, fam = FUENTE;
  const s = spring({frame: f, fps, config: {damping: 15, mass: 0.9}}), u = 1 - s;
  const entrada = [
    `rotate(${u * 540}deg) scale(${s})`, `translateX(${u * 2100}px) rotate(${u * 8}deg)`, `translateY(${-u * 1400}px)`,
    `translateX(${-u * 2100}px) rotate(${-u * 8}deg)`, `translateY(${u * 1400}px) rotate(${u * 5}deg)`, `scale(${0.1 + 0.9 * s})`,
    `scaleY(${Math.max(0.02, s)})`, `scaleX(${Math.max(0.02, s)})`, `perspective(2000px) rotateY(${u * 95}deg)`,
    `perspective(2000px) rotateX(${-u * 95}deg)`, `scale(${1 + u * 2.5})`, `skewX(${u * 30}deg) translateX(${u * 900}px)`,
  ][p.entrada];
  const k = interpolate(t, [0, 1], [0, 1], {easing: Easing.inOut(Easing.quad)});
  const camara = [
    `scale(${1 + 0.09 * k})`, `translateX(${40 - 80 * k}px) scale(1.05)`, `scale(${1.11 - 0.1 * k})`, `translateX(${-40 + 80 * k}px) scale(1.05)`,
    `translateY(${30 - 60 * k}px) scale(1.05)`, `rotate(${-1.6 + 3.2 * k}deg) scale(1.06)`, `perspective(1800px) rotateY(${-7 + 14 * k}deg) scale(1.04)`,
    `scale(${1 + 0.02 * k + 0.09 * interpolate(t, [0.55, 0.62], [0, 1], lim)})`,
  ][p.camara];
  const a0 = fps * 0.45, av = interpolate(f, [a0, Math.max(a0 + 8, n * 0.55)], [0, 1], lim);
  const d = p.disposicion, fila = d === 0 || d === 1 || d === 4, largo = p.titular.length;
  const tam = Math.round((largo > 26 ? 100 : largo > 16 ? 120 : 148) * (P.letra === "mano" ? 1.2 : P.letra === "mono" ? 0.82 : 1));
  // solo texto: la letra más grande que quepa en el recuadro
  const gigante = () => {
    const ancho = (P.letra === "mano" || P.letra === "cartel" ? 0.5 : 0.68), pals = p.titular.split(" ");
    for (let z = 420; z > 120; z -= 10) {
      const cabe = Math.floor(1500 / (z * ancho)); let lineas = 1, u2 = 0;
      for (const w of pals) { if (u2 && u2 + 1 + w.length > cabe) { lineas++; u2 = w.length; } else u2 += (u2 ? 1 : 0) + w.length; }
      if (Math.max(...pals.map((w) => w.length)) <= cabe && lineas * z * 1.12 <= 660) return z;
    }
    return 120;
  };
  const letra = p.grande ? gigante() : tam;
  const golpe = spring({frame: f - a0, fps, config: {damping: 11}});
  const palabras = p.titular.split(" ");
  let i = 0;
  const titulo = (
    <div style={{fontFamily: fam, fontSize: letra, lineHeight: 1.12, color: P.tinta, textAlign: "center", padding: "0 10px",
      textShadow: P.brillo ? `0 0 24px ${P.acento}` : undefined,
      clipPath: p.texto === 2 ? `inset(-15% ${100 - av * 100}% -15% -5%)` : p.texto === 5 ? `inset(${50 - av * 60}% -10%)` : undefined,
      transform: p.texto === 3 ? `scale(${2.4 - 1.4 * golpe})` : undefined, opacity: p.texto === 3 ? Math.min(1, golpe) : 1}}>
      {palabras.map((w, j) => {
        const q = Math.min(1, Math.max(0, av * (palabras.length + 0.5) - j));
        const palabra = p.texto === 0 ? {opacity: q, transform: `scale(${1.6 - 0.6 * q})`}
          : p.texto === 4 ? {opacity: q, transform: `translateY(${(1 - q) * (j % 2 ? 90 : -90)}px) rotate(${(1 - q) * 12}deg)`} : {};
        return (
          <React.Fragment key={j}>
            <span style={{display: "inline-block", ...palabra}}>
              {w.split("").map((c, x) => <span key={x} style={{opacity: p.texto !== 1 || av * largo > i++ ? 1 : 0}}>{c}</span>)}
            </span>{" "}
          </React.Fragment>
        );
      })}
    </div>
  );
  const r = interpolate(t, [0.6, 0.78], [0, 1], lim);
  const remate = (
    <svg width="100%" height={60} viewBox="0 0 600 60" preserveAspectRatio="none" style={{marginTop: 6}}>
      {p.remate === 0 && <path d="M20 25 L580 22" stroke={P.acento} strokeWidth={10} fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - r} />}
      {p.remate === 1 && <path d="M20 30 q 35 -26 70 0 t 70 0 t 70 0 t 70 0 t 70 0 t 70 0 t 70 0 t 70 0" stroke={P.acento} strokeWidth={8} fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - r} />}
      {p.remate === 2 && [0, 1, 2, 3, 4].map((x) => <circle key={x} cx={220 + x * 40} cy={28} r={11 * Math.max(0, Math.min(1, r * 5 - x))} fill={P.acento} />)}
      {p.remate === 3 && <rect x={300 - 280 * r} y={14} width={560 * r} height={22} fill={P.acento} opacity={0.75} />}
    </svg>
  );
  const e = interpolate(t, [0, 1], [0, 1]);
  const mov = [`scale(${1 + 0.14 * e})`, `scale(${1.16 - 0.14 * e})`, `scale(1.14) translateX(${5 - 10 * e}%)`, `scale(1.14) translateX(${-5 + 10 * e}%)`,
    `scale(1.14) translateY(${4 - 8 * e}%)`, `scale(${1.05 + 0.04 * Math.sin(f / 16)}) rotate(${Math.sin(f / 22) * 1.5}deg)`][p.mov];
  const forma = p.foto ? [undefined, "circle(48% at 50% 50%)", "polygon(4% 0, 100% 3%, 96% 100%, 0 97%)"][p.disposicion % 5 === 4 ? 1 : p.remate % 2 ? 2 : 0] : undefined;
  // con la proporción de la foto, el recuadro toma su forma: sin franjas de relleno ni recortes
  // título encima o debajo de la foto: la foto cede el sitio de sus renglones, para que el título no quede pegado al borde del papel
  const porLinea = Math.floor(1540 / (letra * (P.letra === "mano" || P.letra === "cartel" ? 0.5 : 0.64)));
  let lineas = 1, van = 0;
  for (const w of palabras) { if (van && van + 1 + w.length > porLinea) { lineas++; van = w.length; } else van += (van ? 1 : 0) + w.length; }
  const maxW = fila ? (d === 4 ? 780 : 900) : 1500, maxH = fila ? 788 : Math.min(520, 788 - 48 - 66 - lineas * letra * 1.12 - 24);
  const ancho = p.prop ? Math.min(maxW, maxH * p.prop) : 0;
  const medida: React.CSSProperties = p.prop ? {flex: "0 0 auto", width: ancho, height: ancho / p.prop, alignSelf: "center"} : {flex: "1 1 0", alignSelf: "stretch"};
  const foto = p.foto ? (
    <div style={{...medida, minWidth: 0, minHeight: 0, position: "relative", overflow: "hidden",
      border: P.marco, clipPath: forma, boxShadow: forma ? undefined : "0 18px 45px rgba(0,0,0,.45)"}}>
      {/* la misma foto difuminada rellena el marco, así se ve entera y grande sin cortar caras */}
      <Img src={staticFile("fondo.jpg")} style={{position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: P.filtro}} />
      <Img src={staticFile(p.foto)} style={{position: "absolute", width: "100%", height: "100%", objectFit: "contain", filter: P.filtro, transform: p.prop ? `scale(${1 + 0.05 * e})` : mov}} />
    </div>
  ) : null;
  const texto = <div style={{flex: foto && !(p.prop && fila) ? "0 0 auto" : 1, width: foto && fila ? (p.prop ? "auto" : "42%") : "100%", minWidth: 0, display: "flex", flexDirection: "column", justifyContent: "center"}}>
    {p.cabecera && <div style={{fontFamily: fam, fontSize: 44, color: P.acento, textAlign: "center", textTransform: "uppercase", letterSpacing: 5, marginBottom: 18}}>{p.cabecera}</div>}
    {titulo}{remate}</div>;
  const invertido = d === 1 || d === 3;

  return (
    <AbsoluteFill style={{background: P.fondo, overflow: "hidden"}}>
      <Adorno tipo={P.adorno} c={P.tinta} a={P.acento} semilla={p.semilla} />
      <AbsoluteFill style={{transform: camara, alignItems: "center", justifyContent: "center"}}>
        <div style={{width: d === 4 ? 1560 : 1700, height: 900, transform: entrada, background: P.panel, boxShadow: P.panel ? "0 30px 70px rgba(0,0,0,.5)" : undefined,
          padding: 56, boxSizing: "border-box", display: "flex", gap: 48, alignItems: "center",
          flexDirection: fila ? (invertido ? "row-reverse" : "row") : (invertido ? "column-reverse" : "column")}}>
          {foto}{texto}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
