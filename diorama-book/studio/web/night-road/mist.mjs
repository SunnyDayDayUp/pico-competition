// Reveal the finished model through drifting patches of moonlight. Coverage
// stays depth-tested so the far side of a fold cannot shine through the front.
export function veil(material,kind,journey){
 const prior=material.onBeforeCompile,key=material.customProgramCacheKey()
 material.customProgramCacheKey=()=>key+'-veil-'+kind
 material.alphaToCoverage=true
 material.onBeforeCompile=(shader,renderer)=>{
  const gl=renderer.getContext()
  const samples=gl.getParameter(gl.SAMPLES)
  prior(shader)
  const timed=!!journey
  if(timed)shader.uniforms.mistClock=journey
  shader.vertexShader=`
   varying vec3 veilPoint;
   varying float veilAmount;
   ${timed?'attribute float arrival;uniform float mistClock;':''}
  `+shader.vertexShader.replace('#include <project_vertex>',`
   veilPoint=position;
   #ifdef USE_INSTANCING
    veilPoint=(instanceMatrix*vec4(position,1.)).xyz;
   #endif
   veilAmount=${timed?'smoothstep(arrival,arrival+'+(kind==='flowers'?'.094':'.25')+',mistClock)':'1.'};
   #include <project_vertex>`)
  shader.fragmentShader=`
   varying vec3 veilPoint;
   varying float veilAmount;
   float silkHash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
   }
   float silkNoise(vec2 p){
    vec2 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);
    return mix(mix(silkHash(a),silkHash(a+vec2(1,0)),b.x),
               mix(silkHash(a+vec2(0,1)),silkHash(a+vec2(1)),b.x),b.y);
   }
  `+shader.fragmentShader.replace('#include <alphatest_fragment>',`
   float mist=opacity*veilAmount;
   if(mist<=0.)discard;
   if(mist<1.){
    vec2 q=vec2(veilPoint.x+.31*veilPoint.z,veilPoint.y-.42*veilPoint.z)*vec2(.009,.018);
    float swirl=silkNoise(q*2.3+mist);
    float cloud=.68*silkNoise(q+swirl*.82)+.32*silkNoise(q*4.1+swirl);
    float density=smoothstep(.0,1.,mist+(cloud-.5)*1.7*mist*(1.-mist)*4.);
    float grain=fract(52.982*(fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))));
    ${samples>1?'diffuseColor.a=clamp(density+(grain-.5)/'+samples+'.0,0.,1.);':'if(grain>=density)discard;diffuseColor.a=1.;'}
    float light=(1.-density)*(1.-mist*.55);
    float gold=smoothstep(.90,.99,silkHash(floor(veilPoint.xy*.48)));
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.21,.67,.65),light*.88)
                    +vec3(1.,.64,.21)*gold*light*1.7;
   }
   #include <alphatest_fragment>`)
 }
}

export function fade(mesh,f){
 mesh.visible=f>0
 mesh.material.opacity=f
}
