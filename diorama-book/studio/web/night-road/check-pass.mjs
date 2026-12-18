import * as T from 'three'
import assert from 'node:assert/strict'
import {passGeometry,travelClock,bookView} from './pass.mjs'
const C=Math.sqrt(1-.44**2),color=c=>new T.Color(c)
const {at,edge,hillside,length}=passGeometry({V:T.Vector3,pt:(x,v,h)=>new T.Vector3(x-768,h,(v-534)/.44),quad(){},mix:(a,b,t)=>color(a).lerp(color(b),t),rand:()=>.5,jitter:()=>0},p=>new T.CatmullRomCurve3(p),C)
let maxSlope=0,gap=0
for(let i=0;i<=2160;i++){
 const t=i/2160,p=at(t),d=p.clone().sub(at(t-1/2160))
 assert(d.y<=1e-8 && Number.isFinite(p.y))
 maxSlope=Math.max(maxSlope,-d.normalize().y)
 const terrain=hillside(p.x,p.z)
 assert(terrain<=p.y)
 gap=Math.max(gap,p.y-terrain)
 for(const dir of [-1,1]){
  const e=edge(t,dir*6)
  assert(Number.isFinite(e.x+e.y+e.z))
 }
}
console.log({length,drop:at(0).y-at(1).y,gap,maxSlope})
const ends=[[458,709],[689,737]].map(([x,v])=>{
 const goal=new T.Vector3(x-768,0,(v-534)/.44)
 let best=0
 for(let j=1;j<=1500;j++)if(at(j/1500).distanceTo(goal)<at(best).distanceTo(goal))best=j/1500
 return best
})
const clock=travelClock(at,ends)
for(let actor=0;actor<2;actor++){
 let last=clock.station(clock.position(actor,0))
 for(let frame=1;frame<=1320;frame++){
  const next=clock.station(clock.position(actor,frame/60))
  assert(Math.abs((next-last)*60-clock.speed)<1e-6)
  last=next
 }
 assert(Math.abs(clock.position(actor,22)-ends[actor])<1e-8)
}
console.log('Constant projected speed, both actors, 1320 intervals each:',clock.speed)

import {trackingShot} from './cinema.mjs'
const shot=trackingShot(at,clock),target=new T.Vector3()
for(const aspect of [1,1.48,2.1]){
 const fov=T.MathUtils.radToDeg(2*Math.atan(Math.max(2150/aspect,1120)/(2*bookView.distance)))
 const camera=new T.PerspectiveCamera(fov,aspect,5,26000)
 for(let frame=0;frame<=660;frame++){
  const t=frame/30
  shot(t,camera,target)
  camera.updateMatrixWorld()
  for(const i of [0,1]){
   const p=at(clock.position(i,t))
   for(const h of [0,i?171:252]){
    const q=p.clone()
    q.y+=h*(.18+.82*t/22)
    q.project(camera)
    assert(Math.max(Math.abs(q.x),Math.abs(q.y))<.95 && Math.abs(q.z)<1,`actor ${i} outside frame at ${t}`)
   }
  }
 }
 assert.equal(camera.zoom,1)
 assert.equal(target.distanceTo(new T.Vector3(0,bookView.y,0)),0)
}
