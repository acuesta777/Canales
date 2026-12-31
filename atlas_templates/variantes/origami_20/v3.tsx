import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Jost";

const jost = loadFont("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Origami20Props = {titulo: string; bajada: string; palabra: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
type Pt = [number, number];

export const Origami20: React.FC<Origami20Props> = (P) => {
  const frame = useCurrentFrame();
  const {durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const paso = (a: number, b: number) => interpolate(frame, [a * k, b * k], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

  // todo está quieto: posiciones del último cuadro
  const fr = D - 1;

  // máscaras
  const cielo = paso(0, 40);
  const mont = [paso(14, 40), paso(22, 48), paso(30, 56)];
  const hojaIn = paso(8, 36), hojaOut = paso(56, 70);
  const avionR = paso(70, 90);
  const vuelo = paso(78, 124);
  const fotoT = paso(100, 130);
  const tit = paso(4, 26);
  const baj = paso(20, 42);

  const pts = (l: Pt[]) => l.map((p) => p.join(",")).join(" ");
  const diag = (c: number) => `-300,-300 ${c + 300},-300 -300,${c + 300}`;

  const punta = (lado: number) => {
    const a: Pt = [0, -330], b: Pt = [lado * 240, -90];
    // estado plegado final de la punta (t = 1): el vértice se refleja sobre la línea a-b
    const v: Pt = [lado * 240, -330];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const u = ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / (dx * dx + dy * dy);
    const fx = a[0] + u * dx, fy = a[1] + u * dy;
    const g: Pt = [fx - (v[0] - fx), fy - (v[1] - fy)];
    return <polygon points={pts([a, b, g])} fill="#e6dcc8" style={{filter: "brightness(0.78)"}} stroke="#cfc2a8" strokeWidth={2} />;
  };
  const puntaFinal = (lado: number) => {
    const a: Pt = [0, -330], b: Pt = [lado * 240, -90];
    const v: Pt = [lado * 240, -330];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const u = ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / (dx * dx + dy * dy);
    const fx = a[0] + u * dx, fy = a[1] + u * dy;
    return <polygon points={pts([a, b, [fx - (v[0] - fx), fy - (v[1] - fy)]])} fill="#e6dcc8" stroke="#cfc2a8" strokeWidth={2} style={{filter: "brightness(1)"}} />;
  };
  void punta;

  // loop del avión; el rumbo sale de la derivada
  const pos = (u: number): Pt => [160 + u * 1500 + Math.sin(u * 2 * Math.PI) * 330, 760 - u * 500 - (1 - Math.cos(u * 2 * Math.PI)) * 170];
  const [ax, ay] = pos(1), [bx, by] = pos(1.01);
  const rumbo = (Math.atan2(by - ay, bx - ax) * 180) / Math.PI;
  const estela = Array.from({length: 80}, (_, i) => pos(i / 79));
  const nEstela = Math.max(2, Math.ceil(80 * vuelo));
  const fsPalabra = P.palabra.length > 40 ? 40 : 54;

  const tituloFs = P.titulo.length > 40 ? 52 : P.titulo.length > 24 ? 62 : 80;

  return (
    <AbsoluteFill style={{background: "linear-gradient(#a9d8ef, #fbf1da)", overflow: "hidden"}}>
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        <defs>
          <filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx={0} dy={14} stdDeviation={14} floodOpacity={0.22} /></filter>
          <clipPath id="cielo"><polygon points={diag(lerp(-300, 4100, cielo))} /></clipPath>
          {mont.map((t, i) => (
            <clipPath id={`mont${i}`} key={i}><rect x={-400} y={-100} width={lerp(0, 2800, t)} height={1400} /></clipPath>
          ))}
          <clipPath id="hojaIn"><polygon points={diag(lerp(900, 2600, hojaIn))} /></clipPath>
          <clipPath id="hojaOut"><rect x={lerp(560, 960, hojaOut)} y={200} width={lerp(800, 0, hojaOut)} height={900} /></clipPath>
          <clipPath id="avion"><circle cx={ax} cy={ay} r={420 * avionR} /></clipPath>
        </defs>

        <g clipPath="url(#cielo)">
          <g filter="url(#s)"><polygon points="1640,70 1760,190 1640,310" fill="#f3b43f" /><polygon points="1640,70 1520,190 1640,310" fill="#ffd166" /></g>
          {[[260, 190, 1], [1180, 120, 0.7], [760, 300, 0.55]].map(([x, y, s], i) => (
            <g key={i} filter="url(#s)" transform={`translate(${x + fr * (0.5 + i * 0.25)} ${y}) scale(${s})`}>
              <polygon points="-170,40 -90,-30 -30,-10 20,-70 20,40" fill="#fff" /><polygon points="20,-70 90,-20 180,40 20,40" fill="#dfe9f2" />
            </g>))}
        </g>

        {[["#a7c7a0", "#8bb088", 760, 0.3], ["#79a97a", "#628f66", 860, 0.6], ["#4f8561", "#3f6f50", 970, 1]].map(([c1, c2, y, v], i) => (
          <g key={i} clipPath={`url(#mont${i})`}>
            <g filter="url(#s)" transform={`translate(${-fr * (v as number)} 0)`}>
              {Array.from({length: 8}).map((_, j) => { const x = j * 340 - 100 + i * 120, h = 130 + ((j * 53 + i * 31) % 90); return (
                <g key={j}><polygon points={`${x - 230},1100 ${x - 230},${(y as number) + 60} ${x},${(y as number) - h + 60} ${x},1100`} fill={c1 as string} />
                  <polygon points={`${x},${(y as number) - h + 60} ${x + 230},${(y as number) + 60} ${x + 230},1100 ${x},1100`} fill={c2 as string} /></g>); })}
            </g>
          </g>))}

        {/* la hoja plegada se destapa y se cierra con máscaras */}
        {frame < 70 * k && (
          <g clipPath="url(#hojaIn)">
            <g clipPath="url(#hojaOut)">
              <g filter="url(#s)" transform="translate(960 640)">
                <polygon points="0,-330 240,-90 240,330 -240,330 -240,-90" fill="#fffaf0" />
                {puntaFinal(-1)}{puntaFinal(1)}
                <path d="M0 -330V330" stroke="#cfc2a8" strokeWidth={3} strokeDasharray="10 10" />
              </g>
            </g>
          </g>)}

        {frame >= 70 * k && (
          <>
            <polyline points={pts(estela.slice(0, nEstela))} fill="none" stroke="#2f5d7c" strokeWidth={6} strokeDasharray="2 16" strokeLinecap="round" />
            <path id="ruta" d={"M" + estela.map((p) => `${p[0]} ${p[1] - 26}`).join(" L")} fill="none" />
            <text fontFamily={jost} fontWeight={700} fontSize={fsPalabra} fill="#2f5d7c" letterSpacing={10}>
              <textPath href="#ruta" startOffset="6%">{P.palabra.slice(0, Math.floor(interpolate(frame, [96 * k, 130 * k], [0, P.palabra.length], clamp)))}</textPath>
            </text>
            <g clipPath="url(#avion)">
              <g filter="url(#s)" transform={`translate(${ax} ${ay}) rotate(${rumbo}) scale(1.25)`}>
                <polygon points="130,0 -100,-80 -50,-6" fill="#fffaf0" /><polygon points="130,0 -50,-6 -105,45" fill="#e2d6bd" /><polygon points="130,0 -50,-6 -40,30" fill="#a8987a" />
              </g>
            </g>
          </>)}
      </svg>

      <div style={{position: "absolute", left: 90, top: 70, maxWidth: 1000}}>
        <div style={{display: "inline-block", background: "#fffaf0", padding: "18px 40px", boxShadow: "0 14px 24px #0003", clipPath: `inset(calc(${(1 - tit) * 100}% - ${40 * tit}px) -60px -60px -60px)`}}>
          <span style={{display: "block", transform: `translateY(${(1 - tit) * 60}px)`, fontFamily: jost, fontWeight: 700, fontSize: tituloFs, color: "#2f3e4e"}}>{P.titulo}</span>
        </div>
        <div style={{marginTop: 20, width: "fit-content", maxWidth: 1000, background: "#e9785a", padding: "12px 34px", boxShadow: "0 12px 20px #0003", clipPath: `inset(calc(${(1 - baj) * 100}% - ${40 * baj}px) -60px -60px -60px)`}}>
          <span style={{display: "block", transform: `translateY(${(1 - baj) * 50}px)`, fontFamily: jost, fontWeight: 700, fontSize: 38, color: "#fff"}}>{P.bajada}</span>
        </div>
      </div>

      {/* foto: un círculo se abre sobre ella */}
      <div style={{position: "absolute", left: 1090, top: 470, width: 520, height: 500, background: "#fffaf0", padding: 20, boxSizing: "border-box", boxShadow: "0 24px 40px #0004", transformOrigin: "left", transform: "rotate(3deg)", clipPath: fotoT >= 1 ? "none" : `circle(${75 * fotoT}% at 50% 50%)`}}>
        <div style={{width: "100%", height: "100%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 15%"}} />
        <div style={{position: "absolute", right: 0, top: 0, width: 0, height: 0, borderLeft: "70px solid #d9ccb1", borderBottom: "70px solid transparent"}} />
      </div>
    </AbsoluteFill>
  );
};
