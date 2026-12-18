import * as T from 'three'

// Pigment and snow share the paper's lighting, creases and cast shadows.
export function frost(o){
 const roof=/筒瓦|正脊|垂脊|望板/.test(o.name)
 const court=/^(52|61)/.test(o.name)
 if(!roof&&!court&&!/苍松|雪石|岸石|石拱桥|曲岸|疏林|石础|折纸叶|芦花|石砌/.test(o.name))return
 const m=o.material=o.material.clone()
 const crag=o.name.includes("雪石")
 const amount=roof ? .78 : court ? .64 : .89
 m.customProgramCacheKey=()=>'winter'+amount+crag
 m.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 snowP; varying float slope;\n'+s.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   snowP=(modelMatrix*vec4(position,1.)).xyz;
   slope=(transformedNormal*mat3(viewMatrix)).y/length(transformedNormal);
  `)
  s.fragmentShader='varying vec3 snowP; varying float slope;\n'+s.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   vec3 w=snowP*1000.;
   float wind=.12*sin(dot(w,vec3(.16,.13,.08)))+.09*cos(w.z*.58+.15*w.x)+.045*sin(w.x*2.1+w.z);
   // The tiled roof contains strips with reversed vertex normals.
   float upness=${roof ? 'abs(normalize(cross(dFdx(w),dFdy(w))).y)' : 'slope'};
   ${crag ? 'wind=.035*sin(w.x*.2+sin(w.z*.13))+.027*sin(w.y*.19+w.z*.2);upness-=.13;' : ''}
   float cover=smoothstep(.32,.84,upness+wind)*${amount};
   float gray=dot(diffuseColor.rgb,vec3(.29,.59,.12));
   vec3 slate=mix(diffuseColor.rgb,gray*vec3(.78,.88,1.),.73);
   ${crag ? `
    float seam=w.y+.16*w.x+2.4*sin(w.z*.17+w.x*.06)+.6*sin(.31*w.x);
    float ridge=1.-smoothstep(.13,.64,abs(mod(seam,16.)-8.));
    slate+=vec3(.16,.17,.18)*ridge*smoothstep(.3,.79,sin(.22*w.z+.18*w.x+.08*w.y));
   ` : ''}
   vec3 snow=vec3(.79,.875,.96)*(.9+wind*.3);
   diffuseColor.rgb=mix(slate,snow,cover);
  `)
 }
}

export function snowfall(scene){
 let seed=186
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 const data=[]
 for(let i=0;i<2100;i++)data.push(rand(),rand(),rand())
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.Float32BufferAttribute(data,3))
 const clock={value:0}
 const snow=new T.Points(geometry,new T.ShaderMaterial({
  transparent:true,depthWrite:false,uniforms:{clock},
  vertexShader:`uniform float clock;varying float alpha;
   void main(){
    float t=clock;
    float seed=position.z*234.;
    float h=fract(position.y-t*(.082+.041*position.z));
    float x=fract(position.x-.022*t+.012*sin(seed+t*1.45)+.016*sin(t*.6+h*2.));
    vec3 p=vec3((x-.5)*1.23,.033+.535*h,position.z*.86-.565+.009*cos(t+seed));
    vec4 mv=modelViewMatrix*vec4(p,1.);
    gl_Position=projectionMatrix*mv;
    float k=fract(seed*17.);
    gl_PointSize=clamp((1.55+3.45*k*k)/max(.1,-mv.z),1.1,8.);
    alpha=(.38+.58*k)*smoothstep(.0,.06,h)*(1.-smoothstep(.92,1.,h))*smoothstep(.055,.22,-mv.z);
    // Shelter the inside of the hall and the pavilion.
    if(p.z<.012&&p.z>-.112&&p.x>-.214&&p.x<-.04&&p.y<.177)alpha=0.;
    if(abs(p.x-.291)<.037&&abs(p.z+.112)<.04&&p.y<.096)alpha=0.;
   }`,
  fragmentShader:`varying float alpha;void main(){
   vec2 q=gl_PointCoord-.5;
   float r=length(vec2(q.x-.29*q.y,q.y*.82));
   gl_FragColor=vec4(.94,.97,1.,alpha*(1.-smoothstep(.09,.49,r)));
  }`
 }))
 snow.frustumCulled=false;snow.name='寒汀·风雪'
 scene.add(snow)
 return t=>{clock.value=t}
}
