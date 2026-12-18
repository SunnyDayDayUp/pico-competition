import {createCharacter,placeCharacter} from '../desktop/cast.mjs';

// Reuse the library's model, wardrobe and motion loader. Stage nodes own only
// placement, props and plot cues. Saved performances start at their exact time.
export async function previewCast(root,page,tracks){
 const story='sangetsuki-long';
 const response=await fetch('/api/'+story+'/visual-library',{cache:'no-store'});
 if(!response.ok)throw Error('人物库读取失败');
 const {settings}=await response.json();
 const players=await Promise.all(tracks.map(async track=>{
  const {node,id,member,clips}=track;
  const parent=root.getObjectByName(node);
  if(!parent)throw Error('缺少出场节点 '+node);
  const key=['cast',story,page,id,node.toLowerCase().replace(/[^a-z0-9]/g,'')].join('-');
  const saved=settings[key]?.id===id?settings[key]:null;
  const options=clips.map(action=>({id,member,action}));
  if(saved)options.push(saved);
  const rigs=await Promise.all(options.map(async choice=>{
   const rig=await createCharacter({...choice,settings});
   placeCharacter(parent,rig,id);
   rig.root.visible=false;
   return rig;
  }));
  const cue=track.prepare?.(parent,rigs);
  return t=>{
   const override=saved && t>=saved.start;
   const [index,seconds]=override?[clips.length,t-saved.start]:track.at?.(t)??[0,t];
   const rig=rigs[index];
   for(const r of rigs)r.root.visible=r===rig;
   if(!parent.visible)return;
   rig.seek(seconds);
   cue?.(t,index,rig);
  };
 }));
 const sync=t=>players.forEach(update=>update(t));
 sync(0);
 return {sync};
}
