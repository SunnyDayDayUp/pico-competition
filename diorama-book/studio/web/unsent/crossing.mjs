// Page 5, in metres. The two feet use fixed world-space contacts on the paper platform.
import * as T from 'three'
const V=(...v)=>new T.Vector3(...v),up=V(0,1,0),rot=y=>new T.Quaternion().setFromAxisAngle(up,y)
const smooth=T.MathUtils.smootherstep,pi=Math.PI,S=1.62
const path=new T.CatmullRomCurve3([[-77.8,33],[-77,63],[-57,88],[-18,104],[29,110],[60,102],[72,82],[75.7,58.7]].map(([x,z])=>V(x*.001,.03536,z*.001)))
const N=12,begin=9.6,arrival=14.4,seat=15
const tracks={}
function key(id,field,time,value){
 const track=tracks[id+':'+field]??=[]
 track.push([time,value.toArray()])
}
const heading=u=>{
 const v=path.getTangentAt(u)
 return T.MathUtils.lerp(Math.atan2(-v.z,v.x),0,smooth(u,.91,1))
}
function contact(j,side){
 const u=j/N,q=rot(heading(u))
 return {j,q,p:path.getPointAt(u).add(V(0,0,side*.0046).applyQuaternion(q))}
}
const feet=[1,-1].map((side,i)=>({side,marks:Array.from({length:N+1},(_,j)=>contact(j,side)).filter(a=>a.j===0||a.j===N||a.j%2===i)}))
function limb(id,a,b,t){
 const v=b.clone().sub(a)
 key(id,'translation',t,a)
 key(id,'scale',t,V(1,v.length()/.01,1))
 key(id,'rotation',t,new T.Quaternion().setFromUnitVectors(up,v.normalize()))
}
for(let frame=0;frame<=162;frame++){
 const t=begin+frame/30
 const step=Math.min(N,frame/12),u=step/N,kneel=smooth(t,arrival,seat)
 const turn=smooth(t,9.6,9.99),q=rot(T.MathUtils.lerp(-2.98,heading(u),turn))
 const p=path.getPointAt(u)
 const inv=q.clone().invert()
 key('walk','translation',t,p);key('walk','rotation',t,q)
 const bob=.00075*Math.sin(step*pi)**2
 const bend=-.175*kneel
 key('body','translation',t,V(-.003*kneel,bob,0))
 key('body','scale',t,V(1,1-.28*kneel,1))
 key('body','rotation',t,new T.Quaternion().setFromEuler(new T.Euler(.023*Math.sin(step*pi),.04*Math.sin(step*pi),bend)))
 key('head','translation',t,V(.00173+.002*kneel,.04093+bob-.0122*kneel,0))
 key('head','rotation',t,new T.Quaternion().setFromEuler(new T.Euler(0,.1*Math.sin(step*pi),.06-.11*turn-.144*kneel)))
 for(const [i,{side,marks}] of feet.entries()){
  // Counter-swing follows the planted foot; stop the swing before sitting.
  const swing=side*.235*Math.sin(pi*step)*smooth(step,0,.65)*(1-smooth(step,N-1,N))
  const arm=-1.19+swing+.17*kneel
  key('arm'+i,'rotation',t,new T.Quaternion().setFromAxisAngle(V(0,0,1),arm))
  const j=Math.min(marks.length-2,marks.findLastIndex(v=>v.j<=step))
  const a=marks[j],b=marks[j+1]
  const f=smooth((step-a.j)/(b.j-a.j),j===0?0:.24,b.j===N?1:.76)
  const lift=Math.sin(pi*f)
  const foot=a.p.clone().lerp(b.p,f)
  foot.y+=.0048*lift
  const footRot=inv.clone().multiply(a.q.clone().slerp(b.q,f))
  const local=foot.sub(p).applyQuaternion(inv).divideScalar(S)
  local.x-=kneel*.007
  key('shoe'+i,'translation',t,local);key('shoe'+i,'rotation',t,footRot)
  const ankle=V(-.00084,.0016,0).applyQuaternion(footRot).add(local)
  const hip=V(-.003*kneel,.0189+bob-.012*kneel,.00237*side)
  const knee=hip.clone().lerp(ankle,.51)
  knee.x+=.62*Math.sqrt(Math.max(.0000018,.0092**2-.25*hip.distanceToSquared(ankle)))+.0013*lift
  knee.lerp(V(.006,.0024,side*.003),kneel)
  limb('upper'+i,hip,knee,t);limb('lower'+i,knee,ankle,t)
 }
}
console.log(JSON.stringify(tracks))
