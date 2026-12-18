import * as T from 'three';
const {smootherstep:e}=T.MathUtils;
export const lines=[
 [0,'李徵','离家那天，天也还没亮。'],[3,'李徵','多少年，我都是这时候起来读书的。'],
 [8,'李徵','放榜那天，我站在人堆外头，没敢往里挤。'],
 [12,'少年袁傪','李徵！'],[13.2,'少年袁傪','李徵！咱们都中了！'],
 [15.5,'李徵','我听见了。偏要等你喊第三声，才肯回头。'],[19.1,'少年袁傪','李徵！'],
 [21,'',''],[23.5,'李徵','后来我做了江南尉。'],[27,'李徵','每天回家，孩子都要学他娘的样子，替我接官帽。'],
 [35.5,'李徵','手举得老高，还是够不着。'],[40,'李徵','我就蹲下来。'],[42,'','那年，长安那么多人，我偏听见了你。']
];
// Separate performers, all from golden-years-mini. Local +X is forward.
export function ensemble(source,root,actor,height){
 const people=[...source.children];root.add(...people);
 const find=name=>people.find(o=>o.name===name);
 const extras=people.filter(o=>o.name.startsWith('extra'));
 const friend=find('friend'),wife=find('wife'),child=find('child');
 const wear=actor.children.find(o=>o.name.includes('衣褶')),head=actor.children.find(o=>o.name.includes('面容'));
 const hat=actor.children.find(o=>o.name.includes('官帽')),bag=actor.children.find(o=>o.name.includes('书箱'));
 const rest=head.position.clone();
 function deform(mesh){
   const p=mesh.geometry.attributes.position,src=p.array.slice();
   mesh.frustumCulled=false;
   return fn=>{
     for(let i=0;i<p.count;i++)fn(p,i,src[3*i],src[3*i+1],src[3*i+2]);
     p.needsUpdate=true
   }
 }
 const wave=deform(friend.children[0]),bend=deform(wear);
 function stand(obj,x,z,angle,size,amount){
   obj.visible=amount>0;
   obj.position.set(x,height(x,z),z);obj.rotation.set(0,angle,0);obj.scale.setScalar(size*amount)
 }
 function stage(t){
   const gone=1-e(t,21.7,22.55);
   const crowd=[[278,-52,.95],[331,-48,1.28],[376,-65,1.57],[310,-8,1.18]];
   extras.forEach((o,i)=>stand(o,...crowd[i],1810+i*42,e(t,8.61+.15*i,9.21+.15*i)*gone));
   stand(friend,368,-11,.28,2200,e(t,9.32,10.03)*gone);
   const calls=[12,13.2,19.1].reduce((sum,start)=>sum+Math.sin(Math.PI*e(t,start,start+1.06)),0);
   friend.rotation.z=.08*calls;
   wave((p,i,x,y,z)=>{
     const k=e(z,.004,.008)*e(y,.031,.046);
     p.setXYZ(i,x+.004*k*calls,y-.002*k*calls,z+.004*k*calls)
   });
   friend.children[1].rotation.y=.2*calls;
   stand(wife,1298,531,-1.82,2310,e(t,33.25,34.05));
   wife.rotation.z=-.055;wife.children[1].rotation.z=-.14*e(t,36,39);
   const reach=e(t,37.2,38.55),receive=e(t,41.5,42.4);
   const approach=e(t,35.25,37.35);
   stand(child,1365-27*approach,634,Math.PI+.085,1830,e(t,34.15,34.85));
   child.children[0].morphTargetInfluences[0]=reach-.3*receive;
   child.rotation.z=-.095*(reach-receive);
   child.position.y+=1.15+1.9*(reach-receive)+Math.abs(Math.sin(approach*Math.PI*3))*2;
   const lift=e(t,.1,1.42),crouch=e(t,39.7,41.85);
   const dress=e(t,24.3,24.95)-e(t,25,25.75);
   const take=e(t,38.25,38.94)-e(t,39.05,40.5);
   const hands=(dress+take);
   // Lower the torso while preserving the planted hem and shoe contacts.
   bend((p,i,x,y,z)=>{
     const torso=e(y,.006,.027),sleeve=e(x,.004,.014)*e(y,.013,.022)*(1-e(y,.033,.04));
     const arm=-.016*(1-lift)+.014*hands;
     p.setXYZ(i,x+.0025*torso*crouch-.009*hands*sleeve,y-.012*torso*crouch+arm*sleeve,z)
   });
   head.position.copy(rest);head.position.y-=.012*crouch;head.position.x+=.0025*crouch;
   head.rotation.z=-.14*(1-lift)-.19*crouch;
   bag.position.y=-.016*(1-lift);
   if(t>=23.5){
     const don=e(t,23.65,25);
     hat.scale.setScalar(e(t,23.55,23.96));
     const give=e(t,39.05,41.6);
     hat.position.set(.01375-.01205*don+.01205*give+.001*receive,
       .0288+.0149*don-.0217*give+.004*(dress+take)-.002*receive,0);
     hat.rotation.z=.13*give;
   }
 }
 return {stage,people}
}
