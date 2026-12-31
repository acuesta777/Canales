import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont as loadMarker} from "@remotion/google-fonts/PermanentMarker";
import {loadFont as loadHand} from "@remotion/google-fonts/PatrickHand";

const marker = loadMarker("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const hand = loadHand("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Postits22Props = {
  nombre: string;
  fotos: string[];   // archivos en public/, máx. 5
  frase: string;     // nota clave, corta, de lo que se oye
  clave: string;     // palabra que rodea el marcador rojo
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const COLORES = ["#ffe66d", "#ff9bb3", "#9fe0ff", "#b8f29a", "#ffc56d"];
// centro x, centro y, giro
const LUGARES = [[430, 320, -6], [1010, 290, 4], [1530, 350, -3], [650, 750, 5], [1300, 770, -5]];

export const Postits22: React.FC<Postits22Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const fotos = P.fotos.slice(0, 5);
  // ORDEN INVERTIDO: primero la nota clave (frame 0), luego las fotos, al final fondo y marco
  const FOTO_INI = 28;
  const paso = 7;
  const claveF = 0;

  const llega = (desde: number, dur: number = 20) =>
    spring({frame: frame - desde, fps, durationInFrames: dur, config: {damping: 9, stiffness: 140}});
  const clave = llega(claveF, 24);
  const temblor = interpolate(frame, [20, 34], [9, 0], clamp) * (frame > 20 ? 1 : 0) * Math.sin(frame * 2.4);
  const circulo = interpolate(frame, [42, 58], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  // máquina de escribir
  const escribir = (txt: string, ini: number, fin: number) => {
    const n = Math.min(txt.length, Math.floor(interpolate(frame, [ini, fin], [0, txt.length + 1], clamp)));
    return n;
  };

  const Chinche = ({x, y, desde}: {x: number; y: number; desde: number}) => {
    const s = spring({frame: frame - desde, fps, durationInFrames: 12, config: {damping: 11, stiffness: 220}});
    return frame < desde ? null : (
      <svg style={{position: "absolute", left: x - 22, top: y - 22, transform: `scale(${2.2 - 1.2 * s})`}} width={44} height={44}>
        <defs>
          <radialGradient id="pin" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stopColor="#ffb3a8" /><stop offset="45%" stopColor="#d8342b" /><stop offset="100%" stopColor="#6e1410" />
          </radialGradient>
        </defs>
        <circle cx={22} cy={22} r={17} fill="url(#pin)" />
        <circle cx={16} cy={15} r={4} fill="#fff" opacity={0.75} />
      </svg>
    );
  };

  const Nota = ({w, h, color, s, rot, big = 0, children}: {w: number; h: number; color: string; s: number; rot: number; big?: number; children: React.ReactNode}) => (
    <div style={{
      width: w, height: h, position: "relative",
      transform: `scale(${1.5 - 0.5 * s + big * (1 - s)}) rotate(${rot + (1 - s) * 14}deg)`,
      background: `linear-gradient(180deg, rgba(0,0,0,0.10) 0, rgba(0,0,0,0.02) 46px, transparent 60px), ${color}`,
      // sombra en dos capas: crece cuando la nota está en el aire
      boxShadow: `0 ${3 + (1 - s) * 40}px ${8 + (1 - s) * 50}px rgba(0,0,0,0.35), 0 ${10 + (1 - s) * 60}px ${30 + (1 - s) * 60}px rgba(0,0,0,0.22)`,
      borderBottomRightRadius: 46,
    }}>
      {children}
      <div style={{position: "absolute", right: 0, bottom: 0, width: 46, height: 46, borderTopLeftRadius: 14, borderBottomRightRadius: 46, background: "linear-gradient(315deg, rgba(0,0,0,0.04), rgba(0,0,0,0.22) 50%, rgba(255,255,255,0.35) 52%, transparent 75%)"}} />
    </div>
  );

  const partes = P.frase.split(" ");
  const nFrase = escribir(P.frase, 4, 38);
  const offsets: number[] = [];
  partes.reduce((acc, w, i) => {
    offsets[i] = acc;
    return acc + w.length + 1;
  }, 0);

  const fondoOp = interpolate(frame, [52, 80], [0, 1], clamp);
  const marcoOp = interpolate(frame, [62, 80], [0, 1], clamp);

  const tamFrase = P.frase.length > 44 ? 58 : P.frase.length > 26 ? 74 : 92;

  return (
    <AbsoluteFill style={{background: "#4a2c14"}}>
      <AbsoluteFill style={{transform: `translate(${temblor}px, ${temblor * 0.6}px) scale(${interpolate(frame, [0, D], [1, 1.04])})`}}>
        {/* corcho con filtros SVG (aparece de último) */}
        <svg width={1920} height={1080} style={{position: "absolute", opacity: fondoOp}}>
          <defs>
            <radialGradient id="corcho" cx="45%" cy="40%" r="75%">
              <stop offset="0%" stopColor="#c99456" /><stop offset="100%" stopColor="#8a5a2c" />
            </radialGradient>
            {[0.9, 0.25, 0.04].map((f, i) => (
              <filter key={i} id={`r${i}`}>
                <feTurbulence type="fractalNoise" baseFrequency={f} numOctaves={3} seed={i + 3} />
                <feColorMatrix type="saturate" values="0" />
              </filter>
            ))}
          </defs>
          <rect width={1920} height={1080} fill="url(#corcho)" />
          {[0.45, 0.3, 0.25].map((op, i) => (
            <rect key={i} width={1920} height={1080} filter={`url(#r${i})`} opacity={op} style={{mixBlendMode: "multiply"}} />
          ))}
        </svg>
        {/* marco de madera con vetas (de último) */}
        <div style={{position: "absolute", inset: 0, opacity: marcoOp, border: "38px solid transparent", borderImage: "repeating-linear-gradient(93deg, #5b3416 0 14px, #7a4a22 14px 23px, #4a2a10 23px 31px) 38", boxShadow: "inset 0 0 40px rgba(0,0,0,0.55)"}} />

        {/* hilo rojo entre chinches, se mece */}
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          {fotos.slice(1).map((_, i) => {
            const [x1, y1] = LUGARES[i], [x2, y2] = LUGARES[i + 1];
            const desde = FOTO_INI + (i + 1) * paso + 12;
            const k = interpolate(frame, [desde, desde + 8], [0, 1], clamp);
            const caida = 70 + Math.sin(frame / 14 + i) * 9;
            return <path key={i} d={`M${x1} ${y1 - 190} Q ${(x1 + x2) / 2} ${(y1 + y2) / 2 - 190 + caida} ${x2} ${y2 - 190}`}
              fill="none" stroke="#c0231f" strokeWidth={4} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - k} opacity={k > 0 ? 0.9 : 0} />;
          })}
        </svg>

        {fotos.map((f, i) => {
          const desde = FOTO_INI + i * paso;
          const [x, y, rot] = LUGARES[i];
          if (frame < desde) return null;
          const s = llega(desde, 20);
          const nNombre = escribir(P.nombre, desde + 4, desde + 16);
          return (
            <React.Fragment key={f}>
              <div style={{position: "absolute", left: x - 190, top: y - 210, transform: `translate(${(1 - s) * (960 - x)}px, ${(1 - s) * (580 - y)}px)`}}>
                <Nota w={380} h={420} color={COLORES[i]} s={s} rot={rot} big={1.0}>
                  <Img src={staticFile(f)} style={{position: "absolute", left: 22, top: 52, width: 336, height: 290, objectFit: "cover", objectPosition: "50% 20%"}} />
                  <div style={{position: "absolute", left: 0, right: 0, bottom: 14, textAlign: "center", fontFamily: hand, fontSize: 36, color: "#2a1d10"}}>
                    {P.nombre.slice(0, nNombre)}<span style={{opacity: 0}}>{P.nombre.slice(nNombre)}</span>
                  </div>
                </Nota>
              </div>
              <Chinche x={x} y={y - 190} desde={desde + 8} />
            </React.Fragment>
          );
        })}

        {/* remate: la nota clave aparece primero, enorme en el centro, y retrocede */}
        {frame >= claveF && (
          <>
            <div style={{position: "absolute", left: 960 - 370, top: 580 - 270}}>
              <Nota w={740} h={540} color="#fff27a" s={clave} rot={-2} big={1.4}>
                <div style={{position: "absolute", inset: "70px 50px 50px", display: "flex", flexWrap: "wrap", alignContent: "center", justifyContent: "center", columnGap: 24, fontFamily: marker, fontSize: tamFrase, lineHeight: 1.25, color: "#1b1712", textAlign: "center"}}>
                  {partes.map((w, i) => {
                    const v = Math.max(0, Math.min(w.length, nFrase - offsets[i]));
                    return (
                      <span key={i} style={{position: "relative"}}>
                        {w.slice(0, v)}<span style={{opacity: 0}}>{w.slice(v)}</span>
                        {w.toLowerCase().includes(P.clave.toLowerCase()) && (
                          <svg viewBox="0 0 100 60" preserveAspectRatio="none" style={{position: "absolute", left: "-12%", top: "-8%", width: "124%", height: "116%", overflow: "visible"}}>
                            <ellipse cx={50} cy={30} rx={50} ry={29} fill="none" stroke="#d42a22" strokeWidth={7} vectorEffect="non-scaling-stroke"
                              pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - circulo} opacity={circulo > 0 ? 1 : 0} transform="rotate(-4 50 30)" />
                          </svg>
                        )}
                      </span>
                    );
                  })}
                </div>
              </Nota>
            </div>
            <Chinche x={960} y={580 - 250} desde={claveF + 16} />
          </>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
