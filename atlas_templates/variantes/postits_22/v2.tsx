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
// borde de entrada de cada bloque (dirección desde la que llega)
const BORDES = [[-1, 0], [0, -1], [1, 0], [0, 1], [1, 1]];
const BORDE_CLAVE = [-1, -1];
const VUELO = 9; // frames de vuelo hasta el golpe

export const Postits22: React.FC<Postits22Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const fotos = P.fotos.slice(0, 5);
  const inicio = Math.round(0.04 * D);
  const paso = (0.45 * D) / Math.max(fotos.length, 1);      // una foto detrás de otra, bien separadas
  const claveF = Math.round(0.55 * D);
  const claveL = claveF + VUELO;
  const PALABRA = 4; // frames entre palabras

  const partes = P.frase.split(" ");
  const circuloF = claveL + 6 + partes.length * PALABRA;

  // vuelo seco desde un borde: acelera hasta el golpe
  const vuelo = (desde: number) => interpolate(frame, [desde, desde + VUELO], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  // rebote corto tras el golpe
  const golpe = (desde: number) => (frame >= desde + VUELO ? spring({frame: frame - desde - VUELO, fps, config: {damping: 7, stiffness: 260}}) : 0);

  const temblor = interpolate(frame, [claveL, claveL + 14], [9, 0], clamp) * (frame > claveL ? 1 : 0) * Math.sin(frame * 2.4);
  const circulo = interpolate(frame, [circuloF, circuloF + 20], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  const Chinche = ({x, y, desde}: {x: number; y: number; desde: number}) => {
    const s = spring({frame: frame - desde, fps, config: {damping: 11, stiffness: 220}});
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

  const Nota = ({w, h, color, desde, rot, borde, children}: {w: number; h: number; color: string; desde: number; rot: number; borde: number[]; children: React.ReactNode}) => {
    const p = vuelo(desde);
    const k = golpe(desde);
    const aterrizo = frame >= desde + VUELO;
    const s = p; // altura: la sombra se cierra al golpear
    const tx = borde[0] * 2300 * (1 - p);
    const ty = borde[1] * 1400 * (1 - p);
    const sc = 1 + (aterrizo ? 0.07 * (1 - k) : 0);
    const giro = rot + (1 - p) * (borde[0] + borde[1] || 1) * 25;
    return (
      <div style={{
        width: w, height: h, position: "relative",
        transform: `translate(${tx}px, ${ty}px) scale(${sc}) rotate(${giro}deg)`,
        background: `linear-gradient(180deg, rgba(0,0,0,0.10) 0, rgba(0,0,0,0.02) 46px, transparent 60px), ${color}`,
        boxShadow: `0 ${3 + (1 - s) * 40}px ${8 + (1 - s) * 50}px rgba(0,0,0,0.35), 0 ${10 + (1 - s) * 60}px ${30 + (1 - s) * 60}px rgba(0,0,0,0.22)`,
        borderBottomRightRadius: 46,
      }}>
        {children}
        <div style={{position: "absolute", right: 0, bottom: 0, width: 46, height: 46, borderTopLeftRadius: 14, borderBottomRightRadius: 46, background: "linear-gradient(315deg, rgba(0,0,0,0.04), rgba(0,0,0,0.22) 50%, rgba(255,255,255,0.35) 52%, transparent 75%)"}} />
      </div>
    );
  };

  // palabra que cae desde arriba
  const Cae = ({desde, children, style}: {desde: number; children: React.ReactNode; style?: React.CSSProperties}) => {
    const s = spring({frame: frame - desde, fps, config: {damping: 12, stiffness: 220}});
    const op = interpolate(frame, [desde, desde + 3], [0, 1], clamp);
    return <span style={{display: "inline-block", position: "relative", opacity: op, transform: `translateY(${(1 - s) * -260}px)`, ...style}}>{children}</span>;
  };

  const palabrasNombre = P.nombre.split(" ");
  const tam = P.frase.length > 60 ? 44 : P.frase.length > 40 ? 56 : P.frase.length > 26 ? 74 : 92;

  return (
    <AbsoluteFill style={{background: "#4a2c14"}}>
      <AbsoluteFill style={{transform: `translate(${temblor}px, ${temblor * 0.6}px) scale(${interpolate(frame, [0, D], [1, 1.04])})`}}>
        {/* corcho con filtros SVG */}
        <svg width={1920} height={1080} style={{position: "absolute"}}>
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
        {/* marco de madera con vetas */}
        <div style={{position: "absolute", inset: 0, border: "38px solid transparent", borderImage: "repeating-linear-gradient(93deg, #5b3416 0 14px, #7a4a22 14px 23px, #4a2a10 23px 31px) 38", boxShadow: "inset 0 0 40px rgba(0,0,0,0.55)"}} />

        {/* hilo rojo entre chinches, se mece */}
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          {fotos.slice(1).map((_, i) => {
            const [x1, y1] = LUGARES[i], [x2, y2] = LUGARES[i + 1];
            const desde = inicio + (i + 1) * paso + VUELO + 10;
            const k = interpolate(frame, [desde, desde + 12], [0, 1], clamp);
            const caida = 70 + Math.sin(frame / 14 + i) * 9;
            return <path key={i} d={`M${x1} ${y1 - 190} Q ${(x1 + x2) / 2} ${(y1 + y2) / 2 - 190 + caida} ${x2} ${y2 - 190}`}
              fill="none" stroke="#c0231f" strokeWidth={4} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - k} opacity={k > 0 ? 0.9 : 0} />;
          })}
        </svg>

        {fotos.map((f, i) => {
          const desde = Math.round(inicio + i * paso);
          const [x, y, rot] = LUGARES[i];
          if (frame < desde) return null;
          const aterriza = desde + VUELO;
          return (
            <React.Fragment key={f}>
              <div style={{position: "absolute", left: x - 190, top: y - 210}}>
                <Nota w={380} h={420} color={COLORES[i]} desde={desde} rot={rot} borde={BORDES[i]}>
                  <Img src={staticFile(f)} style={{position: "absolute", left: 22, top: 52, width: 336, height: 290, objectFit: "cover", objectPosition: "50% 20%"}} />
                  <div style={{position: "absolute", left: 0, right: 0, bottom: 14, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: "0.28em", fontFamily: hand, fontSize: 36, color: "#2a1d10"}}>
                    {frame >= aterriza && palabrasNombre.map((w, j) => (
                      <Cae key={j} desde={aterriza + 3 + j * PALABRA}>{w}</Cae>
                    ))}
                  </div>
                </Nota>
              </div>
              <Chinche x={x} y={y - 190} desde={aterriza + 2} />
            </React.Fragment>
          );
        })}

        {/* remate: la nota clave entra gigante al frente */}
        {frame >= claveF && (
          <>
            <div style={{position: "absolute", left: 960 - 370, top: 580 - 270}}>
              <Nota w={740} h={540} color="#fff27a" desde={claveF} rot={-2} borde={BORDE_CLAVE}>
                <div style={{position: "absolute", inset: "70px 50px 50px", display: "flex", flexWrap: "wrap", alignContent: "center", justifyContent: "center", columnGap: 24, fontFamily: marker, fontSize: tam, lineHeight: 1.25, color: "#1b1712", textAlign: "center"}}>
                  {partes.map((w, i) => (
                    <Cae key={i} desde={claveL + 6 + i * PALABRA}>
                      {w}
                      {w.toLowerCase().includes(P.clave.toLowerCase()) && (
                        <svg viewBox="0 0 100 60" preserveAspectRatio="none" style={{position: "absolute", left: "-12%", top: "-8%", width: "124%", height: "116%", overflow: "visible"}}>
                          <ellipse cx={50} cy={30} rx={50} ry={29} fill="none" stroke="#d42a22" strokeWidth={7} vectorEffect="non-scaling-stroke"
                            pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - circulo} opacity={circulo > 0 ? 1 : 0} transform="rotate(-4 50 30)" />
                        </svg>
                      )}
                    </Cae>
                  ))}
                </div>
              </Nota>
            </div>
            <Chinche x={960} y={580 - 250} desde={claveL + 2} />
          </>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
