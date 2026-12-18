import {roles,createCharacter} from './cast.mjs';
import * as T from 'three';
import {binding} from './bindings.mjs';

// GLBs share paper materials. Only duplicate a material on a targeted mesh.
// Multiply the original ink by a transparent wash, retaining its texture.
export function paint(mesh,context,settings){
  if(!context)return;
  const id=binding(mesh,context);
  const shared=settings[id],local=settings[mesh.userData.localKey];
  if(!mesh.userData.inkBase){
    if(!shared&&!local)return;
    mesh.userData.inkBase=mesh.material;
    mesh.material=mesh.material.clone();
  }
  const m=mesh.material;
  m.color.copy(mesh.userData.inkBase.color);
  for(const value of [shared,local]){
    if(!value)continue;
    const wash=new T.Color(value.tint);
    wash.multiplyScalar(1/Math.max(.25,Math.max(wash.r,wash.g,wash.b)));
    m.color.multiply(new T.Color(1,1,1).lerp(wash,value.strength/100)).multiplyScalar(value.light/100);
  }
}

// One transient renderer for the whole grid. Render from the actual GLB, including
// supporting roles that do not have a standalone collection asset.
export function portraits(cards,settings){
  let gone=false;
  async function run(){
    const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
    renderer.setSize(500,390);
    const scene=new T.Scene(),camera=new T.PerspectiveCamera(32,500/390,.0001,60);
    scene.add(new T.HemisphereLight(0xfff8ec,0xcac8cf,1.75));
    const key=new T.DirectionalLight(0xffead0,2.5);
    key.position.set(-1,2,2);scene.add(key);
    try{
      for(const c of cards){
        if(gone)break;
        const count=roles[c.id][2]||1,group=[];
        try{
          for(let member=0;member<count;member++){
            const rig=await createCharacter({id:c.id,member,settings});
            group.push(rig);
            if(gone)return;
            rig.root.position.x=(member-(count-1)/2)*.93;
            rig.root.rotation.y=.19;
            scene.add(rig.root);
          }
          const scale=c.id==='child'?.84:group[0].root.scale.y,dist=Math.max(4.32*scale,count*1.36);
          camera.position.set(.64*scale,1.28*scale,dist);camera.lookAt(0,.99*scale-(c.id==='child'?.28:0),0);
          renderer.render(scene,camera);
          c.img.src=renderer.domElement.toDataURL();
        }catch(e){console.warn('人物预览',c.id,e)}
        finally{group.forEach(r=>r.dispose())}
      }
    }finally{renderer.dispose();renderer.forceContextLoss()}
  }
  run().catch(e=>console.warn('人物预览',e));
  return ()=>{gone=true};
}
