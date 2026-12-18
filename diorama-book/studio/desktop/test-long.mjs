import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {frame} from './frame.mjs';

function get(item){
  const request={method:'GET',path:'/api/sangetsuki-long/'+item,size:0,revision:'',label:''};
  const res=spawnSync('python3',['-B','desktop/bridge.py'],{input:JSON.stringify(request)+'\n',maxBuffer:32*1024**2});
  assert.equal(res.status,0);
  const i=res.stdout.indexOf(10);
  assert.equal(JSON.parse(res.stdout.subarray(0,i))[0],200);
  return res.stdout.subarray(i+1);
}
globalThis.self=globalThis;
globalThis.createImageBitmap=async blob=>{
  const data=new DataView(await blob.arrayBuffer());
  if(data.getUint16(0)===0xffd8){assert.equal(data.getUint16(data.byteLength-2),0xffd9);return {width:1024,height:1024}}
  assert.equal(data.getUint32(0),0x89504e47);
  return {width:data.getUint32(16),height:data.getUint32(20)};
};
const {book,stage}=JSON.parse(get('book'));
assert.ok(stage>=4);
assert.equal(book.pages.length,12);
const errors=[];
const oldWarn=console.warn;
console.warn=(...args)=>{errors.push(args[0]);oldWarn(...args)};
let total=0;
const positions={},fingerprints=new Map();
function sameMesh(key,part){
  assert.ok(part,'missing '+key);
  const h=createHash('sha256');
  for(const attr of ['position','color','uv'])h.update(part.geometry.attributes[attr].array);
  const fingerprint=h.digest('hex');
  if(fingerprints.has(key))assert.equal(fingerprint,fingerprints.get(key),'shape or pigment changed on '+key);
  else fingerprints.set(key,fingerprint);
}
function rememberTransform(key,actor){
  assert.ok(actor,key);
  const saved=positions[key];
  if(saved)assert(actor.matrixWorld.elements.every((x,j)=>Math.abs(x-saved.elements[j])<1e-5),key+' discontinuity');
  else positions[key]=actor.matrixWorld.clone();
}
for (const [index,p] of book.pages.entries()){
  const i=index+1;
  const a=book.assets[p.id+'-mini'];
  assert.equal(a.approved,true);
  const history=a.prototypeHistory[a.prototypeVersion];
  assert.equal(history.model,a.prototype);
  const data=get(history.model);
  const {scene,animations}=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'');
  assert.equal(animations.length,1);
  const clip=animations[0];
  assert.ok(clip.validate());
  assert.equal(clip.duration,p.seconds);
  total+=clip.duration;
  const mixer=new T.AnimationMixer(scene);
  const action=mixer.clipAction(clip);
  action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
  const meshes=[];
  scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
  function seek(t){
    action.paused=false;mixer.setTime(t);scene.updateMatrixWorld(true);
    for(const o of meshes){
      assert(o.matrixWorld.elements.every(Number.isFinite));
      assert(!o.morphTargetInfluences||o.morphTargetInfluences.every(Number.isFinite));
    }
  }
  // In the departure spread a second, mounted Yuan is folded away at first.
  const part=id=>meshes.find(o=>parseInt(o.name,10)===id&&
    (![23,24,25,26].includes(id)||i<3||o.parent.name==='Yuan_seated'));
  const location=id=>part(id).getWorldPosition(new T.Vector3());
  seek(0);
  const camera=new T.PerspectiveCamera(31,1.5,.001,50);
  frame(camera,new T.Vector3(),new T.Vector3(),meshes,'default');
  assert.ok(camera.position.length()<2);
  for(const [t] of history.cues)seek(t);
  if([2,8,11].includes(i)){
    seek(({2:1.27,8:15,11:40})[i]);assert.ok(part(43).scale.x>.8);
    seek(clip.duration);assert(part(43).scale.x<.001);
  }else assert(!part(43));
  if([3,9,10,11].includes(i)){
    seek(i===9?27:3);
    for(const id of (i===3?[20,23]:[20,23,32])){
      positions[id]??=location(id);
      assert(positions[id].distanceTo(location(id))<.0001);
    }
  }
  assert.equal(a.prototypeVersion,'0.8');
  if([2,4,8].includes(i)){
    assert(a.prototypeHistory['0.7'].preview && a.prototypeHistory['0.7'].model!==a.prototype);
    assert(a.prototypeHistory['0.6'].preview && a.prototypeHistory['0.6'].model!==a.prototype);
    for(const id of ({2:[90,91],4:[93,94,95,96,97,98,99],8:[90,92,65,66,67,68,69,70,72,89]})[i])assert(part(id),'missing '+id);
    for(let f=0;f<=clip.duration*24;f++)seek(f/24);
  }
  if(['0.6','0.7','0.8'].includes(a.prototypeVersion)){
    const current=p.id+' '+i;
    for(const id of [1,2])sameMesh('book '+id,part(id));
    if([1,2,3,9,10,11,12].includes(i)){
      for(const id of [3,4,5,6,7,8,9,10,11,13,14,15,16,17,18,19]){
        assert(part(id),current+' missing valley part '+id);
        // The alarm has its own washes, elevated pine and coloured paper.
        if(i!==2||[15,16].includes(id))sameMesh('valley '+id,part(id));
      }
      assert.equal(Boolean(part(12)),i!==3,current);
    }
    if([1,2].includes(i)){
      for(const id of [20,21,22,23,24,25,26,27,28,29,30,31,35])sameMesh('approach '+id,part(id));
      seek(i===1?22:0);
      rememberTransform('falling leaf',part(35));
    }
    if([2,3,9].includes(i)){
      seek(i===2?16:i===3?2:0);
      for(const name of ['Horse','Attendant'])rememberTransform('arrival '+name,scene.getObjectByName(name));
    }
    if([3,9,10,11].includes(i)){
      for(const id of [20,21,22,23,24,25,26])sameMesh('conversation '+id,part(id));
      seek(i===3?31.99:0);
      rememberTransform('listener',scene.getObjectByName('Yuan_seated'));
    }
    if([9,10,11].includes(i)){
      seek(i===9?54.99:0);
      for(const id of [32,33,48]){
        sameMesh('writing '+id,part(id));
        rememberTransform('desk '+id,part(id));
      }
    }
    if(i===11||i===12)sameMesh('last reed',part(44));
    if(i===12)for(const id of [20,23,27,28,29,43])assert(!part(id));
  }
  if(i===1||i===2){
    assert(!part(46),'side road');
    for(const [name,leftX] of [['Horse',-.1575],['Attendant',-.1272]]){
      const actor=scene.getObjectByName(name);
      const checkRoad=t=>{
        seek(t);
        const y=-100*actor.position.z;
        const center=-1.75+3.05*Math.sin(.44*y+.5)+.06*y;
        assert(Math.abs(100*actor.position.x-center)<.002,name+' off road at '+t);
      };
      if(i===1){
        checkRoad(0);
        const start=actor.position.z;
        for(let t=1;t<=22;t++)checkRoad(t);
        assert(actor.position.z>start+.09);
        positions[name]=actor.matrixWorld.clone();
      }else{
        checkRoad(0);
        const prev=positions[name].elements;
        assert(actor.matrixWorld.elements.every((v,k)=>Math.abs(v-prev[k])<.00001));
        const baseScale=actor.scale.x;
        checkRoad(1.26);assert(Math.abs(actor.scale.x/baseScale-1.78)<.001);
        checkRoad(2.5);seek(14);assert(Math.abs(actor.scale.x-baseScale)<.001);
        seek(15);assert(Math.abs(actor.position.x-leftX)<.00001);
      }
    }
  }
  if(i===6){
    const officer=scene.getObjectByName('official');
    const writ=scene.getObjectByName('Writ');
    seek(10);const closed=part(62).scale.x;
    seek(15.5);assert(part(62).scale.x>5*closed);
    for(let t=15.5;t<=26.5;t+=.125){
      seek(t);
      assert(Math.abs(writ.position.x-officer.position.x-.0204)<.0001);
      assert(Math.abs(writ.position.y-officer.position.y-.0394)<.0001);
    }
    assert(Math.abs(officer.position.y-.0355)<.0001);
    const held=writ.position.x,delivery=officer.position.x;
    seek(31);assert(writ.position.x>held&&officer.position.x<delivery-.003&&officer.position.x>.026);
  }
  if(i===7){
    const li=scene.getObjectByName('RiverLi');
    const size=li.scale.clone();
    assert.equal(meshes.filter(m=>parseInt(m.name,10)===73).length,1);
    li.traverse(o=>assert(!clip.tracks.some(t=>t.name===o.name+'.scale')));
    let last=-1;
    for(let frame=0;frame<=600;frame++){
      seek(frame/24);
      assert(li.scale.equals(size)&&li.position.x>=last-.00001);
      last=li.position.x;
    }
    for(const t of [12.125,13.875]){seek(t);assert(li.position.y>.065)}
    seek(13);assert(Math.abs(li.position.y-.042)<.0001);
    seek(16);assert(location(77).y<.053);
    seek(24);assert(li.position.x>.16&&location(77).x<.20&&location(77).y<.055);
  }
  if(i===4){seek(2);assert(location(59).x<-.12);seek(42);assert(location(59).x>.1)}
  if(i===12){assert(!part(20));assert(location(44).z>.16);assert(location(44).y<.001)}
  seek(clip.duration);seek(0);seek(history.cues[0][0]);
  console.log(i,p.title,clip.duration,clip.tracks.length,'tracks');
  mixer.stopAllAction();mixer.uncacheRoot(scene);
}
assert.equal(errors.length,0);
console.log('OK',total,'seconds');
let links=0;
const items=Object.entries(book.collection||{});
assert(items.length>=41);
for(const [key,item] of items){
  const bytes=get(item.model);
  assert.equal('media/'+createHash('sha256').update(bytes).digest('hex')+'.glb',item.model);
  assert.equal(get(item.preview).readUInt32BE(),0x89504e47);
  const {scene,animations}=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  assert.equal(animations.length,0);
  const meshes=[];
  scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
  const camera=new T.PerspectiveCamera(31,1.5,.001,50);
  scene.updateMatrixWorld(true);
  frame(camera,new T.Vector3(),new T.Vector3(),meshes,'default');
  if(item.standalone){
    assert.deepEqual(item.uses,{});
    assert.deepEqual(item.origins,{});
    assert(meshes.length && Number.isFinite(camera.position.length()) && camera.position.length()>.001,key);
    assert.equal(item.triangles,meshes.reduce((sum,o)=>sum+(o.geometry.index||o.geometry.attributes.position).count/3*(o.isInstancedMesh?o.count:1),0));
    continue;
  }
  assert(meshes.length&&camera.position.length()>.001&&camera.position.length()<2,key);
  assert(item.uses[item.source]!=null);
  for(const [p,t] of Object.entries(item.uses)){
    const page=book.pages.find(x=>x.id===p);
    assert(page&&t>=0&&t<=page.seconds);
    assert.equal(book.assets[p+'-mini'].prototype,item.origins[p]);
    links++;
  }
}
assert.equal(errors.length,0);
console.log('OK',items.length,'static models,',links,'scene cues');
