import {portrait} from './wife-face.mjs';
import * as T from 'three';
const V=(...v)=>new T.Vector3(...v),tau=2*Math.PI;
export function hair(g){
 portrait(g);
 const mats=new Map();
 function mat(c){
  if(!mats.has(c))mats.set(c,new T.MeshStandardMaterial({color:c,flatShading:true,roughness:.86,metalness:c===gold?.26:0}));
  return mats.get(c);
 }
 const ink=0x241f26,gold=0xe6b260,ivory=0xffedc7;
 function oval(x,y,z,a,b,c,color,n=10,rot=0){
  const o=new T.Mesh(new T.SphereGeometry(1,n,8),mat(color));o.position.set(x,y,z);o.scale.set(a,b,c);o.rotation.z=rot;g.add(o);
 }
 function wire(points,r){
  const path=new T.CatmullRomCurve3(points.map(p=>V(...p)));
  g.add(new T.Mesh(new T.TubeGeometry(path,12,r,5,false),mat(gold)));
 }
 oval(0,.139,-.036,.113,.109,.103,ink,16);
 oval(0,.254,-.042,.09,.106,.079,ink,16);
 oval(0,.202,.019,.086,.041,.06,0x2e262b,14);
 for(const s of [-1,1]){
  oval(s*.076,.14,-.014,.044,.089,.064,ink,12,s*.22);
  oval(s*.057,.213,-.027,.058,.039,.089,ink,12,s*.32);
  for(let j=0;j<6;j++){
   const a=tau*j/6;
   oval(s*.101+.016*Math.sin(a),.225+.016*Math.cos(a),.027,.009,.015,.007,ivory,7,-a);
  }
  oval(s*.101,.225,.035,.009,.009,.007,gold);
  for(let j=0;j<2;j++){
   const x=s*(.123+j*.009),y=.146+j*.021;
   wire([[s*.105,.225,.012],[x,.203,.008],[x,y,.009]],.0016);
   oval(x,y,.009,.004,.008,.004,gold,7);
  }
  wire([[s*.086,.077,.013],[s*.094,.043,.013]],.0015);
  oval(s*.094,.039,.013,.005,.008,.005,gold,7);
 }
 for(const back of [false,true]){
  const z=back?-.13:.057;
  for(let k=-2;k<=2;k++){
   const x=k*.017,h=.274-Math.abs(k)*.011;
   wire([[0,.225,z],[x-.011,h-.014,z],[x,h,z],[x+.011,h-.014,z],[0,.225,z]],.0023);
  }
  wire([[-.055,.234,z],[0,.223,z],[.055,.234,z]],.003);
  oval(0,.238,z+.003,.007,.011,.005,gold);
 }
}
export function dress(parent,paper){
 const orange=0xe3954f,teal=0x567672,gold=0xe8b766,red=0xb9513d,skin=0xefb38b;
 const mats=new Map();
 function fabric(c){
  if(!mats.has(c)){
   const m=paper.clone();m.vertexColors=false;if(c===skin)m.map=null;m.color.setHex(c);m.userData.pigment=c;mats.set(c,m);
  }
  return mats.get(c);
 }
 // Contiguous ring loft with colour zones on the same indexed surface.
 function loft(name,n,rows,pigment,closed=true){
  const geo=new T.BufferGeometry(),pos=new T.BufferAttribute(new Float32Array((n*rows+2)*3),3),uv=[],idx=[],materials=[];
  function add(c,...tri){
   const material=fabric(c);if(!materials.includes(material))materials.push(material);
   const mi=materials.indexOf(material),group=geo.groups.at(-1);
   if(group&&group.materialIndex===mi)group.count+=tri.length;
   else geo.addGroup(idx.length,tri.length,mi);
   idx.push(...tri);
  }
  for(let j=0;j<rows;j++)for(let k=0;k<n;k++){
   const a=j*n+k,b=j*n+(k+1)%n;
   uv.push(.154*Math.sin(k*tau/n),j*.36/rows+.096*Math.cos(k*tau/n));
   if(j)add(pigment(j-1,k),a-n,b-n,b,a-n,b,a);
  }
  uv.push(0,0,0,.35);
  for(let k=0;k<n;k++){
   const l=(k+1)%n,t=n*rows;
   add(pigment(0,k),t,l,k);add(pigment(rows-2,k),t+1,t-n+k,t-n+l);
  }
  geo.setAttribute('position',pos);geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(idx);
  const m=new T.Mesh(geo,materials);m.name=geo.name=name;m.frustumCulled=false;parent.add(m);
  return fn=>{
   for(let j=0;j<rows;j++){
    const center=V();
    for(let k=0;k<n;k++){
     const p=fn(j,k,k*tau/n);pos.setXYZ(j*n+k,p.x,p.y,p.z);center.add(p);
    }
    if(j===0||j===rows-1)pos.setXYZ(n*rows+(j?1:0),center.x/n,center.y/n,center.z/n);
   }
   pos.needsUpdate=true;geo.computeVertexNormals();
  };
 }
 const levels=[[-.025,.184,.16],[.04,.173,.142],[.142,.154,.126],[.156,.163,.132],[.17,.165,.135],[.184,.163,.132],[.197,.166,.137],[.242,.176,.15],[.29,.18,.151],[.318,.18,.15],[.324,.18,.15],[.40,.197,.132],[.435,.187,.113],[.469,.09,.074],[.48,.063,.061]];
 const bodice=loft('wife-bodice',32,levels.length,(j,k)=>{
  const front=Math.min(k+.5,31.5-k);
  if(j<2)return front<1||front>15?0xc55d42:red;
  if(j<6)return [teal,gold,teal,0xffcc82][j-2];
  if(j>=13)return skin;
  if(front<3+j*.046)return j>=10?skin:j===9?0xffebbd:j===8?0xeeac77:teal;
  if(front>12&&j>=12)return skin;
  return orange;
 });
 const knots=[-1,1].map((s,i)=>loft('wife-knot-'+i,8,6,()=>gold));
 const bindings=[-1,1].map((s,i)=>loft('wife-tie-'+i,6,10,()=>0xe4a957));
 return {paint(tint){for(const [c,m] of mats)m.color.setHex(c).multiply(c===skin?new T.Color(0xffffff):tint)},
 update(waist,rotation,height,clip){
  const transform=p=>{p.y*=height/.529;const t=T.MathUtils.smoothstep(p.y,0,.32);return p.lerp(p.clone().applyQuaternion(rotation),t).add(waist)};
  bodice((j,k,a)=>{const [y,x,z]=levels[j];return transform(V(Math.sin(a)*x,y,z*Math.cos(a)))});
  const ride=clip.segment===2,low=clip.segment>=3;
  for(let side=0;side<2;side++){
   const sign=side?-1:1;
   knots[side]((j,k,a)=>transform(V(sign*(.047+.008*j)+.016*Math.sin(a),.182-.007*j,.13+.016*Math.cos(a))));
   bindings[side]((j,k,a)=>{
    const t=j/9;
    const q=transform(V(sign*(.066+.02*t)+.015*Math.sin(a),.166-t*(low||ride?.126:.154),.145+.005*Math.cos(a)+.054*t));
    return q;
   });
  }
 }};
}
