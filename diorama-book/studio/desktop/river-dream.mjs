import {Reflector} from 'three/addons/objects/Reflector.js';
import * as T from 'three';
import {lightMist} from './pool-mist.mjs';

// In the river preview only, wash the paper models in the same mineral blues
// as the grove. Retain pigment variation, skin tones and the earthen lamp.
export function moonlight(scene,model){
  scene.children.forEach(l=>{
    if(l.isHemisphereLight){l.color.set(0xc3eaff);l.groundColor.set(0x526d91);l.intensity=1.19}
    if(l.isDirectionalLight){
      l.color.set(l.castShadow?0xbceaff:0x8fcde5);
      l.intensity=l.castShadow?2.25:1.02;
    }
  });
  model.traverse(o=>{
    if(!o.isMesh)return;
    const id=parseInt(o.name,10);
    if(id===12){
      o.material=o.material.clone();
      o.material.emissive.set(0xffecb0);
      const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
      const c=canvas.getContext('2d'),g=c.createRadialGradient(64,64,0,64,64,64);
      g.addColorStop(0,'#ffe7a799');g.addColorStop(.24,'#bee8ff44');g.addColorStop(1,'#b1dcff00');
      c.fillStyle=g;c.fillRect(0,0,128,128);
      const aura=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(canvas),transparent:true,depthWrite:false,blending:T.AdditiveBlending}));
      aura.position.set(.017,.194,-.138);aura.scale.setScalar(.154);scene.add(aura);
      return;
    }
    if(id>=73||o.name.includes('火芯'))return;
    const m=o.material=o.material.clone();
    const tint=(id===71||id===87) ? .53 : id<=2 ? .38 : .94;
    m.customProgramCacheKey=()=>'river-wash-'+tint;
    m.onBeforeCompile=s=>{
      s.uniforms.tonalWash={value:tint};
      s.fragmentShader='uniform float tonalWash;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
        float density=dot(outgoingLight,vec3(.25,.62,.13));
        vec3 pigment=density*vec3(.37,.89,1.04)+vec3(.002,.009,.016);
        outgoingLight=mix(outgoingLight,pigment,tonalWash);
        #include <opaque_fragment>`);
    };
  });
}

// Use the very same layered rock mesh and relief shader at the book's cut edges.
export function shoals(group,rocks){
  const sample=new T.BufferGeometry();
  // First non-indexed icosahedral rock, detail level 5.
  const count=20*3*6*6;
  for(const [key,a] of Object.entries(rocks.geometry.attributes))
    sample.setAttribute(key,new T.BufferAttribute(a.array.slice(0,count*a.itemSize),a.itemSize));
  sample.center();sample.computeBoundingBox();
  const size=sample.boundingBox.getSize(new T.Vector3());
  sample.scale(2/size.x,2/size.y,2/size.z);
  const ledges=new T.InstancedMesh(sample,rocks.material,96);
  const obj=new T.Object3D();
  let n=0;
  function crag(x,y,z,w,h,d){
    obj.position.set(x,y,z);obj.rotation.set(.12*Math.sin(n),n*2.4,.16*Math.cos(n));
    obj.scale.set(w,h,d);obj.updateMatrix();ledges.setMatrixAt(n++,obj.matrix);
  }
  for(const side of [-1,1]){
    for(let j=0;j<15;j++){
      const k=j/14,reach=Math.sin(k*Math.PI);
      const x=side*(228+reach*43+11*Math.sin(j*3.1))-12,z=-155+j*17;
      const h=(1-k)*37+8+14*Math.cos(j*2.4)**2;
      crag(x,7,z,36,h+5,34);
      crag(x+side*19,-13,z+8,26,13+12*reach,30);
    }
    for(let j=0;j<10;j++){
      const x=side*(78+j*16)-18,z=91+10*Math.sin(j*3.24+side);
      crag(x,29,z,23+5*Math.sin(j),9+11*(j/9)+5*Math.sin(j*2),19);
      if(j>4)crag(x,23,z+17,19,10+6*Math.cos(j),14);
    }
  }
  // A shelf under the western tree and a smaller ledge under the eastern sapling.
  crag(-293,20,-89,39,23,41);
  crag(-308,11,-55,27,22,32);
  crag(-281,22,-31,24,18,32);
  crag(206,28,78,25,19,24);
  crag(228,22,63,22,18,31);
  ledges.count=n;ledges.name='书外 · 叠石';group.add(ledges);
}

export function dream(bank,time,mirror){
  const sky=new T.Group();bank.add(sky);lightMist(sky,time);
  for(const o of sky.children){
    const m=o.material;
    if(o.name==='青黛星夜'){
      // Keep the story's 3D waning moon instead of a second disc on the sky.
      m.fragmentShader=m.fragmentShader.replace('float d=length(m);','float d=2.;');
    }else if(o.name==='林间斜光'){
      m.fragmentShader=m.fragmentShader.replaceAll('cameraPosition-p','cameraPosition*1000.-p').replace('.97,.82,.56','.47,.82,.99');
    }else if(o.isPoints){
      m.vertexShader=m.vertexShader.replace('12300./-mv.z','11./-mv.z');
      o.scale.x=1.82;
    }else if(o.name==='溪烟'){
      o.scale.x=1.48;
      if(o.position.y<75)o.position.y-=11;
      if(o.position.x===-1){
        for(const side of [-1,1]){
          const cloud=o.clone();
          cloud.position.set(side*217,-8,138);
          cloud.scale.set(.85,.64,1);
          cloud.rotation.z=side*.11;
          bank.add(cloud);
        }
      }
    }
  }
  // A shallow lip turns into a free-falling sheet, accelerating under gravity.
  const g=new T.PlaneGeometry(1,1,72,40),p=g.attributes.position;
  for(let i=0;i<p.count;i++){
    const u=p.getX(i),v=.5-p.getY(i),f=Math.max(0,(v-.34)/.66);
    const curl=Math.sin(36*u)+.42*Math.sin(108*u);
    p.setXYZ(i,-34+u*(57+11*f)+4*f*f,36.9-69*f*f+.51*curl,
      106+Math.min(1,v/.34)*26+f*20+curl*(1+f)+3*Math.cos(u*7));
  }
  // Feather the lip where the upper mirror meets the falling water.
  const source=bank.getObjectByName('叠瀑 65').material;
  const sheet=new T.ShaderMaterial({
    uniforms:source.uniforms,vertexShader:source.vertexShader,
    fragmentShader:source.fragmentShader.replace('#include <colorspace_fragment>',`
      float rim=min(u,1.-u)+.014*flow;
      // Roll off white crests on the foreground fall only.
      vec3 water=gl_FragColor.rgb;
      gl_FragColor.rgb=water*vec3(.56,.69,.74)/(1.+2.6*water);
      gl_FragColor.a=.86*smoothstep(.0,.24,st.y)*smoothstep(.0,.13,rim)
                     *(1.-smoothstep(.89,1.,st.y)*.85);
      #include <colorspace_fragment>`),
    transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true
  });
  const curtain=new T.Mesh(g,sheet);
  curtain.renderOrder=1;
  curtain.name='书外 · 悬泉';bank.add(curtain);
  // A widening drift of spray connects the falling sheet to the lower pool.
  const drops=new T.BufferGeometry(),coords=[];
  for(let i=0;i<245;i++)coords.push(Math.sin(i*16.858)*25,i/245,Math.sin(i*13.2)*8);
  drops.setAttribute('position',new T.Float32BufferAttribute(coords,3));
  const spray=new T.Points(drops,new T.ShaderMaterial({
    uniforms:{t:time},transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    vertexShader:`uniform float t;varying float a;
      void main(){
        float k=fract(position.y*71.+t*(.6+.55*position.y));
        vec3 q=vec3(-34.+position.x*(1.+1.3*k*k),-29.+k*(1.-k)*(32.+position.y*76.),149.+position.z+k*22.);
        vec4 mv=modelViewMatrix*vec4(q,1.);
        gl_Position=projectionMatrix*mv;gl_PointSize=clamp((2.+6.*position.y)/-mv.z,1.,13.);
        a=.19*(1.-k);
      }`,
    fragmentShader:`varying float a;void main(){
      float r=length(gl_PointCoord-.5);
      gl_FragColor=vec4(.59,.88,1.,a*(exp(-r*r*52.)+.28*exp(-r*r*14.)));
    }`
  }));
  spray.frustumCulled=false;spray.renderOrder=2;bank.add(spray);
  // Each level has its own reflection plane but shares the painted bed,
  // wave field and clock. Exclude the other plane during reflection passes.
  const lake=new Reflector(new T.PlaneGeometry(498,182),{
    textureWidth:512,textureHeight:256,multisample:0,clipBias:.001
  });
  lake.name='书外 · 溪潭';lake.rotation.x=-Math.PI/2;lake.position.set(-34,-29,163);
  const m=lake.material,upper=mirror.material;
  for(const key of ['ink','t','storyTime'])m.uniforms[key]=upper.uniforms[key];
  m.transparent=true;m.depthWrite=false;
  m.vertexShader=upper.vertexShader.replace(/p=position.xy[^;]*;/,'p=position.xy;');
  m.fragmentShader=upper.fragmentShader
    .replace('vec3(p.x,36.6,72.-p.y)','vec3(p.x-22.,-28.4,194.-p.y)')
    .replace('vec2(4.,32.)','vec2(0.,-9.)')
    .replace('#include <tonemapping_fragment>', `
      float shore=length(p/vec2(245.,90.))+.02*wave;
      gl_FragColor.a=.65*(1.-smoothstep(.36,1.,shore));
      #include <tonemapping_fragment>`);
  for(const [pool,other] of [[mirror,lake],[lake,mirror]]){
    const reflect=pool.onBeforeRender;
    pool.onBeforeRender=function(...args){
      const visible=other.visible;
      other.visible=false;
      try{reflect.apply(this,args)}finally{other.visible=visible}
    };
  }
  bank.add(lake);
  return lake;
}
