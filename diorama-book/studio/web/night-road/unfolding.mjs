import {veil,fade} from './mist.mjs'
import * as T from 'three'

// The rider's arc-length station is the only clock for the scenery. Each
// roadside spray has a ground pivot outside the swept width of every bend.
export function unfolding(scene,{at,edge,width,hillside,ends},pine,rocks,forest){
 const sprays=[],e=T.MathUtils.smootherstep
 const vertices=[],colors=[]
 function facet(a,b,c,tint){
  vertices.push(...a,...b,...c)
  for(let i=0;i<3;i++)colors.push(...new T.Color(tint))
 }
 const V=T.Vector3
 for(let i=0;i<9;i++){
  const a=i*2.4,r=5+i%4*2,h=8+i%5*3
  const tip=new V(r*Math.cos(a),h,r*Math.sin(a))
  const mid=tip.clone().multiplyScalar(.54);mid.y+=3
  const side=new V(-2*Math.sin(a),0,2*Math.cos(a))
  for(const s of [-1,1]){
   const p=mid.clone().addScaledVector(side,s)
   facet(new V(),mid,p,s<0?0x31686a:0x77ae98)
   facet(mid,p,tip,s<0?0x8abeb0:0xffdc83)
  }
 }
 // A second, smaller layer of luminous folded petals above the green leaves.
 for(let j=0;j<5;j++){
  const a=j*2*Math.PI/5,mid=new V(5*Math.cos(a),20,5*Math.sin(a))
  const tip=new V(8*Math.cos(a),24,8*Math.sin(a)),heart=new V(0,16,0)
  for(const s of [-1,1]){
   const side=mid.clone().add(new V(-s*3*Math.sin(a),1,s*3*Math.cos(a)))
   facet(heart,side,mid,s===1?0xf5b668:0xffdfa5)
   facet(tip,side,mid,s===1?0xffd884:0xfff3ce)
  }
 }
 const geom=new T.BufferGeometry()
 geom.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
 geom.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 const model=new T.InstancedMesh(geom,new T.MeshBasicMaterial({side:T.DoubleSide,vertexColors:true}),120)
 model.frustumCulled=false
 const dummy=new T.Object3D()
 for(let i=0;i<54;i++){
  const u=.14+(ends[1]-.14)*i/53
  for(const sign of [-1,1]){
   const p=edge(u,sign*(width(u)+13+12*Math.sin(13*i+sign)**2))
   const info={}
   p.y=hillside(p.x,p.z,info)-1
   if(info.bank<11 || Math.abs(p.y-at(u).y)>28)continue
   sprays.push({p,u,angle:i*7+sign,size:(.48+.88*u)*(.8+.25*Math.sin(i*43+sign))})
  }
 }
 model.count=sprays.length
 const journey={value:1}
 const arrival=new Float32Array(sprays.length)
 sprays.forEach(({p,u,angle,size},i)=>{
  dummy.position.copy(p)
  dummy.rotation.y=angle
  dummy.scale.setScalar(size)
  dummy.updateMatrix();model.setMatrixAt(i,dummy.matrix)
  arrival[i]=Math.min(.90,(u-.115)/(ends[0]-.115)-.074)
 })
 geom.setAttribute('arrival',new T.InstancedBufferAttribute(arrival,1))
 veil(model.material,'flowers',journey)
 scene.add(model)
 for(const mesh of [pine,rocks,...forest.map(item=>item.mesh)])veil(mesh.material,'paper')
 return u=>{
  const progress=(u-.115)/(ends[0]-.115)
  journey.value=progress
  fade(pine,e(progress,.075,.425))
  fade(rocks,e(progress,.54,.87))
  forest.forEach(({mesh,station})=>fade(mesh,e(u,station-.09,station+.06)))
  return progress
 }
}
