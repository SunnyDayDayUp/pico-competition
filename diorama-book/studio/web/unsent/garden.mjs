import {paperPine} from '../paper-pine.mjs'
// Build in millimetres, bake the garden as named GLB meshes in metres.
import * as T from 'three'
import {writeFileSync} from 'node:fs'
const V=(...v)=>new T.Vector3(...v),pi=Math.PI,up=V(0,1,0)
let seed=107,group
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
const pine=(...args)=>paperPine(groups.get(group),rand,...args)
function lantern(x,y,z,s){
 const base=group
 const block=(c,b,w,h)=>box(c,x,y+b*s,z,w*s,h*s,w*s)
 for(const [v,w,h,c] of [[2,22,4,stone],[6,15,4,slate],[16,8,18,stone],[25,20,3,slate],[28,16,3,brass],[45,24,2,slate],[48,19,4,slate],[51,13,3,stone],[54,7,4,slate]])block(c,v,w,h)
 group='庭灯·绢芯';block(0xffdfa1,37,12,15);group=base
 for(let a of [-1,1])for(let b of [-1,1])box(timber,x+a*6*s,y+37*s,z+b*6*s,s*1.4,16*s,s*1.4)
 rock(x,y+57*s,z,2*s,3*s,2*s,brass)
}
function rail(x,z,len,axis,count){
 const pt=(u,h)=>V(x+axis*u,35.4+h,z+(1-axis)*u)
 for(let i=0;i<=count;i++){
  const u=i*len/count
  box(stone,...pt(u,9),4,18,4);box(brass,...pt(u,18),5,1,5);rock(...pt(u,20),2.65,2.5,2.65,slate)
  if(i<count)for(let k=1;k<5;k++)box(timber,...pt(u+len/count*k/5,8),1.3,10,1.3)
 }
 for(let h of [3,13,15])box(h===13?brass:timber,...pt(len/2,h),axis?len:3,1.8,axis?3:len)
}
for(const s of [-1,1]){
 group=s<0?'官署·松石':'书斋·松石'
 for(let j=0;j<31;j++){
  const z=-197+j*11,x=s*(277+Math.cos(j*.39)*10),h=13+rand()*17
  rock(x,4,z,36,h,25,[0x465657,0x66706b,0x475e54][j%3])
  rock(x+s*21,4,z+4,21,h*.72,16)
  tuft(x+s*8,h*.8,z,8+rand()*11,j%4===0)
 }
 for(let j=0;j<12;j++){
  const x=s*(269+J()*19),z=-42+J()*39
  rock(x,23,z,13+rand()*12,21+rand()*36,14,[0x76786a,0x505e60,0x9f9982][j%3])
 }
 pine(s*282,23,-99,s<0?175:142,-s)
 pine(s*192,8,-203,127,-s)
 lantern(s*274,28,44,1.12)
 group='池岸·侧松'
 for(let j=0;j<24;j++){
  const x=s*(310+rand()*95),z=-216+rand()*110
  rock(x,4,z,24,10+rand()*22,17,slate)
  tuft(x,17,z,10+rand()*14,j%4===0)
 }
 pine(s*384,14,-189,94,-s)
 group='书沿·曲栏与灯'
 rail(s*224,60,66,0,3);rail(s<0?-224:188,126,36,1,2)
 lantern(s*211,35.4,113,.59)
 for(let j=0;j<13;j++){
  const x=s*(230+rand()*13),z=28+rand()*111
  rock(x,35,z,7,rand()*9+4,9);tuft(x,39,z,5+rand()*5,true)
 }
 for(let j=0;j<32;j++){
  const x=s*(236+rand()*82),z=125+rand()*49
  rock(x,1,z,4+rand()*9,3+rand()*8,8)
  if(j%2)tuft(x,5,z,4+rand()*6,true)
 }
}
group='中庭·花盆'
for(const [x,z] of [[-19,29],[19,19],[-217,7]]){
 box(slate,x,37,z,16,3,12);box(timber,x,42,z,19,8,14);box(brass,x,46,z,21,1.6,15)
 for(let j=0;j<7;j++)tuft(x+J()*8,47+rand()*6,z+J()*4,4.5,true)
}
group='后苑·月洞门'
for(let i=0;i<64;i++){
 const a=i*pi/32,b=a+pi/32
 const at=(a,r,z)=>V(Math.cos(a)*r,65+Math.sin(a)*r,z)
 const edge=t=>64/Math.max(Math.abs(Math.sin(t)),Math.abs(Math.cos(t)))
 const vv=[]
 for(let z of [-194,-202])for(let t of [a,b])for(let r of [45,edge(t)])vv.push(...at(t,r,z))
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(vv,3))
 g.setIndex([0,1,2,2,1,3,4,6,5,6,7,5,0,2,4,2,6,4]);g.computeVertexNormals()
 add(g.toNonIndexed(),0xd6c8aa,0,0,0,1,1,1)
 line(at(a,46,-193),at(b,46,-193),2.7,slate)
}
for(const s of [-1,1])box(0xcbbfa6,s*161,65,-198,194,128,8)
for(let i=0;i<3;i++)box(i===1?brass:slate,0,129+i*2,-198,522,2.5,19-i*4)
for(let i=0;i<9;i++)box(stone,0,1+i,-163-i*3.6,92,2+i*2,4)
group='远楼·重檐'
box(0x696b65,0,68,-265,225,136,62)
for(let j=0;j<2;j++){
 const width=182-j*41,y=143+j*31
 box(0x704837,0,y,-262,width,32,55)
 for(let k=-6;k<=6;k++){
  box(0xb79060,k*width/14,y,-233,width/16,15,2)
  box(0x442f23,(k+.5)*width/14,y,-231,3,22,4)
 }
}
// Overlapping cut-paper ridges, softly eroded along the crest.
for(let j=0;j<3;j++){
 group='远岫'+j
 const path=new T.Shape()
 path.moveTo(-690,0)
 for(let i=-230;i<=230;i++){
  const x=i*3,t=x+j*182
  let h=103+j*28+Math.min(60,Math.abs(x)*.19)
  h+=Math.sin(t*.023)*21+Math.sin(t*.052)*9+Math.cos(t*.103)*5+J()*2.2
  h+=Math.exp(-(((Math.abs(x)-325+j*45)/45)**2))*34
  path.lineTo(x,h)
 }
 path.lineTo(690,0);path.closePath()
 add(new T.ExtrudeGeometry(path,{depth:4,bevelEnabled:false}),[0x425e66,0x708b96,0x9caeb9][j],0,0,-333-j*67,1,1,1)
}
group='书脊·雕木隔扇'
for(let y of [39,49,110,116,122,127])box(brass,0,y,45.5,14,1.2,2)
for(let x of [-6,6])box(timber,x,82,45.5,1.3,92,2)
for(let i=0;i<5;i++)box(brass,0,57+i*11,45.5,6,6,1.3,[0,0,pi/4])
let offset=0
const buffers=[],meta=[]
for(const [name,arr] of groups){
 const buf=Buffer.from(new Float32Array(arr).buffer)
 buffers.push(buf);meta.push({name,offset,count:arr.length/9});offset+=buf.length
}
writeFileSync(process.argv[2]+'/garden.bin',Buffer.concat(buffers))
writeFileSync(process.argv[2]+'/garden.json',JSON.stringify(meta))
