import * as T from 'three';
const tau=2*Math.PI,V=(...p)=>new T.Vector3(...p);
const red=0xb43b2c,ink=0x211e28,skin=0xeab18a,cloth=0x91a695,trim=0x354845;
export const childHeight=.56;

function paper(group){
 const mats=new Map();
 function add(geometry,c){
  if(!mats.has(c))mats.set(c,new T.MeshStandardMaterial({color:c,flatShading:true,side:T.DoubleSide,roughness:.87}));
  const mesh=new T.Mesh(geometry,mats.get(c));group.add(mesh);return mesh;
 }
 function oval(x,y,z,w,h,d,c,tilt=0,n=12){
  const m=add(new T.SphereGeometry(1,n,9),c);
  m.position.set(x,y,z);m.scale.set(w,h,d);m.rotation.z=tilt;return m;
 }
 function line(points,r,c){
  add(new T.TubeGeometry(new T.CatmullRomCurve3(points.map(p=>V(...p))),Math.max(6,points.length*2),r,5),c);
 }
 function loft(rows,c,n=20){
  const pos=[],indices=[];
  rows.forEach(([y,w,d,z=0],j)=>{
   for(let i=0;i<n;i++){
    const a=tau*i/n,k=j*n+i,l=j*n+(i+1)%n;
    pos.push(w*Math.sin(a),y,z+d*Math.cos(a));
    if(j)indices.push(k-n,l-n,l,k-n,l,k);
   }
  });
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(indices);g.computeVertexNormals();
  add(g,c);
 }
 return {oval,line,loft,mats};
}

export function childHead(group){
 const {oval,line,loft}=paper(group);
 oval(0,-.01,0,.085,.12,.082,skin);
 loft([[-.031,0,0,.09],[-.018,.073,.079,.078],[.01,.119,.127,.049],
  [.061,.171,.166,.022],[.112,.188,.178,.012],[.19,.19,.18,.004],
  [.27,.174,.17],[.336,.115,.114],[.36,0,0]],skin);
 oval(0,.192,-.057,.205,.213,.183,ink,0,18);
 oval(0,.011,.178,.005,.004,.003,0xc58365);
 oval(0,.095,.186,.021,.017,.019,0xe6a67c);
 line([[-.038,.045,.181],[0,.039,.186],[.038,.045,.181]],.0048,0x9c5246);
 for(const s of [-1,1]){
  oval(s*.181,.085,.008,.031,.047,.023,skin);
  oval(s*.19,.083,.027,.014,.027,.008,0xca8268);
  const eye=oval(s*.076,.136,.174,.019,.021,.009,0x30202a);eye.rotation.y=s*.4;
  oval(s*.076-.005,.144,.183,.0052,.0052,.003,0xfff3d7);
  line([[s*.05,.147,.183],[s*.074,.157,.174],[s*.105,.15,.158]],.0043,0x432f31);
  line([[s*.046,.192,.18],[s*.08,.202,.166],[s*.112,.197,.148]],.0055,0x6b4840);
  oval(s*.092,.304,.072,.118,.082,.122,ink,s*.49,16);
  oval(s*.17,.216,.025,.035,.114,.091,ink,s*.21);
  for(let j=0;j<4;j++)line([[s*.007,.302+j*.016,.172-j*.009],[s*.078,.258+j*.018,.188-j*.004],[s*.16,.232+j*.014,.123],[s*.189,.204+j*.022,.052]],.009,j%2?0x292631:ink);
  oval(s*.179,.355,-.023,.086,.076,.084,red);
  oval(s*.215,.398,-.03,.092,.094,.094,ink,s*.24);
  for(let i=0;i<3;i++){
   const pts=[];
   for(let k=0;k<=16;k++){
    const a=k*tau/16;
    pts.push([s*(.175+.009*i+.08*Math.sin(a)),.338+i*.011-.038*Math.sin(a),-.027+.086*Math.cos(a)]);
   }
   line(pts,.006,i===1?0xf06940:red);
  }
  oval(s*.258,.314,.014,.016,.017,.018,red);
  line([[s*.256,.314,.014],[s*.268,.26,.004],[s*.263,.219,-.013]],.005,red);
 }
 group.matrixAutoUpdate=false;
}

export function childCoat(robe){
 const body=new T.Group();robe.add(body);
 const {loft,line,oval,mats}=paper(body);
 loft([[-.03,.195,.161],[.085,.203,.151],[.235,.226,.149],[.385,.254,.138],[.462,.181,.125],[.486,.103,.098]],cloth);
 loft([[.439,.213,.136],[.456,.189,.136],[.492,.105,.11]],trim);
 loft([[.473,.15,.128],[.489,.116,.118],[.493,.095,.096]],red);
 loft([[-.018,.211,.192],[.055,.213,.167],[.081,.212,.159]],0x596168);
 loft([[.048,.216,.171],[.056,.215,.17]],0x8a9590);
 for(const s of [-1,1]){
  line([[s*.1,.467,.097],[s*.075,.376,.144],[0,.269,.163]],.0055,red);
  const tie=oval(s*.05,-.049,.207,.021,.122,.011,0x566064,s*.17,8);
  tie.rotation.x=-.24;
 }
 oval(0,.056,.18,.043,.032,.022,trim);
 oval(0,.274,.168,.013,.014,.012,red);
 oval(0,.239,.174,.049,.035,.015,0xb6b8a9);
 oval(0,.24,.187,.027,.02,.005,0xeff1dc);
 for(const s of [-1,0,1])oval(.026*s,.204,.174,.006,.013,.006,0xc7cbbd);
 return {
  paint(tint){mats.get(cloth).color.setHex(cloth).multiply(tint)},
  update(waist,rot,h){
   body.position.copy(waist);body.quaternion.copy(rot);body.scale.y=h/.529;
  }
 };
}
