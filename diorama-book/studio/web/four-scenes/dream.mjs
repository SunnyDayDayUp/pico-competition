import * as T from 'three';

const V=T.Vector3,{sin,cos,PI}=Math;
export function atmosphere(scene,unit,amount){
 const group=new T.Group();group.name='杏烟 · 远岫与流云';group.scale.setScalar(unit);group.position.x=-768*unit;scene.add(group);
 let seed=3205;const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
 
 const glowCanvas=document.createElement('canvas');glowCanvas.width=glowCanvas.height=128;
 const ctx=glowCanvas.getContext('2d'),gradient=ctx.createRadialGradient(64,64,0,64,64,64);
 for(let [i,a] of [[0,1],[.1,.68],[.28,.32],[.58,.077],[1,0]])gradient.addColorStop(i,'rgba(255,255,255,'+a+')');
 ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
 const glowMap=new T.CanvasTexture(glowCanvas);
 function halo(x,y,z,w,a,color=0xffab4c){
  const o=new T.Sprite(new T.SpriteMaterial({map:glowMap,color,blending:T.AdditiveBlending,transparent:true,opacity:a,depthWrite:false}));
  o.scale.setScalar(w);o.position.set(x,y,z);o.renderOrder=13;group.add(o);
 }
 halo(1297,334,644,193,.75);halo(1297,334,645,68,.62,0xffdc8f);
 halo(1120,505,-53,130,.78);halo(730,369,59,314,.32);halo(438,415,-56,246,.26);
 halo(617,301,568,442,.24);halo(202,516,-110,470,.2);halo(1446,527,-38,434,.25);
 const petals=new T.InstancedMesh(new T.OctahedronGeometry(1),new T.MeshBasicMaterial({side:T.DoubleSide}),65);
 const glints=new T.InstancedMesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:glowMap,transparent:true,blending:T.AdditiveBlending,depthWrite:false,side:T.DoubleSide}),82);
 glints.renderOrder=14;group.add(petals,glints);petals.frustumCulled=glints.frustumCulled=false;
 const drop=Array.from({length:glints.count},(_,i)=>{
  const color=new T.Color([0xffc775,0xffebae,0xf8ac55,0xff9954][i%4]);
  if(i<petals.count)petals.setColorAt(i,color);glints.setColorAt(i,color);
  return [random()*1880-172,random()*685+35,random()*1200-510,random()*6.28,random()*4+2,random()*.05+.026]
 });
 const o=new T.Object3D();
 return function update(t,cam,storyTime=Infinity){
  group.visible=amount.value>0;if(!group.visible)return;
  for(const [i,start] of [28.85,28.85,20.65,15.8,11.3].entries())group.children[i].visible=storyTime>=start;
  drop.forEach(([x,y,z,a,size,speed],i)=>{
   const age=(i*.618+t*speed)%1;
   o.position.set(x+cos(a+t*.47)*46+age*70,y*(1-age),z+sin(t*.42+a)*19);
   o.rotation.set(t*1.2+a,t*.78+a,cos(a+t)*2);
   const k=size*Math.min(1,age*9,(1-age)*7);
   o.scale.set(k*1.31,k*.39,k*.89);o.updateMatrix();if(i<petals.count)petals.setMatrixAt(i,o.matrix);
   o.position.set(x+49*sin(t*.24+a),y+13*sin(a+t*.49),z+80);
   o.quaternion.copy(cam.quaternion);o.scale.setScalar((2+size*3.8)*(.63+.37*sin(a*9+t*1.16)));o.updateMatrix();glints.setMatrixAt(i,o.matrix);
  });
  glints.instanceMatrix.needsUpdate=petals.instanceMatrix.needsUpdate=true;
 }
}
