import * as T from 'three';
// Approach on an arc, square up, then slide the last few units along the joint.
const paths={
 base:[-176,100,65,0,.25,0],
 slide:[340,70,34,.06,.18,.09],
 post:[126,294,56,.25,0,.46],
 wall:[34,148,-256,-.38,.18,0],
 tile:[92,175,66,.42,.17,.13],
 drop:[20,235,15,.08,0,.1],
 paper:[25,68,154,-.29,.48,.13],
 pave:[51,112,37,.51,.18,.28],
 rise:[12,-65,4,-.08,.04,.04],
 garden:[110,83,-100,.08,.12,0]
};
const landscape=[
 [/城郭.*侧院/,1.48],[/云海/,6.85],[/天际/,7.55],[/远景/,8.36],
 [/榜亭.*杏林|城墙|西侧.*探/,9.66],[/桥下.*行云/,12.72],
 [/官署.*春树|东侧.*杏花|桥头/,16.9],[/山脚|庭院.*倚/,25.5]
];
export function chapters(scene,story=false){
 const parts=[];
 scene.traverse(o=>{
   if(!o.isMesh)return;
   let spec=o.userData.fit;
   if(!spec){
     const match=landscape.find(([test])=>test.test(o.name));
     if(!match)return;
     spec={start:match[1],axis:'garden',duration:1.3,sign:1}
   }
   o.geometry.computeBoundingBox();
   const pivot=o.geometry.boundingBox.getCenter(new T.Vector3());
   if(story&&o.name.includes("路板")&&spec.start<8)spec={...spec,start:spec.start-1};
   if(story){
     // Finish the upper lane while Li is still west of the bridge.
     if(o.name.includes('路板')&&spec.start>=20)spec={...spec,start:spec.start-3.6,axis:'rise'};
     if(/桥下.*行云/.test(o.name))spec={...spec,start:8.1,axis:'rise'};
     if(o.name.includes('石阶'))spec={...spec,axis:'rise'};
     // Approach from the outside of the court, away from the stairway.
     if(/^04/.test(o.parent.name)&&/庭柱|厢墙|格扇/.test(o.name))spec={...spec,sign:1};
     if(o.name.includes('望柱'))spec={...spec,axis:'rise'};
   }
   parts.push({o,...spec,pivot,home:o.position.clone(),offset:new T.Vector3()})
 });
 const {smoothstep}=T.MathUtils;
 return t=>{
   let dirty=false;
   for(const p of parts){
     const f=T.MathUtils.clamp((t-p.start)/p.duration,0,1);
     if(f===p.prev)continue;
     dirty=true;p.prev=f;
     const {o,axis,sign,pivot,home,offset}=p;
     o.visible=f>0;o.position.copy(home);o.rotation.set(0,0,0);o.scale.setScalar(1);
     if(f===0||f===1)continue;
     const [x,y,z,a,b,c]=paths[axis];
     const travel=1-smoothstep(f,0,.79),align=1-smoothstep(f,0,.68);
     const lock=(1-smoothstep(f,.72,1))*(axis==='pave'?12:22);
     const lift=4*f*(1-f)*travel*(axis==='pave'?36:94);
     o.rotation.set(a*align,b*align*sign,c*align*sign);
     // Only ease the entry. At the joint the component is rigid and full-size.
     const scale=smoothstep(f,0,axis==='garden'?.85:.29);
     o.scale.setScalar(scale);
     o.position.add(pivot).sub(offset.copy(pivot).multiplyScalar(scale).applyQuaternion(o.quaternion));
     o.position.x+=sign*(x*travel+(axis==='slide'?lock:0));
     o.position.z+=z*travel+(axis==='paper'?lock:0);
     if(axis==="rise"){o.position.y+=y*travel-6*(1-smoothstep(f,.72,1));continue}
     o.position.y+=y*travel+lift+(['slide','paper'].includes(axis)?0:lock)
   }
   return dirty
 }
}

// The standalone construction demo uses the original assembly clock.
// Story mode gives each approach its own lead time and keeps the walkway rigid.
export function narrative(book){
 const build=chapters(book,true),houses=[];
 book.traverse(o=>{
   if(!o.children.length)return;
   const n=Number(o.name.slice(0,2));
   if(n>=1&&n<=3)houses.push({o,n,scale:o.scale.y})
 });
 return t=>{
   if(t===Infinity){for(const {o,scale} of houses)o.scale.y=scale;build(Infinity);return Infinity}
   const keys=[[0,4.85],[1.1,6.78],[4,7.77],[8.55,12.83],[16.9,12.87],[20.65,16.22],[22.95,20.72],[23.88,22.39],[26.2,23.83],[27.6,23.87],[32.65,29.3],[44,32]];
   const i=Math.min(keys.length-2,keys.findLastIndex(k=>k[0]<=t));
   const [a,x]=keys[i],[b,y]=keys[i+1];
   const clock=T.MathUtils.lerp(x,y,(t-a)/(b-a));
   build(clock);
   for(const {o,n,scale} of houses){
     const start=[0,5.8,22.3,29.7][n];
     o.scale.y=scale*(1-.79*T.MathUtils.smootherstep(t,start,start+1.45))
   }
   return clock
 }
}
