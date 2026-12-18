import {frame,views} from './frame.mjs';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

function read(path) {
  const meta={path,method:'GET',size:0,revision:'',label:''};
  const r=spawnSync('python3',['-B','desktop/bridge.py'],{input:JSON.stringify(meta)+'\n',maxBuffer:32*1024**2});
  assert.equal(r.status,0,r.stderr.toString());
  const n=r.stdout.indexOf(10);
  const [code,type]=JSON.parse(r.stdout.subarray(0,n));
  assert.equal(code,200);
  return {type,data:r.stdout.subarray(n+1)};
}
const page='/api/sangetsuki-demo/';
const {book,stage}=JSON.parse(read(page+'book').data);
assert.ok(stage>=4);
const reunion=book.assets['reunion-mini'];
assert.ok(reunion.prototypeHistory['0.1'].approved);
assert.ok(reunion.prototypeHistory['0.2'].approved);
for(const [route,count] of [[reunion.prototype,30],[reunion.prototypeHistory['0.2'].model,28],[book.assets['farewell-mini'].prototype,41],[book.assets['farewell-mini'].prototypeHistory['0.2'].model,5],[reunion.prototypeHistory['0.1'].model,19]]){
const {type,data}=read(page+route);
assert.equal(type,'model/gltf-binary');
assert.deepEqual(data,readFileSync('../stories/sangetsuki-demo/'+route));
// Node does not supply a browser bitmap decoder. Check embedded PNGs independently.
globalThis.self=globalThis;
let images=0;
globalThis.createImageBitmap=async blob=>{
  const png=new DataView(await blob.arrayBuffer());
  assert.equal(png.getUint32(0),0x89504e47);
  images++;
  return {width:png.getUint32(16),height:png.getUint32(20)};
};
const {scene,animations}=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'');
const meshes=[];
scene.traverse(m=>{if(m.isMesh)meshes.push(m)});
assert.ok(images>0);
const box=new T.Box3().setFromObject(scene),size=box.getSize(new T.Vector3()),center=box.getCenter(new T.Vector3());
console.log(meshes.length,images,size.toArray(),meshes.map(m=>m.name));
const span=Math.max(...size.toArray());
const camera=new T.PerspectiveCamera(31,1,span*.001,span*24);
const rays=new T.Raycaster(),point=new T.Vector3();
assert.equal(meshes.length,count);
if(count===28||count===30){
  const light=scene.children.find(x=>x.isPointLight);
  assert.ok(light && Math.abs(light.intensity-.00145)<.00001);
  assert.ok(meshes[27].material.emissiveIntensity>=3);
  const group=meshes.filter(o=>parseInt(o.name)>=20&&parseInt(o.name)<=28);
  frame(camera,new T.Vector3(),center,group,'default');
  rays.setFromCamera({x:0,y:0},camera);
  assert.ok(rays.intersectObjects(group,false).length);
}
for(const view of Object.keys(views))for(const aspect of [.85,1.5,2,2.7]){
  camera.aspect=aspect;
  camera.updateProjectionMatrix();
  frame(camera,new T.Vector3(),center,meshes,view);
  const limits=new T.Box3();
  for(const m of meshes){
    const p=m.geometry.attributes.position;
    for(let i=0;i<p.count;i++)limits.expandByPoint(point.fromBufferAttribute(p,i).applyMatrix4(m.matrixWorld).project(camera));
  }
  rays.setFromCamera({x:0,y:0},camera);
  const hit=rays.intersectObjects(meshes,false)[0];
  if(count!==5)assert.ok(hit);
  assert.ok(limits.min.x>=-.911 && limits.min.y>=-.911 && limits.max.x<=.911 && limits.max.y<=.911);
  assert.ok(limits.min.z>=-1 && limits.max.z<=1);
}
for(const mesh of meshes){
  frame(camera,new T.Vector3(),center,[mesh],'default');
  assert.ok(camera.position.toArray().every(Number.isFinite));
}
if(count===41){
  assert.equal(animations.length,1);
  const clip=animations[0];
  assert.equal(clip.duration,52);
  const mixer=new T.AnimationMixer(scene);
  const action=mixer.clipAction(clip);
  action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
  const part=i=>meshes.find(m=>parseInt(m.name)===i);
  const pos=i=>part(i).getWorldPosition(new T.Vector3());
  const go=t=>{action.paused=false;mixer.setTime(t);scene.updateMatrixWorld(true);
    for(const mesh of meshes)assert.ok(mesh.matrixWorld.elements.every(Number.isFinite),mesh.name+' at '+t)};
  const state=()=>meshes.flatMap(m=>[...m.matrixWorld.elements,...(m.morphTargetInfluences||[])]);
  go(1);const wrist=pos(36).y;
  go(4);assert.ok(pos(36).y>wrist);
  go(21);const still=state();
  go(26);assert.ok(state().every((x,i)=>Math.abs(x-still[i])<.00001));
  for(let k=39*24;k<43*24;k++){
    go(k/24);
    assert.ok(part(20).parent.scale.x<.001 || part(40).parent.scale.x<.001,'two horses at '+k/24);
  }
  go(44);assert.ok(part(23).parent.scale.x<.001);
  assert.ok(part(40).parent.scale.x>.1&&part(42).parent.scale.x>.1);
  const midway=pos(40);
  go(47);assert.ok(pos(40).z<midway.z);
  go(52);assert.ok(pos(35).x<-.25&&pos(35).y<.001&&pos(35).z>.16);
  assert.ok(part(40).parent.scale.x<.001&&part(42).parent.scale.x<.001);
  go(0);assert.ok(part(23).parent.scale.x>.9);
  console.log('OK · 52s farewell, pause, departure, edge effects, replay');
}
if(count===30){
  assert.equal(animations.length,1);
  const clip=animations[0];
  assert.equal(clip.duration,38);
  assert.equal(clip.tracks.length,19);
  const mixer=new T.AnimationMixer(scene);
  const action=mixer.clipAction(clip);
  action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
  const part=i=>meshes.find(m=>parseInt(m.name)===i);
  const go=t=>{action.paused=false;mixer.setTime(t);scene.updateMatrixWorld(true)};
  go(.8);
  assert.ok(part(34).scale.x>.9);
  assert.ok(part(17).morphTargetInfluences.some(w=>w>.35));
  go(.32);
  assert.ok(Math.abs(part(27).quaternion.z)>.12);
  assert.ok(part(27).position.distanceTo(part(28).position)<1e-6);
  go(5.4);
  assert.ok(part(35).position.y>.04);
  assert.ok(part(34).scale.x<.001);
  go(10);assert.ok(part(17).morphTargetInfluences.every(w=>w<.001));
  const fallen=part(35).position.clone();
  assert.ok(fallen.x<-.25 && Math.abs(fallen.y)<.001);
  go(38);assert.ok(fallen.distanceTo(part(35).position)<1e-6);
  go(0);assert.ok(part(35).position.y>.12);
  console.log('OK · 38s one-shot animation, 19 tracks, seek and replay');
}
console.log('OK · 20 camera fits and',count,'solo views');
}

