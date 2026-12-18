import {returnValley} from './return-valley.mjs'
import {chapterData,valleyCast} from './chapters.mjs'
import {trackingShot} from './cinema.mjs'
import {unfolding} from './unfolding.mjs'
import {previewCast} from '../preview-cast.mjs';
import {dream} from './dream.mjs'
import {moonBreeze} from './breeze.mjs'
import {foreground,outcrops} from './foreground.mjs'
import {passGeometry,travelClock,bookView} from './pass.mjs'
import {mountains,oldPine} from './landforms.mjs'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import plan from './scene-plan.json'
const $=q=>document.querySelector(q),canvas=$('canvas'), scene=new T.Scene(), V=T.Vector3
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
const camera=new T.PerspectiveCamera(12,1,5,26000),orbit=new OrbitControls(camera,canvas)
const sin=Math.sin,cos=Math.cos,abs=Math.abs,S=bookView.pitch,C=Math.sqrt(1-S*S),clamp=x=>Math.min(1,Math.max(0,x))
let seed=plan.seed
const rand=()=> (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
const jitter=()=>rand()-.5, color=c=>new T.Color(c),mix=(a,b,t)=>color(a).lerp(color(b),clamp(t))
// Construction coordinates use the book's width as a ruler. v is a front-view ground station.
const pt=(x,v,h=0)=>new V(x-768,h,(v-534)/S)
const lifted=(x,v,base)=>pt(x,base,(base-v)/C)
const line=ps=>new T.CatmullRomCurve3(ps), curve=(ps,f)=>line(ps.map(([x,v])=>f(x,v)))
let xyz=[],rgb=[]
function tri(a,b,c,k,l=k,m=k){
 xyz.push(...a,...b,...c)
 for(const t of [k,l,m]){const q=t.isColor?t:color(t);rgb.push(q.r,q.g,q.b)}
}
function quad(a,b,c,d,k,l=k,m=k,n=k){tri(a,b,d,k,l,n);tri(b,c,d,l,m,n)}
function flush(name){
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
 const mat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})
 // Fibres stay in object space through orbit and zoom.
 mat.onBeforeCompile=shader=>{
  shader.vertexShader='varying vec3 paperPos;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npaperPos=position;')
  shader.fragmentShader='varying vec3 paperPos;\n'+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   vec3 p=paperPos*.42;
   float grain=fract(sin(dot(floor(p),vec3(32.1,23.8,11.4)))*153.735);
   diffuseColor.rgb*=.92+.16*grain+.04*sin(p.z*2.+sin(p.x*.4)+p.y);`)
 }
 const obj=new T.Mesh(g,mat)
 obj.name=name;scene.add(obj);xyz=[];rgb=[];return obj
}
function grid(w,h,fn){
 let prev
 for(let j=0;j<=h;j++){
  const row=[]
  for(let i=0;i<=w;i++){
   const [p,k]=fn(i/w,j/h,i,j);row.push([p,k])
   if(i&&j){const [a,x]=prev[i-1],[b,y]=prev[i],[d,z]=row[i-1];quad(a,b,p,d,x,y,k,z)}
  }prev=row
 }
}
const img=$('img')
awaitReady()
async function awaitReady(){
 try{
 await img.decode()
 const source=document.createElement('canvas');source.width=1536;source.height=1024
 const ctx=source.getContext('2d');ctx.drawImage(img,0,0,1536,1024)
 const pixels=ctx.getImageData(0,0,1536,1024).data
 // Sample pigment only on corresponding paper and rock surfaces. No background image plane.
 function dye(x,y){
  const i=4*(Math.round(clamp(y/1023)*1023)*1536+Math.round(clamp(x/1535)*1535))
  return color((pixels[i]<<16)|(pixels[i+1]<<8)|pixels[i+2])
 }
 const id=new URLSearchParams(location.search).get('chapter')
 const returning=['dictation','pearl','farewell'].includes(id)
 const sequel=returning||['rustle','old-friend'].includes(id)
 const {page,source:asset}=sequel?await chapterData(id):plan
 const duration=page.seconds
 if(sequel){
  $('strong').textContent=page.title
  if(returning){
   const near=$('[data-view="near"]')
   near.textContent='人物近景'
   $('aside').style.cssText='white-space:normal;text-align:center;line-height:1.6;max-width:min(90%,42em)'
  }
  document.title='入卷 · '+page.title+'｜月夜山行'
  $('a').href=location.href
  $('input').max=duration
  $('input').value=duration
  $('output').value=duration+'.0 / '+duration+' 秒'
 }
 const gltf=new GLTFLoader().loadAsync('/api/sangetsuki-long/'+asset)
 const floor=(x,v)=>-.6-7*Math.exp(-abs(x-768)/22)+jitter()*1.6
 grid(270,240,(u,t)=>{
  const x=u*8000-3232,v=-1600+t*4200
  const grain=.72+.08*sin(v*1.5)+.05*sin(v*.32+sin(x*.016))+.06*sin(v*.92+.7*sin(x*.04))+.23*jitter()
  const warm=Math.exp(-((x+80)**2/160000+(v-300)**2/400000))
  return [pt(x,v,-76),mix(0x191e2c,0xa35530,warm).multiplyScalar(grain)]
 })
 flush('胡桃木案')
 for(let i=0;i<11;i++){
  const cover=i===0,y=cover?-68:(i-10)*5-5,w=cover?740:701+i*.6+jitter()*5
  const page=(u,t)=>{const x=(2*u-1)*(w-58*(1-t))
   return pt(768+x,196+t*(cover?689:678)+jitter()*1.5,y-22*Math.exp(-abs(x)/28)-5+2*sin(abs(x)*.005)+sin(x*.025+i*.5)*2)}
  const paper=cover?0x101e31:mix(0x936444,0xffdfba,i/10)
  grid(150,10,(u,t)=>[page(u,t),paper])
  for(let side=0;side<4;side++) grid(220,3,(u,t)=>{
   const p=side<2?page(u,side):page(side-2,u);p.y+=t*(cover?21:6)
   return [p,color(paper).multiplyScalar((.04+.64*t*t+.09*jitter())*(.75+.25*sin(10*u)))]
  })
 }
 flush('线装封底与毛边纸叠')
 const tools={V,pt,lifted,quad,tri,mix,color,rand,jitter}
 const groundSeed=seed
 seed=plan.seedCheckpoints.road
 const {at,width,edge,hillside,length}=passGeometry(tools,line,C)
 flush('驿道')
 seed=groundSeed
 // Valley is a contiguous triangulated sheet. Reserve the road and travelling cast from the colour samples.
 grid(340,182,(u,t)=>{
  const v=198+678*t+jitter()*3,x=768+(u*2-1)*(646+55*t)+jitter()*3
  const wave=sin(.016*x+.005*v)*20+sin(.049*x)*6+sin(.107*x+.03*v)*3
  const wash=(v-200-wave+540+24*sin(.01*v+.009*x)+8*sin(.042*v-.019*x))%90/90
  const f=clamp((v-410)/416),shadow=Math.exp(-((x-1190)**2/110000+(v-675)**2/28000))
  let k=mix(mix(0x293f5c,0x91a3be,.22+.65*wash),0xb9b5bc,f*f*f).multiplyScalar(.94+.33*jitter()-.58*shadow-.21*Math.exp(-((x-230)**2/42000+(v-730)**2/6000)))
  if(v>800)k.lerp(dye(x,852+rand()*16),clamp((v-800)/52))
  const p=pt(x,v,floor(x,v)),info={},rise=hillside(p.x,p.z,info)
  if(rise>0){
   const rough=sin(.097*x+.02*v)*sin(.047*v)+.6*sin(.13*v+.08*x)
   p.y+=rise+rough*.54
   const cut=clamp((info.bank-1)/7)*clamp((50-info.bank)/39)
   const facet=.42+.15*rough+.16*sin(v*.075+x*.014)+.12*sin(x*.2+v*.127)
   k.lerp(mix(0x203956,0x8a9bb4,facet),.54*clamp(rise/35))
   k.multiplyScalar(1-.41*cut)
  }
  return [p,k]
 })
 flush('靛青纸地')
 mountains(tools)
 flush('层峦与折脊')
 // Twisted pine, tapering branches with radial bundles of folded needles.
 function twig(path,r,base){
  const axis=curve(path,(x,y)=>lifted(x,y,base)),len=Math.ceil(axis.getLength()/8)
  grid(len,9,(u,t)=>{
   const a=axis.getPointAt(u),b=axis.getTangentAt(u),w=(1-u*.91)*r*(1+.12*sin(30*u)),angle=t*6.283
   a.x-=b.y*cos(angle)*w;a.y+=b.x*cos(angle)*w;a.z+=w*sin(angle)+r*.65*sin(15*u)
   return [a,mix(0x121722,0x615046,.42+.37*cos(angle)+jitter()*.35)]
  })
 }
 oldPine(tools)
 seed=plan.seedCheckpoints.groves
 const greatPine=flush('苍松与扇针'),forest=[]
 function pine(x,y,r){
  const mark=xyz.length,p=pt(x,y),info={}
  const altitude=hillside(p.x,p.z,info)
  twig([[x,y],[x+2,y-r*.7],[x-1,y-r]],r*.067,y)
  for(let i=0;i<8;i++){
   const dx=jitter()*r*1.33,h=r*(.58+rand()*.49)-abs(dx)*.5
   twig([[x,y-r*.32],[x+dx,y-h]],r*.033,y)
   const o=lifted(x+dx,y-h,y)
   for(let j=0;j<10;j++){
    const a=j*.628,b=a+.64,w=r*(.12+rand()*.1)
    tri(o,o.clone().add(new V(w*sin(a),w*cos(a)*.67,2)),o.clone().add(new V(w*sin(b),w*cos(b)*.67,1)),0x243851,0x364e67,0x1a2c40)
   }
  }
  if(info.bank<19){xyz.length=rgb.length=mark;return}
  for(let i=mark+1;i<xyz.length;i+=3)xyz[i]+=altitude
  let station=0,dist=Infinity
  for(let j=0;j<=180;j++){
   const q=at(j/180),d=(q.x-p.x)**2+(q.z-p.z)**2
   if(d<dist){dist=d;station=j/180}
  }
  forest.push({mesh:flush('山间松林'),station:Math.min(.7,station)})
 }
 for(const [x,v] of [[213,422],[490,296],[733,336],[579,484],[902,471],[1100,404],[187,522],[629,285]]){
  for(let j=0;j<5;j++)pine(x+jitter()*98,v+rand()*19,18+rand()*30)
 }
 for(const [x,v] of [[452,375],[729,425],[377,424],[517,515],[826,392],[907,480],[212,522]]){
  for(let j=0;j<4;j++)pine(x+jitter()*83,v+14*jitter(),17+rand()*21)
 }
 // Folded paper blades taper into individual silver awns.
 function leaf(root,dx,h,w,shade,bright){
  let a=root,b=root
  for(let j=1;j<=9;j++){
   const u=j/9,t=u*(2-u),p=root.clone().add(new V(dx*(u*.4+u*u*.6),h*t,dx*.13*sin(3*u)))
   const q=p.clone().add(new V(w*(1-u),-w*u*(1-u),w*.54))
   const k=mix(shade,bright,t)
   quad(a,b,q,p,k.clone().multiplyScalar(.45),k,k,k.clone().multiplyScalar(.65));a=p;b=q
  }
 }
 const tufts=[]
 function sprout(x,v){
  const start=.39+.00085*(v-540)+.00016*Math.max(0,1280-x)+.023*sin(x*.22)
  tufts.push({x,v,first:xyz.length/3,start:Math.min(.75,start)})
 }
 foreground(tools,sprout)
 seed=plan.seedCheckpoints.ground
 for(let i=0;i<195;i++){
  const x=110+rand()*1260,v=539+rand()*292
  if(x>775||v<700||abs(v-(x*.15+643))<45||x<370&&v<704)continue
  sprout(x,v)
  for(let j=0;j<8;j++)leaf(pt(x+jitter()*28,v,0),rand()*26,5+rand()*22,3,0x485269,0xcfbfaa)
 }
 // Clear only the desk footprint, after generation to preserve the landscape seed.
 if(returning){
  for(let i=tufts.length-1;i>=0;i--){
   const {x,v,first}=tufts[i]
   if(x<355||x>560||v<740||v>848)continue
   const count=(tufts[i+1]?.first??xyz.length/3)-first
   xyz.splice(first*3,count*3);rgb.splice(first*3,count*3)
   tufts.splice(i,1)
   for(let j=i;j<tufts.length;j++)tufts[j].first-=count
  }
 }
 const reeds=flush('芒草与地被')
 const arrival=new Float32Array(reeds.geometry.attributes.position.count)
 tufts.forEach(({first,start},i)=>arrival.fill(start,first,tufts[i+1]?.first??arrival.length))
 reeds.geometry.setAttribute('arrival',new T.BufferAttribute(arrival,1))
 // Fan-folded stone wedges, with a warm cut edge on the lit facets.
 function crag(x,v,w,h,lean){
  const n=11
  const rim=Array.from({length:n},(_,i)=>{
   const a=i*2*Math.PI/n,r=w*(.74+rand()*.33)
   const foot=pt(x+cos(a)*r,v+sin(a)*r*.22,-4)
   const mid=pt(x+cos(a)*r*.65+lean*.42,v+sin(a)*r*.17,h*(.34+rand()*.24))
   const tip=pt(x+cos(a)*r*.13+lean,v+sin(a)*r*.024,h*(.93+rand()*.07))
   return {foot,mid,tip,k:mix(0x112036,0x536783,.1+rand()*.38-.22*cos(a))}
  })
  const top=pt(x+lean,v,h)
  rim.forEach(({foot,mid,tip,k},i)=>{
   const q=rim[(i+1)%n],shade=k.clone().multiplyScalar(.45)
   quad(foot,q.foot,q.mid,mid,shade,shade,k,k)
   quad(mid,q.mid,q.tip,tip,k,shade,k,k.clone().multiplyScalar(1.6))
   tri(tip,q.tip,top,0xffdcac,0x788398,0x35465f)
   if(i===4||i===5){
    for(const [a,b] of [[foot,mid],[mid,tip]]){
     const shift=new V(2,1,1.5)
     quad(a,b,b.clone().add(shift),a.clone().add(shift),0x8f7e70,0xffdbb6,0xffe5c8,0x625b56)
    }
   }
  })
 }
 outcrops(tools)
 seed=plan.seedCheckpoints.crags
 for(const args of [[121,670,56,260,21],[142,662,47,327,80],[108,688,42,182,33]])crag(...args)
 seed=plan.seedCheckpoints.right
 for(const args of [[1108,838,80,31,24],[1195,826,90,62,20],[1284,819,99,93,35],[1356,807,58,53,-7]])crag(...args)
 const rocks=flush('书沿叠岩')
 const moon=new T.Mesh(new T.SphereGeometry(31,48,24),new T.ShaderMaterial({
  vertexShader:'varying vec3 n;void main(){n=normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 n;void main(){float f=smoothstep(-.28,.17,dot(n,normalize(vec3(1.,.50,-.79))));gl_FragColor=vec4(mix(vec3(.017,.023,.039),vec3(.54,.58,.66),f),1.);
  #include <colorspace_fragment>
  }`}))
 moon.position.copy(lifted(1300,94,203));scene.add(moon)
 moon.visible=id!=='old-friend'
 const magic=dream(scene,moon,pt)
 const breeze=moonBreeze(scene,reeds,moon,renderer,camera,orbit)
 let windTime=0,windOn=true
 scene.add(new T.HemisphereLight(0xfff5ed,0x9da8cd,1.5))
 const key=new T.DirectionalLight(0xffddbd,2.1);key.position.set(-3,5,2);scene.add(key)
 const rim=new T.DirectionalLight(0xcbdfff,1.45);rim.position.set(1,3,-4);scene.add(rim)
 const model=await gltf,mixer=new T.AnimationMixer(model.scene)
 const action=mixer.clipAction(model.animations[0]);action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play()
 const horse=model.scene.getObjectByName('Horse'),scribe=model.scene.getObjectByName('Attendant')
 scene.add(model.scene)
 const chapter=returning?await returnValley(model,page,at):sequel?await valleyCast(model,page,breeze):null
 async function arrivalCast(){
  model.scene.children.forEach(o=>o.visible=o===horse||o===scribe)
  const actors=[horse,scribe]
  // Keep the animated lantern mount, but never draw the baked riders or horse.
  for(const o of actors)for(const part of o.children)if(part.isMesh)part.visible=false
  const libraryCast=await previewCast(model.scene,'night-road',[
   {node:'Horse',id:'yuan',member:1,clips:['ride']},
   {node:'Attendant',id:'attendant',member:0,clips:['walk']}
  ])
  const sizes=actors.map((o,i)=>{
   const rig=o.children.find(c=>c.name.startsWith('人物库/'))
   o.scale.setScalar(1);o.quaternion.identity();o.position.set(0,0,0)
   o.updateWorldMatrix(true,true)
   const h=new T.Box3().expandByObject(rig,true).getSize(new V()).y
   return (i?171:252)/h
  })
  const shadows=actors.map((o,i)=>{
   const shade=document.createElement('canvas');shade.width=shade.height=128
   const ctx=shade.getContext('2d'),fade=ctx.createRadialGradient(64,64,0,64,64,64)
   fade.addColorStop(0,'#151424bd');fade.addColorStop(.52,'#18162585');fade.addColorStop(1,'#18162500');ctx.fillStyle=fade;ctx.fillRect(0,0,128,128)
   const m=new T.Mesh(new T.PlaneGeometry(2,2,26,1),new T.MeshBasicMaterial({map:new T.CanvasTexture(shade),transparent:true,depthWrite:false,side:T.DoubleSide}))
   m.frustumCulled=false;scene.add(m);return m
  })
  return {actors,libraryCast,sizes,shadows}
 }
 const travelers=sequel?null:await arrivalCast()
 const lamp=horse.getObjectByName('Paper_glow')||horse.getObjectByName('Lantern_hinge')
 if(lamp){
  const light=new T.PointLight(0xff9538,3900,115);lamp.add(light)
  const halo=document.createElement('canvas');halo.width=halo.height=128
  const h=halo.getContext('2d'),grad=h.createRadialGradient(64,64,0,64,64,64)
  grad.addColorStop(0,'#ffdb81');grad.addColorStop(.28,'#ff8e3055');grad.addColorStop(1,'#ff802000')
  h.fillStyle=grad;h.fillRect(0,0,128,128)
  const sprite=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(halo),transparent:true,blending:T.AdditiveBlending,depthWrite:false}))
  sprite.scale.setScalar(.036);lamp.add(sprite)
 }
 function nearest(x,y){
  let score=Infinity,best
  for(let i=0;i<=1500;i++){const d=at(i/1500).distanceTo(pt(x,y));if(d<score){score=d;best=i/1500}}
  return best
 }
 const ends=[nearest(458,709),nearest(689,737)]
 const travel=travelClock(at,ends)
 const reveal=unfolding(scene,{at,edge,width,hillside,ends},greatPine,rocks,forest)
 const play=$('#play'),seek=$('input'),out=$('output'),caption=$('aside')
 let now=returning?0:duration,running=false,captions=false,empty=false,last=0
 function arrivalPose(t){
  const {actors,libraryCast,sizes,shadows}=travelers
  const f=clamp(t/22)
  // Undo the source clip's built-in four-second braking phase.
  const clipTime=f<.9?20*f:22-4*Math.sqrt(10*(1-f))
  action.reset().play();mixer.setTime(clipTime)
  const progress=reveal(travel.position(0,t))
  magic.reveal(progress);breeze.reveal(progress)
  libraryCast.sync(t)
  actors.forEach((o,i)=>{
   const u=travel.position(i,t),scale=.18+.82*f
   const span=(i?.013:.042)*scale
   const tangent=at(u+span).sub(at(u-span)).normalize()
   const yaw=-Math.atan2(tangent.z,tangent.x)
   const grade=Math.asin(tangent.y)
   o.rotation.set(0,yaw,0)
   o.scale.setScalar(sizes[i]*scale);o.position.copy(at(u))
   o.rotateZ(grade)
   const m=shadows[i],verts=m.geometry.attributes.position
   for(let j=0;j<=26;j++){
    const s=clamp(u+(j/13-1)*(i?54:146)*scale/length)
    const side=Math.min(width(s)*.98,scale*(i?30:44))
    for(let row=0;row<2;row++){
     const p=edge(s,row?side:-side)
     verts.setXYZ(j+row*27,p.x,p.y+.58,p.z)
    }
   }
   verts.needsUpdate=true
   m.visible=o.visible=!empty
  })

 }
 function pose(t){
  if(chapter){
   action.reset().play();mixer.setTime(t)
   const progress=reveal(ends[0])
   magic.reveal(progress);breeze.reveal(progress)
   chapter.sync(t,empty)
  }else arrivalPose(t)
  out.value=t.toFixed(1)+' / '+duration+' 秒';seek.value=t
  caption.textContent=captions&&t<duration?(chapter?chapter.subtitle(t):page.voice.split('\n')[t<9?0:t<17?1:2]):''
  play.textContent=running?'暂停':t===0||t>=duration?'从头播放':'继续'
  if(viewName==='cinema')shot(t,camera,orbit.target)
  else if(viewName==='near'){
   const delta=subject().sub(orbit.target)
   camera.position.add(delta);orbit.target.add(delta)
  }
  paint()
 }
 function paint(){chapter?.wind?.(windOn?windTime:0);magic.set(windTime,lamp,!empty&&horse.visible);breeze.set(windTime,chapter?.windLevel?.(now)??1);renderer.render(scene,camera)}
 const views={reset:[0,S,C],front:[0,.34,.94],side:[.93,.33,.18],top:[0,1,.001],near:[0,.25,.97]}
 const subject=()=>chapter?chapter.focus.clone():horse.position.clone().add(new V(90,100,0))
 const shot=chapter?.shot??trackingShot(at,travel),cinema=$('#cinema')
 let viewName='cinema'
 function selectView(id){
  viewName=id
  cinema.classList.toggle('on',id==='cinema')
  cinema.setAttribute('aria-pressed',String(id==='cinema'))
  document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',b.dataset.view===id))
 }
 cinema.onclick=()=>{
  closeRef()
  selectView(viewName==='cinema'?'manual':'cinema')
  pose(now)
 }
 orbit.addEventListener('start',()=>selectView('manual'))
 function view(id){
  if(id==='reset'&&page.id==='old-friend'){
   selectView('cinema');pose(now);return
  }
  selectView(id)
  const near=id==='near'
  orbit.target.copy(near?subject():new V(0,id==='reset'?bookView.y:id==='front'?92:22/C,0))
  camera.position.copy(orbit.target).addScaledVector(new V(...views[id]).normalize(),bookView.distance)
  camera.zoom=near?(page.id==='rustle'?1.78:2.26):id==='side'?.72:id==='top'?.61:1
  camera.updateProjectionMatrix();orbit.update()
  paint()
 }
 orbit.minDistance=page.id==='old-friend'?110:620;orbit.maxDistance=12500;orbit.maxPolarAngle=Math.PI*.496
 orbit.addEventListener('change',paint)
 function resize(){
  const w=canvas.clientWidth,h=canvas.clientHeight,r=Math.max(2150/w,1120/h)
  camera.aspect=w/h
  camera.fov=T.MathUtils.radToDeg(2*Math.atan(h*r/(2*bookView.distance)))
  camera.updateProjectionMatrix();renderer.setSize(w,h,false)
  if(viewName==='cinema')shot(now,camera,orbit.target)
  paint()
 }
 new ResizeObserver(resize).observe($('main'))
 function closeRef(){img.hidden=true;$('#compare').classList.remove('on');$('#compare').textContent='对照原图'}
 for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{closeRef();view(b.dataset.view)}
 $('#compare').onclick=()=>{
  if(!img.hidden)return closeRef()
  running=false;pose(now);img.hidden=false;$('#compare').classList.add('on');$('#compare').textContent='返回三维'
 }
 $('#empty').onclick=e=>{closeRef();empty=!empty;e.target.classList.toggle('on',empty);pose(now)}
 $('#caption').onclick=e=>{closeRef();captions=!captions;e.target.classList.toggle('on',captions);pose(now)}
 seek.oninput=()=>{closeRef();running=false;windTime=now=+seek.value;pose(now)}
 const dreamButton=$('#dream')
 let dreamOn=true
 dreamButton.onclick=()=>{
  closeRef();dreamOn=!dreamOn;magic.enable(dreamOn)
  dreamButton.classList.toggle('on',dreamOn)
  dreamButton.setAttribute('aria-pressed',String(dreamOn));paint()
 }
 const windButton=$('#breeze')
 windButton.onclick=()=>{
  closeRef();windOn=!windOn;breeze.enable(windOn)
  windButton.classList.toggle('on',windOn)
  windButton.setAttribute('aria-pressed',String(windOn));paint()
 }
 let idleStamp=0
 function tick(stamp){
  requestAnimationFrame(tick)
  if(running){
   now=Math.min(duration,now+Math.max(0,stamp-last)/1000);last=stamp
   windTime=now;running=now<duration;idleStamp=stamp;pose(now)
  }else if(now===duration && (windOn||dreamOn) && img.hidden && stamp-idleStamp>=33){
   windTime=(windTime+Math.min(80,stamp-idleStamp)/1000)%22
   idleStamp=stamp;paint()
  }else if(now!==duration || (!windOn&&!dreamOn) || !img.hidden)idleStamp=stamp
 }
 play.onclick=()=>{
  closeRef();running=!running
  if(now>=duration){now=0;windTime=0}
  last=performance.now();pose(now)
 }
 requestAnimationFrame(tick)
 resize();pose(now);play.disabled=false
 }catch(e){console.error(e);$('aside').textContent='景观加载失败 · '+e.message}
}
