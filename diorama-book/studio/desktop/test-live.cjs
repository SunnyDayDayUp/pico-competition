'use strict';
const {observe}=require('./live.cjs');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict');
const {setTimeout:delay}=require('node:timers/promises');
(async()=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'rujuan-test-'));
  const studio=path.join(root,'studio'),web=path.join(studio,'web'),story=path.join(root,'stories','sangetsuki-demo');
  for(const dir of [web,story])fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(story,'book.json'),'initial');
  fs.writeFileSync(path.join(web,'viewer.bundle.js'),'initial');
  const events=[],stop=observe(studio,k=>events.push(k));
  try{
    const replace=()=>{fs.writeFileSync(path.join(story,'book.tmp'),'{}');fs.renameSync(path.join(story,'book.tmp'),path.join(story,'book.json'))};
    await delay(100);replace();replace();await delay(650);
    replace();await delay(650);
    fs.writeFileSync(path.join(web,'viewer.bundle.js'),'test');await delay(650);
    assert.deepEqual(events,['book','book','ui']);console.log('OK · atomic book updates, debouncing and UI update');
  }finally{stop();fs.rmSync(root,{recursive:true})}
})();
