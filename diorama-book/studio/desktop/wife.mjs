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
 // One open, double-sided layer. Adjacent strips share identical edge samples.
 const width=12;
 function silk(name,rows){
  const geo=new T.PlaneGeometry(1,1,width,rows),pos=geo.attributes.position;
  const mat=fabric(0xaab58a).clone();
  Object.assign(mat,{side:T.DoubleSide,transparent:true,opacity:.81,depthWrite:false,vertexColors:true,flatShading:false});
  const colors=[];
  for(let j=0;j<=rows;j++)for(let k=0;k<=width;k++){
   const edge=k===0||k===width;
   colors.push(...(edge?[1.45,1.02,.79]:[1,1,1]));
  }
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  const mesh=new T.Mesh(geo,mat);mesh.name=geo.name=name;mesh.frustumCulled=false;parent.add(mesh);
  return fn=>{
   mat.color.copy(fabric(0xaab58a).color);
   for(let j=0;j<=rows;j++)for(let k=0;k<=width;k++){
    const p=fn(j,k,k/width*2-1);
    pos.setXYZ(j*(width+1)+k,p.x,p.y,p.z);
   }
   pos.needsUpdate=true;geo.computeVertexNormals();
  };
 }
 const scarves=[0,1].map(i=>silk('wife-silk-'+i,32));
 const back=silk('wife-back-silk',40);
 const knots=[-1,1].map((s,i)=>loft('wife-knot-'+i,8,6,()=>gold));
 const bindings=[-1,1].map((s,i)=>loft('wife-tie-'+i,6,10,()=>0xe4a957));
 return {paint(tint){for(const [c,m] of mats)m.color.setHex(c).multiply(c===skin?new T.Color(0xffffff):tint)},
 update(waist,rotation,axis,height,sleeves,around,clip,panels,frame){
  const transform=p=>{p.y*=height/.529;const t=T.MathUtils.smoothstep(p.y,0,.32);return p.lerp(p.clone().applyQuaternion(rotation),t).add(waist)};
  bodice((j,k,a)=>{const [y,x,z]=levels[j];return transform(V(Math.sin(a)*x,y,z*Math.cos(a)))});
  const guards=[],ends=[],ride=clip.segment===2,low=clip.segment>=3;
  for(let side=0;side<2;side++){
   const sign=side?-1:1,nodes=sleeves[side].nodes;
   const elbow=V();
   for(let k=0;k<around;k++)elbow.add(nodes[6*around+k]);
   elbow.divideScalar(around);
   const walking=clip.segment===0;
   // Tangent planes of the moving sleeve bound its outer surface.
   const planes=[];
   for(const y of [-3,-1.5,-.8,-.4,0,.4,.8,1.5,3])for(const z of [-4,-2,-1,-.5,0,.5,1,2,4]){
    let d=-Infinity;
    for(const p of nodes)d=Math.max(d,sign*p.x+y*p.y+z*p.z);
    planes.push({y,z,d});
   }
   const guard=(q,u)=>{
    let outer=Infinity;
    for(const p of planes)outer=Math.min(outer,p.d-p.y*q.y-p.z*q.z);
    q.x=sign*Math.max(sign*q.x,outer+.029+.016*u);
    return q;
   };
   guards.push(guard);
   const edge=[],length=Math.max(.14,Math.min(ride?.69:.86,elbow.y-(ride?.94:.105)));
   ends.push(edge);
   // Sample earlier elbow positions relative to the pelvis, also when scrubbing.
   const track=lag=>{
    const base=Math.max(0,frame-lag)*clip.stride;
    const start=clip.tags.indexOf(9)+side*1968+22*48;
    let z=0;
    for(let k=0;k<48;k+=6)z+=clip.pos[base+3*(start+k)+2];
    return (z/8-clip.pos[base+3*clip.tags.indexOf(11)+2])*.0001;
   };
   const now=walking?track(0):0;
   const lag=Array.from({length:25},(_,i)=>walking?track(Math.round(i*.4))-now:0);
   scarves[side]((j,k,u)=>{
    const t=Math.max(0,(j-8)/24),a=Math.min(1,j/8)*Math.PI/2;
    const fold=Math.sin(7*u+3*t+.7*lag[24])*.011;
    const q=elbow.clone();
    q.y+=.103*Math.cos(a)+.017-.015*u*u-t*length+.036*u*t+.021*t*Math.sin(4*u);
    q.x+=sign*((walking?.128:.048)+u*(.048+.035*t)+.024*Math.cos(a));
    q.z+=-.036+(walking?.115:.168)*Math.sin(a)+fold+.036*t;
    q.z+=walking?.92*lag[Math.max(0,j-8)]*t+.035*Math.sin(5*t+frame*.19+side*3.14)*t:.072*Math.sin(t*Math.PI);
    q.x+=sign*(.016*Math.sin(5*t+u)+t*(walking?.032*Math.sin(frame*.19-4*t+side*3.14):-.048));
    // Slide over the sleeve and skirt instead of crossing the cloth.
    let bound=0;
    for(const panel of panels)for(const p of panel.nodes){
     const r2=.102**2-(p.y-q.y)**2-(p.z-q.z)**2;
     if(r2>0)bound=Math.max(bound,sign*p.x+Math.sqrt(r2)-.045);
    }
    q.x=sign*Math.max(sign*q.x,bound+.015*u+.009);
    guard(q,u);
    if(j>8){
     const pad=Math.exp(-((t-.26)**2)/.017);
     q.x+=sign*pad*(walking?.055:low?.022:0);
    }
    if(!j)edge[k]=q;
    return q;
   });
   knots[side]((j,k,a)=>transform(V(sign*(.047+.008*j)+.016*Math.sin(a),.182-.007*j,.13+.016*Math.cos(a))));
   bindings[side]((j,k,a)=>{
    const t=j/9;
    const q=transform(V(sign*(.066+.02*t)+.015*Math.sin(a),.166-t*(low||ride?.126:.154),.145+.005*Math.cos(a)+.054*t));
    return q;
   });
  }
  const rear=waist.z-(ride?.48:low?.34:.37);
  back((j,k,u)=>{
   const t=j/40,s=Math.sin(Math.PI*t);
   const left=ends[0][k],right=ends[1][k],q=left.clone().lerp(right,t);
   const bottom=Math.max(waist.y+(ride?.135:low?.035:-.135),Math.max(left.y,right.y)-(ride?.135:.265));
   q.x=waist.x+((t<.5?left:right).x-waist.x)*Math.abs(Math.cos(Math.PI*t));
   q.z=T.MathUtils.lerp(q.z,rear+.014*Math.sin(7*u+2*t),s);
   q.y+=s*(bottom-q.y-.062*u);
   return guards[t<.5?0:1](q,u);
  });
 }};
}
