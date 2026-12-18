import {ensemble,lines} from './ensemble.mjs';
import * as T from 'three';
import data from './route.json';
const {samples,markers}=data,stops=markers.map(i=>samples[i][3]),length=stops.at(-1);
const V=T.Vector3,Q=T.Quaternion,up=new V(0,1,0),S=2510;
const {clamp,smoothstep,smootherstep,lerp}=T.MathUtils;
function at(d){
 d=clamp(d,0,length);
 let i=0,j=samples.length-1;
 while(j-i>1){const k=(i+j)>>1;if(samples[k][3]<=d)i=k;else j=k}
 const a=samples[i],b=samples[j];
 return new V(...a).lerp(new V(...b),(d-a[3])/(b[3]-a[3]))
}
function yaw(d){
 const v=at(d+21).sub(at(d-21));
 let a=Math.atan2(-v.z,v.x);
 for(const stop of stops.slice(1)){
   const goal=stop===stops[2]?Math.PI/2:0;
   a+=Math.atan2(Math.sin(goal-a),Math.cos(goal-a))*(1-smoothstep(Math.abs(stop-d),0,56))
 }
 return a
}
// Probe only walkable triangles, including the top of each separate stair tread.
function ground(book,unit){
 const grid=new Map(),cell=v=>Math.floor(v/32),key=(x,z)=>x*1000+z;
 book.updateMatrixWorld(true);
 book.traverse(o=>{
   if(!o.isMesh)return;
   const n=o.name,p=o.geometry.attributes.position;
   const count=/地台|门阶|门台|归家庭院|归家连廊|桥台/.test(n)?p.count:/云台/.test(n)?288:/路板|石阶/.test(n)?72:/拱券/.test(n)?36:0;
   const vertex=i=>new V().fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld).divideScalar(unit).add(new V(768,0,0));
   for(let i=0;i<count;i+=3){
     const a=vertex(i),b=vertex(i+1),c=vertex(i+2);
     for(let x=cell(Math.min(a.x,b.x,c.x));x<=cell(Math.max(a.x,b.x,c.x));x++)
       for(let z=cell(Math.min(a.z,b.z,c.z));z<=cell(Math.max(a.z,b.z,c.z));z++){
         const k=key(x,z);if(!grid.has(k))grid.set(k,[]);grid.get(k).push([a,b,c])
       }
   }
 });
 const ray=new T.Ray(new V(),new V(0,-1,0)),hit=new V();
 return (x,z)=>{
   ray.origin.set(x,900,z);let y=-Infinity;
   for(const t of grid.get(key(cell(x),cell(z)))||[])if(ray.intersectTriangle(...t,false,hit))y=Math.max(y,hit.y);
   return y
 }
}
const edges=samples.filter((p,i)=>i&&samples[i-1][1]-p[1]>10).map(p=>p[3]);
const contacts=[0];
function strides(end){
 const from=contacts.at(-1),n=Math.ceil((end-from)/31);
 for(let i=1;i<=n;i++)contacts.push(lerp(from,end,i/n))
}
strides(stops[1]);strides(stops[2]);strides(edges[0]-13);
for(let k=1;k<edges.length;k++)contacts.push((edges[k-1]+edges[k])/2);
contacts.push(edges.at(-1)+14);strides(length);
export function trail(scene,unit,glb,book){
 const root=new T.Group();root.scale.setScalar(unit);root.position.x=-768*unit;scene.add(root);
 const actor=glb.scene.getObjectByName('li');root.add(actor);actor.scale.setScalar(S);
 const mixer=new T.AnimationMixer(actor);
 mixer.clipAction(glb.animations[0]).play();
 const height=ground(book,unit);
 const limb=(n,a,b)=>{
   const v=b.clone().sub(a);n.position.copy(a);n.scale.y=v.length()/.01;
   n.quaternion.setFromUnitVectors(up,v.normalize())
 };
 const group=name=>actor.children.filter(m=>m.name.includes(name));
 const hem=group('衣褶')[0];
 function raiseForGround(mesh,position,rotation,cutoff){
   const attr=mesh.geometry.attributes.position,pt=new V();
   let raise=0;
   for(let i=0;i<attr.count;i++){
     if(attr.getY(i)>cutoff)continue;
     pt.fromBufferAttribute(attr,i).multiplyScalar(S).applyQuaternion(rotation).add(position);
     raise=Math.max(raise,height(pt.x,pt.z)+.1-pt.y);
   }
   return raise
 }
 const legs=group('足底').map((shoe,i)=>{
   const side=Math.sign(shoe.position.z);
   const rim=[new V()];
   for(let j=0;j<12;j++)for(const r of [.5,1]){
     const a=j*Math.PI/6;rim.push(new V((.00035+.00369*Math.cos(a))*S*r,0,.0017*Math.sin(a)*S*r))
   }
   const marks=contacts.filter((d,j)=>j%2===i||stops.includes(d)).map(d=>{
     const a=yaw(d),p=at(d),rotation=new Q().setFromAxisAngle(up,a);
     p.add(new V(0,0,side*7.2).applyQuaternion(rotation));
     const slope=(x,z)=>{
       const v=new V(x,0,z).applyQuaternion(rotation);
       return Math.atan2(height(p.x+v.x,p.z+v.z)-height(p.x-v.x,p.z-v.z),2*v.length())
     };
     const pitch=slope(7,0),roll=slope(0,3);
     rotation.multiply(new Q().setFromEuler(new T.Euler(-roll,0,pitch)));
     p.y=-Infinity;
     for(const v of rim){const r=v.clone().applyQuaternion(rotation);p.y=Math.max(p.y,height(p.x+r.x,p.z+r.z)-r.y)}
     p.y+=.17;
     if(!Number.isFinite(p.y))throw Error('足底缺少支撑');
     return {d,p,rotation}
   });
   return {side,shoe,marks,upper:group('膝')[i],lower:group('胫')[i]}
 });
 const cast=ensemble(glb.scene,root,actor,height);
 function pose(d,time,t){
   mixer.setTime(time);
   const p=at(d);
   p.y=0;for(let i=-12;i<=12;i+=2)p.y+=at(d+i).y/13;
   actor.position.copy(p);const turn=Math.PI*smootherstep(t,19.34,20.14)*(1-smootherstep(t,20.55,21.17));
   actor.rotation.set(0,yaw(d)+turn,0);
   cast.stage(t);
   actor.position.y+=raiseForGround(hem,actor.position,actor.quaternion,.011);
   const inv=actor.quaternion.clone().invert();
   for(const {side,shoe,marks,upper,lower} of legs){
     const j=Math.min(marks.length-2,marks.findLastIndex(v=>v.d<=d));
     const a=marks[j],b=marks[j+1],span=b.d-a.d;
     const f=smootherstep((d-a.d)/span,stops.includes(a.d)?0:.25,stops.includes(b.d)?1:.75);
     const q=a.p.clone().lerp(b.p,f),lift=Math.sin(Math.PI*f);
     q.y+=lift*(12+Math.abs(a.p.y-b.p.y)*.53);
     const rotation=a.rotation.clone().slerp(b.rotation,f);
     if(turn>0){
       const pivot=new Q().setFromAxisAngle(up,turn);
       q.sub(p).applyQuaternion(pivot).add(p);rotation.premultiply(pivot)
     }
     q.y+=raiseForGround(shoe,q,rotation,.001);
     shoe.position.copy(q.sub(actor.position).applyQuaternion(inv).divideScalar(S));
     shoe.quaternion.copy(inv).multiply(rotation);
     const ankle=new V(-.00084,.0016,0).applyQuaternion(shoe.quaternion).add(shoe.position);
     const hip=new V(0,.0189-.009*smootherstep(t,39.7,41.85),.00237*side);
     const knee=hip.clone().lerp(ankle,.51);
     knee.x+=.62*Math.sqrt(Math.max(.0000018,.0092**2-.25*hip.distanceToSquared(ankle)))+.0013*lift;
     limb(upper,hip,knee);limb(lower,knee,ankle)
   }
 }
 // Map the source prop cues to the actual arrival times on the rebuilt page.
 const times=[0,1.55,10.75,21,24.26,26.5,36.8,44];
 const source=[0,1,10,17,23.4,27,36,43.95];
 const distances=[0,0,stops[1],stops[1],stops[2],stops[2],length,length];
 function step(t){
   const i=Math.min(6,times.findLastIndex(v=>v<=t));
   const u=clamp((t-times[i])/(times[i+1]-times[i]),0,1);
   const d=lerp(distances[i],distances[i+1],u);
   pose(d,lerp(source[i],source[i+1],u),t);
   const [,speaker,line]=lines.findLast(l=>l[0]<=t);
   return {done:t>=44,info:(speaker?speaker+'　':'')+line,target:actor.position,people:cast.people}
 }
 step(0);return {root,step,actor,height,people:cast.people}
}
