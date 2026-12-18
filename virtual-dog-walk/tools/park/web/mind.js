// Only the simulation decides what the dog does. Rendering (and scrubbing)
// always consumes a particular frame's telemetry, even while paused.
const $=id=>document.getElementById(id);
const marks={TREE:'树下',HEDGE:'灌木旁',PLANTER:'花坛边',BOWL:'水碗旁',BENCH:'长椅旁',HOUSE:'小屋旁'};
const actions={
  OBSERVE:'观察四周',EXPLORE:'探索空地',INVESTIGATE:'寻找气味',SNIFF:'低头嗅闻',
  RUN:'直线快跑',JUMP:'跳上木台',VISIT:'靠近主人',INVITE:'邀请玩耍',RETRIEVE:'捡球回来',REST:'休息'
};
const reasons={
  CATCH_UP:'主人走远了，追上去',ZOOMIES:'兴奋起来，折返跑',
  START:'先看看周围',OPEN_GROUND:'前方有空地',CURIOUS:'想闻闻脚边',ENERGETIC:'有空地，跑一段',
  PLATFORM:'附近有木台',FAR:'离主人太远',COMPANY:'想靠近主人',PLAYFUL:'想和主人玩',
  TOY:'发现了小球',TIRED:'跑累了，恢复中',BREAK:'停下来歇一会',NO_ROUTE:'等路面空出来',USER:'先听你的指令'
};
const drives=[
  ['excitement','兴奋度','#eb8452','M13 2c1 6-4 8-1 11 2 1 4-1 4-4 5 4 5 12-4 13C3 21 2 13 7 8c0 2 1 3 2 3-1-4 1-7 4-9Z'],
  ['fatigue','疲劳度','#728fbe','M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12ZM17 3v6m-3-3h6'],
  ['curiosity','好奇心','#318d77','M20 20l-5-5M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0ZM7 10a3 3 0 0 1 3-3'],
  ['bond','亲密度','#cf6378','M12 21C5 15 2 12 2 8a5 5 0 0 1 10-1 5 5 0 0 1 10 1c0 4-3 7-10 13Z']
];
export function newSeed(){
  return 1+crypto.getRandomValues(new Uint32Array(1))[0]%999999;
}
export function mindPanel({change,baseline}){
  const panel=$('mind'),edit=$('seedEdit'),field=$('seedNumber');
  const modes=Array.from(panel.querySelectorAll('[data-mode]'));
  const gauges=drives.map(([key,name,tone,path])=>{
    const cell=document.createElement('div');
    cell.style.setProperty('--tone',tone);
    cell.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>'+
      '<span>'+name+'</span><strong></strong><i><b></b></i>';
    cell.setAttribute('role','meter');cell.setAttribute('aria-label',name);
    cell.setAttribute('aria-valuemin','0');cell.setAttribute('aria-valuemax','100');
    $('drives').append(cell);
    const value=cell.querySelector('strong'),bar=cell.querySelector('b');
    let last;
    return data=>{
      const n=Math.round(100*data[key]);
      if(last===n)return;
      value.textContent=n;bar.style.width=n+'%';last=n;cell.setAttribute('aria-valuenow',n);
    };
  });
  const defaults=drives.map(([key])=>Math.round(100*baseline[key]));
  let initial=defaults.slice();
  const sliders=drives.map(([,name,tone])=>{
    const row=document.createElement('label');
    row.style.setProperty('--tone',tone);
    row.innerHTML='<span>'+name+'</span><input type="range" min="0" max="100" step="1" aria-label="初始'+name+'"><output></output>';
    const slider=row.querySelector('input'),num=row.querySelector('output');
    slider.oninput=()=>num.value=slider.value;
    $('initial').append(row);
    return slider;
  });
  function populate(values){
    sliders.forEach((slider,i)=>{slider.value=values[i];slider.oninput()});
  }
  $('defaults').onclick=()=>populate(defaults);
  let mode='',seed=1;
  function close(){
    if(edit.contains(document.activeElement))document.activeElement.blur();
    edit.hidden=true;
    $('editSeed').setAttribute('aria-expanded','false');
  }
  function fold(collapsed){
    close();
    panel.classList.toggle('mini',collapsed);
    $('foldMind').setAttribute('aria-expanded',String(!collapsed));
    $('foldMind').setAttribute('aria-label',collapsed?'展开小柴状态':'收起小柴状态');
  }
  $('foldMind').onclick=()=>fold(!panel.classList.contains('mini'));
  $('editSeed').onclick=()=>{
    if(!edit.hidden){close();return}
    fold(false);
    edit.hidden=false;field.value=String(seed);
    $('editSeed').setAttribute('aria-expanded','true');
    populate(initial);field.focus();field.select();
  };
  edit.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();close()}};
  function run(n){
    initial=sliders.map(slider=>slider.valueAsNumber);
    close();change('restart',n);
  }
  edit.onsubmit=e=>{e.preventDefault();if(edit.reportValidity())run(field.valueAsNumber)};
  $('rollSeed').onclick=()=>{let n=newSeed();if(n===seed)n=seed%999999+1;run(n)};
  document.addEventListener('pointerdown',e=>{if(!panel.contains(e.target))close()});
  for(const button of modes)button.onclick=()=>{
    close();
    const next=button.dataset.mode;
    if(next===mode)return;
    change(next,seed);
  };
  return {close,get initial(){return Float64Array.from(initial,n=>n/100)},render(data,paused,task){
    if(paused)close();
    mode=data.mode;seed=data.seed;
    for(const b of modes){
      b.disabled=paused;
      b.setAttribute('aria-pressed',String(b.dataset.mode===mode));
    }
    $('editSeed').disabled=paused;
    $('seedValue').textContent=String(seed);
    for(const paint of gauges)paint(data);
    const subject=marks[data.landmark];
    let why=reasons[data.reason];
    if(subject)why=data.intent==='SNIFF'?subject+'闻一闻':'走向'+subject;
    if(data.intent==='RETRIEVE'&&task==='RETURN')why='把球带给主人';
    if(data.intent==='RETRIEVE'&&task==='RELEASE')why='把球放在身边';
    $('mindWhy').textContent=mode==='demo'?'固定路线演示':mode==='manual'?'听从你的指令':why;
    $('ownerRange').textContent='距主人 '+data.ownerDistance.toFixed(1)+' m';
    return mode==='autonomy' ? actions[data.intent] : null;
  }};
}
