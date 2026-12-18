'use strict';
const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('rujuanLive',{
  listen(fn){
    ipcRenderer.on('studio-change',(_,kind)=>fn(kind==='ui'?'ui':'book'));
  }
});
