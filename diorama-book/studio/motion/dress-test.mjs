import {verifySleeves} from './seams.mjs';
globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1});
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {wardrobe} from '../desktop/wardrobe.mjs';
import * as T from 'three';import fs from 'node:fs';import {gunzipSync} from 'node:zlib';
const root='../stories/sangetsuki-long/',book=JSON.parse(fs.readFileSync(root+'book.json'));
const batch=[['li-young','li',0],['li-poet','li',1],['li-river','li',3],['yuan','yuan',0],['yuan-riding','yuan',1],['yuan-bow','yuan',2],['attendant','attendant',0],['copyist','attendant',1]];
for(const [i,file] of JSON.parse(fs.readFileSync('motion/clips.json')).entries()){
 const data=fs.readFileSync(root+'media/'+file),len=data.readUInt32LE(12),m=JSON.parse(data.subarray(20,20+len)).extras;
 const bytes=gunzipSync(data.subarray(28+len)),off=bytes.byteOffset+2*m.indices, tags=new Uint8Array(bytes.buffer,off,m.vertices);
 const pos=new Int16Array(bytes.buffer,off+4*m.vertices,m.frames*(m.vertices+4)*3),stride=(m.vertices+4)*3;
 for(let j=stride;j<pos.length;j++)pos[j]+=pos[j-stride];
 for(const [name,id,member] of batch){
  if(process.argv[2]&&!process.argv[2].split(',').includes(name))continue;
  const buf=fs.readFileSync(root+book.collection[name].model),g=await new GLTFLoader().parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'');
  const meshes=[];g.scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
  const group=new T.Group(),dress=wardrobe(group,meshes,id,member);dress.bind({...m,tags,segment:i});
  const verify=verifySleeves(group);
  const parts=group.children[0].children.slice(i===2?-2:-1),path='/tmp/dress-'+i+'-'+name;
  const width=parts.reduce((a,o)=>a+o.geometry.attributes.position.array.length,0);
  const output=new Float32Array(width*m.frames),p=new T.BufferAttribute(new Float32Array(stride),3);
  for(let j=0;j<m.frames;j++){
   for(let q=0;q<stride;q++)p.array[q]=pos[j*stride+q]/10000;
   dress.update(p,new T.Vector3().fromBufferAttribute(p,m.vertices));
   try{verify()}catch(e){throw Error([name,i,j+1,e].join(" "))}
   let k=width*j;
   for(let o of parts){let a=o.geometry.attributes.position.array;output.set(a,k);k+=a.length}
  }
  fs.writeFileSync(path,output);console.log(name,i,m.frames,"closed");
 }
}
