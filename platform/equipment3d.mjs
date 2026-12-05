// Procedural 3D geometry, projected locally into SVG; no dependencies or network.
// Educational shapes only: not manufacturer CAD, not a medical digital twin.
const NS="http://www.w3.org/2000/svg";
const node=(tag,attrs={})=>{const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));return e};
const shade=(hex,f)=>"#"+[1,3,5].map(i=>Math.round(Math.max(0,Math.min(255,parseInt(hex.slice(i,i+2),16)*f))).toString(16).padStart(2,"0")).join("");
function box(faces,x,y,z,w,h,d,c){
 const p=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(([a,b,e])=>[x+a*w/2,y+b*h/2,z+e*d/2]);
 for(const [ids,light] of [[[0,1,2,3],.72],[[4,5,6,7],1],[[0,4,7,3],.83],[[1,5,6,2],.91],[[3,2,6,7],1.13],[[0,1,5,4],.58]])faces.push({p:ids.map(i=>p[i]),c:shade(c,light)});
}
function ring(faces,y,z,r,inner,depth,c){
 const pt=(a,radius,zz)=>[Math.cos(a)*radius,y+Math.sin(a)*radius,zz];
 for(let i=0;i<36;i++){
  const a=i*Math.PI/18,b=(i+1)*Math.PI/18,z0=z-depth/2,z1=z+depth/2;
  for(const [r0,r1,zz,zz2,light] of [[r,inner,z0,z0,.8],[r,inner,z1,z1,1.08],[r,r,z0,z1,.89],[inner,inner,z0,z1,.66]]){
   const f=.94+.09*Math.sin(a);
   faces.push({p:[pt(a,r0,zz),pt(b,r0,zz),pt(b,r1,zz2),pt(a,r1,zz2)],c:shade(c,light*f)});
  }
 }
}
function geometry(family){
 const f=[],white="#c5d5da",steel="#819ca9",dark="#25465a",teal="#4d9d9c",glass="#83b6c3";
 const b=(...args)=>box(f,...args);
 const screen=(x,y,z,w,h)=>{b(x,y,z,w,h,.12,dark);b(x,y,z+.065,w*.84,h*.72,.025,"#285b70");for(let i=0;i<3;i++)b(x-w*.25+i*w*.25,y-h*.09,z+.083,w*.12,h*(.12+i*.11),.014,"#80cfc0")};
 if(["IRM","Scanner"].includes(family)){
  b(0,.12,-.2,3.8,.24,2.4,steel);ring(f,1.78,-.2,1.7,.87,1.35,white);ring(f,1.78,.53,1.47,.9,.16,teal);
  b(0,.56,1.35,.8,.42,2.9,steel);b(0,.83,1.4,1.05,.15,3.15,white);b(0,.94,1.62,.76,.10,2.55,glass);
  screen(1.34,1.58,.62,.34,.5);
 }else if(family==="Incubateur"){
  b(0,.17,0,2.1,.24,1.2,steel);b(0,.64,0,1.65,.85,.85,white);
  b(0,1.18,0,2.15,.22,1.25,white);b(0,1.69,0,2.02,.76,1.16,glass);
  b(0,2.1,0,2.12,.1,1.23,white);screen(.78,1.31,.67,.5,.32);
 }else if(family==="Pompe à perfusion"){
  b(0,.14,0,1.4,.15,1.4,steel);b(0,1.4,0,.13,2.6,.13,steel);
  b(0,1.56,.23,.95,.8,.62,white);screen(0,1.73,.55,.72,.36);
  b(0,2.62,0,1.1,.10,.10,steel);b(.4,2.32,0,.28,.46,.18,glass);
 }else if(family==="Moniteur multiparamétrique"){
  b(0,.12,0,1.55,.18,1.15,steel);b(0,1.05,0,.18,1.85,.18,steel);
  b(0,2.02,0,1.75,1.17,.5,white);screen(0,2.05,.28,1.57,.96);
 }else{
  b(0,.18,0,1.7,.25,1.35,steel);b(0,.83,0,1.3,1.08,1.05,white);
  b(0,1.53,0,1.45,.31,1.1,teal);b(0,1.91,-.15,.25,.46,.25,steel);
  b(0,2.35,-.12,1.42,.78,.28,white);screen(0,2.35,.045,1.25,.62);
  for(let i=0;i<3;i++)b(-.35+i*.35,.88,.54,.12,.12,.03,dark);
  if(family==="Échographe")b(.71,1.33,.2,.18,.38,.21,glass);
 }
 return f;
}
export function equipmentScene(device,angle=28){
 const svg=node("svg",{viewBox:"0 0 640 340",role:"img","aria-label":"Vue 3D schématique de "+device.family,class:"equipment-scene"});
 const yaw=angle*Math.PI/180,elev=22*Math.PI/180,scale=67;
 const project=([x,y,z])=>{const X=x*Math.cos(yaw)-z*Math.sin(yaw),Z=x*Math.sin(yaw)+z*Math.cos(yaw);return [320+X*scale,253-y*Math.cos(elev)*scale+Z*Math.sin(elev)*scale,Z*Math.cos(elev)+y*Math.sin(elev)]};
 const ground=node("g",{opacity:.3});
 for(let i=-5;i<=5;i++){for(const axis of [0,1]){const a=project(axis?[i,0,-5]:[-5,0,i]),b=project(axis?[i,0,5]:[5,0,i]);ground.append(node("line",{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:"#6491a3","stroke-width":.6}))}}
 svg.append(ground,node("ellipse",{cx:320,cy:260,rx:123,ry:27,fill:"#061725",opacity:.28}));
 const faces=geometry(device.family).map(f=>({...f,q:f.p.map(project)})).sort((a,b)=>a.q.reduce((v,p)=>v+p[2],0)/a.q.length-b.q.reduce((v,p)=>v+p[2],0)/b.q.length);
 for(const f of faces)svg.append(node("polygon",{points:f.q.map(p=>p.slice(0,2).map(x=>x.toFixed(2)).join(",")).join(" "),fill:f.c,stroke:"#244254","stroke-width":.45,"stroke-linejoin":"round"}));
 return svg;
}
