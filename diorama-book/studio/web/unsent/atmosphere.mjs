import * as T from 'three'
export function courtyard(scene,desk,model,texture,halo){
 const end={value:0}
 const day=new T.Color(0xa6bbca),night=new T.Color(0x374d61)
 const sky=new T.Mesh(new T.SphereGeometry(3.6,32,24),new T.ShaderMaterial({
   side:T.BackSide,depthWrite:false,uniforms:{end},
   vertexShader:`varying vec3 ray;void main(){ray=position-cameraPosition;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
   fragmentShader:`uniform float end;varying vec3 ray;void main(){
   float h=smoothstep(-.06,.18,normalize(ray).y);
   vec3 col=mix(vec3(.44,.53,.58),vec3(.095,.177,.275),h);
   gl_FragColor=vec4(mix(col,col*.18,end),1.);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
   }`}))
 sky.renderOrder=-1;scene.add(sky)
 function soften(m,kind){
   m.fog=false
   m.onBeforeCompile=s=>{
    s.uniforms.dusk=end
    s.vertexShader='varying vec3 world;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n world=(modelMatrix*vec4(position,1.)).xyz;')
    s.fragmentShader='varying vec3 world; uniform float dusk;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 mist=mix(vec3(.44,.53,.58),vec3(.079,.095,.104),dusk);
      float veil=${kind};
      outgoingLight=mix(outgoingLight,mist,veil);
      #include <opaque_fragment>`)
   }
   m.customProgramCacheKey=()=>kind
 }
 soften(desk.material,'smoothstep(.085,.327,-world.z)')
 model.traverse(o=>{
  if(!o.isMesh)return
  if(o.name.startsWith('远岫')){
   const i=Number(o.name.slice(-1))
   soften(o.material,'mix(1.,'+(.22+i*.17).toFixed(2)+',smoothstep(.0,.18,world.y))')
   o.castShadow=o.receiveShadow=false
  }else if(o.name.startsWith('远楼')){
   o.material=o.material.clone()
   soften(o.material,'.16+.49*(1.-smoothstep(.065,.20,world.y))')
   o.castShadow=false
  }
 })
 const cloud=texture(c=>{
  for(let i=0;i<37;i++){
   const x=256+155*Math.sin(i*4.635),y=256+53*Math.cos(i*2.61),r=64+34*Math.cos(i)
   const g=c.createRadialGradient(x,y,0,x,y,r)
   g.addColorStop(0,'rgba(227,237,246,.36)');g.addColorStop(1,'rgba(218,226,239,0)')
   c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)
  }
 })
 const fog=[]
 for(let i=0;i<10;i++){
  const m=new T.SpriteMaterial({map:cloud,transparent:true,depthWrite:false,opacity:.57})
  const o=new T.Sprite(m);o.position.set((i%5-2)*.198,.101+.037*Math.sin(i*4.73),i<5?-.293:-.395)
  o.scale.set(.43,.123,1);scene.add(o);fog.push(o)
 }
 const lights=[]
 for(const s of [-1,1])for(const [x,y,z,r] of [[.274,.069,.044,.089],[.211,.057,.113,.049]]){
  lights.push(halo(s*x,y,z+.006,r))
 }
 return (t,f)=>{
  end.value=f;scene.background.copy(day).lerp(night,f)
  fog.forEach((o,i)=>{o.position.x=(i%5-2)*.198+.028*Math.sin(i+t*.09);o.material.color.setScalar(1-.82*f)})
  lights.forEach(o=>o.material.opacity=.76-.42*f)
 }
}
