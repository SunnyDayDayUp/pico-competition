'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
function read(route){
  const params={method:'GET',path:'/api/sangetsuki-demo/'+route,label:'',revision:'',size:0};
  const run=spawnSync('python3',['-B',path.join(__dirname,'bridge.py')],{input:JSON.stringify(params)+'\n',maxBuffer:16*1024*1024});
  assert.equal(run.status,0);
  const end=run.stdout.indexOf(10);
  assert.equal(JSON.parse(run.stdout.subarray(0,end))[0],200);
  return run.stdout.subarray(end+1);
}
const {book,stage}=JSON.parse(read('book')),a=book.assets['look-back-pano'];
assert.ok(stage>=4);
assert.deepEqual(read(a.study.image),fs.readFileSync(path.join(root,'../stories/sangetsuki-demo',a.study.image)));
const code=fs.readFileSync(path.join(root,'web/app.js'),'utf8');
const pose=require('node:vm').runInNewContext('('+code.slice(code.indexOf('function clearingPose('),code.indexOf('function clearingMap('))+')');
const cues=a.motionPlan.cues;
assert.equal(cues[0].start,0);
assert.equal(cues.at(-1).end,book.pages.find(p=>p.id==='look-back').seconds);
assert.deepEqual(cues.map(c=>c.action),['hold','enter','lap','lap','turn','roar','breath','roar','leave','hold','return']);
for(let i=1;i<cues.length;i++){
  const cur=cues[i];
  assert.equal(cur.start,cues[i-1].end);
  const prev=pose(cues,cur.start-.000001),next=pose(cues,cur.start);
  if(prev.visible&&next.visible)assert.ok(Math.hypot(next.x-prev.x,next.y-prev.y)<.001);
}
for(const c of cues.filter(c=>c.action==='lap')){
  let angle=0,last;
  for(let j=0;j<=360;j++){
    const {x,y}=pose(cues,c.start+(c.end-c.start)*j/360);
    assert.ok(x>100&&x<340&&y>40&&y<175);
    const value=Math.atan2(y-105,x-212);
    if(last!=null)angle+=Math.atan2(Math.sin(value-last),Math.cos(value-last));
    last=value;
  }
  assert.ok(Math.abs(Math.abs(angle)-2*Math.PI)<.001);
}
for(const t of [16,17,18])assert.equal(pose(cues,t).x,218);
assert.equal(pose(cues,21.95).x>550,true);
assert.equal(pose(cues,22).visible,false);
console.log('OK',a.study.version,'Two continuous laps on the left, two roars, pause and exit to the right.');
