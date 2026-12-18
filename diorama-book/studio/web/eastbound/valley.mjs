import {paperPine} from '../paper-pine.mjs'
// Build in millimetres, bake the valley as named GLB meshes in metres.
import * as T from 'three'
import {writeFileSync} from 'node:fs'
const V=(...v)=>new T.Vector3(...v),pi=Math.PI,up=V(0,1,0)
let seed=622,group
const rand=()=> (seed=seed*16807%2147483647)/2147483647,J=()=>2*rand()-1
const groups=new Map(),cube=new T.BoxGeometry().toNonIndexed(),twig=new T.CylinderGeometry(.74,1,1,7).toNonIndexed(),leaf=new T.IcosahedronGeometry(1),boulder=new T.DodecahedronGeometry(1,0)
const stone=0x828884,slate=0x34494b,timber=0x673825,brass=0xc49154
const obj=new T.Object3D(),p=V(),n=V(),col=new T.Color(),normal=new T.Matrix3()
function add(g,color,x,y,z,w,h,d,rot=[0,0,0]){
 if(!groups.has(group))groups.set(group,[])
 const a=groups.get(group)
 obj.position.set(x,y,z);obj.scale.set(w,h,d)
 if(rot.isQuaternion)obj.quaternion.copy(rot);else obj.rotation.set(...rot)
 obj.updateMatrix();normal.getNormalMatrix(obj.matrix)
 col.set(color).multiplyScalar(.88+.19*rand())
 for(let i=0;i<g.attributes.position.count;i++){
  p.fromBufferAttribute(g.attributes.position,i).applyMatrix4(obj.matrix)
  n.fromBufferAttribute(g.attributes.normal,i).applyNormalMatrix(normal)
  a.push(p.x/1000,p.y/1000,p.z/1000,n.x,n.y,n.z,col.r,col.g,col.b)
 }
}
const box=(...args)=>add(cube,...args)
function line(a,b,r,c){
 const dir=b.clone().sub(a)
 add(twig,c,...a.clone().lerp(b,.5),r,dir.length()+.45,r,new T.Quaternion().setFromUnitVectors(up,dir.normalize()))
}
function rock(x,y,z,w,h,d,c=stone){
 add(boulder,c,x,y,z,w,h,d,[J()*.22,J(),J()*.22])
}
function tuft(x,y,z,r,flower=false){
 for(let i=0;i<9;i++){
  const a=rand()*6.28,dy=rand(),l=r*Math.sqrt(1-dy*dy),u=x+Math.sin(a)*l,v=y+r*.67*dy,w=z+Math.cos(a)*l
  add(leaf,[0x385242,0x5a713f,0x687954,0x254740][i%4],u,v,w,r*.58,r*.4,r*.55,[J(),a,J()])
  if(flower&&i%2)for(let k=0;k<4;k++)add(leaf,k?0xffebd4:0xe79278,u+J()*3,v+r*.35+rand()*2,w+J()*3,1.44,1.2,1.45)
 }
}
function pine(x,y,z,h,s){
 if(!groups.has(group))groups.set(group,[])
 paperPine(groups.get(group),rand,x,y,z,h,s,h>120)
}
function lantern(x,y,z,s){
 const base=group
 const block=(c,b,w,h)=>box(c,x,y+b*s,z,w*s,h*s,w*s)
 for(const [v,w,h,c] of [[2,22,4,stone],[6,15,4,slate],[16,8,18,stone],[25,20,3,slate],[28,16,3,brass],[45,24,2,slate],[48,19,4,slate],[51,13,3,stone],[54,7,4,slate]])block(c,v,w,h)
 group='庭灯·绢芯';block(0xffdfa1,37,12,15);group=base
 for(let a of [-1,1])for(let b of [-1,1])box(timber,x+a*6*s,y+37*s,z+b*6*s,s*1.4,16*s,s*1.4)
 rock(x,y+57*s,z,2*s,3*s,2*s,brass)
}
// A cold autumn valley. Distances below are millimetres.
const ink=0x384652,rockColors=[0x546953,0x3b5045,0x869171,0x576653]
function rush(x,y,z,h){
 for(let k=0;k<11;k++){
  const a=rand()*6.28,L=h*(.48+rand()*.65),dx=Math.cos(a)*L*.55+L*.28,dz=Math.sin(a)*L*.43
  let p=V(x+J()*3,y,z+J()*3)
  for(let i=1;i<=4;i++){
   const u=i/4,q=V(x+dx*u*u,y+L*(u-.26*u*u),z+dz*u*u)
   line(p,q,(1-u*.75)*.56,[0x718346,0x697e49,0xa7ae61][k%3]);p=q
  }
  if(k%3===0)add(leaf,k%2?0xe1cba1:0xf6e8cc,...p,1,L*.16,.9,[0,0,-.52-dx/L*.54])
 }
}
group='高堂·石砌与檐灯'
for(const x of [-211,-53]){
 for(const y of [84,89,165,171])box(y===89?brass:ink,x,y,-3,17,3,17)
 for(let k=0;k<3;k++)box(timber,x,162+k*4,-3,17+k*8,3,17+k*4)
}
for(const x of [-186,-122]){
 box(timber,x,162,9,1,25,1)
 for(const y of [133,153])box(ink,x,y,9,15,3,15)
 for(const i of [-1,1])for(const j of [-1,1])box(timber,x+6*i,143,9+j*6,.9,18,.9)
 group='檐灯·绢芯';box(0xffdda0,x,143,9,11.5,18,11.5);group='高堂·石砌与檐灯'
}
for(let x=-198;x<=-72;x+=9)box(timber,x,169,11,4,4,2,[0,0,pi/4])
for(let i=0;i<6;i++)for(let j=0;j<9;j++){
 const x=-202+j*17.5+(i%2)*3
 if(x< -56)box([0x757e8c,0x697583,0x727b87][(j+i)%3],x,39+i*7.25,56,17.3,7,4)
}
box(0x92989a,-132,81,57,166,3,9)
for(let i=0;i<3;i++)box(ink,-132,76+i*1.3,60,165,1,1.7)
group='西岭·苍松'
// Resume the original random sequence after each replaced tree.
seed=1507217892
pine(-286,9,-99,179,1)
pine(-204,8,-191,122,-1)
for(let i=0;i<50;i++){
 const x=-253+J()*27,z=-174+rand()*280
 if(z<12)rock(x,4,z,21,23+rand()*35,23,rockColors[i%4])
}
seed=68274316 // Preserve the original right bank after changing the west crags.
lantern(-206,35.4,69,.96)
group='汀岸·芦花'
for(let j=0;j<27;j++){
 const x=143+rand()*87,z=65+rand()*69
 rush(x,35,z,15+rand()*27)
}
for(let i=0;i<22;i++){
 const x=235+rand()*55,z=36+rand()*122
 rock(x,5,z,16,13+rand()*18,16,rockColors[i%4])
 if(i%2===0)rush(x,21,z,25)
}
for(let j=0;j<17;j++)rush(122+rand()*105,35,-74+rand()*26,16+rand()*17)
group='驿亭·岸石'
for(let i=0;i<22;i++)rock(291+J()*39,1,-115+J()*51,23,15,21,rockColors[i%4])
box(stone,290,13,-96,84,9,70)
box(ink,290,18,-96,86,3,72)
lantern(315,18,-78,.59)
seed=1963632777
pine(313,9,-183,137,-1)
group='寒汀·石拱桥'
for(let j=0;j<23;j++){
 const a=(j+.5)*pi/23,u=Math.cos(a),v=Math.sin(a)
 box(rockColors[j%4],288,7+v*39,1+u*61,36,9,8.8,[-Math.atan2(39*u,-61*v),0,0])
 for(const side of [-1,1]){
  const x=288+side*17
  if(j%2===1){
   box(stone,x,15+v*39,1+u*61,3,16,3)
   rock(x,24+v*39,1+u*61,2.6,2.6,2.6,stone)
  }
  if(j<22)line(V(x,22+v*39,1+u*61),V(x,22+39*Math.sin(a+pi/23),1+61*Math.cos(a+pi/23)),1.3,stone)
 }
}
for(let j=0;j<2;j++){
 const z=j?63:-61
 box(stone,288,6,z,43,12,19)
}
import {shore} from './shore.mjs'
group='寒汀·曲岸'
for(let i=0;i<67;i++){
 const {right,z,left}=shore(i/66)
 const r=6+rand()*11
 rock(right+J()*4,2,z,r,r*(.38+rand()*.6),r,rockColors[i%4])
 if(i%3===0)rush(right,6,z,20+rand()*21)
 if(z<0)rock(left,5,z,9,11,12,rockColors[i%4])
}
for(let j=0;j<16;j++){
 rock(288+J()*19,2,70+J()*8,10,11,10,rockColors[j%4])
}
for(let i=0;i<8;i++){
 box(stone,249+5*i,7-i*.47,85,7,14-i*.94,26)
}
group='山口·疏林'
for(let i=0;i<17;i++){
 const x=-14+i*15,z=-73+J()*8
 if(x>54&&x<132)continue
 rock(x,36,z,15,8+rand()*10,13,rockColors[i%4])
 if(i%2===0)pine(x,39,z,30+rand()*20,1)
}
group='高堂·石础'
for(const x of [-207,-166,-111,-58])box(0x7e8891,x,56,59,5,44,4)
seed=1499806783
// Overlapping cut-paper ridges, softly eroded along the crest.
for(let j=0;j<3;j++){
 group='远岫'+j
 const path=new T.Shape()
 path.moveTo(-690,0)
 for(let i=-230;i<=230;i++){
  const x=i*3,t=x+j*182
  let h=129+j*21+Math.min(60,Math.abs(x)*.19)
  h+=Math.sin(t*.023)*21+Math.sin(t*.052)*9+Math.cos(t*.103)*5+J()*2.2
  h+=Math.exp(-(((Math.abs(x)-325+j*45)/45)**2))*34
  path.lineTo(x,h)
 }
 path.lineTo(690,0);path.closePath()
 add(new T.ExtrudeGeometry(path,{depth:4,bevelEnabled:false}),[0x2e674a,0x659559,0x96b786][j],0,0,-333-j*67,1,1,1)
}
// Pleated leaves rooted between the bank stones. Each half meets at a raised spine.
group='溪岸·折纸叶'
groups.set(group,[])
function blade(a,b,c,color){
 const n=b.clone().sub(a).cross(c.clone().sub(a)).normalize()
 const col=new T.Color(color)
 for(const pt of [a,b,c])groups.get(group).push(...pt.clone().multiplyScalar(.001),...n,col.r,col.g,col.b)
}
for(const [x,y,z,h] of [[-261,29,65,45],[-224,42,99,36],[-184,43,113,28],[-132,40,112,22],
 [147,37,106,30],[189,37,97,43],[222,36,125,32],[255,18,124,41],[339,16,-74,44],[213,37,-50,36],[-277,28,-53,58]]){
 for(let j=0;j<10;j++){
  const a=2.4*j,dir=V(Math.cos(a),0,Math.sin(a)),side=V(-dir.z,0,dir.x)
  const size=h*(.66+rand()*.55),reach=.4+rand()*.63
  if(x<0)continue
  let prev
  for(const [u,v,w] of [[0,0,0],[.25,.58,.11],[.59,.84,.18],[.84,.82,.11],[1,.68,0]]){
   const mid=V(x,y+v*size*(1.38-.63*reach),z).addScaledVector(dir,u*reach*size)
   const l=mid.clone().addScaledVector(side,w*size),r=mid.clone().addScaledVector(side,-w*size)
   mid.y+=w*size*.53
   if(prev){
    const [A,B,C]=prev
    const light=[0x92b947,0x6e9846,0x517c3d][j%3],dark=[0x507e35,0x335a39,0x244b33][j%3]
    if(A.distanceToSquared(B)>0){blade(A,B,l,light);blade(B,C,mid,dark)}
    if(w){blade(B,mid,l,light);blade(C,r,mid,dark)}
   }
   prev=[l,mid,r]
  }
 }
}
import {westBank} from './ridge.mjs'
writeFileSync(process.argv[2]+'/flowers.json',JSON.stringify(westBank(groups)))
let offset=0
const buffers=[],meta=[]
for(const [name,arr] of groups){
 const buf=Buffer.from(new Float32Array(arr).buffer)
 buffers.push(buf);meta.push({name,offset,count:arr.length/9});offset+=buf.length
}
writeFileSync(process.argv[2]+'/valley.bin',Buffer.concat(buffers))
writeFileSync(process.argv[2]+'/valley.json',JSON.stringify(meta))
