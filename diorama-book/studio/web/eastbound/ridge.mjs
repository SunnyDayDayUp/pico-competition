import * as T from 'three'
const v=(...xyz)=>new T.Vector3(...xyz)

// All anchors use the same millimetre space as the paper garden.
export function westBank(groups){
 const flowers=[]
 let seed=932
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 function surface(name){
  const buffer=[]
  groups.set(name,buffer)
  return (a,b,c,tone)=>{
   const n=b.clone().sub(a).cross(c.clone().sub(a)).normalize()
   const tint=new T.Color(tone)
   for(const p of [a,b,c])buffer.push(p.x*.001,p.y*.001,p.z*.001,...n,tint.r,tint.g,tint.b)
  }
 }
 const bark=surface('堂前·曲干')
 function branch(points,base,tip){
  const knots=points.map(a=>v(...a))
  const curve=new T.CatmullRomCurve3(knots,false,'catmullrom',base>4?.46:.21)
  const count=points.length*(base>4?4:2)
  let prior
  const tones=[0x3a2929,0x634134,0x382929,0x271d25,0x674232,0x422e2a,0x302029,0x54352e]
  for(let i=0;i<=count;i++){
   const u=i/count,p=curve.getPoint(u),along=curve.getTangent(u)
   const side=v(along.y,-along.x,0).normalize(),front=side.clone().cross(along)
   const radius=(tip+(base-tip)*(1-u))*(1+.07*Math.sin(17*u))
   const ring=tones.map((_,k)=>{
    const a=k*Math.PI/4+.45*Math.sin(u*8)
    return p.clone().addScaledVector(side,Math.cos(a)*radius).addScaledVector(front,Math.sin(a)*radius)
   })
   if(prior)for(let j=0;j<8;j++){
    const k=(j+1)%8
    bark(prior[j],prior[k],ring[j],tones[j]);bark(prior[k],ring[k],ring[j],tones[j])
   }
   prior=ring
  }
 }
 function twig(coords,scale=1){
  branch(coords,2.3*scale,.48*scale)
  const end=v(...coords.at(-1))
  for(const [k,dx,dy] of [[0,0,0],[1,-9,4],[2,5,9],[3,8,-5]]){
   const p=end.clone().add(v(dx*scale,dy*scale,(k===0?4:-1)*scale))
   if(k)branch([coords.at(-1),p.toArray()],scale,.48*scale)
   flowers.push({xyz:p.toArray(),size:(k===0?6.7:4.7+rand()*1.2)*scale,angle:rand()*6.28,lean:rand()-.5})
  }
 }
 branch([[-252,18,53],[-256,57,57],[-244,88,59],[-247,107,60],[-263,130,57],[-260,147,54],[-240,162,53],[-230,181,54],[-234,198,51]],12,2)
 branch([[-261,139,56],[-246,161,59],[-216,164,58],[-203,177,59],[-178,179,60]],5.4,1)
 branch([[-252,117,60],[-231,129,63],[-218,127,65],[-205,134,68]],3.6,1)
 branch([[-257,151,55],[-272,161,58],[-290,157,58],[-299,144,61],[-321,142,64]],4.5,.8)
 branch([[-250,61,58],[-265,48,64],[-283,43,76]],5,.5)
 twig([[-231,181,54],[-247,192,56],[-250,204,59]])
 twig([[-232,191,52],[-215,198,53],[-204,204,52]],.92)
 twig([[-219,165,58],[-215,180,52],[-218,184,54]],.72)
 twig([[-179,179,60],[-164,183,58],[-151,176,61]])
 twig([[-204,177,59],[-196,195,55],[-185,197,56]],.86)
 twig([[-231,129,63],[-229,140,61],[-223,145,60]],.72)
 twig([[-205,134,68],[-197,132,69]],.81)
 twig([[-291,157,58],[-295,174,56],[-304,181,58]])
 twig([[-319,142,64],[-325,150,66]],.95)
 twig([[-300,144,61],[-304,135,60]],.73)
 twig([[-269,159,58],[-273,170,54]],.65)
 // Low flowering shoot emerging from the second crag.
 branch([[-160,35,101],[-155,62,101],[-142,69,102],[-135,84,101],[-120,84,99]],3.5,.65)
 twig([[-137,81,101],[-145,88,104],[-146,95,105]],.48)
 twig([[-120,84,99],[-111,90,101]],.54)
 twig([[-152,65,101],[-130,67,104],[-114,73,103],[-97,70,102]],.54)

 const rock=surface('西岭·雪石')
 function crag(x,y,z,w,h,depth,lean){
  const angles=Array.from({length:11},(_,i)=>i*2*Math.PI/11+.18*rand())
  const colors=angles.map(()=>new T.Color(0x526075).multiplyScalar(.52+.76*rand()))
  let prev
  for(const [u,r] of [[0,.9],[.29,1],[.63,.71],[.89,.41],[1,.14],[1.015,0]]){
   const ring=angles.map(a=>{
    const radius=r*(.82+.28*rand())
    return v(x+lean*u+Math.cos(a+.16*u)*w*radius,y+h*(u+.12*r*(rand()-.5)),z+Math.sin(a)*depth*radius)
   })
   if(prev)for(let i=0;i<11;i++){
    const k=(i+1)%11
    rock(prev[i],ring[i],prev[k],colors[i])
    if(r)rock(prev[k],ring[i],ring[k],colors[i].clone().multiplyScalar(.85))
   }
   prev=ring
  }
 }
 for(const a of [
  [-274,2,48,40,104,31,-9],[-301,1,65,24,64,22,7],[-284,2,82,22,56,24,-3],
  [-248,1,76,26,61,24,-9],[-308,1,94,18,22,15,4],[-265,1,113,30,28,20,7],
  [-224,34,98,21,34,18,-5],[-192,34,107,18,25,17,4],[-162,34,96,25,48,17,4],
  [-137,34,110,24,32,16,-5],[-111,34,92,18,28,16,4],[-95,34,107,15,18,14,-5],
  [-206,34,124,21,11,13,-4],[-173,34,122,16,19,12,5],[-128,34,127,17,11,12,2]
 ])crag(...a)
 const cliff=surface('寒山·层岩')
 // Curved contour bands follow the shoulders of each steep peak.
 function peak(x,z,w,h,lean,shade){
  let prev
  for(let j=0;j<=86;j++){
   const t=j/86
   const ring=[]
   for(let i=0;i<=68;i++){
    const u=i/34-1
    const shoulder=Math.sqrt(Math.max(0,1-u*u))
    const width=.45+.55*(1-t)**2+.017*Math.sin(t*17+x)
    const a=x+w*u*width+t*lean+1.6*Math.sin(12*t+x)+.4*Math.cos(t*54)
    const b=15+h*t*(.77+.23*shoulder+.017*Math.sin(u*6+x)+.005*Math.sin(u*23+2*t))
    ring.push(v(a,b,z+shoulder*w*.19+1.5*Math.sin(11*u+t*4)+.47*Math.sin(24*u+t*6)))
    if(i&&prev){
     const stria=Math.sin(j*.78+u*4)+.48*Math.sin(j*2.14+u*8)
     const wash=.89+.13*Math.sin(9*u+2*t)+.09*Math.cos(u*24+3*t)+.08*stria
     const tone=new T.Color(shade).multiplyScalar(wash*(stria < -.96 ? .56 : 1))
     cliff(prev[i-1],prev[i],ring[i],tone);cliff(prev[i-1],ring[i],ring[i-1],tone)
    }
   }
   prev=ring
  }
 }
 peak(-80,-164,120,166,24,0x677895)
 peak(86,-160,112,135,12,0x8794ac)
 peak(114,-131,102,194,37,0x516582)
 peak(155,-109,79,154,33,0x667995)
 peak(63,-107,62,126,26,0x78879e)
 peak(-113,-128,127,168,19,0x586988)
 return flowers
}
