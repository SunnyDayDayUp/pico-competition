import {Vector3} from 'three';

// The eyelid rim is its own head-weighted primitive on this Shiba.
// Slide the upper fold down around each eyeball in bind space, keeping
// the corners and outer fur fixed. The original GLB remains unchanged.
export function prepareLids(dog) {
  let eyelids;
  dog.traverse(mesh=>{
    if(!mesh.isSkinnedMesh || mesh.material.name!=='Orbital folds')return;
    const geometry=mesh.geometry;
    const rest=geometry.getAttribute('position');
    const closed=rest.clone(),soft=rest.clone();
    const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
    for(let i=0;i<rest.count;i++){
      const x=Math.abs(rest.getX(i))-.02355,y=rest.getY(i)-.4718,z=rest.getZ(i)-.28913;
      // In the tilted socket plane (tools/black-shiba/eyes.py), lift the
      // cheek and lower the upper lid toward one arc. Preserve the two
      // canthi. Compensate along the corneal normal, not camera depth.
      const u=.9152*x-.403*z;
      const mid=-.00153+.1736*u;
      const r=y-mid;
      const a=(u+.00026)/.00795;
      const weight=Math.sqrt(Math.max(0,1-a*a));
      const top=smooth(r/.0018)*smooth((.013-r)/.0055);
      const base=smooth(-r/.0013)*smooth((.009+r)/.0046);
      const cheek=.00338*(1+.376*a)*(1.26-.26*weight**2);
      const smile=weight*(cheek*base-.00492*top);
      const cornea=h=>Math.sqrt(Math.max(0,.014**2-u*u-h*h));
      function setFold(attribute,dy){
        const arc=Math.max(0,cornea(y+dy)-cornea(y))+.00027*weight*(base+top);
        attribute.setXYZ(i,rest.getX(i)+Math.sign(rest.getX(i))*.403*arc,
          rest.getY(i)+dy,rest.getZ(i)+.9152*arc);
      }
      // On an averted blink the upper lid travels farther. The cheek
      // stays lower than during petting, even at full closure.
      setFold(closed,weight*((cheek-.0011)*base-.00654*top));
      setFold(soft,smile);
    }
    geometry.morphAttributes.position=[closed,soft];
    mesh.updateMorphTargets();
    eyelids=mesh.morphTargetInfluences;
  });
  return (blink,squint=0)=>{
    if(!eyelids)return;
    eyelids[0]=blink;
    eyelids[1]=squint*(1-blink);
  };
}

// Project the same world-space cue into the live view and recorded frames.
function contact(head,camera,age,w,h){
  if(age<0||age>=.32)return;
  const centre=head.getWorldPosition(new Vector3());
  camera.updateMatrixWorld();
  const size=Math.max(44,Math.min(145,innerHeight*.24/camera.position.distanceTo(centre)))*h/innerHeight;
  centre.project(camera);
  if(Math.abs(centre.z)>1)return;
  const p=age/.32;
  return {size,x:(centre.x+1)*w*.5+size*(.48-.87*p),y:(1-centre.y)*h*.5-size*(.62-.52*p),
    angle:-13+27*p,alpha:Math.min(1,(1-p)*1.8)};
}

export function contactMark(head,camera,element){
  return age=>{
    const mark=contact(head,camera,age,innerWidth,innerHeight);
    element.hidden=!mark;
    if(!mark)return;
    element.style.width=mark.size+'px';
    element.style.opacity=String(mark.alpha);
    element.style.transform='translate('+mark.x+'px,'+mark.y+'px) translate(-50%,-50%) rotate('+mark.angle+'deg)';
  };
}

export function drawContact(head,camera,ctx,age,w,h){
  const mark=contact(head,camera,age,w,h);
  if(!mark)return;
  ctx.save();
  ctx.translate(mark.x,mark.y);
  ctx.rotate(mark.angle*Math.PI/180);
  ctx.scale(mark.size/100,mark.size/100);
  ctx.translate(-50,-40);
  ctx.globalAlpha=mark.alpha;ctx.fillStyle='#fff9e7';
  ctx.fill(new Path2D(document.querySelector('#swipe path').getAttribute('d')));
  ctx.restore();
}
