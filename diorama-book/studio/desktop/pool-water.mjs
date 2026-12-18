import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';

export function waters(scene,time,ink,storyTime=time){
  const mirror=new Reflector(new T.PlaneGeometry(472,208),{
    textureWidth:768,textureHeight:512,multisample:0,clipBias:.001
  });
  mirror.rotation.x=-Math.PI/2;mirror.position.set(0,36,41);
  mirror.name='溪潭 · 倒影';
  const mat=mirror.material;
  mat.uniforms.t=time;
  mat.uniforms.storyTime=storyTime;
  mat.uniforms.ink={value:ink};
  mat.vertexShader='varying vec2 p;\n'+mat.vertexShader.replace('vUv =','p=position.xy;vUv =');
  mat.fragmentShader='varying vec2 p;uniform float t,storyTime;uniform sampler2D ink;\n'+mat.fragmentShader.replace(
    /vec4 base =[^;]+;\s*gl_FragColor =[^;]+;/,`
    vec2 q=p+vec2(4.,32.);
    float r=length(q*vec2(.68,1.23));
    float rip=sin(.46*r-1.7*t);
    float wave=sin(p.y*1.9+t+sin(.08*p.x+t))+.54*cos(p.y*.79-1.8*t+.035*p.x);
    vec2 offset=vec2(wave*.00065,.0012*wave+.0015*rip);
    vec3 reflection=texture2D(tDiffuse,vUv.xy/vUv.w+offset).rgb;
    // Lake shader's grazing-angle response, with a quieter silver highlight.
    vec3 eye=normalize(cameraPosition-vec3(p.x,36.,41.-p.y));
    float fresnel=.024+.976*pow(1.-max(0.,eye.y),5.);
    float silver=pow(max(0.,rip),98.)*smoothstep(16.,39.,r)*(1.-smoothstep(61.,84.,r));
    // A disturbance starts at the right bank as the gaze dips toward the pool.
    float dist=length(p-vec2(96.,-44.));
    float front=dist-14.*(storyTime-21.);
    float rings=exp(-pow((abs(front+15.)/20.),2.))*smoothstep(21.,22.,storyTime)*(1.-smoothstep(32.,37.,storyTime));
    silver+=rings*pow(max(0.,cos(front*.63)),14.)*.96;
    silver*=1.-smoothstep(35.,42.,storyTime);
    vec2 bedUV=vec2(458.+p.x*1.47,427.-p.y*.66)/vec2(920.,613.333);
    vec3 bed=texture2D(ink,bedUV+offset).rgb;
    vec3 deep=mix(bed,reflection*vec3(.56,.64,.73),.42+.31*fresnel);
    deep=deep*vec3(.32,.81,.93)+vec3(.001,.005,.012);
    float glade=exp(-pow(abs(p.x-21.+p.y*.23)/83.,2.));
    float streak=sin(.72*p.y+.31*sin(.057*p.x+t*.38)+.34*wave+t*.38);
    float gleam=pow(max(streak,0.),34.)*glade*smoothstep(-.5,.86,sin(.084*p.x+.28*p.y+.4*t)+.42*wave);
    deep+=vec3(.012,.043,.048)*glade*(.38+.15*wave)+vec3(.47,.285,.075)*gleam*pow(.5+.5*cos(.089*p.x+.05*wave),3.);
    // Broken moonlight widens towards the viewer and fades with the final ripple.
    float dx=p.x+19.+wave*4.+sin(.062*p.y+.17*t)*4.;
    float width=18.+.18*(90.-p.y);
    float trail=exp(-dx*dx/(width*width))*smoothstep(-105.,-71.,p.y);
    float flakes=sin(.52*p.x+wave*1.7)*cos(p.y*3.9+wave);
    float blink=smoothstep(.43,.98,flakes+.19*wave);
    deep+=vec3(.96,.5,.14)*trail*(.055+.72*blink+.45*gleam)*(1.-smoothstep(33.,42.,storyTime));
    gl_FragColor=vec4(deep+vec3(.18,.15,.08)*silver*(.64+.28*wave),1.);`);
  scene.add(mirror);
  // Each shelf extends behind the lip and down through the paper plinth.
  const tiers=[[-12,-22,80,36,65,[397,494,291,342]],[12,-61,63,65,85,[450,519,255,282]],[35,-97,45,85,102,[505,552,226,249]]];
  const foam=[];
  for(const [x,z,w,base,top,patch] of tiers){
    const shelf=new T.Mesh(new T.BoxGeometry(w-7,top-37,42),new T.MeshStandardMaterial({color:0x293951}));
    shelf.position.set(x,(top+29)/2,z-21);scene.add(shelf);
    const g=new T.PlaneGeometry(1,1,92,54),p=g.attributes.position;
    for(let i=0;i<p.count;i++){
      const u=p.getX(i),v=.5-p.getY(i),a=Math.max(0,(v-.32)/.68);
      const fold=Math.sin(u*46)*.82+Math.cos(u*109)*.48;
      const run=Math.max(0,1-v/.32);
      const spread=run*(z===-22?17:z===-61?16:0);
      p.setXYZ(i,x+spread+w*u*(1+.08*a-.12*run)-(base===36?10:4)*a,top-(top-base+.6)*a*a+fold*.31+Math.sin(u*8)*.68,
        z+Math.min(0,(v-.32)*121)+a*14+fold*1.45+3+Math.cos(u*6)*2);
    }
    const m=new T.ShaderMaterial({uniforms:{t:time,ink:{value:ink},box:{value:new T.Vector4(...patch)}},side:T.DoubleSide,
      vertexShader:`varying vec2 st;void main(){st=vec2(uv.x,1.-uv.y);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader:`varying vec2 st;uniform float t;uniform sampler2D ink;uniform vec4 box;
      void main(){
        float u=st.x,fall=max(0.,(st.y-.32)/.68);
        float run=max(0.,1.-st.y/.32);
        float flow=sin(st.y*31.-t*8.+sin(71.*u)*1.2);
        float x=mix(box.x,box.y,u)-fall*(box.z>285.?11.:2.);
        float y=mix(box.z,box.w,fall*fall)-run*6.;
        vec3 sheet=texture2D(ink,vec2(x+flow*.33,y+.54*flow)/vec2(920.,613.333)).rgb;
        float sheen=pow(max(0.,sin(111.*u+flow*.28)),7.)*.055;
        vec3 color=sheet*(1.+.13*flow)+vec3(.73,.84,1.)*sheen;
        color=mix(color*vec3(.29,.58,.68),color*vec3(.85,.92,.84),smoothstep(.18,.61,color.g));
        gl_FragColor=vec4(color+vec3(.003,.019,.025),1.);
        #include <colorspace_fragment>
      }`});
    const curtain=new T.Mesh(g,m);curtain.name='叠瀑 '+top;scene.add(curtain);
    for(let i=0;i<w*9;i++)foam.push(x-(base===36?10:4)+(i/(w*9)-.5)*w*1.15,base+.6,z+16+Math.sin(i*41)*3);
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(foam,3));
  const spray=new T.Points(geo,new T.ShaderMaterial({uniforms:{t:time},transparent:true,depthWrite:false,
    vertexShader:`uniform float t;varying float fade;
      void main(){
        float a=fract(sin(position.x*25.)*1458.);
        float k=fract(t*(1.1+a)+a*14.);
        vec3 p=position+vec3(2.*k*(a-.5),k*(1.-k)*(3.+a*a*20.),k*5.);
        vec4 mv=modelViewMatrix*vec4(p,1.);
        gl_Position=projectionMatrix*mv;gl_PointSize=clamp(3400./-mv.z,2.,12.);fade=.63*(1.-k);
      }`,
    fragmentShader:`varying float fade;void main(){
      gl_FragColor=vec4(.59,.79,.84,fade*(1.-smoothstep(.19,.5,length(gl_PointCoord-.5))));
    }`}));
  scene.add(spray);
  return mirror;
}
