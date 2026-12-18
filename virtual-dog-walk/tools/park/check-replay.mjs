import assert from 'node:assert/strict';
import {RecentFrames,FPS} from './web/history.js';

const history=new RecentFrames();
const s=Array(27).fill(0);
s[7]=new Float64Array(37*7);
s[21]=[1,2];
s[22]=new Float64Array([0,0,0,1]);
function add(t,dt){
  s[7][0]=s[18]=s[21][0]=s[22][0]=t;
  s[26]=t%1;
  history.record(dt,s,{x:t});
}
assert.deepEqual(history.clip(),[]);
add(0,0);
assert.equal(history.clip().length,1);
for(let i=1;i<=150;i++)add(i/60,1/60);
const short=history.clip();
assert.equal(short.length,75);
assert.equal(short.at(-1).state[18],2.5);
for(let i=151;i<=3600;i++)add(i/60,1/60);
const clip=history.clip();
assert.equal(clip.length,FPS*10);
assert(history.rows.length<=602);
assert.equal(short.at(-1).state[7][0],2.5);
assert.equal(clip.at(-1).state[18],60);
assert.equal(clip[156].time.toFixed(3),'55.233');
for(const [i,row] of clip.entries()){
  const t=(3600-2*(clip.length-1-i))/60;
  assert.equal(row.view.x,t);
  assert.equal(row.state[26],t%1);
  for(const j of [7,21,22])assert.equal(row.state[j][0],t);
}
history.clear();
add(0,0);
assert.equal(history.clip().length,1);
// At quarter speed, keep the preceding 10 s of viewing time, independent
// of the slower simulation clock and the variable display cadence.
let wall=0;
for(let i=0;i<901;i++){
  const dt=[.012,.033,.043][i%3];
  wall+=dt;add(wall*.25,dt);
}
const slow=history.clip();
assert.equal(slow.length,300);
assert.equal(slow.at(-1).state[18],wall/4);
assert(Math.abs(slow[0].state[18]-(wall-10)/4)<.02);
for(let i=1;i<slow.length;i++)assert(slow[i].time>=slow[i-1].time);
console.log('Replay passed: 60 s rolling window, immutable bones/ball/path, short clips, reset, slow motion and variable frame time.');
