import {RecentFrames,FPS} from './history.js';
import {encodeClip} from './video.js';

const $=id=>document.getElementById(id);
const surface=(w,h)=>{
  const c=document.createElement('canvas');
  c.width=w;c.height=h;
  return c;
};
const seconds=i=>(i/FPS).toFixed(2);
const title='点「标注」圈出问题，复制此帧后粘贴到对话中';
function save(url,name){
  const link=document.createElement('a');
  link.href=url;link.download=name;document.body.append(link);link.click();link.remove();
}

export function makeReplay({canvas,icon,captureView,restoreView,paint,describe,orbit,drawInitial}){
  const history=new RecentFrames();
  const box=$('exportBox'),progress=$('exportProgress'),movie=$('moviePreview'),photo=$('stillPreview');
  const seek=$('seek'),hint=$('frameHint'),marker=$('pin'),pinMode=$('pinMode');
  let frames=[],index=0,playing=false,started=0,from=0,marking=false,pin=null;
  let job=null,objectUrl=null,thumb=null,thumbTime=-1,dirty=false;
  const current=()=>frames[index];
  const busy=()=>box.open;
  function reset(s){
    // A pause in the same event loop as reset must have a real initial frame.
    history.clear();thumb=null;thumbTime=-1;
    drawInitial(s);
    record(0,s);
  }
  function record(dt,s){
    // Called immediately after WebGL rendering, while the drawing buffer is valid.
    if(!thumb || history.time+dt-thumbTime>=.4){
      thumb=surface(156,90);
      const w=canvas.width,h=canvas.height;
      const scale=Math.max(156/w,90/h);
      thumb.getContext('2d').drawImage(canvas,(156-w*scale)/2,(90-h*scale)/2,w*scale,h*scale);
      thumbTime=history.time+dt;
    }
    history.record(dt,s,{...captureView(),thumb});
  }
  function filmstrip(){
    const film=$('film');
    const n=Math.min(frames.length,Math.max(5,Math.round(film.clientWidth/72)));
    film.replaceChildren();
    for(let k=0;k<n;k++){
      const sample=frames[Math.round((frames.length-1)*(k+.5)/n)].view.thumb;
      const tile=surface(sample.width,sample.height);
      tile.getContext('2d').drawImage(sample,0,0);film.append(tile);
    }
  }
  function setMark(on){
    marking=on;
    pin=null;marker.hidden=true;
    document.body.classList.toggle('marking',on);
    pinMode.setAttribute('aria-pressed',String(on));
    pinMode.querySelector('span').textContent=on?'取消':'标注';
    hint.textContent=on?'点画面标记位置，再复制此帧':title;
    orbit.enabled=!on;
  }
  function place(x,y){
    if(!marking)return;
    pin={x:x/innerWidth,y:y/innerHeight};
    marker.hidden=false;
    marker.style.left=pin.x*100+'%';marker.style.top=pin.y*100+'%';
    pinMode.querySelector('span').textContent='清除';
    hint.textContent='可重新点选位置，标记会随图片一起复制';
  }
  function play(on){
    playing=on;
    if(on){
      if(index===frames.length-1)select(0);
      from=index;started=performance.now();
    }
    const button=$('runClip');
    button.innerHTML=icon(on?'pause':'play');
    button.title=on?'暂停回放':'播放回放';
    button.setAttribute('aria-label',button.title);
  }
  function select(i){
    index=Math.min(frames.length-1,Math.max(0,i));
    setMark(false);
    restoreView(current().view,true);
    seek.value=String(index);
    const detail='第 '+(index+1)+' / '+frames.length+' 帧';
    $('clipIndex').textContent=detail;
    $('clipTime').textContent=seconds(index)+' / '+seconds(frames.length)+' s';
    seek.setAttribute('aria-valuetext',detail+'，暂停前 '+seconds(frames.length-1-index)+' 秒');
    $('cursor').style.left=(frames.length===1?100:100*index/(frames.length-1))+'%';
    $('backFrame').disabled=index===0;
    $('forwardFrame').disabled=index===frames.length-1;
    $('runClip').disabled=frames.length<2;
    $('movie').disabled=frames.length<2;
    dirty=true;
  }
  function seekTo(i){play(false);select(i)}
  function step(by){seekTo(index+by)}
  function open(){
    frames=history.clip();
    $('replay').hidden=false;
    seek.max=frames.length-1;
    filmstrip();
    seekTo(frames.length-1);
  }
  function close(){
    play(false);setMark(false);
    restoreView(frames.at(-1).view,false);
    frames=[];$('replay').hidden=true;
  }
  function advance(now){
    if(playing){
      const i=from+Math.floor(Math.max(0,now-started)*FPS/1000);
      if(i!==index)select(i);
      if(index===frames.length-1)play(false);
    }
    const changed=dirty;dirty=false;
    return changed;
  }
  function still(){
    play(false);
    const {state:s}=current();
    const w=canvas.width,h=canvas.height;
    const width=Math.max(w,740);
    const height=Math.round(h*width/w);
    const bar=Math.round(Math.min(72,Math.max(48,width*.04)));
    const ai=s[27]?.mode==='autonomy'?s[27]:null;
    const image=surface(width,height+bar+(ai?Math.round(bar*.72):0)),ctx=image.getContext('2d');
    paint(current(),ctx,width,height,false);
    if(pin){
      const x=pin.x*width,y=pin.y*height;
      ctx.beginPath();ctx.arc(x,y,17*width/innerWidth,0,2*Math.PI);
      ctx.strokeStyle='white';ctx.lineWidth=6*width/innerWidth;ctx.stroke();
      ctx.strokeStyle='#ff6439';ctx.lineWidth=3*width/innerWidth;ctx.stroke();
    }
    ctx.fillStyle='#153e31';ctx.fillRect(0,height,width,image.height-height);
    ctx.font='600 '+Math.floor(bar*.39)+'px system-ui, sans-serif';ctx.textBaseline='middle';
    ctx.fillStyle='#dafa9d';
    ctx.fillText('小柴公园  /  '+describe(s),bar*.42,height+bar*.5,width*.35);
    ctx.textAlign='right';ctx.fillStyle='white';
    ctx.fillText('第 '+(index+1)+' 帧    '+seconds(index)+' s    ·    暂停前 '+seconds(frames.length-1-index)+' s    ·    模拟 '+s[18].toFixed(3)+' s',
      width-bar*.42,height+bar*.5,width*.58);
    if(ai){
      const pct=value=>Math.round(value*100);
      ctx.textAlign='left';ctx.fillStyle='#dafa9d';
      ctx.font='500 '+Math.floor(bar*.32)+'px system-ui, sans-serif';
      const detail='自主种子 '+ai.seed+'    兴奋度 '+pct(ai.excitement)+'    疲劳度 '+pct(ai.fatigue)+
        '    好奇心 '+pct(ai.curiosity)+'    亲密度 '+pct(ai.bond)+'    距主人 '+ai.ownerDistance.toFixed(1)+' m';
      ctx.fillText(detail,bar*.42,height+bar*1.28,width-bar*.84);
    }
    const name='shiba-'+s[5].toLowerCase()+'-'+s[18].toFixed(3)+'s-f'+(index+1)+'.png';
    const png=new Promise((resolve,reject)=>image.toBlob(blob=>blob?resolve(blob):reject(Error('PNG')),'image/png'));
    return {png,name};
  }
  function offer(blob,name,isVideo){
    objectUrl=URL.createObjectURL(blob);
    const link=$('download');
    link.href=objectUrl;link.download=name;link.hidden=false;
    link.textContent=isVideo?'保存视频 · '+name.split('.').at(-1).toUpperCase():'保存图片';
    progress.hidden=true;
    const element=isVideo?movie:photo;
    element.src=objectUrl;element.hidden=false;
    if(!box.open)box.showModal();
  }
  async function picture(copy){
    const {png,name}=still(),number=index+1;
    try{
      if(copy){
        // Supply a promise inside the click event to preserve clipboard activation in WebKit.
        await navigator.clipboard.write([new ClipboardItem({'image/png':png})]);
        hint.textContent='已复制第 '+number+' 帧，粘贴到对话框后补充修改意见';
      }else{
        const url=URL.createObjectURL(await png);
        save(url,name);setTimeout(()=>URL.revokeObjectURL(url),60000);
        hint.textContent='已生成图片，可作为附件发到对话中';
      }
    }catch{
      $('exportTitle').textContent='选中的画面';
      $('exportNote').textContent='浏览器未能直接复制。请长按或右键复制图片，或保存后发到对话中。';
      try{offer(await png,name,false)}catch{hint.textContent='图片生成失败，请重试'}
    }
  }
  async function exportMovie(){
    play(false);
    const count=frames.length;
    const frozen=$('hold');
    frozen.width=canvas.width;frozen.height=canvas.height;
    paint(current(),frozen.getContext('2d'),frozen.width,frozen.height,false);
    frozen.hidden=false;
    const scale=Math.min(1,1280/Math.max(canvas.width,canvas.height));
    const even=n=>Math.max(2,Math.floor(n*scale/2)*2);
    const output=surface(even(canvas.width),even(canvas.height));
    const ctx=output.getContext('2d',{alpha:false});
    const controller=new AbortController();
    job=controller;
    progress.hidden=false;progress.max=count;progress.value=0;
    $('exportTitle').textContent='正在生成回放';
    $('exportNote').textContent='仅在本机处理，关闭可取消';
    box.showModal();
    try{
      const draw=i=>paint(frames[i],ctx,output.width,output.height,true);
      const blob=await encodeClip(output,count,draw,n=>{
        progress.value=n;
        $('exportTitle').textContent='正在生成回放 · '+Math.floor(n/count*100)+'%';
      },controller.signal);
      if(controller.signal.aborted)return;
      $('exportTitle').textContent='回放 · '+seconds(count)+' 秒';
      $('exportNote').textContent='原始镜头 · 无声视频 · '+(blob.size/1048576).toFixed(1)+' MB';
      const ext=blob.type.startsWith('video/mp4')?'mp4':'webm';
      offer(blob,'shiba-replay-'+frames.at(-1).state[18].toFixed(3)+'s.'+ext,true);
    }catch(err){
      if(!controller.signal.aborted){
        progress.hidden=true;
        $('exportTitle').textContent='此浏览器无法生成视频';
        $('exportNote').textContent='仍可逐帧查看和存图。可在支持视频编码的桌面浏览器中重试。';
        console.warn(err);
      }
    }finally{
      if(job===controller){job=null;frozen.hidden=true;frozen.width=0;dirty=true}
    }
  }
  box.onclose=()=>{
    job?.abort();job=null;$('hold').hidden=true;$('hold').width=0;dirty=true;
    movie.pause();movie.removeAttribute('src');movie.load();
    photo.removeAttribute('src');photo.hidden=movie.hidden=$('download').hidden=true;
    $('download').removeAttribute('href');
    if(objectUrl)URL.revokeObjectURL(objectUrl);objectUrl=null;
  };
  $('closeExport').onclick=()=>box.close();
  seek.oninput=()=>seekTo(+seek.value);
  $('backFrame').onclick=()=>step(-1);
  $('forwardFrame').onclick=()=>step(1);
  $('runClip').onclick=()=>play(!playing);
  pinMode.onclick=()=>{play(false);setMark(!marking)};
  $('saveStill').onclick=()=>picture(false);
  $('copyStill').onclick=()=>picture(true);
  $('movie').onclick=exportMovie;
  window.addEventListener('resize',()=>{if(frames.length)filmstrip()});
  return {record,reset,open,close,current,step,advance,place,busy,
    get latest(){return index===frames.length-1},
    get marking(){return marking},
    get exporting(){return job!==null},
    stop:()=>play(false),clearMark:()=>setMark(false)};
}
