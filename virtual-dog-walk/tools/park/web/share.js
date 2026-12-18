// The share page has a mode switch, with no seed editor or telemetry panel.
export function shareControls(change) {
  const buttons=Array.from(document.querySelectorAll('[data-mode]'));
  const pad=document.getElementById('pad'),stick=pad.firstElementChild;
  let mode,forward=0,right=0;
  for(const button of buttons)button.onclick=()=>{
    if(mode!==button.dataset.mode)change(button.dataset.mode,7319);
  };
  document.getElementById('reset').onclick=()=>change(mode==='demo'?'demo':'restart',7319);
  function move(e){
    if(!pad.hasPointerCapture(e.pointerId))return;
    const rect=pad.getBoundingClientRect(),radius=rect.width*.32;
    const x=e.clientX-rect.left-rect.width/2,y=e.clientY-rect.top-rect.height/2;
    const length=Math.max(radius,Math.hypot(x,y));
    right=x/length;forward=-y/length;
    stick.style.transform='translate('+right*radius+'px,'+(-forward*radius)+'px)';
  }
  function release(){forward=right=0;stick.style.transform=''}
  pad.onpointerdown=e=>{pad.setPointerCapture(e.pointerId);move(e)};
  pad.onpointermove=move;
  pad.onlostpointercapture=release;
  window.addEventListener('blur',release);
  document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',release));
  return {
    initial:null,
    get forward(){return forward},get right(){return right},
    walkHint:matchMedia('(pointer: coarse)').matches?'拨动左侧摇杆走动 · 拖动环视':'WASD 走动 · 拖动环视',
    render(data){
      if(data.mode!==mode){
        mode=data.mode;
        for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.mode===mode));
      }
      if(data.intent==='INVESTIGATE')return '寻找气味';
      if(data.intent==='EXPLORE')return '四处逛逛';
    }
  };
}
