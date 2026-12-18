import {verifySleeves} from './seams.mjs';
globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1});
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {wardrobe} from '../desktop/wardrobe.mjs';
import * as T from 'three';import fs from 'node:fs';import {gunzipSync} from 'node:zlib';
const root='../stories/sangetsuki-long/',book=JSON.parse(fs.readFileSync(root+'book.json'));
const batch=[['family','wife',0],['li-young','li',0],['li-poet','li',1],['li-river','li',3],['yuan','yuan',0],['yuan-riding','yuan',1],['yuan-bow','yuan',2],['attendant','attendant',0],['copyist','attendant',1]];
for(const [i,file] of JSON.parse(fs.readFileSync('motion/clips.json')).entries()){
 const data=fs.readFileSync(root+'media/'+file),len=data.readUInt32LE(12),m=JSON.parse(data.subarray(20,20+len)).extras;
 const bytes=gunzipSync(data.subarray(28+len)),off=bytes.byteOffset+2*m.indices, tags=new Uint8Array(bytes.buffer,off,m.vertices);
 const pos=new Int16Array(bytes.buffer,off+4*m.vertices,m.frames*(m.vertices+4)*3),stride=(m.vertices+4)*3;
 for(let j=stride;j<pos.length;j++)pos[j]+=pos[j-stride];
 for(const [name,id,member] of batch){
  if(process.argv[2]&&!process.argv[2].split(',').includes(name))continue;
  const buf=fs.readFileSync(root+book.collection[name].model),g=await new GLTFLoader().parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'');
  const meshes=[];g.scene.traverse(o=>{if(o.isMesh&&!o.name.includes("006"))meshes.push(o)});
  const group=new T.Group(),dress=wardrobe(group,meshes,id,member);dress.bind({...m,tags,segment:i,pos,stride});
  const verify=verifySleeves(group);
  const parts=group.children[0].children.slice(i===2?-2:-1),path='/tmp/dress-'+i+'-'+name;
  const parts2=group.children[0].children.filter(o=>o.geometry.name.startsWith("wife-")||o.geometry.name.startsWith("closed-"));
  const meta={},pieces=[];
  for(const o of parts2){const geo=o.geometry;meta[geo.name]=[geo.attributes.position.count,Array.from(geo.index.array)];pieces.push(geo.attributes.position.array)}
  const idx=new Uint16Array(bytes.buffer,bytes.byteOffset+2,m.indices-1);
  const indices=new Uint16Array(bytes.buffer,bytes.byteOffset,m.indices);
  const subs=[];
  for(const [label,t] of Object.entries({hands:[7],boots:[5,6],shins:[8],horse:[12]})){
   const sub=indices.filter((v,i)=>t.includes(tags[indices[i-i%3]]));
   if(!sub.length)continue;
   const ids=Array.from(new Set(sub)),map=new Map(ids.map((id,j)=>[id,j]));
   meta[label]=[ids.length,Array.from(sub,x=>map.get(x))];subs.push(ids);
  }
  const offset=parts[0].geometry.attributes.position.count;
  meta.skirt=[offset*parts.length,parts.flatMap((o,h)=>Array.from(o.geometry.index.array,x=>x+h*offset))];
  const fn='/tmp/wcheck'+i;fs.writeFileSync(fn+'.json',JSON.stringify(meta));const fd=fs.openSync(fn,'w');
  const width=parts.reduce((a,o)=>a+o.geometry.attributes.position.array.length,0);
  const output=new Float32Array(width*m.frames),p=new T.BufferAttribute(new Float32Array(stride),3);
  for(let j=0;j<m.frames;j++){
   for(let q=0;q<stride;q++)p.array[q]=pos[j*stride+q]/10000;
   dress.update(p,new T.Vector3().fromBufferAttribute(p,m.vertices),j);
   try{verify()}catch(e){throw Error([name,i,j+1,e].join(" "))}
   for(const item of pieces)fs.writeSync(fd,item);
   for(const ids of subs){const arr=new Float32Array(ids.length*3);for(let k=0;k<ids.length;k++)arr.set(p.array.subarray(ids[k]*3,ids[k]*3+3),k*3);fs.writeSync(fd,arr)}
   for(const obj of parts)fs.writeSync(fd,obj.geometry.attributes.position.array);
   let k=width*j;
   for(let o of parts){let a=o.geometry.attributes.position.array;output.set(a,k);k+=a.length}
  }
  fs.closeSync(fd);fs.writeFileSync(path,output);console.log(name,i,m.frames,"closed");
 }
}
