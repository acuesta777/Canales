import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Fraunces";

const serif = loadFont("italic", {weights: ["600"], subsets: ["latin"]}).fontFamily;

export type Acuarela16Props = {
  foto: string;       // archivo en public/: el motivo principal
  frase: string;      // lo que se oye, corta
  pregunta: boolean;  // pinta un signo de pregunta en el remate
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const PAPEL = "#f4ecdc";

export const Acuarela16: React.FC<Acuarela16Props> = (P) => {
  const frame = useCurrentFrame();
  const {durationInFrames: D} = useVideoConfig();
  const t = interpolate(frame, [0, D], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});

  // progreso 0→1 de cada elemento (todo termina antes del frame 80)
  const prog = (desde: number, dur: number) =>
    interpolate(frame, [desde, desde + dur], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});

  // pliegue 3D por mitades: dos hojas de puerta que se abren desde los bordes
  const plegarIzq = prog(0, 32);
  const plegarDer = prog(8, 32);
  const inclinar = prog(0, 38);

  const remate = 50;
  const trazo = interpolate(frame, [remate, remate + 28], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const flipRemate = prog(remate, 28);

  const desdeTexto = 38;
  const nLetras = Math.max(P.frase.length, 1);
  const paso = Math.min(0.9, 24 / nLetras);

  // una veladura: se revela con un óvalo que florece y multiplica sobre lo de atrás; gira sobre su eje (rotateX)
  const Capa = ({id, desde, cx, cy, par, op = 0.85, children}: {id: string; desde: number; cx: number; cy: number; par: number; op?: number; children: React.ReactNode}) => {
    const k = prog(desde, 28);
    return (
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", transform: `perspective(1600px) rotateX(${(1 - k) * 90}deg) scale(${1 + t * par}) translateX(${-t * par * 200}px)`, opacity: op * Math.min(1, k * 3)}}>
        <mask id={id} maskUnits="userSpaceOnUse" x={0} y={0} width={1920} height={1080}>
          <ellipse cx={cx} cy={cy} rx={k * 1900} ry={k * 1250} fill="#fff" />
        </mask>
        <g mask={`url(#${id})`}><g filter="url(#acuarela)">{children}</g></g>
      </svg>
    );
  };

  const escena = (s: string) => {
    const kFoto = prog(36, 28);
    const kFlor1 = prog(remate, 28);
    const kFlor2 = prog(remate + 4, 24);
    return (
      <>
        <AbsoluteFill style={{transform: `scale(${1 + t * 0.075})`}}>
          {/* de abajo hacia arriba: colinas, montes, motivo, sol, cielo */}
          <Capa id={`cielo${s}`} desde={46} cx={600} cy={100} par={0.01} op={0.7}>
            <linearGradient id={`g${s}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7fb0d8" /><stop offset="1" stopColor="#f6c39a" /></linearGradient>
            <rect x={40} y={40} width={1840} height={700} fill={`url(#g${s})`} />
          </Capa>
          <Capa id={`sol${s}`} desde={42} cx={1500} cy={260} par={0.015}><circle cx={1500} cy={270} r={150} fill="#f2a241" /></Capa>
          <Capa id={`montes${s}`} desde={30} cx={300} cy={700} par={0.025} op={0.75}>
            <path d="M-40 760 L260 430 L470 610 L700 360 L1010 690 L1330 470 L1620 660 L1960 460 L1960 860 L-40 860 Z" fill="#8d79a8" />
          </Capa>
          <Capa id={`colinas${s}`} desde={24} cx={1600} cy={950} par={0.045}>
            <path d="M-40 850 Q 400 700 900 850 T 1960 800 L1960 1100 L-40 1100 Z" fill="#7d9a5c" />
            <path d="M-40 970 Q 600 860 1200 990 T 1960 940 L1960 1100 L-40 1100 Z" fill="#4f7350" />
          </Capa>

          {/* motivo principal: la foto pintada, con reserva de papel detrás */}
          <svg width={1920} height={1080} style={{position: "absolute", transform: `perspective(1600px) rotateX(${(1 - kFoto) * 90}deg) scale(${1 + t * 0.035})`, opacity: Math.min(1, kFoto * 3)}}>
            <mask id={`motivo${s}`} maskUnits="userSpaceOnUse" x={0} y={0} width={1920} height={1080}>
              <g filter="url(#acuarela)">
                <ellipse cx={560} cy={520} rx={kFoto * 420} ry={kFoto * 470} fill="#fff" />
              </g>
            </mask>
            <g mask={`url(#motivo${s})`}>
              <rect width={1920} height={1080} fill={PAPEL} />
              <image href={staticFile(P.foto)} x={140} y={50} width={840} height={940} preserveAspectRatio="xMidYMin slice" style={{filter: "saturate(1.35) contrast(1.05) brightness(1.06)"}} />
            </g>
          </svg>

          {/* floración grande del remate */}
          <Capa id={`flor${s}`} desde={remate} cx={1400} cy={540} par={0.02} op={0.5}>
            <circle cx={1400} cy={540} r={330 * kFlor1} fill="#c65a6e" />
            <circle cx={1540} cy={460} r={200 * kFlor2} fill="#5b7fb4" />
          </Capa>

          {/* pincelada: signo de pregunta o subrayado */}
          <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", transform: `perspective(1600px) rotateX(${(1 - flipRemate) * 90}deg)`}}>
            <g filter="url(#acuarela)" fill="none" stroke="#2b3a6b" strokeLinecap="round" opacity={0.9}>
              {P.pregunta ? (
                <>
                  <path d="M1290 210 C 1300 90 1540 80 1550 220 C 1555 320 1420 320 1420 440" strokeWidth={46} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - trazo} opacity={trazo > 0 ? 1 : 0} />
                  <circle cx={1420} cy={540} r={32} fill="#2b3a6b" stroke="none" opacity={trazo > 0.95 ? 1 : 0} />
                </>
              ) : (
                <path d="M1090 955 Q 1420 915 1780 940" strokeWidth={28} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - trazo} opacity={trazo > 0 ? 1 : 0} />
              )}
            </g>
          </svg>

          {/* la frase: cada letra gira sobre su propio eje y sube */}
          <div style={{position: "absolute", left: 1040, top: 610, width: 780, textShadow: "0 0 18px #f6f0e2, 0 0 10px #f6f0e2, 0 0 4px #f6f0e2", fontFamily: serif, fontStyle: "italic", fontSize: P.frase.length > 34 ? 76 : 96, lineHeight: 1.15, color: "#1f2d57", textAlign: "center"}}>
            {P.frase.split(" ").map((palabra, k) => {
              const ini = P.frase.split(" ").slice(0, k).join(" ").length;
              return (
                <React.Fragment key={k}>
                  <span style={{display: "inline-block", whiteSpace: "nowrap"}}>
                    {palabra.split("").map((c, i) => {
                      const a = interpolate(frame, [desdeTexto + (ini + i) * paso, desdeTexto + (ini + i) * paso + 14], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.4))});
                      const o = Math.min(1, Math.max(0, a) * 3);
                      return <span key={i} style={{display: "inline-block", opacity: o, transformOrigin: "50% 100%", transform: `perspective(500px) translateY(${(1 - a) * 50}px) rotateX(${(1 - a) * -90}deg)`}}>{c}</span>;
                    })}
                  </span>{" "}
                </React.Fragment>
              );
            })}
          </div>
        </AbsoluteFill>

        {/* relieve del papel prensado en frío */}
        <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.55}}>
          <filter id={`papel${s}`}>
            <feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves={4} seed={11} />
            <feDiffuseLighting surfaceScale={1.8} lightingColor="#fff"><feDistantLight azimuth={235} elevation={60} /></feDiffuseLighting>
          </filter>
          <rect width={1920} height={1080} filter={`url(#papel${s})`} />
        </svg>
      </>
    );
  };

  return (
    <AbsoluteFill style={{background: PAPEL, overflow: "hidden"}}>
      <svg width={0} height={0} style={{position: "absolute"}}>
        {/* borde irregular + granulado + borde oscuro de secado */}
        <filter id="acuarela" x="-10%" y="-10%" width="120%" height="120%" colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves={3} seed={7} result="ruido" />
          <feDisplacementMap in="SourceGraphic" in2="ruido" scale={55} xChannelSelector="R" yChannelSelector="G" result="forma" />
          <feGaussianBlur in="forma" stdDeviation={1.6} result="suave" />
          <feTurbulence type="fractalNoise" baseFrequency="0.18" numOctaves={2} seed={3} result="grano" />
          <feColorMatrix in="grano" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.4 1.6" result="alfaGrano" />
          <feComposite in="suave" in2="alfaGrano" operator="in" result="pigmento" />
          <feMorphology in="suave" operator="erode" radius={7} result="chica" />
          <feGaussianBlur in="chica" stdDeviation={5} result="chicaSuave" />
          <feComposite in="suave" in2="chicaSuave" operator="out" result="borde" />
          <feColorMatrix in="borde" type="matrix" values="0.65 0 0 0 0  0 0.65 0 0 0  0 0 0.65 0 0  0 0 0 0.9 0" result="bordeOscuro" />
          <feMerge><feMergeNode in="pigmento" /><feMergeNode in="bordeOscuro" /></feMerge>
        </filter>
      </svg>

      {/* pliegue 3D: dos hojas que se abren como puertas desde los bordes */}
      <AbsoluteFill style={{perspective: 2400, perspectiveOrigin: "50% 50%"}}>
        <div style={{position: "absolute", left: 0, top: 0, width: 961, height: 1080, overflow: "hidden", background: PAPEL, transformOrigin: "0% 50%", transform: `rotateX(${(1 - inclinar) * 28}deg) rotateY(${-(1 - plegarIzq) * 100}deg)`}}>
          <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080}}>{escena("L")}</div>
        </div>
        <div style={{position: "absolute", left: 960, top: 0, width: 960, height: 1080, overflow: "hidden", background: PAPEL, transformOrigin: "100% 50%", transform: `rotateX(${(1 - inclinar) * 28}deg) rotateY(${(1 - plegarDer) * 100}deg)`}}>
          <div style={{position: "absolute", left: -960, top: 0, width: 1920, height: 1080}}>{escena("R")}</div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
