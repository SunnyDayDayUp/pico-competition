import {veil} from './mist.mjs'
import * as T from 'three'

// The same slow gust passes through the paper blades and the drifting seed heads.
const gust=`
 float breeze(vec3 p,float phase){
   float wave=p.x*.009+p.z*.004;
   return .66*sin(phase*4.-wave)+.27*sin(phase*7.-wave*1.34+.8)
          +.12*sin(phase*11.-wave*1.72+p.y*.011);
 }
`
export function moonBreeze(scene,reeds,moon,renderer,camera,orbit){
 const alarm={value:0},phase={value:0},strength={value:1},journey={value:1}
 const mat=reeds.material,bind=mat.onBeforeCompile
 mat.customProgramCacheKey=()=> 'reed-paper-wind-v1'
 mat.onBeforeCompile=shader=>{
  bind(shader)
  Object.assign(shader.uniforms,{phase,strength,alarm})
  shader.vertexShader='uniform float phase,strength,alarm;\n'+gust+shader.vertexShader.replace('paperPos=position;',`
   paperPos=position;
   float h=max(0.,position.y-2.);
   float w=breeze(position,phase);
   float bend=strength*h*(.026+.00014*h)*w;
   vec2 delta=(position.xz-vec2(148.,440.))/vec2(170.,190.);
   float startle=alarm*exp(-dot(delta,delta))*smoothstep(0.,165.,h);
   transformed.x+=bend-85.*startle;
   transformed.y-=53.*startle;
   transformed.z+=.29*bend;
   transformed.y-=bend*(.18+.07*w);
  `)
 }
 veil(mat,'reeds',journey)
 const geometry=new T.BufferGeometry(),positions=[],seeds=[]
 let seed=713
 const rand=()=> (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
 for(let i=0;i<154;i++){
  positions.push(rand()*1540-850,0,rand()*1380-710)
  seeds.push(rand(),rand(),rand(),i%4===0?1:0)
 }
 geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3))
 geometry.setAttribute('seed',new T.Float32BufferAttribute(seeds,4))
 const pixel={value:1}
 const motes=new T.Points(geometry,new T.ShaderMaterial({
  transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  uniforms:{phase,pixel},
  vertexShader:gust+`
   uniform float phase,pixel;
   attribute vec4 seed;
   varying vec4 params;
   void main(){
    float cycle=fract(seed.x+phase/6.2831853);
    float a=seed.y*6.2831853;
    vec3 p=position;
    p.y=18.+(1.-cycle)*(520.+seed.z*350.)+sin(a+phase*5.)*9.;
    p.x+=cycle*181.+36.*sin(a+phase*2.)+12.*breeze(p,phase);
    p.z+=cos(a+phase*3.)*29.;
    float fade=smoothstep(0.,.1,cycle)*(1.-smoothstep(.77,1.,cycle));
    float blink=.63+.37*cos(a+phase*(3.+floor(seed.z*5.)));
    params=vec4(fade*blink,seed.w,seed.y,.55+.68*sin(phase*4.+a));
    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
    gl_PointSize=clamp(pixel*(10.+seed.z*18.+seed.w*7.),2.,84.);
   }`,
  fragmentShader:`
   varying vec4 params;
   void main(){
    vec2 p=gl_PointCoord*2.-1.;
    float a=params.w,c=cos(a),s=sin(a);
    vec2 q=mat2(c,s,-s,c)*p;
    float r=length(p);
    float light=exp(-r*r*6.)*.19+exp(-r*r*105.)*.95;
    float fluff=exp(-pow(abs(q.y+q.x*q.x*.31)*18.,2.)-q.x*q.x*5.)+.18*exp(-r*r*7.);
    vec3 ink=mix(vec3(1.,.70,.33),vec3(.64,.81,1.),smoothstep(.4,.57,params.z));
    ink=mix(ink,vec3(1.,.93,.82),params.y);
    gl_FragColor=vec4(ink,params.x*mix(light,fluff,params.y));
   }`
 }))
 motes.frustumCulled=false
 scene.add(motes)
 const glow=new T.Sprite(new T.ShaderMaterial({
  transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  uniforms:{phase},
  vertexShader:`varying vec2 uv0;void main(){uv0=uv;vec4 p=modelViewMatrix*vec4(0.,0.,0.,1.);p.xy+=position.xy*310.;gl_Position=projectionMatrix*p;}`,
  fragmentShader:`varying vec2 uv0;uniform float phase;void main(){vec2 p=uv0-.5;float d=dot(p,p);gl_FragColor=vec4(.53,.72,1.,exp(-d*20.)*(.21+.028*sin(phase*2.)));}`
 }))
 glow.position.copy(moon.position)
 glow.frustumCulled=false
 glow.visible=moon.visible
 scene.add(glow)
 return {
  alarm(value){alarm.value=value},
  reveal(p){journey.value=p},
  set(time,level=1){
   strength.value=motes.visible?level:0
   phase.value=time*Math.PI/11
   pixel.value=renderer.domElement.height*camera.projectionMatrix.elements[5]/(2*camera.position.distanceTo(orbit.target))
  },
  enable(on){strength.value=Number(on);motes.visible=on;glow.visible=on&&moon.visible}
 }
}
