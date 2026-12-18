// Run at the simulation's native 90 Hz. A saved, matching previous park.mjs
// may be passed as an optional path to print a baseline without assertions.
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const {Matrix4,Vector3,Quaternion}=createRequire(import.meta.url)('three');
const baseline=process.argv[2];
const {issue,frame,joints}=await import(baseline?pathToFileURL(resolve(baseline)):'../../build/park/js/park.mjs');
const bytes=readFileSync(new URL('../../app/src/park/assets/park/shiba.glb',import.meta.url));
const rig=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
const order=rig.skins[0].joints;
assert.deepEqual(order.map(i=>rig.nodes[i].name),Array.from(joints()));
const parent=order.map(i=>order.findIndex(j=>rig.nodes[j].children?.includes(i)));
const up=new Vector3(0,1,0),unit=new Vector3(1,1,1);
const tmp=new Vector3(),q=new Quaternion(),world=new Matrix4();
const matrices=order.map(()=>new Matrix4());
const ticks=90;
function replay(count,commands){
  issue('RESET',NaN,NaN);
  return Array.from({length:count},(_,index)=>{
    if(commands[index])assert(issue(...commands[index]));
    const [x,y,z,yaw,speed,task,,pose]=frame(1/ticks);
    world.compose(tmp.set(x,y,z),q.setFromAxisAngle(up,yaw),unit);
    for(const [i,m] of matrices.entries()){
      m.compose(tmp.fromArray(pose,7*i),q.fromArray(pose,7*i+3),unit);
      if(parent[i]>=0)m.premultiply(matrices[parent[i]]);
    }
    const point=i=>new Vector3().setFromMatrixPosition(matrices[i]);
    const trunk=point(3).sub(point(1));
    const feet=[17,22,32,36].map((j,k)=>{
      const paw=point(j).applyMatrix4(world);
      paw.y-=k<2?.022:.025;
      return paw;
    });
    return {index,task,yaw,speed,feet,y,hip:point(1).y+y,chest:point(3).y+y,
      pitch:Math.atan2(trunk.y,Math.hypot(trunk.x,trunk.z))*180/Math.PI};
  });
}
function sliding(rows,level,predicate){
  let metres=0,unsupported=0;
  for(let i=1;i<rows.length-1;i++){
    const f=rows[i],last=rows[i-1];
    if(!predicate(f,last,rows[i+1]))continue;
    if(f.feet.every(p=>p.y>level+.004))unsupported++;
    for(let j=0;j<4;j++){
      const a=f.feet[j],b=last.feet[j];
      if(Math.max(a.y,b.y)<level+.001)metres+=Math.hypot(a.x-b.x,a.z-b.z);
    }
  }
  console.log('Cumulative near-ground paw travel (mm)',Math.round(metres*1000),'unsupported ticks',unsupported);
  if(!baseline)assert(metres<.085 && unsupported===0);
}
const sprint=replay(360,{0:['FETCH',1.1,1.28]});
const fast=sprint.filter(x=>x.speed>2.735).map(x=>x.pitch);
const strikes=[0,1].map(j=>sprint.filter((f,i)=>i>0 && f.feet[j].y<.002 && sprint[i-1].feet[j].y>=.002));
const gaps=[];
for(let i=1;i<strikes[0].length;i++){
  const a=strikes[0][i-1],b=strikes[0][i];
  const inside=strikes[1].filter(x=>x.index>a.index && x.index<b.index);
  if(Math.min(a.speed,b.speed)<=2.735||inside.length!==1)continue;
  const t=inside[0].index;
  gaps.push(Math.min(t-a.index,b.index-t)/(b.index-a.index));
}
const excursion=Math.max(...fast)-Math.min(...fast);
console.log('Sprint trunk pitch range (deg)',excursion.toFixed(2),'short forepaw fractions',gaps.map(n=>n.toFixed(3)).join(' '));
if(!baseline)assert(gaps.length>=4 && gaps.every(n=>n>.20&&n<.32) && excursion>9 && excursion<20);
const demo=replay(900,{});
const ms=t=>Math.round(t*1000/ticks);
for(const task of ['UP','DOWN']){
  const rows=demo.filter(f=>f.task===task);
  const peak=k=>rows.reduce((a,b)=>b[k]>a[k]?b:a).index;
  const floor=task==='UP'?.45:0;
  const contacts=[0,1,2,3].map(i=>rows.slice(Math.floor(rows.length*.59)).find(f=>f.feet[i].y<floor+.002).index);
  const [lf,rf,lh,rh]=contacts;
  const ascending=task==='UP';
  const mid=k=>rows.find(f=>ascending?f[k]>=.535:f[k]<=.535).index;
  const lag=ms(mid('hip')-mid('chest'));
  const high=Math.max(...rows.map(f=>f.y));
  const pitch=Math.max(...rows.map(f=>f.pitch*(ascending?1:-1)));
  const pair=ms(Math.abs(lf-rf)),rear=ms(Math.min(lh,rh)-Math.min(lf,rf));
  console.log(task,'max root',high.toFixed(3),'m, pitch',pitch.toFixed(1),'deg, chest-to-hip midpoint delay',lag,'ms, left-right forepaw difference',pair,'ms, first fore to first hind',rear,'ms');
  if(!baseline){
    assert(high<=.48 && pitch>28 && pitch<51 && lag>=55 && lag<180);
    if(ascending)assert(ms(peak('hip')-peak('chest'))>=75);
    else assert(rows.every((r,i)=>!i||r.y<=rows[i-1].y+1e-8));
    assert(pair>=15 && pair<75 && rear>90 && rear<180);
  }
}
console.log('Deck turn');
sliding(demo,.45,(f,p)=>f.task==='PERCH' && p.task==='PERCH');
console.log('Slow part of reversal');
sliding(replay(1000,{0:['GO',5,1.28],280:['GO',-6.3,1.75],515:['WAIT',NaN,NaN],730:['PET',NaN,NaN]}),
  0,(f,p,n)=>f.speed<.6 && Math.abs(n.yaw-p.yaw)*ticks/2>1);
