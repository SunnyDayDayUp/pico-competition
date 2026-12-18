'use strict';
const {watchFile,unwatchFile,readdirSync}=require('node:fs');
const {join}=require('node:path');

// Stat only the small set of editorial inputs, including across atomic replacement.
// macOS FSEvents can be unavailable in a sandbox, even with readable files.
function observe(root,onChange){
  const watched=new Map();
  let timer,kind='book';
  function changed(type){
    if(type==='ui')kind='ui';
    clearTimeout(timer);
    timer=setTimeout(()=>{const send=kind;kind='book';onChange(send)},120);
  }
  function subscribe(file,fn){
    if(watched.has(file))return;
    const ready=stat=>{if(stat.nlink)fn()};
    watched.set(file,ready);
    watchFile(file,{persistent:false,interval:320},ready);
  }
  const stories=join(root,'../stories');
  function scan(){
    for(const name of readdirSync(stories)){
      if(/^[a-z0-9][a-z0-9_-]{0,63}$/.test(name)){
        subscribe(join(stories,name,'book.json'),()=>changed('book'));
      }
    }
  }
  scan();
  subscribe(stories,scan);
  subscribe(join(stories,'visual-library.json'),()=>changed('book'));
  for(const name of ['index.html','style.css','app.js','art.js','viewer.bundle.js']){
    subscribe(join(root,'web',name),()=>changed('ui'));
  }
  return ()=>{clearTimeout(timer);for(const [file,fn] of watched)unwatchFile(file,fn)};
}
module.exports={observe};
