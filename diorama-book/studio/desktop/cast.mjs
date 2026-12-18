import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {actor} from './bindings.mjs';
import {character,actionKeys,labels} from './motion.mjs';

// Stable identities, independent of the current page order and regenerated GLB hashes.
export const roles={
 li:['李徵',['li-young','li-poet','li-kneel','li-river']],
 yuan:['袁傪',['yuan','yuan-riding','yuan-bow','yuan-youth']],
 attendant:['小吏',['attendant','copyist']],officer:['旧日同年',['officer']],
 wife:['李徵之妻',['family']],child:['孩子',['family']],
 crowd:['看榜人',[],4,'golden-years',15],clerks:['官署同僚',[],2,'unsent',5]
};
export const actions=Object.fromEntries(['stand',...actionKeys].map((k,i)=>[k,['站立',...labels][i]]));
const assets=new Map();
let book;
async function library(){
 if(!book)book=fetch('/api/sangetsuki-long/book').then(r=>r.json()).then(d=>d.book).catch(e=>{book=null;throw e});
 return book;
}
async function source(id,member){
 const [,pieces,count,page,time]=roles[id],piece=pieces[member],b=await library();
 const a=piece?b.collection[piece]:b.assets[page+'-mini'],path=a.model||a.prototype;
 if(!assets.has(path))assets.set(path,new GLTFLoader().loadAsync('/api/sangetsuki-long/'+path).then(g=>{
  if(count&&g.animations.length){
   const mixer=new T.AnimationMixer(g.scene);mixer.clipAction(g.animations[0]).play();mixer.setTime(time);
  }
  if(id==='crowd')g.scene.rotation.y=Math.PI;
  g.scene.updateMatrixWorld(true);
  return g.scene;
 }).catch(e=>{assets.delete(path);throw e}));
 const model=await assets.get(path),meshes=[],parents=new Set();
 model.traverse(o=>{
  if(!o.isMesh||actor(o,page,piece)!==id)return;
  parents.add(o.parent);
  if(!count||[...parents].indexOf(o.parent)===member)meshes.push(o);
 });
 if(!meshes.length)throw Error('人物造型不存在');
 return meshes;
}
export async function createCharacter({id,member=0,action='stand',settings}){
 const role=Object.hasOwn(roles,id)&&roles[id];
 if(!role||!Number.isInteger(member)||member<0||member>=(role[2]||role[1].length))throw Error('未知人物造型');
 const meshes=await source(id,member);
 const rig=await character(meshes,id,member,action,settings??(await fetch('/api/sangetsuki-long/visual-library').then(r=>r.json())).settings);
 rig.root.name='人物库/'+id+'/'+member+'/'+action;
 rig.root.traverse(o=>{if(o.isMesh){o.castShadow=true;o.frustumCulled=false}});
 rig.dispose=()=>{
  rig.root.removeFromParent();
  rig.root.traverse(o=>{if(o.isMesh){o.geometry.dispose();for(const m of [o.material].flat())m.dispose()}});
 };
 return rig;
}

// Original stage groups carry position, heading and entrance/exit scale. Local +X is forward.
export function placeCharacter(parent,rig,id){
 const unit=.026/(id==='child'?.68:id==='attendant'?.91:id==='wife'?.95:1);
 rig.root.scale.multiplyScalar(unit);
 rig.root.rotation.y=Math.PI/2;
 parent.add(rig.root);
}

export function sceneCast({el,opts,meshes,time,refresh,focus}){
 const {page,story}=opts.context,slots=[],seen=new Map();
 let disposed=false,settings=opts.settings||{};
 for(const mesh of meshes){
  const id=actor(mesh,page),parent=mesh.parent;
  if(!roles[id]||!['23','29','50','53','73'].includes(String(parseInt(mesh.name))))continue;
  if(seen.has(parent))continue;
  const index=slots.filter(s=>s.id===id).length;
  const parts=meshes.filter(m=>m.parent===parent&&(actor(m,page)===id||
    (/^Horse/.test(parent.name)&&[20,21,22,45].includes(parseInt(m.name)))));
  const key=['cast',story,page,id,parent.name.toLowerCase().replace(/[^a-z0-9]/g,'')||index].join('-');
  const initial=['wife','child'].includes(id)?{id,member:0,action:'stand',start:0}:null;
  const saved=settings[key]?.id===id?settings[key]:null;
  const member=opts.focusActor===id?opts.member:
   ({poet:1,writer:1,friend:3,Copyist:1,RiverLi:3,Waist:2,Horse:1})[parent.name];
  const slot={key,id,index,parent,parts,initial,saved,member,seq:0,rig:null};
  slots.push(slot);seen.set(parent,slot);
 }
 if(!slots.length)return;
 function sync(t){
  for(const s of slots){
   if(!s.rig)continue;
   const active=t+1e-5>=s.choice.start;
   if(s.base)s.base.root.visible=!active&&s.parts.every(p=>p.visible);
   s.rig.root.visible=active&&s.parts.every(p=>p.visible);
   for(const m of s.parts)m.layers.set(active||s.base?1:0);
   if(s.rig.root.visible)s.rig.seek(Math.max(0,t-s.choice.start));
  }
 }
 async function apply(s,value){
  const seq=++s.seq,choice=value||s.initial;
  const rig=choice?await createCharacter({...choice,settings}):null;
  let base;
  try{
   if(s.initial&&choice.start>0)base=await createCharacter({...s.initial,settings});
  }catch(e){rig?.dispose();throw e}
  if(disposed||seq!==s.seq){rig?.dispose();base?.dispose();return false}
  s.base?.dispose();s.base=base;
  if(base)placeCharacter(s.parent,base,s.id);
  s.rig?.dispose();s.rig=rig;s.choice=choice;s.draft=value;
  for(const m of s.parts)m.layers.set(0);
  if(rig){
   placeCharacter(s.parent,rig,s.id);
   if(s.parent.name==='Waist')rig.root.position.y=-.022;
  }
  sync(time());refresh();return true;
 }
 const controller={sync,paint(next){settings=next;for(const s of slots){s.rig?.paint(next);s.base?.paint(next)}},dispose(){
  disposed=true;for(const s of slots){s.rig?.dispose();s.base?.dispose()}
 }};
 const restore=()=>Promise.all(slots.filter(s=>s.saved||s.initial).map(s=>apply(s,s.saved)));
 if(!el)return restore().then(()=>controller);
 const box=document.createElement('div');
 box.className='cast-motion scene-cast';
 box.innerHTML='<div class="cast-buttons"><strong>人物库</strong><select aria-label="场景人物"></select><select aria-label="人物造型"></select><select aria-label="人物动作"></select><button type="button" class="primary">保存到本场景</button></div><small role="status"></small>';
 el.querySelector('.duo').before(box);
 const [who,look,move]=box.querySelectorAll('select'),save=box.querySelector('button'),msg=box.querySelector('small');
 slots.forEach((s,i)=>who.add(new Option(roles[s.id][0]+(slots.some(o=>o!==s&&o.id===s.id)?' '+(s.index+1):''),i)));
 move.add(new Option('原剧情',''));
 for(const [key,name] of Object.entries(actions))move.add(new Option(name,key));
 who.selectedIndex=Math.max(0,slots.findIndex(s=>s.id===opts.focusActor));
 const current=()=>slots[who.selectedIndex];
 function select(){
  const s=current(),[,pieces,n]=roles[s.id],pending=s.draft!==undefined&&s.draft!==s.saved;
  const choice=pending?s.draft:s.saved;
  look.replaceChildren();
  const names={li:['青年','诗人','领命','夜奔'],yuan:['松下','赶路','长揖','同榜'],attendant:['引路','录诗']};
  for(let i=0;i<(n||pieces.length);i++)look.add(new Option(names[s.id]?.[i]||roles[s.id][0]+' '+(i+1),i));
  look.value=String(choice?.member??(n?s.index:s.member??0));look.hidden=look.length===1;
  move.value=choice?.action||'';move.options[0].text=s.initial?'默认站姿':'原剧情';
  msg.textContent=pending?'正在预览 · 尚未保存':s.saved?'已保存 · 从 '+s.saved.start.toFixed(1)+' 秒开始':'选择造型和动作，从当前时间开始预览';
  save.disabled=!pending;
 }
 who.onchange=select;
 async function preview(){
  const s=current();
  opts.pauseCast?.();
  if(!move.value&&this===look)move.value='stand';
  const value=move.value?{id:s.id,member:+look.value,action:move.value,start:time()}:null;
  msg.textContent='正在载入人物…';save.disabled=true;
  try{
   if(await apply(s,value)&&current()===s){
    msg.textContent=value?'预览中 · 从 '+value.start.toFixed(1)+' 秒开始，播放场景查看动作':'预览中 · 恢复默认';
    save.disabled=false;focus(s.id);
   }
  }catch(e){if(current()===s)msg.textContent='载入失败 · '+e.message}
 }
 look.onchange=move.onchange=preview;
 save.onclick=async()=>{
  const s=current();save.disabled=who.disabled=look.disabled=move.disabled=true;
  try{
   await opts.saveCast(s.key,s.draft);
   s.saved=s.draft;select();msg.textContent='已保存到本场景 · 人物服饰跟随人物库';
  }catch(e){msg.textContent=e.message;save.disabled=false}
  finally{who.disabled=look.disabled=move.disabled=false}
 };
 select();
 restore().catch(e=>{msg.textContent='人物载入失败 · '+e.message});
 return controller;
}

// The alternative players own their cameras and paths but use the same cast slots.
export async function stageCast(root,page){
 const meshes=[];
 root.traverse(o=>{if(o.isMesh)meshes.push(o)});
 const story='sangetsuki-long';
 const {settings}=await fetch('/api/'+story+'/visual-library').then(r=>r.json());
 return sceneCast({meshes,opts:{context:{story,page},settings},time:()=>0,refresh:()=>{}});
}
