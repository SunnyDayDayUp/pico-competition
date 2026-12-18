import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const $=id=>document.getElementById(id);
const mark=(el,pressed)=>el.setAttribute('aria-pressed',String(pressed));
const V=T.Vector3, rad=T.MathUtils.degToRad;
async function main(){
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'high-performance'});
  const canvas=renderer.domElement;
  $('stage').append(canvas);
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(26,1,.001,15);
  const orbit=new OrbitControls(camera,canvas);
  orbit.minDistance=.034; orbit.maxDistance=4; orbit.autoRotateSpeed=1.35;
  orbit.zoomSpeed=.84;orbit.rotateSpeed=.7;
  const loader=new GLTFLoader(),variants=new Map();
  const neckMode=!!document.querySelector('[data-view="neck"]');
  const jawControl=$('jaw'), initialView=neckMode?'neck':jawControl?'head':'whole';
  let dog,parts,rest,smile=jawControl?Number(jawControl.value)>0:!$('original');
  // Detach large inline payloads before the first paint. Decode the other
  // model only when the user switches, preserving the current camera and pose.
  const sources=new Map();
  for(const node of document.querySelectorAll('script[type="application/octet-stream"]')){
    sources.set(node.id,node);node.remove();
  }
  async function switchTo(key){
    $('status').hidden=false;
    if(!variants.has(key)){
      const encoded=sources.get(key).textContent;
      const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(encoded):Uint8Array.from(atob(encoded),b=>b.charCodeAt(0));
      const model=(await loader.parseAsync(bytes.buffer,'')).scene;
      sources.delete(key);
      const bones={};
      model.traverse(o=>{
        if(o.isBone)bones[o.name]=o;
        if(!o.isMesh)return;
        o.frustumCulled=false;
        if(o.material.map)o.material.map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
      });
      const controls=['Head','Jaw','Tongue'].map(n=>bones[n]).filter(Boolean);
      const entry={dog:model,parts:controls,rest:controls.map(o=>[o.position.clone(),o.quaternion.clone()])};
      variants.set(key,entry);
    }
    if(dog)scene.remove(dog);
    ({dog,parts,rest}=variants.get(key));
    scene.add(dog);
    for(const b of document.querySelectorAll('[data-variant]'))mark(b,b.dataset.variant===key);
    $('smile').disabled=parts.length!==3;
    expression();
    renderer.render(scene,camera);
    $('status').hidden=true;
  }
  const pm=new T.PMREMGenerator(renderer),room=new RoomEnvironment();
  scene.environment=pm.fromScene(room,.035).texture;
  scene.environmentIntensity=.38;
  room.dispose();pm.dispose();
  scene.add(new T.HemisphereLight(0xecf5ff,0xffe9dc,.89));
  function sun(color,power,xyz){
    const light=new T.DirectionalLight(color,power);light.position.set(...xyz);scene.add(light);
  }
  sun(0xfff3e4,1.74,[-2,3,3.8]);sun(0xe2edff,.76,[3,1.3,1.4]);sun(0xfff6eb,1.65,[1,2,-3]);
  const c=document.createElement('canvas');c.width=c.height=128;
  const ctx=c.getContext('2d'),grad=ctx.createRadialGradient(64,64,0,64,64,64);
  grad.addColorStop(0,'rgba(0,0,0,1)');grad.addColorStop(.5,'rgba(0,0,0,.4)');grad.addColorStop(1,'rgba(0,0,0,0)');
  ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);
  const texture=new T.CanvasTexture(c),shadows=[];
  function shadow(x,z,w,d,opacity){
    const plane=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:texture,transparent:true,opacity,depthWrite:false}));
    plane.rotation.x=-Math.PI/2;plane.position.set(x,-.0002,z);scene.add(plane);shadows.push(plane);
  }
  shadow(.008,-.006,.47,.88,.19);
  for(const s of [-1,1]){shadow(.059*s,.138,.105,.147,.46);shadow(.064*s,-.208,.105,.146,.46)}
  // Apply the Blender sample pose in world coordinates, preserving bone pivots.
  function expression(){
    parts.forEach((o,i)=>{o.position.copy(rest[i][0]);o.quaternion.copy(rest[i][1])});
    dog.updateMatrixWorld(true);
    const amount=jawControl?Number(jawControl.value)/9:1;
    if(jawControl)$('degrees').textContent=jawControl.value+'°';
    if(smile)parts.forEach((o,i)=>{
      const parentInv=o.parent.getWorldQuaternion(new T.Quaternion()).invert();
      const worldQ=o.getWorldQuaternion(new T.Quaternion());
      const delta=new T.Quaternion().setFromAxisAngle(new V(1,0,0),rad([jawControl?0:-2.5,9,9.9][i]*amount));
      o.quaternion.copy(parentInv).multiply(delta).multiply(worldQ);
      if(i===2)o.position.add(new V(0,.0102,-.002).multiplyScalar(amount).applyQuaternion(parentInv));
      o.updateMatrixWorld(true);
    });
    mark($('smile'),smile&&parts.length===3);requestDraw();
  }
  // Target, azimuth, elevation, required height and width of the view in metres.
  const presets={
    whole:[[0,.248,.036],-46,10,.775,.84],
    head:[[0,.462,.27],-31,5,.225,.29],
    front:[[0,.462,.27],0,6,.224,.28],
    chin:[[0,.421,.318],-39,3,.116,.146],
    under:[[0,.417,.316],-36,-34,.122,.149],
    eyes:[[0,.474,.296],0,4,.086,.133],
    neck:[[0,.39,.245],-79,2,.242,.285],
    reverse:[[0,.411,.217],73,5,.342,.39],
    side:neckMode?[[0,.411,.217],-90,4,.342,.39]:[[0,.46,.275],-90,4,.24,.31],
    tail:[[0,.381,-.187],143,26,.32,.39]
  };
  const views=Array.from(document.querySelectorAll('[data-view]'));
  let active='',pending=false,lastTime=0;
  function requestDraw(){
    if(!pending){pending=true;requestAnimationFrame(draw)}
  }
  function draw(time){
    pending=false;
    if(orbit.autoRotate)orbit.update(Math.min(.06,(time-lastTime)/1000));
    lastTime=time;
    shadows.forEach(o=>o.visible=camera.position.y>0);
    renderer.render(scene,camera);
    if(orbit.autoRotate)requestDraw();
  }
  function rotate(on){orbit.autoRotate=on;mark($('rotate'),on);requestDraw()}
  function select(name){active=name;views.forEach(b=>mark(b,b.dataset.view===name))}
  function frame(name){
    rotate(false);select(name);
    const [xyz,yaw,pitch,h,w]=presets[name];
    const vh=canvas.clientHeight, vw=canvas.clientWidth;
    const reserve=(vh<=530?95:vw<=650?161:190)+(jawControl&&['front','head','side'].includes(name)?38:0);
    const avail=Math.max(.42,1-reserve/vh);
    const dist=Math.max(h*.83/avail,w/camera.aspect)/(2*Math.tan(rad(camera.fov/2)));
    orbit.target.set(...xyz);
    camera.position.setFromSphericalCoords(dist,rad(90-pitch),rad(yaw)).add(orbit.target);
    orbit.update();requestDraw();
  }
  function resize(){
    const {clientWidth:w,clientHeight:h}=$('stage');
    camera.aspect=w/h;camera.updateProjectionMatrix();
    renderer.setPixelRatio(Math.min(2,window.devicePixelRatio||1));
    renderer.setSize(w,h,false);
    if(active&&!orbit.autoRotate)frame(active);
    requestDraw();
  }
  views.forEach(b=>b.onclick=()=>frame(b.dataset.view));
  $('reset').onclick=()=>frame(initialView);
  $('rotate').onclick=()=>rotate(!orbit.autoRotate);
  $('smile').onclick=()=>{
    smile=!smile;
    if(jawControl)jawControl.value=smile?'9':'0';
    expression();
  };
  if(jawControl)jawControl.oninput=()=>{smile=Number(jawControl.value)>0;expression()};
  $('theme').onclick=()=>mark($('theme'),document.body.classList.toggle('night'));
  if(!document.fullscreenEnabled)$('expand').style.display='none';
  $('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  orbit.addEventListener('start',()=>{rotate(false);select('')});
  orbit.addEventListener('change',requestDraw);
  canvas.addEventListener('dblclick',e=>{
    const ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2(e.clientX/canvas.clientWidth*2-1,1-e.clientY/canvas.clientHeight*2),camera);
    const hit=ray.intersectObject(dog,true)[0];if(!hit)return;
    const aim=new V().subVectors(camera.position,hit.point).normalize();
    camera.position.copy(hit.point).addScaledVector(aim,Math.max(.10,Math.min(.37,hit.distance*.63)));
    orbit.target.copy(hit.point);select('');orbit.update();requestDraw();
  });
  window.addEventListener('resize',resize);
  canvas.addEventListener('webglcontextrestored',requestDraw);
  for(const b of document.querySelectorAll('[data-variant]')){
    b.onclick=()=>switchTo(b.dataset.variant).catch(e=>{$('status').textContent=e.message});
  }
  resize();frame(initialView);await switchTo('glb');
}
main().catch(err=>{
  console.error(err);
  $('status').textContent='无法打开 3D 预览。请在支持 WebGL 2 的浏览器中打开，并启用图形加速。 '+err.message;
});
