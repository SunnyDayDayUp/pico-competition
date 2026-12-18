import {earth} from './river-soil.mjs';
import {moonlight} from './river-dream.mjs';
import {riverBank} from './river-bank.mjs';
import {roles,actions,createCharacter,sceneCast} from './cast.mjs';
import {viewTools} from './view-tools.mjs';
import {motionPlayer} from './motion.mjs';
import {mountWater} from './waters/preview.mjs';
import {actor} from './bindings.mjs';
import {paint,portraits} from './looks.mjs';
import {frame} from './frame.mjs';
import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const names=['布面书封','书页','水墨地面','山路','远山','西峰','东峰','山口','西坡','东坡','云带','残月','老松 · 主干','老松 · 松针','远松','岩石','芒草 · 叶片','芒草 · 花穗','路旁草丛','白马','鬃毛与马尾','马鞍与缰绳','袁傪 · 衣袍','幞头与飘带','披风','袁傪 · 侧脸','马灯 · 提梁与灯框','马灯 · 灯纸','随从 · 衣袍','随从 · 面容','随从 · 发髻','矮案','笔与纸卷','草间虎影','书外落叶','随从 · 毛笔','远丘','纸沿薄雾','越界草穗','远行 · 白马','远行 · 袁傪','远行 · 随从'];
const partName=n=>names[parseInt(n,10)-1]||n.replace(/^\d+[_ ]+/,'').replace(/_+/g,' ');
function release(group){
  group.traverse(obj=>{
    obj.geometry?.dispose();
    for(const m of [obj.material].flat().filter(Boolean)){
      for(const t of Object.values(m))if(t?.isTexture)t.dispose();
      m.dispose();
    }
  });
}
function mount(el,opts){
  const displayName=n=>opts.farewellMotion&&parseInt(n,10)===33?'矮案 · 纸卷':partName(n);
  el.innerHTML=`
    <div class="scene-title between"><h2></h2><span class="tag"></span></div>
    <div class="mesh-tools">
      <button data-view="oblique">斜侧</button>
      <button data-view="side">侧面</button>
      <button data-view="back">背面</button>${opts.focusRider?'<button data-view="rider">人马近景</button>':''}
      ${opts.farewellMotion?'<button data-view="listeners">人物近景</button>':''}
      <span class="spacer"></span><button data-op="play" hidden>播放动画</button>
      <button data-op="compare">对照定稿</button>
    </div>
    <div class="duo"><div class="surface"><canvas></canvas>${viewTools}<span class="mesh-status">正在载入模型…</span></div>
    <img class="reference" alt="已确认的原画" hidden></div>
    <div class="motion-bar" hidden>
      <button data-op="restart">从头播放</button>
      <input type="range" min="0" max="38" value="0" step="0.01" aria-label="动画时间">
      <output>0.0 / 38 秒</output>
      ${opts.farewellMotion?'<button data-time="3.4">停笔</button><button data-time="23">妻儿</button><button data-time="31.9">应诺</button><button data-time="40.5">翻折</button><button data-time="44.0">远行</button><button data-time="51">余景</button>':''}
      ${opts.reunionMotion?'<button data-time="0.8">虎影</button><button data-time="1.6">马灯</button><button data-time="5.4">飘叶</button><button data-time="10">风停</button>':''}
    </div>
    <div class="between usage"><small>拖动旋转　右键平移　滚轮缩放　单击模型定位批注</small><small class="stats"></small></div>
    <div class="mesh-tools parts"><select aria-label="选择模型部件"><option value="">全部部件</option></select>
      <button data-op="solo" disabled>单独查看</button><button data-op="clear">清除选点</button>
      <small class="where">尚未选点</small></div>
    <div class="mesh-tools form"><input type="text" maxlength="4000" placeholder="点击模型后，写下这个位置的修改意见" aria-label="三维批注"><button class="primary" data-op="save" disabled>保存批注</button></div>
    <div class="mesh-notes"></div>`;
  const q=s=>el.querySelector(s), view=q('.surface'),canvas=q('canvas'),select=q('select'),comment=q('.form input'),
    status=q('.mesh-status'),ref=q('img'),solo=q('[data-op=solo]'),save=q('[data-op=save]');
  if(opts.readonly)q('.form').hidden=true;
  if(opts.previewOnly){
    const zoom=document.createElement('span');
    zoom.className='zoom-buttons';
    zoom.innerHTML='<button data-op="out" aria-label="缩小">−</button><button data-op="in" aria-label="放大">＋</button>';
    q('.camera-tools').prepend(zoom);
    q('.usage small').textContent=opts.isolate?'拖动旋转 · 滚轮缩放 · 右键平移':'点击部件局部调整 · 拖动旋转 · 滚轮缩放 · 右键平移';
    q('[data-op=compare]').hidden=!opts.ref;
  }
  if(opts.focusActor||opts.isolate){
    const focus=document.createElement('button');
    focus.textContent=opts.isolate?'面部特写':'人物近景';focus.dataset.view=opts.isolate?'face':'actor';
    q('.mesh-tools .spacer').before(focus);
  }
  if(opts.standalone){q('[data-op=compare]').textContent='对照设定';ref.alt='美术设定'}
  const bar=q('.motion-bar'),seek=q('input[type=range]'),clock=q('output'),play=q('[data-op=play]');
  let rate=1,bank;
  if(opts.river){
    const tool=q('.mesh-tools .spacer');
    tool.insertAdjacentHTML('beforebegin','<button data-view="inn">客舍近景</button><button data-view="track">跟随李徵</button><button data-op="slow" aria-pressed="false">0.4× 慢放</button>');
    view.insertAdjacentHTML('beforeend','<div class="river-voice"></div>');
  }
  const special={
    'old-friend-mini':['草间视角',[.041,.078,.088],[-.0785,.055,.0675]],
    'dictation-mini':['卷面近景',[-.105,.113,.143],[-.103,.042,.09]],
    'pearl-mini':['卷面近景',[-.105,.113,.143],[-.103,.042,.09]],
    'look-back-mini':['书外芦苇',[.11,.089,.35],[.12,.012,.184]]
  }[opts.spread];
  if(opts.cues){
    for(const [t,name] of opts.cues){
      const b=document.createElement('button');
      b.textContent=name;b.dataset.time=t;b.title=t+' 秒';bar.append(b);
    }
    if(special){
      const b=document.createElement('button');
      b.textContent=special[0];b.dataset.view='special';
      q('.mesh-tools .spacer').before(b);
    }
  }
  q('h2').textContent=opts.title;
  q('.tag').textContent=opts.version;
  ref.src=opts.ref;
  function failed(message){
    status.hidden=false;
    status.textContent=message+' · 可点右上角刷新重试';
    if(opts.fallback){
      const still=new Image();
      still.src=opts.fallback;still.alt='样板静帧';
      still.style.cssText='width:100%;height:100%;object-fit:contain';
      canvas.hidden=true;view.prepend(still);
      status.style.cssText='inset:auto 0 0;background:#181718bc;padding:6px';
      status.textContent='静帧预览 · '+status.textContent;
    }
  }
  let renderer;
  try{renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'low-power'})}
  catch{failed('无法初始化 WebGL');return ()=>{}}
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=false;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(31,1,.001,50);
  const controls=new OrbitControls(camera,canvas);
  controls.maxPolarAngle=opts.previewOnly?Math.PI:Math.PI*.94;
  controls.zoomSpeed=.86;
  const hemisphere=new T.HemisphereLight(0xfff4ed,0xaaaecb,1.55);
  scene.add(hemisphere);
  function lamp(col,power,x,y,z){
    const l=new T.DirectionalLight(col,power);l.position.set(x,y,z);scene.add(l);return l;
  }
  const key=lamp(0xffdaa2,2.15,-.68,.86,.23);
  key.castShadow=true;
  key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.00012;key.shadow.normalBias=.00026;
  key.shadow.radius=2;
  lamp(0xc8deff,1.25,.54,.55,.58);
  lamp(0xffe4b9,1.32,.2,.64,-.66);
  if(opts.standalone||/^V0\.[678]\b/.test(opts.version)){
    hemisphere.intensity=1.22;
    key.position.set(-.79,1.1,-.5);
    key.intensity=2.86;
    lamp(0xffcf8d,1.01,-.52,.42,-.66);
  }
  const base=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShadowMaterial({opacity:.44}));
  base.rotation.x=-Math.PI/2;base.receiveShadow=true;scene.add(base);
  const pin=new T.Mesh(new T.SphereGeometry(1,16,10),new T.MeshBasicMaterial({color:0xff7842,depthTest:false}));
  pin.visible=false;pin.renderOrder=100;scene.add(pin);
  let cast,player,action,duration=0,elapsed=0,raf=0,model,meshes=[],gone=false,currentView="default",center=new T.Vector3(),start,soloed=false,mark=null,mixer,playing=false,last=0;
  const render=()=>{if(!gone){
    if(pin.visible)pin.scale.setScalar(camera.position.distanceTo(pin.position)*.006);
    cast?.sync(elapsed);
    renderer.render(scene,camera)
  }};
  function resize(){
    if(gone||!view.clientWidth||!view.clientHeight)return;
    camera.aspect=view.clientWidth/view.clientHeight;
    renderer.setSize(view.clientWidth,view.clientHeight,false);
    camera.updateProjectionMatrix();
    if(model && currentView)preset(currentView);else render();
  }
  const obs=new ResizeObserver(resize);obs.observe(view);resize();
  const rays=new T.Raycaster();
  function preset(which){
    if(!model)return;
    currentView=which;
    if(player?.view(which))return;
    if(opts.river&&which==='inn'){
      controls.target.set(-.149,.078,.022);
      camera.position.set(-.12,.127,.276);
      controls.update();render();return;
    }
    if(which==='track'){trackRiver();render();return}
    if(special&&which==='special'){
      camera.position.fromArray(special[1]);controls.target.fromArray(special[2]);
      controls.update();render();return;
    }
    if(which==='face'){
      const heads=meshes.filter(o=>[26,30,51,54,74].includes(parseInt(o.name,10)));
      if(heads.length){
        frame(camera,controls.target,center,heads,'default');
        camera.position.lerp(controls.target,-.16);controls.update();render();return;
      }
    }
    if(which==='actor'){
      const actors=meshes.filter(o=>actor(o,opts.context.page)===opts.focusActor
        &&Math.abs(o.matrixWorld.determinant())>1e-16);
      if(actors.length){
        frame(camera,controls.target,center,actors,'default');
        camera.position.lerp(controls.target,-.4);
        controls.update();render();return;
      }
    }
    const detail=['rider','listeners'].includes(which);
    const group=detail?meshes.filter(o=>{
      const n=parseInt(o.name,10);
      return n>=20&&(n<=(which==='rider'?28:33)||n===36);
    }):bank?[...meshes]:meshes;
    if(bank){
      bank.group.updateMatrixWorld(true);
      bank.group.traverse(o=>{if(o.isMesh&&/^(古木|书外 · 叠石|书外 · 悬泉)/.test(o.name))group.push(o)});
    }
    frame(camera,controls.target,center,group,detail?'default':which);
    if(opts.farewellMotion&&!detail&&!soloed)camera.position.lerp(controls.target,-.135);
    controls.update();render();
  }
  controls.addEventListener('start',()=>{currentView=null});
  controls.addEventListener('change',render);
  function updateSelection(){
    meshes.forEach((o,i)=>{
      const oldStream=opts.river&&/^(66|67|68|69|70|89)/.test(o.name);
      o.visible=!oldStream&&(!soloed||i===Number(select.value));
    });
    solo.disabled=select.value==='';
    solo.textContent=soloed?'显示全部':'单独查看';
    pin.visible=!!mark&&(!mixer||Math.abs(elapsed-mark.time)<.025);
    save.disabled=!mark;
    q('.where').textContent=mark?displayName(mark.part)+'　·　'+mark.position.map(x=>(100*x).toFixed(1)).join(' / ')+' cm':'单击物件表面添加标记';
    if(mark&&mixer)q('.where').textContent+=' · '+mark.time.toFixed(1)+' 秒';
    if(mark)pin.position.fromArray(mark.position);
    base.visible=!opts.river&&!soloed&&!opts.isolate;
    renderer.shadowMap.needsUpdate=true;render();
  }
  let picked='';
  function allowPick(o){
    if(!opts.onPick)return true;
    if(!opts.onPick(o?.userData.localKey,o?displayName(o.name):''))return false;
    picked=o?String(meshes.indexOf(o)):'';
    return true;
  }
  function selectPart(o){
    select.value=o?String(meshes.indexOf(o)):'';
    if(!o)soloed=false;
    updateSelection();
  }
  canvas.addEventListener('pointerdown',e=>{start=e.button===0?[e.clientX,e.clientY]:null});
  canvas.addEventListener('pointerup',e=>{
    if((opts.previewOnly&&!opts.onPick)||!model||!start||Math.hypot(start[0]-e.clientX,start[1]-e.clientY)>4)return;
    const r=canvas.getBoundingClientRect();
    rays.setFromCamera(new T.Vector2((e.clientX-r.left)*2/r.width-1,1-(e.clientY-r.top)*2/r.height),camera);
    const hit=rays.intersectObjects(meshes.filter(o=>o.visible),false)[0];
    if(!hit||!allowPick(hit.object))return;
    pause();
    mark={time:elapsed,solo:soloed,position:hit.point.toArray(),part:hit.object.name,camera:camera.position.toArray(),target:controls.target.toArray()};
    selectPart(hit.object);
  });
  select.onchange=()=>{
    if(!allowPick(meshes[select.value])){select.value=picked;return}
    const refit=soloed;mark=null;if(!select.value)soloed=false;updateSelection();if(refit)preset(currentView||'default')};
  function notes(){
    q('.mesh-notes').replaceChildren();
    for(const item of opts.notes()){
      const row=document.createElement('div'),jump=document.createElement('button'),drop=document.createElement('button');
      jump.textContent=(item.time!=null?item.time.toFixed(1)+' 秒 · ':'')+displayName(item.part)+' · '+item.text;
      jump.onclick=()=>{
        if(!model)return;
        pause();if(mixer)showTime(item.time||0);currentView=null;mark={...item,time:item.time||0};soloed=Boolean(item.solo);
        camera.position.fromArray(item.camera);controls.target.fromArray(item.target);
        controls.update();selectPart(meshes.find(m=>m.name===item.part));
      };
      drop.textContent='删除';drop.onclick=async()=>{
        if(!confirm('删除这条空间批注？'))return;
        try{await opts.submit({remove:item.id});if(mark?.id===item.id){mark=null;selectPart(null)}notes()}
        catch(e){q('.where').textContent=e.message}
      };
      row.append(jump);if(!opts.readonly)row.append(drop);q('.mesh-notes').append(row);
    }
  }
  notes();
  comment.oninput=()=>comment.toggleAttribute('data-unsaved',Boolean(comment.value.trim()));
  function pause(){
    playing=false;cancelAnimationFrame(raf);
    play.textContent=elapsed>=duration?'重播':'播放动画';
  }
  function trackRiver(){
    const root=model.getObjectByName('RiverLi');
    if(!root)return;
    const target=root.position.clone();
    target.y+=.029;
    target.x+=.009;
    camera.position.copy(target).add(new T.Vector3(.045,.036,.184));
    controls.target.copy(target);controls.update();
  }
  function showTime(at){
    elapsed=Math.max(0,Math.min(at,duration));
    action.paused=false;
    mixer.setTime(elapsed);
    if(opts.river){
      if(bank)bank.time.value=elapsed;
      if(currentView==='inn'&&elapsed>10.75)preset('default');
      if(currentView==='track')trackRiver();
      q('.river-voice').textContent=[
        [0,'夜宿汝水边。'],[.82,'「李徵。」'],
        [2.55,'我应了一声，开门去看。'],[7.3,'门外没人。'],[9.3,'「李徵。」'],
        [10.75,'我追了出去。'],[11.8,''],[14.6,'那声音总在前面，'],[18,'离我就差几步。'],[22.7,'']
      ].findLast(([s])=>elapsed>=s)[1];
    }
    model.updateMatrixWorld(true);
    if(currentView==='listeners'&&elapsed>=39)preset('default');
    seek.value=elapsed;
    clock.textContent=elapsed.toFixed(1)+' / '+duration.toFixed(0)+' 秒';
    play.textContent=playing?'暂停动画':elapsed>=duration?'重播':'播放动画';
    renderer.shadowMap.needsUpdate=true;
    pin.visible=!!mark&&Math.abs(elapsed-mark.time)<.025;
    render();
  }
  function animate(now){
    if(!playing||gone)return;
    showTime(elapsed+rate*Math.max(0,Math.min(.16,(now-last)*.001)));last=now;
    if(elapsed>=duration)pause();else raf=requestAnimationFrame(animate);
  }
  function begin(restart){
    if(!mixer||gone)return;
    pause();
    if(restart||elapsed>=duration)showTime(0);
    playing=true;play.textContent='暂停动画';
    last=performance.now();raf=requestAnimationFrame(animate);
  }
  seek.oninput=()=>{pause();showTime(Number(seek.value))};
  el.onclick=async e=>{
    const b=e.target.closest('button');
    if(!b)return;
    if(['reset','clear'].includes(b.dataset.op)&&!allowPick(null))return;
    if(b.dataset.time){
      pause();mark=null;selectPart(null);showTime(Number(b.dataset.time));
      if(opts.river)return;
      preset(opts.farewellMotion&&elapsed<39?'listeners':currentView==='special'?'special':'default');return;
    }
    if(b.dataset.view==='listeners'&&elapsed>=39){pause();showTime(6)}
    if(['rider','listeners'].includes(b.dataset.view)&&soloed){soloed=false;updateSelection()}
    if(b.dataset.view)preset(b.dataset.view);
    switch(b.dataset.op){
      case 'slow':
        rate=rate===1 ? .4 : 1;b.setAttribute('aria-pressed',String(rate!==1));
        b.textContent=rate===1?'0.4× 慢放':'恢复原速';break;
      case 'in':case 'out':{
        currentView=null;
        const distance=camera.position.distanceTo(controls.target)*(b.dataset.op==='in'?.75:1/.75);
        camera.position.sub(controls.target).setLength(T.MathUtils.clamp(distance,controls.minDistance,controls.maxDistance)).add(controls.target);
        controls.update();render();break;
      }
      case 'compare':
        ref.hidden=!ref.hidden;el.classList.toggle('split',!ref.hidden);
        b.textContent=ref.hidden?(opts.standalone?'对照设定':'对照定稿'):'收起对照';resize();preset(currentView||'default');break;
      case 'reset':mark=null;selectPart(null);preset('default');break;
      case 'clear':{const refit=soloed;mark=null;selectPart(null);if(refit)preset(currentView||'default');break}
      case 'solo':soloed=!soloed;updateSelection();preset(['rider','listeners'].includes(currentView)?'default':currentView||'default');break;
      case 'play':if(playing)pause();else begin(false);break;
      case 'restart':begin(true);break;
      case 'save':
        if(!mark||!comment.value.trim()){comment.focus();return}
        save.disabled=true;
        try{
          const {part,position,camera:eye,target}=mark;
          await opts.submit({part,position,camera:eye,target,time:mixer?mark.time:undefined,solo:mark.solo,text:comment.value.trim()});
          comment.value='';comment.oninput();notes();
          q('.where').textContent='批注已保存 · 点击下方批注可复位视角';
        }catch(e){q('.where').textContent=e.message}
        finally{save.disabled=!mark}
    }
  };
  async function load(){
    const r=await fetch(opts.url);
    if(!r.ok)throw Error('找不到模型文件');
    const loader=new GLTFLoader();
    const glb=await loader.parseAsync(await r.arrayBuffer(),'');
    model=glb.scene;
    if(gone){release(model);return}
    scene.add(model);
    if(opts.river){
      canvas.ondblclick=()=>preset('default');
      bank=riverBank(scene,opts.riverArt,render);
      moonlight(scene,model);
      earth(model);
      // Frame the crescent in the opening above the falls.
      const crescent=model.children.find(o=>o.name.startsWith('12'));
      if(crescent)crescent.position.x-=.166;
      const wick=new T.PointLight(0xffb35d,.011,.162);
      wick.position.set(-.2118,.069,.0594);scene.add(wick);
      const moon=new T.PointLight(0xc9dfff,.0021,.116);
      moon.position.set(-.154,.102,.006);scene.add(moon);
      q('.usage small').textContent='拖动旋转 · 滚轮缩放 · 右键平移 · 双击复位';
    }
    if(opts.isolate&&glb.animations.length){
      const still=new T.AnimationMixer(model);
      still.clipAction(glb.animations[0]).play();still.setTime(opts.startAt||0);
    }
    if(opts.isolate==='crowd')model.rotation.y=Math.PI;
    model.updateMatrixWorld(true);
    const hash=opts.url.match(/([a-f0-9]{64})[.]glb$/)?.[1];
    const groupNames=new Set();
    let count=0;
    model.traverse(o=>{
      if(opts.isolate&&o.isLight)o.visible=false;
      if(!o.isMesh)return;
      if(opts.isolate){
        if(actor(o,opts.context.page,opts.context.piece)!==opts.isolate){o.visible=false;return}
        if(['crowd','clerks'].includes(opts.isolate)){
          groupNames.add(o.parent.name);
          if([...groupNames].indexOf(o.parent.name)!==opts.member){o.visible=false;return}
        }
      }
      if(hash&&!opts.isolate)o.userData.localKey='place-part-'+hash+'-'+meshes.length;
      paint(o,opts.context,opts.settings||{});
      o.castShadow=o.receiveShadow=true;
      o.name ||= 'Mesh '+(meshes.length+1);
      select.add(new Option(displayName(o.name),String(meshes.length)));
      meshes.push(o);
      count+=(o.geometry.index||o.geometry.attributes.position).count/3*(o.isInstancedMesh?o.count:1);
    });
    if(!meshes.length)throw Error('未找到对应的人物部件');
    if(!opts.isolate&&glb.animations.length){
      mixer=new T.AnimationMixer(model);
      const clip=glb.animations[0];
      duration=clip.duration;seek.max=duration;
      action=mixer.clipAction(clip);
      action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
      bar.hidden=false;showTime(0);
      q('[data-op=play]').hidden=false;
    }
    if(opts.coverOnly){q('[data-op=compare]').textContent='对照封面';ref.alt='资产封面'}
    const box=new T.Box3();
    if(opts.isolate)meshes.forEach(o=>box.expandByObject(o));
    else box.setFromObject(model);
    const size=box.getSize(new T.Vector3());
    box.getCenter(center);
    const span=Math.max(size.x,size.y,size.z);
    pin.scale.setScalar(span*.009);
    base.scale.setScalar(span*1.65);base.position.y=box.min.y-.0002;
    key.target.position.copy(center);scene.add(key.target);
    key.position.normalize().multiplyScalar(2.2*span).add(center);
    Object.assign(key.shadow.camera,{left:-span*.74,right:span*.74,top:span*.74,bottom:-span*.74,near:span*.2,far:span*4});
    key.shadow.camera.updateProjectionMatrix();
    controls.minDistance=span*.009;controls.maxDistance=span*20;
    camera.near=span*.001;camera.far=span*24;camera.updateProjectionMatrix();
    q('.stats').textContent=meshes.length+' 个部件 · '+Math.round(count).toLocaleString()+' 个三角面';
    status.hidden=true;updateSelection();preset('default');
    if(!opts.isolate&&opts.context?.story&&opts.saveCast){
      cast=sceneCast({el,opts:{...opts,pauseCast:pause},meshes,time:()=>elapsed,refresh:()=>{renderer.shadowMap.needsUpdate=true;render()},
        focus:id=>{opts.focusActor=id;preset('actor')}});
    }
    if(opts.isolate)player=motionPlayer({el,opts,scene,model,meshes,camera,controls,render,base,key,restore:()=>preset('default')});
    if(mixer&&opts.startAt!=null){pause();showTime(opts.startAt)}
    else if(mixer&&(opts.cues||opts.reunionMotion||opts.farewellMotion)&&!matchMedia('(prefers-reduced-motion: reduce)').matches)begin(false);
  }
  opts.onPaint?.(settings=>{
    opts.settings=settings;player?.paint(settings);cast?.paint(settings);
    meshes.forEach(o=>paint(o,opts.context,settings));render();
  });
  load().catch(e=>{failed('模型载入失败 · '+e.message);console.error(e)});
  return ()=>{gone=true;bank?.dispose();cast?.dispose();player?.dispose();pause();mixer?.stopAllAction();obs.disconnect();controls.dispose();release(scene);key.shadow.dispose();renderer.dispose()};
}
import {mountPool} from "./pool.mjs";
import river from '../riverside/variant.json';
window.Rujuan3D={river,mountPool,roles,actions,createCharacter,mountWater,mount,portraits};
