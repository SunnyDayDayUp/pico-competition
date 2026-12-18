import {Box3,Vector3} from 'three';

export const views={front:[0,.13,1],default:[0,.49,1],side:[1,.28,0],top:[0,1,.003],oblique:[.71,.42,1],back:[0,.56,-1]};

// Fit the actual silhouette between opposing planes of the perspective frustum.
// Near vertices need more room than far ones at the same projected offset.
export function frame(camera,target,center,meshes,which){
  // The orbit pivot must also move in depth when inspecting small parts.
  const bounds=new Box3();
  for(const mesh of meshes)if(mesh.visible)bounds.expandByObject(mesh);
  if(!bounds.isEmpty())center=bounds.getCenter(new Vector3());
  const z=new Vector3(...views[which]).normalize();
  const x=new Vector3().crossVectors(camera.up,z).normalize();
  const y=new Vector3().crossVectors(z,x);
  const ky=.91*Math.tan(camera.fov*Math.PI/360),kx=ky*camera.aspect;
  let left=Infinity,right=-Infinity,low=Infinity,high=-Infinity;
  const p=new Vector3();
  for(const m of meshes){
    if(!m.visible)continue;
    // A shared flower prototype is local to an instance. Fit the entire cluster.
    const corners=[];
    if(m.isInstancedMesh){
      if(!m.boundingBox)m.computeBoundingBox();
      const {min,max}=m.boundingBox;
      for(const u of [min.x,max.x])for(const v of [min.y,max.y])for(const w of [min.z,max.z])
        corners.push(new Vector3(u,v,w));
    }
    const a=m.isInstancedMesh?corners:m.geometry.attributes.position;
    for(let i=0;i<(a.count??a.length);i++){
      if(m.isInstancedMesh)p.copy(a[i]);else p.fromBufferAttribute(a,i);
      p.applyMatrix4(m.matrixWorld).sub(center);
      const u=p.dot(x),v=p.dot(y),w=p.dot(z);
      left=Math.min(left,u-kx*w);right=Math.max(right,u+kx*w);
      low=Math.min(low,v-ky*w);high=Math.max(high,v+ky*w);
    }
  }
  if(!Number.isFinite(left))return;
  target.copy(center).addScaledVector(x,(right+left)*.5).addScaledVector(y,(high+low)*.5);
  const dist=Math.max((right-left)/(2*kx),(high-low)/(2*ky),camera.near*5);
  camera.position.copy(target).addScaledVector(z,dist);
  camera.lookAt(target);
  camera.updateMatrixWorld(true);
}
