// Plantillas del arco 13 («Lo que dijeron en privado»): portada de capítulo, cronología y cita.
import React from "react";
import {AbsoluteFill, useCurrentFrame, interpolate, Img, staticFile} from "remotion";
const serif="Cinzel, Trajan Pro, Georgia, serif", crema="#f6ead0", rojo="#c1121f";
const verde="radial-gradient(ellipse at 50% 30%, #0b3d27 0%, #041a11 70%, #010806 100%)";
const fade=(f:number,a=0,d=12)=>interpolate(f,[a,a+d],[0,1],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
export const Capitulo=({n,titulo,foto}:any)=>{const f=useCurrentFrame();return <AbsoluteFill style={{background:"#000"}}>
 {foto?<Img src={staticFile(foto)} style={{width:"100%",height:"100%",objectFit:"cover",filter:"grayscale(1) brightness(.33)",transform:`scale(${1+f*0.0008})`}}/>:<AbsoluteFill style={{background:verde}}/>}
 <AbsoluteFill style={{alignItems:"center",justifyContent:"center",fontFamily:serif,color:crema}}>
  <div style={{opacity:fade(f,4),fontSize:46,letterSpacing:22}}>—— CAPÍTULO {n} ——</div>
  <div style={{opacity:fade(f,12),fontSize:128,fontWeight:700,marginTop:24,transform:`translateY(${(1-fade(f,12,16))*30}px)`}}>{titulo}</div>
  <div style={{height:14,background:rojo,width:520*fade(f,22,20),marginTop:30}}/></AbsoluteFill></AbsoluteFill>};
export const Cronologia=({hitos:HITOS}:any)=>{const f=useCurrentFrame();const p=interpolate(f,[8,100],[0,1],{extrapolateRight:"clamp"});return <AbsoluteFill style={{background:verde,fontFamily:serif,color:crema}}>
 <div style={{position:"absolute",left:320,top:640,width:1420,borderTop:"4px dotted #6f8f7f"}}/>
 <div style={{position:"absolute",left:320,top:640,width:1280*p,height:5,background:crema}}/>
 {HITOS.map(([a,t]:any,i:number)=>{const o=fade(f,8+i*40),x=320+i*(1280/Math.max(1,HITOS.length-1)),ult=f>=8+i*40&&(i==HITOS.length-1||f<48+i*40);return <div key={a} style={{position:"absolute",left:x-250,width:500,top:450,textAlign:"center",opacity:o*(ult?1:.55)}}>
  <div style={{fontSize:ult?96:66,fontWeight:700,height:150,display:"flex",alignItems:"flex-end",justifyContent:"center"}}>{a}</div>
  <div style={{width:30,height:30,borderRadius:20,background:ult?rojo:crema,border:`4px solid ${crema}`,margin:"22px auto"}}/>
  <div style={{fontSize:34,letterSpacing:4}}>{t}</div></div>})}
</AbsoluteFill>};
export const Cita=({foto,subs,ondas,rotulo}:any)=>{const f=useCurrentFrame();const s=subs.find((x:any)=>f/30>=x[0]&&f/30<x[1]);return <AbsoluteFill style={{background:"#000",fontFamily:serif,color:crema}}>
 {foto?<Img src={staticFile(foto)} style={{width:"100%",height:"100%",objectFit:"cover",filter:"grayscale(1) brightness(.42)",transform:`scale(${1+f*0.0002})`}}/>:<AbsoluteFill style={{background:verde}}/>}
 <div style={{position:"absolute",top:70,width:"100%",textAlign:"center",fontSize:34,letterSpacing:10,color:"#ff8f8f"}}>{rotulo}</div>
 <div style={{position:"absolute",bottom:250,left:160,right:160,textAlign:"center",fontSize:62,lineHeight:1.3,textShadow:"0 4px 20px #000"}}>{s?`«${s[2]}»`:""}</div>
 <div style={{position:"absolute",bottom:110,width:"100%",display:"flex",justifyContent:"center",alignItems:"center",gap:8,height:100}}>
  {ondas&&Array.from({length:60}).map((_,i)=><div key={i} style={{width:9,borderRadius:5,background:crema,height:6+90*(ondas[Math.max(0,f-59+i)]||0)}}/>)}</div>
</AbsoluteFill>};
