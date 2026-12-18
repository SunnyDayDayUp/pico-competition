import {mindPanel,newSeed} from './mind.js';
import {shareControls} from './share.js';
import {prepareLids,contactMark,drawContact} from './reaction.js';

import * as T from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {issue, frame, joints} from "../../../build/park/js/park.mjs";

const reviewMode=()=>['#compare','#compare-mount','#compare-sprint','#compare-pet','#compare-up','#compare-down'].includes(location.hash);
// esbuild replaces __SHARE__ at compile time. Dynamic imports under
// the disabled branch must not include reference footage or recording tools.
const reviewing=!__SHARE__ && reviewMode();
if(!__SHARE__)window.addEventListener('hashchange',()=>{if(reviewing!==reviewMode())location.reload()});
const $=id=>document.getElementById(id), V=T.Vector3;
const paths={
  paw:'<g fill="currentColor" stroke="none"><ellipse cx="4" cy="10" rx="2.3" ry="3.1" transform="rotate(-24 4 10)"/><ellipse cx="9.1" cy="5.3" rx="2.25" ry="3.4"/><ellipse cx="15.4" cy="5.3" rx="2.25" ry="3.4"/><ellipse cx="20.4" cy="10" rx="2.24" ry="3" transform="rotate(24 20 10)"/><path d="M7 13C9 9 15 9 17 13Q24 21 17 22L12 21 7 22Q0 21 7 13"/></g>',
  focus:'<path d="M3 8V4h5m8 0h5v4m0 8v4h-5M8 20H3v-4"/><circle cx="12" cy="12" r="4"/>',
  eye:'<path d="M2 12Q12-4 22 12 12 28 2 12Z"/><circle cx="12" cy="12" r="3"/>',
  map:'<path d="M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2ZM9 3v15m6-12v15"/>',
  reset:'<path d="M4 11a8 8 0 1 1 1.7 6M4 5v6h6"/>',
  pause:'<path stroke-width="3.3" d="M8 5v14m8-14v14"/>',play:'<path d="M7 4v16l12-8Z"/>',
  full:'<path d="M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5"/>',
  ball:'<circle cx="12" cy="12" r="9"/><path d="M4 8q9 0 12-4M8 20q1-7 12-5"/>',
  pat:'<path d="M4 19q8 4 16 0M8 15l-3-4q-1-2 1-2l3 2V4a1.4 1.4 0 0 1 2.8 0v5-3a1.4 1.4 0 0 1 2.8 0v3-2a1.4 1.4 0 0 1 2.8 0v2a1.4 1.4 0 0 1 2.8 0v2q0 5-5 5h-3q-3 0-4-1Z"/>',
  heart:'<path d="M12 21C9 18 1 13 2 8c1-6 8-6 10-1 2-5 9-5 10 1 1 5-7 10-10 13Z"/>',
  swat:'<path d="M3 17Q13 16 21 5M7 21Q15 19 21 12M4 3l2 4M2 10l3 .5M11 4l-1 3"/>',
  stop:'<path d="M5 12V6a1.8 1.8 0 0 1 3.6 0v5-7a1.8 1.8 0 0 1 3.6 0v7-6a1.8 1.8 0 0 1 3.6 0v7-4.2a1.8 1.8 0 0 1 3.6 0V15c0 8-9 9-12.2 5l-5-7c-1-2 1-3 3-1L8 15"/>',
  call:'<path d="M19 4v8h-5a6 6 0 1 1-6-6h11Zm-8 0v3M8 12h.1M4 2l1 2M14 16l5-1m-4 4 3 2"/>',
  jump:'<path d="M2.5 17Q9-4 19 10m0-5 .8 6-6 .7M11 21v-5h11v5Z"/>',
  sniff:'<path d="M4 11c0-4 3-7 7-7s7 3 7 6c0 4-2 5-4 5h-3l-3 3M8 9h.01M2.5 14c1.7.2 3.1-.4 4-1.4M13 19q5-2 8 0m-4-4 4-2"/>',
  dash:'<path d="M1.5 8h6M3 12h2m-3 4h5m5-12 9 8-9 8m-5-4 4.5-4L7 8"/>',
  run:'<path d="M2 7h6M1 11h4m-2 4h3m2 6 4-6-2-4 4-4 3 4h5m-10 4 5 1 1 5"/><circle cx="17" cy="4" r="2"/>'
};
const icon=id=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+paths[id]+'</svg>';
document.querySelectorAll('[data-icon]').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.icon)));
const buttons=Array.from(document.querySelectorAll('[data-cmd]'));
const states={PLACE:'前往拍地处',SETTLE:'等你摸摸',INVITE:'邀请玩耍',SPRINT:'快速跑步',DAZED:'呆住了',SNIFF:'低头嗅闻',REST:'休息',GO:'前往目标',ROAM:'自由奔跑',RECALL:'跑回身边',FETCH:'追球',PICK:'叼球',RELEASE:'放下小球',RETURN:'叼球回来',APPROACH:'准备起跳',UP:'跃上木台',PERCH:'站上木台',DOWN:'跳下木台',GREET:'摇尾巴'};
const actionTask={PLACE:'PAT',SETTLE:'PAT',SPRINT:'SPRINT',DAZED:'SWAT',SNIFF:'SNIFF',ROAM:'EXPLORE',FETCH:'FETCH',PICK:'FETCH',RELEASE:'FETCH',RETURN:'FETCH',RECALL:'CALL',APPROACH:'MOUNT',UP:'MOUNT',PERCH:'MOUNT',DOWN:'MOUNT',REST:'WAIT',GREET:'PET'};
const canvas=$('view');
const scene=new T.Scene();
const camera=new T.PerspectiveCamera(44,1,.018,108);
const orbit=new OrbitControls(camera,canvas);
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));
scene.background=new T.Color('#bddff5');
scene.fog=new T.FogExp2(0xd9ebee,.019);
orbit.enablePan=false; orbit.maxPolarAngle=Math.PI*.49; orbit.minDistance=.72;orbit.maxDistance=9;
orbit.enableDamping=true;orbit.dampingFactor=.16;orbit.rotateSpeed=.54;
const sky=new T.HemisphereLight(0xfff8e6,0xb5c8bd,1.65);
const sun=new T.DirectionalLight(0xfff0cf,2.17);
sun.position.set(-6,11,6);
sun.castShadow=true;
Object.assign(sun.shadow.camera,{left:-12,right:12,top:11,bottom:-11,near:.01,far:35});
sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.016;sun.shadow.bias=-.00016;sun.shadow.radius=2;
const fill=new T.DirectionalLight(0xdfedff,.69);fill.position.set(4,4,-8);
scene.add(sun,sky,fill);
let mode='follow',aim=false,paused=false,controlsReady=false;
if(__SHARE__){
  issue('AUTONOMY',7319,NaN);
}else if(!reviewing){
  const query=new URLSearchParams(location.search);
  const seed=Number(query.get('seed'));
  if(!(seed && issue('AUTONOMY',seed,NaN)))issue('RESET',newSeed(),NaN);
}
let panel;
let state=frame(0),heading=0,tilt=.36,notice='',noticeUntil=0,viewportDirty=true;
let slow=false,replay;
let singleStep=false;
const held=new Set();
function toggleSlow(){
  slow=!slow;
  mark($('slow'),slow);
  $('slow').textContent=slow?'¼×':'1×';
  hint(slow?'四分之一速度 · 空格暂停 · 句号逐帧':'正常速度');
}
function stepPose(){
  if(paused && !replay.latest){replay.step(1);return}
  if(paused)togglePause(false);
  singleStep=true;
}
const mapCanvas=$('map'),m=mapCanvas.getContext('2d');
const point=new V(),ray=new T.Raycaster();
const glow=new T.Mesh(new T.RingGeometry(.134,.168,40),new T.MeshBasicMaterial({color:0xfffdd3,side:T.DoubleSide}));
glow.rotation.x=-Math.PI*.5;glow.visible=false;scene.add(glow);
let glowAge=10;
const floor=new T.Plane(new V(0,1,0),0),deck=new T.Plane(new V(0,1,0),-.45);
const deckAt=(x,z)=>Math.abs(x+4.95)<=1.15 && Math.abs(z+1.52)<=.8;
function spot(x,z){
  glowAge=0;glow.position.set(x,deckAt(x,z)?.46:.019,z);
}
function mark(el,on){el.setAttribute('aria-pressed',String(on))}
function hint(msg){notice=msg;noticeUntil=performance.now()+2050}
function resize(){
  const w=innerWidth,h=innerHeight;
  renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();viewportDirty=true;
}
function setCamera(which){
  previousTap=null;mode=which;
  if(__SHARE__)document.body.classList.toggle('walking',mode==='walk');
  document.querySelectorAll('[data-view]').forEach(b=>mark(b,b.dataset.view===mode));
  orbit.enabled=mode==='follow';orbit.enableDamping=false;
  if(mode==='follow'){
    orbit.target.set(state[0],.315,state[2]);
    camera.position.copy(orbit.target).add(new V(-.84,.61,1.52).multiplyScalar(camera.aspect<.9?1.42:1.06));
    orbit.update();
  }
  if(mode==='walk'){heading=0;tilt=.36}
  orbit.enableDamping=true;viewportDirty=true;
}
function togglePause(on){
  if(paused===on || replay.busy())return;
  paused=on;
  held.clear();
  document.body.classList.toggle('replaying',on);
  if(on){
    aimAt(false);
    replay.open();
  }else{
    replay.close();
  }
  viewportDirty=true;
  $('pause').innerHTML=icon(paused?'play':'pause');
  $('pause').setAttribute('aria-label',paused?'继续':'暂停');
  $('pause').title=paused?'从原暂停点继续 · 空格':'暂停并回看最近 10 秒 · 空格';
}
let previousTap=null;
function aimAt(on){
  previousTap=null;
  aim=on;document.body.classList.toggle('aim',!!aim);
}
function changeMode(which,seed){
  if(!controlsReady||(!__SHARE__ && replay.busy()))return;
  // Temporary commands finish in place. Explicit seed runs and the demo
  // always start at the entrance with a clean replay buffer.
  if(which==='manual'){send('WAIT');return}
  if(which==='autonomy' && state[27].mode==='manual'){
    send('RESUME_AI');hint('小柴继续自主行动');return;
  }
  send(which==='demo'?'RESET':'AUTONOMY',seed);
}
function send(cmd,x=NaN,z=NaN){
  if(!controlsReady)return;
  if(!__SHARE__)togglePause(false);
  if((cmd==='FETCH'||cmd==='PAT') && !Number.isFinite(x)){aimAt(aim===cmd?false:cmd);noticeUntil=0;return}
  aimAt(false);
  if(!issue(cmd,x,z,cmd==='AUTONOMY'?panel.initial:null)){hint('这里空间不够，换个位置试试');return}
  state=frame(0);
  viewportDirty=true;
  if(cmd==='RESET'||cmd==='AUTONOMY'){
    held.clear();glowAge=10;setCamera('follow');
    if(__SHARE__){
      hint(cmd==='AUTONOMY'?'小柴开始自己逛公园了':'看看小柴的拿手好戏');
    }else{
      replay.reset(state);
      hint(cmd==='AUTONOMY'?'自主行动 · 种子 '+state[27].seed:'已回到入口 · 固定演示');
    }
  }
  if((cmd==='GO'||cmd==='FETCH') && state[21].length){
    const path=state[21];spot(path[path.length-2],path[path.length-1]);
  }
  if(cmd==='PAT'){
    spot(x,z);
    hint(state[5]==='PLACE'?'拍了拍这里 · 小柴来了':'记住了，等小柴做完当前动作');
  }else if(!['PET','GO','FETCH'].includes(cmd)){
    glowAge=10;
  }
  if(cmd==='WAIT')noticeUntil=0;
  if(cmd==='SWAT'){
    viewportDirty=true;
    glowAge=10;
    noticeUntil=0;
  }
  if(cmd==='SPRINT')hint('直线快跑 · 自动选择空地');
  if(cmd==='SNIFF')hint(__SHARE__?'闻闻附近的气味':'低头闻闻 · N 键');
  if(cmd==='PET'){hint('摸摸头 · 眯起眼睛，展开飞机耳')}
  if(cmd==='CALL')spot(state[16],state[17]);
}
function selectPoint(x,z,e){
  if(Math.abs(x)>10||Math.abs(z)>5){hint('请选择围栏内的位置');return}
  if(aim){send(aim,x,z);return}
  const p=previousTap, now=performance.now();
  // Use both screen and world coordinates: following a moving dog can
  // change the ground under the pointer between taps.
  if(p && now-p.at<=390 && p.surface===e.currentTarget &&
      Math.hypot(e.clientX-p.px,e.clientY-p.py)<=24 && Math.hypot(p.x-x,p.z-z)<.43){
    send('PAT',p.x,p.z);
    return;
  }
  send('GO',x,z);
  previousTap={x,z,at:now,px:e.clientX,py:e.clientY,surface:e.currentTarget};
}
function cameraStep(dt){
  const [x,height,z]=state;
  if(mode==='follow'){
    const focus=new V(x,.30+Math.min(height*.78,.48),z);
    const shift=focus.sub(orbit.target).multiplyScalar(1-Math.exp(-dt*11));
    camera.position.add(shift);orbit.target.add(shift);orbit.update();
    // Keep sight of the dog if the orbit goes behind the perimeter fence.
    if(Math.abs(camera.position.z)>4.88 || Math.abs(camera.position.x)>9.87){
      const d=camera.position.distanceTo(orbit.target);
      camera.position.y=Math.max(camera.position.y,1.54+d*.17);
      camera.lookAt(orbit.target);
    }
  } else if(mode==='map'){
    const d=Math.max(17.45,29.15/camera.aspect);
    camera.position.set(0,d*.92,d*.39);camera.lookAt(0,0,0);
  } else {
    const fw=(held.has('KeyW')?1:0)-(held.has('KeyS')?1:0)+(__SHARE__?panel.forward:0);
    const rt=(held.has('KeyD')?1:0)-(held.has('KeyA')?1:0)+(__SHARE__?panel.right:0);
    if(!paused&&(rt||fw)){
      const mult=dt*2.42/Math.max(1,Math.hypot(fw,rt));
      const dx=(rt*Math.cos(heading)+fw*Math.sin(heading))*mult;
      const dz=(rt*Math.sin(heading)-fw*Math.cos(heading))*mult;
      issue('OWNER',state[16]+dx,state[17]+dz);
    }
    camera.position.set(state[16],1.44,state[17]);
    camera.rotation.order='YXZ';camera.rotation.set(-tilt,-heading,0);
  }
}
function drawMap(){
  const x=t=>(t+10)*30,z=t=>(t+5)*30;
  m.clearRect(0,0,600,300);m.fillStyle='#9cb978';m.fillRect(0,0,600,300);
  function rect(px,pz,w,h,col){m.fillStyle=col;m.fillRect(x(px),z(pz),30*w,30*h)}
  function dot(px,pz,r,col,stroke=false){
    m.beginPath();m.arc(x(px),z(pz),r,0,7);m.fillStyle=col;m.fill();
    if(stroke){m.lineWidth=5;m.strokeStyle='#fffcea';m.stroke()}
  }
  rect(-7,2.89,12.65,1.26,'#e8d5ae');rect(-7,4,1.5,1,'#e8d5ae');
  rect(-6.1,-2.32,2.3,1.6,'#aa6c39');rect(-9.55,.94,1.12,1.12,'#fff5d3');
  rect(5.5,1.5,2,1.5,'#bd8154');rect(-2.8,-4.5,1.6,.5,'#8f5c39');rect(4,-4.82,3,.66,'#527948');
  for(const [a,b] of [[-8.5,-3.5],[8,-3.5],[1.5,-4.2]])dot(a,b,29,'#3d7957');
  dot(7.5,-.8,27,'#f5cd6e',true);
  const route=state[21];m.strokeStyle='#ffffee';m.lineWidth=4;
  m.setLineDash([8,7]);m.beginPath();m.moveTo(x(state[0]),z(state[2]));
  for(let i=0;i<route.length;i+=2)m.lineTo(x(route[i]),z(route[i+1]));
  m.stroke();m.setLineDash([]);
  const ai=state[27];
  if(ai.mode==='autonomy' && ai.targetX!=null){
    m.strokeStyle='#ffffff';m.lineWidth=4;m.beginPath();
    m.arc(x(ai.targetX),z(ai.targetZ),13,0,Math.PI*2);m.stroke();
  }
  dot(state[16],state[17],11,'#1c77ab',true);
  if(state[11])dot(state[8],state[10],9,'#ec6b39',true);
  dot(state[0],state[2],14,'#192f26',true);
}
function describe(s){
  if(s[5]==='DOWN'&&s[6]==='Crouch')return '探身下台';
  return ({LieDown:'慢慢卧下',Lie:'卧地等候',Rise:'起身',Watch:'等你摸摸',Flinch:'缩了一下',Dazed:'呆住了',Recover:'缓过神来',Turn:'转身',Crouch:'屈腿蓄力',Land:'落地缓冲',Pet:'享受抚摸'})[s[6]]||states[s[5]];
}
function status(){
  const sample=!__SHARE__&&paused?replay.current().state:state;
  const intent=panel.render(sample[27],paused,sample[5]);
  const action=sample[5]==='GO'&&intent?intent:
    sample[5]==='SPRINT'&&sample[27].reason==='ZOOMIES'?'兴奋折返':describe(sample);
  if(__SHARE__){
    $('state').textContent=action;
  }else{
    $('state').textContent=(paused?'回看 · ':sample[19]?'演示 · ':sample[27].mode==='autonomy'?'自主 · ':'')+action;
    $('meters').textContent=sample[4].toFixed(1)+' m/s';
  }
  if(paused)return;
  const task=state[5];
  const reacting=state[23]>=0;
  const label=state[25]?'下来':'上台';
  if($('mountLabel').textContent!==label)$('mountLabel').textContent=label;
  const current=aim?aim:state[6]==='Pet'?'PET':reacting?'SWAT':task==='GREET'&&state[6]!=='Pet'?null:actionTask[task];
  buttons.forEach(b=>mark(b,current===b.dataset.cmd));
  const help=mode==='walk'?'WASD 走动 · 拖动环视 · 点地面指路':mode==='map'?'点击草地指路 · 点爪印木台跳跃':'单点指路 · 双击拍地 · 拖动环视';
  let tip=state[25]?'台上等候 · 点「下来」返回草地':help;
  if(__SHARE__){
    if(!state[25] && mode==='follow')tip='点小柴摸摸 · 双击地面让它卧下';
    if(mode==='walk')tip=panel.walkHint;
  }else if(state[27].mode==='autonomy'&&mode==='follow')tip='点小柴摸摸 · 点种子调初值 · 等候可接管';
  if(reacting && task!=='DAZED')tip=['PICK','RETURN','RELEASE'].includes(task)?'先把球放下…':'等小柴落地…';
  if(state[6]==='Dazed')tip='一脸无奈，愣在原地…';
  if(task==='PLACE')tip='小柴会到光圈处卧下等你';
  if(task==='SETTLE' && state[6]!=='Rise')tip='点小柴摸摸 · 点别处让它起身';
  if(performance.now()<noticeUntil)tip=notice;
  if(aim==='PAT')tip='点空地或小地图让小柴卧下 · 再点拍地取消';
  if(aim==='FETCH')tip=__SHARE__?'点草地或小地图扔球 · 再点扔球取消':'点草地或小地图扔球 · Esc 取消';
  $('tip').textContent=tip;
  drawMap();
}
function bindings(){
  buttons.forEach(b=>b.onclick=()=>send(b.dataset.cmd));
  document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>setCamera(b.dataset.view));
  if(__SHARE__){
    panel=shareControls(changeMode);
  }else{
    $('slow').onclick=toggleSlow;
    $('pause').onclick=()=>togglePause(!paused);
    panel=mindPanel({change:changeMode,baseline:state[27]});
    $('reset').onclick=()=>{
      panel.close();
      changeMode(state[27].mode==='autonomy'?'restart':'demo',state[27].seed);
    };
  }
  $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  if(!document.fullscreenEnabled)$('full').hidden=true;
  if(!__SHARE__)canvas.addEventListener('wheel',()=>{if(paused)replay.stop()});
  window.addEventListener('blur',()=>held.clear());
  window.addEventListener('keydown',e=>{
    if(e.metaKey || e.ctrlKey || e.altKey)return;
    if(!__SHARE__){
      if(e.target.tagName==='INPUT'||e.target.closest?.('#seedEdit'))return;
      if(replay.busy())return;
      if(paused){
        if(e.code==='ArrowLeft'||e.code==='ArrowRight'||e.code==='Comma'){
          e.preventDefault();replay.step(e.code==='ArrowRight'?1:-1);return;
        }
        if(e.code==='Escape' && replay.marking){replay.clearMark();return}
        if(e.code!=='Space' && e.code!=='Period')return;
      }
      if(e.code==='Space'){e.preventDefault();if(!e.repeat)togglePause(!paused)}
      if(e.code==='KeyL'&&!e.repeat)toggleSlow();
      if(e.code==='Period')stepPose();
    }
    if(e.code==='Escape'){aimAt(false);noticeUntil=0}
    if(e.code==='KeyH'&&!e.repeat&&!e.metaKey&&!e.ctrlKey&&!e.altKey)send('SWAT');
    if(e.code==='KeyN'&&!e.repeat)send('SNIFF');
    if(e.code==='KeyF'&&!e.repeat)send('SPRINT');
    if(e.code==='KeyP'&&!e.repeat)send('PAT');
    if(e.code==='KeyU'&&!e.repeat)send('MOUNT');
    if(e.code==='KeyJ'&&!e.repeat)send('JUMP');
    if(e.code==='KeyR'&&!e.repeat)send('CALL');
    held.add(e.code);
  });
  window.addEventListener('keyup',e=>held.delete(e.code));
  window.addEventListener('resize',resize);
  let down=null;
  canvas.addEventListener('pointerdown',e=>{
    if(!__SHARE__&&paused)replay.stop();
    if(!e.isPrimary){down=null;previousTap=null;return}
    if(e.button===0)down={x:e.clientX,y:e.clientY,h:heading,t:tilt,id:e.pointerId,drag:false};
    if(mode!=='follow')canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!down || down.id!==e.pointerId)return;
    const dx=e.clientX-down.x,dy=e.clientY-down.y;
    if(Math.hypot(dx,dy)>6){down.drag=true;previousTap=null}
    if(!paused && mode==='walk'){heading=down.h-dx*.005;tilt=T.MathUtils.clamp(down.t-dy*.004,-.85,1.39)}
  });
  canvas.addEventListener('pointercancel',()=>{down=null;previousTap=null});
  canvas.addEventListener('pointerup',e=>{
    if(!down||e.pointerId!==down.id)return;
    const active=down;down=null;
    if(active.drag||Math.hypot(active.x-e.clientX,active.y-e.clientY)>6)return;
    if(!__SHARE__&&paused){replay.place(e.clientX,e.clientY);return}
    ray.setFromCamera({x:e.clientX*2/innerWidth-1,y:1-e.clientY*2/innerHeight},camera);
    const t=ray.ray.intersectPlane(deck,point);
    if(t && deckAt(t.x,t.z) && aim==='PAT'){hint('请拍围栏内的空地');aimAt(false);return}
    if(t && deckAt(t.x,t.z) && !aim){send('JUMP');return}
    if(!aim&&ray.ray.distanceToPoint(new V(state[0],state[1]+(state[5]==='SETTLE'?.17:.28),state[2]))<.28){send('PET');return}
    if(ray.ray.intersectPlane(floor,point))selectPoint(point.x,point.z,e);
  });
  mapCanvas.onclick=e=>{
    const r=mapCanvas.getBoundingClientRect();
    selectPoint(20*(e.clientX-r.left)/r.width-10,10*(e.clientY-r.top)/r.height-5,e);
  };
}
function contactShadow(){
  const c=document.createElement('canvas');c.width=c.height=96;
  const ctx=c.getContext('2d'),gradient=ctx.createRadialGradient(48,48,0,48,48,48);
  gradient.addColorStop(0,'#000e');gradient.addColorStop(1,'#0000');
  ctx.fillStyle=gradient;ctx.fillRect(0,0,96,96);
  const o=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,depthWrite:false}));
  o.rotation.x=-Math.PI/2;scene.add(o);return o;
}
async function init(){
  resize();
  const loader=new GLTFLoader();
  const [world,pet,ball]=await Promise.all(['park','shiba','ball'].map(async name=>{
    const source=$('embedded-'+name);
    if(!__SHARE__ && !source)return loader.loadAsync('assets/'+name+'.glb');
    const data=source.textContent;source.remove();
    let bytes;
    if(Uint8Array.fromBase64)bytes=Uint8Array.fromBase64(data);
    else{
      const binary=atob(data);
      bytes=new Uint8Array(binary.length);
      for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    }
    if(__SHARE__){
      const {gunzipSync}=await import('three/addons/libs/fflate.module.js');
      bytes=gunzipSync(bytes);
    }
    return loader.parseAsync(bytes.buffer,'');
  }));
  for(const gltf of [world,pet,ball]){
    gltf.scene.traverse(o=>{
      if(!o.isMesh)return;
      const mat=o.material;
      if(mat.name==='Sky'){mat.fog=false;return}
      if(mat.map)mat.map.anisotropy=4;
      o.castShadow=!['Lawn','Walkway','Horizon','Meadow','Guard hair'].includes(mat.name);
      o.receiveShadow=mat.name!=='Horizon';
      if(gltf===pet){o.frustumCulled=false;o.receiveShadow=false}
    });scene.add(gltf.scene);
  }
  // The GLB supplies bind transforms, skin weights and mesh data. The
  // same joint stream as the headset supplies every rendered pose.
  const bones=new Map();
  pet.scene.traverse(o=>{if(o.isBone)bones.set(o.userData.name||o.name,o)});
  const rig=joints().map(name=>bones.get(name)||bones.get(T.PropertyBinding.sanitizeNodeName(name)));
  if(!rig.every(Boolean))throw Error('缺少关节，请刷新模型');
  const shade=contactShadow(),ballShade=contactShadow();
  function pose(x,y,z,angle,pose,bx,by,bz,live,rotation){
    for(let i=0;i<rig.length;i++){
      rig[i].position.fromArray(pose,i*7);
      rig[i].quaternion.fromArray(pose,i*7+3);
      rig[i].scale.setScalar(1);
    }
    pet.scene.position.set(x,y,z);
    pet.scene.rotation.y=angle;
    shade.position.set(x,deckAt(x,z)?.457:.014,z);
    shade.scale.set(.48,.89,1);shade.rotation.z=angle;shade.material.opacity=.39*Math.max(0,1-1.5*(y-shade.position.y));
    ball.scene.visible=live;ball.scene.position.set(bx,by,bz);
    if(live)ball.scene.quaternion.fromArray(rotation);
    ballShade.visible=live;ballShade.position.set(bx,.014,bz);ballShade.scale.setScalar(.104);
    ballShade.material.opacity=.52/(1+by*3);
  }
  const setLids=prepareLids(pet.scene);
  if(!__SHARE__ && reviewing){
    const {compare}=await import('./compare.js');
    orbit.dispose();
    $('stage').append(canvas);
    return compare({renderer,scene,camera,pose,dog:pet.scene,deckAt,setLids,eyes:rig.slice(9,11)});
  }
  const showContact=contactMark(rig[6],camera,$('swipe'));
  function stage(s,spotPosition,age){
    pose(s[0],s[1],s[2],s[3],s[7],s[8],s[9],s[10],s[11],s[22]);
    setLids(s[24],s[26]);
    const route=s[21], placing=s[5]==='PLACE' && route.length>=2;
    glow.visible=placing||age<1.52;
    if(placing)glow.position.set(route.at(-2),.019,route.at(-1));
    else glow.position.copy(spotPosition);
    glow.scale.setScalar(1+.16*Math.sin(age*11));
  }
  function show(s,position,age){
    stage(s,position,age);
    showContact(s[23]);
    renderer.render(scene,camera);
  }
  if(!__SHARE__){
    const {makeReplay}=await import('./replay.js');
    function captureView(){
      return {position:camera.position.clone(),rotation:camera.quaternion.clone(),
        target:orbit.target.clone(),spot:glow.position.clone(),age:glowAge};
    }
    function restoreView(v,inspect){
      // Empty any residual orbit damping before restoring the recorded camera.
      orbit.enableDamping=false;orbit.update();
      orbit.enabled=inspect||mode==='follow';
      camera.position.copy(v.position);camera.quaternion.copy(v.rotation);
      orbit.target.copy(v.target);
      if(inspect){
        const s=replay.current().state;
        orbit.target.set(s[0],s[1]+.30,s[2]);
        orbit.maxDistance=Math.max(9,camera.position.distanceTo(orbit.target)+.1);
      }else{
        orbit.maxDistance=9;
        glow.position.copy(v.spot);glowAge=v.age;
      }
      orbit.enableDamping=!inspect;
    }
    const recordedCamera=camera.clone();
    function paint({state:s,view:v},ctx,w,h,original){
      const lens=original?recordedCamera:camera;
      if(original){
        lens.position.copy(v.position);lens.quaternion.copy(v.rotation);
        lens.aspect=camera.aspect;lens.updateProjectionMatrix();
      }
      stage(s,v.spot,v.age);
      renderer.render(scene,lens);
      ctx.drawImage(canvas,0,0,w,h);
      drawContact(rig[6],lens,ctx,s[23],w,h);
    }
    replay=makeReplay({canvas,icon,captureView,restoreView,paint,describe,orbit,
      drawInitial:s=>show(s,glow.position,glowAge)});
    orbit.addEventListener('change',()=>{if(paused)viewportDirty=true});
  }
  let now=performance.now(),last=0;
  controlsReady=true;bindings();setCamera('follow');status();
  $('splash').hidden=true;
  // Time is wall time while playing, including slow motion, excluding
  // pauses and background tabs. Record after rendering, before buffer discard.
  document.addEventListener('visibilitychange',()=>{now=performance.now();held.clear()});
  function tick(stamp){
    requestAnimationFrame(tick);
    const delta=Math.max(0,(stamp-now)/1000);now=stamp;
    if(document.hidden || (!__SHARE__ && replay.exporting))return;
    if(!__SHARE__ && paused){
      if(replay.advance(stamp))viewportDirty=true;
      // A still frame remains composited until the camera or selection changes.
      if(!viewportDirty)return;
      const {state:s,view}=replay.current();
      show(s,view.spot,view.age);
    }else{
      const dt=!__SHARE__&&singleStep?1/30:Math.min(.1,delta);
      const elapsed=!__SHARE__&&slow&&!singleStep?dt*.25:dt;
      state=frame(elapsed);
      glowAge+=elapsed;
      cameraStep(dt);
      show(state,glow.position,glowAge);
      if(!__SHARE__){
        replay.record(singleStep?dt:delta,state);
        if(singleStep){singleStep=false;togglePause(true)}
      }
    }
    if(viewportDirty||stamp-last>95){status();viewportDirty=false;last=stamp}
  }
  tick(now);
}
init().catch(err=>{$('load').textContent='载入失败 · '+err.message;console.error(err)});
