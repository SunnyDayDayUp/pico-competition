import {previewCast} from '../preview-cast.mjs';
import {MathUtils} from 'three';
const ease=MathUtils.smootherstep;

// Stage a gesture on the library's still pose. Always sample the resting
// coordinates, so scrubbing backwards produces the same sleeve and hand pose.
function gesture(rig){
 const parts=[];
 for(const mesh of rig.root.children){
  if(!mesh.isMesh||!mesh.matrixAutoUpdate)continue;
  const p=mesh.geometry.attributes.position;
  if(!p)continue;
  const weights=[];
  for(let i=0;i<p.count;i++){
   const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
   const w=ease(z,.12,.275)*ease(y,.72,.99)*(1-ease(y,1.15,1.41));
   if(w)weights.push([i,x,y,z,w]);
  }
  if(weights.length)parts.push({p,weights});
 }
 let last,previous;
 return (lift,reach)=>{
  if(last===lift&&previous===reach)return;
  previous=reach;
  last=lift;
  for(const {p,weights} of parts){
   for(const [i,x,y,z,w] of weights)p.setXYZ(i,x,y+w*lift,z+w*reach);
   p.needsUpdate=true;
  }
 };
}

export async function fourPerformers(root){
 const intervals=[[1.55,10.75],[21,24.26],[26.5,36.8]];
 let receiving;
 const tracks=[
  {node:'li',id:'li',member:0,clips:['stand','walk'],at(t){
   for(const [a,b] of intervals)if(t>=a&&t<b)return [1,t-a];
   return [0,0];
  },prepare(parent,[still]){
   const hands=gesture(still);
   const hat=parent.children.find(m=>m.name.includes('官帽'));
   const bag=parent.children.find(m=>m.name.includes('书箱'));
   return (t,index,rig)=>{
    const low=ease(t,39.7,41.85);
    const raise=ease(t,24.3,24.95)-ease(t,25,25.75)+ease(t,38.25,38.94)-ease(t,39.05,40.5);
    const pick=1-ease(t,.1,1.42);
    still.root.rotation.x=.18*low+.18*pick;
    still.root.scale.y=.026*(1-.16*low);
    hands(.49*raise-.35*pick+.05*low,.14*(1-raise)-.05*low);
    const hand=rig.grip(1);
    if(t<23.5){
     if(index===0)hand.lerp(rig.grip(0),.5);
     bag.position.copy(hand);
     bag.position.x-=.0138;
     bag.position.y-=.028;
    }else{
     const head=rig.head.matrix.elements;
     const worn=ease(t,23.65,25)*(1-ease(t,39.05,40.5));
     hand.lerp(rig.grip(0),.5);
     hand.y+=.0008;
     hat.position.copy(hand);
     hat.position.x+=(head[14]*.026-hand.x)*worn;
     hat.position.y+=((head[13]+.18)*.026-hand.y)*worn;
     hat.position.z*=1-worn;
    }
   };
  }},
  {node:'friend',id:'yuan',member:3,clips:['stand'],prepare(parent,[still]){
   const hands=gesture(still);
   return t=>{
    const call=[12,13.2,19.1].reduce((v,a)=>v+Math.sin(Math.PI*ease(t,a,a+1.06)),0);
    hands(.33*call,.08*call);
   };
  }},
  ...root.children.filter(o=>o.name.startsWith('extra')).map(({name:node},member)=>({node,id:'crowd',member,clips:['stand']})),
  {node:'wife',id:'wife',member:0,clips:['stand']},
  {node:'child',id:'child',member:0,clips:['stand','walk'],
   at:t=>t>=35.25&&t<37.35?[1,t-35.25]:[0,0],
   prepare(parent,[still]){
    const hands=gesture(still);
    return (t,index,rig)=>{
     receiving=rig;
     const reach=ease(t,37.2,38.55)-.3*ease(t,41.5,42.4);
     hands(.34*reach,.15*reach);
    };
   }}
 ];
 const cast=await previewCast(root,'golden-years',tracks);
 for(const {node} of tracks){
  for(const part of root.getObjectByName(node).children){
   if(part.isMesh&&[53,54].includes(parseInt(part.name)))part.visible=false;
  }
 }
 const li=root.getObjectByName('li'),hat=li.children.find(m=>m.name.includes('官帽'));
 return {sync(t){
  cast.sync(t);
  if(t<39.05||!receiving)return;
  const palms=receiving.grip(0).lerp(receiving.grip(1),.5);
  const child=receiving.root.parent;
  child.updateMatrix();li.updateMatrix();
  palms.applyMatrix4(child.matrix).applyMatrix4(li.matrix.clone().invert());
  hat.position.lerp(palms,ease(t,39.05,41.6));
 }};
}
