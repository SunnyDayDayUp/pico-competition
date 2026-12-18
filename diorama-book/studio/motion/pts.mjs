globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1});
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as T from 'three';import fs from 'node:fs';
const root='../stories/sangetsuki-long/',book=JSON.parse(fs.readFileSync(root+'book.json'));
for(const [k,v] of Object.entries(book.collection).slice(0,12)){
let data=fs.readFileSync(root+v.model),g=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'');
g.scene.updateMatrixWorld()
g.scene.traverse(m=>{if(m.isMesh&&[23,29,49,50,53,73].includes(parseInt(m.name))&&m.geometry.index.count>900){const a=m.geometry.attributes;let c=i=>new T.Color().fromBufferAttribute(a.color,m.geometry.index.getX(i*3)).getHexString()
let runs=[],start=0;for(let j=1;j<=m.geometry.index.count/3;j++){if(j==m.geometry.index.count/3||c(j)!=c(start)){if(j-start>5)runs.push([start,j-start,c(start)].join('/'));start=j}}
if(k==="li-poet"){let g=m.geometry;for(let t of [18,58,98,236,284,704]){console.log(t,c(t),Array.from({length:6},(_,i)=>new T.Vector3().fromBufferAttribute(a.position,g.index.getX(t*3+i)).multiplyScalar(10000).round().toArray().join(",")).join(" "))}}}})}