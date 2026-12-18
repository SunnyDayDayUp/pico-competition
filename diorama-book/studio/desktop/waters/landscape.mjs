import * as T from 'three'
import {mergeGeometries,mergeVertices} from 'three/addons/utils/BufferGeometryUtils.js'
import {ImprovedNoise} from 'three/addons/math/ImprovedNoise.js'
export function landscapeScene(s,mode,tex,coarse=false){
const {min,max,abs,sin,cos,pow,PI}=Math,noise=new ImprovedNoise()
let seed=412+mode
function rand(l=0,h=1){seed=seed*16807%2147483647;return l+(h-l)*seed/2147483647}
function fb(x,z){return noise.noise(x,z,3.74)+noise.noise(x*2.44,z*2.44,8)*.41+noise.noise(x*5.3,z*5.3,2)*.19+noise.noise(x*13,z*13,1)*.084}
const grass=[],pine=[],batches=[[],[]],obstacles=[]
function add(g,m,shadow=true){
 const a=new T.Mesh(g,m);a.receiveShadow=true;a.castShadow=shadow;s.add(a);return a
}
function stone(x,y,z,w,h,d,type=0,cliff=false){
 const g=new T.IcosahedronGeometry(1,coarse?(cliff?4:2):cliff?14:w>.44?11:3),p=g.attributes.position,q=g.attributes.uv,phase=rand(0,100)
 const cols=[],shade=rand(.57,1.08)
 for(let i=0;i<p.count;i++){
  let a=p.getX(i),b=p.getY(i),c=p.getZ(i)
  let f=1+.28*fb(a+phase+b*.35,c+b*1.2)+.075*noise.noise(a*5,b*6,c*5)
  const shape=t=>Math.sign(t)*pow(abs(t),cliff?.42:.76)*f
  let H=shape(b)*h
  p.setXYZ(i,w*shape(a)+.11*H,H,d*shape(c))
  q.setXY(i,q.getX(i)*max(w,d)*2.3,q.getY(i)*h*1.45)
  const l=shade*(.45+.55*min(1,max(0,(H+y+.12)*3)))*(.75+.23*b)
  cols.push(l*.88,l,l*.92)
 }
 g.setAttribute('color',new T.Float32BufferAttribute(cols,3));g.rotateY(rand(-.37,.37));g.translate(x,y,z);if(w>.31){
 g.deleteAttribute('normal')
 const sm=mergeVertices(g,.0001);sm.computeVertexNormals();batches[type].push(sm.toNonIndexed());sm.dispose();g.dispose()
 }else{g.computeVertexNormals();batches[type].push(g)}
 if(abs(y)<.22 && w>.29 && z>-8 && z<10 && abs(x)<3)obstacles.push(new T.Vector4(x,z,w,d))
}
function tri(out,a,b,c,col){out.push(...a,...col,...b,...col,...c,...col)}
function reeds(x,y,z,h){
 let color=rand(.6,1.35)
 for(let i=0;i<17;i++){
 let a=i*2.4,f=rand(.16,.89),l=h*rand(.45,1.22),u=cos(a),v=sin(a),w=l*.026
 let p=[x+u*.045,y-.054,z+v*.045],q=[x+u*l*f*.32,y+l*.59,z+v*l*f*.32],t=[x+u*l*f,y+l*(1.13-f*.57),z+v*l*f]
 let b=[q[0]-v*w,q[1],q[2]+u*w],c=[q[0]+v*w,q[1],q[2]-u*w]
 tri(grass,p,b,c,[.12*color,.21*color,.025]);tri(grass,b,t,c,[.29*color,.42*color,.068])
 }
}
function fir(x,y,z,h){
 const l=rand(.58,1.32),w=h*rand(.11,.21)
 for(let j=0;j<6;j++){
  let a=PI*j/3
  tri(pine,[x+.018*h*cos(a),y,z+.018*h*sin(a)],[x+.018*h*cos(a+PI/3),y,z+.018*h*sin(a+PI/3)],[x,y+h,z],[.095,.051,.026])
 }
 for(let j=0;j<11;j++){
  let t=j/12,base=y+h*(.18+.72*t),r=w*(1-.84*t)*rand(.71,1.14),k=l*(.55+.57*t)
  for(let i=0;i<11;i++){
   const a=i*.571+j*2.4,b=a+.77
   tri(pine,[x+r*cos(a),base-r*rand(.04,.43),z+r*sin(a)],[x+r*cos(b),base+r*rand(-.42,.1),z+r*sin(b)],[x,y+min(h,h*(.31+.75*t)),z],[.025*k,.082*k,.057*k])
  }
 }
}
function plants(arr){
 if(!arr.length)return
 if(coarse)arr=arr.filter((_,i)=>Math.floor(i/18)%3===0)
 let g=new T.BufferGeometry(),b=new T.InterleavedBuffer(new Float32Array(arr),6)
 g.setAttribute('position',new T.InterleavedBufferAttribute(b,3,0));g.setAttribute('color',new T.InterleavedBufferAttribute(b,3,3));g.computeVertexNormals()
 add(g,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:1}))
}
function grid(w,d,n,m,x,z,height,mat,scale=1){
 let g=new T.PlaneGeometry(w,d,coarse?Math.ceil(n*.42):n,coarse?Math.ceil(m*.42):m);g.rotateX(-PI/2);g.translate(x,0,z)
 let p=g.attributes.position,uv=g.attributes.uv
 for(let i=0;i<p.count;i++){let X=p.getX(i),Z=p.getZ(i);p.setY(i,height(X,Z));uv.setXY(i,X*scale,Z*scale)}
 g.computeVertexNormals();return add(g,mat,false)
}
const bend=z=>1.48*sin(z*.61+.5)+.84*sin(z*.29-1)
const width=z=>2.12+.36*sin(z*1.4)+.17*cos(z*2.3)
function land(x,z){
 const f=fb(x*.39,z*.39)
 if(mode===0)return max(-.5,min(3,(abs(x-bend(z))-width(z))*.49))+.22*f+.043*fb(x*2,z*2)
 if(mode===1)return max(-1.55,(Math.hypot(x*.93,z+1)-5.7)*.54)+.34*f
 return max(-6,min(5,(Math.hypot(x*.88,z+14)-31)*.42))+.46*f
}
function landscape(){
 const lake=mode===2,stream=mode===0
 grid(lake?110:52,lake?110:72,240,276,0,lake?-15:-7,land,new T.MeshStandardMaterial({...tex[2],color:0x878b66,roughness:.96}),.46)
 grid(lake?76:26,lake?80:50,222,252,0,lake?-13:-5,(x,z)=>land(x,z)+.038-.21*max(0,land(x,z)),new T.MeshStandardMaterial({...tex[3],color:0xb5a784}),.53)
 if(stream){
 for(let i=0;i<390;i++){
  let z=rand(-21,13),sgn=rand()<.5?1:-1,x=bend(z)+sgn*(width(z)+rand(-.43,1.4)),y=land(x,z),a=rand(.086,.65)
  stone(x,y-.34*a,z,a,a*rand(.48,1.1),a*rand(.69,1.48),i%3?0:1)
 }
 for(let [x,z,w] of [[.81,2,.48],[-1.52,-1,.66],[-.63,-3.6,.5],[1.25,3.3,.33],[1.72,5,.34],[-.32,4.6,.18]])stone(x,-.13,z,w,w*.91,w*1.26,1)
 }
 if(mode===1){
 for(let j=0;j<4;j++)for(let i=-6;i<=6;i++){
  const x=i*1.7,y=j*2-1,z=-5.2-1.12*j+rand(-.51,.48)+abs(i)*.62
  let w=rand(1.16,2),h=rand(1.4,2.7)
  if(abs(x)<2.4 && j>=2)continue
  stone(x,y,z,w,h,1.62,j%2?1:0,true)
 }
 for(let i=-1;i<=1;i+=2)for(let j=0;j<19;j++){
  const x=i*rand(2.75,5.1),z=rand(-4.8,-1.85),a=rand(.35,1.15)
  let height=rand(1.2,5.87)
  stone(x,height*.5-1,z,a,height*.5+1.1,a,j%3?0:1,true)
 }
 stone(0,1.5,-5.74,2.88,2.62,1.72,1,true)
 const lip=add(new T.BoxGeometry(4.7,1.9,6),new T.MeshStandardMaterial({...tex[1],color:0x756955}))
 for(let i=-4;i<=4;i++){
   stone(.49*i,4.5,-4.38,.52,.49,.51,i%2?1:0,true)
   stone(.49*i,3.65,-4.58,.61,.87,.72,i%2?0:1,true)
 }
 lip.position.set(0,4.15,-7.19)
 const lipWater=grid(4.36,5,96,64,0,-6.49,(x,z)=>5.155+.02*sin(x*9+z),new T.MeshStandardMaterial({color:0x699c9b,roughness:.14}),1)
 for(let i=0;i<22;i++){
  const x=(i%2?1:-1)*rand(2.1,3.2)
  stone(x,4.93,rand(-9,-4.45),rand(.32,1.05),rand(.42,1.56),1,0,true)
 }
 }
 for(let i=0;i<(stream?0:244);i++){
  let a=rand(0,6.283),rad=(lake?31:5.72)+rand(-.83,1.36),x=rad*cos(a)/(lake?.88:.93),z=rad*sin(a)-(lake?14:1),w=rand(.14,1.16)
  stone(x,land(x,z)-w*.12,z,w,w*rand(.53,1.09),w*.92,i%2)
 }
 if(lake)for(let j=0;j<24;j++){
  let x=rand(-6,6),z=rand(14.8,17.7),w=rand(.16,.85)
  stone(x,land(x,z),z,w,w*.75,w*.87,j%2)
 }
 for(let i=0;i<2200;i++){
  let x=rand(-12,12),z=rand(-14,12)+(lake?12:0),y=land(x,z)
  if(y>.046&&y<1.23)reeds(x,y,z,rand(.13,.64))
 }
 for(let i=0;i<640;i++){
  let a=rand(0,6.284),rad=rand(lake?32:6,lake?53:22),x=rad*cos(a)/(lake?.88:1),z=rad*sin(a)-(lake?14:4),y=land(x,z)
  if(!(mode===1&&abs(x)<2.4&&z>-10&&z<-4) && y>.55 && (abs(x)>3.6||z< -6) && (z<0||abs(x)>6))fir(x,y-.19,z,rand(2,8))
 }
 for(let j=0;j<3;j++){
  let size=lake?160:102
  grid(size,32,360,84,0,-(lake?60:29)-j*23,(x,z)=>-2+(lake?1.29:1)*(.14+max(0,1-abs(z+(lake?60:29)+j*23)/16))*(10+j*5+10*fb(x*.044+j*7,z*.062)+2.7*fb(x*.25,z*.2)),new T.MeshStandardMaterial({color:[0x405750,0x47565f,0x52677b][j],flatShading:false}),.1)
 }
 for(let i=0;i<2;i++)if(batches[i].length)add(mergeGeometries(batches[i]),new T.MeshStandardMaterial({...tex[i],vertexColors:true,roughness:.87}))
 plants(pine);plants(grass)
}
landscape();return obstacles
}
