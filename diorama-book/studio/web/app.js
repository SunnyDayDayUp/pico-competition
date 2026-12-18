'use strict';
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pad = n => String(n).padStart(2,'0');
const steps = ['分页','全书美术','概念图','3D 景观','串联'];
const btn = (action,label,cls='',disabled=false) => `<button class="${cls}" data-action="${action}" ${disabled?'disabled':''}>${label}</button>`;
const modal = $('#modal');
let book, revision, base, books, stage, tab, at=0, dirty=false, busy=false, pending=Promise.resolve(), saveTimer, toastTimer, conflict=false;
const notes=new Map();
const page = () => book.pages[at];
const keys = p => [p.id+'-mini', ...(p.panorama.trim() ? [p.id+'-pano'] : [])];
const slots = () => book.pages.flatMap(keys);
let overview=false;
const sceneCleanups=[];
function reviewKeys(p){
  const order=keys(p);
  return book.conceptGuide?.[p.id]?.panoramaFirst ? order.reverse() : order;
}
const duration = () => book.pages.reduce((n,p)=>n+(Number(p.seconds)||0),0);
const panos = () => slots().length-book.pages.length;
const asset = key => book.assets[key] || {};
const summary = () => `${book.pages.length} 页　${panos()} 全景　${Math.floor(duration()/60)}′${pad(duration()%60)}″`;
const title = p => p.title.trim() || '未命名场景';
const setStatus = s => $('#status').textContent=s;
function toast(s){
  clearTimeout(toastTimer);
  $('#toast').textContent=s;
  $('#toast').hidden=false;
  toastTimer=setTimeout(()=>$('#toast').hidden=true,4200);
}
function fit(el){
  el.style.height='auto';
  el.style.height=el.scrollHeight+3+'px';
}
function accept(data){
  book=data.book;
  looks=data.settings||{};
  lookVersion=data.visualVersion;
  const entry=books?.find(b=>base==='/api/'+b.id+'/');
  if(entry)Object.assign(entry,{title:book.title,edition:book.edition,pages:book.pages.length});
  book.checked ??= [];
  revision=data.revision;
  stage=data.stage;
  dirty=false;
  setStatus('已保存');
}
async function request(action, data, label='', expected=revision){
  const r=await fetch(base+action, data===undefined?{}:{
    method:'POST',headers:{'X-Revision':expected,'X-Label':encodeURIComponent(label)},body:data instanceof File?data:JSON.stringify(data)
  });
  const res=await r.json();
  if(r.status===409){if(action!=='visual-library')conflict=true;const err=new Error(res.error);err.conflict=true;throw err}
  if(!r.ok) throw Error(res.error || '保存失败，请检查服务');
  return res;
}
function queueSave(){
  clearTimeout(saveTimer);
  pending=pending.catch(()=>{}).then(async()=>{
    if(conflict) throw Error('版本冲突，请复制未保存的文字后刷新页面。');
    for(const [key,note] of notes){
      await post('note',{key,note});
      if(notes.get(key)===note)notes.delete(key);
    }
    if(!dirty) return;
    setStatus('保存中…');
    const snapshot=JSON.stringify(book);
    const r=await request('draft',book);
    revision=r.revision;
    if(snapshot===JSON.stringify(book)) accept(r);
    else {book.assets=r.book.assets; book.artChoice=r.book.artChoice;}
  });
  return pending;
}
function changed(){
  dirty=true;
  setStatus('待保存');
  clearTimeout(saveTimer);
  saveTimer=setTimeout(()=>queueSave().catch(fail),550);
}
function fail(e){
  setStatus('未保存');
  toast(e.message);
  if(modal.open&&modal.querySelector('[data-error]'))modal.querySelector('[data-error]').textContent=e.message;
}
async function work(fn){
  if(busy) return;
  busy=true;
  $('#app').inert=true;
  try{
    await queueSave();
    await fn();
  }catch(e){fail(e)}
  finally{busy=false;$('#app').inert=false}
}
async function post(action,data){
  const result=await request(action,data);
  accept(result);
}
function field(k,label,hint='',cls=''){
  return `<label class="block">${label}<small>${hint}</small><textarea data-field="${k}" class="${cls}" rows="2" ${book.approved?'readonly':''}>${esc(page()[k])}</textarea></label>`;
}
function renderRail(){
  $('#rail').innerHTML=`${books.length>1?`<select aria-label="切换书目" id="books" class="full">${books.map(b=>`<option value="${b.id}" ${base==='/api/'+b.id+'/'?'selected':''}>${esc([b.title,b.edition].filter(Boolean).join(' · '))}</option>`).join('')}</select>`:''}
    <div class="book">
      <div class="between"><small>${esc(book.edition)}</small>${btn('meta',book.approved?'详情':'编辑','flat')}</div>
      <h2>${esc(book.title)}</h2><div class="facts">${summary()}</div>
    </div>
    ${tab===1&&book.pages.length>3?btn('storyboard','全书分镜','full outline-open'):''}
    ${tab===4&&pieces().length?btn('collection','三维资产库　'+pieces().length,'full outline-open '+(library.active?'primary':'')):''}
    ${tab===4&&book.pages.some(p=>asset(p.id+'-mini').prototypePreview)?btn('previews','微缩样板总览','full outline-open'):''}
    ${tab===2?artRail():`<div class="between rail-label">场景目录<small>${pad(at+1)} / ${pad(book.pages.length)}</small></div>
    <div class="page-list">${book.pages.map((p,i)=>{
      const pendingStudy=tab===4&&keys(p).some(k=>asset(k).study&&!asset(k).study.approved);
      const current=asset(p.id+'-mini');
      const sample=current.prototypeHistory?.[current.prototypeVersion];
      const ok=tab<=2?book.checked.includes(p.id):keys(p).every(k=>tab===3?asset(k).approved:asset(k).model);
      return btn('goto:'+i,`<span class="index">${pad(i+1)}</span><span><b>${esc(title(p))}${tab===4&&current.prototypeVersion==='0.8'?' · V0.8':''} ${ok?'✓':''}</b><small>${p.panorama.trim()?'微缩 + 全景':'微缩'} · ${p.seconds} 秒${pendingStudy?' · 写实样图待审':tab===4&&keys(p).some(k=>asset(k).prototype&&!asset(k).model)?(sample?.approved?' · 样板已确认':' · 样板待审'):p.note.trim()?' · 有批注':''}</small></span>`,'page '+(i===at&&!library.active?'selected':''));
    }).join('')}</div>`}
    ${tab===1&&!book.approved?btn('add','＋ 添加一页','add full'):''}
    ${btn('tasks','制作待办 <b>'+taskCount()+'</b>','task-open full')}
    <div class="foot">${btn('export','↓ 导出审阅稿 .md','flat full')}</div>`;
  const rail=$('#rail'),active=rail.querySelector('.page.selected');
  if(active&&tab===1&&book.pages.length>4){
    const box=rail.getBoundingClientRect(),row=active.getBoundingClientRect();
    if(row.bottom>box.bottom)rail.scrollTop+=row.bottom-box.bottom+6;
    else if(row.top<box.top)rail.scrollTop+=row.top-box.top-6;
  }
}
function renderSheet(){
  const p=page();
  $('#sheet').innerHTML=`<section class="sheet">
    <div class="between"><span class="kicker">第 ${pad(at+1)} 页　/　${p.panorama.trim()?'微缩 + 全景':'微缩景观'}</span>
    <div class="row">${btn('prev','← 上一页','flat',at===0)}${btn('next','下一页 →','flat',at===book.pages.length-1)}</div></div>
    <input class="title" aria-label="页标题" data-field="title" placeholder="页标题" value="${esc(p.title)}" ${book.approved?'readonly':''}>
    <div class="between">
    <label class="row">预计时长 <input data-field="seconds" type="number" min="1" max="900" value="${p.seconds}" ${book.approved?'readonly':''}> 秒</label>
    <label class="row"><input id="pano" type="checkbox" ${p.panorama.trim()?'checked':''} ${book.approved?'disabled':''}>本页含全景</label>
    </div>
    ${field('text','书页正文','读者在书上看到的文字','quote')}
    ${field('voice','旁白与对白','可留空')}
    ${field('scene','微缩画面','构图、景物与动作')}
    ${p.panorama.trim()?field('panorama','全景画面','视点、尺度与方向'):''}
    ${field('sound','声音与转场','环境声、停顿与翻页')}
    ${!book.approved?`<div class="between details"><div class="row">${btn('up','↑ 前移','flat',at===0)}${btn('down','↓ 后移','flat',at===book.pages.length-1)}</div>${btn('remove','删除本页','danger flat',book.pages.length===1)}</div>`:''}
    </section>`;
}
function renderReview(){
  const done=tab===1?book.checked.length:slots().filter(k=>tab===3?asset(k).approved:asset(k).model).length;
  const total=tab===1?book.pages.length:slots().length;
  const checked=book.checked.includes(page().id);
  $('#review').innerHTML=`<section>
    <div class="between"><h2>${['','分页审阅','全书美术','概念图审阅','景观制作','内容打包'][tab]}</h2><span class="tag">${done} / ${total}</span></div>
    <div class="meter">${Array.from({length:total},(_,i)=>`<i class="${i<done?'done':''}"></i>`).join('')}</div>
    ${tab===1?`<p>${book.approved?'分页已确认。重新编辑后，改动过的页面需要重新审图。':'先逐页修改或留批注。确认分页和美术方向后再制作概念图。'}</p>
      ${field('note','本页批注','留给协作者')}
      <div class="stack">${book.approved?btn('reopen','重新编辑分页'):btn('check',checked?'✓ 已审阅本页 · 撤销':(done===total-1?'标记本页已审':'标记已审，下一页'),'',false)+btn('approve','确认全部分页 →','primary',done!==total)}</div>
      ${!book.approved?'<small class="hint">草稿自动保存。批注写入项目文件，回到对话后可让我读取。</small>':''}`:
      `<p>${tab===3?'每页一张微缩图，含全景的页面另审一张视点图。换图会撤销该图的确认及模型关联。':tab===4?'进度只统计正式 GLB。环境样板可单独审阅和批注，不计入交付。':'资源包包含 story.json 与 GLB。旁白及声音为制作脚本，仍需录音和播放器接入。'}</p>
      ${tab<5?btn('tab:'+(tab+1),'进入'+steps[tab]+' →','primary full',stage<=tab):`<a class="button primary" href="${base}story.zip" download="story.zip">导出 story.zip</a>`}`}
    </section>
    <section><div class="between"><h2>本书美术方向</h2>${btn('tab:2','全书美术','flat')}</div>
    <p>${esc(book.style)}</p><small>${esc(book.source)}</small></section>`;
}
function renderConcepts(){
  $('#app').classList.add('comparison');
  $('#review').innerHTML='';
  const count=slots().filter(k=>asset(k).approved).length;
  const frames=book.pages.flatMap((p,i)=>reviewKeys(p).map(k=>{
    const a=asset(k), pano=k.endsWith('-pano'), guide=book.conceptGuide?.[p.id];
    const label=guide?.[pano?'pano':'mini'] || (pano?'全景视点':'微缩景观');
    const scene=pad(i+1)+'　'+title(p)+' · '+label;
    const marks=marksFor(k,a.image).length;
    return `<section class="frame">
      <div class="between"><h2>${esc(scene)}</h2><span class="tag">${a.approved?'已确认':a.image?'待审阅':'待作图'}</span></div>
      ${a.image?`<button class="comparison-image" data-action="mark:${k}" aria-label="圈注 ${esc(scene)}"><img alt="${esc(scene)}" src="${base}${esc(a.image)}"></button>`:a.image?'':'<div class="empty">等待加入概念图</div>'}
      ${!pano&&guide?.exploration?`<p class="body">${esc(guide.exploration)}</p>`:''}
      <div class="between">
      ${btn('inspect:'+k,'查看分镜与意见','flat')}
      ${a.image?btn('mark:'+k,marks?'圈注 · '+marks:'放大圈注','flat')+btn('review:'+k,a.approved?'撤销确认':'确认此图',a.approved?'':'primary'):''}
      </div></section>`;
  }));
  $('#sheet').innerHTML=`<div class="between compare-head"><div><div class="kicker">${esc(book.title)}　/　${esc(book.edition)}</div>
    <h1>概念图总览</h1></div><div class="row"><small>已确认 ${count} / ${frames.length}</small>
    ${btn('details','逐页审阅')}${stage>=4?btn('tab:4','进入 3D 景观','primary'):''}</div></div>
    ${shotComparison()}<div class="frames">${frames.join('')}</div>`;
  bindShots();
}
// Independent asset review. Page links resolve stable ids, never positions in the list.
const library={active:false,key:'',category:'',status:'',query:'',page:'',older:null,offset:0};
const pieces=()=>Object.entries(book.collection||{});
const usesPage=(item,id)=>Object.hasOwn(item.uses,id);
const isStale=item=>Object.entries(item.origins).some(([id,model])=>asset(id+'-mini').prototype!==model);
const pieceNotes=(key,item)=>book.modelNotes?.['collection:'+key]?.[item.model]||[];
function pageLabel(id){
  const i=book.pages.findIndex(p=>p.id===id);
  return i<0?'旧场景':pad(i+1)+' '+title(book.pages[i]);
}
function matchesPiece(key,item){
  const q=library.query.trim().toLowerCase();
  const uses=Object.keys(item.uses);
  return (!library.category||item.category===library.category)&&(!library.page||uses.includes(library.page))
    &&(!library.status||({review:!item.approved||isStale(item),done:item.approved&&!isStale(item),
        notes:pieceNotes(key,item).length,stale:isStale(item)})[library.status])
    &&(!q||[item.title,item.category,item.detail,...uses.map(pageLabel)].join(' ').toLowerCase().includes(q));
}
function paintCards(){
  const list=pieces().filter(([key,item])=>matchesPiece(key,item));
  $('#piece-count').textContent=list.length+' / '+pieces().length+' 件';
  $('#piece-list').innerHTML=list.map(([key,item])=>{
    const count=pieceNotes(key,item).length,stale=isStale(item);
    return btn('piece:'+key,`<img src="${base}${esc(item.preview)}" alt="" loading="lazy">
      <span class="piece-line"><small>${esc(item.category)}</small><small class="${stale?'changed':item.approved?'ok':''}">${stale?'待同步':item.approved?'已确认':'待审阅'}</small></span>
      <b>${esc(item.title)}</b><span class="piece-line"><small>${Object.keys(item.uses).length} 页使用${count?' · '+count+' 条批注':''}</small><small>V${esc(item.version)}</small></span>`,'piece-card');
  }).join('')||`<section class="no-pieces">没有符合条件的资产。${btn('collection','重置筛选','flat')}</section>`;
}
function renderLibrary(){
  const list=pieces();
  const approved=list.filter(([,a])=>a.approved&&!isStale(a)).length;
  const key=library.key, current=book.collection[key];
  $('#review').replaceChildren();
  if(!current){
    library.key='';
    const categories=['',...new Set(list.map(([,a])=>a.category))];
    const options=(pairs,value)=>pairs.map(([k,label])=>`<option value="${esc(k)}" ${k===value?'selected':''}>${esc(label)}</option>`).join('');
    $('#sheet').innerHTML=`<section class="collection-head">
      <div class="between"><div><div class="kicker">${esc(book.title)}　/　${[...new Set(list.map(([,a])=>'V'+esc(a.version)))].sort().join(' · ')}</div>
      <h1>三维资产库</h1></div><div class="collection-count">已确认 <b>${approved}</b> / ${list.length}</div></div>
      <div class="piece-search"><input id="piece-search" type="search" value="${esc(library.query)}" placeholder="查找角色、道具或使用页" aria-label="查找资产">
      <select aria-label="按场景筛选" id="piece-page">${options([['','全部场景'],...book.pages.map(p=>[p.id,pageLabel(p.id)])],library.page)}</select>
      <select id="piece-status" aria-label="按状态筛选">${options([['','全部状态'],['review','待审阅'],['done','已确认'],['notes','有批注'],['stale','待同步']],library.status)}</select></div>
      <div class="piece-tags">${categories.map((c,i)=>btn('piececategory:'+i,esc(c||'全部'),library.category===c?'primary':'flat')).join('')}<small id="piece-count"></small></div>
      </section><div id="piece-list"></div>`;
    for(const [selector,field] of [['#piece-search','query'],['#piece-page','page'],['#piece-status','status']]){
      $(selector).oninput=e=>{library[field]=e.target.value;paintCards()};
    }
    paintCards();return;
  }
  const a=current.history?.[library.older]||current,old=a!==current;
  const related=Object.entries(a.uses).map(([id,t])=>{
    const p=book.pages.findIndex(x=>x.id===id),stale=asset(id+'-mini').prototype!==a.origins[id];
    return btn('frompiece:'+p,esc(pageLabel(id))+' · '+t+' 秒'+(stale?' · 已改版':''),'',p<0||stale);
  });
  const nav=list.filter(([k,v])=>matchesPiece(k,v)).map(([k])=>k),i=nav.indexOf(key);
  const reference=a.standalone?a.preview:book.samples?.[a.reference]?.image||asset(a.source+'-mini').image;
  const stale=isStale(a);
  $('#sheet').innerHTML=`<div class="between piece-nav"><div class="row">${btn('backpieces','← 资产库','flat')}<small>${esc(a.category)}　/　${esc(a.title)}</small></div>
    <div class="row">${btn('adjacent:'+nav[i-1],'上一件','flat',i<1)}${btn('adjacent:'+nav[i+1],'下一件','flat',i<0||i+1>=nav.length)}
    ${old?'':btn('piececheck:'+key,a.approved?'撤销确认':'确认此资产',a.approved?'':'primary',!a.approved&&stale)}</div></div>
    <section class="mesh" id="collection-view"></section>
    <section class="piece-info"><div class="between"><h2>${a.standalone?"独立资产":"使用场景"}</h2><a class="button" href="${base}${esc(a.model)}" download="${esc(key)}-v${esc(a.version)}.glb">${a.water?'下载简化静态 GLB':'下载独立 GLB'}</a></div>
    <p>${esc(a.detail)}　${a.standalone?"尚未用于书页。":esc(pageLabel(a.source))+" · "+a.uses[a.source]+" 秒定格。点击场景查看完整动作。"}</p>
    <div class="piece-tags">${related.join('')}</div>
    ${stale?'<p class="changed">部分场景已改版，原位置保留在旧模型中。</p>':''}
    ${Object.keys(current.history||{}).length?'<div class="piece-tags">'+[current,...Object.values(current.history).reverse()].map((v,n)=>btn('pieceversion:'+n,'V'+esc(v.version)+(n?'':' · 当前'),a===v?'primary':'')).join('')+'</div>':''}
    </section>`;
  const el=$('#collection-view');
  if(!window.Rujuan3D){el.innerHTML=`<img src="${base}${esc(a.preview)}" alt="资产静帧">`;return}
  if(a.water&&window.Rujuan3D.mountWater){
    const host=document.createElement('section');
    const play=btn('togglewater','查看静态模型与批注');
    host.innerHTML='<div class="between"><h2>'+esc(a.title)+' · 动态预览</h2>'+play+'</div><div class="water-live"></div>';
    el.before(host);
    const toggle=host.querySelector('button'),live=host.querySelector('.water-live');
    let dispose;
    const show=()=>{
      el.hidden=true;live.hidden=false;toggle.textContent='查看静态模型与批注';
      const paths=Object.fromEntries(Object.entries(a.water.maps).map(([key,path])=>[key,base+path]));
      dispose=window.Rujuan3D.mountWater(live,a.water.index,paths);
    };
    let mounted=false;
    toggle.onclick=e=>{
      e.stopPropagation();
      if(!el.hidden){show();return}
      dispose?.();dispose=null;live.replaceChildren();live.hidden=true;el.hidden=false;toggle.textContent='返回动态预览';
      if(!mounted){mounted=true;mountStatic()}
    };
    sceneCleanups.push(()=>dispose?.());
    show();return;
  }
  mountStatic();
  function mountStatic(){
  sceneCleanups.push(window.Rujuan3D.mount(el,{title:a.title,version:'V'+a.version+' · '+(old?'历史版本':stale?'待同步':a.approved?'已确认':'待审阅'),
    context:!old&&castPiece(key),settings:looks,url:base+a.model,ref:base+reference,coverOnly:a.standalone,fallback:base+a.preview,standalone:true,readonly:old,
    notes:()=>pieceNotes(key,a),submit:async data=>{
      if(busy||old)throw Error('请在当前版本完成保存后重试');
      busy=true;
      try{await post('model-note',{...data,key:'collection:'+key,model:a.model})}
      finally{busy=false}
    }}));
  }
}
let historical=null, alternateScene=false, eastboundAvailable=false, unsentAvailable=false;
function canCompare(){
  return tab===4 && base==='/api/sangetsuki-long/' && Boolean(sceneVariant());
}
function sceneVariant(){
  const {id,seconds}=page();
  if(id==='riverside' && window.Rujuan3D?.river)return {key:'river',label:'汝水夜半 · 循声渡溪',seconds:25};
  if(id==='eastbound' && eastboundAvailable)return {key:'eastbound',label:'再度东下 · 寒汀石阶',seconds};
  if(id==='unsent' && unsentAvailable)return {key:'unsent',label:'请指正 · 青瓦灯影',seconds};
  if(id==='night-eyes')return {key:'pool',label:'溪中影 · 林间叠瀑',seconds:36};
  if(id==='golden-years')return {key:'four-scenes',label:'长安四景 · 四幕联排',seconds};
  if(['night-road','rustle','old-friend','dictation','pearl','farewell'].includes(id))
    return {key:'night-road',label:'月夜山行',seconds,query:id==='night-road'?'':'?chapter='+id};
}
function comparisonTabs(){
  return '<div class="scene-switch" role="group" aria-label="场景切换">'+
    ['原场景',sceneVariant().label].map((label,i)=>
      `<button data-action="sceneview:${i}" aria-pressed="${alternateScene===Boolean(i)}">${label}</button>`
    ).join('')+(alternateScene?'<small>独立预览 · '+sceneVariant().seconds+' 秒</small>':'')+'</div>';
}
function selectedScene(k){
  const a=asset(k);
  const prev=historical?.key===k&&a.prototypeHistory?.[historical.version];
  return !prev?a:{...a,prototype:prev.model,prototypeVersion:historical.version,prototypePreview:prev.preview,
    direction:'历史样板 · 批注只读。切回当前版本即可继续审阅。'};
}
function versionBar(k,a){
  if(a.model||!a.prototype)return '';
  const v=selectedScene(k).prototypeVersion,history=a.prototypeHistory||{};
  const items=pieces().filter(([,item])=>usesPage(item,page().id));
  const active=history[a.prototypeVersion];
  return `<div class="piece-tags version-bar">${Object.keys(history).reverse().map(version=>btn('sceneversion:'+version,'V'+esc(version)+(version===a.prototypeVersion?' · 当前':''),version===v?'primary':'flat')).join('')}
    ${book.collection?.[library.key]&&usesPage(book.collection[library.key],page().id)?btn('returnpiece','↩ '+esc(book.collection[library.key].title)):''}
    ${items.length?btn('pagepieces','本页资产 · '+items.length):''}
    ${v===a.prototypeVersion&&active&&['0.6','0.7','0.8'].includes(a.prototypeVersion)?btn('scenecheck:'+k,active.approved?'撤销样板确认':'确认本页精修',active.approved?'flat':''):''}</div>`;
}

function sampleTitle(a){
  const v=a.prototypeVersion,item=a.prototypeHistory?.[v];
  return item?'V'+v+' · '+item.name+(item.approved?' · 已确认':' · 待审'):'样板预览';
}
function sampleLinks(k,a){
  return Object.entries(a.prototypeHistory||{}).reverse().map(([v,s])=>
    `<a href="${base}${esc(s.model)}" download="${esc(k)}-v${esc(v)}.glb">下载 V${esc(v)} ${esc(s.name)}${s.approved?'（已确认）':''}</a>`
  ).join('　');
}
function attachModels(){
  if(!window.Rujuan3D || tab!==4)return;
  for(const k of reviewKeys(page())){
    const a=selectedScene(k),model=a.model||a.prototype;
    if(!model)continue;
    const el=document.getElementById('mesh-'+k);
    const instance=window.Rujuan3D.mount(el,{
      fallback:!a.model&&a.prototypePreview?base+a.prototypePreview:null,
      context:a.prototype===asset(k).prototype&&k.endsWith('-mini')?sceneContext(base.split('/')[2],page().id):null,
      settings:looks,saveCast,
      url:base+model,ref:base+a.image,title:title(page())+' · '+(k.endsWith('-mini')?'微缩景观':'全景'),
      version:a.model?'GLB':sampleTitle(a),
      startAt:taskSeek?.key===k?taskSeek.time:null,
      cues:!a.model?a.prototypeHistory?.[a.prototypeVersion]?.cues:null,
      spread:k,readonly:a.prototype!==asset(k).prototype,
      farewellMotion:k==='farewell-mini'&&a.prototypeVersion==='0.3'&&!a.model,
      reunionMotion:k==='reunion-mini'&&a.prototypeVersion==='0.3'&&!a.model,
      focusRider:!a.model&&((k==='reunion-mini'&&['0.2','0.3'].includes(a.prototypeVersion))||
        (['0.4','0.5','0.6','0.7','0.8'].includes(a.prototypeVersion)&&['night-road-mini','rustle-mini'].includes(k))),
      notes:()=>book.modelNotes?.[k]?.[model]||[],
      submit:async data=>{
        if(busy)throw Error('正在保存，请稍后重试');
        busy=true;
        try{
          const payload={...data,key:k,model};
          try{await post('model-note',payload)}
          catch(err){
            // An append-only comment can be retried on the same file or its
            // archived hash. Never transfer a selected point onto new geometry.
            if(!err.conflict||data.remove)throw err;
            const latest=await request('book');
            const current=latest.book.assets[k];
            const old=(current?.model||current?.prototype)!==model;
            if(old&&!Object.values(current?.prototypeHistory||{}).some(v=>v.model===model))throw err;
            const result=await request('model-note',{...payload,archive:old},'',latest.revision);
            conflict=false;
            if(old)toast('批注已保存在原版模型上，即将显示新版');
            scheduleSync('book',100);
            return result;
          }
        }
        finally{busy=false}
      }
    });
    sceneCleanups.push(instance);
    if(taskSeek?.key===k)taskSeek=null;
  }
}

// Coordinates are in the review diagram's ground plane, not the perspective image.
function clearingPose(cues,time){
  const cue=cues.find(c=>time<c.end)||cues[cues.length-1];
  const u=Math.max(0,Math.min(1,(time-cue.start)/(cue.end-cue.start)));
  const curve=(a,b,c,d)=>a*(1-u)**3+3*b*u*(1-u)**2+3*c*u*u*(1-u)+d*u**3;
  let x=218,y=156;
  if(cue.action==='enter'){
    x=curve(622,433,135,135);y=curve(86,53,9,105);
  }else if(cue.action==='lap'){
    const a=u*2*Math.PI;
    const inset=cue===cues.find(c=>c.action==='lap')?0:12;
    x=135+(83-inset)*(1-Math.cos(a));y=105+(51-inset*.65)*Math.sin(a);
  }else if(cue.action==='turn'){
    x=curve(135,135,195,218);y=curve(105,152,161,156);
  }else if(cue.action==='leave'){
    x=curve(218,307,489,626);y=curve(156,150,139,105);
  }
  return {x,y,cue,u,visible:!['hold','return'].includes(cue.action)};
}
function clearingMap(k){
  return `<details class="clearing-map" id="route-${k}"><summary>俯视路线预演　<small>32 秒 · 无声　/　两圈、两声、归草</small></summary>
    <div class="route-body">
    <svg viewBox="0 0 730 209" role="img" aria-label="虎从右侧芒草穿过山路，在路左空地绕行两圈，朝月亮吼两声后返回">
      <rect width="730" height="209" rx="9" fill="#162f40"/>
      <path fill="#243f49" d="M0 0H246Q350 16 354 97T301 209H0Z"/>
      <path d="M403 -12C347 57 471 82 404 148Q362 181 378 221" stroke="#897f70" stroke-width="39" fill="none"/>
      <path fill="#345054" d="M558 0Q520 47 548 87T511 209H730V0Z"/>
      <g fill="none" stroke="#b9c8b0" opacity=".49" stroke-linecap="round">
      ${Array.from({length:9},(_,i)=>`<path transform="translate(${566+i*18} ${i%2*13})" d="M0 184q2 -34 19 -49M0 184q-2 -28 -13 -32m13 32q8 -16 17 -19"/>`).join('')}
      </g>
      <g fill="#e6eae3" font-size="14"><text x="26" y="54">老松</text><text x="179" y="109">林间空地</text>
        <text x="387" y="42">山路</text><text x="583" y="54">芒草丛</text><text x="623" y="130">起止</text></g>
      <path d="M681 16a13 13 0 1 1 0 24a14 14 0 0 0 0 -24" fill="#f8eac5"/>
      <g fill="none" stroke="#9cbabf" stroke-width="1.6" stroke-dasharray="4 5">
        <path d="M622 86 C433 53 135 9 135 105"/>
        <ellipse cx="218" cy="105" rx="83" ry="51"/><ellipse cx="206" cy="105" rx="71" ry="43.2"/>
        <path d="M135 105 C135 152 195 161 218 156 C307 150 489 139 626 105"/>
      </g>
      <path class="sight" d="M218 156 L680 29" fill="none" stroke="#fbd594" stroke-dasharray="3 7" opacity="0"/>
      <g class="walker"><circle class="call-ring" fill="none" stroke="#ffdda7" stroke-width="2" r="10"/>
        <circle r="7" fill="#ffc277" stroke="#694826" stroke-width="2"/></g>
    </svg>
    <div class="between"><b class="cue-text"></b><output></output></div>
    <div class="row"><button data-route-play>播放路线</button><input type="range" min="0" max="32" step="0.01" value="0" aria-label="路线预演秒数"></div>
    <div class="route-stops"></div></div></details>`;
}
function mountClearing(el,cues){
  const q=s=>el.querySelector(s);
  const play=q('[data-route-play]'),slider=q('input'),walker=q('.walker'),ring=q('.call-ring');
  const duration=cues[cues.length-1].end;
  slider.max=duration;
  let t=0,raf=0,last=0;
  const buttons=cues.map(c=>{
    const b=document.createElement('button');
    b.textContent=c.label;b.title=c.start+'–'+c.end+' 秒';
    b.onclick=()=>{stop();draw((c.start+c.end)/2)};
    q('.route-stops').append(b);return b;
  });
  function draw(at){
    t=at;slider.value=t;
    const {cue,x,y,u,visible}=clearingPose(cues,t);
    const call=cue.action==='roar';
    walker.setAttribute('transform',`translate(${x} ${y})`);
    walker.setAttribute('opacity',visible?'1':'0');
    ring.setAttribute('r',10+u*31);ring.setAttribute('opacity',call?1-u:0);
    q('.sight').setAttribute('opacity',call||cue.action==='breath'?'.8':'0');
    q('output').textContent=t.toFixed(1)+' / '+duration+' 秒';
    q('.cue-text').textContent=cue.detail;
    buttons.forEach((b,i)=>b.classList.toggle('selected',cues[i]===cue));
    if(!raf)play.textContent=t>=duration?'重新播放':'播放路线';
  }
  function stop(){cancelAnimationFrame(raf);raf=0;play.textContent=t>=duration?'重新播放':'播放路线'}
  function step(now){
    draw(Math.min(duration,t+Math.max(0,now-last)/1000));last=now;
    if(t>=duration)stop();else raf=requestAnimationFrame(step);
  }
  play.onclick=()=>{
    if(raf)return stop();
    if(t>=duration)draw(0);
    play.textContent='暂停';last=performance.now();raf=requestAnimationFrame(step);
  };
  slider.oninput=()=>{stop();draw(Number(slider.value))};
  el.ontoggle=()=>{if(!el.open)stop()};
  draw(0);return stop;
}

function studyPanel(k,a){
  const sample=a.study, key=k+'-study';
  const fig=(image,ref,name,cls='')=>`<figure class="${cls}">
     <button class="comparison-image" data-action="mark:${ref}" aria-label="放大圈注${esc(name)}"><img src="${base}${esc(image)}" alt="${esc(name)}"></button>
     <figcaption>${esc(name)}</figcaption></figure>`;
  return `<section class="study" id="study-${k}">
    <div class="between"><div><div class="kicker">全景 · 写实样图　/　${esc(sample.version)}</div>
      <h2>${esc(sample.title)}</h2></div>
      <div class="row"><span class="tag">${sample.approved?'写实方向已确认':'待审阅'}</span>
      ${btn('pair:'+k,'对照原构图')}</div></div>
    <div class="study-images">
      ${fig(sample.image,key,sample.caption)}
      ${fig(a.image,k,'原构图 · 已确认','source-art')}
    </div>
    <div class="between study-tools"><div class="row">${markButton(key,sample.image)}
      <a href="${base}${esc(sample.image)}" target="_blank" rel="noopener">查看原图 ↗</a></div>
      ${btn('studyreview:'+k,sample.approved?'撤销写实方向确认':'确认写实方向',sample.approved?'':'primary')}
    </div>
    ${a.motionPlan?.layout==='pine-clearing'?clearingMap(k):''}</section>`;
}
function renderAssets(){
  const p=page();
  const tabs=canCompare()?comparisonTabs():'';
  if(tabs && alternateScene){
    const variant=sceneVariant();
    if(variant.key==='river'){
      const a=asset('riverside-mini');
      $('#sheet').innerHTML=tabs+'<section class="mesh river-preview"></section>';
      sceneCleanups.push(window.Rujuan3D.mount($('.river-preview'),{
        title:variant.label,version:'动作副本 · 待审',url:base+window.Rujuan3D.river.model,ref:base+a.image,
        previewOnly:true,readonly:true,river:true,riverArt:base+asset('night-eyes-mini').image,notes:()=>[],
        context:sceneContext('sangetsuki-long',p.id),settings:looks,
        cues:[[2.1,'惊醒'],[6.2,'推门'],[8.4,'循声'],[11.5,'蹬地'],[12.15,'跃向溪石'],[12.71,'屈膝'],[13.85,'跃上对岸'],[15.8,'撑地'],[20,'爬行入林']]
      }));
      return;
    }
    if(variant.key==='pool'){
      $('#sheet').innerHTML=tabs+'<section class="pool-view"></section>';
      sceneCleanups.push(window.Rujuan3D.mountPool($('.pool-view'),base+asset('night-eyes-mini').prototype,variant.seconds,base+asset('night-eyes-mini').image));
      return;
    }
    $('#sheet').innerHTML=tabs+`<iframe class="four-scenes" style="${['night-road','unsent','eastbound'].includes(variant.key)?'height:clamp(440px,calc(100dvh - 171px),1100px)':''}" title="${variant.label}" src="/${variant.key}/index.html${variant.query||''}"></iframe>`;
    return;
  }
  $('#sheet').innerHTML=tabs+`<section class="asset-heading"><div class="between"><div class="kicker">第 ${pad(at+1)} 页　/　${steps[tab-1]}</div>${tab===3?btn('overview','概念图总览'):''}</div><h1>${esc(title(p))}</h1><p class="body">${esc(p.note)}</p></section>`+
    reviewKeys(p).map(k=>{
      const a=tab===4?selectedScene(k):asset(k), isMini=k.endsWith('-mini'), kind=tab===3?'image':'model';
      const showMesh=tab===4&&(a.model||a.prototype)&&window.Rujuan3D;
      const study=tab===4&&!isMini&&a.study&&a.image;
      return `${study?studyPanel(k,a):''}${tab===4&&isMini?versionBar(k,asset(k)):''}${showMesh?`<section class="mesh" id="mesh-${k}"></section>`:''}
      <section class="asset" id="frame-${k}"><div class="between"><h2>${isMini?'微缩景观':'全景视点'}</h2><span class="tag">${tab===3?(a.approved?'已确认':a.image?'待审阅':'待作图'):(a.model?'已加入':a.prototype?'样板预览':'待制作')}</span></div>
      <p class="body">${esc(isMini?p.scene:p.panorama)}</p>
      ${tab===4&&!window.Rujuan3D&&(a.model||a.prototype)?`<p role="alert">三维预览组件未加载，请在桌面工作台中按 ⌘R。${a.prototypePreview&&!a.model?'下图是模型静帧。':''}</p>${a.prototypePreview&&!a.model?`<img alt="样板渲染" src="${base}${esc(a.prototypePreview)}">`:''}`:''}
      ${a.image&&!showMesh&&!study?`<a href="${base}${esc(a.image)}" target="_blank" rel="noopener"><img alt="概念图" src="${base}${esc(a.image)}"></a>`:a.image?'':'<div class="empty">等待加入概念图</div>'}
      ${a.direction&&tab===4?`<p class="body">${esc(a.direction)}</p>`:''}
      ${tab===4&&a.prototype?sampleLinks(k,a):''}
      ${a.image?study?btn('mark:'+k,'圈注原构图','mark-link'):markButton(k,a.image):''}
      ${tab===5?'':`<label class="block">${a[kind]?'替换':'加入'}${tab===3?'概念图':'模型'}<input type="file" data-key="${k}" data-kind="${kind}" accept="${tab===3?'.jpg,.jpeg,.png,.webp':'.glb'}"></label>`}
      ${tab===3?`<label class="block">改图意见<textarea data-note="${k}" rows="2">${esc(a.note)}</textarea></label>
      <div class="actions">${btn('feedback:'+k,'保存修改意见')+btn('review:'+k,a.approved?'撤销确认':'确认此图','primary',!a.image)}</div>`:`<p class="body">${esc(a.note)}</p>${a.model?`<a href="${base}${esc(a.model)}" download="${k}.glb">下载 ${k}.glb</a>`:''}`}
      </section>`;
    }).join('');
    if(tab===5) $('#sheet').innerHTML+=`<section><h2>播放顺序</h2>${book.pages.map((q,i)=>`<p class="body">${pad(i+1)}　${esc(title(q))} · ${q.seconds} 秒${q.panorama?' · 进入全景':''}</p>`).join('')}</section>`;
}
function render(){
  sceneCleanups.splice(0).forEach(dispose=>dispose());
  $('#app').classList.remove('comparison');
  if($('#lib-edit[data-unsaved]'))setStatus('已保存');
  $('#app').classList.toggle('modelling',tab===4);
  $('#steps').innerHTML=[1,2,3,6,7,4,5].map(i=>{
    const label=i===6?'人物库':i===7?'场景库':steps[i-1];
    const icon=i===6?'<circle cx="10" cy="6" r="3.4"/><path d="M3 17c0-7.6 14-7.6 14 0"/>':'<path d="M1 16 7 5l4 7 3-5 5 9Z"/><circle cx="13" cy="3" r="1.5"/>';
    const prefix=i>5?`<svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true">${icon}</svg>`:`<span class="num">${i}</span>`;
    return btn('tab:'+i,prefix+label,tab===i?'active':'',i<=5&&i>Math.max(stage,2));
  }).join('');
  $('#app').classList.toggle('archive',tab>5);
  $('#app').classList.toggle('inspecting',tab>5&&archiveSelected!=null);
  if(tab>5){renderArchive();return}
  renderRail();
  if(tab===4&&library.active&&pieces().length)renderLibrary();
  else if(tab===2) renderArt();
  else if(tab===3&&overview) renderConcepts();
  else {
    if(tab===1) renderSheet(); else renderAssets();
    renderReview();
    if(!(canCompare() && alternateScene))attachModels();
    if(tab===4)for(const k of reviewKeys(page())){
      const el=document.getElementById('route-'+k);
      if(el)sceneCleanups.push(mountClearing(el,asset(k).motionPlan.cues));
    }
  }
  document.querySelectorAll('#app textarea').forEach(fit);
}
function popup(html){
  modal.innerHTML=html+'<p data-error role="alert" class="kicker"></p>';
  modal.showModal();
}
function editMeta(){
  const read=book.approved?'readonly':'';
  popup(`<h2>书目信息</h2>${['书名','版本','原作与改编','美术方向'].map((name,i)=>{
    const key=['title','edition','source','style'][i];
    return `<label class="block">${name}${i===3?`<textarea id="m-style" rows="4" ${read}>${esc(book[key])}</textarea>`:`<input id="m-${key}" value="${esc(book[key])}" ${read}>`}</label>`;
  }).join('')}<div class="actions">${btn('close','关闭')}${!read?btn('saveMeta','保存','primary'):''}</div>`);
}
function storyboard(){
  const rows=book.pages.map((p,i)=>`<article>
    <div class="between"><div><span class="kicker">${pad(i+1)}　</span><b>${esc(title(p))}</b></div>
    <small>${book.checked.includes(p.id)?'已审 · ':''}${p.panorama?'全景 · ':''}${p.seconds} 秒</small></div>
    <p class="outline-quote">${esc(p.text)}</p><p class="outline-scene">${esc(p.scene)}</p>
    <div class="row">${btn('read:'+i,'试读此页','flat')}${btn('editpage:'+i,'查看分页')}</div>
    </article>`).join('');
  popup(`<div class="between"><h2>${esc(book.title)} · 全书分镜</h2><div class="row"><small>${summary()}</small>${btn('close','关闭','flat')}</div></div>
    <div class="outline-grid">${rows}</div>`);
  modal.scrollTop=0;
}
function readPage(i){
  const p=book.pages[i];
  const ending=p.id==='look-back'&&p.panorama;
  const study=asset(p.id+'-pano').study;
  if(ending){
    popup(`<div class="between"><span class="kicker">全景试读　${i+1} / ${book.pages.length}</span>${btn('close','关闭','flat')}</div>
    ${study?.image?`<img class="reading-art" alt="回望残月 · 已确认的全景样图" src="${base}${esc(study.image)}">`:''}
    <p class="body">${esc(p.panorama)}</p>
    <details class="ending-text"><summary>回到书页</summary><p class="quote">${esc(p.text)}</p></details>
    <div class="actions">${btn('read:'+(i-1),'上一页','',!i)}${i+1===book.pages.length?btn('close','合书','primary'):btn('read:'+(i+1),'下一页 →','primary')}</div>`);
    modal.scrollTop=0;return;
  }
  popup(`<div class="between"><span class="kicker">文字试读　${i+1} / ${book.pages.length}</span>${btn('close','关闭','flat')}</div>
  <h2>${esc(title(p))}</h2><p class="quote">${esc(p.text)}</p><p>${esc(p.voice)}</p>
  ${p.panorama?`<p class="body">此处进入全景 · ${esc(p.panorama)}</p>`:''}
  <div class="actions">${btn('read:'+(i-1),'上一页','',!i)}${i+1===book.pages.length?btn('close','合书','primary'):btn('read:'+(i+1),'下一页 →','primary')}</div>`);
  modal.scrollTop=0;
}
function exportText(){
  const out=[`# ${book.title} · ${book.edition}`,book.source,summary(),book.approved?'分页已确认':'分页草稿',book.style];
  for(const kind of ['cast','setting']){
    for(const [k,r] of artRefs(kind)){
      out.push('## '+labelFor(k)+(r.approved?'（已确认）':'（待审阅）'),r.image);
      if(r.caption)out.push(r.caption);
      if(k===book.continuity?.cast)out.push(...book.continuity.figures.map(f=>f.name+'　'+f.detail));
    }
  }
  book.pages.forEach((p,i)=>{
    out.push(`## ${pad(i+1)} ${title(p)} · ${p.seconds} 秒`);
    for(const [k,name] of Object.entries({text:'书页正文',voice:'旁白与对白',scene:'微缩画面',panorama:'全景画面',sound:'声音与转场',note:'批注'})){
      if(p[k]) out.push('### '+name,p[k]);
    }
    for(const k of keys(p)) if(asset(k).note) out.push('### '+k+' 改图意见',asset(k).note);
  });
  if(pieces().length)out.push('## 三维资产库',...pieces().map(([key,a])=>'- '+a.title+' · V'+a.version+' · '+(isStale(a)?'待同步':a.approved?'已确认':'待审阅')+' · '+Object.keys(a.uses).map(pageLabel).join('、')));
  if(book.todos?.length)out.push('## 制作待办',...book.todos.map(t=>
    '- ['+(t.state==='done'?'x':' ')+'] '+[taskStates[t.state],book.pages.find(p=>p.id===t.page)?.title||'全书',t.at!=null?t.at+' 秒':'',t.title,t.text].filter(Boolean).join(' · ')));
  out.push(...annotationExport());
  for(const [k,models] of Object.entries(book.modelNotes||{})){
    for(const [path,rows] of Object.entries(models)){
      if(rows.length)out.push('### '+k+' · 三维批注',path);
      for(const row of rows)out.push(row.part+' ('+row.position.map(x=>x.toFixed(4)).join(', ')+' m) '+row.text);
    }
  }
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([out.join('\n\n')+'\n'],{type:'text/markdown'}));
  a.download=book.title+'-'+book.edition+'-审阅稿.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}

function invalidate(){
  book.checked=book.checked.filter(id=>id!==page().id);
  changed();
}
function saveDraft(){
  changed();
  return queueSave();
}
async function act(action){
  const [cmd,arg]=action.split(':');
  const n=Number(arg);
  if(cmd==='close') return modal.close();
  if($('#app [data-unsaved]')&&!['preview','read','mark','export','tasks','lib-save','lib-reset'].includes(cmd)
      &&!confirm(tab>5?'外观修改尚未保存，放弃并切换？':'有三维批注尚未保存，继续切换？'))return;
  if(cmd.startsWith('lib-'))return archiveAction(cmd,arg);
  if(alternateScene && ['goto','tab','collection','prev','next','showmodel','inspect','editpage'].includes(cmd)){
    alternateScene=false;
    const url=new URL(location.href);
    url.searchParams.delete('view');
    history.replaceState(null,'',url);
  }
  if(['tab','prev','next','goto','showmodel','inspect','editpage'].includes(cmd)){
    library.active=false;historical=null;
  }
  if(cmd==='returnpiece'){
    library.active=true;historical=null;render();window.scrollTo(0,0);return;
  }
  if(cmd==='collection'||cmd==='pagepieces'){
    Object.assign(library,{active:true,key:'',category:'',query:'',status:'',page:cmd==='pagepieces'?page().id:'',older:null,offset:0});
    historical=null;render();window.scrollTo(0,0);return;
  }
  if(cmd==='piececategory'){
    library.category=['',...new Set(pieces().map(([,a])=>a.category))][n];
    renderLibrary();return;
  }
  if(cmd==='piece'||cmd==='adjacent'||cmd==='backpieces'||cmd==='pieceversion'){
    if(cmd==='piece')library.offset=window.scrollY;
    library.older=null;
    if(cmd==='pieceversion')library.older=Object.keys(book.collection[library.key].history).reverse()[n-1]||null;
    else library.key=cmd==='backpieces'?'':arg;
    render();window.scrollTo(0,library.key?0:library.offset);return;
  }
  if(cmd==='piececheck'){
    const a=book.collection[arg];
    await post('collection-review',{key:arg,model:a.model,approved:!a.approved});
    render();toast(a.approved?'已撤销资产确认':'已确认此资产，场景审阅状态不变');return;
  }
  if(cmd==='frompiece'){
    const a=book.collection[library.key];
    const id=book.pages[n].id;
    taskSeek={key:id+'-mini',time:a.uses[id]};
    library.active=false;historical=null;at=n;render();window.scrollTo(0,0);return;
  }
  if(cmd==='sceneview' && canCompare()){
    alternateScene=arg==='1';
    const url=new URL(location.href);
    if(alternateScene){url.searchParams.set('view',sceneVariant().key);url.searchParams.set('scene',page().id);url.searchParams.delete('time');}
    else url.searchParams.delete('view');
    history.replaceState(null,'',url);
    render();return;
  }
  if(cmd==='sceneversion'){
    const key=page().id+'-mini';
    historical=arg===asset(key).prototypeVersion?null:{key,version:arg};
    render();return;
  }
  if(cmd==='scenecheck'){
    const a=asset(arg);
    await post('prototype-review',{key:arg,model:a.prototype,approved:!a.prototypeHistory[a.prototypeVersion].approved});
    render();toast('已更新样板状态，正式交付进度不变');return;
  }
  if(cmd==='read'||cmd==='preview') return readPage(cmd==='read'?n:0);
  if(cmd==='tasks')return taskSpace();
  if(cmd==='previews'){
    const cards=book.pages.map((p,i)=>{
      const a=asset(p.id+'-mini');
      if(!a.prototypePreview)return '';
      return `<button class="preview-card" data-action="showmodel:${i}">
        <img src="${base}${esc(a.prototypePreview)}" alt="" loading="lazy">
        <b>${pad(i+1)}　${esc(title(p))}</b></button>`;
    });
    modal.classList.add('preview-grid');
    modal.onclose=()=>{modal.classList.remove('preview-grid');modal.onclose=null;modal.innerHTML=''};
    return popup(`<div class="between"><h2>微缩样板总览</h2>${btn('close','关闭')}</div>
      <p class="body">点击渲染静帧进入对应页。可暂停、旋转和圈选部件。</p><div class="art-grid">${cards.join('')}</div>`);
  }
  if(cmd==='showmodel'){
    modal.close();at=n;render();window.scrollTo(0,0);
    document.getElementById('mesh-'+page().id+'-mini')?.scrollIntoView({block:'start'});
    return;
  }
  if(cmd==='storyboard')return storyboard();
  if(cmd==='editpage'){modal.close();at=n;render();window.scrollTo(0,0);return}
  if(cmd==='meta') return editMeta();
  if(cmd==='export') return exportText();
  if(cmd==='tab'){
    if(['#people','#places'].includes(location.hash))history.replaceState(null,'',location.pathname+location.search);
    if(n>5){
      await fetchArchive();archiveFilter='';archiveQuery='';archiveSelected=null;
      history.replaceState(null,'',location.pathname+location.search+(n===6?'#people':'#places'));
    }
    tab=n>5?n:Math.min(n,Math.max(stage,2));
    if(tab===2)artMode='both';
  }
  if(cmd==='artmode')artMode=arg;
  if(cmd==='artsection'){
    artSection=arg;
    artMode='both';
    window.scrollTo(0,0);
  }
  if(cmd==='reference'){
    const ref=book.samples[arg];
    await post('reference-review',{key:arg,image:ref.image,approved:!ref.approved});
  }
  if(cmd==='overview')overview=true;
  if(cmd==='details'||cmd==='inspect')overview=false;
  if(cmd==='inspect')at=book.pages.findIndex(p=>keys(p).includes(arg));
  if(cmd==='pair'){
    const panel=document.getElementById('study-'+arg);
    const pair=panel.classList.toggle('pair');
    panel.querySelector('[data-action^="pair:"]').textContent=pair?'只看写实样图':'对照原构图';
    return;
  }
  if(cmd==='studyreview'){
    const s=asset(arg).study;
    await post('study-review',{key:arg+'-study',image:s.image,approved:!s.approved});
    toast(s.approved?'已撤销写实方向确认':'已确认全景写实方向');
  }
  if(cmd==='mark')return openMarks(arg);
  if(cmd==='choose')return chooseArt(arg);
  if(cmd==='adopt')return adoptArt(arg);
  if(cmd==='goto') at=n;
  if(cmd==='next') at++;
  if(cmd==='prev') at--;
  if(cmd==='saveMeta'){
    if(book.style!==$('#m-style').value){
      if(book.artChoice&&!confirm('手动修改方向将取消选定样图，解除全书的素材关联。继续吗？')) return;
      book.checked=[];
    }
    for(const k of ['title','edition','source','style']) book[k]=$('#m-'+k).value;
    await saveDraft();
    modal.close();
  }
  if(cmd==='add'){
    book.pages.splice(++at,0,{id:'p-'+Array.from(crypto.getRandomValues(new Uint32Array(2)),v=>v.toString(36)).join(''),title:'新场景',seconds:30,text:'',voice:'',scene:'',sound:'',panorama:'',note:''});
    book.checked=[];
    await saveDraft();
  }
  if(cmd==='remove'){
    if(!confirm('删除「'+title(page())+'」及其素材关联？'))return;
    book.pages.splice(at,1);
    at=Math.min(at,book.pages.length-1);
    book.checked=[];
    await saveDraft();
  }
  if(cmd==='up'||cmd==='down'){
    const dest=at+(cmd==='up'?-1:1);
    book.pages.splice(dest,0,...book.pages.splice(at,1));
    at=dest;
    book.checked=[];
    await saveDraft();
  }
  if(cmd==='check'){
    if(book.checked.includes(page().id)) invalidate();
    else{
      if(page().panorama.trim()==='待填写全景视点与构图')return toast('请补充全景视点与构图。');
      if(!page().scene.trim()||!page().title.trim())return toast('请先填写标题和微缩画面。');
      book.checked.push(page().id);
      const next=book.pages.findIndex(p=>!book.checked.includes(p.id));
      if(next!==-1)at=next;
    }
    await saveDraft();
  }
  if(cmd==='approve'){
    if(!panos())return toast('每本书至少需要一个全景。');
    const notes=book.pages.filter(p=>p.note.trim()).length;
    if(!confirm(`${summary()}\n${notes} 页有批注。确认整份分页并进入全书美术？\n这里只记录确认，不会自动生成或上传素材。`))return;
    await post('approve',book);
    at=0;tab=2;
  }
  if(cmd==='reopen'){
    if(!confirm('重新打开分页？修改场景会解除对应图片和模型的关联，修改美术方向会影响全书。旧素材仍保存在磁盘。'))return;
    await post('reopen',{});
  }
  if(cmd==='review'||cmd==='feedback'){
    const note=document.querySelector(`[data-note="${arg}"]`)?.value??asset(arg).note??'';
    const approved=cmd==='review'&&!asset(arg).approved;
    await post(asset(arg).image?'review':'note',{key:arg,note,approved});
    toast(approved?'已确认此图':cmd==='review'?'已撤销':'已保存意见，等待修改');
  }
  render();
  if(cmd==='inspect')document.getElementById('frame-'+arg)?.scrollIntoView({block:'start'});
  if(['next','prev','goto','tab','check','add','approve','overview','details'].includes(cmd)) window.scrollTo(0,0);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b||!book||b.disabled)return;
  const action=b.id==='preview'?'preview':b.dataset.action;
  if(!action)return;
  if(action==='close')return modal.close();
  work(()=>act(action));
});
document.addEventListener('input',e=>{
  const el=e.target,k=el.dataset.field;
  if(el.tagName==='TEXTAREA')fit(el);
  if(el.dataset.note){
    notes.set(el.dataset.note,el.value);
    setStatus('待保存');
    clearTimeout(saveTimer);
    saveTimer=setTimeout(()=>queueSave().catch(fail),550);
  }
  if(!k||book.approved)return;
  page()[k]=k==='seconds'?Number(el.value):el.value;
  const wasChecked=book.checked.includes(page().id);
  if(k==='note')changed(); else invalidate();
  if(wasChecked&&k!=='note'){
    renderReview();fit($('[data-field=note]'));
  }
  renderRail();
});
document.addEventListener('change',e=>{
  const el=e.target;
  if(el.id==='books'){
    const selected=el.value;
    if($('#app [data-unsaved]')){renderRail();toast('请先保存批注再切换书目');return}
    return work(()=>setTimeout(()=>location.assign('?book='+encodeURIComponent(selected)),0));
  }
  if(el.id==='pano'){
    if(el.checked&&panos()>=2){el.checked=false;return toast('每个故事最多两个全景。')}
    if(!el.checked&&!confirm('移除此页的全景说明？')){el.checked=true;return}
    page().panorama=el.checked?'待填写全景视点与构图':'';
    invalidate();render();
    if(el.checked)$('[data-field=panorama]').select();
  }
  if(el.dataset.key&&el.type==='file'&&el.files[0]){
    if($('#app [data-unsaved]')&&!confirm('有三维批注尚未保存，继续替换？')){el.value='';return}
    const {key,kind}=el.dataset;
    if(asset(key)[kind]&&!confirm('确认替换？替换概念图会清除对应模型关联。')){el.value='';return}
    work(async()=>{
      setStatus('正在保存素材…');
      await post('upload/'+key+'/'+kind,el.files[0]);
      render();
    });
  }
});
window.addEventListener('beforeunload',e=>{
  if(dirty||busy||notes.size||document.querySelector('[data-unsaved]')){e.preventDefault();e.returnValue=''}
});
async function start(){
  const eastboundCheck=fetch('/eastbound/index.html').then(r=>r.ok).catch(()=>false);
  const unsentCheck=fetch('/unsent/index.html').then(r=>r.ok).catch(()=>false);
  books=await (await fetch('/books')).json();
  const id=new URLSearchParams(location.search).get('book')||'sangetsuki-long';
  base='/api/'+(books.find(x=>x.id===id)||books[0]).id+'/';
  accept(await request('book'));
  overview=location.hash==='#concepts'||(stage===3&&slots().every(k=>asset(k).image));
  tab=location.hash==='#art'?2:location.hash==='#concepts'&&stage>=3?3:stage;
  if(location.hash==='#collection'&&stage>=4&&pieces().length){tab=4;library.active=true}
  if(tab===4&&book.reviewPage){
    const idx=book.pages.findIndex(p=>p.id===book.reviewPage);
    if(idx>=0)at=idx;
  }
  let restore;
  try{
  restore=sessionStorage.getItem('studio-view');
  sessionStorage.removeItem('studio-view');
  if(restore){
    const saved=JSON.parse(restore);
    if(saved.base===base&&(!book.reviewPage||saved.reviewPage===book.reviewPage)){
      at=Math.max(0,book.pages.findIndex(p=>p.id===saved.page));
      tab=Math.min(saved.tab,Math.max(2,stage));overview=saved.overview;if(saved.library)Object.assign(library,saved.library);
    }
  }
  }catch(e){console.warn(e)}
  const jump=new URLSearchParams(location.search);
  if(jump.has('scene')){
    const index=book.pages.findIndex(p=>p.id===jump.get('scene'));
    if(index>=0){
      at=index;tab=Math.min(stage,jump.has('art')?3:4);overview=false;
      if(jump.has('time'))taskSeek={key:page().id+'-mini',time:Number(jump.get('time'))};
    }
  }
  if(['#people','#places'].includes(location.hash)){
    await fetchArchive();tab=location.hash==='#people'?6:7;
  }
  eastboundAvailable=await eastboundCheck;
  unsentAvailable=await unsentCheck;
  alternateScene=canCompare() && jump.get('view')===sceneVariant().key && !taskSeek;
  render();
  startSync();
}
window.addEventListener('DOMContentLoaded',()=>start().catch(fail));


let syncTimer,checking=false,pendingUI=false,missed=false;
function editing(){
  return busy||dirty||notes.size||modal.open||Boolean(document.querySelector('#app [data-unsaved]'));
}
function scheduleSync(kind='book',delay=160){
  if(kind==='ui')pendingUI=true;
  clearTimeout(syncTimer);
  syncTimer=setTimeout(()=>syncBook(),delay);
}
async function syncBook(manual=false){
  if(!book)return;
  if(checking){missed=true;return}
  if(document.hidden&&!manual)return;
  checking=true;
  try{
    const before=revision, incoming=await request('book');
    if(before!==revision){missed=true;return}
    const changed=incoming.revision!==before||incoming.visualVersion!==lookVersion;
    if(!manual&&!changed&&!pendingUI)return;
    if(editing()){
      $('#sync').textContent='待刷新';
      if(manual)toast('请先保存修改或关闭审阅窗口，当前内容会保留');
      scheduleSync('book',1800);
      return;
    }
    $('#sync').textContent='刷新';
    if(pendingUI){
      try{sessionStorage.setItem('studio-view',JSON.stringify({base,page:page().id,tab,overview,library,reviewPage:book.reviewPage}))}catch(e){console.warn(e)}
      location.reload();return;
    }
    const follow=tab===4&&book.reviewPage!==incoming.book.reviewPage&&incoming.book.reviewPage;
    const id=follow||page().id,oldStage=stage;
    conflict=false;
    accept(incoming);
    at=Math.max(0,book.pages.findIndex(p=>p.id===id));
    if(tab>5)await fetchArchive();else tab=Math.min(tab,Math.max(stage,2));
    if(oldStage===3&&tab===3&&stage===4)tab=4;
    render();
    if(follow)window.scrollTo(0,0);
    toast(changed?'已同步最新书稿和模型':'已重新读取当前版本');
  }catch(e){if(manual)toast('刷新失败 · '+e.message);else setStatus('同步暂不可用')}
  finally{checking=false;if(missed){missed=false;scheduleSync()}}
}
function startSync(){
  $('#sync').onclick=()=>syncBook(true);
  window.rujuanLive?.listen(kind=>scheduleSync(kind));
  window.addEventListener('focus',()=>scheduleSync());
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)scheduleSync()});
  // Keep older main processes useful after Cmd+R and recover dropped file events.
  setInterval(()=>{if(!document.hidden&&!checking&&!editing())syncBook()},window.rujuanLive?30000:2500);
  scheduleSync();
}

let taskSeek=null;
const taskStates={discuss:'待讨论',open:'待处理',done:'已完成'};
const taskCount=()=> (book.todos||[]).filter(t=>t.state!=='done').length;
function taskSpace(){
  let filter='pending';
  const rows=()=>book.todos||[];
  function paint(html){
    modal.innerHTML=html+'<p data-error class="kicker" role="alert"></p>';
    if(!modal.open)modal.showModal();
    modal.scrollTop=0;
  }
  const button=(op,name,id='',cls='')=>`<button class="${cls}" data-task="${op}" data-id="${esc(id)}">${esc(name)}</button>`;
  function list(){
    const items=rows().filter(t=>filter==='all'||(filter==='current'?t.page===page().id:filter==='pending'?t.state!=='done':t.state===filter));
    paint(`<div class="between"><div><small>${esc(book.title)}　/　全书待办 ${taskCount()}</small><h2>制作待办</h2></div>
      <div class="row">${button('new','＋ 新增','','primary')}${button('close','关闭','','flat')}</div></div>
      <div class="task-tabs">${Object.entries({pending:'未完成',current:'当前页',done:'已完成',all:'全部'}).map(([key,name])=>button('filter',name,key,filter===key?'chosen':'flat')).join('')}</div>
      ${items.map(t=>{
        const p=book.pages.find(p=>p.id===t.page);
        const a=p?asset(p.id+'-mini'):{};
        return `<article class="task-card"><div class="row"><span class="task-state ${t.state}">${taskStates[t.state]}</span>
        <small>${esc(p?title(p):t.page?'原场景已移除':'全书')}${t.at==null?'':' · '+t.at+' 秒'}</small></div>
        <h3>${esc(t.title)}</h3><p>${esc(t.text)}</p>
        <div class="row">${stage>=4&&p&&(a.prototype||a.model)?button('jump',t.at==null?'查看场景':'定位到 '+t.at+' 秒',t.id):''}
        ${button('edit','编辑',t.id,'flat')}${button('toggle',t.state==='done'?'重新打开':'标为完成',t.id,'flat')}</div></article>`;
      }).join('')||'<p class="hint">这里暂时没有待办。</p>'}`);
  }
  function edit(t={page:page().id,state:'open'}){
    paint(`<div class="between"><h2>${t.id?'编辑待办':'新增待办'}</h2><small>${esc(book.title)}</small></div>
       <label class="block">标题<input id="taskTitle" maxlength="100" value="${esc(t.title)}" placeholder="记下需要处理的问题"></label>
       <div class="row task-fields">
       <label>场景<select id="taskPage"><option value="">全书</option>${book.pages.map(p=>`<option value="${esc(p.id)}" ${p.id===t.page?'selected':''}>${esc(title(p))}</option>`).join('')}</select></label>
       <label>秒数（可选）<input id="taskAt" type="number" min="0" step=".01" value="${esc(t.at)}"></label>
       <label>状态<select id="taskState">${Object.entries(taskStates).map(([k,v])=>`<option value="${k}" ${k===t.state?'selected':''}>${v}</option>`).join('')}</select></label></div>
       <label class="block">说明<textarea id="taskText" maxlength="4000" rows="4">${esc(t.text)}</textarea></label>
       <div class="actions">${button('cancel','取消')}${button('save','保存待办',t.id,'primary')}</div>`);
    $('#taskTitle').focus();
    $('#taskPage').onchange=()=>{$('#taskAt').value=''};
  }
  const canLeave=()=>!busy&&(!modal.querySelector('[data-unsaved]')||confirm('放弃这次待办修改？'));
  modal.oninput=()=>modal.querySelector('#taskTitle')?.setAttribute('data-unsaved','');
  modal.oncancel=e=>{if(!canLeave())e.preventDefault()};
  modal.onclose=()=>{modal.oninput=modal.oncancel=modal.onclose=modal.onclick=null;modal.innerHTML=''};
  modal.onclick=async e=>{
    const b=e.target.closest('[data-task]');
    if(!b||busy)return;
    const {task:op,id}=b.dataset,t=rows().find(t=>t.id===id);
    if(op==='close')return modal.close();
    if(op==='cancel')return canLeave()&&list();
    if(op==='filter'){filter=id;return list()}
    if(op==='edit'||op==='new')return edit(t);
    if(op==='jump'){
      if($('#app [data-unsaved]')){modal.querySelector('[data-error]').textContent='请先关闭待办，保存三维批注。';return}
      library.active=false;historical=null;at=book.pages.findIndex(p=>p.id===t.page);tab=4;overview=false;
      taskSeek={key:t.page+'-mini',time:t.at};modal.close();render();window.scrollTo(0,0);return;
    }
    if(!['save','toggle'].includes(op))return;
    const data=op==='save'?{id:id||undefined,title:$('#taskTitle').value,page:$('#taskPage').value,
      text:$('#taskText').value,state:$('#taskState').value,at:$('#taskAt').value===''?null:Number($('#taskAt').value)}
      :{id,state:t.state==='done'?(t.previousState||'open'):'done'};
    busy=true;modal.inert=true;
    try{
      await post('todo',data);renderRail();
      if(op==='save')filter=data.state==='done'?'done':'pending';
      list();
    }catch(err){modal.querySelector('[data-error]').textContent=err.message}
    finally{busy=false;modal.inert=false}
  };
  list();
}

// Shared across editions. Scene IDs, rather than page numbers, survive reordering.
let looks={},lookVersion,allScenes=[],castAssets={},archiveFilter='',archiveQuery='',archiveSelected=null;
const longStory='sangetsuki-long',demoStory='sangetsuki-demo';
const castList=[
 ['li','李徵','主角','li-young',{'golden-years':3,unsent:5,eastbound:29,riverside:12}],
 ['yuan','袁傪','主角','yuan',{'night-road':17,rustle:1.08,'old-friend':11,'golden-years':15,dictation:54,pearl:6,farewell:18,reunion:8}],
 ['attendant','小吏','随行','attendant',{'night-road':17,rustle:1.26,'old-friend':11,dictation:52,pearl:1,farewell:15}],
 ['officer','旧日同年','官署','officer',{eastbound:21}],
 ['wife','李徵之妻','家人','family',{'golden-years':41}],
 ['child','孩子','家人','family',{'golden-years':41}],
 ['crowd','看榜人','群像','',{'golden-years':15}],
 ['clerks','官署同僚','群像','',{unsent:5}]
];
const placeNames={road:'商於山路',town:'长安街巷',home:'离家',list:'放榜',office:'初任',return:'归家',study:'灯下书斋',hall:'官署高堂',inn:'汝水客舍',river:'溪潭与叠瀑',moon:'月夜全景'};
function sceneContext(story,page){
  if(![longStory,demoStory].includes(story))return {story,page,place:story+'-'+page};
  const place=({'golden-years':'town',unsent:'study',eastbound:'hall',riverside:'river','night-eyes':'river'})[page]||'road';
  return {story,page,place};
}
async function saveCast(key,value){
  const result=await request('visual-library',{key,value},'',lookVersion);
  looks=result.settings;lookVersion=result.version;
  toast('场景人物已保存');
}
function castPiece(key){
  if(!/^(yuan|li|attendant|copyist|family|officer)(-|$)/.test(key))return null;
  return {piece:key};
}
async function fetchArchive(){
  const data=await request('visual-library');
  const src=base==='/api/'+longStory+'/'?book:books.some(b=>b.id===longStory)?
    (await (await fetch('/api/'+longStory+'/book')).json()).book:null;
  castAssets=src?.collection||{};
  looks=data.settings;lookVersion=data.version;
  allScenes=data.scenes.map((s,index)=>{
    const main=sceneContext(s.story,s.page).place;
    const places=s.kind==='pano'?['moon']:s.story===longStory&&s.page==='golden-years'?['town','home','list','office','return']:s.story===longStory&&s.page==='unsent'?['hall','study']:
      s.story===longStory&&s.page==='riverside'?['inn','river']:[main];
    return {...s,index,places,url:'/api/'+s.story+'/'};
  });
}
function castScenes(person){
  return allScenes.filter(s=>s.kind==='mini'&&s.model&&[longStory,demoStory].includes(s.story)&&Object.hasOwn(person[4],s.page));
}
function libraryCards(){
  if(tab===6)return castList.map(([id,name,group,piece,times],index)=>{
    const scenes=castScenes(castList[index]),first=scenes[0],a=castAssets[piece];
    return {id,name,group,piece,times,index,scenes,first,a,key:'person-'+id};
  }).filter(c=>c.first);
  return allScenes;
}
function labelScene(s){return pad(s.number)+'　'+s.title+(s.kind==='pano'?' · 全景':'')}
function renderArchive(){
  $('#review').innerHTML='';
  const persons=tab===6,items=libraryCards(),name=persons?'人物库':'场景库';
  const filters=persons?[...new Set(items.map(c=>c.group))]:[...new Set(items.flatMap(c=>c.places))];
  const matches=(c,f)=>!f||(persons?c.group===f:c.places.includes(f));
  const nav=['',...filters].map(f=>btn('lib-filter:'+esc(f),`<span>${esc(persons?f||'全部人物':placeNames[f]||f||'全部场景')}</span><small>${items.filter(c=>matches(c,f)).length}</small>`,'lib-filter '+(archiveFilter===f?'chosen':''))).join('');
  $('#rail').innerHTML=`<div class="book"><small>入卷　/　全部书目</small><h2>${name}</h2><div class="facts">${books.length} 个版本　·　${items.length} ${persons?'组人物':'处画面'}</div></div><div class="rail-label">${persons?'人物分组':'场景地点'}</div>${nav}`;
  const selected=items.find(c=>c.index===archiveSelected);
  if(selected)return renderArchiveDetail(selected);
  $('#sheet').innerHTML=`<div class="between lib-heading"><div><h1>${esc(archiveFilter?placeNames[archiveFilter]||archiveFilter:name)}</h1><small>${persons?'选择人物查看五段动作，打开关联画面可复用造型与动作':'按地点统一调整环境，点击画面查看关联页'}</small></div><input type="search" aria-label="搜索${name}" placeholder="${persons?'搜索人物或出场页':'搜索场景、地点或版本'}" value="${esc(archiveQuery)}"></div>
    <div class="lib-grid ${persons?'people':''}"></div><p class="lib-empty" hidden>没有匹配的结果，试试其他关键词。</p>`;
  const grid=$('.lib-grid'),cards=[],words=[];
  for(const c of items.filter(c=>matches(c,archiveFilter))){
    const image=persons?(c.a?'/api/'+longStory+'/'+c.a.preview:c.first.url+c.first.image):c.image?c.url+c.image:'';
    const heading=persons?c.name:labelScene(c);
    const meta=persons?c.group+'　·　'+c.scenes.length+' 个场景':c.edition+'　·　'+(c.places.length>2?'长安四景':c.places.map(p=>placeNames[p]||p).join(' / '));
    const active=persons?looks[c.key]:c.places.some(p=>looks['place-'+p])||
      (c.model&&Object.keys(looks).some(k=>k.startsWith('place-part-'+c.model.slice(6,70)+'-')));
    const tag=active?'已调整':persons?'▷ 5 个动作':c.kind==='pano'?'全景':c.model?'3D':'概念图';
    grid.insertAdjacentHTML('beforeend',btn('lib-open:'+c.index,`<div class="lib-art">${image?`<img src="${esc(image)}" alt="${esc(heading)}">`:''}${tag?`<span>${tag}</span>`:''}</div><div class="lib-caption"><b>${esc(heading)}</b><small>${esc(meta)}</small></div>`,'lib-card'));
    words.push([heading,meta,...(persons?c.scenes.map(s=>s.title):c.places.map(p=>placeNames[p]))].join(' ').toLowerCase());
    if(persons)cards.push({id:c.id,img:grid.lastElementChild.querySelector('img')});
  }
  const search=$('.lib-heading input');
  search.oninput=()=>{
    archiveQuery=search.value;
    [...grid.children].forEach((el,i)=>el.hidden=!words[i].includes(archiveQuery.trim().toLowerCase()));
    $('.lib-empty').hidden=!!grid.querySelector('button:not([hidden])');
  };
  search.oninput();
  if(cards.length&&window.Rujuan3D?.portraits)sceneCleanups.push(window.Rujuan3D.portraits(cards,looks));
}
const defaultLook={tint:'#326961',strength:0,light:100};
let shownScene,paintPreview,selectedPlace,poseIndex=0;
const poseKeys=window.Rujuan3D?.roles?Object.fromEntries(Object.entries(window.Rujuan3D.roles).map(([key,role])=>[key,role[1]])):{
  li:['li-young','li-poet','li-kneel','li-river'],
  yuan:['yuan','yuan-riding','yuan-bow','yuan-youth'],
  attendant:['attendant','copyist'],wife:['family'],child:['family'],officer:['officer']
};
function openStill(el){
  const img=el.querySelector('img');
  if(!img)return;
  let scale=1,x=0,y=0,start;
  const draw=()=>{
    const dx=img.clientWidth*(scale-1)/2,dy=img.clientHeight*(scale-1)/2;
    x=Math.min(dx,Math.max(-dx,x));y=Math.min(dy,Math.max(-dy,y));
    img.style.transform='translate('+x+'px,'+y+'px) scale('+scale+')';
  };
  function zoom(f){scale=Math.min(8,Math.max(1,scale*f));draw()}
  el.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.002))};
  el.onpointerdown=e=>{if(e.target!==img)return;img.setPointerCapture(e.pointerId);start=[e.clientX-x,e.clientY-y]};
  el.onpointermove=e=>{if(start){x=e.clientX-start[0];y=e.clientY-start[1];draw()}};
  el.onlostpointercapture=()=>start=null;
  el.onclick=e=>{const op=e.target.dataset.zoom;if(op)zoom(Number(op))};
}
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&!modal.open)$('#linked-preview.expanded .expand-view')?.click();
});
function renderArchiveDetail(item){
  const person=tab===6;
  const place=item.places?.includes(selectedPlace)?selectedPlace:item.places?.[0],key=person?item.key:'place-'+place;
  const linked=person?item.scenes:allScenes.filter(s=>s.places.includes(place));
  const current=linked.find(s=>s.index===shownScene)||(person?item.first:item);
  let editKey=key,value=looks[key]||defaultLook;
  const isolated=person&&shownScene==null;
  const poses=(poseKeys[item.id]||[]).filter(k=>castAssets[k]);
  const piece=poses[poseIndex],pose=castAssets[piece];
  const variants=poses.length?poses.map(k=>castAssets[k].title.split(' · ').pop()):
    Array.from({length:item.id==='crowd'?4:item.id==='clerks'?2:1},(_,i)=>item.name+' '+(i+1));
  const poseBar=person?`<div class="pose-bar">${btn('lib-isolate','单人查看',isolated?'primary':'')}${isolated&&variants.length>1?variants.map((v,i)=>btn('lib-pose:'+i,esc(v),i===poseIndex?'chosen':'flat')).join(''):''}</div>`:'';
  const previewTitle=isolated?item.name+(variants.length>1?' · '+variants[poseIndex]:''):labelScene(current);
  const controls=current.model&&current.kind==='mini';
  const list=linked.map(s=>btn('lib-view:'+s.index,`<span>${esc(labelScene(s))}</span><small>${esc(s.edition)}</small>`,!isolated&&s===current?'chosen':'')).join('');
  $('#sheet').innerHTML=`<div class="between lib-heading">${btn('lib-back','← 返回'+(person?'人物库':'场景库'),'flat')}<h2>${esc(person?item.name:placeNames[place]||item.title)}</h2><div class="row">${current.image?btn('lib-art:'+current.index,'查看概念图'):''}${controls?btn('lib-scene:'+current.index,'进入 3D 景观','primary'):''}</div></div>
  <div class="lib-detail"><div>${poseBar}<section class="mesh" id="linked-preview">${!controls&&current.image?`<div class="still-window"><img class="lib-still" draggable="false" src="${esc(current.url+current.image)}" alt="${esc(current.title)}"><span class="zoom-buttons"><button data-zoom=".75">−</button><button data-zoom="1.33">＋</button><button data-zoom="0">复位</button></span></div>`:''}</section>
  <section><h2>关联画面 · ${linked.length}</h2><div class="lib-links">${list}</div></section></div>
  <section id="lib-edit">${!person&&item.places.length>1?`<div class="row">${item.places.map(p=>btn('lib-zone:'+p,placeNames[p],p===place?'primary':'')).join('')}</div>`:''}
  <h2>${person?'人物服饰':'场景环境'}</h2>
  ${!person&&controls?'<div class="part-hint">点击画面中的部件可单独修改</div>':''}
  ${controls?`<label>叠色<input type="color" value="${value.tint}" name="tint"></label>
  <div class="row swatches">${['#326961','#445588','#985343','#ba8643','#663c65','#555555'].map(color=>`<button aria-label="叠色 ${color}" data-color="${color}" style="background:${color}"></button>`).join('')}</div>
  <label>叠色强度<output></output><input type="range" name="strength" value="${value.strength}" max="100"></label>
  <label>明暗<output></output><input type="range" name="light" value="${value.light}" min="50" max="160"></label>
  <p>同步到 ${linked.filter(s=>s.model).length} 个当前 3D 场景。保留历史版本、概念图和源文件。</p>
  <div class="stack">${btn('lib-save','保存并同步','primary',true)}${btn('lib-reset','恢复原始外观')}</div>`:'<p>此画面尚无独立三维模型，可进入概念图圈注。</p>'}</section></div>`;
  const viewport=$('#linked-preview');
  const expand=()=>{
    const toggle=document.createElement('button');
    toggle.className='expand-view';toggle.textContent='放大预览';
    toggle.onclick=()=>{toggle.textContent=viewport.classList.toggle('expanded')?'退出放大 · Esc':'放大预览'};
    (viewport.querySelector('.scene-title')||viewport).append(toggle);
  };
  if(!controls){openStill(viewport.querySelector('.still-window')||viewport);expand();return}
  const panel=$('#lib-edit'),fields=Object.fromEntries([...panel.querySelectorAll('input')].map(i=>[i.name,i]));
  const update=()=>{
    const draft={tint:fields.tint.value,strength:+fields.strength.value,light:+fields.light.value};
    for(const k of ['strength','light'])fields[k].previousElementSibling.value=draft[k]+'%';
    const dirty=draft.light!==value.light||draft.strength!==value.strength||!!draft.strength&&draft.tint!==value.tint;
    panel.toggleAttribute('data-unsaved',dirty);setStatus(dirty?'待保存':'已保存');
    panel.querySelector('.primary[data-action="lib-save"]').disabled=!dirty;
    paintPreview?.({...looks,[editKey]:draft});
    return draft;
  };
  panel.oninput=e=>{if(e.target===fields.tint&&!+fields.strength.value)fields.strength.value=60;update()};
  panel.onclick=e=>{
    if(e.target.dataset.color){fields.tint.value=e.target.dataset.color;fields.strength.value=65;update()}
  };
  panel.resetLook=()=>{for(const k in fields)fields[k].value=defaultLook[k];update()};
  const scope=panel.querySelector('p'),sharedText=scope.textContent;
  const pick=(local,name)=>{
    const next=local||key;
    if(editKey===next)return true;
    if(panel.hasAttribute('data-unsaved')&&!confirm('放弃未保存的外观调整并切换部件？'))return false;
    viewport.classList.toggle('part-selected',!!local);
    editKey=next;value=looks[editKey]||defaultLook;
    for(const k in fields)fields[k].value=value[k];
    panel.querySelector('h2').textContent=local?'局部修改':'场景环境';
    panel.querySelector('.part-hint').textContent=local?name:'点击画面中的部件可单独修改';
    scope.textContent=local?'仅作用于本页当前模型的这个部件。清除选点后可继续调整场景。':sharedText;
    panel.querySelector('[data-action="lib-save"]').textContent=local?'保存局部修改':'保存并同步';
    update();return true;
  };
  panel.saveLook=async()=>{
    const result=await request('visual-library',{key:editKey,value:update()},'',lookVersion);
    looks=result.settings;lookVersion=result.version;setStatus('已保存');
    panel.removeAttribute('data-unsaved');panel.querySelector('[data-action="lib-save"]').disabled=true;
    value=looks[editKey]||defaultLook;toast(editKey===key?'已同步到关联场景':'已保存本页部件修改');
  };
  paintPreview=null;
  if(window.Rujuan3D)sceneCleanups.push(window.Rujuan3D.mount($('#linked-preview'),{
    title:previewTitle,version:'V'+(isolated&&pose?pose.version:current.version||'')+(isolated?' · 单人模型':' · 联动预览'),
    url:isolated&&pose?'/api/'+longStory+'/'+pose.model:current.url+current.model,
    ref:current.image?current.url+current.image:'',readonly:true,notes:()=>[],settings:looks,
    previewOnly:true,saveCast,focusActor:person&&!isolated?item.id:null,isolate:isolated?item.id:null,member:poseIndex,
    onPick:person?null:pick,
    context:isolated&&pose?{piece}:sceneContext(current.story,current.page),startAt:person?item.times[current.page]:({home:3,list:15,office:25,return:41,study:24,inn:3,river:15})[place]||0,
    onPaint:fn=>paintPreview=fn
  }));
  viewport.classList.toggle('can-pick',!person);
  viewport.classList.toggle('isolated',isolated);
  expand();update();
}
async function archiveAction(cmd,arg){
  if(cmd==='lib-save')return $('#lib-edit').saveLook();
  if(cmd==='lib-reset')return $('#lib-edit').resetLook();
  if(cmd==='lib-filter'){archiveFilter=arg;archiveQuery='';archiveSelected=null}
  if(cmd==='lib-isolate')shownScene=null;
  if(cmd==='lib-pose')poseIndex=Number(arg);
  if(cmd==='lib-open'){poseIndex=0;archiveSelected=Number(arg);selectedPlace=allScenes[archiveSelected]?.places.includes(archiveFilter)?archiveFilter:null;shownScene=null}
  if(cmd==='lib-zone'){selectedPlace=arg;shownScene=null}
  if(cmd==='lib-view')shownScene=Number(arg);
  if(cmd==='lib-back')archiveSelected=null;
  if(cmd==='lib-scene'||cmd==='lib-art'){
    let s=allScenes[Number(arg)];
    const art=cmd==='lib-art';
    let time=tab===6?castList[archiveSelected][4][s.page]:null;
    if(tab===6&&shownScene==null){
      const pose=castAssets[poseKeys[castList[archiveSelected][0]]?.[poseIndex]];
      const origin=allScenes.find(a=>a.story===longStory&&a.page===pose?.source&&a.kind==='mini');
      if(origin){s=origin;time=pose.uses[s.page]}
    }
    if(base!==s.url){
      const params=new URLSearchParams({book:s.story,scene:s.page});
      if(art)params.set('art','1');else if(time!=null)params.set('time',time);
      setTimeout(()=>location.assign('?'+params),0);return;
    }
    history.replaceState(null,'',location.pathname+'?book='+s.story);
    at=book.pages.findIndex(p=>p.id===s.page);tab=art?3:4;overview=false;library.active=false;historical=null;
    if(!art&&time!=null)taskSeek={key:s.page+'-mini',time};
  }
  render();window.scrollTo(0,0);
}
