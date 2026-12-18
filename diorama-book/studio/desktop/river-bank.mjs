import {dream,shoals} from './river-dream.mjs';
import * as T from 'three';
import {forest} from './pool-landscape.mjs';
import {waters} from './pool-water.mjs';

// Page 8 is authored in mm around the pool. Page 7's landing is at z=61mm.
// Place the roots behind it, leaving the original stepping stone and shore intact.
export function riverBank(scene,art,render){
  const time={value:0},bank=new T.Group();
  bank.scale.setScalar(.001);
  bank.position.set(.012,.0006,.031);
  scene.add(bank);
  const ink=new T.TextureLoader().load(art,render);
  ink.colorSpace=T.SRGBColorSpace;
  ink.flipY=false;
  forest(bank,ink,time);
  for(const part of [...bank.children]){
    if(part.name==='古木 · 左'){
      part.position.set(-134,0,-142);
      part.scale.set(.68,.96,.72);
      rootFlare(bank,part.material);
    }else if(part.name==='古木 · 右'){
      part.position.set(12,6,-95);
      part.scale.set(.91,.82,.84);
      // Anchor the two smaller trees on opposite sides of the crawl lane.
      // Coordinates in mm, relative to the right tree's root collar.
      const root=new T.Vector3(175,41,23);
      for(const [x,y,z,sx,sy,sz,yaw] of [
        [146,44,-13,.35,.37,.24,.18],
        [195,40,68,-.43,.52,.29,-.32]
      ]){
        const tree=part.clone();
        tree.name='古木 · 右岸小树';
        tree.rotation.y=yaw;
        tree.scale.set(sx,sy,sz);
        tree.position.set(x,y,z).sub(root.clone().multiply(tree.scale).applyQuaternion(tree.quaternion));
        bank.add(tree);
      }
    }else{
      // Tuck the western cliffs behind the inn and the eastern rocks behind the path.
      if(part.name.startsWith('重岩'))shoals(bank,part);
      const p=part.geometry.attributes.position;
      for(let i=0;i<p.count;i++){
        const x=p.getX(i),z=p.getZ(i);
        const back=T.MathUtils.smoothstep(-z,52,129);
        const west=T.MathUtils.smoothstep(-x,40,180);
        if(x<-43)p.setX(i,-43+(x+43)*(.09+.76*back));
        if(x>110)p.setX(i,110+(x-110)*.78);
        const rise=1-.28*back-.41*west*(1-back);
        p.setY(i,36+(p.getY(i)-36)*rise);
        if(z<-65)p.setZ(i,-65+(z+65)*.69);
        if(z>0)p.setZ(i,z*.062);
      }
      part.geometry.computeBoundingSphere();
    }
  }
  const mirror=waters(bank,time,ink,{value:0});
  mirror.position.set(-12,36,3);
  mirror.scale.set(240/472,1,1);
  // Reflector and the spray shader otherwise use page 8's millimetre camera.
  const surface=mirror.material;
  surface.vertexShader=surface.vertexShader.replace('p=position.xy','p=position.xy*vec2(.508475,1.)+vec2(0.,38.)');
  surface.fragmentShader=surface.fragmentShader.replace('cameraPosition-vec3(p.x,36.,41.-p.y)','cameraPosition*1000.-vec3(p.x,36.6,72.-p.y)');
  surface.fragmentShader=surface.fragmentShader.replace('vec3(.96,.5,.14)','vec3(.32,.47,.59)');
  const spray=bank.children.find(o=>o.isPoints);
  spray.material.vertexShader=spray.material.vertexShader.replace('3400./-mv.z','2.2/-mv.z');
  const lake=dream(bank,time,mirror);
  return {group:bank,time,dispose(){lake.dispose();mirror.dispose();ink.dispose()}};
}

// The western trunk ends above the book. Carry its fluted bark down into the
// outer ledge, with separate tapering roots wrapping the front and rear rocks.
function rootFlare(bank,material){
  const collar=[-276,65,-96],knot=[-288,43,-91];
  for(const [radius,path] of [
    [21,[collar,knot,[-295,31,-84],[-293,14,-79]]],
    [10,[collar,[-298,43,-88],[-312,36,-72],[-319,24,-51],[-309,12,-40]]],
    [9,[knot,[-290,46,-73],[-285,41,-55],[-296,35,-41],[-288,20,-26]]],
    [8,[collar,[-281,46,-82],[-266,36,-68],[-257,23,-44]]],
    [9,[knot,[-309,41,-107],[-312,26,-124],[-285,16,-127]]]
  ]){
    const curve=new T.CatmullRomCurve3(path.map(p=>new T.Vector3(...p)));
    const geo=new T.TubeGeometry(curve,24,radius,12,false);
    const pos=geo.attributes.position,relief=[];
    for(let i=0;i<pos.count;i++){
      const t=Math.floor(i/13)/24,a=(i%13)/12;
      const axis=curve.getPointAt(t);
      const r=(1-.93*t*t)*(1+.11*Math.sin(31.416*a+3*t)+.07*Math.cos(19*t));
      const p=new T.Vector3().fromBufferAttribute(pos,i).lerp(axis,1-r);
      pos.setXYZ(i,p.x,p.y,p.z);
      relief.push(Math.min(1,radius*r/10),a*7+.19*Math.sin(t*18));
    }
    geo.setAttribute('relief',new T.Float32BufferAttribute(relief,2));
    const colors=new Float32Array(pos.count*3);
    for(let i=0;i<pos.count;i++)colors.set([.013,.019,.036],3*i);
    geo.setAttribute('color',new T.BufferAttribute(colors,3));geo.computeVertexNormals();
    const root=new T.Mesh(geo,material);root.name='古木 · 抱石根';bank.add(root);
  }
}
