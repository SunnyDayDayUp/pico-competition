// x and v are measured on the open book. All foliage has a folded midrib and a tapered edge.
export function foreground({V,pt,lifted,quad,tri,color,mix,rand,jitter},sprout){
 const {sin,cos,PI}=Math
 const cold=0x172b43,pearl=0xe1d1c6,warm=0xffdeb8
 function blade(root,reach,rise,drop,width,depth,tint,silk=false){
  let prev
  const steps=silk?9:26
  const phase=root.x*.147+root.z*.021+depth*.37
  const lean=silk?.31:.28+.21*sin(phase)
  const curl=silk?0:rise*(.08+.045*cos(phase))
  for(let i=0;i<=steps;i++){
   const t=i/steps,u=lean*t+(1-lean)*t*t
   const y=rise*t-drop*t*t-curl*t*t*t
   const p=root.clone().add(new V(reach*u,y,depth*t+(silk?0:width*1.3*sin(PI*t))))
   const a=Math.atan2(rise-2*drop*t-3*curl*t*t,reach*(lean+2*(1-lean)*t))
   const w=width*(silk?sin(PI*t)**.65:(.52+.76*sin(PI*t**.88))*(1-t)**.67)
   const roll=silk?0:.72*sin(phase+3.6*t)
   const side=new V(-sin(a)*w*cos(roll),cos(a)*w*cos(roll),w*sin(roll))
   const l=p.clone().add(side),r=p.clone().sub(side)
   l.z-=w*.23;r.z-=w*.23
   const k=mix(silk?0xaca6af:cold,tint,silk?.67+.33*t:.06+.89*sin(PI*t*.7))
   const rim=mix(k,warm,silk?.56:.04+.14*t+.08*roll)
   const shade=k.clone().multiplyScalar(silk?.78:.78+.14*roll)
   if(prev){
    quad(prev.l,prev.p,p,l,prev.rim,prev.k,k,rim)
    quad(prev.p,prev.r,r,p,prev.shade,prev.k,k,shade)
   }
   prev={l,p,r,k,rim,shade}
  }
 }
 function plume(x,v,neckX,neckV,length,sweep,lit){
  const root=pt(x,v,-1),neck=lifted(neckX,neckV,v+5)
  const curve=t=>root.clone().lerp(neck,t).add(new V(-sweep*sin(PI*t),0,-7*sin(t*PI)))
  const offset=new V(1.45,0,.6)
  for(let j=0;j<17;j++){
   const p=curve(j/17),q=curve((j+1)/17)
   const ink=mix(0x5d6170,0xffdbb3,j/14)
   quad(p,q,q.clone().add(offset),p.clone().add(offset),ink,ink,0xa3918d,0x7c706b)
  }
  const bend=.77+rand()*.46
  const axis=t=>neck.clone().add(new V(length*(.39*t+.61*t*t),length*bend*(1.27*t-.65*t*t),t*12))
  for(let j=0;j<16;j++){
   const t=j/16,p=axis(t),q=axis((j+1)/16)
   quad(p,q,q.clone().add(offset),p.clone().add(offset),pearl,warm,pearl,warm)
   const l=length*(.18+.4*sin(PI*(t+.08)))*(.72+.43*rand())
   const up=j%3===0
   const rise=l*(up?1.63:1.08)*(1-.6*t)
   const tint=mix(0x89899b,0xf3dccc,lit*(.64+.43*rand()))
   blade(p,l*(up?.74:1),rise,rise*(up?.47:.82)+l*.13,1.6+rand()*2.35,9*jitter(),tint,true)
   if(j%2===0)blade(p,l*.85,rise*.76,rise*.42,1.05,6,tint,true)
  }
 }
 // Layered tufts, a dark understorey and a sparse line of illuminated arching outer leaves.
 for(let row=0;row<6;row++){
  for(let i=0;i<20;i++){
   const x=750+(5-row)*20+i*26+16*jitter(),v=592+row*36+26*jitter()-Math.max(0,x-1040)*.06
   sprout(x,v)
   const h=(85+Math.min(125,(x-730)*.37))*(.84+.33*rand())*(1-row*.056)
   for(let j=0;j<6;j++){
    const f=.36+rand()*.64
    const tone=rand()<.07?0xa99fa4:mix(0x203550,0x627795,rand())
    blade(pt(x+jitter()*18,v+jitter()*18,-2),h*(.12+.62*rand()),h*f*1.86,h*f*(.68+rand()*.31),5+rand()*8,64*jitter(),tone)
   }
  }
 }
 // Each set of necks is composed independently to keep the separate ears readable at book scale.
 const rows=[
  [[815,558],[882,502],[962,508],[1021,474],[1112,446],[1184,477],[1260,423],[1311,459]],
  [[764,618],[827,578],[877,550],[954,565],[1016,534],[1086,543],[1163,501],[1240,522],[1326,519]],
  [[802,649],[869,615],[923,598],[996,603],[1064,581],[1137,557],[1218,586],[1291,556],[1364,569]],
  [[780,704],[850,675],[930,653],[1010,659],[1108,631],[1163,657],[1257,615],[1336,636]]
 ]
 rows.forEach((row,i)=>row.forEach(([x,y],j)=>{
  const v=Math.max(619+i*52+22*jitter(),y+62)
  const foot=Math.max(750,x-(v-y)*(.19+rand()*.18))
  sprout(foot,v)
  plume(foot,v,x,y,59+rand()*30,4+rand()*10,.74+.24*rand())
 }))
 for(let i=0;i<37;i++){
  const x=752+i*15+rand()*13,v=793+rand()*31-.00056*(x-912)**2
  sprout(x,v)
  const h=70+rand()*90
  blade(pt(x,v,-1),84+rand()*118,h*2.12,h*(.94+rand()*.39),5+rand()*9,59*jitter(),i%5===0?0xe4cfca:i%3===0?0x9ca6b9:0x4f6785)
 }
 // Short grasses in the lee of the left outcrops.
 for(let i=0;i<45;i++){
  const x=197+rand()*329,v=701+(x-197)*.35+rand()*26
  sprout(x,v)
  for(let j=0;j<5;j++){
   const h=12+rand()*35
   blade(pt(x+jitter()*17,v,-1),9+rand()*45,h*2.3,h*1.7,2+rand()*3,12*jitter(),j%3?0x7486a0:0xbaaeb0)
  }
 }
}

// The foot of each fold rests on the page, with a separate torn bevel and a return face.
export function outcrops({V,pt,lifted,quad,tri,mix,color,rand,jitter}){
 const palette=[0x101e31,0x192c45,0x253e5c,0x40597b,0x607899]
 function tier(v,rows){
  const folds=rows.map(([x,y,foot,d,k])=>{
   const p=lifted(x,y,v+d),a=pt(foot,v+18+d,-2),b=pt(foot,v-33+d,-2)
   const m=p.clone().lerp(a,.47).add(new V(jitter()*11,5,12))
   return {p,a,b,m,k:color(palette[k])}
  })
  for(let i=1;i<folds.length;i++){
   const l=folds[i-1],r=folds[i],k=l.k
   const dark=k.clone().multiplyScalar(.45)
   quad(l.a,r.a,r.m,l.m,dark,k,k,dark)
   quad(l.m,r.m,r.p,l.p,k,dark,k,k.clone().multiplyScalar(1.37))
   quad(l.p,r.p,r.b,l.b,k,k,dark,dark)
   const n=Math.ceil(l.p.distanceTo(r.p)/2.6)
   let last=l.p,bottom=l.p
   for(let j=1;j<=n;j++){
    const a=l.p.clone().lerp(r.p,j/n).add(new V(0,1+3*rand(),1))
    const b=a.clone().add(new V(0,-4-rand()*3,3))
    quad(last,a,b,bottom,0xffe4bb,0xffd09c,k,0xb18e78)
    last=a;bottom=b
   }
   if(i===1||i===folds.length-1){
    const t=i===1?l:r
    quad(t.b,t.a,t.m,t.p,dark)
   }
  }
 }
 tier(733,[[71,720,65,-7,3],[93,642,86,3,1],[123,625,109,5,2],[146,585,139,13,0],[162,567,174,-3,2],[184,586,219,9,1],[215,601,247,1,2],[241,659,269,11,3],[285,681,322,0,2],[322,721,349,6,1]])
 tier(772,[[64,746,61,-3,4],[92,680,67,5,3],[130,664,93,12,2],[168,665,149,4,3],[201,682,233,10,1],[244,711,265,-2,2],[272,705,305,8,2],[339,762,374,1,1]])
 tier(791,[[62,745,58,0,3],[112,739,68,6,2],[164,704,99,13,0],[181,709,158,2,1],[227,729,214,8,2],[256,727,297,15,1],[294,751,340,-4,2],[333,791,369,2,1]])
 tier(820,[[190,816,178,-4,3],[239,786,208,0,2],[274,772,233,6,3],[318,780,264,12,0],[357,798,345,4,1],[399,804,407,10,2],[453,846,455,0,1]])
 for(const [x,v] of [[146,817],[381,841]]){
  const a=pt(x-9,v,0),b=pt(x+9,v,0),c=pt(x+12,v-1,29),d=pt(x-6,v-1,29)
  const back=new V(0,0,-24)
  quad(a,b,c,d,0x37455a,0x485971,0x8a8580,0x6a778c)
  quad(d,c,c.clone().add(back),d.clone().add(back),0xffd6a4,0xdcaf89,0x455574,0x69778a)
  quad(b,b.clone().add(back),c.clone().add(back),c,0x25354c)
  quad(a,d,d.clone().add(back),a.clone().add(back),0x4d6077)
 }
}
