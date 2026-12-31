import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Jost";

const jost = loadFont("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Origami20Props = {titulo: string; bajada: string; palabra: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
type Pt = [number, number];

export const Origami20: React.FC<Origami20Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const paso = (a: number, b: number) => interpolate(frame, [a * k, b * k], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const p1 = paso(22, 38), p2 = paso(38, 54), p3 = paso(56, 70);
  const avion = spring({frame: frame - 70 * k, fps, config: {damping: 12}});
  const vuelo = paso(78, 124);

  // puertas: dos mitades que se abren con perspectiva
  const abre = (a: number, b: number) => interpolate(frame, [a * k, b * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const fIzq = abre(0, 24), fDer = abre(6, 30);

  // pliegue: el vértice que gira se proyecta a distancia d·cos(θ) de la línea
  const gira = (v: Pt, a: Pt, b: Pt, t: number): Pt => {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const u = ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / (dx * dx + dy * dy);
    const fx = a[0] + u * dx, fy = a[1] + u * dy, c = Math.cos(t * Math.PI);
    return [fx + (v[0] - fx) * c, fy + (v[1] - fy) * c];
  };
  const pts = (l: Pt[]) => l.map((p) => p.join(",")).join(" ");
  const punta = (lado: number, t: number) => {
    const a: Pt = [0, -330], b: Pt = [lado * 240, -90];
    return <polygon points={pts([a, b, gira([lado * 240, -330], a, b, t)])} fill={t > 0.5 ? "#e6dcc8" : "#fffaf0"}
      style={{filter: `brightness(${1 - 0.22 * Math.sin(t * Math.PI)})`}} stroke="#cfc2a8" strokeWidth={2} />;
  };

  // loop del avión; el rumbo sale de la derivada
  const pos = (u: number): Pt => [160 + u * 1500 + Math.sin(u * 2 * Math.PI) * 330, 760 - u * 500 - (1 - Math.cos(u * 2 * Math.PI)) * 170];
  const [ax, ay] = pos(vuelo), [bx, by] = pos(vuelo + 0.01);
  const rumbo = (Math.atan2(by - ay, bx - ax) * 180) / Math.PI;
  const estela = Array.from({length: 80}, (_, i) => pos((i / 79) * vuelo));

  // contenidos: giran sobre su propio eje (rotateX), de abajo hacia arriba
  const gx = (desde: number) => spring({frame: frame - desde * k, fps, config: {damping: 14, stiffness: 90}});
  const tira = (desde: number) => {
    const s = gx(desde);
    return {transform: `perspective(900px) rotateX(${(1 - s) * -90}deg)`, transformOrigin: "50% 50%", opacity: s > 0.02 ? 1 : 0};
  };
  const foto = gx(30);

  const escena = (
    <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080, background: "linear-gradient(#a9d8ef, #fbf1da)", overflow: "hidden"}}>
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        <defs><filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx={0} dy={14} stdDeviation={14} floodOpacity={0.22} /></filter></defs>
        <g filter="url(#s)"><polygon points="1640,70 1760,190 1640,310" fill="#f3b43f" /><polygon points="1640,70 1520,190 1640,310" fill="#ffd166" /></g>
        {[[260, 190, 1], [1180, 120, 0.7], [760, 300, 0.55]].map(([x, y, s], i) => (
          <g key={i} filter="url(#s)" transform={`translate(${x + frame * (0.5 + i * 0.25)} ${y}) scale(${s})`}>
            <polygon points="-170,40 -90,-30 -30,-10 20,-70 20,40" fill="#fff" /><polygon points="20,-70 90,-20 180,40 20,40" fill="#dfe9f2" />
          </g>))}
        {[["#a7c7a0", "#8bb088", 760, 0.3], ["#79a97a", "#628f66", 860, 0.6], ["#4f8561", "#3f6f50", 970, 1]].map(([c1, c2, y, v], i) => (
          <g key={i} filter="url(#s)" transform={`translate(${-frame * (v as number)} 0)`}>
            {Array.from({length: 8}).map((_, j) => { const x = j * 340 - 100 + i * 120, h = 130 + ((j * 53 + i * 31) % 90); return (
              <g key={j}><polygon points={`${x - 230},1100 ${x - 230},${(y as number) + 60} ${x},${(y as number) - h + 60} ${x},1100`} fill={c1 as string} />
                <polygon points={`${x},${(y as number) - h + 60} ${x + 230},${(y as number) + 60} ${x + 230},1100 ${x},1100`} fill={c2 as string} /></g>); })}
          </g>))}
        {/* la hoja que se pliega */}
        {frame < 70 * k && (
          <g filter="url(#s)" transform={`translate(960 640) scale(${1 - 0.85 * p3 * p3} 1)`}>
            <polygon points="0,-330 240,-90 240,330 -240,330 -240,-90" fill="#fffaf0" />
            {punta(-1, p1)}{punta(1, p2)}
            <path d="M0 -330V330" stroke="#cfc2a8" strokeWidth={3} strokeDasharray="10 10" />
          </g>)}
        {frame >= 70 * k && (
          <>
            <polyline points={pts(estela)} fill="none" stroke="#2f5d7c" strokeWidth={6} strokeDasharray="2 16" strokeLinecap="round" />
            <path id="ruta" d={"M" + estela.map((p) => `${p[0]} ${p[1] - 26}`).join(" L")} fill="none" />
            <text fontFamily={jost} fontWeight={700} fontSize={54} fill="#2f5d7c" letterSpacing={10}>
              <textPath href="#ruta" startOffset="6%">{P.palabra.slice(0, Math.floor(interpolate(frame, [96 * k, 130 * k], [0, P.palabra.length], clamp)))}</textPath>
            </text>
            <g filter="url(#s)" transform={`translate(${ax} ${ay}) rotate(${rumbo}) scale(${avion * 1.25})`}>
              <polygon points="130,0 -100,-80 -50,-6" fill="#fffaf0" /><polygon points="130,0 -50,-6 -105,45" fill="#e2d6bd" /><polygon points="130,0 -50,-6 -40,30" fill="#a8987a" />
            </g>
          </>)}
      </svg>
      <div style={{position: "absolute", left: 96, top: 70, maxWidth: 1000}}>
        <div style={{...tira(50), display: "inline-block", background: "#fffaf0", padding: "18px 40px", fontFamily: jost, fontWeight: 700, fontSize: P.titulo.length > 24 ? 62 : 80, color: "#2f3e4e", boxShadow: "0 14px 24px #0003"}}>{P.titulo}</div>
        <div style={{...tira(40), marginTop: 20, width: "fit-content", background: "#e9785a", padding: "12px 34px", fontFamily: jost, fontWeight: 700, fontSize: 38, color: "#fff", boxShadow: "0 12px 20px #0003"}}>{P.bajada}</div>
      </div>
      {/* foto que gira sobre su eje */}
      <div style={{position: "absolute", left: 1090, top: 470, width: 520, height: 500, background: "#fffaf0", padding: 20, boxSizing: "border-box", boxShadow: "0 24px 40px #0004", transformOrigin: "50% 50%", transform: `perspective(1400px) rotateX(${(1 - foto) * -90}deg) rotate(3deg)`, opacity: foto > 0.02 ? 1 : 0}}>
        <div style={{width: "100%", height: "100%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 15%"}} />
        <div style={{position: "absolute", right: 0, top: 0, width: 0, height: 0, borderLeft: "70px solid #d9ccb1", borderBottom: "70px solid transparent"}} />
      </div>
    </div>
  );

  return (
    <AbsoluteFill style={{background: "#1f2d3b", overflow: "hidden"}}>
      {/* mitad izquierda: puerta con bisagra en el borde izquierdo */}
      <div style={{position: "absolute", left: 0, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "0% 50%",
        transform: `perspective(2400px) rotateY(${(1 - fIzq) * 100}deg) rotateX(${(1 - fIzq) * 16}deg)`,
        filter: `brightness(${0.45 + 0.55 * fIzq})`, opacity: fIzq > 0.001 ? 1 : 0}}>
        <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080}}>{escena}</div>
      </div>
      {/* mitad derecha: puerta con bisagra en el borde derecho */}
      <div style={{position: "absolute", left: 960, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "100% 50%",
        transform: `perspective(2400px) rotateY(${(1 - fDer) * -100}deg) rotateX(${(1 - fDer) * -16}deg)`,
        filter: `brightness(${0.45 + 0.55 * fDer})`, opacity: fDer > 0.001 ? 1 : 0}}>
        <div style={{position: "absolute", left: -960, top: 0, width: 1920, height: 1080}}>{escena}</div>
      </div>
    </AbsoluteFill>
  );
};
