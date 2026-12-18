import {binding} from './bindings.mjs';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const root=new URL('../../stories/sangetsuki-long/',import.meta.url);
const book=JSON.parse(readFileSync(new URL('book.json',root)));
const groups={};
for(const {id:page} of book.pages){
  const file=readFileSync(new URL(book.assets[page+'-mini'].prototype,root));
  const {nodes}=JSON.parse(file.subarray(20,20+file.readUInt32LE(12)));
  for(const p of nodes)for(const i of p.children||[])nodes[i].parent=p;
  const keys=nodes.filter(n=>n.mesh!=null).map(n=>binding(n,{page,place:'default'}));
  for(const key of new Set(keys.filter(Boolean)))(groups[key]??=[]).push(page);
}
assert.deepEqual(groups['person-li'],['golden-years','unsent','eastbound','riverside']);
assert.equal(groups['person-yuan'].length,7);
assert.equal(groups['person-attendant'].length,6);
for(const id of ['person-wife','person-child','person-crowd','place-home','place-list','place-office','place-return'])
  assert.deepEqual(groups[id],['golden-years'],id);
assert.deepEqual(groups['place-hall'],['unsent']);
assert.deepEqual(groups['place-inn'],['riverside']);
assert.deepEqual(groups['person-clerks'],['unsent']);
assert.deepEqual(groups['person-officer'],['eastbound']);
console.log('OK: shared roles and location bindings in 12 current GLBs');
