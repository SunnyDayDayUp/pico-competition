import {viewTools} from './view-tools.mjs';
import * as T from 'three';

import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {forest} from './pool-landscape.mjs';
import {lightMist} from './pool-mist.mjs';
import {poolStory} from './pool-story.mjs';
import {waters} from './pool-water.mjs';

function disposeTree(root){
  root.traverse(o=>{
    if(o.isInstancedMesh)o.dispose();
    o.geometry?.dispose();
    for(const m of [o.material].flat().filter(Boolean)){
      for(const v of Object.values(m))if(v?.isTexture)v.dispose();
      m.dispose();
    }
  });
}
export function mountPool(host,src,seconds,art){
  host.innerHTML=`<div class="pool-tools"><h2>溪中影 · 微缩景观</h2>
    <button data-focus="tree">古木</button><button data-focus="falls">叠瀑</button>
    <button data-focus="bank">岩岸</button><button data-focus="pool">溪潭</button><button data-focus="all" aria-pressed="true">全景</button></div>
    <div class="pool-stage"><span>正在展开书页…</span>${viewTools}<div class="pool-bar"><button data-angle="斜侧">斜侧</button><button data-angle="侧面">侧面</button><button data-angle="背面">背面</button></div></div>
    <div class="pool-bar"><button class="play">暂停</button><button class="reset">从头播放</button>
    <input aria-label="水景时间" type="range" min="0" max="${seconds}" step=".01" value="0"><output></output></div>
    <div class="pool-cues" role="group" aria-label="故事节点">
      <button data-cue="4">穿林</button><button data-cue="11">越岩</button>
      <button data-cue="15">石隙</button><button data-cue="19">闭眼</button>
      <button data-cue="27.3">临潭</button><button data-cue="39">归寂</button>
    </div>
    <small>拖动旋转　右键平移　滚轮缩放　双击复位</small>`;
  const get=s=>host.querySelector(s),stage=get('.pool-stage'),bar=get('input'),play=get('.play');
  const scene=new T.Scene(),cam=new T.PerspectiveCamera(29,1.5,1,3500);
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
  const canvas=renderer.domElement;
  const size=new ResizeObserver(()=>{
    cam.aspect=stage.clientWidth/Math.max(1,stage.clientHeight);cam.updateProjectionMatrix();
    renderer.setSize(Math.max(1,stage.clientWidth),Math.max(1,stage.clientHeight),false);
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  size.observe(stage);
  const controls=new OrbitControls(cam,canvas);
  controls.minDistance=75;controls.maxDistance=1480;controls.maxPolarAngle=Math.PI*.49;
  const presets={
    all:[0,137,0,0,26,948],tree:[-123,145,53,-4,14,402],bank:[-172,51,88,6,21,238],
    falls:[6,74,-58,0,14,289],pool:[0,45,68,0,30,365],
    front:[0,133,0,0,5,960],top:[0,60,0,0,89.99,991],
    斜侧:[0,98,0,37,26,1010],侧面:[0,101,0,90,13,956],背面:[0,99,0,180,21,935]
  };
  function focus(key){
    const [x,y,z,a,b,d]=presets[key];
    controls.target.set(x,y,z);
    cam.position.setFromSphericalCoords(d,T.MathUtils.degToRad(90-b),T.MathUtils.degToRad(a)).add(controls.target);
    controls.update();
    for(const el of host.querySelectorAll('[data-focus]'))el.setAttribute('aria-pressed',String(el.dataset.focus===key));
  }
  for(const el of host.querySelectorAll('[data-focus],[data-view],[data-angle]'))
    el.onclick=()=>focus(el.dataset.focus||el.dataset.view||el.dataset.angle);
  canvas.ondblclick=get('[data-op="reset"]').onclick=()=>focus('all');
  focus('all');
  // Map the authored story to the shorter cut, trimming the stationary gaze.
  const authored=[0,4,11,15,19,27.3,32,39,43];
  // Spend the extra time on travel and the layered reed transition.
  // The interval from reaching the pool to the first reeds stays short.
  const playback=[0,4,11,15,17,19.5,21,30,seconds];
  const atStoryTime=t=>{
    const i=playback.findIndex(end=>end>=t);
    if(i===0)return 0;
    if(i<0)return 43;
    return T.MathUtils.mapLinear(t,playback[i-1],playback[i],authored[i-1],authored[i]);
  };
  const ambient={value:0};
  const time={value:0};
  let elapsed=0;
  let playing=true,dead=false,last=0,mirror;
  function run(value){playing=value;play.textContent=value?'暂停':'播放'}
  play.onclick=()=>{if(elapsed>=seconds)elapsed=0;run(!playing)};
  for(const b of host.querySelectorAll('[data-cue]')){
    b.dataset.cue=String(playback[authored.indexOf(Number(b.dataset.cue))]);
    b.title=b.dataset.cue+' 秒';
    b.onclick=()=>{elapsed=Number(b.dataset.cue);run(false)};
  }
  get('.reset').onclick=()=>{elapsed=0;run(true)};
  bar.oninput=()=>{run(false);elapsed=Number(bar.value)};
  const ink=new T.TextureLoader().load(art);
  ink.colorSpace=T.SRGBColorSpace;
  ink.flipY=false;
  ink.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  new GLTFLoader().load(src,({scene:book})=>{
    if(dead){disposeTree(book);return}
    // Share only the binding, deckled pages and plinth with the original sample.
    book.traverse(o=>{if(o.isMesh)o.visible=/^(01|02|52)/.test(o.name)});
    book.scale.setScalar(1000);scene.add(book);
    scene.add(new T.HemisphereLight(0xdbe8ff,0x514a47,.83));
    function sun(color,power,x,y,z){
      const light=new T.DirectionalLight(color,power);
      light.position.set(x,y,z);scene.add(light);
    }
    sun(0xffce8c,1.82,-4,3,-2);sun(0x94bcff,1.08,2,4,1);
    forest(scene,ink,time);mirror=waters(scene,ambient,ink,time);
    lightMist(scene,ambient);
    const story=poolStory(scene,cam,mirror,time);
    get('.pool-stage span').replaceWith(canvas);
    renderer.setAnimationLoop(stamp=>{
      const dt=last?(stamp-last)/1000:0;last=stamp;
      if(playing){
        elapsed=Math.min(seconds,elapsed+dt);
        if(elapsed>=seconds){run(false);play.textContent='重播'}
      }
      time.value=atStoryTime(elapsed);
      // Keep the flow of the waterfall and drifting light steady across cuts.
      ambient.value=elapsed*2;
      story(time.value);
      bar.value=elapsed;
      get('output').textContent=Number(elapsed.toFixed(2)).toString()+' / '+seconds+' 秒';
      renderer.render(scene,cam);
    });
  },undefined,()=>{if(!dead)stage.textContent='未能读取书页模型，请刷新重试'});
  return ()=>{
    dead=true;size.disconnect();renderer.setAnimationLoop(null);controls.dispose();
    ink.dispose();mirror?.dispose();disposeTree(scene);renderer.dispose();
  };
}
