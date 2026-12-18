import {frost,snowfall} from './winter.mjs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const $=s=>document.querySelector(s),stage=$('main'),caption=$('p'),play=$('footer button'),seek=$('input')
if(self===top)$('a').hidden=true
const scene=new T.Scene(),cam=new T.PerspectiveCamera(31,1,.001,10)
const gl=new T.WebGLRenderer({antialias:true})
gl.setPixelRatio(Math.min(2,devicePixelRatio))
gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFShadowMap
gl.toneMapping=T.ACESFilmicToneMapping;gl.toneMappingExposure=1.13
stage.prepend(gl.domElement)
const ctrl=new OrbitControls(cam,gl.domElement)
ctrl.minDistance=.055;ctrl.maxDistance=1.8;ctrl.maxPolarAngle=1.55
let following=false,preset=2,dirty=true,t=0,playing=false
function view(i){
 following=false
 const d=Math.max(.735,1.436/cam.aspect)
 cam.position.set(0,...[[.126,d+.1],[Math.max(1.255,1.62/cam.aspect),-.051],[.117+d*.298,.014+d*.955]][i])
 ctrl.target.set(0,i===1?.03:.116,i===1?-.056:.012);ctrl.update();preset=i;dirty=true
}
new ResizeObserver(()=>{cam.aspect=stage.clientWidth/stage.clientHeight;cam.updateProjectionMatrix();gl.setSize(stage.clientWidth,stage.clientHeight);if(preset>=0)view(preset);dirty=true}).observe(stage)
ctrl.addEventListener('start',()=>{preset=-1;following=false});ctrl.addEventListener('change',()=>dirty=true)
document.querySelectorAll('nav button').forEach((b,i)=>b.onclick=()=>view(i))
const V=(...a)=>new T.Vector3(...a),smooth=(a,b)=>T.MathUtils.smoothstep(t,a,b)
const wood=new T.TextureLoader().load('/unsent/fine_grained_wood.jpg',()=>dirty=true)
wood.colorSpace=T.SRGBColorSpace;wood.wrapS=wood.wrapT=T.RepeatWrapping;wood.repeat.set(3,4);wood.anisotropy=8
function place(o,x,y,z,parent=scene){o.position.set(x,y,z);parent.add(o);return o}
const paint=(color,map=null)=>new T.MeshStandardMaterial({color,map,roughness:.74,side:T.DoubleSide})
function part(g,m,...args){const o=place(new T.Mesh(g,m),...args);o.castShadow=o.receiveShadow=!/^(WildGoose|FlightWing)/.test(o.name);return o}
const box=(m,w,h,d,...args)=>part(new T.BoxGeometry(w,h,d),m,...args)
const desk=box(paint(0x8298bb,wood),6,.04,6,0,-.0202,0)
scene.fog=new T.FogExp2(0x9aacca,.32);scene.background=new T.Color(0x253f47)
desk.castShadow=false
wood.repeat.set(11,18)
const rim=place(new T.DirectionalLight(0xe2eeff,1.77),.32,.28,-.45)
const sky=place(new T.HemisphereLight(0xd3e2f9,0x6c6971,1.76),0,1,0)
const sun=place(new T.DirectionalLight(0xfff1df,2.22),.28,.64,.26)
sun.castShadow=true;Object.assign(sun.shadow.camera,{left:-.34,right:.34,top:.34,bottom:-.34,near:.05,far:1.5})
sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.00022;sun.shadow.bias=-.00013;sun.shadow.radius=3
const fill=place(new T.DirectionalLight(0xadc7f0,1.21),.42,.54,.45)
const pool=(x,y,z,r)=>place(new T.PointLight(0xffb354,0,r),x,y,z)
function texture(draw){
 const c=document.createElement('canvas');c.width=c.height=512;draw(c.getContext('2d'))
 const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;return map
}
const glow=texture(c=>{const g=c.createRadialGradient(256,256,0,256,256,256);[1,.42,.14,.062,.022,0].forEach((v,i)=>g.addColorStop(i/5,'rgba(255,154,53,'+v+')'));c.fillStyle=g;c.fillRect(0,0,512,512)})
function halo(x,y,z,r){
 const o=place(new T.Sprite(new T.SpriteMaterial({map:glow,transparent:true,depthWrite:false,blending:T.AdditiveBlending})),x,y,z)
 o.scale.setScalar(r);return o
}
import {courtyard} from './mist.mjs'
import {shore} from './shore.mjs'
import {Reflector} from 'three/addons/objects/Reflector.js'
for(const [x,y,z,r] of [[-.186,.143,.015,.064],[-.122,.143,.015,.064],[-.206,.07,.076,.047],[.315,.041,-.074,.036]]){
 halo(x,y,z,r);pool(x,y,z,r*1.2).intensity=.00135
}
// The stream skirts the right folio without covering the book.
const stream=new T.PlaneGeometry(1,1,1,96)
for(let i=0;i<=96;i++){
 const {left,right,z}=shore(1-i/96)
 for(let j=0;j<2;j++)stream.attributes.position.setXYZ(2*i+j,(j?right:left)/1000,-z/1000,0)
}
const water=new Reflector(stream,{textureWidth:640,textureHeight:512,multisample:0,clipBias:.0002})
water.position.set(0,.001,0);water.rotation.x=-Math.PI/2
const clock={value:0}
water.material.uniforms.tm=clock
water.material.fragmentShader='uniform float tm;\n'+water.material.fragmentShader.replace('vec4 base = texture2DProj( tDiffuse, vUv );',`
 vec2 uv=vUv.xy/vUv.w;
 float ripple=sin(443.*uv.y+sin(uv.y*59.+uv.x*16.)*6.+sin(uv.x*51.+tm)*2.+tm*1.6)+.55*sin(332.*uv.y-tm*2.6+uv.x*21.);
 vec4 base=texture2D(tDiffuse,uv+vec2(.0008,.003)*ripple);
`).replace('blendOverlay( base.rgb, color )','mix(vec3(.041,.072,.11),base.rgb,.47)+.004*ripple')
scene.add(water)
const words=[
 [0,'几年过去，诗名没挣来，家里的米也快吃尽了。'],
 [5,'为了妻儿的衣食，我只得再度东下，'],
 [9,'补一个地方小吏的缺。'],
 [12,'说到底，我对自己的诗，也有些灰心了。'],
 [16.6,'当年同榜的几个人，早已坐到了上头。'],
 [21.3,'如今，其中一个把公文递给我，说了声——'],
 [26,'“有劳。”'],[28.1,'我弯下腰，双手接了。']]
const beats=[3,14.8,21,25.8,28.7,31.8]
const drift=snowfall(scene)
let mixer,weather,writ
function follow(){
 if(!following)return
 const u=smooth(15,25),target=V(writ.position.x-.012,.119-.047*u,.032)
 cam.position.set(target.x+.031,.221-.05*u,.032+Math.max(.209,.289/cam.aspect))
 ctrl.target.copy(target);ctrl.update()
}
$('#detail').onclick=()=>{following=true;preset=-1;follow();dirty=true}
function update(){
 mixer.setTime(Math.min(t,31.99999));weather(t);drift(t);clock.value=t
 const dusk=smooth(8,32)
 sun.intensity=2.03-.84*dusk
 sky.color.set(0xd3e2f9).lerp(new T.Color(0x90a8ca),dusk)
 follow()
 caption.textContent=words.findLast(([s])=>s<=t)[1]
 seek.value=t;$('output').textContent=t.toFixed(1)+' / 32 秒'
 const beat=[0,12,16,24.5,27.5,30].findLastIndex(v=>v<=t)
 document.querySelectorAll('aside button:not(#detail)').forEach((b,i)=>b.classList.toggle('on',beat===i))
 dirty=true
}
function state(run){playing=run;play.textContent=run?'暂停':t>=32?'重播':'播放'}
function jump(v){t=v;state(false);update()}
let last=0
function tick(now){
 if(playing){t=Math.min(32,t+Math.min(.15,(now-last)/1000));update();if(t>=32)state(false)}
 last=now
 if(dirty){gl.render(scene,cam);dirty=false}
 requestAnimationFrame(tick)
}
new GLTFLoader().load('eastbound.glb',({scene:model,animations})=>{
 model.traverse(o=>{
  if(!o.isMesh)return
  frost(o)
  o.castShadow=o.receiveShadow=!/^(WildGoose|FlightWing)/.test(o.name)
  if(o.material.name.includes('绢芯'))o.material.emissiveIntensity=2.8
 })
 scene.add(model);writ=model.getObjectByName('Writ')
 weather=courtyard(scene,desk,model,texture,halo)
 mixer=new T.AnimationMixer(model);mixer.clipAction(animations[0]).play()
 play.onclick=()=>{if(t>=32)t=0;state(!playing)}
 seek.oninput=()=>jump(Number(seek.value))
 document.querySelectorAll('aside button:not(#detail)').forEach((b,i)=>b.onclick=()=>jump(beats[i]))
 view(2);jump(0);requestAnimationFrame(tick)
},undefined,e=>{console.error(e);caption.textContent='模型加载失败，请刷新重试'})
