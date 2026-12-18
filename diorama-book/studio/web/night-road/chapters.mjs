import * as T from 'three'
import {stageCast} from '../../desktop/cast.mjs'
import {bookView} from './pass.mjs'

const root='/api/sangetsuki-long/'
export async function chapterData(id){
 const response=await fetch(root+'book',{cache:'no-store'})
 if(!response.ok)throw Error('无法读取书稿')
 const {book}=await response.json()
 const page=book.pages.find(p=>p.id===id)
 const source=book.assets[id+'-mini'].prototype
 return {page,source}
}

// Keep the listener in the grass even when the reader orbits the book.
function listener(t){
 const lean=T.MathUtils.smoothstep(t,0,11)-.7*T.MathUtils.smoothstep(t,25,32)
 return new T.Vector3(74-8*lean,99-3*lean,548-2*lean)
}

function eyeContact(seated){
 const face=seated.getObjectByName('26_Listening')
 const hat=seated.getObjectByName('24_Ribbons')
 if(!face||!hat)return
 // The paper eyes are ink strokes baked into the face (figures.py, head).
 // Collect just the two dark blue strokes, leaving the black lids untouched.
 face.geometry=face.geometry.clone()
 const {position,color}=face.geometry.attributes,ink=[]
 const p=new T.Vector3()
 for(let i=0;i<position.count;i++){
  p.fromBufferAttribute(position,i).multiplyScalar(1000)
  if(p.x>4&&p.x<4.5&&p.y>1.9&&p.y<2.3&&Math.abs(p.z)<1.8&&Math.abs(p.z)>1.3&&
     color.getZ(i)>color.getX(i)*2&&color.getZ(i)<.08)ink.push([i,p.clone()])
 }
 const eye=new T.Vector3(.00428,.0021,0)
 return t=>{
  const goal=seated.worldToLocal(listener(t)).sub(face.position)
  const yaw=-Math.atan2(goal.z,goal.x)
  const elevation=Math.atan2(goal.y,Math.hypot(goal.x,goal.z))-Math.asin(eye.y/goal.length())
  // Keep a slight nod from the original clip. The eyes counter the head tilt.
  const nod=(new T.Euler().setFromQuaternion(face.quaternion,'YXZ').z-.036)*.52
  face.rotation.set(0,yaw,elevation+nod+.036,'YXZ')
  hat.quaternion.copy(face.quaternion)
  for(const [i,v] of ink){
   const side=Math.sign(v.z)
   position.setXYZ(i,(v.x+.045)*.001,(2.1+(v.y-2.1)*1.13-nod*.85)*.001,
    (side*1.61+(v.z-side*1.56)*1.18)*.001)
  }
  position.needsUpdate=true
 }
}

// Adapt the original stage coordinates to the new road. The source clip owns
// the performances, turns, lamp, eye blink and grass alarm at their original times.
export async function valleyCast(model,page,breeze){
 const {scene:root}=model,conversation=page.id==='old-friend'
 const grass=root.children.find(o=>parseInt(o.name)===17)
 const cast=await stageCast(root,page.id)
 const gaze=conversation?eyeContact(root.getObjectByName('Yuan_seated')):null
 let fringe
 const actors=[],focus=new T.Vector3()
 for(const o of [...root.children]){
  const code=parseInt(o.name)
  if(!['Horse','Attendant','Yuan_seated'].includes(o.name)&&![35,43,77].includes(code)){
   o.visible=false
   continue
  }
  const anchor=new T.Group()
  root.add(anchor);anchor.add(o)
  if(code===43){
   anchor.scale.setScalar(3800)
   anchor.position.set(-240,-128,229)
   continue
  }
  if(code===77){
   o.visible=false
   fringe=reedWindow()
   anchor.add(fringe)
   continue
  }
  if(code===35){
   anchor.scale.setScalar(3000)
   anchor.position.set(0,0,260)
   continue
  }
  const horse=o.name==='Horse',seated=o.name==='Yuan_seated'
  const shadow=new T.Mesh(new T.CircleGeometry(1,32),new T.MeshBasicMaterial({
   color:0x122132,transparent:true,opacity:.24,depthWrite:false
  }))
  shadow.rotation.x=-Math.PI/2
  root.add(shadow)
  actors.push({o,anchor,horse,seated,shadow})
 }
 function wind(t){
  fringe?.children.forEach((leaf,i)=>{
   leaf.rotation.x=.011*Math.sin(t*Math.PI*4/11+i*.73)
  })
 }
 function sync(t,empty){
  root.visible=!empty
  cast.sync(t)
  const alarm=grass.morphTargetDictionary?.Alarm
  breeze.alarm(alarm===undefined?0:grass.morphTargetInfluences[alarm])
  focus.set(0,0,0)
  for(const {o,anchor,horse,seated,shadow} of actors){
   const p=o.position
   const x=horse?2100*p.x-151:seated?-165:2100*p.x-65
   const z=horse?320+1500*p.z:seated?445:331+1500*p.z
   const scale=horse?3290:3600
   // Remove the old valley's incline, retaining the lift of the rearing horse.
   const lift=horse?Math.max(0,p.y-.033)*4600*(1-T.MathUtils.smoothstep(t,2.4,3)):0
   const y=horse?11+lift:5
   anchor.scale.setScalar(scale)
   anchor.position.set(x-scale*p.x,y-scale*p.y,z-scale*p.z)
   shadow.position.set(x,5,z)
   shadow.scale.set(horse?105:38,horse?29:19,1)
   if(conversation?seated:true)focus.addScaledVector(new T.Vector3(x,seated?62:128,z),conversation?1:.5)
  }
  gaze?.(t)
 }
 function shot(t,camera,target){
  const smooth=T.MathUtils.smoothstep
  const height=2*bookView.distance*Math.tan(T.MathUtils.degToRad(camera.fov/2))
  if(conversation){
   // Li Zheng stays concealed in the reeds, looking out across the road.
   const lean=smooth(t,0,11)-.7*smooth(t,25,32)
   camera.position.copy(listener(t))
   target.copy(focus)
   target.y+=9+6*lean
   const span=Math.max(180-25*lean,285/camera.aspect)
   camera.zoom=height*camera.position.distanceTo(target)/(bookView.distance*span)
   camera.lookAt(target);camera.updateProjectionMatrix()
   return
  }
  const weight=1-smooth(t,page.seconds-4,page.seconds-.3)
  target.set(0,bookView.y,0).lerp(focus,weight)
  target.x+=110*(1-smooth(t,2,6))
  target.y+=92*(1-smooth(t,3.6,11))
  const pitch=T.MathUtils.lerp(bookView.pitch,.32,weight)
  camera.position.set(0,pitch,Math.sqrt(1-pitch*pitch)).multiplyScalar(bookView.distance).add(target)
  const zoom=Math.min(2.22,height/(595-145*smooth(t,4,11)))
  camera.zoom=1+weight*(zoom-1)
  camera.lookAt(target);camera.updateProjectionMatrix()
 }
 const starts=conversation?[0,3,7,13,16,19,25]:[2,12]
 const lines=page.voice.split('\n')
 return {sync,wind,shot,focus,subtitle:t=>lines[starts.findLastIndex(start=>t>=start)]||''}
}

// Folded leaves on two planes straddle the line of sight from the thicket.
// Their roots stay on the page even when the reader orbits out of the grass.
function reedWindow(){
 const patch=new T.Group()
 const axis=new T.Vector3(.92,0,.39),right=new T.Vector3(.39,0,-.92)
 const paper=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})
 for(const side of [-1,1]){
  for(let i=0;i<9;i++){
   const depth=52+i%3*14
   const positions=[],colors=[],indices=[]
   const base=new T.Vector3(70,0,547).addScaledVector(axis,-depth)
   const shade=new T.Color([0x162e42,0x24425a,0x365365][i%3])
   const tip=new T.Color(i%3===1?0xb6afa2:0x739398)
   const h=[127,133,100,120,110,91,147,97,132][i]+side*(i%4)
   const offset=[.49,.59,.54,.74,.62,.53,.79,.69,.51][i]
   for(let j=0;j<=30;j++){
    const u=j/30
    const y=h*u
    const bend=(i%2?1:-1)*.22*Math.sin(4*u+i*.81+side*.5)
    const d=depth*(offset+bend-(i%3===2?.28:.11)*u**3)
    const p=base.clone().addScaledVector(right,side*d)
    p.y=y
    p.addScaledVector(axis,9*Math.sin(u*3+i))
    const width=(4+i%4)*Math.pow(1-u,.54)
    const tint=shade.clone().lerp(tip,u**3*.84)
    for(const k of [-1,0,1]){
     const v=p.clone().addScaledVector(right,width*k)
     v.addScaledVector(axis,width*(k===0?.46:k*.23))
     positions.push(...v)
     colors.push(...tint.clone().multiplyScalar(k===0?1.32:k===side?.49:.94).toArray())
    }
    const n=3*j
    if(j)for(const a of [n,n+1])indices.push(a-3,a-2,a,a,a-2,a+1)
   }
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.Float32BufferAttribute(positions,3))
   g.setAttribute('color',new T.Float32BufferAttribute(colors,3))
   g.setIndex(indices)
   patch.add(new T.Mesh(g,paper))
  }
 }
 return patch
}
