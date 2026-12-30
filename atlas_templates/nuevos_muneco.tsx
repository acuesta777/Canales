
import {useVideoConfig, spring} from "remotion";
import {loadFont} from "@remotion/google-fonts/Montserrat";
const font = loadFont("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily;
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// un aspecto por video: ropa, pelo y decorado
const LOOKS = [
  {traje: "chaleco", pelo: "rulos", barba: false, colores: {}, fondo: "#DCCDB4", piso: "#B86E58", ciudad: false},
  {traje: "saco", pelo: "gorra", barba: false, colores: {saco: "#2F4A6D", sacoCl: "#3D5C85", sacoOsc: "#22344F", gorra: "#B04A4A", gorraOsc: "#8E3A3A"}, fondo: "#8FCBC6", piso: "#E9D8A6", ciudad: true},
  {traje: "chaleco", pelo: "pelado", barba: true, colores: {chaleco: "#3F6B4F", chalecoOsc: "#315640"}, fondo: "#B6B4D8", piso: "#6E5551", ciudad: false},
  {traje: "saco", pelo: "rulos", barba: false, colores: {saco: "#8C3F5D", sacoCl: "#A04E6E", sacoOsc: "#70314A", pelo: "#1F1A17", peloOsc: "#14100E"}, fondo: "#F2C9A0", piso: "#9A5946", ciudad: true},
  {traje: "chaleco", pelo: "gorra", barba: true, colores: {chaleco: "#C08A2E", chalecoOsc: "#9C6E22"}, fondo: "#A9C7E0", piso: "#74726F", ciudad: true},
] as const;

// Personaje inventado con articulaciones: entra caminando y señala el cartel
export const Muneco: React.FC<{titulo: string; bulto: boolean; ropa: number}> = ({titulo, bulto, ropa}) => {
  const L = LOOKS[ropa % LOOKS.length];
  Object.assign(P, L.colores);
  const f = useCurrentFrame(); const {fps, durationInFrames: D} = useVideoConfig();
  const llega = D * 0.45;
  const x = interpolate(f, [0, llega], [-260, 520], clamp);
  const anda = 1 - interpolate(f, [llega - 12, llega], [0, 1], clamp);
  const paso = Math.sin(f / 5) * anda;
  const senala = spring({frame: f - llega, fps, config: {damping: 10}});
  const cartel = spring({frame: f - llega + 6, fps, config: {damping: 12}});
  const bolsa = bulto ? <g transform="translate(0 62) scale(0.62)"><ellipse rx={88} ry={100} fill="#c9973f" /><rect x={-28} y={-122} width={56} height={34} rx={12} fill="#8a6425" /><text y={32} textAnchor="middle" fontFamily={font} fontWeight={900} fontSize={96} fill="#fff8ea">$</text></g> : null;
  return (<AbsoluteFill>
    <Escena fondo={L.fondo}>
      {L.ciudad ? [0, 1, 2, 3, 4, 5, 6].map((i) => <rect key={i} x={i * 290} y={500 - (i % 3) * 90} width={220} height={500} rx={14} fill="#00000022" />)
        : <Ventana x={1100} y={120} w={620} h={560} />}
      <rect y={900} width={1920} height={180} fill={L.piso} />
      <Persona2 x={x} y={985 - Math.abs(Math.cos(f / 5)) * 14 * anda} s={0.92} traje={L.traje} pelo={L.pelo} barba={L.barba} enMano={bolsa}
        habla={f > llega} pose={{pI: paso * 24, pD: -paso * 24, rI: Math.max(0, paso) * 30, rD: Math.max(0, -paso) * 30,
          bI: interpolate(senala, [0, 1], [6 + paso * 20, 112]), aI: interpolate(senala, [0, 1], [8, 6]), bD: -10 - paso * 8, cab: senala * 5}} />
    </Escena>
    <div style={{position: "absolute", left: 940, top: 230, width: 840, padding: "56px 56px", background: "#fff8ea", borderRadius: 36, fontFamily: font,
      fontWeight: 900, fontSize: 82, lineHeight: 1.12, color: "#2E2A2A", textAlign: "center", boxShadow: "0 18px 0 rgba(0,0,0,0.18)", transform: `scale(${cartel})`}}>{titulo}</div>
  </AbsoluteFill>);
};
