import {viewTools} from '../view-tools.mjs'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {landscapeScene} from './landscape.mjs'

import {makeWater,falling} from './water.mjs'
export function mountWater(el,index,paths,capture=false){
 const $=x=>el.querySelector(x),V=T.Vector3
 let s,mode,sun,water,paused=false,time={value:0},fall,gone=false
 const {min,max}=Math
 el.innerHTML='<div class="mesh-tools"><button class="pause">暂停水流</button><button class="near">水面近景</button><span class="spacer"></span><small>拖动环视 · 滚轮缩放</small></div><div class="surface" style="height:clamp(350px,56vh,740px)"><canvas></canvas>'+viewTools+'<span class="mesh-status">载入水景…</span></div>'
const r=new T.WebGLRenderer({canvas:$('canvas'),antialias:true,preserveDrawingBuffer:capture})
r.setPixelRatio(Math.min(1.4,devicePixelRatio));r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.05
r.shadowMap.enabled=true;r.shadowMap.autoUpdate=false;r.shadowMap.type=T.PCFShadowMap
const cam=new T.PerspectiveCamera(47,1,.04,380),ctl=new OrbitControls(cam,r.domElement)
ctl.enableDamping=true;ctl.maxPolarAngle=1.53;ctl.minDistance=1;ctl.enablePan=true
const buf=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,depthTexture:new T.DepthTexture(1,1)})
const mirror=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),eye=cam.clone()
function resize(){const innerWidth=Math.max(2,$(".surface").clientWidth),innerHeight=Math.max(2,$(".surface").clientHeight);dirty=true;r.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix();buf.setSize(r.domElement.width,r.domElement.height);mirror.setSize(Math.floor(innerWidth*.84),Math.floor(innerHeight*.84))}
const observer=new ResizeObserver(resize);observer.observe($(".surface"))
const tex={},loader=new T.TextureLoader()
async function load(){
 await Promise.all(['mossy_rock','rock_surface','forest_ground_04','river_small_rocks'].map(async(k,i)=>{
 let [map,normalMap]=await Promise.all(['Diffuse','nor_gl'].map(async t=>{
 const x=await loader.loadAsync(paths[k+'_'+t]);x.wrapS=x.wrapT=T.RepeatWrapping;x.anisotropy=4;return x}))
 map.colorSpace=T.SRGBColorSpace;tex[i]={map,normalMap}
 }))
 if(gone){clearTextures();return}resize();choose(index);$('.mesh-status').remove();r.setAnimationLoop(draw)
}
const views=[
 [[.12,1.87,7.8,-.17,.04,.31],[.44,.61,4.12,.68,.06,1.38]],
 [[.65,3.17,8.74,0,2.44,-2],[2.28,1.01,2.17,.18,.64,-1.68]],
 [[-.9,2.14,17.9,0,.29,-9],[-.71,.55,15.3,1.57,.03,5.9]]]
function reset(i=0){
 ctl.enableDamping=false;ctl.update();ctl.enableDamping=true;
 const p=views[mode][i];cam.position.set(...p);ctl.target.set(...p.slice(3));ctl.update()
}
function choose(i){
 if(s){s.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});s.clear()}
 mode=i;s=new T.Scene()
 s.fog=new T.FogExp2(0xc6d8da,i===2?.0108:.029)
 const sky=new T.Mesh(new T.SphereGeometry(280,48,24),new T.ShaderMaterial({side:T.BackSide,
 vertexShader:'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 v;void main(){vec3 d=normalize(v);float h=smoothstep(0.,.61,d.y);vec3 c=mix(vec3(.83,.87,.88),vec3(.14,.39,.63),h);
 float q=max(0.,dot(d,normalize(vec3(-.45,.29,-1.))));c+=vec3(1.,.75,.41)*(.68*pow(q,15.)+3.*pow(q,270.)+13.*pow(q,6200.));gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`}));s.add(sky)
 s.add(new T.HemisphereLight(0xe1f2ff,0xacb58c,1.31))
 sun=new T.DirectionalLight(0xffe3ad,3.22);sun.position.set(-9,13,mode===1?6:-4);sun.castShadow=true
 let l=i===2?29:13;Object.assign(sun.shadow.camera,{left:-l,right:l,bottom:-l,top:l,near:.1,far:58});sun.shadow.camera.updateProjectionMatrix();sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00023;sun.shadow.normalBias=.017
 s.add(sun);const obstacles=landscapeScene(s,mode,tex)
 water=makeWater(i,time,buf,mirror,obstacles);s.add(water)
 fall=i===1?falling(s,time):null
 r.shadowMap.needsUpdate=true;ctl.maxDistance=[14,16,54][i];reset()
}
$('[data-op=reset]').onclick=()=>reset()
for(const button of el.querySelectorAll('[data-view]'))button.onclick=()=>{
 reset()
 const top=button.dataset.view==='top'
 const distance=cam.position.distanceTo(ctl.target)
 const direction=top?new V(0,1,.002):new V(0,.11,1)
 cam.position.copy(ctl.target).addScaledVector(direction.normalize(),distance)
 ctl.update()
}
$('.near').onclick=()=>reset(1)
$('.pause').onclick=e=>{paused=!paused;e.target.textContent=paused?'继续播放':'暂停水流'}
let last=0,prior=new T.Matrix4(),dirty=true
function draw(t){
 if(!paused)time.value+=Math.min(.08,(t-last)*.001);last=t
 ctl.update();if(cam.position.y<.16){cam.position.y=.16;cam.lookAt(ctl.target)}
 cam.updateMatrixWorld()
 let change=!prior.equals(cam.matrixWorld)||dirty||r.shadowMap.needsUpdate||cam.aspect!==eye.aspect
 if(paused&&!change)return
 prior.copy(cam.matrixWorld);dirty=false
 if(change||fall){
 water.visible=false
 eye.copy(cam);eye.position.y*=-1;eye.up.set(0,-1,0)
 const d=cam.getWorldDirection(new V());d.y*=-1;eye.lookAt(d.add(eye.position));eye.updateMatrixWorld()
 const mat=water.material.uniforms.reflectVP.value;mat.multiplyMatrices(eye.projectionMatrix,eye.matrixWorldInverse)
 r.clippingPlanes=[new T.Plane(new V(0,1,0),.005)]
 r.setRenderTarget(mirror);r.render(s,eye);r.clippingPlanes=[]
 if(fall)fall.visible=false;r.setRenderTarget(buf);r.render(s,cam);if(fall)fall.visible=true;r.setRenderTarget(null)
 water.visible=true
 }
 r.render(s,cam)
}
function clearTextures(){for(const pair of Object.values(tex))for(const map of Object.values(pair))map.dispose()}
load().catch(e=>{if(!gone && $('.mesh-status'))$('.mesh-status').textContent='载入失败 · '+e.message})
return ()=>{gone=true;r.setAnimationLoop(null);observer.disconnect();ctl.dispose();s?.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});sun?.shadow.dispose();clearTextures();buf.dispose();mirror.dispose();r.dispose()}
}
