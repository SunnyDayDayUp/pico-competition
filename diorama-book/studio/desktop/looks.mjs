import {wifePortrait} from './motion.mjs';
import * as T from 'three';
import {binding,actor} from './bindings.mjs';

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
export function portraits(cards,settings,Loader,release){
  let gone=false;
  async function run(){
    const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
    renderer.setSize(500,390);
    const scene=new T.Scene(),camera=new T.PerspectiveCamera(32,500/390,.0001,60);
    scene.add(new T.HemisphereLight(0xfff8ec,0xcac8cf,1.75));
    const key=new T.DirectionalLight(0xffead0,2.5);
    key.position.set(-1,2,2);scene.add(key);
    const loader=new Loader();
    try{
      for(const url of new Set(cards.map(c=>c.url))){
        if(gone)break;
        const glb=await loader.loadAsync(url);
        const model=glb.scene;
        try{
          if(gone)break;
          scene.add(model);
          const mixer=new T.AnimationMixer(model);
          if(glb.animations.length)mixer.clipAction(glb.animations[0]).play();
          for(const c of cards.filter(c=>c.url===url)){
            mixer.setTime(c.time);model.updateMatrixWorld(true);
            const bounds=new T.Box3();
            model.traverse(o=>{
              if(o.isLight)o.visible=false;
              if(!o.isMesh)return;
              o.visible=actor(o,c.page,c.piece)===c.id;
              if(o.visible){paint(o,c,settings);bounds.expandByObject(o)}
            });
            if(bounds.isEmpty())continue;
            if(c.id==='wife'&&c.piece==='family'){
              const parts=[];model.traverse(o=>{if(o.isMesh&&o.visible)parts.push(o)});
              const dressed=await wifePortrait(parts,settings);
              model.visible=false;scene.add(dressed);
              camera.position.set(.87,1.31,4.18);camera.lookAt(0,.99,0);renderer.render(scene,camera);
              c.img.src=renderer.domElement.toDataURL();
              scene.remove(dressed);model.visible=true;
              dressed.traverse(o=>{if(o.isMesh){o.geometry.dispose();for(const m of [o.material].flat())m.dispose()}});
              continue;
            }
            const center=bounds.getCenter(new T.Vector3()),radius=bounds.getSize(new T.Vector3()).length()*.5;
            camera.position.set(Math.sin(c.angle||0),.24,Math.cos(c.angle||0)).normalize().multiplyScalar(radius*3.85).add(center);
            camera.lookAt(center);renderer.render(scene,camera);
            c.img.src=renderer.domElement.toDataURL();
          }
        }finally{scene.remove(model);release(model)}
      }
    }finally{renderer.dispose();renderer.forceContextLoss()}
  }
  run().catch(e=>console.warn('人物预览',e));
  return ()=>{gone=true};
}
