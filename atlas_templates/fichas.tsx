// Fichas de datos (diseño propio): cada ficha muestra un dato del guion y se arma por piezas.
import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, spring, interpolate} from "remotion";

export type Ficha = {mapa?: {modo?: number; paises: {d: string; marcado: boolean; n?: string; x?: number; y?: number}[]; punto: number[]; z: number; ciudad: string; pais: string; vecinas?: {x: number; y: number; n: string}[]}; tipo: string; titulo: string; items?: string[]; dato?: string; detalle?: string; foto?: string; credito?: string; fondo?: string;
  e?: number; v?: number; pos?: number; cam?: number; r?: number};  // variedad: entrada, diseño, posición, cámara, escritura
export type Tema = {fondo: string; papel: string; tinta: string; acento: string; suave: string; trama: number; lado: number; forma?: number; letra?: number; css?: string; sobre?: string};

// pares de letras (título, texto): uno por video
const LETRAS = [
  ["'Arial Narrow', Arial, sans-serif", "Georgia, serif"],
  ["Impact, sans-serif", "'Helvetica Neue', Arial, sans-serif"],
  ["Futura, sans-serif", "'Avenir Next', sans-serif"],
  ["Didot, serif", "Baskerville, serif"],
  ["'Avenir Next Condensed', sans-serif", "'Avenir Next', sans-serif"],
  ["Rockwell, serif", "'Gill Sans', sans-serif"],
  ["Copperplate, serif", "Palatino, serif"],
];
// forma de las tarjetas: una por video
const formas = (t: Tema): React.CSSProperties[] => [
  {borderRadius: 8},
  {borderRadius: 56},
  {borderRadius: 0, boxShadow: `26px 26px 0 ${t.acento}`},
  {borderRadius: 18, boxShadow: `0 0 0 5px ${t.acento}, 0 0 60px ${t.acento}`},
  {borderRadius: 0, clipPath: "polygon(0 2%,8% 0,19% 2%,33% 0,47% 2%,61% 0,76% 2%,90% 0,100% 2%,99% 98%,88% 100%,72% 98%,58% 100%,41% 98%,27% 100%,12% 98%,0 100%)"},
  {borderRadius: 4, outline: `4px solid ${t.papel}`, outlineOffset: 18},
  {borderRadius: 0, clipPath: "polygon(50px 0,calc(100% - 50px) 0,100% 50px,100% calc(100% - 50px),calc(100% - 50px) 100%,50px 100%,0 calc(100% - 50px),0 50px)"},
];
const lim = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// cómo llega cada tarjeta (p va de 0 a 1): cambia de una ficha a otra
const llegada = (e: number, p: number, lado: number, recorta: boolean): React.CSSProperties => {
  const q = 1 - p, k = recorta && (e === 8 || e === 9) ? 3 : e;
  return [
    {translate: `${q * 260 * lado}px 0`},
    {translate: `0 ${q * 260}px`},
    {translate: `0 ${-q * 420}px`},
    {scale: String(0.3 + 0.7 * p)},
    {scale: String(1 + q * 0.7)},
    {transform: `perspective(1600px) rotateY(${q * 95 * lado}deg)`},
    {transform: `perspective(1600px) rotateX(${-q * 95}deg)`},
    {rotate: `${q * 28 * lado}deg`, scale: String(0.6 + 0.4 * p)},
    {clipPath: `inset(0 ${Math.max(0, q) * 100}% 0 0)`},
    {clipPath: `inset(${Math.max(0, q) * 50}% 0)`},
    {filter: `blur(${Math.max(0, q) * 30}px)`},
  ][k] as React.CSSProperties;
};

const Trama: React.FC<{t: Tema}> = ({t}) => {
  const n = useCurrentFrame();
  const xs = (m: number) => Array.from({length: m}, (_, i) => i);
  const c = t.suave;
  const dibujo = [
    xs(22).map((i) => <path key={i} d={`M${i * 90} 0V1080M0 ${i * 90}H1920`} stroke={c} strokeWidth="2" />),
    xs(36).map((i) => <line key={i} x1={i * 90 - 1100 + (n % 90)} y1={0} x2={i * 90 - 20 + (n % 90)} y2={1080} stroke={c} strokeWidth="3" />),
    xs(22 * 13).map((i) => <circle key={i} cx={(i % 22) * 90 + 20} cy={Math.floor(i / 22) * 90 + 20} r={4 + 3 * Math.sin(n / 12 + i)} fill={c} />),
    xs(10).map((i) => <circle key={i} cx={960} cy={540} r={(i * 120 + n * 1.5) % 1200} fill="none" stroke={c} strokeWidth="5" />),
    xs(8).map((i) => <path key={i} d={`M0 ${i * 160} q240 ${-70 + 40 * Math.sin(n / 20 + i)} 480 0 t480 0 t480 0 t480 0`} fill="none" stroke={c} strokeWidth="4" />),
    xs(70).map((i) => <rect key={i} x={(i * 397) % 1920} y={1080 - ((i * 211 + n * (1 + (i % 4))) % 1180)} width={6 + (i % 5) * 4} height={6 + (i % 5) * 4} fill={c} />),
    <g key="r" transform={`rotate(${n * 0.15} 960 540)`}>{xs(20).map((i) => <path key={i} d="M960 540L1060 -900H860Z" fill={c} opacity="0.5" transform={`rotate(${i * 18} 960 540)`} />)}</g>,
  ][t.trama % 7];
  return <svg width="1920" height="1080" style={{position: "absolute", opacity: 0.18}}>{dibujo}</svg>;
};

// Lugar: mapa con aspecto de mapa real (día, noche o relieve) y la cámara se acerca hasta la ciudad; arriba, la fecha si se dice
const MODOS = [
  {agua: "#9fd3ea", orilla: "#bfe4f3", tierra: "#eceae4", sel: "#fbf9f4", borde: "#a9a6a0", texto: "#3c4043", halo: "#ffffff", pais: "#80868b", carta: "#ffffff", letra: "#202124", chico: "#5f6368", raya: "#d93025"},
  {agua: "#17263c", orilla: "#1d3350", tierra: "#242f3e", sel: "#33435a", borde: "#5b6b82", texto: "#e8d3a8", halo: "#17212e", pais: "#8fa0b8", carta: "#202b3a", letra: "#ffffff", chico: "#b8c4d6", raya: "#ff7a6b"},
  {agua: "#8cc6e6", orilla: "#b3dcef", tierra: "#e3d5b8", sel: "#f3e9d2", borde: "#a08f6c", texto: "#3b3222", halo: "#fbf6ea", pais: "#7a6a4a", carta: "#ffffff", letra: "#202124", chico: "#5f6368", raya: "#c5221f"},
];
const MapaFicha: React.FC<{f: Ficha; t: Tema; n: number}> = ({f, n}) => {
  const m = f.mapa!;
  const c0 = MODOS[(m.modo ?? 0) % MODOS.length];
  const L = "Roboto, 'Helvetica Neue', Arial, sans-serif";
  const ease = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const p = ease(Math.max(0, Math.min(1, (n - 24) / 105)));          // abierto 0,8 s → se acerca en 3,5 s → se queda
  const z = (1 + (m.z - 1) * p) * (1 + Math.max(0, n - 129) * 0.00025);
  const c = [960 + (m.punto[0] - 960) * p, 540 + (m.punto[1] - 540) * p];
  const pin = spring({frame: n - 104, fps: 30, config: {damping: 10}});
  const aparece = interpolate(n, [0, 12], [0, 1], lim);
  const lleno = interpolate(n, [92, 118], [0, 1], lim);
  const lejos = interpolate(n, [60, 95], [1, 0], lim);
  const orden = [...m.paises.filter((q) => !q.marcado), ...m.paises.filter((q) => q.marcado)];
  return (
    <AbsoluteFill style={{background: c0.agua}}>
      <svg width="1920" height="1080" style={{position: "absolute", opacity: aparece}}>
        <g transform={`translate(960 540) scale(${z}) translate(${-c[0]} ${-c[1]})`}>
          {m.paises.map((q, i) => <path key={"o" + i} d={q.d} fill="none" stroke={c0.orilla} strokeWidth={26} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />)}
          {orden.map((q, i) => <path key={i} d={q.d} fill={q.marcado ? c0.sel : c0.tierra} stroke={c0.borde} strokeWidth={2} vectorEffect="non-scaling-stroke" />)}
          {m.paises.filter((q) => q.marcado).map((q, i) => <path key={"m" + i} d={q.d} fill="none" stroke={c0.raya} strokeWidth={4} strokeDasharray="14 9" vectorEffect="non-scaling-stroke" />)}
          {m.paises.filter((q) => q.n).map((q, i) => <text key={"n" + i} x={q.x} y={q.y} textAnchor="middle" fontSize={(q.marcado ? 46 : 32) / z} fontFamily={L} fontWeight={500} letterSpacing={3 / z} opacity={lejos}
            fill={c0.pais} stroke={c0.halo} strokeWidth={6 / z} paintOrder="stroke">{q.n}</text>)}
          {(m.vecinas ?? []).map((v, i) => <g key={"v" + i} opacity={lleno}>
            <circle cx={v.x} cy={v.y} r={6 / z} fill={c0.halo} stroke={c0.texto} strokeWidth={3 / z} />
            <text x={v.x + 14 / z} y={v.y + 9 / z} fontSize={27 / z} fontFamily={L} fontWeight={500} fill={c0.texto} stroke={c0.halo} strokeWidth={6 / z} paintOrder="stroke">{v.n}</text>
          </g>)}
          <g transform={`translate(${m.punto[0]} ${m.punto[1]}) scale(${pin / z})`}>
            <ellipse rx={30} ry={10} fill="#000" opacity={0.28} />
            <path d="M0 0 C-6 -40 -52 -58 -52 -106 A52 52 0 1 1 52 -106 C52 -58 6 -40 0 0Z" fill="#ea4335" stroke="#b31412" strokeWidth={3} />
            <circle cy={-106} r={19} fill="#7d0f0b" />
          </g>
          <text x={m.punto[0]} y={m.punto[1] + 62 / z} textAnchor="middle" fontSize={56 / z} fontFamily={L} fontWeight="bold" opacity={lleno} fill={c0.texto} stroke={c0.halo} strokeWidth={10 / z} paintOrder="stroke">{m.ciudad}</text>
        </g>
      </svg>
      <div style={{position: "absolute", left: 70, top: 64, display: "flex", alignItems: "center", gap: 26, background: c0.carta, color: c0.letra, borderRadius: 60, padding: "24px 54px 24px 36px",
        fontFamily: L, fontSize: 50, boxShadow: "0 6px 26px rgba(0,0,0,.32)", opacity: aparece, transform: `translateY(${(1 - aparece) * -30}px)`}}>
        <svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke={c0.chico} strokeWidth="2.6" strokeLinecap="round"><circle cx="10" cy="10" r="7" /><path d="M15.5 15.5L22 22" /></svg>
        {(m.ciudad + (m.pais ? `, ${m.pais}` : "")).slice(0, Math.max(0, Math.round((n - 8) * 0.9)))}
      </div>
      {f.dato || f.titulo ? <div style={{position: "absolute", left: 70, bottom: 74, background: c0.carta, color: c0.letra, borderRadius: 26, padding: "26px 48px", fontFamily: L, boxShadow: "0 6px 26px rgba(0,0,0,.32)", opacity: aparece}}>
        {f.dato ? <div style={{fontSize: 118, fontWeight: 700, lineHeight: 1}}>{f.dato}</div> : null}
        {f.titulo ? <div style={{fontSize: 46, color: c0.chico, marginTop: 8}}>{f.titulo}</div> : null}
      </div> : null}
    </AbsoluteFill>);
};

export const FichaVista: React.FC<{f: Ficha; t: Tema}> = ({f, t}) => {
  const n = useCurrentFrame();
  if (f.mapa) return <MapaFicha f={f} t={t} n={n} />;
  const forma = t.forma ?? 0, e = f.e ?? 0, v = f.v ?? 0, r = f.r ?? 0;
  const [FUERTE, SERIF] = LETRAS[t.letra ?? 0];
  if (forma === 3) t = {...t, papel: "#14141a", tinta: "#f4f1ea"};
  const marco = formas(t)[forma];
  const entra = (desde: number) => spring({frame: n - desde, fps: 30, config: {damping: [16, 11, 22, 200][e % 4], stiffness: 120}});
  // escritura: letra a letra, palabra a palabra o el renglón entero que sube
  const escribe = (s: string, desde: number): React.ReactNode => {
    if (r === 0) return s.slice(0, Math.max(0, Math.floor((n - desde) * 1.4)));
    if (r === 1) return s.split(" ").map((w, i) => <span key={i} style={{opacity: interpolate(n - desde - i * 3, [0, 7], [0, 1], lim)}}>{w} </span>);
    const p = entra(desde);
    return <span style={{display: "inline-block", opacity: Math.min(1, p), translate: r === 2 ? `0 ${(1 - p) * 34}px` : `${(1 - p) * -60}px 0`}}>{s}</span>;
  };
  const caja = (desde: number, extra: React.CSSProperties = {}): React.CSSProperties => {
    const p = entra(desde);
    return {background: t.papel, color: t.tinta, boxShadow: "0 24px 60px rgba(0,0,0,.45)", ...marco,
      opacity: Math.min(1, p * 1.6), ...llegada(e, p, t.lado, !!marco.clipPath), ...extra};
  };
  const items = f.items ?? [];
  let cuerpo: React.ReactNode;
  if (f.tipo === "fecha" && v === 1) {
    cuerpo = (
      <div style={{textAlign: "center", color: t.sobre ?? "#fff"}}>
        <div style={{font: `bold 380px ${FUERTE}`, lineHeight: 1, color: t.sobre ?? t.papel, textShadow: `14px 14px 0 ${t.acento}`, scale: String(0.6 + 0.4 * entra(6))}}>{f.dato}</div>
        <div style={caja(18, {display: "inline-block", padding: "18px 60px", font: `bold 64px ${FUERTE}`})}>{f.titulo.toUpperCase()}</div>
        <div style={{font: `48px ${SERIF}`, marginTop: 34, height: 70}}>{escribe(f.detalle ?? "", 34)}</div>
      </div>);
  } else if (f.tipo === "fecha" && v === 2) {
    cuerpo = (
      <div style={{display: "flex", alignItems: "center", gap: 70}}>
        <div style={caja(6, {width: 560, height: 560, borderRadius: "50%", clipPath: "none", border: `18px double ${t.acento}`, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center"})}>
          <div style={{font: `bold 150px ${SERIF}`}}>{f.dato}</div>
          <div style={{font: `bold 40px ${FUERTE}`, color: t.acento, textAlign: "center", padding: "0 40px"}}>{f.titulo.toUpperCase()}</div>
        </div>
        <div style={{width: 760, font: `bold 70px ${SERIF}`, color: t.sobre ?? "#fff"}}>{escribe(f.detalle ?? "", 26)}</div>
      </div>);
  } else if (f.tipo === "lista" && v === 1) {
    cuerpo = (
      <div style={{width: 1300}}>
        <div style={{font: `bold 66px ${FUERTE}`, color: t.sobre ?? "#fff", marginBottom: 34}}>{f.titulo.toUpperCase()}</div>
        {items.map((it, i) => (
          <div key={i} style={caja(12 + i * 14, {width: 1100, marginLeft: i % 2 ? 200 : 0, marginBottom: 26, padding: "28px 44px", font: `48px ${SERIF}`})}>{it}</div>))}
      </div>);
  } else if (f.tipo === "lista" && v === 2) {
    cuerpo = (
      <div style={{width: 1300, color: t.sobre ?? "#fff"}}>
        <div style={{font: `bold 66px ${FUERTE}`, color: t.sobre ?? t.papel, marginBottom: 40}}>{f.titulo.toUpperCase()}</div>
        <div style={{borderLeft: `8px solid ${t.acento}`, paddingLeft: 60}}>
          {items.map((it, i) => (
            <div key={i} style={{position: "relative", padding: "30px 0", font: `52px ${SERIF}`, minHeight: 66}}>
              <div style={{position: "absolute", left: -84, top: 44, width: 40, height: 40, borderRadius: 20, background: t.acento, scale: String(entra(16 + i * 16))}} />
              {escribe(it, 18 + i * 16)}
            </div>))}
        </div>
      </div>);
  } else if (f.tipo === "cifras" && v > 0) {
    const redondo = v === 2;
    cuerpo = (
      <div style={{textAlign: "center"}}>
        <div style={{font: `bold 70px ${FUERTE}`, color: t.sobre ?? "#fff", marginBottom: 46}}>{f.titulo.toUpperCase()}</div>
        <div style={{display: "flex", flexDirection: redondo ? "row" : "column", gap: 30, justifyContent: "center", alignItems: "center"}}>
          {items.map((it, i) => {
            const [num, ...resto] = it.split(" ");
            const lado = 1600 / Math.max(3, items.length);
            return (
              <div key={i} style={caja(14 + i * 14, redondo ? {width: lado, height: lado, borderRadius: "50%", clipPath: "none", border: `16px solid ${t.acento}`, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center"}
                : {width: 1200, padding: "18px 56px", display: "flex", alignItems: "center", gap: 44, textAlign: "left"})}>
                <div style={{font: `bold ${num.length > 3 ? 92 : 124}px ${FUERTE}`, color: redondo ? t.tinta : t.acento}}>{num}</div>
                <div style={{font: `40px ${SERIF}`, padding: redondo ? "0 34px" : 0}}>{resto.join(" ")}</div>
              </div>);
          })}
        </div>
      </div>);
  } else if (f.tipo === "pregunta" && v === 1) {
    cuerpo = (
      <div style={{display: "flex", gap: 70, alignItems: "center"}}>
        <div style={{font: `bold 640px ${SERIF}`, color: t.acento, lineHeight: 1, rotate: `${Math.sin(n / 18) * 7}deg`, scale: String(entra(4))}}>?</div>
        <div style={{width: 1000, color: t.sobre ?? "#fff"}}>
          <div style={{font: `bold 46px ${FUERTE}`, color: t.suave, letterSpacing: 8}}>{f.titulo.toUpperCase()}</div>
          <div style={{font: `bold 88px ${SERIF}`, lineHeight: 1.25, marginTop: 24, minHeight: 340}}>{escribe(f.dato ?? "", 22)}</div>
        </div>
      </div>);
  } else if (f.tipo === "pregunta" && v === 2) {
    cuerpo = (
      <div style={{width: 1500, textAlign: "center", color: t.sobre ?? "#fff"}}>
        <div style={caja(4, {display: "inline-block", padding: "16px 48px", font: `bold 40px ${FUERTE}`, letterSpacing: 8})}>{f.titulo.toUpperCase()}</div>
        <div style={{font: `bold 112px ${SERIF}`, lineHeight: 1.2, marginTop: 56, minHeight: 280}}>{escribe(f.dato ?? "", 18)}</div>
        <div style={{height: 14, width: 700 * entra(40), background: t.acento, margin: "20px auto"}} />
      </div>);
  } else if (f.tipo === "fecha") {
    cuerpo = (
      <div style={caja(10, {width: 900, textAlign: "center", overflow: "hidden"})}>
        <div style={{background: t.acento, color: "#FFF", font: `bold 58px ${FUERTE}`, padding: "20px 0", letterSpacing: 6}}>{f.titulo.toUpperCase()}</div>
        <div style={{font: `bold 260px ${SERIF}`, lineHeight: 1.15}}>{f.dato}</div>
        <div style={{font: `46px ${SERIF}`, padding: "0 30px 40px", height: 60}}>{escribe(f.detalle ?? "", 32)}</div>
      </div>);
  } else if (f.tipo === "lista") {
    cuerpo = (
      <div style={caja(6, {width: 1180, padding: "44px 70px"})}>
        <div style={{font: `bold 56px ${FUERTE}`, color: t.acento, borderBottom: `5px solid ${t.tinta}`, paddingBottom: 14}}>{f.titulo.toUpperCase()}</div>
        {items.map((it, i) => (
          <div key={i} style={{font: `46px ${SERIF}`, padding: "22px 0", borderBottom: "2px solid rgba(0,0,0,.12)", minHeight: 56}}>{escribe(`${i + 1}. ${it}`, 22 + i * 18)}</div>))}
      </div>);
  } else if (f.tipo === "cifras") {
    cuerpo = (
      <div style={{textAlign: "center"}}>
        <div style={{font: `bold 70px ${FUERTE}`, color: t.sobre ?? "#fff", marginBottom: 50}}>{f.titulo.toUpperCase()}</div>
        <div style={{display: "flex", gap: 36, justifyContent: "center"}}>
          {items.map((it, i) => {
            const [num, ...resto] = it.split(" ");
            return (
              <div key={i} style={caja(14 + i * 14, {width: 1560 / Math.max(3, items.length), padding: "50px 10px", borderTop: `14px solid ${t.acento}`})}>
                <div style={{font: `bold ${items.some((x) => x.split(" ")[0].length > 3) ? 104 : 150}px ${FUERTE}`}}>{num}</div>
                <div style={{font: `40px ${SERIF}`}}>{resto.join(" ")}</div>
              </div>);
          })}
        </div>
      </div>);
  } else if (f.tipo === "recorrido") {
    // la línea se mueve TODO el tiempo de la ficha (nunca se anima rápido y se queda quieta): llega a cada punto cuando el audio lo dice
    const fin = Math.max(60, Math.round(((f as any).dur ?? 6) * 30) - 24);       // el último punto llega un poco antes de que acabe la ficha
    const tp: number[] = items.map((_, i) => {
      const dicho = ((f as any).tiempos ?? [])[i];
      const parejo = 20 + ((fin - 20) * i) / Math.max(1, items.length - 1);
      return i === 0 ? 20 : Math.min(fin, Math.max(dicho != null ? Math.round(dicho * 30) - 6 : parejo, 20 + i * 12));
    });
    for (let i = 1; i < tp.length; i++) tp[i] = Math.max(tp[i], tp[i - 1] + 12);
    const largo = interpolate(n, tp, items.map((_, i) => i / Math.max(1, items.length - 1)), {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
    const x = (i: number) => 420 + (i * 1080) / Math.max(1, items.length - 1);
    const y = (i: number) => (i % 2 ? 440 : 660);
    cuerpo = (
      <AbsoluteFill>
        <div style={{position: "absolute", top: 120, width: "100%", textAlign: "center", font: `bold 70px ${FUERTE}`, color: t.sobre ?? "#fff"}}>{f.titulo.toUpperCase()}</div>
        <svg width="1920" height="1080">
          <path d={items.map((_, i) => `${i ? "L" : "M"}${x(i)} ${y(i)}`).join("")} fill="none" stroke={t.acento} strokeWidth="12" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - largo} />
          {items.map((it, i) => {
            const s = entra(tp[i]);
            return (
              <g key={i} opacity={s}>
                <circle cx={x(i)} cy={y(i)} r={26 * s} fill={t.papel} stroke={t.acento} strokeWidth="8" />
                <text x={x(i)} y={y(i) + (i % 2 ? -60 : 100)} textAnchor="middle" fill={t.sobre ?? "#fff"} style={{font: `bold ${it.length > 18 ? 36 : 46}px ${FUERTE}`}}>{it}</text>
              </g>);
          })}
        </svg>
      </AbsoluteFill>);
  } else if (f.tipo === "personaje") {
    cuerpo = (
      <div style={{display: "flex", gap: 100, alignItems: "center", flexDirection: t.lado === 1 ? "row" : "row-reverse"}}>
        <div style={caja(4, {padding: 16, border: `6px solid ${t.acento}`})}>
          {f.foto ? <Img src={staticFile(f.foto)} style={{width: 600, height: 780, objectFit: "cover", objectPosition: "50% 20%", display: "block"}} /> : null}
        </div>
        <div style={{width: 940, color: t.sobre ?? "#fff"}}>
          <div style={{font: `bold 108px ${SERIF}`, lineHeight: 1.05, opacity: entra(14), translate: `0 ${(1 - entra(14)) * 40}px`}}>{f.titulo.toUpperCase()}</div>
          <div style={{height: 8, width: 320 * entra(22), background: t.acento, margin: "26px 0"}} />
          <div style={{font: `bold 56px ${FUERTE}`, color: t.suave, opacity: entra(28)}}>{f.dato}</div>
          {items.map((it, i) => (
            <div key={i} style={{font: `46px ${SERIF}`, marginTop: 18, opacity: entra(42 + i * 14), translate: `${(1 - entra(42 + i * 14)) * 50}px 0`}}>{it}</div>))}
          {f.detalle ? <div style={{font: `italic 56px ${SERIF}`, color: t.acento, marginTop: 34, minHeight: 70}}>{escribe(`«${f.detalle}»`, 56 + items.length * 14)}</div> : null}
        </div>
      </div>);
  } else if (f.tipo === "cita") {
    const texto = `«${f.dato ?? ""}»`;
    const ritmo = Math.max(1, texto.length / 80);   // siempre termina de escribirse en unos 80 cuadros
    const van = Math.max(0, Math.floor((n - 18) * ritmo));
    cuerpo = (
      <div style={caja(4, {width: 1360, minHeight: 560, padding: "70px 100px", borderRadius: 2, rotate: `${-1 * t.lado}deg`})}>
        <div style={{font: `bold 34px 'Courier New', monospace`, letterSpacing: 5, color: t.acento, borderBottom: `3px solid ${t.tinta}`, paddingBottom: 18}}>{f.titulo.toUpperCase()}</div>
        <div style={{font: `${texto.length > 140 ? 52 : 66}px 'Courier New', monospace`, lineHeight: 1.45, marginTop: 44}}>
          {texto.slice(0, van)}<span style={{opacity: n % 20 < 10 ? 1 : 0}}>▌</span>
          <span style={{opacity: 0}}>{texto.slice(van)}</span>
        </div>
      </div>);
  } else if (f.tipo === "capitulo") {
    cuerpo = (
      <div style={{width: 1920, textAlign: "center", background: "rgba(0,0,0,.72)", padding: "56px 0 66px", scale: `1 ${entra(4)}`}}>
        <div style={{font: `bold 36px ${FUERTE}`, color: t.acento, letterSpacing: 14, opacity: entra(16)}}>{(f.detalle ?? "").toUpperCase()}</div>
        <div style={{font: `bold 100px ${SERIF}`, color: "#FFF", marginTop: 16, letterSpacing: interpolate(entra(18), [0, 1], [16, 3]), opacity: Math.min(1, entra(18))}}>{f.titulo.toUpperCase()}</div>
      </div>);
  } else if (f.tipo === "collage") {
    cuerpo = (
      <div style={{display: "flex", gap: 90, alignItems: "center"}}>
        {f.foto ? (
          <div style={caja(4, {padding: 22, rotate: `${-3 * t.lado}deg`})}>
            <Img src={staticFile(f.foto)} style={{height: 720, maxWidth: 780, objectFit: "cover", display: "block"}} />
            {f.credito ? <div style={{font: `22px ${SERIF}`, paddingTop: 8}}>{f.credito}</div> : null}
          </div>) : null}
        <div style={caja(24, {width: 720, padding: "60px 50px", borderLeft: `18px solid ${t.acento}`})}>
          <div style={{font: `bold ${Math.min(190, 620 / (0.68 * Math.max(1, ...String(f.dato ?? "").split(" ").map((w) => w.length))))}px ${FUERTE}`, color: t.acento, lineHeight: 1}}>{f.dato}</div>
          <div style={{font: `bold 56px ${FUERTE}`, marginTop: 10}}>{f.titulo.toUpperCase()}</div>
          <div style={{font: `40px ${SERIF}`, marginTop: 24, minHeight: 100}}>{escribe(f.detalle ?? "", 44)}</div>
        </div>
      </div>);
  } else {
    cuerpo = (
      <div style={caja(8, {width: 1300, padding: "80px 90px", borderBottom: `20px solid ${t.acento}`})}>
        <div style={{font: `bold 46px ${FUERTE}`, color: t.acento, letterSpacing: 8}}>{f.titulo.toUpperCase()}</div>
        <div style={{font: `bold 82px ${SERIF}`, lineHeight: 1.25, marginTop: 30, minHeight: 320}}>{escribe(f.dato ?? "", 24)}</div>
      </div>);
  }
  return (
    <AbsoluteFill style={{background: t.css ?? t.fondo}}>
      {t.css ? null : <Trama t={t} />}
      {f.fondo && !t.css ? <Img src={staticFile(f.fondo)} style={{position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "blur(6px) grayscale(.6) brightness(.35)", scale: String(1.05 + n * 0.0004)}} /> : null}
      <AbsoluteFill style={{justifyContent: "center", alignItems: "center",
        // posición y movimiento de cámara propios de cada ficha
        ...[{scale: String(1 + n * 0.00045)}, {scale: String(1.07 - n * 0.0004)}, {translate: `${40 - n * 0.5}px 0`}, {translate: `${n * 0.5 - 40}px 0`},
          {rotate: `${-1.2 + n * 0.012}deg`}, {translate: `0 ${36 - n * 0.4}px`}][f.cam ?? 0]}}>
        {f.tipo === "recorrido" ? cuerpo : <div style={{translate: ["pregunta", "fecha", "lista", "cita"].includes(f.tipo) && !(f.tipo === "pregunta" && v === 2) ? ["0 0", "-180px 0", "180px 0", "0 60px"][f.pos ?? 0] : "0 0"}}>{cuerpo}</div>}
      </AbsoluteFill>
    </AbsoluteFill>);
};
