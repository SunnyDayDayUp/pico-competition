// Cross sections: crown x/y, foot x, relief at the crease, pigment of the next plane.
export function mountains({V,pt,lifted,quad,tri,mix,color,rand,jitter}){
 const ink=[0x101f32,0x182e46,0x2a4361,0x435c7b,0x677e9e,0x99a6bb]
 function range(base,depth,rows,haze=0){
  const strips=rows.map(([x,y,foot,relief,tone])=>{
   const peak=lifted(x,y,base+relief*.32)
   const front=pt(foot,base+depth+relief,-2)
   const rear=pt(foot,Math.max(190,base-depth*.6+relief*.35),-2)
   function face(end){
    return [0,.21,.49,.73,1].map((t,i)=>{
     const a=peak.clone().lerp(end,t)
     if(i>0&&i<4){a.x+=jitter()*15;a.z+=jitter()*17;a.y+=jitter()*12}
     return a
    })
   }
   return {front:face(front),rear:face(rear),tone}
  })
  for(let i=1;i<strips.length;i++){
   const a=strips[i-1],b=strips[i]
   for(const side of ['front','rear']){
    const l=a[side],r=b[side]
    for(let j=0;j<4;j++){
     const k=color(ink[a.tone]).multiplyScalar(.81+rand()*.35)
     const tint=t=>mix(k,0x8293ae,haze+(.84-haze)*t**4)
     const c=tint(j/4),d=tint((j+1)/4)
     tri(l[j],r[j],l[j+1],c,c,d)
     if(side==='front'&&a.tone<=1&&i>1&&strips[i-2].tone>=3&&j<3){
      const lip=new V(-1.8,1,2.8)
      quad(l[j],l[j+1],l[j+1].clone().add(lip),l[j].clone().add(lip),k,k,0x56637a,j===0?0xffcb94:0xa08e80)
     }
     tri(l[j+1],r[j],r[j+1],d.clone().multiplyScalar(.88),c.clone().multiplyScalar(.9),d)
    }
   }
   // A broken bevel along the crown catches light on the western exposure.
   const left=a.front[0],right=b.front[0],lit=right.y>left.y
   const n=Math.ceil(left.distanceTo(right)/2.8)
   let last=left,lower=left
   for(let j=1;j<=n;j++){
    const p=left.clone().lerp(right,j/n)
    p.y+=rand()*(lit?5:2.3);p.z+=1.8
    const q=p.clone();q.y-=lit?4+rand()*5:1+rand()*2;q.z+=4
    const tip=mix(0xffebcf,0x8091aa,haze+(lit?0:.58))
    quad(last,p,q,lower,tip,tip,mix(tip,ink[a.tone],.72),ink[a.tone])
    last=p;lower=q
   }
   if(i===1||i===strips.length-1){
    const cap=i===1?a:b
    for(let j=0;j<4;j++)quad(cap.front[j],cap.rear[j],cap.rear[j+1],cap.front[j+1],0x334862)
   }
  }
 }
 range(211,42,[[345,208,320,0,4],[442,117,393,10,3],[480,94,411,4,4],[506,72,437,18,1],[536,64,476,-5,2],[560,79,533,8,3],[605,104,590,0,1],[680,121,702,-6,4],[718,95,749,10,2],[739,145,786,-3,1],[779,200,832,0,2]])
 range(232,43,[[400,222,360,1,3],[473,140,402,9,4],[504,104,445,21,1],[548,83,480,-3,2],[568,79,506,7,4],[593,44,541,17,2],[608,49,572,-3,4],[612,37,591,8,4],[631,24,618,24,0],[646,32,677,4,1],[657,81,696,13,2],[679,117,724,-6,1],[706,108,771,12,2],[752,220,820,0,2]])
 range(268,33,[[482,236,435,0,3],[553,160,490,12,1],[597,151,533,-5,3],[655,111,604,18,4],[674,124,678,22,0],[694,158,725,7,2],[733,181,786,14,1],[777,261,844,0,1]],.07)
 range(235,55,[[868,236,862,0,3],[1084,180,988,8,4],[1136,138,1062,-6,5],[1184,93,1117,22,1],[1202,97,1195,2,0],[1230,158,1238,13,3],[1266,148,1293,3,2],[1302,185,1334,19,1],[1364,229,1390,0,1]])
 range(285,44,[[988,285,962,0,3],[1093,220,1027,18,4],[1141,166,1102,2,3],[1175,149,1141,14,0],[1197,218,1190,4,4],[1232,174,1238,19,1],[1259,198,1317,0,2],[1346,280,1380,0,1]])
 range(338,48,[[835,336,813,0,3],[918,324,860,6,4],[963,274,925,20,1],[983,286,950,-6,3],[1019,231,998,12,2],[1031,237,1038,7,0],[1051,279,1072,-2,3],[1082,270,1127,11,1],[1154,336,1184,0,2]],.09)
 // Lower folds fade into the valley without repeating the same vertical corrugation.
 for(const [v,x,y,w] of [[294,366,232,189],[378,762,317,111],[438,1148,347,249],[511,568,449,142]]){
  const rows=[]
  for(let i=0;i<=16;i++){
   const t=i/8-1,u=x+w*t
   rows.push([u,v-(v-y)*(1-Math.abs(t))+jitter()*10,u-20,12*jitter(),Math.floor(rand()*3)])
  }
  range(v,29,rows,.23)
 }
}

// Knots are [x, y, radius, depth]. Separate longitudinal flanges create the peeling bark.
export function oldPine({V,lifted,quad,tri,mix,color,rand,jitter}){
 // Leave headroom for the rider on the first bend, including the pendant tips.
 const point=([x,y,,z=0])=>{
  const rise=Math.min(1,Math.max(0,(x-257)/153))*Math.min(1,Math.max(0,(y-201)/126))
  return lifted(x,y-46*rise,699+z)
 }
 const tau=Math.PI*2
 function limb(path){
  const knots=path.map(point),sides=path[0][2]>12?14:8
  let previous
  knots.forEach((center,i)=>{
   const tangent=knots[Math.min(i+1,knots.length-1)].clone().sub(knots[Math.max(0,i-1)]).normalize()
   const normal=new V(tangent.y,-tangent.x,0).normalize()
   const depth=new V().crossVectors(tangent,normal).normalize()
   const r=path[i][2]
   const ring=Array.from({length:sides},(_,j)=>{
    const a=j*tau/sides+i*.19
    return center.clone().addScaledVector(normal,r*Math.cos(a)*(1+jitter()*.36)).addScaledVector(depth,r*Math.sin(a)*.88)
   })
   if(previous)for(let j=0;j<sides;j++){
    const k=(j+1)%sides,a=(j+.5)*tau/sides+i*.19
    const ink=mix(0x0a0e17,0x394151,(.5+.46*Math.cos(a+.52))**2)
    const dark=ink.clone().multiplyScalar(.58)
    quad(previous[j],previous[k],ring[k],ring[j],dark,ink,ink,dark)
    if(r>3&&Math.cos(a)<-.76&&Math.sin(a)<.08&&rand()>.14){
     const t= Math.min(.55,4.5/r)
     quad(previous[j],ring[j],ring[j].clone().lerp(ring[k],t),previous[j].clone().lerp(previous[k],t),0xdea273,0xffe3bd,ink,ink)
    }
   }
   // Raised edges have their own thickness so they stay visible on rotation.
   if(previous&&r>=5){
    const left=ring.reduce((a,b)=>a.x<b.x?a:b)
    const index=ring.indexOf(left),a=previous[index],b=left
    const bevel=new V(-Math.min(2.6,r*.11),.8,1.4)
    const gold=r>12?0xffcc94:0xc38b59
    quad(a,b,b.clone().add(bevel),a.clone().add(bevel),0x422e29,0x694738,gold,0xffdfba)
   }
   if(i===0||i===knots.length-1)for(let j=0;j<sides;j++)tri(center,ring[j],ring[(j+1)%sides],0x231c20)
   previous=ring
  })
 }
 limb([[109,699,46],[123,603,40,6],[117,566,39],[157,502,38,-5],[168,446,32],[211,374,31,6],[239,362,29],[284,321,25,5],[251,290,21],[235,234,20,-6],[249,200,18],[284,192,16],[291,166,14],[270,140,14],[251,124,10],[283,99,4]])
 limb([[100,673,21,8],[84,554,14,11],[135,488,19,10],[143,445,11,9],[197,377,9,16],[226,365,4,16]])
 limb([[114,640,20,10],[155,544,17,16],[159,490,12,15],[207,401,11,18],[222,367,8,15],[267,341,5,16]])
 limb([[184,445,14,10],[197,396,14,18],[224,376,11,18],[273,352,10,12],[299,324,3,12]])
 function fan(knot,r,tilt){
  const base=point(knot),n=10+Math.floor(rand()*4)
  const glow=Math.max(0,1-knot[0]/560)
  for(let i=0;i<n;i++){
   const a=(i/(n-1)-.5)*2.68+tilt,dx=Math.sin(a),dy=Math.cos(a)
   const len=r*(.91+.13*rand())*1.15,w=r*.052
   const end=base.clone().add(new V(dx*len,dy*len,6*jitter()))
   const across=new V(dy,-dx,0).multiplyScalar(w)
   const mid=base.clone().lerp(end,.29)
   const lo=mid.clone().sub(across),hi=mid.clone().add(across)
   const edge=mix(0x203b5b,0x98accb,glow*.81+rand()*.17)
   tri(base,lo,hi,0x0a1727,0x1c324a,0x233853)
   quad(lo,hi,end.clone().addScaledVector(across,.52),end.clone().addScaledVector(across,-.52),0x1a3049,0x283c56,edge,edge)
   const tip=mix(0x426181,0xffe0bf,glow*(.65+rand()*.8))
   const up=new V(0,w,0)
   quad(end.clone().sub(across),end.clone().add(up),end.clone().add(across),end.clone().sub(up),tip)
  }
 }
 function bough(path,count,size){
  limb(path)
  for(let j=0;j<count;j++){
   const u=(j+.6)/count*(path.length-1),i=Math.floor(u)
   const a=path[i].map((v,k)=>v+(path[i+1][k]-v)*(u-i))
   const sign=j%2?1:-1
   const tip=[a[0]+sign*(9+rand()*13),a[1]-10-rand()*21,1.1,a[3]+jitter()*27]
   const fork=[a[0]+sign*7,a[1]-7,2.7,(a[3]+tip[3])*.5]
   limb([[a[0],a[1],3.7,a[3]],fork,[tip[0]-sign*5,tip[1]+2,2,tip[3]],tip])
   fan(tip,size*(.66+rand()*.59),sign*.21)
   if(j%2===0){
    const bud=[fork[0]-sign*11,fork[1]-10,1,fork[3]+6]
    limb([fork,bud]);fan(bud,size*.56,-sign*.38)
   }
  }
 }
 bough([[267,137,12,0],[240,129,11,3],[218,141,9,6],[192,135,7,4],[170,149,6,4],[133,144,6,1],[103,151,4,0],[79,139,3,-2],[47,146,1,-2]],10,24)
 bough([[261,128,11,0],[286,113,9,-4],[317,130,8,-6],[344,126,6,0],[369,145,5,2],[412,142,2,4]],7,29)
 bough([[286,175,10,0],[316,179,10,2],[335,163,8,3],[366,169,7,0],[383,183,6,0],[422,183,5,6],[449,201,4,9],[467,194,3,6],[514,202,1,4]],10,22)
 bough([[186,136,7,4],[155,111,5,3],[133,118,4,0],[108,101,2,-1],[92,105,1,0]],4,21)
 limb([[321,130,6,-5],[355,154,5,-5],[384,154,4,0],[417,182,2,5]])
 bough([[247,268,14,0],[208,249,10,3],[182,260,8,4],[156,254,7,1],[125,269,7,-4],[99,268,5,1],[64,295,5,0],[32,289,3,1],[13,301,1,3]],11,25)
 bough([[259,300,11,0],[216,279,9,7],[185,287,7,5],[159,282,6,4],[143,299,5,4],[116,299,2,2]],6,18)
 bough([[250,276,11,0],[277,282,9,3],[303,308,8,5],[329,299,7,4],[351,321,5,6],[386,327,4,4],[411,342,2,4]],7,22)
 bough([[235,361,13,0],[273,349,11,4],[300,352,9,4],[331,332,8,3],[361,345,6,8],[387,337,5,5],[421,353,5,8],[450,349,4,4],[473,366,3,1],[511,370,1,0]],12,23)
 limb([[301,308,6,4],[316,335,5,6],[357,333,4,3],[378,341,3,5]])
}
