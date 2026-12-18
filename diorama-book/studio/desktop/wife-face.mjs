import * as T from 'three';
// Chin-space folded paper portrait. Features are laid on the same cheek sections.
export function portrait(group){
 const rings=[
  [.009,.011,.047,.026],[.014,.026,.043,.037],[.026,.044,.034,.052],
  [.045,.062,.026,.064],[.065,.076,.019,.074],[.084,.084,.014,.081],
  [.104,.086,.012,.082],[.125,.085,.012,.084],[.147,.082,.011,.084],
  [.165,.075,.006,.08],[.185,.055,0,.064],[.193,.027,0,.035]];
 const sides=32,pi=Math.PI,skin=0xffcfa9;
 const tone=new T.Color(skin),rose=new T.Color(0xf29283),hair=0x29232c;
 const materials=new Map();
 function material(hex){
  if(!materials.has(hex))materials.set(hex,new T.MeshStandardMaterial({color:hex,roughness:.94,side:T.DoubleSide,flatShading:true}));
  return materials.get(hex);
 }
 function ball(x,y,z,w,h,d,c,angle=0){
  const m=new T.Mesh(new T.SphereGeometry(1,12,8),material(c));m.scale.set(w,h,d);m.position.set(x,y,z);m.rotation.z=angle;group.add(m);
 }
 function mesh(p,f,m,colors){
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p,3));geo.setIndex(f);
  if(colors)geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  geo.computeVertexNormals();group.add(new T.Mesh(geo,m));
 }
 const pos=[],colors=[],faces=[];
 for(let j=0;j<rings.length;j++){
  const [y,w,c,d]=rings[j];
  for(let k=0;k<sides;k++){
   const a=k*2*pi/sides,x=w*Math.sin(a),z=c+d*Math.cos(a);
   const blush=.57*Math.exp(-(((Math.abs(x)-.048)/.024)**2+((y-.075)/.018)**2))*Math.max(0,Math.cos(a));
   colors.push(...tone.clone().lerp(rose,blush).toArray());pos.push(x,y,z);
   const l=j*sides+k,r=j*sides+(k+1)%sides;
   if(j)faces.push(l-sides,r-sides,r,l-sides,r,l);
   if(k>0&&k<sides-1){const last=(rings.length-1)*sides;faces.push(0,k+1,k,last,last+k,last+k+1)}
  }
 }
 mesh(pos,faces,new T.MeshStandardMaterial({vertexColors:true,flatShading:true,roughness:.92,side:T.DoubleSide}),colors);
 function depth(x,y){
  let j=1;while(j<rings.length-1&&rings[j][0]<y)j++;
  const l=rings[j-1],r=rings[j],t=(y-l[0])/(r[0]-l[0]);
  const [,w,c,d]=l.map((v,k)=>v+(r[k]-v)*t);
  return c+d*Math.sqrt(Math.max(0,1-(x/w)**2));
 }
 // Tapered ink ribbons. Each column contains the two y coordinates of the brush stroke.
 function ink(cols,color,offset=.001,side=1){
  const p=[],f=[];
  cols.forEach(([x,lo,hi],j)=>{
   for(const y of [lo,hi])p.push(x*side,y,depth(x,y)+offset);
   const i=2*j;if(i)f.push(i-2,i-1,i,i,i-1,i+1);
  });mesh(p,f,material(color));
 }
 for(const s of [-1,1]){
  ball(s*.082,.079,.012,.012,.021,.01,0xe9ab8a,s*-.12);
  ball(s*.079,.135,.026,.014,.055,.035,hair,s*.22);
  ball(s*.04,.176,.059,.057,.026,.036,hair,s*-.26);
  ink([[.011,.114,.115],[.019,.116,.12],[.035,.119,.124],[.046,.12,.1245],[.058,.118,.121],[.068,.114,.1146]],0x493035,.0015,s);
  ink([[.013,.093,.0935],[.022,.090,.098],[.034,.089,.101],[.045,.091,.10],[.055,.096,.097]],0xffead5,.001,s);
  ball(.034*s,.095,depth(.034,.095)+.001,.0068,.007,.0029,0x332027);
  ball(.034*s-.002,.097,depth(.034,.095)+.004,.0015,.0014,.001,0xfff6de);
  ink([[.012,.092,.0927],[.02,.096,.098],[.03,.099,.102],[.039,.099,.103],[.048,.097,.101],[.056,.096,.099],[.062,.10,.1004]],0x302029,.003,s);
  ink([[.028,.088,.0885],[.04,.089,.09],[.052,.094,.095]],0x9b5247,.0017,s);
  ink([[.001,.135,.136],[.006,.136,.142],[.01,.142,.1425]],0xc6533e,.0015,s);
  ball(.006*s,.064,.099,.0026,.0011,.0015,0xbc765d);
 }
 ink([[0,.137,.1372],[.0028,.141,.147],[0,.152,.1525]],0xbe483d);
 const nose=[0,.106,.094,-.008,.066,.094,0,.069,.108,.008,.066,.094,0,.062,.098];
 mesh(nose,[0,1,2,0,2,3,1,4,2,2,4,3],material(0xf7bf9b));
 for(const s of [-1,1]){
  ink([[0,.043,.047],[.006,.043,.049],[.012,.043,.046],[.02,.046,.0465]],0xb44947,.0023,s);
  ink([[0,.037,.043],[.006,.038,.043],[.013,.04,.043],[.02,.046,.0465]],0xe07971,.002,s);
  ink([[0,.042,.0435],[.009,.042,.0435],[.02,.046,.0463]],0x912f36,.003,s);
 }
 const neck=new T.Mesh(new T.LatheGeometry([[-.086,.059],[-.061,.05],[-.043,.041],[.002,.038],[.035,.042],[.06,.046]].map(([y,r])=>new T.Vector2(r,y)),18),material(0xebb08b));
 neck.position.z=.006;group.add(neck);
}
