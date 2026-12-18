/**
 * Replay the compiled simulation and skin the GLB on the CPU, without a
 * renderer. Check physical surfaces, not just distance to a helper bone.
 * Run after kotlin-js.sh. Units are metres.
 */
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
import {frame, joints, issue} from '../../build/park/js/park.mjs';
const T=createRequire(import.meta.url)('three');
const V=T.Vector3, M=T.Matrix4;
const read=name=>{
  const b=readFileSync(new URL('../../app/src/park/assets/park/'+name+'.glb',import.meta.url));
  const end=20+b.readUInt32LE(12);
  const g=JSON.parse(b.toString('utf8',20,end));
  function attr(i){
    const a=g.accessors[i], view=g.bufferViews[a.bufferView];
    const type={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    const stride={VEC3:3,VEC4:4,MAT4:16,SCALAR:1}[a.type];
    assert(!view.byteStride||view.byteStride===stride*type.BYTES_PER_ELEMENT);
    return new type(b.buffer,b.byteOffset+end+8+(view.byteOffset||0)+(a.byteOffset||0),a.count*stride);
  }
  return {g,attr};
};
const ball=read('ball');
let radius=0;
for (const mesh of ball.g.meshes)for(const part of mesh.primitives){
  const xyz=ball.attr(part.attributes.POSITION);
  for(let k=0;k<xyz.length;k+=3)radius=Math.max(radius,Math.hypot(...xyz.subarray(k,k+3)));
}
assert(radius>.0289 && radius<.030);
const {g,attr}=read('shiba'),skin=g.skins[0],order=skin.joints;
assert.deepEqual(order.map(n=>g.nodes[n].name),Array.from(joints()));
const inverse=attr(skin.inverseBindMatrices);
const bones=order.map((node,i)=>({
  parent:order.findIndex(p=>g.nodes[p].children?.includes(node)),matrix:new M(),
  bind:new M().fromArray(inverse,i*16),skin:new M()
}));
const groups=[];
for(const mesh of g.meshes)for(const part of mesh.primitives){
  const a=part.attributes,p=attr(a.POSITION),j=attr(a.JOINTS_0),w=attr(a.WEIGHTS_0),faces=attr(part.indices);
  const front=[],feet=[],tri=[],lower=[];
  for(let i=0;i<p.length/3;i++){
    const v=new V().fromArray(p,i*3);
    if(v.y<.13)feet.push(i);
    if(v.y<.34)lower.push(i);
    if(v.y>.34 && v.z>.246)front.push(i);
  }
  const keep=new Set(front);
  for(let i=0;i<faces.length;i+=3){
    if(keep.has(faces[i])||keep.has(faces[i+1])||keep.has(faces[i+2]))
      tri.push(faces[i],faces[i+1],faces[i+2]);
  }
  const xyz=new Map();
  for(const id of [...lower,...new Set(tri)]) {
    const influences=[];
    for(let k=id*4;k<id*4+4;k++)if(w[k])influences.push([bones[j[k]].skin,w[k]]);
    xyz.set(id,{rest:new V().fromArray(p,id*3),point:new V(),influences});
  }
  groups.push({name:g.materials[part.material].name,feet:feet.map(id=>xyz.get(id)),
    lower:lower.map(id=>xyz.get(id)),
    mouth:[...new Set(tri)].map(id=>xyz.get(id)),tri:tri.map(id=>xyz.get(id).point)});
}
const toy=new V(),q=new T.Quaternion(),tmp=new V(),unit=new V(1,1,1),root=new M();
const triangle=new T.Triangle(),closest=new V(),up=new V(0,1,0);
function apply(v){
  v.point.set(0,0,0);
  for(const [m,w] of v.influences)v.point.addScaledVector(tmp.copy(v.rest).applyMatrix4(m),w);
  return v.point;
}
let floor=1,contactMin=1,contactMax=0,bites=0,nearest=1;
const perPart=new Map();
const samples=90*38;
const smellSteps=90*3;
let muzzleMin=1;
for(let i=0;i<samples+smellSteps;i++){
  if(i===samples){
    issue('RESET',NaN,NaN);
    assert(issue('SNIFF',NaN,NaN));
  }
  const f=frame(1/90);
  root.compose(tmp.set(...f.slice(0,3)),q.setFromAxisAngle(up,f[3]),unit);
  toy.set(f[8],f[9],f[10]);
  for(const [i,b] of bones.entries()){
    b.matrix.compose(tmp.fromArray(f[7],i*7),q.fromArray(f[7],i*7+3),unit);
    b.matrix.premultiply(b.parent===-1?root:bones[b.parent].matrix);
    b.skin.multiplyMatrices(b.matrix,b.bind);
  }
  let dist2=Infinity;
  for(const group of groups){
    for(const v of group.feet){
      const p=apply(v);
      const ground=Math.abs(p.x+4.95)<1.15 && Math.abs(p.z+1.52)<.8 ? .45:0;
      floor=Math.min(floor,p.y-ground);
    }
    if(i>=samples){
      for(const v of group.mouth)muzzleMin=Math.min(muzzleMin,apply(v).y);
      continue;
    }
    if(!f[11]||Math.hypot(f[8]-f[0],f[10]-f[2])>.6)continue;
    for(const v of group.mouth)apply(v);
    const tr=group.tri;
    let gap=Infinity;
    for(let k=0;k<tr.length;k+=3){
      const a=tr[k],b=tr[k+1],c=tr[k+2];
      if(a.distanceToSquared(toy)>.0049&&b.distanceToSquared(toy)>.0049&&c.distanceToSquared(toy)>.0049)continue;
      triangle.set(a,b,c).closestPointToPoint(toy,closest);
      gap=Math.min(gap,closest.distanceToSquared(toy));
    }
    if(Number.isFinite(gap))perPart.set(group.name,Math.min(gap,perPart.get(group.name)??1));
    dist2=Math.min(gap,dist2);
  }
  nearest=Math.min(nearest,Math.sqrt(dist2));
  if(f[12]){
    contactMin=Math.min(contactMin,Math.sqrt(dist2));
    contactMax=Math.max(contactMax,Math.sqrt(dist2));
    bites++;
  }
}
const mm=n=>(n*1000).toFixed(3);
console.log('Steps',samples,'gripped',bites,'max toy radius (mm)',mm(radius));
console.log('Minimum paw clearance (mm)',mm(floor),'grip surface distance (mm)',mm(contactMin),mm(contactMax));
for(const [part,d] of perPart)console.log(part,'closest to ball centre (mm)',mm(Math.sqrt(d)));
assert(bites>550 && contactMax-contactMin<.0001);
assert(nearest>=radius && contactMax<radius+.001);
assert(floor>-.003);
console.log('Additional sniff steps',smellSteps,'muzzle to ground minimum (mm)',mm(muzzleMin));
assert(muzzleMin>0 && muzzleMin<.027);

// Evaluate the final skinned paws (including wrist flexion), independently
// of the controller's phase, foot targets and clip label. Order LF RF LH RH.
function footTrack(count,cmd,deck=false){
  issue('RESET',NaN,NaN);
  assert(issue(...cmd));
  const tracks=[];
  for(let i=0;i<count;i++){
    const f=frame(1/90);
    for(const [index,b] of bones.entries()){
      b.matrix.compose(tmp.fromArray(f[7],index*7),q.fromArray(f[7],index*7+3),unit);
      if(b.parent!==-1)b.matrix.premultiply(bones[b.parent].matrix);
      b.skin.multiplyMatrices(b.matrix,b.bind);
    }
    const y=[1,1,1,1];
    for(const group of groups)for(const v of group.feet){
      const id=(v.rest.z<0?2:0)+(v.rest.x<0?1:0);
      const p=apply(v);
      if(deck){
        p.applyAxisAngle(up,f[3]);
        p.x+=f[0];p.y+=f[1];p.z+=f[2];
        if(Math.abs(p.x+4.95)<1.15 && Math.abs(p.z+1.52)<.8)p.y-=.45;
      }
      y[id]=Math.min(y[id],p.y);
    }
    tracks.push({i,task:f[5],v:f[4],y});
  }
  return tracks;
}
function analyseSteps(tag,rows,start,end,order){
  const segment=rows.slice(start,end);
  const near=.002;
  const count=segment.length;
  const contacts=[0,1,2,3].map(j=>segment.filter(f=>f.y[j]<near).length);
  const strikes=[0,1,2,3].map(j=>segment.filter(f=>f.y[j]<near&&rows[f.i-1].y[j]>=near).map(f=>f.i));
  const foot=['LF','RF','LH','RH'];
  const events=strikes.flatMap((times,j)=>times.map(i=>({i,j}))).sort((a,b)=>a.i-b.i);
  console.log(tag,'ticks',start,end-1,'near floor %',contacts.map(n=>(100*n/count).toFixed(1)).join(' '),
    'steps',strikes.map(a=>a.length).join(' '));
  if(process.argv.includes('--trace'))console.log(events.map(({i,j})=>i+foot[j]).join(' '));
  assert(segment.every(f=>f.v>1.5 && Math.min(...f.y)>-.003));
  assert(Math.min(...strikes.map(s=>s.length))>=3);
  if(order){
    assert(contacts.every(n=>n/count>.14 && n/count<.36));
    for(const [k,event] of events.entries()){
      assert.equal(event.j,order[k%4],tag+' unexpected paw at '+event.i);
      if(k)assert(event.i-events[k-1].i>=2,tag+' coincident strikes');
    }
  }else{
    assert(contacts.every(n=>n/count>.30 && n/count<.55),tag+' lost support');
    const fronts=events.filter(e=>e.j<2);
    for(const [k,event] of fronts.entries()){
      if(k)assert.notEqual(event.j,fronts[k-1].j,tag+' missing diagonal');
    }
    for(const event of events){
      if(event.i<=start+1 || event.i>=end-2)continue;
      assert(strikes[3-event.j].some(i=>Math.abs(event.i-i)<=1),tag+' split diagonal at '+event.i);
    }
  }
}
const reach=footTrack(730,['FETCH',1.1,1.28]);
analyseSteps('straight',footTrack(424,['GO',5.0,1.28]),70,423);
analyseSteps('carrying',reach,495,715);
analyseSteps('roaming',footTrack(440,['EXPLORE',NaN,NaN]),270,438);
analyseSteps('fast left',reach,87,247,[2,3,1,0]);
analyseSteps('fast right',footTrack(194,['FETCH',-8.9,-2.4]),86,167,[3,2,0,1]);

const dash=footTrack(320,['SPRINT',NaN,NaN]);
assert(dash.slice(127,249).every(f=>f.v>3.89 && f.task==='SPRINT'));
analyseSteps('solo sprint',dash,127,249,[3,2,0,1]);
const mount=footTrack(530,['MOUNT',NaN,NaN],true);
const jump=mount.filter(row=>row.task==='UP');
const minClearance=Math.min(...mount.flatMap(row=>row.y));
const hits=[0,1,2,3].map(j=>jump.findIndex((f,i)=>i>45 && f.y[j]<.002));
const delay=Math.min(...hits.slice(2))-Math.min(...hits.slice(0,2));
console.log('Mount clearance (mm)',mm(minClearance),'contacts LF RF LH RH',hits,'fore to hind (ms)',Math.round(delay/90*1000));
assert(minClearance>-.003 && hits.every(i=>i>58) && delay>=11 && delay<18);
assert(mount.slice(-50).every(f=>f.task==='PERCH' && f.y.every(y=>y<.002)));

// The elbow, chest fur and hocks can cross the floor even when all four
// toe bones are correctly placed. Exercise the whole transition both ways.
issue('RESET',NaN,NaN);
assert(issue('PAT',-5.45,2.15));
const stages=new Set();
let minBody=1,minFur=1,restFrames=0;
for(let i=0;i<645;i++){
  if(i===370)assert(issue('PET',NaN,NaN));
  if(i===580)assert(issue('CALL',NaN,NaN));
  const f=frame(1/90);
  if(f[5]!=='SETTLE')continue;
  stages.add(f[6]);
  assert(Math.hypot(f[0]+5.45,f[2]-2.15)<.001 && f[4]===0);
  if(f[6]==='Lie')restFrames++;
  if(f[6]==='Lie' && restFrames%8!==1)continue;
  for(const [j,b] of bones.entries()){
    b.matrix.compose(tmp.fromArray(f[7],j*7),q.fromArray(f[7],j*7+3),unit);
    if(b.parent!==-1)b.matrix.premultiply(bones[b.parent].matrix);
    b.skin.multiplyMatrices(b.matrix,b.bind);
  }
  for(const group of groups){
    const fur=group.name==='Guard hair';
    for(const v of group.lower){
      const y=apply(v).y;
      if(fur)minFur=Math.min(minFur,y);
      else minBody=Math.min(minBody,y);
    }
  }
}
console.log('Stay clearance (mm), body and fur',mm(minBody),mm(minFur),[...stages]);
assert(minBody>-.002 && minFur>-.003 && restFrames>40);
assert(['Watch','LieDown','Lie','Pet','Rise'].every(phase=>stages.has(phase)));
