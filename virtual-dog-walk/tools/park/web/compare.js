import {Vector3} from 'three';
import stride from './real/stride.webp';
import bench from './real/bench.webp';
import studies from '../../../build/park/studies.bin';
import previousPet from './before-pet.bin';
import previousPlatform from './before-platform.bin';
import lids from '../../../build/park/pet-lids.bin';
import before from './previous.bin';
import after from '../../../build/park/review.bin';

// Camera azimuth, elevation and range about the moving dog's centre.
// Each pair uses the same optics, lighting, mesh, time step and commands.
const clips=[
  ['小跑',94,.12,.13,1.31,'绿灯表示脚掌贴近地面。小跑时，左前与右后、右前与左后交替支撑。'],
  ['疾跑',80,.08,.14,1.33,'绿灯表示脚掌贴地。本段疾跑顺序为左后 → 右后 → 右前 → 左前。'],
  ['叼回',108,.38,.14,1.34,'绿灯表示脚掌贴近地面。带球返回时恢复对角小跑，留意两组脚的换步。'],
  ['急转',78,.26,.64,1.47,'看刹车时哪只脚先撑住，头和肩怎样带动后半身。'],
  ['上台',62,1.39,.13,1.94,'看后腿蹬伸、前胸上抬和后爪收起。留意身体高出台面的幅度。'],
  ['台上转身',111,.76,.72,1.41,'留意木板上的脚印和脚掌。外侧脚绕行，内侧脚分次换位。'],
  ['跳下',63,-1.39,.13,1.94,'前身先探向草地，后腿送出身体，前爪先着地。'],
  ['拾球',74,.45,.16,1.22,'看刹车时的视线和低头过程。滚轮拉近可查看下颌与球的接触。'],
  ['带球转身',126,.36,.19,1.32,'看带球转身、加速，以及小球随头部运动的位置。'],
  ['放球',101,.65,.2,1.2,'看下颌松开后，小柴怎样回看滚开的球。'],
  ['闻闻',145,1.19,.2,1.22,'上一版没有嗅闻，左侧保持等候。右侧低头寻迹，迈两小步再抬头。'],
  ['等候',260,.3,.18,1.04,'看耳朵和头部如何先后转向、停留，再把注意力转回来。'],
  ['摸摸',151,-.03,.27,.365,'耳尖先向两侧摊开，随抚摸眯眼、抬起鼻子，再慢慢睁眼。']
];
// One source video frame per scrub step. An atlas avoids asynchronous
// video seeks that could otherwise leave the wrong frame visible on pause.
const films=[
  ['快速跑步',104,-Math.PI/12,.061,1.32,'侧面慢镜 · 看收腿、后脚蹬伸与前脚接地。',{
    data:stride,width:448,height:252,first:30,fps:24000/1001,author:'Brixiv',
    url:'https://www.pexels.com/video/side-view-of-dog-running-in-slow-motion-9898378/',
    phase:n=>{const t=n%52;return t<10?'后腿前收':t<24?'后脚蹬伸':t<36?'前脚接地':'前肢支撑'}
  }],
  ['跳上台面',72,-.13,.34,1.21,'实拍为跳上长椅，起跳时后脚在画外。看前撑、收后脚与转身。',{
    data:bench,width:512,height:384,first:12,fps:24,author:'Yaroslav Shuraev',
    url:'https://www.pexels.com/video/a-dog-jumping-on-the-bench-8499342/',
    phase:n=>n<8?'抬胸起跳':n<18?'向上探身':n<26?'后脚跟进':n<49?'台面转身':'站稳回望'
  }]
];
async function loadFilm(clip){
  const film=clip[6];
  const url=URL.createObjectURL(new Blob([film.data],{type:'image/webp'}));
  try{
    film.image=new Image();film.image.src=url;await film.image.decode();
    if(film.image.width!==8*film.width||film.image.height*8!==clip[1]*film.height)
      throw Error('实拍帧数不一致');
  }finally{URL.revokeObjectURL(url)}
}
const $=id=>document.getElementById(id);
async function decode(data,list=clips){
  const stream=new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'));
  const track=new Float32Array(await new Response(stream).arrayBuffer());
  if(track.length!==list.reduce((sum,c)=>sum+c[1]*271,0))throw Error('对照数据长度不一致');
  return track;
}

// Measure deformed sole vertices against the lawn. These signals are
// independent of the stride parameters and work on old recordings too.
function contacts(dog,deckAt){
  const v=new Vector3(),feet=[[],[],[],[]];
  dog.traverse(mesh=>{
    if(!mesh.isSkinnedMesh)return;
    const p=mesh.geometry.getAttribute('position');
    for(let i=0;i<p.count;i++){
      if(p.getY(i)>=.13)continue;
      feet[(p.getZ(i)<0?2:0)+(p.getX(i)<0?1:0)].push({mesh,index:i,p});
    }
  });
  const panels=['上一版','本轮精修'].map(name=>{
    const strip=document.createElement('div');
    strip.className='contact-strip';
    strip.setAttribute('aria-label',name+'脚掌接触');
    for(const label of ['左前','右前','左后','右后']){
      const cell=document.createElement('b');
      cell.textContent=label;strip.append(cell);
    }
    $('stage').append(strip);return strip;
  });
  return (k,show)=>{
    const strip=panels[k];
    strip.hidden=!show;
    if(!show)return;
    for(const [j,foot] of feet.entries()){
      const down=foot.some(({mesh,p,index})=>{
        v.fromBufferAttribute(p,index);
        mesh.applyBoneTransform(index,v);
        v.applyMatrix4(mesh.matrixWorld);
        return v.y<(deckAt(v.x,v.z)?.452:.002);
      });
      const cell=strip.children[j];
      if(cell.classList.contains('down')!==down){
        cell.classList.toggle('down',down);
        cell.setAttribute('aria-label',cell.textContent+(down?'着地':'离地'));
      }
    }
  };
}

export async function compare({renderer,scene,camera,pose,dog,deckAt,setLids,eyes}){
  const lights=contacts(dog,deckAt);
  const tracks=await Promise.all([decode(before),decode(after),decode(studies,films)]);
  const platform=clips.slice(4,7);
  tracks[0].set(await decode(previousPlatform,platform),clips.slice(0,4).reduce((n,c)=>n+c[1]*271,0));
  const petClip=clips.find(clip=>clip[0]==='摸摸');
  const prior=await decode(previousPet,[petClip]);
  if(lids.length!==petClip[1])throw Error('眼睑数据长度不一致');
  const leftEye=new Vector3(),rightEye=new Vector3();
  await Promise.all(films.map(loadFilm));
  const filmView=$('studyFilm'),ctx=filmView.getContext('2d',{alpha:false});
  const choices=[...films,...clips];
  let film;
  const canvas=renderer.domElement;
  document.title='动作对照 · 小柴公园';
  document.body.classList.add('review');
  $('review').hidden=false;
  $('splash').hidden=true;
  const tab=$('clips'),time=$('scrub');
  let clip,offset=0,angle=0,tilt=0,zoom=1,index=0,speed=.25,running=true,showFeet=false;
  let dragging,lastTime=performance.now(),dirty=true;
  function resetCamera(){
    angle=clip[2];tilt=clip[3];zoom=1;dirty=true;
  }
  function select(i){
    const wasPet=clip===petClip;
    clip=choices[i];film=clip[6];offset=0;showFeet=i<films.length+3 || platform.includes(clip);
    for(let j=film?0:films.length;j<i;j++)offset+=choices[j][1]*271;
    const wasFilm=!filmView.hidden;
    filmView.hidden=$('sourceTime').hidden=!film;
    $('referenceLabel').textContent=film?'实拍 · '+film.author:'上一版';
    $('dogLabel').textContent=film?'黑柴模拟':'本轮精修';
    if(wasFilm!==!!film || wasPet!==(clip===petClip)){
      speed=film || clip===petClip?1:.25;
      $('rate').value=speed===1?'1':'.25';
    }
    $('note').textContent=clip[5];
    if(film){
      filmView.width=film.width;filmView.height=film.height;
      lights(0,false);
      const link=document.createElement('a');
      link.href=film.url;link.target='_blank';link.rel='noopener noreferrer';
      link.textContent='查看原片 ↗';
      $('note').append('按动作阶段对齐，绿灯表示模型脚掌接触。 ',link);
    }
    if(clip===platform[2]){
      const link=document.createElement('a');
      link.href='https://www.youtube.com/watch?v=nuCfoC6b3-M&t=73s';link.target='_blank';link.rel='noopener noreferrer';
      link.textContent='柴犬下沙发实拍 ↗';
      $('note').append(' ',link);
    }
    if(clip===petClip){
      const link=document.createElement('a');
      link.href='https://www.youtube.com/shorts/g0wzS67PEvI';link.target='_blank';link.rel='noopener noreferrer';
      link.textContent='PECO 柴犬实拍 ↗';
      $('note').append(' ',link);
    }
    index=0;time.max=clip[1]-1;
    [...tab.children].forEach((button,j)=>button.setAttribute('aria-pressed',String(i===j)));
    tab.children[i].scrollIntoView({block:'nearest',inline:'nearest'});
    resetCamera();
  }
  choices.forEach(([label],i)=>{
    const button=document.createElement('button');
    if(i<films.length)button.className="real";
    button.textContent=label;button.onclick=()=>select(i);tab.append(button);
  });
  function play(value){running=value;$('playPair').textContent=value?'暂停':'播放'}
  function step(n){play(false);index=(Math.floor(index)+clip[1]+n)%clip[1];dirty=true}
  time.oninput=()=>{play(false);index=+time.value;dirty=true};
  $('playPair').onclick=()=>play(!running);
  $('prevFrame').onclick=()=>step(-1);
  $('nextFrame').onclick=()=>step(1);
  $('align').onclick=resetCamera;
  $('rate').onchange=e=>speed=+e.target.value;
  window.addEventListener('keydown',e=>{
    if(e.target.tagName==='SELECT')return;
    if(e.code==='Space'){e.preventDefault();if(!e.repeat)play(!running)}
    if(e.code==='ArrowLeft'||e.code==='ArrowRight'||e.code==='Period'){
      e.preventDefault();step(e.code==='ArrowLeft'?-1:1);
    }
  });
  canvas.onpointerdown=e=>{dragging=[e.clientX,e.clientY,angle,tilt];canvas.setPointerCapture(e.pointerId)};
  canvas.onpointermove=e=>{
    if(!dragging)return;
    angle=dragging[2]-(e.clientX-dragging[0])*.009;
    tilt=Math.min(1.47,Math.max(.04,dragging[3]+(e.clientY-dragging[1])*.006));dirty=true;
  };
  canvas.onlostpointercapture=()=>dragging=null;
  canvas.onwheel=e=>{e.preventDefault();zoom=Math.min(2.6,Math.max(.46,zoom*Math.exp(e.deltaY*.001)));dirty=true};
  const size=new ResizeObserver(()=>{
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);dirty=true;
  });
  size.observe(canvas);
  renderer.setScissorTest(true);
  function render(i){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!h||!w)return;
    const stack=w<650 && h>w*.78;
    const width=stack?w:Math.floor(w/2),height=stack?Math.floor(h/2):h;
    $('stage').classList.toggle('stack',stack);
    camera.aspect=width/height;
    camera.updateProjectionMatrix();
    const distance=clip[4]*zoom*Math.max(film ? .84 : 1,1.2/camera.aspect);
    if(film){
      const {image,width:w,height:h}=film;
      ctx.drawImage(image,(i%8)*w,Math.floor(i/8)*h,w,h,0,0,w,h);
      $('sourceTime').textContent=film.phase(i)+' · 原片 '+((i+film.first)/film.fps).toFixed(2)+' s';
    }
    for(let k=film?1:0;k<2;k++){
      const left=stack?0:k*width,bottom=stack?(1-k)*height:0;
      renderer.setViewport(left,bottom,width,height);
      renderer.setScissor(left,bottom,width,height);
      const start=offset+i*271;
      const pet=clip===petClip;
      const a=pet&&!k?prior.subarray(i*271,(i+1)*271):tracks[film?2:k].subarray(start,start+271);
      setLids(0,pet&&k?lids[i]/255:0);
      pose(a[0],a[1],a[2],a[3],a.subarray(4,263),a[263],a[264],a[265],!!a[266],a.subarray(267));
      const target=camera.position;
      let x=a[0],y=a[1]+(showFeet?.25:.276),z=a[2];
      // A shared vertical reference makes excess lift visible. At high
      // magnification follow the dog again so the feet stay inspectable.
      if(clip===platform[0]||clip===platform[2]){
        const lock=Math.min(1,Math.max(0,(zoom-.64)/.32));
        y+=(.556-y)*lock;
      }
      if(pet){
        eyes[0].getWorldPosition(leftEye);
        eyes[1].getWorldPosition(rightEye);
        const focus=leftEye.lerp(rightEye,.5);
        x=focus.x;y=focus.y-.009;z=focus.z;
      }
      // Move the zoom centre towards the bite for close inspection.
      if(a[266] && Math.hypot(a[263]-x,a[265]-z)<.62){
        const t=Math.max(0,Math.min(1,(1-zoom)*1.9));
        x+=(a[263]-x)*t;y+=(a[264]+.046-y)*t;z+=(a[265]-z)*t;
      }
      target.set(x+distance*Math.sin(angle)*Math.cos(tilt),y+distance*Math.sin(tilt),z+distance*Math.cos(angle)*Math.cos(tilt));
      camera.lookAt(x,y,z);
      renderer.render(scene,camera);
      lights(k,showFeet);
    }
    time.value=i;
    $('tick').textContent=(i/(film?.fps??45)).toFixed(2)+' s';
  }
  const fromHash=()=>select({'#compare-mount':1,'#compare-pet':choices.indexOf(petClip),
    '#compare-up':choices.indexOf(platform[0]),'#compare-down':choices.indexOf(platform[2])}[location.hash]??0);
  fromHash();
  window.addEventListener('hashchange',fromHash);
  function loop(t){
    const delta=Math.max(0,Math.min(.1,(t-lastTime)*.001));lastTime=t;
    const old=Math.floor(index);
    if(running)index=(index+delta*(film?.fps??45)*speed)%clip[1];
    if(dirty||old!==Math.floor(index)){render(Math.floor(index));dirty=false}
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
