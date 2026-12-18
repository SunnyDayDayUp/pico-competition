// Names and part IDs exported by pipeline/collection.py and memories.py.
// Use the parent as well as the part ID: several actors share parts 53/54.
export function actor(mesh,page,piece=''){
  const n=parseInt(mesh.name,10), parent=mesh.parent?.name||'';
  if([23,24,25,26,41,49,50,51].includes(n))return 'yuan';
  if([29,30,31,42].includes(n))return 'attendant';
  if(n>=73&&n<=78)return 'li';
  if(n!==53&&n!==54)return '';
  if(piece==='family')return /006/.test(mesh.name)?'child':'wife';
  if(piece)return piece.split('-')[0];
  if(parent.startsWith('extra'))return 'crowd';
  if(parent.startsWith('official'))return page==='unsent'?'clerks':'officer';
  return ({friend:'yuan',li:'li',poet:'li',writer:'li',wife:'wife',child:'child'})[parent]||'';
}
export function binding(mesh,{page,piece,place}){
  const who=actor(mesh,page,piece), n=parseInt(mesh.name,10);
  if(who)return [23,25,29,41,42,49,50,53,73,75,76].includes(n)?'person-'+who:'';
  if(!place||n<=2||[20,21,22,27,28,32,33,36,40,43,45,47,48,59,60,62,64].includes(n))return '';
  if(page==='golden-years'){
    const zone=({'离家':'home','放榜':'list','初任':'office','归家':'return'})[mesh.parent?.name];
    if(zone)return 'place-'+zone;
  }
  if(page==='unsent'&&[61,84].includes(n))return 'place-hall';
  if(page==='riverside'&&[71,87].includes(n))return 'place-inn';
  return 'place-'+place;
}
