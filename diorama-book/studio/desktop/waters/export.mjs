import * as T from 'three'
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js'
import {landscapeScene} from './landscape.mjs'
import fs from 'node:fs'
globalThis.FileReader=class {async readAsArrayBuffer(b){this.result=await b.arrayBuffer();this.onloadend?.()}}
for(const [mode,name] of ['stream','falls','lake'].entries()){
 const scene=new T.Scene()
 landscapeScene(scene,mode,[0x706f54,0x706658,0x564b36,0x978564].map(color=>({color})),true)
 const surf=new T.PlaneGeometry(mode===2?105:42,mode===2?105:42,100,100)
 surf.rotateX(-Math.PI/2)
 const mat=new T.MeshStandardMaterial({color:0x498580,roughness:.17,transparent:true,opacity:.8,side:T.DoubleSide})
 const mesh=new T.Mesh(surf,mat);mesh.name='Water';scene.add(mesh)
 if(mode===1){
  const g=new T.PlaneGeometry(3.65,1,55,54),p=g.attributes.position
  for(let i=0;i<p.count;i++){let u=.5-p.getY(i),x=p.getX(i);p.setXYZ(i,x,5.16-5.24*u*u,-3.99+2.32*u+.05*Math.sin(x*17))}
  g.computeVertexNormals();scene.add(new T.Mesh(g,new T.MeshStandardMaterial({color:0xbbe2eb,transparent:true,opacity:.76,side:T.DoubleSide})))
 }
 const data=await new GLTFExporter().parseAsync(scene,{binary:true})
 fs.writeFileSync(process.argv[2]+'/'+name+'.glb',new Uint8Array(data));console.log(name,data.byteLength)
}
