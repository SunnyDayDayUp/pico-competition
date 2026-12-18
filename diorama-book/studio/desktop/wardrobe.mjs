import {childCoat} from './child.mjs';
import {dress} from './wife.mjs';
import * as T from 'three';
const V=()=>new T.Vector3(),C=hex=>new T.Color(hex);
// Triangle ranges in the indexed paper batches of memories, figures, valley_stage and blocking05.
// Ring count / first torso triangle / waist ring / belt / seam and collar ranges.
function pattern(part,member,total){
 if(part===53)return [20,0,2,236,10,[[236,48],[284,32],[total===860?562:678,32]]];
 if(part===23&&member===0)return [20,20,2,256,14,[[256,52],[308,32],[868,32],[1428,26]]];
 if(part===23)return [16,20,2,208,12,[[208,44],[252,44],[994,44],[1736,26]]];
 if(part===50)return [16,0,0,124,10,[[124,36],[256,32],[668,32],[982,12]]];
 if(part===29&&member===0)return [20,20,2,216,10,[[216,36],[252,32],[784,32],[1316,188]]];
 if(part===29)return [24,20,3,352,12,[[352,44],[512,44],[1056,44]]];
 if(part===73)return [16,0,1,156,10,[[156,36],[192,32],[232,32]]];
 throw Error('没有原始衣片');
}
export function wardrobe(root,meshes,id,member){
 const source=meshes.filter(m=>[53,23,50,29,73].includes(parseInt(m.name))).sort((a,b)=>b.geometry.index.count-a.geometry.index.count)[0];
 const part=parseInt(source.name),g=source.geometry,attr=g.attributes,total=g.index.count/3;
 const [n,start,row,belt,nb,ranges]=pattern(part,member,total);
 const first=start+n-2+row*n*2;
 const pos=j=>V().fromBufferAttribute(attr.position,g.index.getX(j));
 function cap(start,n){
  const points=new Map();
  for(let i=0;i<(n-2)*3;i++){let p=pos(start*3+i);points.set(p.toArray().join(','),p)}
  const center=V();for(let p of points.values())center.add(p);
  return center.divideScalar(points.size);
 }
 const origin=cap(belt,nb),top=cap(belt+nb*3-2,nb);
 const up=top.clone().sub(origin).normalize();
 const forward=pos(3*(belt+nb-2)).sub(origin).normalize();
 const right=V().crossVectors(up,forward).normalize();forward.crossVectors(right,up);
 const space=new T.Matrix4().makeBasis(right,up,forward).setPosition(origin).invert();
 const neck=cap(belt-n+2,n).applyMatrix4(space);
 const sx=.193/origin.distanceTo(pos((belt+nb-2)*3)),sy=.495/neck.y;
 const baseMaterial=source.userData.inkBase||source.material;
 const paper=baseMaterial.clone();paper.side=T.DoubleSide;paper.flatShading=true;
 const colorAt=t=>C(0).fromBufferAttribute(attr.color,g.index.getX(3*t));
 const wife=id==="wife",child=id==="child";
 if(wife){
  // Tiny ochre rosettes printed in fabric space, under the original paper fibres.
  paper.customProgramCacheKey=()=> 'wife-pigment-1';
  paper.onBeforeCompile=shader=>{
   shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
    #include <map_fragment>
    #ifdef USE_MAP
     vec2 tile=vMapUv*vec2(21.,18.);
     tile.x+=.5*mod(floor(tile.y),2.);
     vec2 q=fract(tile)-.5;
     float r=length(q);
     float petals=.126+.055*cos(5.*atan(q.y,q.x));
     float ink=1.-smoothstep(.012,.038,abs(r-petals));
     ink+=1.-smoothstep(.028,.05,r);
     diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.88,.56,.19),.21*ink);
    #endif
   `);
  };
 }
 const main=child?C(0x91a695):wife?C(0xb9513d):colorAt(start),blue=C(0x2e4467),sand=C(0xdfcfa9),gold=C(0xd2a369);
 const scholar=part===53,official=part===23||part===50,night=part===73,scribe=part===29;
 const robe=new T.Group();root.add(robe);
 function surface(points,colors,uv,index){
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(points,3));
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  if(index)geo.setIndex(index);
  geo.computeVertexNormals();
  const obj=new T.Mesh(geo,paper);obj.frustumCulled=false;robe.add(obj);return geo;
 }
 const xyz=[],rgb=[],uv=[];
 for(const [firstTri,count] of [[first,belt-first],...ranges]){
  for(let j=firstTri*3;j<(firstTri+count)*3;j++){
   const i=g.index.getX(j),v=pos(j).applyMatrix4(space);
   xyz.push(v.x*sx,v.y*sy,v.z*sx);
   rgb.push(...C(0).fromBufferAttribute(attr.color,i).toArray());
   uv.push(attr.uv.getX(i),attr.uv.getY(i));
  }
 }
 const upper=surface(xyz,rgb,uv),rest=upper.attributes.position.array.slice();
 if(wife||child)upper.setDrawRange(0,0);
 // A continuous paper sheet, with individual UVs at seams and ink shades per facet.
 function sheet(rows,cols,color,run,rise,closed=true){
  const indices=[],colors=[],uv=[],positions=[],links=[];
  for(let r=0;r<rows-1;r++)for(let k=0;k<cols-(closed?0:1);k++){
   const idx=links.length,c=color(r,k);
   for(const [dr,dk] of [[0,0],[0,1],[1,1],[1,0]]){
    links.push((r+dr)*cols+(k+dk)%cols);
    uv.push((k+dk)/cols*run,(r+dr)/(rows-1)*rise);colors.push(c.r,c.g,c.b);positions.push(0,0,0);
   }
   indices.push(idx,idx+1,idx+2,idx,idx+2,idx+3);
  }
  const geo=surface(positions,colors,uv,indices),a=geo.attributes.position;
  const nodes=Array.from({length:rows*cols},V);
  return {nodes,update(){
   for(let j=0;j<links.length;j++){const p=nodes[links[j]];a.setXYZ(j,p.x,p.y,p.z)}
   a.needsUpdate=true;
  },dispose(){robe.remove(robe.children.find(m=>m.geometry===geo));geo.dispose()}};
 }
 let facings=[],panels=[],clip,skirt,arm,ride;
 const count=wife?28:official?(member===0?30:member===2?24:16):n;
 const pleat=night?.12:scribe?.2:official?.19:.17;
 const sleeves=[];
 const trousers=child||night?[0,1].map(()=>sheet(9,10,(r,k)=>C(child?(r>=7?0x545052:r===6?0x93856f:0xe8dabe):0x7186a4).multiplyScalar(1+.09*Math.cos(k)),.18,.25)):null;
 // Recover the two original bare feet from the river GLB in heel-to-toe space.
 const feet=night?meshes.filter(m=>parseInt(m.name)===78).map(src=>{
  const geo=src.geometry.clone(),index=geo.index,pts=geo.attributes.position;
  function center(tri,count){
   const vs=new Map(),c=V();
   for(let j=3*tri;j<3*(tri+count);j++){
    const v=V().fromBufferAttribute(pts,index.getX(j));vs.set(v.toArray().join(','),v);
   }
   vs.forEach(v=>c.add(v));return c.divideScalar(vs.size);
  }
  const lo=center(0,8),hi=center(108,8),mid=lo.clone().lerp(hi,.5);
  const normal=hi.clone().sub(lo).normalize(),dir=center(116,340).sub(mid);
  const x=V().crossVectors(normal,dir).normalize(),z=V().crossVectors(x,normal);
  geo.applyMatrix4(new T.Matrix4().makeBasis(x,normal,z).setPosition(mid).invert());
  const unit=.074/hi.distanceTo(lo);
  geo.scale(unit,unit,unit);
  const obj=new T.Mesh(geo,src.material.clone());obj.matrixAutoUpdate=false;obj.frustumCulled=false;
  robe.add(obj);return obj;
 }):[];
 const capeSource=part===23&&member===1&&meshes.find(m=>parseInt(m.name)===25);
 let cape,trail;
 if(capeSource){
  cape=capeSource.geometry.clone();
  const object=new T.Mesh(cape,paper);object.frustumCulled=false;robe.add(object);
  trail=cape.attributes.position.clone();
  trail.applyMatrix4(space);
 }
 // Single welded tube per sleeve. The pleat is part of the tube, not a hanging patch.
 // A return ring and dark lining close the wrist around the hand.
 const rows=[0,4,8,12,16,19,22,25,28,31,34,36,38,40],around=part===50?12:official?10:9;
 for(let side=0;side<2;side++){
  const nodes=[],shades=[],uvs=[],triangles=[];
  const ringCount=rows.length+2;
  for(let r=0;r<ringCount;r++)for(let k=0;k<around;k++){
   const base=r>=rows.length?C(0x231e25):child?C(r===13?0xb43b2c:r===12?(k%2?0x344541:0x576560):0x91a695):wife?C(r===11?0xebb170:0xd88746):r===rows.length?C(0x16222c):r===11||r===12?(night?C(0x617694):scribe?gold:sand):r>=10&&official?C(0x657d99):scribe?(member&&r>=7?C(0x657d99):blue):main;
   const color=base.clone().multiplyScalar([1,.84,1.07,.8,1.14,.92][k%6]);
   nodes.push(V());shades.push(color.r,color.g,color.b);uvs.push(.086*Math.sin(k*2*Math.PI/around),r*.021+.035*Math.cos(k*2*Math.PI/around));
   const a=r*around+k,b=r*around+(k+1)%around;
   if(r)triangles.push(a-around,b-around,b,a-around,b,a);
  }
  const tip=nodes.length,last=tip-around;
  nodes.push(V(),V());shades.push(main.r,main.g,main.b,.013,.019,.025);uvs.push(0,0,0,.31);
  for(let k=0;k<around;k++){
   const next=(k+1)%around;
   triangles.push(tip,next,k,tip+1,last+k,last+next);
  }
  const geometry=surface(new Float32Array(nodes.length*3),shades,uvs,triangles);
  geometry.name='closed-sleeve-'+side;
  sleeves.push({nodes,geometry});
 }
 const finery=child?childCoat(robe):wife?dress(robe,paper):null;
 function bind(data){
  clip=data;ride=clip.segment===2;arm=data.tags.indexOf(9);skirt=data.tags.indexOf(11);
  [...panels,...facings].forEach(p=>p.dispose());
  facings=Array.from({length:ride?2:1},()=>sheet(2,ride?32:clip.segment===4?64:count,()=>child?C(0x596168):wife?main:colorAt(belt),.37,.03,!ride));
  panels=Array.from({length:ride?2:1},()=>sheet(35,ride?32:clip.segment===4?64:count,(r,k)=>{
   if(child&&r>=32)return C(r===33?0xb43b2c:k%2?0x354845:0x566661);
   const pigment=part===23&&member===0?C(0x405579):main;
   return pigment.clone().multiplyScalar(1+.053*Math.sin(k*13+3*(r>>3)));
  },ride?.34:.65,.36,!ride));
 }
 const waist=V(),axis=V(),rot=new T.Quaternion(),p=V(),center=V(),a=V(),b=V(),d=V();
 function update(src,neckAt){
  const at=(v,i)=>v.fromBufferAttribute(src,i);
  waist.set(0,0,0);for(let k=0;k<64;k++)waist.add(at(p,skirt+k));waist.divideScalar(64);
  axis.copy(neckAt).sub(waist);
  const h=axis.length();rot.setFromUnitVectors(up.set(0,1,0),axis.normalize());
  const u=upper.attributes.position;
  for(let i=0;i<u.count;i++){
   p.fromArray(rest,i*3);
   const w=T.MathUtils.smoothstep(p.y,0,.48);
   p.z-=neck.z*sx*w;
   p.y*=h/.529;
   p.lerp(a.copy(p).applyQuaternion(rot),T.MathUtils.smoothstep(p.y,0,.24)).add(waist);
   u.setXYZ(i,p.x,p.y,p.z);
  }
  u.needsUpdate=true;
  if(cape){
   const pos=cape.attributes.position;
   for(let i=0;i<pos.count;i++){
    p.fromBufferAttribute(trail,i).multiplyScalar(sx);
    const tail=T.MathUtils.smoothstep(-p.z,.08,1.52);
    p.y*=sy/sx;
    if(!ride){
     p.z*=1-.56*tail;
     p.y-=tail*Math.min(1.07,waist.y*.92);
    }
    p.applyQuaternion(rot).add(waist);
    pos.setXYZ(i,p.x,Math.max(.024,p.y),p.z);
   }
   pos.needsUpdate=true;
  }
  if(trousers){
   const legs=clip.tags.indexOf(8);
   for(let side=0;side<2;side++){
    const knee=V();
    for(let i=0;i<14;i++)knee.add(at(p,legs+56*side+42+i));
    knee.divideScalar(14);
    const hip=waist.clone().add(new T.Vector3(side?-.078:.078,-.11,0));
    const sole=clip.tags.indexOf(6)+side*898;
    const heel=at(V(),sole+(side?188:709)),toe=at(V(),sole+(side?709:188));
    const dir=toe.clone().sub(heel).normalize();
    const lateral=at(V(),sole).sub(at(V(),sole+897));
    const normal=V().crossVectors(dir,lateral).normalize();
    const x=V().crossVectors(normal,dir).normalize();
    const ankle=heel.clone().lerp(toe,.26).addScaledVector(normal,.018);
    const mid=heel.clone().lerp(toe,.45).addScaledVector(normal,.015);
    if(!child){feet[side].matrix.makeBasis(x,normal,dir).setPosition(mid);feet[side].matrixWorldNeedsUpdate=true}
    const shank=knee.clone().sub(ankle).normalize();
    const cross=V().crossVectors(shank,x).normalize(),lateralAxis=V().crossVectors(cross,shank);
    for(let j=0;j<9;j++)for(let k=0;k<10;k++){
     const t=j/4,angle=k*Math.PI/5,r=.07-.009*t;
     const point=trousers[side].nodes[j*10+k];
     point.copy(hip).lerp(knee,t);point.y-=t*.025;
     point.x+=Math.sin(angle)*r;point.z+=Math.cos(angle)*r;
     if(j>4){
      const f=(j-4)/4;
      point.copy(knee).lerp(ankle,f);
      point.addScaledVector(lateralAxis,Math.sin(angle)*(child?.093-.025*f:.061-.014*f));
      point.addScaledVector(cross,-Math.cos(angle)*(child?.093-.025*f:.061-.014*f));
     }
     if(clip.segment>=2&&j<=4)point.copy(knee);
    }
    trousers[side].update();
   }
  }
  for(let side=0;side<panels.length;side++){
   const panel=panels[side],cols=ride?32:clip.segment===4?64:count;
   for(let j=0;j<35;j++){
    const t=j/34;
    let sample=j;
    if(!ride&&clip.segment<2){
     if(child)sample=j*.76;
     else if(night)sample=j*.34;
     else if(scholar&&id==='li'&&member===0||scribe&&member===0)sample=j*.9;
    }
    const lo=Math.floor(sample),frac=sample-lo;
    for(let k=0;k<cols;k++){
     const col=(ride?side*32+31*k/(cols-1):64*k/cols);
     const l=Math.floor(col),r=ride?Math.min(l+1,side*32+31):(l+1)%64;
     const dst=panel.nodes[j*cols+k];
     const row=(v,i)=>at(v,skirt+i*64+l).lerp(at(d,skirt+i*64+r),col-l);
     row(dst,lo);if(frac)dst.lerp(row(a,lo+1),frac);
     const angle=ride?Math.PI*k/31:Math.PI*2*k/cols;
     const amp=night&&clip.segment<2?0:clip.segment===4?0:ride?.018*t*Math.cos(angle*count/2):(k%2?0:pleat)*t*.255;
     const flare=clip.segment<2&&!night?.038*t:0;
     dst.x-=(side?-1:1)*Math.sin(angle)*(amp+flare);
     if(!ride)dst.z+=Math.cos(angle)*(amp+flare);
     if(j<2&&clip.segment!==4&&!ride){
      const belt=V().set(-Math.sin(angle)*(side?-1:1)*.18,0,Math.cos(angle)*.174).add(waist);
      dst.lerp(belt,.82*(1-j/2));
     }
    }
   }
   panel.update();
   const facing=facings[side];
   for(let k=0;k<cols;k++){
    const foot=panel.nodes[k];
    facing.nodes[k].copy(foot);
    facing.nodes[k+cols].copy(foot).lerp(waist,.27).y=waist.y+.023;
   }
   facing.update();
  }
  for(let s=0;s<2;s++){
   const {nodes,geometry}=sleeves[s],offset=arm+s*1968;
   const shoulder=waist.clone().addScaledVector(axis,.37);
   for(let j=0;j<rows.length;j++){
    const start=offset+rows[j]*48;
    center.set(0,0,0);for(let k=0;k<48;k+=4)center.add(at(a,start+k));center.divideScalar(12);
    const widen=(child?1.17:official?1.19:scribe?1.01:night?.93:1.1)*(j===11?1.055:1);
    for(let k=0;k<around;k++){
     const q=nodes[j*around+k];at(q,start+Math.round(k*48/around));
     q.sub(center).multiplyScalar(widen);
     const bottom=Math.max(0,-q.y/.102),fold=Math.sin(Math.PI*T.MathUtils.clamp((rows[j]-15)/24,0,1));
     const depth=(official?.067:scholar?.049:.012)*fold*Math.min(1,bottom*bottom);
     q.y-=depth;
     if(wife&&clip.segment===3){
      const floor=waist.y+.015;
      const rel=q.y+center.y-floor;
      q.y+=.5*(Math.hypot(.042,rel)-rel);
     }
     q.add(center);
     if(j<3)q.lerp(shoulder,[.59,.20,.04][j]);
     q.x=(s?-1:1)*Math.max(.003,(s?-1:1)*q.x);
    }
   }
   const tip=nodes.length-2,last=tip-around;
   nodes[tip].set(0,0,0);
   for(let k=0;k<around;k++){
    nodes[tip].add(nodes[k]);
    const rim=nodes[last-2*around+k],inside=nodes[last-around+k];
    inside.copy(rim).lerp(center,.18).lerp(nodes[last-3*around+k],.24);
    nodes[last+k].copy(rim).lerp(center,.61).lerp(nodes[last-3*around+k],.19);
   }
   nodes[tip].divideScalar(around);
   nodes[tip+1].copy(center);
   // Join the wrist lining to the palm centroid. No free, projecting cuff faces.
   const firstPalm=clip.tags.indexOf(7),half=(clip.tags.lastIndexOf(7)-firstPalm+1)/2;
   const palm=V();
   for(let k=0;k<half;k++)palm.add(at(a,firstPalm+half*s+k));
   palm.divideScalar(half);
   if(palm.distanceTo(center)<.145){
    const delta=palm.sub(center);
    for(let k=0;k<around;k++)nodes[last+k].addScaledVector(delta,.36);
    nodes[tip+1].addScaledVector(delta,.58);
   }
   const pos=geometry.attributes.position;
   nodes.forEach((v,i)=>pos.setXYZ(i,v.x,v.y,v.z));pos.needsUpdate=true;
  }
  finery?.update(waist,rot,h,clip);
 }
 return {bare:feet.length===2,bind,update,paint(tint){finery?.paint(tint);paper.color.copy(baseMaterial.color).multiply(tint)}};
}
