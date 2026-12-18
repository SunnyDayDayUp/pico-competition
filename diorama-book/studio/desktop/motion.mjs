import {childHead,childHeight} from './child.mjs';
import {hair} from './wife.mjs';
import {wardrobe} from './wardrobe.mjs';
import * as T from 'three';
import files from '../motion/clips.json';
export const labels=['走路','作揖','骑马','盘腿坐','下跪'];
const cache=new Map();
async function decode(i){
 const res=await fetch('/api/sangetsuki-long/media/'+files[i]);
 if(!res.ok)throw Error('动作资源不可用');
 const buf=await res.arrayBuffer(),dv=new DataView(buf),n=dv.getUint32(12,true);
 const {extras:m,buffers}=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,n)));
 if(m.segment!==i||m.codec!=='gzip-delta16-v1')throw Error('动作版本有误');
 const raw=await new Response(new Blob([buf.slice(28+n,28+n+buffers[0].byteLength)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const N=m.vertices,L=m.indices*2;
 const index=new Uint16Array(raw,0,m.indices),tags=new Uint8Array(raw,L,N),rgb=new Uint8Array(raw,L+N,3*N);
 const pos=new Int16Array(raw,L+4*N),stride=(N+4)*3;
 if(pos.length!==stride*m.frames)throw Error('动作帧缺失');
 for(let j=stride;j<pos.length;j++)pos[j]+=pos[j-stride];
 return {...m,index,tags,rgb,pos,stride};
}
function load(i){
 if(!cache.has(i)){
  if(cache.size>=2)cache.delete(cache.keys().next().value);
  cache.set(i,decode(i).catch(e=>{cache.delete(i);throw e}));
 }
 return cache.get(i);
}
const vec=()=>new T.Vector3();
// The first 9 face vertices in figures.head are the symmetric chin ring.
// Recover a local basis even for bowed heads baked into a static collection GLB.
function fitHead(meshes,id){
 if(id==='child'){const g=new T.Group();childHead(g);return g}
 if(id==='wife'){const g=new T.Group();hair(g);g.matrixAutoUpdate=false;return g}
 const heads=meshes.filter(o=>[24,26,30,31,51,54,74].includes(parseInt(o.name)));
 const face=heads.find(o=>![24,31].includes(parseInt(o.name)));
 if(!face)throw Error('缺少头部网格');
 const p=i=>vec().fromBufferAttribute(face.geometry.attributes.position,i).applyMatrix4(face.matrixWorld);
 const front=p(8).sub(p(2).lerp(p(5),.5)),s=(id==='attendant'?.30:.273)*.18/front.length();
 front.normalize();
 const right=p(2).sub(p(5)).normalize(),up=vec().crossVectors(front,right).normalize();
 if(up.y<0)up.negate();
 right.crossVectors(up,front).normalize();
 const basis=new T.Matrix4().makeBasis(right,up,front).setPosition(p(8)).invert();
 const g=new T.Group();
 for(const source of heads){
  const mesh=source.clone(false);mesh.geometry=source.geometry.clone();mesh.material=source.material.clone();
  mesh.geometry.applyMatrix4(basis.clone().multiply(source.matrixWorld));
  mesh.geometry.scale(s,s,s);mesh.geometry.translate(0,.018,.091);
  mesh.matrixAutoUpdate=true;mesh.position.set(0,0,0);mesh.quaternion.identity();mesh.scale.setScalar(1);
  mesh.frustumCulled=false;g.add(mesh);
 }

 const neck=new T.Mesh(new T.CylinderGeometry(.068,.075,.138,18),new T.MeshStandardMaterial({color:0xc58e67}));
 neck.position.y=.016;g.add(neck);g.matrixAutoUpdate=false;
 return g;
}
// Shared actor for portraits, isolated playback and scene timelines.
function rig(meshes,id,member){
 const child=id==='child',head=fitHead(meshes,id);
 const root=new T.Group();root.add(head);
 const scale=child?childHeight:id==='attendant'?.91:id==='wife'?.95:1;
 root.scale.set(scale*(id==='wife'?.92:child?1.12:id==='officer'?1.05:1),scale,scale);
 const clothes=wardrobe(root,meshes,id,member);
 const jacket=new T.Mesh(new T.BufferGeometry(),new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.94}));
 jacket.castShadow=true;jacket.frustumCulled=false;root.add(jacket);
 let clip,colors;
 function bind(data){
   clip=data;
   const geo=new T.BufferGeometry();
   clothes.bind(data);
   const keep=clothes.bare?[7,12]:[5,6,7,8,12];
   const visible=data.index.filter((_,i)=>keep.includes(data.tags[data.index[i-i%3]]));
   geo.setIndex(new T.BufferAttribute(visible,1));geo.setAttribute('position',new T.BufferAttribute(new Float32Array(3*data.vertices),3));
   colors=new T.BufferAttribute(new Float32Array(3*data.vertices),3);geo.setAttribute('color',colors);
   jacket.geometry.dispose();jacket.geometry=geo;
 }
 function paint(next){
  const settings=next;
  const look=settings?.['person-'+id],wax=new T.Color(look?.tint||'#ffffff');
  wax.multiplyScalar(1/Math.max(.25,wax.r,wax.g,wax.b));
  const tint=new T.Color(0xffffff).lerp(wax,(look?.strength||0)/100).multiplyScalar((look?.light??100)/100);
  clothes.paint(tint);
  const night=id==='li'&&member===3;
  const palette={5:new T.Color(night?0xbc8a67:0x231e25),6:new T.Color(night?0xa9785b:0x48302b),7:new T.Color(0xda9c70),8:new T.Color(night?0x7186a4:0x172337)};
  if(child)Object.assign(palette,{5:new T.Color(0x4b4642),6:new T.Color(0x292936),7:new T.Color(0xeab18a),8:new T.Color(0xe5d6b9)});
  const c=new T.Color();
  for(let i=0;i<clip.vertices;i++){
   const k=clip.tags[i];
   if(k===12)c.fromArray(clip.rgb,i*3).multiplyScalar(1/255).convertSRGBToLinear();
   else if(palette[k])c.copy(palette[k]);
   else continue;
   c.toArray(colors.array,3*i);
  }
  colors.needsUpdate=true;
 }
 function draw(frame){
  const j=Math.min(clip.frames-1,Math.max(0,frame)),offset=j*clip.stride;
  const geo=jacket.geometry,a=geo.attributes.position;
  for(let i=0;i<a.array.length;i++)a.array[i]=clip.pos[offset+i]*.0001;
  a.needsUpdate=true;geo.computeVertexNormals();
  const p=i=>vec().fromArray(clip.pos,offset+a.array.length+i*3).multiplyScalar(.0001);
  const o=p(0),up=p(3).sub(o).normalize(),z=p(2).sub(o).normalize(),x=vec().crossVectors(up,z).normalize();
  z.crossVectors(x,up);head.matrix.makeBasis(x,up,z).setPosition(o);head.matrixWorldNeedsUpdate=true;
  clothes.update(a,o);
  root.updateMatrixWorld(true);
 }
 // The two palm batches share tag 7. Sample after clothing and scene
 // gestures so a carried prop follows the displayed hand in parent space.
 const firstHand=()=>clip.tags.indexOf(7);
 function grip(side=0){
  const start=firstHand(),end=clip.tags.indexOf(8,start);
  if(start<0||end<=start)throw Error('动作缺少手部定位点');
  const count=(end-start)/2,p=vec(),q=vec();
  for(let i=0;i<count;i++)p.add(q.fromBufferAttribute(jacket.geometry.attributes.position,start+side*count+i));
  root.updateMatrix();
  return p.divideScalar(count).applyMatrix4(root.matrix);
 }
 return {root,head,scale,bind,paint,draw,grip};
}
export async function character(meshes,id,member,action,settings){
 const still=action==='stand',index=still?1:actionKeys.indexOf(action);
 if(index<0)throw Error('未知人物动作');
 const data=await load(index),r=rig(meshes,id,member);
 r.bind(data);r.paint(settings);
 let last=-1;
 function seek(seconds){
  const f=Math.max(0,Math.floor(seconds*data.fps+1e-6));
  const frame=still?101:index===0||index===2?f%data.frames:Math.min(data.frames-1,f);
  if(frame!==last){r.draw(frame);last=frame}
 }
 seek(0);
 return {root:r.root,head:r.head,grip:r.grip,seek,paint:r.paint,duration:data.frames/data.fps};
}
export const actionKeys=['walk','bow','ride','sit','kneel'];
export function motionPlayer({el,opts,scene,model,meshes,camera,controls,render,restore,base,key}){
 const id=opts.isolate,performer=rig(meshes,id,opts.member||0);
 const {root,head,scale}=performer;
 scene.add(root);root.visible=false;
 // The ground follows the actor scale and keeps the original display floor intact.
 const shade=new T.Mesh(new T.PlaneGeometry(1,1),new T.ShaderMaterial({
  transparent:true,depthWrite:false,
  vertexShader:'varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:'varying vec2 st;void main(){vec2 d=st-.5;gl_FragColor=vec4(.13,.085,.049,.29*exp(-18.*dot(d,d)));}'
 }));
 shade.rotation.x=-Math.PI/2;shade.position.y=-.003;root.add(shade);
 const bar=document.createElement('div');bar.className='cast-motion';
 bar.innerHTML='<div class="cast-buttons"><strong>动作</strong>'+['原造型',...labels].map((l,i)=>'<button data-clip="'+(i-1)+'" aria-pressed="'+(!i)+'">'+l+'</button>').join('')+'</div><div class="cast-clock" hidden><button data-move="play">暂停</button><button data-move="prev" aria-label="上一帧">‹</button><input type="range" min="0" value="0" step="1" aria-label="动作帧"><button data-move="next" aria-label="下一帧">›</button><output></output><button data-move="rate">1×</button><button data-move="loop" aria-pressed="true">循环</button></div><small role="status"></small>';
 el.querySelector('.duo').before(bar);
 if(id!=='wife'&&id!=='child'){
  const stand=document.createElement('button');
  stand.dataset.clip='-2';stand.textContent='站立';
  bar.querySelector('[data-clip="-1"]').after(stand);
 }
 const buttons=[...bar.querySelectorAll('[data-clip]')],clock=bar.querySelector('.cast-clock'),seek=bar.querySelector('input'),out=bar.querySelector('output'),msg=bar.querySelector('small'),play=clock.firstChild;
 let follow=false,preferredLoop=null;
 controls.addEventListener('start',()=>{follow=false});
 let tick=0,generation=0,idx=-1,clip,time=0,last=0,rate=1,loop=true,playing=false,settings=opts.settings,angle='oblique';
 const original={near:camera.near,far:camera.far,min:controls.minDistance,max:controls.maxDistance,key:key.position.clone(),target:key.target.position.clone()};
 function paint(next){
  settings=next;if(!clip)return;
  performer.paint(next);render();
 }
 function draw(j){
  performer.draw(j);
  seek.value=j;out.textContent=(j+1)+' / '+clip.frames+' 帧';
  if(follow){
   const delta=vec().setFromMatrixPosition(head.matrixWorld).add(vec().set(0,.14*scale,0)).sub(controls.target);
   controls.target.add(delta);camera.position.add(delta);controls.update();
  }
  render();
 }
 function view(which){
  if(!root.visible)return false;
  angle=which;follow=which==='face';
  const dir=({default:[0,.08,1],oblique:[.85,.22,1],side:[1,.08,0],back:[0,.16,-1],top:[0,1,.001],face:[0,0,1]})[which]||[0,.08,1];
  const height=[2.09,2.09,2.94,1.55,2.05][idx]+(id==='child'?.24:id==='wife'?.13:0),face=which==='face';
  controls.target.set(0,scale*height*.47,0);
  if(face)controls.target.setFromMatrixPosition(head.matrixWorld).add(vec().set(0,.14*scale,0));
  const size=face?(id==='child'?.77:.58):Math.max(height,(idx===2?3.95:1.43)/camera.aspect);
  camera.position.fromArray(dir).normalize().multiplyScalar(scale*size*2.11).add(controls.target);
  controls.update();render();return true;
 }
 function stop(){cancelAnimationFrame(tick);playing=false;play.textContent='播放'}
 function step(now){
  if(!playing)return;
  time+=Math.min(.12,(now-last)/1000)*rate*clip.fps;last=now;
  if(time>=clip.frames){if(loop)time%=clip.frames;else{time=clip.frames-1;stop()}}
  if(+seek.value!==Math.floor(time))draw(Math.floor(time));
  if(playing)tick=requestAnimationFrame(step);
 }
 function start(){if(time>=clip.frames-1)time=0;playing=true;play.textContent='暂停';last=performance.now();tick=requestAnimationFrame(step)}
 function reset(){
  follow=false;root.visible=false;model.visible=true;base.visible=false;clock.hidden=true;clip=null;
  camera.near=original.near;camera.far=original.far;camera.updateProjectionMatrix();
  controls.minDistance=original.min;controls.maxDistance=original.max;
  key.position.copy(original.key);key.target.position.copy(original.target);restore();
 }
 async function choose(i){
  const token=++generation;stop();idx=i;
  buttons.forEach(b=>b.setAttribute('aria-pressed',i===Number(b.dataset.clip)));
  msg.textContent='';clock.hidden=true;
  const still=i===-2||i<0&&['wife','child'].includes(id);
  if(i<0&&!still){reset();return}
  if(still)i=idx=1;
  msg.textContent='正在载入'+labels[i]+'…';
  try{
   const data=await load(i);if(token!==generation)return;
   clip=data;time=0;follow=false;
   shade.scale.set(i===2?1.7:1.44,i===2?4.25:i===0?1.95:1.44,1);
   shade.position.z=i===3?.19:0;
   loop=preferredLoop??(i<3);
   const repeat=bar.querySelector('[data-move=loop]');
   repeat.setAttribute('aria-pressed',loop);
   seek.max=data.frames-1;clock.hidden=false;
   performer.bind(data);
   camera.near=.01;camera.far=70;camera.updateProjectionMatrix();controls.minDistance=.16;controls.maxDistance=20;
   key.position.set(-3,5,3);key.target.position.set(0,1,0);
   model.visible=false;root.visible=true;
   paint(settings);draw(still?101:0);view(still?'default':i===2?'side':'oblique');
   if(still){clock.hidden=true;msg.textContent='';return}
   msg.textContent=id==='child'?'双髻红绳 · 苔绿圆领衫':id==='wife'?'高髻花钗 · 橙衫朱裙':'原衣身与纸纹 · 袖摆随动作变形';
   if(!matchMedia('(prefers-reduced-motion: reduce)').matches)start();
  }catch(e){if(token===generation){reset();msg.textContent='载入失败，请重试';console.error(e)}}
 }
 bar.onclick=e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.dataset.clip!=null){choose(+b.dataset.clip);return}
  if(!clip)return;
  switch(b.dataset.move){
   case 'play':playing?stop():start();break;
   case 'rate':rate=rate===1?.5:1;b.textContent=rate+'×';break;
   case 'loop':loop=!loop;preferredLoop=loop;b.setAttribute('aria-pressed',loop);break;
   default:stop();time=Math.max(0,Math.min(clip.frames-1,+seek.value+(b.dataset.move==='prev'?-1:1)));draw(time);
  }
 };
 seek.oninput=()=>{stop();time=+seek.value;draw(time)};
 choose(['wife','child'].includes(id)?-1:-2);
 return {view,paint,dispose(){generation++;stop()}};
}
