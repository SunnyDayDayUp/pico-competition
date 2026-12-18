import * as T from 'three'
const pi=Math.PI,V=(...a)=>new T.Vector3(...a)
export function paperPine(mesh,rand,x,y,z,h,s,main=z===-99){
 // Keep the landscape seed independent of the new tree's branching.
 for(let i=0;i<25+7*709;i++)rand()
 let state=Math.abs(x*471+y*23+z*53)
 const random=()=> (state=state*16807%2147483647)/2147483647,j=()=>random()*2-1
 if(main)h*=s===1?1.07:1.12
 const at=([u,v,d=0])=>{
  if(s<0){
   u+=.105*Math.sin(v*7.8)-.035*v
   v+=.12*u
  }
  return V(x+h*s*u,y+h*v,z+h*d)
 }
 function face(a,b,c,color){
  const n=b.clone().sub(a).cross(c.clone().sub(a)).normalize()
  for(const t of [a,b,c])mesh.push(...t.clone().multiplyScalar(.001),...n,color.r,color.g,color.b)
 }
 // Continuous ridged paper bark. Parallel transport keeps the folds along each crook.
 function wood(path,r,end,small=false){
  // Round the wider bends, leaving the small twigs sharply creased.
  if(!small)path=path.flatMap((p,i)=>i===0||i===path.length-1?[p]:[
   p.clone().lerp(path[i-1],.25),p.clone().lerp(path[i+1],.24)])
  let axis=V(0,0,1),prev
  const count=small?4:9
  const tones=(small?[0x805334,0x46322b,0xad7741,0x52352a]:
   [0x493634,0x624742,0x322633,0x654739,0x362634,0x986942,0x503537,0x302533,0x82604a]).map(c=>new T.Color(c))
  path.forEach((p,i)=>{
   const tangent=path[Math.min(i+1,path.length-1)].clone().sub(path[Math.max(0,i-1)]).normalize()
   const right=tangent.clone().cross(axis).normalize()
   axis=right.clone().cross(tangent)
   const w=h*(end+(r-end)*(1-i/(path.length-1))**1.18)*(1+j()*.13)
   const ring=tones.map((_,k)=>{
    const a=k*2*pi/count+.14*i
    return p.clone().addScaledVector(right,Math.cos(a)*w).addScaledVector(axis,Math.sin(a)*w)
   })
   if(prev)for(let k=0;k<count;k++){
    const l=(k+1)%count
    face(prev[k],prev[l],ring[k],tones[k]);face(prev[l],ring[l],ring[k],tones[k])
   }
   prev=ring
  })
 }
 const spine=[[0,0],[-.077,.18,.01],[-.069,.31,.02],[.024,.41],[.002,.49,-.02],[-.09,.535],[-.054,.625],[.068,.65],[.104,.73,.02],[.074,.783],[.164,.842],[.138,.91],[.245,.981]].map(at)
 wood(spine,.067,.009)
 function crooked(a,b,w){
  const v=b.clone().sub(a),normal=V(-v.y,v.x,0).normalize()
  return [a,...[.22,.38,.49,.68,.83].map((t,k)=>a.clone().lerp(b,t)
   .addScaledVector(normal,w*h*([-.4,.55,.23,1,.6][k]+.45*j())).addScaledVector(V(0,0,1),w*h*j()*.42)),b]
 }
 // Clusters of cut, centre-folded needles, spreading from a common bud.
 function needles(p,r,tone){
  const ink=new T.Color(tone).multiplyScalar(.76+.47*random())
  const light=ink.clone().multiplyScalar(1.48)
  const yaw=j()*.86,lean=j()*.39
  const N=main?15:9
  for(let k=0;k<N;k++){
   const a=(k/(N-1)-.5)*2.92+lean+j()*.096,angle=yaw+j()*.55
   const dir=V(Math.sin(a)*Math.cos(angle),Math.cos(a)*.83,Math.sin(a)*Math.sin(angle)+j()*.45)
   const tip=p.clone().addScaledVector(dir,r*(.76+.31*random()))
   const side=V(Math.cos(a)*Math.cos(angle),-Math.sin(a),Math.cos(a)*Math.sin(angle))
   const mid=p.clone().lerp(tip,.54),fold=mid.clone().addScaledVector(V(-Math.sin(angle),.42,Math.cos(angle)),r*.065)
   const l=mid.clone().addScaledVector(side,r*.145),b=mid.clone().addScaledVector(side,-r*.145)
   face(p,l,fold,ink);face(l,tip,fold,ink);face(p,fold,b,light);face(fold,tip,b,light)
  }
 }
 function cloud(p,r,slope){
  for(let k=0;k<(main?22:12);k++){
   const a=k*2.4,dist=Math.sqrt(k/22),u=Math.cos(a)*dist
   const q=p.clone().add(V(u*r*s,(.12-dist*.26+u*slope+j()*.094)*r,Math.sin(a)*r*dist*.58))
   if(k%3===0)wood(crooked(p,q,.012),.0035,.001,true)
   needles(q,r*(.32+random()*.22),[0x23474b,0x416960,0x183642,0x547564,0x31574d,0x7c8856][k%6])
  }
 }
 // Asymmetric tiers leave sky visible between the windswept branches.
 for(const [i,u,v,d,size,tilt] of [
  [5,-.4,.438,-.04,.152,.29],[6,-.288,.654,.05,.166,.23],
  [7,.358,.556,-.05,.151,-.29],[8,.495,.67,.01,.167,-.26],
  [9,-.105,.849,.065,.153,.29],[10,.383,.838,-.06,.154,-.2],
  [11,.053,.986,-.03,.151,.24],[12,.248,1.027,.025,.18,-.14]]){
  const p=at([u+j()*.033,v+j()*.025,d])
  const path=crooked(spine[i],p,.045)
  wood(path,i<9?.024:.014,.004)
  for(let k=0;k<3;k++){
   const q=p.clone().add(V((k-1)*size*h*s*.84,((k-1)*tilt-.18+random()*.2)*size*h,j()*size*h*.58))
   const arm=crooked(path[3+k],q,.024)
   wood(arm,.007,.0016,true)
   if(k!==1){
    const t=q.clone().add(V((k-1)*s*h*.068,-h*(.042+.042*random()),.023*h))
    wood(crooked(arm[3],t,.018),.003,.0006,true)
   }
   cloud(q,size*h*(k===1?.96:.67),tilt)
  }
 }
}
