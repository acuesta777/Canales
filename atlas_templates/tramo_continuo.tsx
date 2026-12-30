import {AbsoluteFill,Img,staticFile,useCurrentFrame,interpolate,spring,Easing,Composition,registerRoot} from "remotion";
const D:any=__DATOS__; const V:any=D.v, T:any=D.tema, MODO:string=V.camara;
const LADO=V.ficha==="lado", ABAJO=V.ficha==="abajo";
const FPS=30, DUR=Math.round(D.dur*FPS);
const cl={extrapolateLeft:"clamp" as const,extrapolateRight:"clamp" as const};
const P=D.paradas, fin=(i:number)=>i+1<P.length?P[i+1].t:D.dur;
const ctrl=(a:number[],b:number[])=>[(a[0]+b[0])/2-(b[1]-a[1])*0.16,(a[1]+b[1])/2-Math.abs(b[0]-a[0])*0.16];
const bez=(a:number[],c:number[],b:number[],u:number)=>[0,1].map(k=>(1-u)*(1-u)*a[k]+2*(1-u)*u*c[k]+u*u*b[k]);
const largo=(i:number)=>Math.max(0.4,P[i].m-P[i].t);
const avance=(i:number,t:number)=>interpolate(t,[P[i].t,P[i].t+largo(i)],[0,1],{...cl,easing:Easing.inOut(Easing.cubic)});
const lejos=(a:number[],b:number[])=>Math.min(0.95,1150/Math.max(Math.abs(b[0]-a[0]),1),620/Math.max(Math.abs(b[1]-a[1]),1));
// cámara: [x, y, zoom, giro, inclinación]; cada modo llega, respira y viaja distinto
const DY=ABAJO?170:V.ficha==="arriba"?-190:-60, DX=LADO?230:0;
const cam=(t:number):number[]=>{let i=0;while(i+1<P.length&&t>=P[i+1].t)i++;
 const q=P[i].p, a=i?P[i-1].p:q, u=avance(i,t), pausa=Math.max(0,t-P[i].t-largo(i)), lado=i%2?1:-1;
 const m=[(a[0]+q[0])/2,(a[1]+q[1])/2], dos=(k:number)=>u<0.5?a[k]+(m[k]-a[k])*u*2:m[k]+(q[k]-m[k])*(u-0.5)*2;
 const v=Math.sin(Math.PI*u), l=lejos(a,q), e=interpolate(t,[0,3],[0,1],{...cl,easing:Easing.out(Easing.cubic)});
 let c:number[];
 if(i===0){ const ini:any={viaje:[0.4+0.75*e,0,0],seguimiento:[1.6-0.6*e,-8*(1-e)-1.5,40-16*e],cenital_giro:[0.6+0.55*e,-35*(1-e),0],latigazo:[2.3-1.2*e,0,0],vuelo:[0.25+0.85*e,0,45*(1-e)+8]}[MODO];
  c=[q[0],q[1],ini[0]+pausa*0.02,ini[1],ini[2]]; }
 else if(MODO==="viaje") c=[dos(0),dos(1),interpolate(u,[0,0.5,1],[1.15,Math.min(l,1.15),1.15])+pausa*0.022,0,0];
 else if(MODO==="seguimiento"){const p=bez(a,ctrl(a,q),q,u); c=[p[0]+lado*-150*(1-v),p[1],0.98-(0.98-Math.min(0.98,Math.max(0.55,l)))*v+pausa*0.03,lado*(9*v+1.5+pausa*0.5),24+12*v];}
 else if(MODO==="cenital_giro") c=[dos(0),dos(1),1.15-(1.15-Math.min(l,1.15))*v+pausa*0.015,(i%2?0:-6)+(i%2?-6:6)*u+pausa*1.1,0];
 else if(MODO==="latigazo"){const w=interpolate(u,[0.25,0.75],[0,1],{...cl,easing:Easing.inOut(Easing.exp)}); c=[a[0]+(q[0]-a[0])*w,a[1]+(q[1]-a[1])*w,1.1-0.25*Math.sin(Math.PI*w)+pausa*0.045,lado*(7*Math.sin(Math.PI*w)+2),0];}
 else c=[dos(0),dos(1),interpolate(u,[0,0.5,1],[1.1,Math.min(l,1.1)*0.7,1.1])+pausa*0.025,0,8+40*v];
 return [c[0]+DX/c[2],c[1]+DY/c[2],c[2],c[3],c[4]];};
const Comp=()=>{const f=useCurrentFrame(), t=f/FPS; const [x,y,z,giro,incl]=cam(t); const g=Math.max(1,0.75/z);
 return <AbsoluteFill style={{background:T.base,overflow:"hidden",fontFamily:T.letra}}>
  <AbsoluteFill style={{transform:`perspective(2200px) rotateX(${incl}deg) rotate(${giro}deg) scale(${1+incl/55+Math.abs(giro)/40})`}}>
   <Img src={staticFile("fondo.jpg")} style={{position:"absolute",width:2400,height:1350,left:-240-(x%400)*0.25,top:-135-(y%300)*0.25,objectFit:"cover"}}/>
   <div style={{position:"absolute",left:0,top:0,transformOrigin:"0 0",transform:`translate(960px,540px) scale(${z}) translate(${-x}px,${-y}px)`}}>
    <svg width={1} height={1} style={{overflow:"visible"}}>
     {D.paises.map((c:any,i:number)=><path key={i} d={c.d} fill={`rgba(${T.tierra},${c.m?0.34:0.13})`} stroke={T.borde} strokeOpacity={0.8} strokeWidth={3.5*g}/>)}
     {P.slice(1).map((p:any,k:number)=>{const a=P[k].p,c=ctrl(a,p.p),u=avance(k+1,t); if(u<=0)return null;
       const pts=Array.from({length:61},(_,n)=>bez(a,c,p.p,u*n/60)), h=pts[60];
       return <g key={k}><path d={"M"+pts.map(v=>v.join(" ")).join("L")} fill="none" stroke={T.ruta} strokeWidth={(V.ruta==="doble"?26:V.ruta==="linea"?11:13)*g} strokeLinecap="round" strokeDasharray={V.ruta==="puntos"?`${2*g} ${30*g}`:V.ruta==="rayas"?`${34*g} ${30*g}`:undefined}/>
        {V.ruta==="doble"&&<path d={"M"+pts.map(v=>v.join(" ")).join("L")} fill="none" stroke={T.base} strokeWidth={10*g} strokeLinecap="round"/>}
        {u<1&&<circle cx={h[0]} cy={h[1]} r={20*g} fill={T.ruta} stroke={T.halo} strokeWidth={6*g}/>}</g>})}
     {P.map((p:any,i:number)=>{const e=spring({frame:f-Math.round(p.m*FPS),fps:FPS,config:{damping:11}}); return <g key={i} transform={`translate(${p.p[0]} ${p.p[1]}) scale(${e*g})`}>
       <circle r={19} fill={T.ruta} stroke={T.halo} strokeWidth={6}/><text y={70} textAnchor="middle" fontSize={50} fontWeight={700} fill={T.texto} stroke={T.halo} strokeWidth={10} paintOrder="stroke">{p.nombre}</text></g>})}
    </svg>
    {P.map((p:any,i:number)=>{const ini=p.m+(i?0:0.3); if(t<ini)return null;
      const e=spring({frame:f-Math.round(ini*FPS),fps:FPS,config:{damping:13}}), o=interpolate(t,[fin(i),fin(i)+0.6],[1,0],cl); if(i<P.length-1&&o<=0)return null;
      const anim=V.entrada==="rebote"?{transform:`scale(${e*g})`}:V.entrada==="caida"?{transform:`translateY(${(1-e)*-260}px) scale(${g})`}:{transform:`scale(${g})`,clipPath:`inset(-40px ${(1-Math.min(1,e))*100}% -40px -40px)`};
      return <div key={i} style={{position:"absolute",left:p.p[0]+(LADO?70:-330),top:p.p[1]+(ABAJO?125:LADO?-260:-540),width:660,textAlign:"center",transformOrigin:ABAJO?"50% 0%":LADO?"0% 50%":"50% 100%",...anim,opacity:i<P.length-1?o:1}}>
       <div style={{fontSize:p.grande.length>7?82:118,fontWeight:700,color:T.ruta,lineHeight:1,textShadow:`0 0 18px ${T.halo},0 0 8px ${T.halo}`}}>{p.grande}</div>
       <div style={{fontSize:40,fontStyle:"italic",color:T.texto,textShadow:`0 0 12px ${T.halo}`}}>{p.chico}</div>
       {p.foto?<Img src={staticFile(p.foto)} style={{width:420,height:300,objectFit:"cover",objectPosition:"50% 20%",border:`14px solid ${T.halo}`,marginTop:10}}/>
        :<Img src={staticFile(p.dibujo)} style={{maxWidth:540,maxHeight:290,marginTop:10}}/>}</div>})}
   </div>
  </AbsoluteFill>
  <AbsoluteFill style={{boxShadow:"inset 0 0 250px 50px rgba(0,0,0,.5)"}}/>
  <div style={{position:"absolute",right:36,bottom:24,fontSize:30,display:"none"}}/>
 </AbsoluteFill>};
registerRoot(()=><Composition id="C" component={Comp} durationInFrames={DUR} fps={FPS} width={1920} height={1080}/>);
