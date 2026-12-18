'use strict';
const refFor = key => key.endsWith('-pano-study') ? (asset(key.slice(0,-6)).study||{}) : book.samples?.[key] || asset(key);
const marksFor = (key,image) => book.annotations?.[key]?.[image]?.marks || [];
const shapes={ellipse:'画圈',rect:'框选',point:'点选',whole:'整图'};
function labelFor(key){
  if(key.endsWith('-pano-study'))return labelFor(key.slice(0,-6))+' · 写实样图';
  if(book.samples?.[key]) return (artNames[book.samples[key].kind]||'风格样图')+' · '+book.samples[key].title;
  const p=book.pages.find(p=>keys(p).includes(key));
  return p ? `第 ${pad(book.pages.indexOf(p)+1)} 页 · ${title(p)} · ${key.endsWith('-mini')?'微缩':'全景'}`:key;
}
function markButton(key,image){
  const n=marksFor(key,image).length;
  return btn('mark:'+key,'圈注图片'+(n?' · '+n+' 条':''),'mark-link');
}
function detailText(key,image,items){
  const lines=[`《${book.title}》${labelFor(key)}（${key}）`,
    `diorama-book/stories/${base.split('/')[2]}/${image}`];
  for(const m of items){
    const pos=m.shape==='whole'?'': ' [左、上、宽、高] '+m.bounds.map(v=>+(v*100).toFixed(3)+'%').join(' / ');
    lines.push(`#${m.id} ${shapes[m.shape]}${pos}　${m.text}`);
  }
  return lines.join('\n');
}
function annotationExport(){
  const out=[];
  if(book.artChoice)out.push('## 选定样图',detailText(book.artChoice.key,book.artChoice.image,[]));
  for(const [k,versions] of Object.entries(book.annotations||{})){
    for(const [image,v] of Object.entries(versions)){
      if(v.marks.length)out.push('### 图片批注'+(refFor(k).image===image?'':'（历史版本）'),detailText(k,image,v.marks));
    }
  }
  return out;
}
let artMode='both';
function comparisonSet(samples){
  const set=samples.find(([,s])=>s.series)?.[1].series;
  if(!set)return [];
  const groups=new Map();
  for(const item of samples){
    const a=item[1];
    if(a.series!==set || !['wide','close'].includes(a.angle))continue;
    if(!groups.has(a.variant))groups.set(a.variant,{});
    groups.get(a.variant)[a.angle]=item;
  }
  return [...groups.values()].filter(group=>group.wide&&group.close);
}
function renderComparison(groups){
  $('#app').classList.add('comparison');
  $('#review').innerHTML='';
  const choice=book.artChoice;
  function slot([key,a]){
    const count=marksFor(key,a.image).length;
    const chosen=choice?.key===key;
    return `<div class="angle-card ${chosen?'chosen':''}">
      <button class="comparison-image" data-action="mark:${key}" aria-label="放大并圈注 ${esc(a.title)}">
        <img src="${base}${esc(a.image)}" alt="${esc(a.title)}" width="1536" height="1024">
      </button>
      <div class="between"><small>${a.angle==='wide'?'整体俯视':'近景斜视'}</small>
      <div class="row">${btn('mark:'+key,count?'圈注 · '+count:'放大圈注','flat')}${btn('choose:'+key,chosen?'✓ 已选基准':'选作基准',chosen?'primary':'')}</div></div>
    </div>`;
  }
  $('#sheet').innerHTML=`<div class="between compare-head">
    <div><div class="kicker">${esc(book.title)}　/　美术探索</div><h1>同景风格对比</h1></div>
    <div class="row"><div class="switcher">${[['both','双视角'],['wide','整体俯视'],['close','近景斜视']].map(([id,label])=>btn('artmode:'+id,label,id===artMode?'primary':'flat')).join('')}</div>
    ${btn('artmode:manage','全部样图与上传')+btn('artsection:cast','角色设定')}${stage>=3?btn('tab:3','进入概念图 →','primary'):''}</div>
  </div>
  <div class="comparison-cols">${groups.map(group=>{
    const a=group.wide[1];
    return `<section><div class="row"><span class="variant">${esc(a.variant)}</span><h2>${esc(a.styleName)}</h2></div>
      <p class="body">${esc(a.caption)}</p>
      ${artMode==='close'?'':slot(group.wide)}${artMode==='wide'?'':slot(group.close)}
    </section>`;
  }).join('')}</div>
  <p class="hint compare-foot">点击图片可放大、圈注。样图用于比较材质和构图，视角之间的细节可能不同。确认基准前可在美术说明中组合多张图的优点。</p>`;
}
let artSection='style';
const artNames={style:'风格基准',cast:'角色设定',setting:'场景设定'};
function artRefs(kind){
  return Object.entries(book.samples||{}).filter(([,s])=>
    (['cast','setting'].includes(s.kind)?s.kind:'style')===kind);
}
function artRail(){
  return '<div class="rail-label">全书共用</div>'+Object.entries(artNames).map(([kind,name])=>{
    const refs=artRefs(kind);
    const state=kind==='style'?(book.artChoice?'已选择':'待选择'):
      (refs.length?refs.filter(([,r])=>r.approved).length+' / '+refs.length+' 已确认':'待添加');
    return btn('artsection:'+kind,`<span><b>${name}</b><small>${state}</small></span>`,'page '+(artSection===kind?'selected':''));
  }).join('');
}
function markable(key,name){
  return `<button class="comparison-image" data-action="mark:${esc(key)}" aria-label="圈注 ${esc(name)}">
    <img src="${base}${esc(refFor(key).image)}" alt="${esc(name)}" width="1536" height="1024"></button>`;
}
function shotComparison(){
  const guide=book.continuity;
  if(!guide?.shots)return '';
  const shots=book.pages.flatMap((p,i)=>{
    const key=p.id+'-mini', cue=guide.shots[p.id];
    if(!cue || !asset(key).image)return [];
    return [{key,name:pad(i+1)+' '+title(p),cue}];
  });
  if(shots.length<2)return '';
  return `<details class="art continuity shot-compare"><summary>同景对照　${shots.map(s=>esc(s.name)).join(' · ')}</summary>
    <p class="body">${esc(guide.blocking)}</p>
    <div class="row tools">${shots.map((s,i)=>`<button type="button" data-shot="${i}" aria-pressed="${i===0}">${esc(s.name)}</button>`).join('')}</div>
    ${shots.map((s,i)=>`<div data-still="${i}" ${i?'hidden':''}>${markable(s.key,s.name)}<p class="body">${esc(s.cue)}</p></div>`).join('')}
    </details>`;
}
function renderReferences(samples){
  const name=artNames[artSection], guide=book.continuity;
  const cast=artSection==='cast';
  $('#sheet').innerHTML=`<section class="art"><div class="kicker">全书美术　/　${esc(book.edition)}</div>
    <h1>${name}</h1><p class="body">${cast?'确认人物的面容、服饰和年龄变化。同一人物跨页沿用同一套造型。':'确认地形、建筑、光线与固定道具。参考图中人物的动作在「概念图」里逐页审阅。'}</p>
    <label class="block">加入${name}图<input type="file" id="samples" accept=".png,.jpg,.jpeg,.webp" multiple></label></section>`+
    samples.map(([key,r])=>`<section class="continuity"><div class="between"><h2>${esc(r.title)}</h2>
      <span class="tag">${r.approved?'已确认':'待审阅'}</span></div>
      ${markable(key,r.title)}
      ${key===guide?.cast?`<div class="cast-legend">${guide.figures.map(f=>`<div><b>${esc(f.name)}</b><p class="body">${esc(f.detail)}</p></div>`).join('')}</div>`:''}
      <p class="body">${esc(r.caption)}</p>
      <div class="between">${markButton(key,r.image)}${btn('reference:'+key,r.approved?'撤销确认':'确认此设定',r.approved?'':'primary')}</div>
    </section>`).join('');
  $('#review').innerHTML=`<section><h2>全书设定审阅</h2>
    <p>设定图单独保存。圈注、确认和撤销只影响这份设定。逐页换图也不会替换这里的参考图。</p>
    ${cast?btn('artsection:setting','查看场景设定 →','primary full'):btn('tab:3','查看逐页概念图 →','primary full',stage<3)}
    </section>`;
}
function renderArt(){
  const samples=artRefs(artSection);
  if(artSection!=='style'){
    renderReferences(samples);
    bindSampleUpload();
    return;
  }
  const groups=comparisonSet(samples);
  if(groups.length>=2&&artMode!=='manage')return renderComparison(groups);
  const picked=book.artChoice;
  $('#sheet').innerHTML=`<section class="art">
    ${groups.length>=2?btn('artmode:both','← 同景风格对比','flat'):''}
    <div class="kicker">全书美术　/　${samples.length} 张样图</div><h1>比较画面风格</h1>
    <p class="body">用同一场景比较材质、构图和光影。可一次加入多张参考图，也可把修改稿作为新样图加入。</p>
    <label class="block">加入样图 <small>PNG、JPEG、WebP · 使用文件名区分图片</small>
    <input type="file" id="samples" accept=".png,.jpg,.jpeg,.webp" multiple></label>
    </section>
    <div class="art-grid">${samples.map(([key,a],i)=>`<section class="sample ${picked?.key===key?'chosen':''}">
      <div class="between"><h3>${pad(i+1)}　${esc(a.title)}</h3>${picked?.key===key?'<span class="tag">已选</span>':''}</div>
      <button data-action="mark:${key}" class="sample-photo"><img src="${base}${esc(a.image)}" alt="${esc(a.title)}"></button>
      <div class="row">${markButton(key,a.image)}${btn('choose:'+key,picked?.key===key?'调整方向':'选作基准','flat')}</div></section>`).join('')}</div>`;
  $('#review').innerHTML=`<section><h2>${picked?'已确认美术方向':'本书美术提案'}</h2>
    ${picked?`<p>基准图 · ${esc(refFor(picked.key).title)}</p>`:''}
    <p>${esc(book.style)||'在样图下选择「选作基准」，写下本书的美术方向。'}</p>
    ${!book.approved?btn('tab:1','返回分页审阅','full'):btn('artsection:cast','查看角色设定 →','primary full',!picked)}
    <small class="hint">分页与美术方向都确认后开放正式概念图。</small></section>
    <section><h2>一起看图</h2><p>点击样图可圈选局部，或选「整图」。保存批注后，回到对话告诉我读取哪张图。工作台不会自动发消息。</p></section>`;
  bindSampleUpload();
}
function bindShots(){
  const panel=$('.shot-compare');
  if(panel)panel.onclick=e=>{
    const selected=e.target.closest('[data-shot]');
    if(!selected)return;
    for(const button of panel.querySelectorAll('[data-shot]'))button.setAttribute('aria-pressed',String(button===selected));
    for(const still of panel.querySelectorAll('[data-still]'))still.hidden=still.dataset.still!==selected.dataset.shot;
  };
}
function bindSampleUpload(){
  $('#samples').onchange=e=>{
    const files=[...e.target.files];
    if(!files.length)return;
    work(async()=>{
      try{
        for(const [i,file] of files.entries()){
          const key='ref-'+Array.from(crypto.getRandomValues(new Uint32Array(3)),n=>n.toString(36)).join('');
          setStatus(`正在加入 ${i+1} / ${files.length}`);
          accept(await request('upload/'+key+'/image'+(artSection==='style'?'':'/'+artSection),file,file.name.replace(/\.[^.]+$/,'')));
        }
      }finally{render()}
    });
  };
}
function chooseArt(key){
  const sample=refFor(key);
  popup(`<h2>确认美术方向</h2><p>基准图 · ${esc(sample.title)}</p>
    <label class="block">本书美术说明<textarea id="artBrief" rows="5" maxlength="4000">${esc(book.artChoice?.key===key?book.style:sample.brief||book.style)}</textarea></label>
    <p class="body">可以结合多张样图的批注意见。更换基准或修改方向会让现有概念图重新待审，并解除模型关联。</p>
    <div class="actions">${btn('close','取消')}${btn('adopt:'+key,'确认美术方向','primary')}</div>`);
}
async function adoptArt(key){
  await post('direction',{key,image:refFor(key).image,brief:$('#artBrief').value});
  modal.close();render();
}
function openMarks(key){
  const current=refFor(key).image;
  const versions=[current,...Object.keys(book.annotations?.[key]||{}).filter(i=>i!==current&&marksFor(key,i).length)];
  let image=current, selection=null, editing=null, drag=null, mode='ellipse';
  const tool=(id,label,cls='')=>`<button data-tool="${id}" class="${cls}">${label}</button>`;
  modal.classList.add('mark-dialog');
  popup(`<div class="between"><h2>${esc(labelFor(key))}</h2>${tool('exit','完成')}</div>
    <div class="mark-layout"><div>
      <div class="row tools">${Object.entries(shapes).map(([k,v])=>tool(k,v)).join('')}
      <a id="original" target="_blank" rel="noopener">原图 ↗</a></div>
      <div class="mat"><div id="surface"><img draggable="false" alt="待批注原图" id="picture"><div id="overlay"></div></div></div>
      <p id="guide" class="body"></p>
    </div><div class="mark-side">
      ${versions.length>1?`<select id="version" aria-label="图片版本" class="full">${versions.map((i,n)=>`<option value="${n}">${n?'历史图':'当前图'} · ${i.slice(6,14)}</option>`).join('')}</select>`:''}
      <div id="entry"><label class="block"><span id="markTitle"></span>
        <textarea rows="3" id="comment" maxlength="4000" placeholder="例如：保留山的轮廓，把这里的雾淡一些。"></textarea></label>
        <div class="actions">${tool('reset','清空','flat')}${tool('save','保存批注','primary')}</div>
      </div>
      <div class="between details"><h3 id="count"></h3>${tool('copy','复制给助手')}</div>
      <small id="message" role="status"></small><div id="markList"></div>
      <textarea readonly id="manualCopy" hidden aria-label="手动复制内容"></textarea>
    </div></div>`);
  const surface=$('#surface'),comment=$('#comment'),picture=$('#picture'),message=$('#message');
  const items=()=>marksFor(key,image);
  const isOld=()=>image!==current;
  const warn=()=>!comment.hasAttribute('data-unsaved')||confirm('放弃未保存的批注？');
  const error=s=>modal.querySelector('[data-error]').textContent=s;
  const unsaved=()=>comment.toggleAttribute('data-unsaved', Boolean(comment.value.trim()||selection&&mode!=='whole'));
  function draw(){
    const tag=(m,label,focus)=>{
      if(m.shape==='whole')return '';
      const [x,y,w,h]=m.bounds.map(n=>n*100);
      return `<span class="region ${m.shape} ${focus?'focus':''}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%"></span>
        <span class="pin ${focus?'focus':''}" style="left:clamp(12px,${x}%,100% - 12px);top:clamp(12px,${y}%,100% - 12px)">${label}</span>`;
    };
    $('#overlay').innerHTML=items().filter(m=>m.id!==editing).map(m=>tag(m,m.id,false)).join('')+
      (selection?tag(selection,editing||'+',true):'');
    $('#markTitle').textContent=(editing?'编辑 #'+editing+' · ':'新增批注 · ')+shapes[mode];
    $('#guide').textContent=isOld()?'历史版本只读。':({ellipse:'在图上拖动，圈出要讨论的部分。',rect:'在图上拖动，框选要讨论的部分。',point:'单击图片上的具体位置。',whole:'批注将关联整张图片。'})[mode];
    for(const b of modal.querySelectorAll('.tools button')){
      b.disabled=isOld();
      b.setAttribute('aria-pressed',String(b.dataset.tool===mode));
    }
  }
  function list(){
    $('#count').textContent=items().length+' 条批注';
    $('#markList').innerHTML=items().map(m=>`<article><b>#${m.id} · ${shapes[m.shape]}</b>
      <p>${esc(m.text)}</p><div class="row">${tool('copy:'+m.id,'复制','flat')}
      ${isOld()?'':tool('edit:'+m.id,'编辑','flat')+tool('delete:'+m.id,'删除','flat danger')}</div></article>`).join('');
    $('#manualCopy').hidden=true;
  }
  function reset(){
    editing=null;drag=null;comment.value='';selection=null;mode='ellipse';
    error('');message.textContent='';unsaved();list();draw();
  }
  function showVersion(){
    $('#entry').hidden=isOld();
    picture.src=base+image;
    $('#original').href=picture.src;
    reset();
  }
  if($('#version')) $('#version').onchange=e=>{
    if(!warn()){e.target.selectedIndex=versions.indexOf(image);return}
    image=versions[e.target.selectedIndex];showVersion();
  };
  function position(e){
    const rect=picture.getBoundingClientRect();
    const clip=n=>Math.max(0,Math.min(n,1));
    return [clip((e.clientX-rect.left)/rect.width),clip((e.clientY-rect.top)/rect.height)];
  }
  function trace(e){
    const [x,y]=position(e),[a,b]=drag.origin;
    selection={shape:mode,bounds:mode==='point'?[x,y,0,0]:[Math.min(x,a),Math.min(y,b),Math.abs(x-a),Math.abs(y-b)]};
    unsaved();draw();
  }
  surface.onpointerdown=e=>{
    if(busy||isOld()||mode==='whole'||e.button!==0||drag||!picture.naturalWidth)return;
    e.preventDefault();error('');
    drag={origin:position(e),id:e.pointerId,last:selection};
    surface.setPointerCapture(e.pointerId);trace(e);
  };
  surface.onpointermove=e=>{if(drag?.id===e.pointerId)trace(e)};
  surface.onpointerup=e=>{
    if(drag?.id!==e.pointerId)return;
    trace(e);
    const [, ,w,h]=selection.bounds;
    if(mode!=='point'&&(w*picture.width<4||h*picture.height<4)){
      selection=drag.last;error('请拖动圈选，或使用「点选」。');
    }else comment.focus({preventScroll:true});
    drag=null;unsaved();draw();
  };
  surface.onpointercancel=surface.onlostpointercapture=()=>{
    if(drag){selection=drag.last;drag=null;unsaved();draw()}
  };
  comment.oninput=unsaved;
  modal.oncancel=e=>{if(busy||!warn())e.preventDefault()};
  modal.onclose=()=>{
    modal.classList.remove('mark-dialog');modal.onclick=modal.oncancel=modal.onclose=null;
    modal.innerHTML='';
  };
  modal.onclick=async e=>{
    const action=e.target.closest('[data-tool]')?.dataset.tool;
    if(!action||busy)return;
    const [cmd,arg]=action.split(':'),m=items().find(it=>it.id===Number(arg));
    error('');message.textContent='';
    if(cmd==='exit'){if(warn())modal.close();return}
    if(cmd==='copy'){
      const text=detailText(key,image,m?[m]:items());
      try{await navigator.clipboard.writeText(text);message.textContent='已复制，可粘贴到对话中。'}
      catch{const t=$('#manualCopy');t.hidden=false;t.value=text;t.select();message.textContent='请手动复制下方文字。'}
      return;
    }
    if(isOld())return;
    if(cmd==='reset'){reset();return}
    if(Object.hasOwn(shapes,cmd)){
      if(cmd!==mode){
        mode=cmd;selection=mode==='whole'?{shape:mode,bounds:[0,0,1,1]}:null;
        unsaved();draw();
      }
      return;
    }
    if(cmd==='edit'&&warn()){
      editing=m.id;mode=m.shape;selection={shape:mode,bounds:m.bounds};comment.value=m.text;
      draw();comment.removeAttribute('data-unsaved');comment.focus();return;
    }
    if(cmd!=='save'&&cmd!=='delete')return;
    if(cmd==='save'&&!selection)return error('先在图片上标记位置，或选择「整图」。');
    if(cmd==='save'&&!comment.value.trim())return error('请写下批注。');
    if(cmd==='delete'&&(!warn()||!confirm('删除批注 #'+m.id+'？')))return;
    const data=cmd==='delete'?{id:m.id,remove:true}:{id:editing,...selection,text:comment.value};
    await work(async()=>{
      comment.readOnly=true;
      try{
        await post('mark',{key,image,...data});
        reset();render();
        message.textContent=cmd==='delete'?'已删除。':'已保存到本书。可继续圈选，或复制给助手。';
      }finally{comment.readOnly=false}
    });
  };
  picture.onerror=()=>error('无法显示原图，请检查图片文件。');
  showVersion();
}
