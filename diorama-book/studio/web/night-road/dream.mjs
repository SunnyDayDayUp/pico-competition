import {beyond} from './beyond.mjs'
import * as T from 'three'

const wash=`
float fleck(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float inkNoise(vec2 p){
 vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(fleck(i),fleck(i+vec2(1,0)),f.x),
            mix(fleck(i+vec2(0,1)),fleck(i+vec2(1,1)),f.x),f.y);
}
float wash(vec2 p){
 mat2 r=mat2(1.71,1.29,-1.29,1.71);
 return .55*inkNoise(p)+.26*inkNoise(r*p)+.13*inkNoise(r*r*p)+.06*inkNoise(r*r*r*p);
}`
const sky=`
 vec2 st=paperPos.xz*vec2(.002,.001);
 float n=wash(st*2.+wash(st*3.));
 float band=exp(-pow(abs(st.y+1.09+.21*sin(st.x*2.)+.46*n)*4.,2.));
 float dust=wash(st*vec2(13.,25.)+n*5.);
 vec3 night=mix(vec3(.0013,.005,.011),vec3(.008,.039,.047),n*n);
 night+=vec3(.025,.122,.14)*band*pow(dust,2.7);
 vec2 cell=paperPos.xz*vec2(.051,.023);
 float star=fleck(floor(cell));
 float radius=length(fract(cell)-.2-.6*vec2(fleck(floor(cell)+5.),fleck(floor(cell)+17.)));
 float shimmer=.72+.28*sin(star*951.+phase*3.);
 night+=vec3(1.,.83,.44)*step(.935,star)*shimmer*(exp(-radius*radius*430.)+.046*exp(-radius*radius*19.));
 float water=smoothstep(-170.,360.,paperPos.z);
 float waves=wash(paperPos.xz*vec2(.009,.083)+vec2(sin(phase),cos(phase)));
 float reflection=exp(-pow(abs(paperPos.x-803.+(waves-.5)*124.)*.013,2.));
 night=mix(night,vec3(.006,.043,.061)*(.3+waves*waves*4.),water*.82);
 night+=water*(vec3(.055,.17,.16)+reflection*vec3(1.5,.8,.21))*smoothstep(.61,.85,waves);
 diffuseColor.rgb=night;
`
const surface=`
 vec3 orig=diffuseColor.rgb;
 float l=dot(orig,vec3(.23,.67,.1));
 vec2 uvInk=vec2(paperPos.x+.24*paperPos.z,paperPos.y+.5*paperPos.z);
 float patina=wash(uvInk*.017);
 float jade=smoothstep(.26,.8,patina+.11*sin(paperPos.x*.034+paperPos.y*.02));
 vec3 deep=vec3(.003,.016,.028);
 vec3 blue=mix(vec3(.024,.133,.205),vec3(.048,.285,.244),jade);
 vec3 pale=mix(vec3(.35,.62,.65),vec3(.51,.78,.62),jade);
 vec3 stone=mix(deep,blue,clamp(l*6.,0.,1.));
 stone=mix(stone,pale,smoothstep(.13,.58,l));
 stone*=.82+.30*patina+.13*inkNoise(uvInk*.41);
 float gold=smoothstep(.015,.19,orig.r-orig.b);
 stone=mix(stone,vec3(1.,.69,.23),gold);
 vec3 ink=mix(orig,stone,grade);
 float glitter=step(.85,fleck(floor(uvInk*.68)))*smoothstep(.65,.83,wash(uvInk*.064+4.*patina));
 ink+=vec3(1.,.69,.22)*glitter*(.55+.45*sin(phase*3.+paperPos.x*.24))*foil;
 float halo=length((paperPos-lantern)*vec3(1.,1.15,1.));
 float fire=exp(-halo*halo/15500.)*(.91+.07*sin(phase*9.)+.03*sin(phase*17.));
 diffuseColor.rgb=ink+fire*vec3(.76,.29,.064);
`
export function dream(scene,moon,pt){
 const phase={value:0},boost={value:1},lantern={value:new T.Vector3(0,-9999,0)}
 const grades={'层峦与折脊':.93,'靛青纸地':.81,'书沿叠岩':.88,'苍松与扇针':.68,'山间松林':.82,'芒草与地被':.43,'驿道':.07,'线装封底与毛边纸叠':.05,'胡桃木案':1}
 for(const mesh of scene.children){
  const grade=grades[mesh.name]
  if(!grade)continue
  const mat=mesh.material,prior=mat.onBeforeCompile,isSky=mesh.name==='胡桃木案'
  mat.customProgramCacheKey=()=>mesh.name
  mat.onBeforeCompile=shader=>{
   prior(shader)
   Object.assign(shader.uniforms,{phase,boost,lantern,grade:{value:grade},foil:{value:grade>.5?1.5:.28}})
   shader.fragmentShader=wash+'\nuniform float phase,boost,grade,foil;uniform vec3 lantern;\n'+shader.fragmentShader
   shader.fragmentShader=shader.fragmentShader.replace('#include <alphamap_fragment>',`
    if(boost>.5){${isSky?sky:surface}}
    #include <alphamap_fragment>`)
  }
 }
 const atmosphere=new T.Group()
 scene.add(atmosphere)
 const banks=beyond(atmosphere,pt,phase),journey={value:1}
 // Volumes of translucent vapour at different book depths. Terrain and actors occlude each layer.
 const clouds=[
  [765,206,43,1200,142,.56],[448,283,71,700,88,.54],[981,311,90,786,103,.53],
  [786,402,69,725,122,.73],[416,414,62,590,88,.47],[1032,503,76,816,153,.67],
  [649,524,45,751,145,.61],[314,569,48,368,95,.46],[836,613,37,671,91,.41],
  [-39,474,105,605,154,.83],[1604,458,96,644,153,.84],
  [-105,704,-38,443,173,1.],[1572,722,-38,538,121,.92],
  [432,747,16,509,49,.27],[1193,763,22,507,52,.23]
 ]
 const veils=[]
 clouds.push([210,714,325,660,398,.7,.245],[-65,595,126,470,253,.62,.32],
  [1580,635,223,467,201,.71,.62],[1080,808,148,935,268,.68,.755],
  [315,852,76,696,175,.56,.7])
 const plane=new T.PlaneGeometry(1,1)
 clouds.forEach(([x,v,y,w,h,opacity,peak],i)=>{
  const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,
   uniforms:{phase,opacity:{value:opacity},index:{value:i*5.73}},
   vertexShader:`varying vec2 pos;void main(){pos=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
   fragmentShader:wash+`
    varying vec2 pos;uniform float phase,opacity,index;
    void main(){
     vec2 p=pos*2.-1.;
     vec2 uv=pos*vec2(5.7,2.)+index+vec2(.34*sin(phase+index),.14*cos(phase*2.+index));
     float curl=wash(uv*1.6+wash(uv*1.9));
     float ink=wash(uv+curl*1.4);
     p.y+=(curl-.5)*.95;
     float fade=(1.-smoothstep(.36,1.,abs(p.x)))*(1.-smoothstep(.03,.92,abs(p.y)));
     float density=smoothstep(.16,.87,ink*.66+curl*.34);
     vec3 mist=mix(vec3(.37,.67,.72),vec3(1.,.97,.81),density);
     gl_FragColor=vec4(mist,opacity*density*fade);
    }`
  })
  const layer=new T.Mesh(plane,mat)
  layer.position.copy(pt(x,v,y));layer.scale.set(w,h,1);layer.rotation.x=-.72
  if(peak)veils.push({layer,peak,opacity})
  atmosphere.add(layer)
 })
 // Golden pollen concentrates near the folded rock and grass edges, with a few larger soft motes.
 let seed=1485
 const rand=()=> (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
 const dots=[]
 for(const [x,v,h,w] of [[189,797,106,245],[339,821,46,206],[1165,801,67,355],[904,734,131,290],[370,415,116,352],[884,460,125,404],[1216,375,143,328]]){
  for(let i=0;i<93;i++){
   const u=rand()-.5
   dots.push(...pt(x+u*w,v+rand()*25,h*(.3+.39*Math.cos(u*5)+.45*rand())+23*rand()))
  }
 }
 const glints=new T.BufferGeometry()
 glints.setAttribute('position',new T.Float32BufferAttribute(dots,3))
 const pollen=new T.Points(glints,new T.ShaderMaterial({
  uniforms:{phase,journey},transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  vertexShader:`uniform float phase,journey;varying float pulse;
   void main(){
    float f=fract(position.x*.157+position.z*.85);
    float a=phase*2.+position.x*.25;
    vec3 p=position+vec3(8.*sin(a),6.*cos(a*1.5),4.*sin(a));
    pulse=(.44+.43*sin(a*1.5))*(.42+.58*f);
    pulse*=smoothstep(.12,.95,journey);
    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
    gl_PointSize=3.+13.*f*f*f;
   }`,
  fragmentShader:`varying float pulse;void main(){
   vec2 p=gl_PointCoord-.5;float r=dot(p,p);
   gl_FragColor=vec4(1.,.76,.32,pulse*(exp(-r*148.)+.21*exp(-r*19.)));
  }`
 }))
 atmosphere.add(pollen)
 return {
  reveal(p){
   journey.value=p;banks(p)
   for(const {layer,peak,opacity} of veils){
    const f=1-T.MathUtils.smootherstep(Math.abs(p-peak),0,.175)
    layer.visible=f>0
    layer.material.uniforms.opacity.value=opacity*f
   }
  },
  set(time,lamp,visible){
   phase.value=time*Math.PI/11
   if(visible&&lamp)lamp.getWorldPosition(lantern.value)
   else lantern.value.set(0,-9999,0)
  },
  enable(on){boost.value=+on;atmosphere.visible=on}
 }
}
