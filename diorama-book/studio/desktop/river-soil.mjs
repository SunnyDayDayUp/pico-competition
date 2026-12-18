import * as T from 'three';

// Hand-set path heights in mm match the feet and hands of the baked shot.
export function earth(model){
  const room=model.children.find(o=>o.name.includes('汝水客舍'));
  const shore=model.children.find(o=>o.name.includes('踏石'));
  const floor=model.children.find(o=>o.name.includes('月窗'));
  if(!room||!shore||!floor)return;
  // Remove the narrow plank joints only, retaining the lattice above them.
  const g=floor.geometry,idx=g.index.array,pos=g.attributes.position,keep=[];
  for(let i=0;i<idx.length;i+=3){
    const face=idx.subarray(i,i+3);
    if(!face.every(j=>pos.getY(j)<.03915&&pos.getY(j)>.039&&pos.getZ(j)>.015))
      keep.push(...face);
  }
  g.setIndex(keep);
  // The old rectangular platform would otherwise poke through the sloped edge.
  const shell=room.geometry,faces=shell.index.array,wall=[];
  for(let i=0;i<faces.length;i+=3){
    const tri=faces.subarray(i,i+3);
    const slab=tri.every(j=>{
      const y=shell.attributes.position.getY(j)*1000;
      return Math.abs(y-39.05)<.01||Math.abs(y-34.75)<.01;
    });
    if(!slab)wall.push(...tri);
  }
  shell.setIndex(wall);
  const soil=new T.MeshStandardMaterial({roughness:1,side:T.DoubleSide});
  soil.onBeforeCompile=s=>{
    s.vertexShader='varying vec3 earthPos;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nearthPos=position*1000.;');
    s.fragmentShader=`varying vec3 earthPos;
      float grit(vec2 p){
        vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));
        a+=dot(a,a.yzx+33.33);
        return fract((a.x+a.y)*a.z);
      }
      float soilNoise(vec2 p){
        vec2 i=floor(p),f=fract(p);
        f=f*f*(3.-2.*f);
        return mix(mix(grit(i),grit(i+vec2(1,0)),f.x),
                   mix(grit(i+vec2(0,1)),grit(i+1.),f.x),f.y);
      }
    `+s.fragmentShader.replace('#include <color_fragment>',`
      vec2 p=earthPos.xz+earthPos.y*vec2(.25,.58);
      float patchiness=soilNoise(p*.057)*.56+soilNoise(p*.18)*.29+soilNoise(p*.65)*.15;
      float sand=soilNoise(p*1.35);
      float worn=1.-smoothstep(4.,23.,abs(earthPos.z-58.-6.*sin(p.x*.05)+9.*(patchiness-.5)));
      float wet=1.-smoothstep(42.,89.,abs(earthPos.x)+18.*patchiness);
      vec3 loam=mix(vec3(.062,.043,.034),vec3(.30,.213,.126),smoothstep(.19,.86,patchiness));
      loam=mix(loam,vec3(.28,.195,.12),.38*worn);
      diffuseColor.rgb=loam*(.68+.59*sand)*(1.-.46*wet);
    `);
  };
  // Separate the bank faces from the stepping stone without changing its material.
  const rock=shore.geometry,indices=rock.index.array,stone=[],land=[];
  for(let i=0;i<indices.length;i+=3){
    const tri=indices.subarray(i,i+3);
    (rock.attributes.position.getX(tri[0])>.04?land:stone).push(...tri);
  }
  rock.setIndex(stone);
  const bank=rock.clone();bank.setIndex(land);
  const mound=new T.Mesh(bank,soil);mound.receiveShadow=true;model.add(mound);

  // A level packed centre, sloping irregularly down to the water at the edges.
  const grid=new T.PlaneGeometry(1,1,76,60),p=grid.attributes.position;
  let seed=651;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  for(let i=0;i<p.count;i++){
    const u=p.getX(i)+.5,v=p.getY(i)+.5;
    const x=-229+170*u,z=-30+130*v;
    const skirt=Math.max(0,1-Math.min(u*76,(1-u)*76,v*60,(1-v)*60)/4);
    const h=39.14+skirt*(1.1*rand()-skirt*5.7);
    p.setXYZ(i,(x+skirt*(u-.5)*(24+10*Math.sin(z*.23)+7*rand()))*.001,h*.001,
      (z+skirt*(v-.5)*(24+8*Math.cos(x*.25)+9*rand()))*.001);
  }
  grid.computeVertexNormals();
  const yard=new T.Mesh(grid,soil);yard.receiveShadow=true;model.add(yard);
  const chips=new T.InstancedMesh(new T.DodecahedronGeometry(1),new T.MeshStandardMaterial({roughness:1}),118);
  const tmp=new T.Object3D();
  for(let i=0;i<chips.count;i++){
    const left=i<84,r=.45+1.65*rand()**2;
    const x=left?-225+160*rand():95+90*rand();
    const z=left?86+rand()*13:71+rand()*5;
    tmp.position.set(x*.001,left ? .03912 : .0478,z*.001);
    tmp.scale.set(r*.0014,r*.00048,r*.00085);
    tmp.rotation.y=rand()*6;tmp.updateMatrix();chips.setMatrixAt(i,tmp.matrix);
    chips.setColorAt(i,new T.Color([0x73624c,0x594940,0xa18a68,0x594f49][i%4]));
  }
  model.add(chips);
}
