// Measure contact in the exported GLB, after parent turns, scale and animation sampling.
// All values from Three.js are metres. We track the centre of each sole independently.
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
globalThis.self=globalThis;
globalThis.createImageBitmap=async()=>({width:1,height:1});
const root=new URL('../../stories/sangetsuki-long/',import.meta.url);
const book=JSON.parse(readFileSync(new URL('book.json',root)));
const tests=[
  [1,'小吏',0,22],[1,'马腿',0,22],[2,'小吏',.1,14.6],[2,'马腿',2.75,14.4],
  [4,'李徵',1,10],[4,'李徵',17,24],[4,'李徵',27,37],
  [6,'官靴',15.75,24.75],[7,'赤足',4.5,11.5],[7,'赤足',16.25,22.75],
  [9,'小吏',15.5,18.125],[11,'马腿',44.4,51.5],[11,'小吏',46.75,53.25]
];
let active,mixer,scene,action;
for(const [page,id,from,to] of tests){
  if(page!==active){
    active=page;
    const p=book.pages[page-1];
    const file=process.argv.includes('--build')?'build/'+p.id+'-v0.8.glb':book.assets[p.id+'-mini'].prototype;
    const data=readFileSync(new URL(file,root));
    const gltf=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'');
    scene=gltf.scene;mixer=new T.AnimationMixer(scene);
    action=mixer.clipAction(gltf.animations[0]);
    action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
  }
  const feet=[];
  scene.traverse(o=>{if(o.isMesh&&o.name.includes(id)&&([6,7].includes(page)||o.name.includes('足底')))feet.push(o)});
  assert.equal(feet.length,id==='马腿'?4:2,id+' '+page);
  let prev,peak=0,count=0,locked=0;
  const travel=feet.map(()=>0);
  for(let f=Math.ceil(from*24);f<=Math.floor(to*24);f++){
    action.paused=false;mixer.setTime(f/24);scene.updateMatrixWorld(true);
    const next=feet.map(o=>o.getWorldPosition(new T.Vector3()));
    if(prev){
      const steps=next.map((v,i)=>v.distanceTo(prev[i])*1000);
      const min=Math.min(...steps);
      steps.forEach((v,i)=>travel[i]+=v);
      peak=Math.max(peak,min);
      count++;if(min<.01)locked++;
    }
    prev=next;
  }
  console.log(page,id,from,to,'support <0.01 mm:',locked+'/'+count,'max minimum motion (mm):',peak.toFixed(4),'travel (mm):',travel.map(t=>t.toFixed(1)).join(' '));
  assert(travel.every(t=>t>8),'each foot must advance');
  assert.equal(locked,count,"lost support at "+page+" "+id);
}
