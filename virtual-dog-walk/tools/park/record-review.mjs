// Snapshot the same commands at 90 Hz. Keep every second tick for the viewer.
// Clocks are relative to the task boundary for jumps, pickup and delivery.
// The archived baseline is only regenerated with an explicit prior module.
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {writeFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import assert from 'node:assert/strict';

const old=process.argv[2];
const engine=await import(pathToFileURL(resolve(old || 'build/park/js/park.mjs')));
// The running clips compare the last park build. Retain the original
// comparison baseline for the earlier jump, turn and interaction edits.
const platformOnly=old && process.argv[3]==='--platform';
const archive=old && !platformOnly && process.argv[3]?await import(pathToFileURL(resolve(process.argv[3]))):engine;
const {joints}=engine;
assert.deepEqual(joints(),archive.joints());
assert.equal(joints().length,37);
function run(count,commands,{frame,issue}=archive){
  issue('RESET',NaN,NaN);
  return Array.from({length:count},(_,i)=>{
    if(commands[i])assert(issue(...commands[i]));
    const row=frame(1/90);
    return {task:row[5],squint:row[26]??0,pose:[...row.slice(0,4),...row[7],...row.slice(8,12),...row[22]]};
  });
}
const demo=run(1800,{});
const route=run(470,{0:['GO',5,1.28],280:['GO',-6.3,1.75]});
const straight=run(290,{0:['GO',5,1.28]},engine);
const sprint=run(730,{0:['FETCH',1.1,1.28]},engine);
const calm=run(1290,{0:['WAIT',NaN,NaN],620:[old?'WAIT':'SNIFF',NaN,NaN],1000:['PET',NaN,NaN]});
const data=[];
const cut=(rows,start,count)=>{
  for(let i=0;i<count;i++){
    const pose=rows[start+i*2].pose;
    assert(pose.length===271);
    data.push(...pose);
  }
};
const at=task=>{
  const i=demo.findIndex(row=>row.task===task);
  assert(i>=0);
  return i;
};
if(platformOnly){
  for(const [name,lead,count] of [['UP',10,62],['PERCH',0,111],['DOWN',12,63]])
    cut(demo,at(name)-lead,count);
  writeFileSync('tools/park/web/before-platform.bin',gzipSync(new Uint8Array(new Float32Array(data).buffer)));
  process.exit(0);
}
cut(straight,78,94);
cut(sprint,88,80);
cut(sprint,496,108);
cut(route,250,78);
cut(demo,at('UP')-10,62);
cut(demo,at('PERCH'),111);
cut(demo,at('DOWN')-12,63);
cut(demo,at('PICK')-45,74);
cut(demo,at('RETURN'),126);
cut(demo,at('RELEASE')-24,101);
cut(calm,607,145);
cut(calm,31,260);
cut(calm,984,151);
const output=old?'tools/park/web/previous.bin':'build/park/review.bin';
const bytes=gzipSync(new Uint8Array(new Float32Array(data).buffer));
console.log(output,data.length/271,'poses',bytes.length,'bytes');
writeFileSync(output,bytes);

// Real footage is the master clock for the two studies. Map authored
// source frames to measured contact/recovery events in the live 90 Hz rig.
// Interpolate local transforms for slow motion without skipping film frames.
if(!old){
  // Preserve the original 271-float skeletal recordings. The soft blink
  // is a vertex morph so it needs its own sample even for a paused frame.
  const eyelids=Uint8Array.from({length:151},(_,i)=>Math.round(255*calm[984+i*2].squint));
  assert(Math.max(...eyelids)>240 && !eyelids[0] && !eyelids.at(-1));
  writeFileSync('build/park/pet-lids.bin',eyelids);
  const dash=run(200,{0:['SPRINT',NaN,NaN]},engine);
  const mount=run(520,{0:['MOUNT',NaN,NaN]},engine);
  const up=mount.findIndex(row=>row.task==='UP');
  assert(up>0 && mount[up+210].task==='PERCH');
  const pairs=[];
  function sync(rows,base,keys){
    let k=1;
    for(let n=keys[0][0];n<=keys.at(-1)[0];n++){
      if(n>keys[k][0])k++;
      const [from,t0]=keys[k-1],[to,t1]=keys[k];
      const t=base+t0+(n-from)/(to-from)*(t1-t0);
      const j=Math.floor(t),f=t-j;
      const a=rows[j].pose,b=rows[j+1].pose;
      const out=a.map((v,i)=>v+(b[i]-v)*f);
      for(let q=7;q<263;q+=7){
        const sign=a.slice(q,q+4).reduce((s,v,i)=>s+v*b[q+i],0)<0?-1:1;
        for(let i=q;i<q+4;i++)out[i]=a[i]*(1-f)+b[i]*(f*sign);
        const length=Math.hypot(...out.slice(q,q+4));
        for(let i=q;i<q+4;i++)out[i]/=length;
      }
      pairs.push(...out);
    }
  }
  // Two consecutive strides, then the jump starting with the weight shift.
  sync(dash,0,[[30,127],[40,132],[51,136],[54,139],[66,146],
               [82,151],[92,155],[103,160],[106,163],[118,170],[133,175]]);
  sync(mount,up,[[12,0],[16,15],[20,23],[26,39],[30,62],[32,70],
                 [36,81],[38,84],[40,95],[50,145],[59,180],[83,235]]);
  assert.equal(pairs.length,176*271);
  writeFileSync('build/park/studies.bin',gzipSync(new Uint8Array(new Float32Array(pairs).buffer)));
}
