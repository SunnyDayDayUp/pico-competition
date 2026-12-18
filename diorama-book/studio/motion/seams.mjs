import {Vector3} from 'three';
export function verifySleeves(group){
 const sleeves=group.children[0].children.filter(m=>m.geometry.name.startsWith('closed-sleeve-'));
 if(sleeves.length!==2)throw Error('missing sleeve');
 for(const {geometry:g} of sleeves){
  const edges=new Map(),f=g.index.array;
  for(let j=0;j<f.length;j+=3)for(let k=0;k<3;k++){
   const a=f[j+k],b=f[j+(k+1)%3],key=Math.min(a,b)*65536+Math.max(a,b);
   const pair=edges.get(key)??[0,0];pair[0]++;pair[1]+=a>b?1:-1;edges.set(key,pair);
  }
  if([...edges.values()].some(([n,w])=>n!==2||w!==0))throw Error('open edge or inconsistent winding');
 }
 const a=new Vector3(),b=new Vector3(),c=new Vector3();
 return ()=>{
  for(const {geometry:g} of sleeves){
   const f=g.index.array,p=g.attributes.position;
   for(let j=0;j<f.length;j+=3){
    a.fromBufferAttribute(p,f[j]);b.fromBufferAttribute(p,f[j+1]);c.fromBufferAttribute(p,f[j+2]);
    const area=b.sub(a).cross(c.sub(a)).lengthSq();
    if(!Number.isFinite(area)||area<1e-18)throw Error('degenerate sleeve '+g.name+' '+j/3);
   }
  }
 }
}
