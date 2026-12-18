import * as T from 'three'
const noise=`
float hash(vec2 p){vec3 a=fract(p.xyx*vec3(.1031,.11369,.13787));a+=dot(a,a.yzx+19.19);return fract((a.x+a.y)*a.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float fb(vec2 p){return .54*n(p)+.27*n(p*2.13)+.135*n(p*4.54)+.055*n(p*9.83);}
`
export function makeWater(mode,time,buf,mirror,rocks){
 rocks.sort((a,b)=>b.z-a.z);rocks=rocks.slice(0,12)
 while(rocks.length<12)rocks.push(new T.Vector4(100,100,1,1))
 const mat=new T.ShaderMaterial({uniforms:{t:time,reflectVP:{value:new T.Matrix4()},bed:{value:buf.texture},depth:{value:buf.depthTexture},reflection:{value:mirror.texture},rock:{value:rocks}},
 defines:{MODE:mode},vertexShader:`
 uniform float t;uniform mat4 reflectVP;varying vec4 screen,refl;varying vec3 pos;
 void main(){
 vec3 p=(modelMatrix*vec4(position,1.)).xyz;
 #if MODE==2
 p.y=.019*sin(1.75*p.x+2.3*p.z-1.6*t)+.013*cos(2.44*p.z-1.77*t);
 #elif MODE==1
 float d=length(vec2(max(0.,abs(p.x)-1.2),p.z+1.7));p.y=.047*sin(d*10.-t*7.)/(1.+d);
 #else
 p.y=.012*sin(p.z*7.-t*4.2+p.x*2.)+.008*sin(p.z*12.-t*7.);
 #endif
 pos=p;screen=projectionMatrix*viewMatrix*vec4(p,1.);refl=reflectVP*vec4(p,1.);gl_Position=screen;
 }`,
 fragmentShader:`
 varying vec3 pos;varying vec4 screen,refl;uniform float t;uniform sampler2D bed,depth,reflection;
 uniform vec4 rock[12];
 ${noise}
 float dist(vec2 uv){return .04*380./(380.-texture2D(depth,uv).x*379.96);}
 float wave(vec2 p){return n(p)*.63+n(p*2.19+vec2(1.,t*.61))*.24+n(p*4.79-t*.41)*.13;}
 void main(){
 vec2 uv=screen.xy/screen.w*.5+.5,uvr=refl.xy/refl.w*.5+.5;
 vec2 p=pos.xz,flow;float amp,foam=0.,kick=0.;vec2 extra=vec2(0.);
 float deep=max(.0,dist(uv)-screen.w);
 #if MODE==0
 float c=p.x-1.48*sin(.61*p.y+.5)-.84*sin(.29*p.y-1.);
 flow=vec2(c*2.54,(p.y-t*.71)*4.6);amp=.079;
 for(int i=0;i<12;i++){
 vec2 q=(p-rock[i].xy)/rock[i].zw;
 float d=length(q);float eddy=exp(-abs(d-1.)*2.4);
 flow.x+=sign(q.x)*eddy*.36;float tail=smoothstep(0.,1.,q.y)*exp(-.69*q.y-abs(abs(q.x)-.8)*3.);
 kick+=eddy+tail;foam+=.27*eddy+1.14*tail;
 extra+=q/(d+.01)*eddy*.07*cos(d*11.-t*5.);
 }
 amp+=kick*.04;
 #elif MODE==1
 vec2 q=p-vec2(0.,-1.72);float d=length(vec2(max(0.,abs(q.x)-1.23),q.y));d+=.17*(fb(p*8.+t)-.5);
 flow=vec2(3.*p.x,5.*p.y-1.7*t);amp=.045+.11*exp(-d);
 extra=normalize(q+vec2(.001))*sin(13.*d-7.*t)*.13/(1.+d);
 foam=1.14*exp(-d*2.15)+.31*exp(-d*.69)*(.5+.5*sin(14.*d-6.*t));
 #else
 flow=vec2(p.x*1.34-.34*t+p.y*.8,p.y*5.3-.52*t);amp=.033;
 #endif
 flow+=vec2(n(p*1.37+t*.24),n(p*2.5-t*.31))*.73;
 float h=wave(flow);vec2 slope=vec2(wave(flow+vec2(.064,0)),wave(flow+vec2(0,.064)))-h;
 vec2 tilt=slope*amp*18.+extra;
 vec3 N=normalize(vec3(tilt.x,1.,tilt.y)),V=normalize(cameraPosition-pos);
 float nv=max(0.,dot(V,N)),f=.024+.976*pow(1.-nv,5.);
 vec2 offset=tilt*min(.084,deep*.074);
 vec2 sampleUv=uv+offset;if(dist(sampleUv)<screen.w)sampleUv=uv;
 vec3 bottom=texture2D(bed,sampleUv).rgb;
 vec3 trans=exp(-deep*vec3(1.14,.46,.36));
 vec3 tint=vec3(.009,.173,.146);
 #if MODE==2
 tint=vec3(.009,.089,.113);
 #endif
 vec3 col=mix(tint,bottom,trans);
 vec3 ref=texture2D(reflection,clamp(uvr+tilt*vec2(.087,.17),.002,.998)).rgb;
 col=mix(col,ref,min(1.,.076+f*.92));
 vec3 L=normalize(vec3(-.45,.29,-1.));float shine=max(0.,dot(reflect(-V,N),L));
 col+=vec3(1.,.84,.53)*(5.*pow(shine,520.)+.21*pow(shine,56.));
 float froth=fb(flow*3.+h*2.);
 #if MODE!=2
 foam+=.31*(1.-smoothstep(0.,.106,deep))*smoothstep(.2,.7,froth);
 #endif
 col=mix(col,vec3(.89,1.,1.04),smoothstep(.43,.94,foam+froth*.91-.4));
 col=mix(col,vec3(.59,.72,.75),smoothstep(24.,96.,screen.w));
 gl_FragColor=vec4(col,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`})
 let size=mode===2?105:42
 const mesh=new T.Mesh(new T.PlaneGeometry(size,size,240,240),mat);mesh.rotation.x=-Math.PI/2;return mesh
}
export function falling(scene,time){
 const group=new T.Group();scene.add(group)
 for(let layer=0;layer<3;layer++){
 const mat=new T.ShaderMaterial({uniforms:{t:time,l:{value:layer}},side:T.DoubleSide,transparent:true,depthWrite:false,
 vertexShader:`uniform float t,l;varying vec2 u;
 void main(){
 u=uv;float a=(1.-uv.y)*1.12;
 float x=(uv.x-.5)*(3.68+l*.078);
 float y=5.16-4.9*a*a;
 float z=-3.99+2.24*a+l*.087+.064*a*sin(x*14.+l)+.074*sin(6.*x+4.*a-3.*t)*a;
 x+=.112*a*sin(6.*x+6.*a-5.*t+l);
 gl_Position=projectionMatrix*modelViewMatrix*vec4(x,y,z,1.);}`,
 fragmentShader:`varying vec2 u;uniform float t,l;
 ${noise}
 void main(){
 float a=1.-u.y,x=u.x;if(a>.918)discard;
 vec2 p=vec2(x*38.+l*12.,a*6.1-t*5.3);
 float wisps=fb(p*vec2(3.,.9)+.39*n(p*2.));
 float strands=fb(p*vec2(.53,.52));
 float mask=.31+.42*sin(17.*x)+.19*sin(39.*x+2.)+.14*cos(x*73.)+.21*n(vec2(48.*x,t*.44));
 float edge=smoothstep(.0,.08,min(x,1.-x));
 float alpha=(1.-smoothstep(.84,.918,a)*.81)*edge*smoothstep(.31,.99,.54*mask+.68*wisps+.27*strands+.04*a-.081*l)*.81;
 vec3 col=mix(vec3(.029,.124,.145),vec3(.92,1.1,1.14),smoothstep(.33,.98,.44*strands+.64*wisps+a*.22));
 gl_FragColor=vec4(col,alpha);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`})
 let mesh=new T.Mesh(new T.PlaneGeometry(4,6,126,86),mat);mesh.frustumCulled=false;mesh.renderOrder=layer+1;group.add(mesh)
 }
 for(let mist=0;mist<2;mist++){
 let geo=new T.BufferGeometry(),pos=[]
 for(let j=0;j<(mist?165:2350);j++)pos.push(Math.sin(j*378.47)*1.55,(j*.618)%1,(j*.33139)%1)
 geo.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 let mat=new T.ShaderMaterial({uniforms:{t:time,m:{value:mist}},depthWrite:false,transparent:true,
 vertexShader:`uniform float t,m;varying float age;
 void main(){
 age=fract(t*mix(1.54,.36,m)+position.z);float a=position.y*6.283;
 float h=mix(.21,.89,fract(position.x*77.))*4.*age*(1.-age);
 vec3 p=vec3(position.x+cos(a)*age*.93,.023+mix(h,age*1.2,m),-1.7+sin(a)*age*1.25+age*.55);
 vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=clamp(mix(22.,960.,m)/max(.1,-v.z),1.,222.);
 }`,fragmentShader:`uniform float m;varying float age;void main(){
 float b=max(0.,1.-length(gl_PointCoord-.5)*2.);
 gl_FragColor=vec4(.9,.98,1.,b*b*sin(age*3.14159)*mix(1.5,.087,m));
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`})
 let pts=new T.Points(geo,mat);pts.frustumCulled=false;pts.renderOrder=6+mist;group.add(pts)
 }
 return group
}
