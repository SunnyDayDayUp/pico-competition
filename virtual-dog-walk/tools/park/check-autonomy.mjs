// Test the actual web bridge at multiple display rates and without a renderer.
import assert from 'node:assert/strict';
import {issue,frame} from '../../build/park/js/park.mjs';
import {RecentFrames} from './web/history.js';
const events=new Set();
const drives=['excitement','fatigue','curiosity','bond'];
const history=new RecentFrames();
const start=(seed,values)=>assert(issue('AUTONOMY',seed,NaN,values));
function run(seed,hz){
  start(seed);
  const frames=[];
  let decisions=0,quiet=0;
  for(let i=1;i<=hz*120;i++){
    const f=frame(1/hz),m=f[27];
    assert.equal(m.mode,'autonomy');
    assert.equal(m.seed,seed);
    assert(drives.every(k=>m[k]>=0 && m[k]<=1));
    assert(f[7].every(Number.isFinite));
    assert(!f[19] && Math.abs(f[0])<10 && Math.abs(f[2])<5);
    quiet=m.decisions===decisions?quiet+1:0;
    assert(quiet<hz*20,'unfinished intent '+m.intent+' seed '+seed);
    decisions=m.decisions;
    events.add(m.intent);
    if(i%hz===0)frames.push([f[0],f[1],f[2],f[3],f[5],m,...f[7]]);
  }
  return frames;
}
assert.equal(issue('AUTONOMY',0,NaN),false);
assert.equal(issue('AUTONOMY',1000000,NaN),false);
assert.equal(issue('AUTONOMY',2,NaN,new Float64Array([1,.3,NaN,.5])),false);
const baseline=run(7319,30);
for(const hz of [60,90])assert.deepEqual(run(7319,hz),baseline);
const signatures=new Set();
for(const seed of [1,2,3,12,17,22,42,777,2809,5011,7319,92344,999999]){
  const r=run(seed,30);
  signatures.add(r.map(x=>x[5].intent).join(','));
}
assert.equal(signatures.size,13);
for(const intent of ['INVITE','VISIT','EXPLORE','INVESTIGATE','SNIFF','RETRIEVE','JUMP','RUN','REST'])
  assert(events.has(intent),intent);
start(7319,new Float64Array([.4,.96,.37,.23]));
assert.deepEqual(drives.map(k=>frame(0)[27][k]),[.4,.96,.37,.23]);
for(let i=0;i<120;i++)history.record(1/30,frame(1/30),{});
const clip=history.clip();
assert(clip[1].state[27].fatigue>clip.at(-1).state[27].fatigue);
assert.equal(clip.at(-1).state[27].reason,'TIRED');
assert.equal(clip.at(-1).state[13],0);
assert(issue('WAIT',NaN,NaN));
assert.equal(frame(0)[27].mode,'manual');
assert(issue('RESUME_AI',NaN,NaN));
assert.equal(frame(0)[27].mode,'autonomy');
assert(issue('RESET',NaN,NaN));
assert.equal(frame(0)[27].mode,'demo');
assert.equal(clip[1].state[27].seed,7319);
console.log('Autonomy bridge passed: 13 seeds × 120 s, 30/60/90 Hz match, custom drives, mode switching and replay snapshots.');
