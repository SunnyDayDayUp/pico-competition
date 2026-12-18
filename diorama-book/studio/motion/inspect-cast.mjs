globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1});
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as T from 'three';import fs from 'node:fs';
const root='../stories/sangetsuki-long/',book=JSON.parse(fs.readFileSync(root+'book.json'));
for(const [k,v] of Object.entries(book.collection).slice(0,12)){
let data=fs.readFileSync(root+v.model),g=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'');
g.scene.updateMatrixWorld(); console.log(k)
g.scene.traverse(m=>{if(m.isMesh&&[26,30,51,54,74].includes(parseInt(m.name))){const a=m.geometry.attributes.position;console.log("PTS",Array.from({length:10},(_,i)=>new T.Vector3().fromBufferAttribute(a,i).multiplyScalar(10000).round().toArray().join("/")).join(" "))}})
g.scene.traverse(m=>{if(m.isMesh&&[24,26,30,31,51,54,74].includes(parseInt(m.name))){let b=new T.Box3().setFromObject(m);console.log(m.name,b.min.toArray().map(a=>a.toFixed(3)).join(','),b.max.toArray().map(a=>a.toFixed(3)).join(','),new T.Vector3(1,0,0).transformDirection(m.matrixWorld).toArray().map(a=>a.toFixed(1)).join(','))}})
}
