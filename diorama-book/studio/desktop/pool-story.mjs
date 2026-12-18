import * as T from 'three';

const smooth=T.MathUtils.smoothstep;
// Time, x/y/z, apparent size, visibility. All poses are evaluated absolutely
// so scrubbing backward through the blink or the ending is deterministic.
const track=[
  [0,76,110,-93,.59,0],[1.6,86,104,-76,.68,.88],
  [3,105,97,-55,.76,.36],[4,118,91,-41,.84,1],
  [5.8,105,93,-53,.72,.62],[7,106,87,-35,.77,.76],
  [8.3,119,79,-11,.84,.47],[9.6,131,72,14,.91,.97],
  [11,123,79,40,.96,1],[12.6,112,62,68,1,.91],
  [15,114,55,87,1,1]
];

// Ease only at reversals. A shared tangent across adjacent keys avoids
// stopping and accelerating again at each step through the trees.
function slope(i,k){
  if(i===0||i===track.length-1)return 0;
  const a=track[i-1],b=track[i],c=track[i+1];
  const left=(b[k]-a[k])/(b[0]-a[0]),right=(c[k]-b[k])/(c[0]-b[0]);
  return left*right>0?2*left*right/(left+right):0;
}

export function gazeAt(t){
  let i=1;
  while(i<track.length-1&&track[i][0]<t)i++;
  const a=track[i-1],b=track[i],dt=b[0]-a[0];
  const u=T.MathUtils.clamp((t-a[0])/dt,0,1);
  let [,x,y,z,size,light]=a.map((v,k)=>
    T.MathUtils.lerp(v,b[k],u*u*(3-2*u))+
    dt*u*(1-u)*((1-u)*slope(i-1,k)-u*slope(i,k)));
  const bow=smooth(t,20,23)-smooth(t,29,32);
  y+=.29*Math.sin(t*2.2)-1.2*bow;
  x-=.7*bow;
  const blink=1-smooth(t,18.65,18.94)+smooth(t,19.26,19.71);
  const end=1-smooth(t,34.5,38.6);
  return {x,y,z,size,light:light*end,open:blink*end};
}

export function poolStory(scene,cam,mirror,time){
  // The reflection camera is a clone. Exclude the eyes from it explicitly.
  cam.layers.enable(1);
  mirror.getReflectionCamera(cam).layers.disable(1);
  const eyes=new T.Mesh(new T.PlaneGeometry(39,17),new T.ShaderMaterial({
    uniforms:{intensity:{value:1},lid:{value:1}},
    transparent:true,depthWrite:false,
    vertexShader:`varying vec2 p;void main(){
      p=position.xy;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
    fragmentShader:`uniform float intensity,lid;varying vec2 p;
      void main(){
        vec2 q=vec2(abs(p.x)-7.,p.y);
        q.y-=.21*q.x;
        float r=length(q*vec2(.24,.49));
        float almond=abs(q.y)/(1.58*max(lid,.01))+pow(abs(q.x)*.255,1.65);
        float edge=1.-smoothstep(.69,1.19,almond);
        float pupil=1.-.85*(1.-smoothstep(.19,.63,abs(q.x)));
        float glow=exp(-.94*r*r)*lid;
        vec3 c=vec3(.115,.001,.002)*glow+vec3(.41,.005,.002)*edge*pupil;
        float dim=1.-smoothstep(.2,1.,length(p/vec2(19.,8.)));
        gl_FragColor=vec4(c*intensity,max(.79*dim,edge)*intensity);
        #include <colorspace_fragment>
      }`
  }));
  eyes.name='石隙 · 暗红双眼';eyes.layers.set(1);
  eyes.rotation.x=-.32;
  scene.add(eyes);
  const grasses=reedBanks(scene,time);
  return t=>{
    const g=gazeAt(t);
    eyes.position.set(g.x,g.y,g.z);
    eyes.scale.setScalar(g.size);
    eyes.visible=g.light>.001&&g.open>.001;
    eyes.material.uniforms.lid.value=g.open;
    eyes.material.uniforms.intensity.value=g.light;
    grasses.visible=t>32;
  };
}

// Curved blades and silver plume filaments emerge from back to front.
function reedBanks(scene,time){
  const pos=[],colors=[],phase=[],index=[];
  let seed=732;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  function ribbon(x,z,y,h,lean,depth,w,start,col,plume){
    const base=pos.length/3;
    for(let k=0;k<=10;k++){
      const v=k/10,bend=v*v,half=w*(plume?Math.sin(Math.PI*v)**.68:1-v);
      const cx=x+lean*bend,cy=y+h*v,cz=z+depth*bend;
      for(const side of [-1,1]){
        pos.push(cx+side*half,cy,cz+.32*side*half);
        colors.push(...col);phase.push(start,v,plume?1:0);
      }
      const a=base+2*k;
      if(k)index.push(a-2,a-1,a,a,a-1,a+1);
    }
  }
  for(let i=0;i<410;i++){
    const side=i%2?1:-1,z=rand()*225-114,x=side*((z<-55?62:107)+rand()*(z<-55?150:105));
    const y=36,h=52+rand()*46+.24*(120-z),start=32.1+(z+114)*.025+rand()*1.9;
    const lean=-side*(7+rand()*31),depth=rand()*23-11;
    for(let j=0;j<4;j++){
      const shade=.26+rand()*.7;
      ribbon(x,z,y,h*(.42+rand()*.58),lean+rand()*62-31,depth,1+rand()*1.7,start,
        [.036*shade,.105*shade,.116*shade],false);
    }
    if(i%3===0){
      ribbon(x,z,y,h,lean,depth,.94,start,[.16,.22,.2],false);
      for(let j=0;j<8;j++){
        const u=.78+j*.029;
        ribbon(x+lean*u*u,z+depth*u*u,y+h*u,10+rand()*12,lean*.35+rand()*10-5,
          depth*.29,.65+rand()*.67,start,[.31,.37,.36],true);
      }
    }
  }
  const geo=new T.BufferGeometry();
  for(const [name,data] of [['position',pos],['color',colors],['phase',phase]])
    geo.setAttribute(name,new T.Float32BufferAttribute(data,3));
  geo.setIndex(index);
  const grass=new T.Mesh(geo,new T.ShaderMaterial({
    uniforms:{t:time},side:T.DoubleSide,vertexColors:true,
    vertexShader:`attribute vec3 phase;uniform float t;varying vec3 tone;
      void main(){
        float rise=smoothstep(phase.x,phase.x+3.1,t);
        vec3 q=position;
        float wind=sin(.039*q.z+1.6*t)+.4*sin(.069*q.x+3.*t);
        q.x+=wind*7.*pow(max(0.,(q.y-36.)/130.),2.);
        q.y=35.+(q.y-35.)*rise;
        tone=color*(.31+.66*phase.y+.25*phase.z)*rise;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.);
      }`,
    fragmentShader:`varying vec3 tone;void main(){
      gl_FragColor=vec4(tone,1.);
      #include <colorspace_fragment>
    }`
  }));
  grass.name='归寂 · 商於芒草';scene.add(grass);return grass;
}
