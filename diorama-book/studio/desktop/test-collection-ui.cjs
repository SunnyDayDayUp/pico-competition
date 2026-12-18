// Run in a separate Electron profile, exercising the real protocol without editing the book.
const {app}=require('electron');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'rujuan-ui-'));
app.setPath('userData',dir);
app.commandLine.appendSwitch('disable-background-timer-throttling');
const delay=ms=>new Promise(ok=>setTimeout(ok,ms));
const timeout=setTimeout(()=>{console.error('UI test timed out');app.exit(1)},55000);
app.once('browser-window-created',(_,win)=>{
  const web=win.webContents;
  web.on('console-message',(_,e)=>{if(e.level==='error')console.error(e.message)});
  web.once('did-finish-load',async()=>{
    try{
      const js=expr=>web.executeJavaScript(expr);
      const wait=async expr=>{
        for(let i=0;i<120;i++){if(await js('Boolean('+expr+')'))return;await delay(80)}
        throw Error('Not ready '+expr+' '+(await js("document.body.innerText.slice(0,400)")));
      };
      const click=async action=>{
        const expr='document.querySelector(\'[data-action="'+action+'"]\')';
        await wait(expr+' && !busy');await js(expr+'.click()');
        await delay(120);
      };
      await click('collection');
      await wait("document.querySelectorAll('.piece-card').length===41");
      await js("const inp=document.querySelector('#piece-search');inp.value='白马';inp.dispatchEvent(new Event('input'))");
      await wait("document.querySelector('[data-action=\"piece:horse\"]')");
      assert.ok(await js("document.querySelectorAll('.piece-card').length<41"));
      await click('piece:horse');
      await wait("document.querySelector('#collection-view .stats')?.innerText");
      await js("document.querySelector('[data-view=side]').click()");
      await click('frompiece:1');
      await wait("document.querySelector('.motion-bar output')?.innerText.startsWith('1.3')");
      await click('sceneversion:0.5');
      await wait("document.querySelector('.mesh .tag')?.innerText.startsWith('V0.5') && document.querySelector('.form').hidden");
      await click('sceneversion:0.6');
      await wait("document.querySelector('.mesh .tag')?.innerText.startsWith('V0.6') && document.querySelector('.form').hidden");
      await click('sceneversion:0.7');
      await wait("document.querySelector('.mesh .tag')?.innerText.startsWith('V0.7') && document.querySelector('.form').hidden");
      await click('sceneversion:0.8');
      await wait("document.querySelector('.mesh .tag')?.innerText.startsWith('V0.8') && !document.querySelector('.form').hidden");
      await wait("document.querySelector('[data-action=\"scenecheck:rustle-mini\"]') && document.querySelector('[data-view=rider]')");
      await click('pagepieces');
      await wait("document.querySelectorAll('.piece-card').length>3");
      assert.ok(await js("document.querySelectorAll('.piece-card').length<41"));
      console.log('OK: gallery, search, standalone WebGL, scene seek, version switch, page filter');
      clearTimeout(timeout);app.exit(0);
    }catch(e){console.error(e);app.exit(1)}
  });
});
require('./main.cjs');
