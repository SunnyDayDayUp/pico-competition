import * as T from 'three'

// Sample real blossoms on the outer left branch, then drift past the front of the hall.
export function courtyardPetals(scene,model){
 const tree=model.children.find(o=>o.name.startsWith('庭院花树') && o.position.x<-.5 && o.scale.x>.0006 && o.position.z>-.4)
 if(!tree)throw Error('未找到官署左侧的花树')
 tree.updateWorldMatrix(true,false)
 const {position,color}=tree.geometry.attributes,anchors=[]
 for(let i=0;i<position.count;i+=3){
  if(color.getX(i)<.48)continue
  const v=new T.Vector3().fromBufferAttribute(position,i).applyMatrix4(tree.matrixWorld)
  if(v.x<-.221 && v.x>-.279 && v.y>.095 && v.z>-.019)anchors.push(v)
 }
 if(!anchors.length)throw Error('未找到官署花枝')
 const shape=new T.PlaneGeometry(2,2,6,6),p=shape.attributes.position
 for(let i=0;i<p.count;i++){
  const u=p.getX(i),v=p.getY(i)
  p.setXYZ(i,u*Math.sqrt(1-.96*v*v)*(.69+.15*v),.15*u*u+.21*v*v,v-.085*(1-Math.abs(u))*Math.max(v,0))
 }
 shape.computeVertexNormals()
 const material=new T.MeshStandardMaterial({color:0xffffff,side:T.DoubleSide,roughness:.83,emissive:0x803939,emissiveIntensity:.55})
 const count=118,mesh=new T.InstancedMesh(shape,material,count)
 mesh.name='官署 · 风落杏花';mesh.frustumCulled=false
 mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);scene.add(mesh)
 let seed=382
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 const data=Array.from({length:count},(_,i)=>{
  mesh.setColorAt(i,new T.Color([0xffd0c4,0xffe8df,0xf9b5bb,0xfff5e7][i%4]))
  const a=anchors[Math.floor(rand()*anchors.length)].clone()
  const x=-.209+.119*rand()**1.8,z=.086+.051*rand()
  return {a,x,z,start:i<46?i*.274-1.4:11.2+(i-46)*.31,duration:4.1+rand()*1.9,
          phase:rand()*6.28,r:.0021+.0017*rand(),spin:rand()>.5?1:-1}
 })
 const o=new T.Object3D()
 return t=>{
  let n=0
  for(const {a,x,z,start,duration,phase,r,spin} of data){
   if(t<start)break
   const f=Math.min(1,(t-start)/duration),w=Math.sin(Math.PI*f)
   const wave=phase+f*12
   const drift=T.MathUtils.smoothstep(f,0,.88)
   o.position.set(
    T.MathUtils.lerp(a.x,x,drift)+w*.018*Math.sin(wave),
    T.MathUtils.lerp(a.y,.03555+r*.08,f**1.35)+w*.003*Math.cos(wave*1.7),
    T.MathUtils.lerp(a.z,z,1-(1-f)**2.8)+w*.007*Math.cos(wave))
   o.rotation.set(w*1.16*Math.sin(wave),phase+spin*f*5.3,w*1.9*Math.cos(wave*.79))
   o.scale.setScalar(r);o.updateMatrix()
   mesh.setMatrixAt(n++,o.matrix)
  }
  mesh.count=n;mesh.instanceMatrix.needsUpdate=true
 }
}
