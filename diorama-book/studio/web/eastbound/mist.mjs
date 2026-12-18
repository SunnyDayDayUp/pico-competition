import * as T from 'three'
export function courtyard(scene,desk,model,texture,halo){
 const end={value:0}

 // The far end of the tabletop can meet the sky inside the frame.
 const atmosphere=`vec3 skyColor(vec3 ray,float dusk){
   float h=smoothstep(-.39,.09,normalize(ray).y);
   vec3 col=mix(vec3(.59,.64,.69),vec3(.135,.18,.26),h);
   return mix(col,col*vec3(.065,.107,.18),dusk);
 }`
 const sky=new T.Mesh(new T.SphereGeometry(3.6,32,24),new T.ShaderMaterial({
   side:T.BackSide,depthWrite:false,uniforms:{end},
   vertexShader:`varying vec3 ray;void main(){ray=position-cameraPosition;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
   fragmentShader:`${atmosphere}
   uniform float end;varying vec3 ray;void main(){
   gl_FragColor=vec4(skyColor(ray,end),1.);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
   }`}))
 sky.renderOrder=-1;scene.add(sky)
 function soften(m,kind){
   m.fog=false
   m.onBeforeCompile=s=>{
    s.uniforms.dusk=end
    s.vertexShader='varying vec3 world;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n world=(modelMatrix*vec4(position,1.)).xyz;')
    s.fragmentShader=atmosphere+'varying vec3 world; uniform float dusk;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 mist=skyColor(world-cameraPosition,dusk);
      float veil=${kind};
      outgoingLight=mix(outgoingLight,mist,veil);
      #include <opaque_fragment>`)
   }
   m.customProgramCacheKey=()=>kind
 }
 desk.material.emissive.setRGB(.058,.082,.125)
 soften(desk.material,'smoothstep(.085,.327,-world.z)')
 model.traverse(o=>{
  if(!o.isMesh)return

  if(/(Apricot|Bloom|Bud|Leaf)$|Bloom[012]$/.test(o.name)){
   o.material=o.material.clone()
   if(o.name.endsWith('Leaf'))o.material.color.setRGB(.62,.55,.66)
   if(o.name.includes('Bloom'))o.material.color.setRGB(.88,.81,.74)
   o.material.flatShading=true
   o.material.roughness=1
   o.material.normalMap=null
   if(o.name.endsWith('Apricot')){
    o.material.map=null
    o.material.color.set(0x50372b)
   }
  }
  if(o.name.startsWith('远岫')){
   const i=Number(o.name.slice(-1))
   o.material.vertexColors=false
   o.material.color.set([0x536177,0x8792a4,0xb2bacc][i])
   soften(o.material,'mix(1.,'+(.22+i*.17).toFixed(2)+',smoothstep(.0,.18,world.y))')
   o.castShadow=o.receiveShadow=false
  }else if(o.name.startsWith('寒山')){
   soften(o.material,'.18+.76*(1.-smoothstep(.042,.215,world.y))')
   o.castShadow=o.receiveShadow=false
  }else if(/^(05|06|07)/.test(o.name)){
   o.material=o.material.clone()
   o.material.color.setRGB(.74,.82,.95)
   soften(o.material,'.13+.62*(1.-smoothstep(.034,.19,world.y))')
   o.castShadow=false
  }
 })
 const cloud=texture(c=>{
  for(let i=0;i<37;i++){
   const x=256+155*Math.sin(i*4.635),y=256+53*Math.cos(i*2.61),r=64+34*Math.cos(i)
   const g=c.createRadialGradient(x,y,0,x,y,r)
   g.addColorStop(0,'rgba(221,232,244,.36)');g.addColorStop(1,'rgba(186,201,218,0)')
   c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)
  }
 })
 const fog=[]
 for(let i=0;i<10;i++){
  const m=new T.SpriteMaterial({map:cloud,transparent:true,depthWrite:false,opacity:.57})
  const o=new T.Sprite(m);o.position.set((i%5-2)*.198,.101+.037*Math.sin(i*4.73),i<5?-.15:-.265)
  o.scale.set(.43,.123,1);scene.add(o);fog.push(o)
 }
 return t=>{
   end.value=.08+.48*T.MathUtils.smoothstep(t,8,32)
   fog.forEach((o,i)=>{o.position.x=(i%5-2)*.198+.049*Math.sin(i+t*.07);o.material.opacity=.52+.08*Math.sin(i+t*.28)})
 }
}
