import {Vector3,MathUtils} from 'three'
import {bookView} from './pass.mjs'

// Sample the route, not the previous frame, so seeking reproduces the same shot.
export function trackingShot(at,travel){
 const center=new Vector3(0,bookView.y,0),direction=new Vector3()
 const {smoothstep,lerp}=MathUtils
 return (t,camera,target)=>{
  const pull=smoothstep(t,16.6,21.65)
  const glide=smoothstep(t,1,17)
  // A symmetric shutter around the pair rounds off the bends without lag.
  target.set(0,0,0)
  let weight=0
  for(let i=-10;i<=10;i++){
   const time=MathUtils.clamp(t+i*.12,0,22),w=Math.exp(-i*i/32)
   target.addScaledVector(at(travel.position(0,time)),.62*w)
   target.addScaledVector(at(travel.position(1,time)),.38*w)
   weight+=w
  }
  target.divideScalar(weight)
  target.y+=106*(.18+.82*t/22)
  target.lerp(center,pull)
  const pitch=lerp(lerp(.49,.31,glide),bookView.pitch,pull)
  const yaw=lerp(-.09,.16,glide)*(1-pull),flat=Math.sqrt(1-pitch*pitch)
  direction.set(flat*Math.sin(yaw),pitch,flat*Math.cos(yaw))
  const height=2*bookView.distance*Math.tan(MathUtils.degToRad(camera.fov/2))
  const frame=Math.max(320+335*glide,(630+410*glide)/camera.aspect)
  const magnification=Math.pow(Math.max(1,height/frame),1-pull)
  const dolly=Math.sqrt(magnification)
  camera.position.copy(target).addScaledVector(direction,bookView.distance/dolly)
  camera.zoom=dolly
  camera.lookAt(target)
  camera.updateProjectionMatrix()
 }
}
