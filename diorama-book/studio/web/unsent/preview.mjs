import {courtyardPetals} from "./courtyard-petals.mjs"
import {courtyard} from "./atmosphere.mjs"
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const $=s=>document.querySelector(s),stage=$('main'),caption=$('p'),play=$('footer button'),seek=$('input')
if(self===top)$('a').hidden=true
const scene=new T.Scene(),cam=new T.PerspectiveCamera(31,1,.001,10)
const gl=new T.WebGLRenderer({antialias:true})
gl.setPixelRatio(Math.min(2,devicePixelRatio))
gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFShadowMap
gl.toneMapping=T.ACESFilmicToneMapping;gl.toneMappingExposure=1.06
stage.prepend(gl.domElement)
const ctrl=new OrbitControls(cam,gl.domElement)
ctrl.minDistance=.055;ctrl.maxDistance=1.8;ctrl.maxPolarAngle=1.55
let following=false,preset=2,dirty=true,t=0,playing=false
function view(i){
 following=false
 const d=Math.max(.74,1.31/cam.aspect)
 cam.position.set(0,...[[.126,d+.1],[Math.max(1.255,1.62/cam.aspect),-.051],[.105+d*.285,.012+d*.958]][i])
 ctrl.target.set(0,i===1?.03:.103,i===1?-.056:.012);ctrl.update();preset=i;dirty=true
}
new ResizeObserver(()=>{cam.aspect=stage.clientWidth/stage.clientHeight;cam.updateProjectionMatrix();gl.setSize(stage.clientWidth,stage.clientHeight);if(preset>=0)view(preset);dirty=true}).observe(stage)
ctrl.addEventListener('start',()=>{preset=-1;following=false});ctrl.addEventListener('change',()=>dirty=true)
document.querySelectorAll('nav button').forEach((b,i)=>b.onclick=()=>view(i))
const V=(...a)=>new T.Vector3(...a),smooth=(a,b)=>T.MathUtils.smoothstep(t,a,b)
const wood=new T.TextureLoader().load('fine_grained_wood.jpg',()=>dirty=true)
wood.colorSpace=T.SRGBColorSpace;wood.wrapS=wood.wrapT=T.RepeatWrapping;wood.repeat.set(3,4);wood.anisotropy=8
function place(o,x,y,z,parent=scene){o.position.set(x,y,z);parent.add(o);return o}
const paint=(color,map=null)=>new T.MeshStandardMaterial({color,map,roughness:.74,side:T.DoubleSide})
function part(g,m,...args){const o=place(new T.Mesh(g,m),...args);o.castShadow=o.receiveShadow=true;return o}
const box=(m,w,h,d,...args)=>part(new T.BoxGeometry(w,h,d),m,...args)
const walnut=paint(0x985234,wood),brass=paint(0xc89b53),parchment=paint(0xffe7b1)
const desk=box(paint(0x37474a,wood),6,.04,6,0,-.0202,0)
scene.fog=new T.FogExp2(0x355760,.29);scene.background=new T.Color(0x253f47)
desk.castShadow=false
wood.repeat.set(11,18)
const rim=place(new T.DirectionalLight(0xffd49a,1.72),.32,.28,-.45)
const sky=place(new T.HemisphereLight(0xc3e2fb,0x796355,1.03),0,1,0)
const sun=place(new T.DirectionalLight(0xffd296,2.8),-.46,.52,-.29)
sun.castShadow=true;Object.assign(sun.shadow.camera,{left:-.34,right:.34,top:.34,bottom:-.34,near:.05,far:1.5})
sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.00022;sun.shadow.bias=-.00013;sun.shadow.radius=3
const fill=place(new T.DirectionalLight(0xb2d8ff,1.22),.42,.54,.45)
const pool=(x,y,z,r)=>place(new T.PointLight(0xffb354,0,r),x,y,z)
const hall=pool(-.123,.129,.036,.224),room=pool(.13,.114,-.018,.21),lamp=pool(.147,.077,.044,.113)
function texture(draw){
 const c=document.createElement('canvas');c.width=c.height=512;draw(c.getContext('2d'))
 const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;return map
}
const glow=texture(c=>{const g=c.createRadialGradient(256,256,0,256,256,256);[1,.42,.14,.062,.022,0].forEach((v,i)=>g.addColorStop(i/5,'rgba(255,154,53,'+v+')'));c.fillStyle=g;c.fillRect(0,0,512,512)})
function halo(x,y,z,r){
 const o=place(new T.Sprite(new T.SpriteMaterial({map:glow,transparent:true,depthWrite:false,blending:T.AdditiveBlending})),x,y,z)
 o.scale.setScalar(r);return o
}
const haze=halo(.149,.062,.048,.103)
const lamps=[]
for(const x of [-.207,-.032,.033,.201]){
 const m=paint(0xffe2aa);m.emissive.set(0xffb14a)
 const z=-.027
 part(new T.CylinderGeometry(.006,.006,.016,12),m,x,.113,z)
 for(const y of [.104,.122])box(walnut,.013,.002,.013,x,y,z)
 box(brass,.0007,.015,.0007,x,.13,z)
 for(let i=0;i<8;i++)box(walnut,.00044,.016,.00044,x+.006*Math.sin(i*Math.PI/4),.113,z+.006*Math.cos(i*Math.PI/4))
 lamps.push({m,x,h:halo(x,.113,z+.004,.067)})
}
// The original book uses a shared pigment atlas. Tint the roof and wood by vertex,
// keeping the painted screen, manuscript and cast intact.
function finish(o){
 const p=o.geometry.attributes.position,c=o.geometry.attributes.color
 if(!c||!/^6[13]/.test(o.name))return
 for(let i=0;i<p.count;i++){
 const r=c.getX(i),g=c.getY(i),b=c.getZ(i)
 if(p.getY(i)>.134 && b>r*1.3)c.setXYZ(i,r*.43,g*.65,b*.53)
 else if(r>g*1.6&&r<.12)c.setXYZ(i,r*1.85,g*1.41,b*.99)
 }
 c.needsUpdate=true
}
const letter=place(new T.Group(),.118,.055,.064)
const half=box(parchment,.035,.00022,.013,0,0,-.0065,letter)
const fold=place(new T.Group(),0,.00025,0,letter)
box(parchment,.035,.00022,.013,0,0,.0065,fold)
const ink=texture(c=>{c.fillStyle='#291c15';c.font='bold 143px Songti SC,serif';c.fillText('请指正',38,308)})
const phrase=part(new T.PlaneGeometry(.034,.038),new T.MeshBasicMaterial({map:ink,transparent:true,depthWrite:false}),0,.00048,0,letter)
phrase.rotation.x=-Math.PI/2;phrase.castShadow=false
const petals=[]
const petalGeometry=new T.SphereGeometry(1,6,4)
const amber=paint(0xf2b35c)
for(let i=0;i<32;i++){
 const o=part(petalGeometry,amber,0,0,0)
 o.scale.set(.0022,.0004,.0012)
 petals.push(o)
}
const lines=[
 [0,'可到了衙门里，见了那些人，'],[4,'我连腰也不肯弯一弯。'],[9,'我辞了官。'],
 [11.5,'总以为往后一百年，还会有人念我的诗。'],[17,'有一回，我挑了几首最得意的，想寄给你。'],
 [22,'信都写好了。写到末尾，'],[25,'“请指正”……'],[29,''],[30.3,'袁傪，你可曾收到过我的诗？']]
$('#detail').onclick=()=>{
 preset=-1
 following=true
 const x=t<9.6?-.113:.123
 ctrl.target.set(x,.072,.037)
 cam.position.set(x+.034,.072+.147,.037+.219)
 ctrl.update();follow();dirty=true
}
const beats=[4,9.15,12.2,19.5,27,29.7]
let poet,walker,writer,brush,officers
function follow(){
 if(!following)return
 const f=smooth(9.5,15.3)
 const target=V(-.113+.236*f,.072,.037+.057*Math.sin(Math.PI*f))
 cam.position.add(target.clone().sub(ctrl.target))
 ctrl.target.copy(target);ctrl.update()
}
function stageCast(){
 // Use the baked step channels as the source of truth, including backward scrubbing.
 for(const role of [poet,walker,writer,brush,...officers])role.visible=role.scale.x>0
 const fade=1-smooth(9.65,11.5)
 for(const role of officers)role.traverse(o=>{
  if(!o.isMesh)return
  o.material.opacity=fade
  o.castShadow=fade>.5
 })
 follow()
}
let mixer,bulb,branch,weather,fallingFlowers
function update(){
 mixer.setTime(Math.min(t,33.9999))
 stageCast()
 const shift=smooth(9.3,15.1),end=smooth(28.8,34),light=shift*(1-.86*end)
 weather(t,end)
 fallingFlowers(t)
 hall.intensity=.034*(1-shift)+.00075;room.intensity=.019*light
 lamp.intensity=.004*light;haze.material.opacity=light
 if(bulb)bulb.emissiveIntensity=.1+light*5
 sun.intensity=2.78-shift*.98-end*1.28
 rim.intensity=1.75-end*1.6
 fill.color.set(0xb2d8ff).lerp(new T.Color(0x85abc9),end)
 desk.material.color.set(0x37474a).lerp(new T.Color(0x273946),end)
 if(branch)branch.material.color.set(0xffebcf).lerp(new T.Color(0x5d6872),smooth(22,32))
 petals.forEach((o,i)=>{
   const fall=smooth(17+i*.37,20+i*.37)
   o.visible=fall>0
   o.position.set(.219+.021*Math.sin(i*7.52)-fall*.028+.01*Math.sin(fall*7+i),.036+(.048+.027*Math.cos(i))*(1-fall),-.016+.02*Math.cos(i*14)+.065*fall)
   o.rotation.set(Math.sin(fall*Math.PI)*i,i+fall*4,Math.sin(fall*Math.PI)*4)
 })
 sky.intensity=1.03-end*.25
 for(const {m,x,h} of lamps){
 const v=x<0?1-shift:light
 m.emissiveIntensity=.07+v*3.4;h.material.opacity=v*.87
 }
 letter.visible=t>=22;letter.position.x=.118+.037*smooth(29.65,30.8);letter.position.z=.064+.026*smooth(29.65,30.8)
 letter.position.y=.0549+.013*(1-smooth(22,23))-.00185*smooth(29.8,30.8)
 fold.rotation.x=-Math.PI*smooth(28.2,29.6)
 phrase.visible=t>24&&t<28.31
 ink.repeat.x=smooth(24,26.3);phrase.scale.x=ink.repeat.x;phrase.position.x=(ink.repeat.x-1)*.017
 caption.textContent=lines.filter(([at])=>at<=t).at(-1)[1]
 seek.value=t;$('output').textContent=t.toFixed(1)+' / 34 秒'
 document.querySelectorAll('aside button:not(#detail)').forEach((b,i)=>b.classList.toggle('on',i===[0,9,9.6,15,23,28].filter(x=>x<=t).length-1))
 dirty=true
}
function state(on){playing=on;play.textContent=on?'暂停':t>=34?'重播':'播放'}
function jump(n){t=n;state(false);update()}
function tick(now){
 if(playing){t=Math.min(34,t+Math.min(.1,(now-last)/1000));if(t>=34)state(false);update()}
 last=now
 if(dirty){gl.render(scene,cam);dirty=false}
 requestAnimationFrame(tick)
}
let last=0
new GLTFLoader().load('unsent.glb',({scene:model,animations})=>{
 model.traverse(o=>{
 if(o.isLight)o.visible=false
 if(!o.isMesh)return
 o.castShadow=o.receiveShadow=true
 if(o.name.includes('倚墙花枝')){branch=o;o.material=o.material.clone()}
 if(o.material.name==='Amber')bulb=o.material
 finish(o)
 })
 poet=model.getObjectByName('poet')
 walker=model.getObjectByName('过场_walk')
 writer=model.getObjectByName('writer')
 brush=model.children.find(o=>o.name.includes('Brush'))
 officers=model.children.filter(o=>o.name.startsWith('official'))
 for(const role of officers)role.traverse(o=>{
  if(!o.isMesh)return
  o.material=o.material.clone();o.material.transparent=true
 })
 fallingFlowers=courtyardPetals(scene,model)
 weather=courtyard(scene,desk,model,texture,halo)
 scene.add(model);mixer=new T.AnimationMixer(model)
 const a=mixer.clipAction(animations[0]);a.play()
 play.onclick=()=>{if(t>=34)t=0;state(!playing)}
 seek.oninput=()=>jump(Number(seek.value))
 document.querySelectorAll('aside button:not(#detail)').forEach((b,i)=>b.onclick=()=>jump(beats[i]))
 view(2);jump(0);requestAnimationFrame(tick)
},undefined,()=>caption.textContent='模型加载失败，请刷新重试')
