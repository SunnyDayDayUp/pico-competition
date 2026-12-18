import * as T from 'three'
import {stageCast} from '../../desktop/cast.mjs'
import {bookView} from './pass.mjs'

// The lines follow the manuscript, with subtitle starts aligned to the
// original animation cues (there is no recorded speech track in the GLBs).
const starts={
 dictation:[0,1,2,10,15,20,27,34,41,48],
 pearl:[0,11,27,42,53,61,63],
 farewell:[0,12,18,21,27,34,35,40,43,49]
}
const smooth=T.MathUtils.smoothstep

export async function returnValley(model,page,at){
 const {scene}=model,bye=page.id==='farewell'
 const cast=await stageCast(scene,page.id)
 const actors=[],focus=new T.Vector3(-268,70,452)
 const lines=page.voice.split('\n')
 for(const node of [...scene.children]){
  const part=parseInt(node.name)
  if(!['Horse','Horse001','Attendant','Copyist','Yuan_seated','Farewell'].includes(node.name)&&![43,44].includes(part)){
   node.visible=false
   continue
  }
  // Keep the source transforms untouched for mixer seeks, including the
  // original folds, brush/ink contact and the switch between seated and standing.
  const anchor=new T.Group()
  scene.add(anchor);anchor.add(node)
  if(part===43){
   anchor.scale.setScalar(3800);anchor.position.set(-240,-128,229)
   continue
  }
  if(part===44){
   // Lay the plume along the page lip, in front of the rocks.
   anchor.scale.setScalar(3500)
   anchor.rotation.y=-.66
   anchor.position.set(315,8,790).addScaledVector(new T.Vector3(.13,.0231,.176).applyQuaternion(anchor.quaternion),-3500)
   continue
  }
  const horse=node.name.startsWith('Horse')
  const distant=bye&&(node.name==='Horse001'||node.name==='Attendant')
  const shadow=new T.Mesh(new T.CircleGeometry(1,32),new T.MeshBasicMaterial({
   color:0x112438,transparent:true,opacity:.24,depthWrite:false
  }))
  shadow.rotation.x=-Math.PI/2
  scene.add(shadow)
  actors.push({node,anchor,horse,distant,shadow})
 }
 function sync(t,empty){
  scene.visible=!empty
  cast.sync(t)
  for(const {node,anchor,horse,distant,shadow} of actors){
   const p=node.position
   const scale=horse?3290:3600
   const spot=new T.Vector3(-165,5,445)
   const size=node.scale.x/.93
   if(distant){
    // Follow the new road in reverse, retaining the source delay and fade.
    const u=.927-.80*T.MathUtils.clamp((.0584-p.z)/.1063,0,1)
    spot.copy(at(u))
    const heading=at(u-.009).sub(at(u+.009)).normalize()
    anchor.rotation.set(0,-Math.atan2(heading.z,heading.x),0)
    anchor.rotateZ(Math.asin(heading.y))
    anchor.quaternion.multiply(node.quaternion.clone().invert())
   }else if(horse){
    spot.set(-481,11,388)
   }else if(node.name==='Copyist'||node.name==='Attendant'){
    const walk=node.name==='Attendant'?smooth(t,15.5,18.125):1
    spot.set(2100*p.x-65,5,331+1500*p.z+83*walk)
   }
   anchor.scale.setScalar(scale)
   anchor.position.copy(spot).addScaledVector(p.clone().applyQuaternion(anchor.quaternion),-scale)
   shadow.position.copy(spot)
   shadow.position.y=distant?spot.y+.5:horse?5:4
   shadow.scale.set((horse?105:39)*size,(horse?29:20)*size,1)
   shadow.visible=size>.001&&!(page.id==='dictation'&&node.name==='Copyist'&&t<18.75)
   if(horse&&!distant)node.visible=size>.001
  }
 }
 function shot(t,camera,target){
  // Hold the same composition across the last stroke and the next page.
  const writing=page.id==='dictation'
  const desk=writing?smooth(t,15,21):page.id==='pearl'?1-smooth(t,3,10):0
  const wide=bye?smooth(t,40,50):writing?1-smooth(t,0,7):0
  const bow=bye?smooth(t,34,38):0
  target.copy(focus)
  target.x+=bow*160
  target.lerp(new T.Vector3(-264,56,537),desk).lerp(new T.Vector3(0,bookView.y,0),wide)
  const pitch=T.MathUtils.lerp(.32+.36*desk,bookView.pitch,wide)
  const yaw=.20*(1-wide)
  const flat=Math.sqrt(1-pitch*pitch)
  camera.position.set(flat*Math.sin(yaw),pitch,flat*Math.cos(yaw)).multiplyScalar(bookView.distance).add(target)
  const height=2*bookView.distance*Math.tan(T.MathUtils.degToRad(camera.fov/2))
  const span=Math.max(405-133*desk,(880-475*desk)/camera.aspect)
  camera.zoom=T.MathUtils.lerp(Math.max(1,height/span),1,wide)
  camera.lookAt(target);camera.updateProjectionMatrix()
 }
 const windLevel=bye?t=>1-smooth(t,1,4)+smooth(t,19,24):null
 return {sync,shot,focus,windLevel,subtitle:t=>lines[starts[page.id].findLastIndex(s=>t>=s)]||''}
}
