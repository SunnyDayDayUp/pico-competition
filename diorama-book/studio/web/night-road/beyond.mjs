import {veil,fade} from './mist.mjs'
import * as T from 'three'

// Folded outcrops emerge from the water just below the binding.
export function beyond(group,pt,phase){
 const vertices=[],colors=[],V=T.Vector3,sections=[]
 let cursor=0
 function seal(start,end){
  sections.push({start,end,offset:cursor,count:vertices.length/3-cursor})
  cursor=vertices.length/3
 }
 let seed=94
 const rnd=()=> (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
 function face(a,b,c,tint,d){
  const color=new T.Color(tint)
  for(const p of d?[a,b,c,a,c,d]:[a,b,c]){
   vertices.push(...p);colors.push(...color)
  }
 }
 function rod(a,b,r,tint,end=r){
  const axis=b.clone().sub(a).normalize()
  const n=new V(0,0,1).cross(axis).normalize(),m=axis.clone().cross(n)
  let u,v
  for(let i=0;i<=5;i++){
   const dir=n.clone().multiplyScalar(Math.cos(i*1.257)).addScaledVector(m,Math.sin(i*1.257))
   const x=a.clone().addScaledVector(dir,r),y=b.clone().addScaledVector(dir,end)
   if(i)face(u,v,y,tint,x)
   u=x;v=y
  }
 }
 function cliff(x,v,h,w,lean,far=false){
  const count=22,ring=[]
  for(let i=0;i<count;i++){
   const a=i*Math.PI*2/count,r=.7+.36*rnd()
   ring.push([Math.cos(a)*r,Math.sin(a)*r,rnd(),rnd()])
  }
  let prev
  for(const f of [0,.28,.63,.88,1]){
   const row=ring.map(([dx,dz,k,j])=>{
    const r=w*(1-(far?.97:.79)*f+.09*rnd())
    return pt(x+dx*r+lean*f*f,v+dz*r*.55,-78+(h+78)*f-(1-j)*f*(far?43:15))
   })
   for(let i=0;i<count;i++){
    const j=(i+1)%count,[dx,dz,k]=ring[i]
    if(prev){
     const tint=new T.Color(far?0x205165:0x092139).lerp(new T.Color(far?0x508d90:0x358381),Math.min(1,Math.max(0,(k*.48+.32-dx*.34)*f)))
     face(prev[i],prev[j],row[j],tint,row[i])
     if((f===1 && dx<.1) || (dx<-.4 && k>.79))rod(row[i],f===1?row[j]:prev[i],.95,0xffce80)
    }
    if(f===1)face(row[i],row[j],pt(x+lean,v,h),0x25525c)
   }
   prev=row
  }
 }
 function pine(x,v,h,s){
  const p=(a,b,c=0)=>pt(x+a*s,v+c*s,h+b*s)
  let last=p(0,-12)
  for(let i=1;i<=5;i++){
   const a=i*i*.94,b=i*14,tip=p(a,b)
   rod(last,tip,(7-i)*s,0x10202a,(6-i)*s)
   last=tip
   for(const sign of [-1,1]){
    const span=sign*(55-i*6),joint=p(a+span*.45,b+10),end=p(a+span,b+13)
    rod(tip,joint,2.6*s,0x112631);rod(joint,end,2*s,0x112631,1)
    for(let j=0;j<9;j++){
     const mid=end.clone().add(new V((rnd()-.5)*46,rnd()*11,(rnd()-.5)*30).multiplyScalar(s))
     const top=mid.clone().add(new V(0,10*s,0))
     for(let k=0;k<7;k++){
      const edge=t=>mid.clone().add(new V(Math.sin(t*.898)*15,0,Math.cos(t*.898)*12).multiplyScalar(s))
      face(edge(k),edge(k+1),top,k>3?0x25565a:0x102e39)
      if(k===5)rod(top,edge(k),.68*s,0xffd494)
     }
    }
   }
  }
 }
 for(const [x,v,h,w,dx] of [[-135,347,174,140,-30],[-39,344,239,157,40],[1544,327,168,197,32],[1670,374,212,183,48],[1820,416,139,140,-46]])cliff(x,v,h,w,dx,true)
 seal(.015,.26)
 for(const [x,v,h,w,dx,s] of [[-97,524,172,139,14,1.1],[5,564,99,115,-21,.7],[-165,633,56,76,15,.64],[1571,565,177,150,0,0],[1666,557,136,94,4,1],[1514,613,83,94,-4,.5],[1632,665,28,79,8,.55],[-49,777,-29,62,-12,.36],[-92,772,-50,51,-18,0],[1518,488,42,110,15,.45]]){
  cliff(x,v,h,w,dx)
  if(s)pine(x+dx,v,h,s)
  const start=x<0?.20:.30
  seal(start,start+.24)
 }
 // A warm paper lantern pavilion with a curved hip roof.
 const p=(x,y,z)=>pt(1571,565,177).add(new V(x,y,z))
 for(const y of [0,6,11])for(const z of [-45,45]){
  rod(p(-69,y,z),p(69,y,z),4,0xba8655)
  face(p(-69,y,z),p(69,y,z),p(69,y,-z),0x564032,p(-69,y,-z))
 }
 for(const z of [-36,36]){
  for(const x of [-53,-24,24,53])rod(p(x,10,z),p(x,76,z),3.6,0x62362b)
  rod(p(-62,73,z),p(62,73,z),4,0xb47846)
  face(p(-49,13,z*.72),p(49,13,z*.72),p(49,71,z*.72),0xffdb82,p(-49,71,z*.72))
  for(let x=-48;x<=48;x+=8)rod(p(x,15,z*.76),p(x,69,z*.76),.95,0xa05a2b)
  for(const y of [24,56,62])rod(p(-50,y,z*.79),p(50,y,z*.79),1,0x91542a)
  for(const x of [-62,62])rod(p(x,68,z),p(x,50,z),5,0xffbe49)
 }
 for(let side=0;side<4;side++){
  const roof=(u,t)=>{
   const x=[u,1,-u,-1][side],z=[1,-u,-1,u][side]
   return p(x*(34+48*t),120-54*t+14*t*t+15*t*t*u**6,z*60*t)
  }
  for(let i=-18;i<18;i++)for(let j=0;j<6;j++){
   const a=i/18,b=(i+1)/18,t=j/6,q=(j+1)/6
   face(roof(a,t),roof(b,t),roof(b,q),i%2?0x18303d:0x284655,roof(a,q))
   if(j===5)rod(roof(a,q),roof(b,q),1.8,0xffc370)
   if(i===-18)rod(roof(a,t),roof(a,q),2.1,0xfcd396)
  }
 }
 rod(p(-42,120,0),p(42,120,0),3,0xe8b963)
 seal(.53,.72)
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
 geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 const paper=new T.MeshBasicMaterial({side:T.DoubleSide,vertexColors:true})
 paper.onBeforeCompile=shader=>{
  shader.vertexShader='varying vec3 fold;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfold=position;')
  shader.fragmentShader='varying vec3 fold;\n'+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   vec2 uv=vec2(fold.x+.4*fold.z,fold.y+.32*fold.x);
   float grain=fract(sin(dot(floor(uv*.5),vec2(31.73,57.83)))*4573.56);
   float ink=.5+.5*sin(uv.x*.056+sin(uv.y*.023)*2.+grain*.4);
   diffuseColor.rgb*=.7+.22*grain+.32*ink;
   diffuseColor.rgb+=vec3(.92,.61,.2)*step(.963,grain)*smoothstep(.85,1.,ink);
  `)
 }
 for(const part of sections){
  const g=new T.BufferGeometry()
  g.setAttribute('position',geo.attributes.position);g.setAttribute('color',geo.attributes.color)
  g.setDrawRange(part.offset,part.count)
  const mat=paper.clone()
  mat.onBeforeCompile=paper.onBeforeCompile
  veil(mat,'bank')
  part.mesh=new T.Mesh(g,mat);group.add(part.mesh)
 }
 // Dropping strands share the scene clock. The lip curves out before free fall.
 const falls=new T.ShaderMaterial({
  uniforms:{phase,veilAlpha:{value:1}},transparent:true,depthWrite:false,side:T.DoubleSide,
  vertexShader:`varying vec2 st;void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`uniform float phase,veilAlpha; varying vec2 st;
   void main(){
    float x=st.x*2.-1.,t=1.-st.y;
    float stream=sin(x*27.+sin(x*9.)+t*2.);
    float flash=.5+.5*sin(27.*sqrt(t)+3.*stream-phase*19.);
    float alpha=(1.-smoothstep(.5,1.,abs(x)))*(.55+.23*stream+.17*flash);
    gl_FragColor=vec4(.65+.34*flash,.93,1.,alpha*veilAlpha);
   }`
 })
 for(const [x,v,h,width] of [[-82,540,161,32],[-62,540,157,12],[1558,588,167,19],[1575,588,167,31]]){
  const sheet=new T.PlaneGeometry(1,1,8,32),pos=sheet.attributes.position
  for(let i=0;i<pos.count;i++){
   const t=.5-pos.getY(i)
   pos.setXYZ(i,...pt(x+pos.getX(i)*width*(1+t*t*.45),v+89*Math.sqrt(t),h-(h+76)*t))
  }
  const mat=falls.clone();mat.uniforms.phase=phase
  const mesh=new T.Mesh(sheet,mat)
  group.add(mesh)
  sections.push({mesh,start:x<0?.44:.56,end:x<0?.57:.73})
 }
 return progress=>{
  for(const {start,end,mesh} of sections){
   const f=T.MathUtils.smootherstep(progress,start,end)
   if(mesh.material.isShaderMaterial)mesh.material.uniforms.veilAlpha.value=f
   else fade(mesh,f)
  }
 }
}
