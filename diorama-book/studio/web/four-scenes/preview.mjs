import {fourPerformers} from './performers.mjs';
import {narrative} from './sequence.mjs';
import {trail} from './walk.mjs';
import {chapters} from './sequence.mjs';
import {atmosphere} from './dream.mjs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=s=>document.querySelector(s),canvas=$('canvas'),host=$('main');
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFShadowMap;renderer.shadowMap.autoUpdate=false;
const scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.005,18);
scene.background=new T.Color(0x321c14);
const controls=new OrbitControls(cam,canvas);
const S=.345,C=Math.sqrt(1-S*S),unit=.5/1500,front=new T.Vector3(0,S,C);
controls.minZoom=.68;controls.maxZoom=10;controls.maxPolarAngle=Math.PI*.5;
const views=[[768,268,0,1],[114,505,213,1.77],[404,99,384,2.32],[1068,-4,475,2.17],[1310,446,260,1.58],[724,190,344,2.65],[682,541,165,3.68],[114,362,340,4.18]];
let mode='build',focus=0;

const dream={value:1};
const update=atmosphere(scene,unit,dream);
let elapsed=0,last=0,fold,storyTime=null,held=false;
const play=$('#story'),foot=$('#foot'),hint=foot.textContent;
const stops=[0,6.8,14.6,22.8,29.25],titles=['提箱离家','同榜中第','初任江南尉','归家递帽','四景全展'];
let libraryCast,stage,storyClock=Infinity,follow=false,routeView,walking=false,travel=0;
const seek=$('#seek'),captions=$('#captions');
function renderStory(t){
 travel=Math.min(44,t);
 const state=routeView.step(travel);
 libraryCast?.sync(travel);
 storyClock=stage(travel);renderer.shadowMap.needsUpdate=true;
 if(follow){
   const k=T.MathUtils.smootherstep(travel,0,1.4);
   const p=state.target;
   const ahead=(a,b,c)=>T.MathUtils.smootherstep(t,a,b)*(1-T.MathUtils.smootherstep(t,b,c));
   const left=ahead(4,7,10.75),right=ahead(16,20.6,24.3),home=ahead(28,32.3,36.8);
   const x=p.x-60*left+205*right+155*home+71*T.MathUtils.smootherstep(t,35,37);
   const y=p.y+98+95*left+40*right-35*home;
   controls.target.set((x-768)*unit*k,T.MathUtils.lerp(260,y,k)*unit,p.z*unit*k);
   cam.position.copy(controls.target).addScaledVector(front,1.6);
   cam.zoom=.99+k*(1.57-.83*Math.max(left,right,home)+.59*T.MathUtils.smootherstep(t,36,39));
   cam.updateProjectionMatrix();controls.update()
 }
 captions.hidden=!state.info;captions.textContent=state.info;
 seek.value=travel;$('#time').textContent=Math.floor(travel)+' / 44 秒';
 if(state.done){walking=false;held=false;indicate()}
 draw()
}
seek.oninput=()=>{
 const t=+seek.value;finish();follow=true;routeView.root.visible=true;
 walking=true;held=true;$("#walk").textContent="↻ 重播剧情";indicate();renderStory(t)
};
function routeMode(on){
 if(!routeView)return;
 routeView.root.visible=on;
 if(!on){stage(Infinity);storyClock=Infinity;captions.hidden=true;seek.value=0;$('#time').textContent='0 / 44 秒';walking=false;held=false;travel=0;routeView.step(0);libraryCast?.sync(0);$('#walk').textContent='▶ 播放剧情';indicate()}
 draw()
}
$('#walk').onclick=()=>{
 finish();goto(0);follow=true;routeMode(true);walking=true;travel=0;held=false;last=performance.now();indicate();
 $('#walk').textContent='↻ 重播剧情';renderStory(0)
};
controls.addEventListener('start',()=>follow=false);
function finish(){
 follow=false;
 if(storyTime===null)return;
 seek.disabled=false;$("#time").textContent="0 / 44 秒";storyTime=null;held=false;fold(Infinity);renderer.shadowMap.needsUpdate=true;
 controls.enabled=true;play.textContent='↻ 重播榫卯搭建';indicate();goto(0)
}
function frame(t){
 if(t>=32){finish();return}
 if(fold(t))renderer.shadowMap.needsUpdate=true;
 const j=stops.findLastIndex(v=>t>=v),idx=j===4?0:j+1;
 const keys=[
  [0,768,268,.99],[1.85,190,453,1.49],[4.65,190,453,1.53],
  [6.6,398,407,1.29],[9.3,410,108,1.59],[12.8,410,108,1.68],
  [14.65,709,181,1.48],[17.45,1068,50,1.56],[20.7,1068,50,1.6],
  [22.8,974,292,1.28],[25.65,1275,421,1.42],[29.25,1275,421,1.53],[32,768,268,.99]
 ];
 const n=keys.findLastIndex(q=>q[0]<=t),a=keys[n],b=keys[n+1];
 const mix=i=>T.MathUtils.lerp(a[i],b[i],T.MathUtils.smootherstep(t,a[0],b[0]));
 controls.target.set((mix(1)-768)*unit,(512-mix(2))*unit/C,0);
 cam.position.copy(controls.target).addScaledVector(front,1.6);
 cam.zoom=mix(3);
 cam.updateProjectionMatrix();controls.update();
 [...$('#views').children].forEach((b,i)=>b.classList.toggle('active',i===idx));
 $("#time").textContent=Math.floor(t)+" / 32 秒";
 draw()
}
play.onclick=()=>{
 if(!fold)return;
 seek.disabled=true;routeMode(false);fold(Infinity);goto(0);controls.enabled=false;storyTime=0;held=false;last=performance.now();
 play.textContent='↻ 从头演示';indicate();frame(0)
};
for(const item of document.querySelectorAll('[data-mode],#views button,#front,#top,#reset,#plus,#minus'))item.addEventListener('click',finish,true);
canvas.addEventListener('dblclick',finish,true);
document.addEventListener('visibilitychange',()=>last=performance.now());

const reduce=matchMedia('(prefers-reduced-motion: reduce)');
let frozen=reduce.matches;
const pause=$('#motion');
function indicate(){if(walking||storyTime!==null){pause.disabled=false;pause.textContent=held?'继续':'暂停';return}pause.textContent=frozen?'播放':'暂停';pause.disabled=!dream.value}
indicate();
pause.onclick=()=>{if(walking||storyTime!==null){held=!held;last=performance.now()}else frozen=!frozen;indicate()};
$('#dream').onclick=e=>{
 dream.value=1-dream.value;e.currentTarget.classList.toggle('active',!!dream.value);
 e.currentTarget.setAttribute('aria-pressed',String(!!dream.value));indicate();draw()
};
function tick(now){
 if(mode==='build'&&!document.hidden&&now-last>=32){
  const dt=Math.min(.2,(now-last)/1000);last=now;
  if(walking){
    if(!held){
      travel+=dt;if(!frozen)elapsed+=dt;
      renderStory(travel)
    }
  }else if(storyTime!==null){
    if(!held){if(!frozen)elapsed+=dt;storyTime+=dt;frame(storyTime)}
  }else if(dream.value&&!frozen){elapsed+=dt;draw()}
 }
 requestAnimationFrame(tick)
}
function draw(){
 update(elapsed,cam,storyTime??storyClock);
 

 renderer.render(scene,cam)
}
function resize(){
 const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;
 const width=Math.max(2160,1450*w/h)*unit;
 cam.left=-width/2;cam.right=width/2;cam.top=width*h/(2*w);cam.bottom=-cam.top;
 cam.updateProjectionMatrix();renderer.setSize(w,h,false);draw()
}
function goto(i,top=false){
 focus=i;const [x,y,height,zoom]=views[i];
 controls.target.set((x-768)*unit,height*unit,top?0:(y-512+height*C)*unit/S);
 cam.position.copy(controls.target).addScaledVector(top?new T.Vector3(0,1,.001):front,1.6);
 cam.zoom=top?.63:(mode==="build"&&!i?.99:zoom);cam.updateProjectionMatrix();controls.update();draw();
 [...$('#views').children].forEach((b,j)=>b.classList.toggle('active',j===i))
}
function choose(next){
 seek.disabled=next!=="build";if(next!=="build")routeMode(false);
 mode=next;$('#ref').src=mode==='ref'?'reference.png':'clean.png';
 $('#ref').style.display=mode==='build'?'none':'block';
 $('#tools').style.display=mode==='build'?'flex':'none';
 document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('active',b.dataset.mode===mode));
 draw()
}
controls.addEventListener('change',draw);
new ResizeObserver(resize).observe(host);resize();goto(0);
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{choose(b.dataset.mode);if(mode!=="ref")goto(focus)});
[...$('#views').children].forEach((b,i)=>b.onclick=()=>{if(mode!=='build')choose('build');goto(i)});
$('#front').onclick=()=>{goto(0);controls.target.set(0,301*unit,0);cam.position.copy(controls.target).add(new T.Vector3(0,.228,1.6));controls.update();draw()};
$('#reset').onclick=()=>goto(0);$('#top').onclick=()=>goto(0,true);
for(const id of ['plus','minus'])$('#'+id).onclick=()=>{cam.zoom=T.MathUtils.clamp(cam.zoom*(id==='plus'?1.3:1/1.3),.68,10);cam.updateProjectionMatrix();draw()};
canvas.ondblclick=()=>goto(0);
const sun=new T.DirectionalLight(0xffe2b8,2.95);
sun.position.set(-.5,.58,.33);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-.54,right:.54,bottom:-.52,top:.52,near:.01,far:2});
sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.00038;sun.shadow.bias=-.0002;
scene.add(sun,new T.HemisphereLight(0xffebd5,0xffc195,1.75));
const rim=new T.DirectionalLight(0xffad5f,2.55);rim.position.set(.6,.45,-.8);scene.add(rim);
for(const [x,h,z] of [[1256,375,624],[1119,515,-42],[419,361,-60]]){
 const light=new T.PointLight(0xff9839,.006,.115,2);
 light.position.set((x-768)*unit,h*unit,z*unit);scene.add(light)
}
const intensity={value:1}, papers=new Set();
$('#pulp input').oninput=e=>{
 intensity.value=e.target.valueAsNumber/100;
 $('#pulp output').textContent=e.target.value+'%';
 for(const m of papers)m.normalScale.setScalar(.81*intensity.value);
 draw();
};
function applyPulp(m){
 if(papers.has(m))return;
 papers.add(m);
 for(const tex of [m.map,m.normalMap,m.roughnessMap])tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
 m.normalScale.setScalar(.81*intensity.value);
 m.customProgramCacheKey=()=>'pulp-v5';
 m.onBeforeCompile=shader=>{
   shader.uniforms.pulpAmount=intensity;
   shader.uniforms.dream=dream;
   shader.vertexShader='varying vec3 worldPaper;\n'+shader.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nworldPaper=(modelMatrix*vec4(transformed,1.)).xyz;');
   shader.fragmentShader='varying vec3 worldPaper;uniform float dream;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
      float farWash=smoothstep(.028,.26,-worldPaper.z);
      float edgeLight=pow(1.-abs(dot(normal,vec3(0.,0.,1.))),3.);
      vec3 warmth=vec3(1.,.58,.25);
      outgoingLight=mix(outgoingLight,warmth,dream*(.14*farWash+.009));
      outgoingLight+=dream*(.05*edgeLight+.014)*warmth;
      #include <opaque_fragment>
   `);
   shader.fragmentShader='uniform float pulpAmount;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
    vec3 fibers=texture2D(map,vMapUv).rgb;
    vec3 pulp=vec3(1.)+(fibers-vec3(.793,.779,.748))*1.19;
    diffuseColor.rgb*=max(vec3(.14),mix(vec3(1.),pulp,pulpAmount));
   `).replace('#include <roughnessmap_fragment>',`
    #include <roughnessmap_fragment>
    roughnessFactor=mix(.93,roughnessFactor,min(1.,pulpAmount));
   `);
 };
}
function paper(m,desk=false){
 m.customProgramCacheKey=()=>desk?'walnut':'paper';
 m.onBeforeCompile=s=>{

   s.vertexShader='varying vec3 wp;\n'+s.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nwp=(modelMatrix*vec4(transformed,1.)).xyz;');
   s.fragmentShader=`varying vec3 wp;
   float grain(vec2 p){return fract(sin(dot(floor(p),vec2(127.1,311.7)))*43758.5453);}
   `+s.fragmentShader.replace('#include <opaque_fragment>',`

   vec2 paperXY=vec2(wp.x+wp.y,wp.z+wp.y);
   float patina=grain(paperXY*1550.)*.12+grain(paperXY*577.)*.06+.91;
   outgoingLight*=patina;
   ${desk?'outgoingLight*=.82+.07*sin(wp.z*204.+2.*sin(wp.x*32.))+.1*grain(wp.xz*vec2(39.,2200.));':''}
   #include <opaque_fragment>`);
 }
}
async function init(){
 const glb=await new GLTFLoader().loadAsync('chang-an.glb?cast12b');

 const desk=new T.Mesh(new T.PlaneGeometry(40,40),new T.MeshStandardMaterial({color:0x3d2016,roughness:.91}));
 desk.rotation.x=-Math.PI/2;desk.position.y=-.0302;desk.receiveShadow=true;paper(desk.material,true);
 scene.add(desk,glb.scene);glb.scene.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;applyPulp(o.material)}});
 const li=await new GLTFLoader().loadAsync('cast.glb');routeView=trail(scene,unit,li,glb.scene);
 libraryCast=await fourPerformers(routeView.root);
 $('#walk').disabled=false;
 stage=narrative(glb.scene);seek.disabled=false;
 fold=chapters(glb.scene);routeView.step(0);play.disabled=false;renderer.shadowMap.needsUpdate=true;draw();$('#status').hidden=true;requestAnimationFrame(tick)
 const at=new URLSearchParams(location.search).get('t');
 if(at!==null&&Number.isFinite(+at)){seek.value=at;seek.oninput()}
}
init().catch(e=>{$('#status').textContent=e.message;console.error(e)})
