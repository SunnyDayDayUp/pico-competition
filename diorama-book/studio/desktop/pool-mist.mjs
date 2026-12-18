import * as T from 'three';

// Integrate translucent light through the valley in depth slices. Opaque
// branches and the banks occlude each sample, even in the reflected camera.
export function lightMist(scene,time){
  scene.add(nightSky(time));
  // Keep alpha intact when adding light to the valley.
  const radiance={
    blending:T.CustomBlending,blendSrc:T.SrcAlphaFactor,blendDst:T.OneFactor,
    blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor
  };
  const volume=new T.PlaneGeometry(442,245);
  const fog=new T.ShaderMaterial({
    uniforms:{t:time},transparent:true,depthWrite:false,side:T.DoubleSide,
    ...radiance,forceSinglePass:true,
    vertexShader:`varying vec3 p;
      void main(){
        p=position+vec3(0.,151.,float(gl_InstanceID)*9.-129.);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`,
    fragmentShader:`varying vec3 p;uniform float t;
      void main(){
        float pulse=sin(t*.29224);
        vec2 uv=p.xz+vec2(.53,.18)*p.y;
        float u=uv.x+2.5*pulse;
        float beam=exp(-pow(abs(u-43.)/14.,2.))+.52*exp(-pow(abs(u-72.)/6.,2.))+.32*exp(-pow(abs(u+8.)/22.,2.));
        beam*=exp(-pow(abs(uv.y+8.)/56.,2.));
        float haze=exp(-pow(abs(p.y-54.+.25*p.z+5.*sin(.04*p.x+pulse))/18.,2.));
        float fade=smoothstep(34.,48.,p.y)*(1.-smoothstep(185.,264.,p.y))*(1.-smoothstep(125.,218.,abs(p.x)));
        fade*=smoothstep(.08,.45,abs(normalize(cameraPosition-p).z))*abs(normalize(cameraPosition-p).z);
        vec3 glow=vec3(.97,.82,.56)*beam*.019+vec3(.59,.85,.87)*haze*.016;
        gl_FragColor=vec4(glow,fade);
      }`
  });
  const shafts=new T.InstancedMesh(volume,fog,26);
  shafts.frustumCulled=false;shafts.name='林间斜光';
  scene.add(shafts);
  // Drifting light motes in the clearing.
  const points=new T.BufferGeometry();
  const coords=[];
  for(let i=0;i<127;i++){
    const x=Math.sin(i*17.3)*155,z=Math.cos(i*21.21)*103;
    coords.push(x,46+Math.pow(Math.sin(i*1.88),2)*124,z);
  }
  points.setAttribute('position',new T.Float32BufferAttribute(coords,3));
  const motes=new T.Points(points,new T.ShaderMaterial({
    uniforms:{t:time},transparent:true,depthWrite:false,...radiance,
    vertexShader:`uniform float t;varying float a;
      void main(){
        float seed=position.x*.78,phase=t*.14612;
        vec3 p=position+vec3(5.*sin(phase+seed),7.*sin(2.*phase+seed),2.*cos(seed+phase));
        vec4 mv=modelViewMatrix*vec4(p,1.);
        gl_Position=projectionMatrix*mv;
        a=pow(.5+.5*sin(seed+3.*phase),3.);
        gl_PointSize=clamp(12300./-mv.z,4.,33.);
      }`,
    fragmentShader:`varying float a;void main(){
      float d=length(gl_PointCoord-.5);
      gl_FragColor=vec4(1.,.76,.34,a*(exp(-d*d*185.)+.21*exp(-d*d*18.)));
    }`
  }));
  scene.add(motes);
  // Depth-tested veils thread between the roots and curl over the water.
  const veil=new T.ShaderMaterial({
    transparent:true,depthWrite:false,side:T.DoubleSide,forceSinglePass:true,
    uniforms:{t:time},vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec2 st;uniform float t;
    void main(){
      float u=st.x, v=st.y-.5;
      float a=u*11.+t*.056;
      v+=.125*sin(a)+.09*sin(1.74*a+.8)+.028*sin(a*3.+9.*v);
      float w=v*(1.3+.42*cos(a*1.3));
      float haze=exp(-w*w*31.)*(.64+.3*sin(a*2.+w*17.));
      float fiber=pow(.5+.5*sin(w*108.+5.*sin(2.*a+w*6.)),8.);
      float edge=smoothstep(0.,.2,u)*smoothstep(0.,.19,1.-u)*smoothstep(0.,.21,min(st.y,1.-st.y));
      gl_FragColor=vec4(mix(vec3(.24,.58,.67),vec3(.99,.73,.4),fiber*.54),edge*haze*(.46+.23*fiber));
      #include <colorspace_fragment>
    }`
  });
  for(const [x,y,z,w,h,tilt] of [[-92,62,51,274,56,.18],[125,54,76,218,38,-.23],[0,46,-3,226,27,.04],[-1,129,-106,463,95,-.16]]){
    const band=new T.Mesh(new T.PlaneGeometry(w,h),veil);
    band.name='溪烟';band.position.set(x,y,z);band.rotation.y=tilt;scene.add(band);
  }
}

// A distant ink wash with a few warm stars. Draw at the far plane so
// the book and all foreground silhouettes retain their original depth.
function nightSky(time){
  const sky=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    depthWrite:false,uniforms:{t:time},
    vertexShader:`varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,1.,1.);}`,
    fragmentShader:`
      varying vec2 st;uniform float t;
      float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
      float noise(vec2 p){
        vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
      }
      void main(){
        vec2 p=(st-.5)*vec2(1.5,1.);
        float halo=exp(-3.8*dot(p,p))*smoothstep(.02,.65,st.y);
        vec2 q=vec2(p.x*4.,p.y*7.-sin(p.x*5.));
        float wash=0.,amp=.5;
        for(int i=0;i<5;i++){
          wash+=amp*noise(q);q=mat2(1.8,-1.,1.,1.8)*q+3.;amp*=.52;
        }
        // The cloud bands bend around the moon, then trail into fine gilt lines.
        vec2 m=p-vec2(-.047,.382);
        float d=length(m);
        vec3 col=vec3(.002,.006,.013)+vec3(.028,.102,.133)*halo;
        float sky=smoothstep(.21,.8,st.y);
        col+=sky*vec3(.022,.058,.066)*(.44+wash);
        float trail=p.y-.399-.083*cos(7.*p.x+.4)-.038*sin(11.*p.x+.8)
                    +.064*(wash-.48)+.01*sin(t*.085+p.x*12.);
        float scroll=trail+.018*sin(32.*p.x+19.*trail+wash*6.);
        float silk=exp(-scroll*scroll*165.)*smoothstep(.07,.25,d);
        float thread=pow(.5+.5*cos(365.*scroll+15.*wash),7.);
        col+=silk*(vec3(.068,.107,.118)*(.46+wash)+vec3(.36,.22,.081)*thread*smoothstep(.32,.81,wash));
        // Two shallow silhouettes fade back into the sky just below the ridge.
        float dawn=exp(-pow(abs(p.y-.087+.025*wash)*11.,2.));
        col+=vec3(.095,.071,.047)*dawn;
        float skyline=-1.;
        for(int i=0;i<2;i++){
          float layer=float(i);
          float h=.061-.042*layer+.058*abs(p.x)
                 +.103*(noise(vec2(p.x*8.,layer*8.))-.5)
                 +.036*(noise(vec2(p.x*27.,layer*7.))-.5)+.024*(wash-.5);
          skyline=max(skyline,h);
          float fog=exp(-abs(p.y-h+.054)*24.);
          vec3 ridge=mix(vec3(.036,.090,.11),vec3(.009,.03,.048),layer);
          float band=(1.-smoothstep(h-.004,h+.003,p.y))*smoothstep(-.083,.035,p.y);
          col=mix(col,ridge+vec3(.036,.057,.056)*fog,band*.88);
        }
        col=mix(vec3(.002,.006,.012),col,smoothstep(-.25,.085,p.y));
        col+=vec3(1.,.65,.27)*(.48*exp(-d*32.)+.17*exp(-d*7.));
        float grain=noise(m*92.)*.55+noise(m*243.)*.25+noise(m*41.)*.2;
        vec3 moon=mix(vec3(1.,.47,.17),vec3(1.,.986,.78),smoothstep(.16,.74,grain+ d*5.));
        col=mix(col,moon,1.-smoothstep(.041,.043,d));
        col+=vec3(.008,.031,.039)*smoothstep(.45,.94,wash)*smoothstep(.16,.78,st.y);
        vec2 cell=floor(p*22.);
        float s=hash(cell);
        vec2 delta=fract(p*22.)-.15-.7*vec2(hash(cell+3.),hash(cell+9.));
        // Give each star its own period and phase. Keep the moon and hills clear.
        float seed=hash(cell+17.);
        float phase=t*mix(.56,1.48,seed)+s*48.;
        float pulse=.5+.5*sin(phase+.36*sin(.43*phase+seed*12.));
        float flare=pow(pulse,4.);
        float r=length(delta)*mix(40.,21.,seed)/(1.+.25*flare);
        float star=exp(-r*r*1.8)+.105*exp(-r*r*.12);
        float clearSky=smoothstep(skyline+.01,skyline+.09,p.y)*smoothstep(.049,.102,d);
        col+=vec3(1.,.81,.49)*star*step(.69,s)*clearSky*(.11+1.9*flare);
        gl_FragColor=vec4(col,1.);
        #include <colorspace_fragment>
      }`
  }));
  sky.frustumCulled=false;sky.name='青黛星夜';sky.renderOrder=10;
  return sky;
}
