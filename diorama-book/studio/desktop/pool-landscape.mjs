import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

const V=(...a)=>new T.Vector3(...a);
export function forest(scene,ink,time){
  let seed=383;
  const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  const jitter=a=>a*(rnd()*2-1);
  const parts=[];
  // Bake colour variation into each paper facet before batching the solid meshes.
  function add(g,color,grain=.1){
    const h=g.index?g.toNonIndexed():g;
    h.deleteAttribute('uv');h.computeVertexNormals();
    if(!h.getAttribute('relief'))h.setAttribute('relief',new T.Float32BufferAttribute(new Float32Array(h.attributes.position.count*2),2));
    const pos=h.attributes.position,c=new T.Color(color),arr=[];
    for(let i=0;i<pos.count;i+=3){
      const a=(1+jitter(grain))*Math.min(1,.48+Math.max(0,pos.getY(i)-36)*.024);
      for(let j=0;j<3;j++)arr.push(c.r*a,c.g*a,c.b*a);
    }
    h.setAttribute('color',new T.Float32BufferAttribute(arr,3));parts.push(h);
  }
  function flush(name){
    const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.94,side:T.DoubleSide});
    const kind=name.startsWith('重')?0:name==='远林'?1:2;
    m.customProgramCacheKey=()=> 'ink-paper-'+kind;
    m.onBeforeCompile=s=>{
      s.uniforms.art={value:ink};
      s.uniforms.dreamTime=time;
      s.defines.PAPER_KIND=kind;
      s.vertexShader='attribute vec2 relief;varying vec2 crest;varying vec3 paperPos;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npaperPos=position;crest=relief;');
      s.fragmentShader='uniform float dreamTime;uniform sampler2D art;varying vec2 crest;varying vec3 paperPos;\n'+s.fragmentShader;
      s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
        #if PAPER_KIND != 0
          // Resolve each depth layer into the matching reeds without moving
          // the canopy across the waterfall. The roots remain as a dark base.
          float start=32.1+clamp((paperPos.z+145.)*.015,0.,3.4);
          float dissolve=smoothstep(start,start+3.45,dreamTime);
          float blade=paperPos.x+.14*paperPos.y+.05*paperPos.z;
          float fibers=sin(.56*blade)+.58*cos(.95*blade)+.31*sin(2.2*blade);
          float edge=paperPos.y+fibers*11.+sin(.08*paperPos.x)*7.;
          if(edge>mix(330.,27.,dissolve)&&paperPos.y>49.)discard;
        #endif
        vec3 n=normalize(normal),v=normalize(vViewPosition);
        float rim=pow(1.-abs(dot(n,v)),4.);
        vec3 worldN=inverseTransformDirection(n,viewMatrix);
        float sideLight=max(0.,dot(worldN,normalize(vec3(-.75,.65,-.15))));
        float grain=fract(sin(dot(floor(gl_FragCoord.xy),vec2(91.7,45.1)))*435.91);
        outgoingLight+=vec3(.46,.3,.19)*rim*sideLight;
        vec3 q=paperPos;
        float sunset=smoothstep(65.,207.,-q.x)*smoothstep(38.,80.,q.y);
        outgoingLight+=vec3(.85,.42,.19)*sunset*sideLight*(.045+.9*rim);
        float layer=q.y*.088+sin(q.x*.065+sin(q.z*.12))*.4+sin(q.z*.12)*.28+.08*sin(.45*q.x+.28*q.z);
        float ridge=1.-smoothstep(0.,.06,abs(fract(layer)-.5));
        float halo=smoothstep(53.,147.,-q.z)*smoothstep(43.,143.,q.y);
        outgoingLight*=.87+.17*grain+.09*fract(layer);
        outgoingLight+=vec3(.28,.18,.13)*sideLight*(ridge*.26+pow(max(worldN.y,0.),8.)*.11);
        outgoingLight=mix(outgoingLight,vec3(.16,.23,.34),halo*.48);
        // Sample small swatches of the approved print in object space. Ink stays
        // attached to each surface as the viewer turns the book.
        vec2 uv;
        float blend;
        #if PAPER_KIND == 0
          vec2 f=abs(fract(vec2((q.x+.25*q.z)*.006,(q.y-.52*q.z)*.009))-.5)*2.;
          uv=vec2(542.,270.)+f*vec2(71.,48.);
          blend=.11;
          float lip=pow(max(0.,worldN.y),4.)*smoothstep(0.,.75,sideLight);
          outgoingLight+=vec3(.22,.15,.11)*lip;
        #elif PAPER_KIND == 1
          uv=vec2(365.,105.)+abs(fract(vec2(q.x*.0027,q.y*.0037-q.z*.001))-.5)*vec2(346.,211.);
          blend=.78;
        #else
          uv=vec2(99.,156.)+abs(fract(vec2((q.x+q.y)*.008,q.y*.008-q.z*.003))-.5)*vec2(128.,110.);
          blend=.035;
        #endif
        vec3 swatch=texture2D(art,uv/vec2(920.,613.333)).rgb;
        outgoingLight=mix(outgoingLight*vec3(.63,.75,.85),min(swatch,vec3(.15,.18,.23))*(.65+.62*sideLight),blend);
        #if PAPER_KIND == 0
          float edge=abs(crest.x-.58+.038*sin(crest.y*10.)+.012*sin(crest.y*25.));
          float glint=1.-smoothstep(.0,.038,edge);
          outgoingLight+=vec3(.82,.61,.46)*glint*(.10+.53*sideLight)*smoothstep(.05,.74,worldN.y);
          outgoingLight*=.73+.27*smoothstep(.25,.8,crest.x);
        #elif PAPER_KIND == 2
          float rib=pow(max(0.,cos(crest.y*6.283)),12.);
          outgoingLight+=vec3(.74,.47,.27)*rib*sideLight*(.2+.8*sunset)*crest.x;
        #endif
        float mist=smoothstep(32.,148.,-q.z)*smoothstep(35.,125.,q.y);
        outgoingLight=mix(outgoingLight,vec3(.24,.33,.44),mist*.29);
        float cut=pow(1.-abs(dot(n,v)),7.);
        outgoingLight+=vec3(1.,.67,.44)*cut*(.12+.8*sunset)*(.18+sideLight);
        // Jade shadows, leaf translucency and moving pools of warm light.
        float lum=dot(outgoingLight,vec3(.26,.61,.13));
        float drift=sin(dreamTime*.29224);
        vec2 sunUV=q.xz+vec2(.53,.18)*q.y;
        float clearing=exp(-dot(sunUV-vec2(55.,-4.),sunUV-vec2(55.,-4.))/10600.);
        float spots=.5+.24*sin(.083*sunUV.x+.04*sunUV.y+drift)+.26*sin(.125*sunUV.y-.05*sunUV.x+1.2*drift);
        float sunlit=smoothstep(.33,.87,spots)*(.26+clearing)*max(0.,dot(worldN,normalize(vec3(-.53,1.,-.18))));
        vec3 jade=vec3(.10,.42,.56);
        #if PAPER_KIND == 2
          jade=mix(vec3(.08,.23,.32),vec3(.105,.49,.47),smoothstep(110.,215.,q.y));
          sunlit+=.35*rim*sideLight;
        #elif PAPER_KIND == 1
          jade=vec3(.13,.52,.67);
        #endif
        vec3 shade=lum*jade+vec3(.001,.003,.007);
        shade+=vec3(.26,.61,.63)*sunlit*(.014+lum*.94);
        shade+=vec3(.86,.59,.24)*smoothstep(.23,.61,lum)*(.14+.66*sideLight);
        shade+=vec3(.052,.15,.174)*mist*(.32+clearing);
        // Broken gold along the light-facing ridges, anchored in object space.
        float fleck=sin(1.5*q.x+.7*q.y)*cos(q.z*1.61-.8*q.x)+.56*sin(q.y*2.8+q.z);
        float gilt=smoothstep(.93,1.39,fleck)*smoothstep(.46,.92,sideLight);
        shade+=vec3(.87,.52,.14)*gilt*(.21+.79*smoothstep(.06,.25,lum));
        outgoingLight=mix(outgoingLight,shade,.95);
        #if PAPER_KIND != 0
          outgoingLight*=1.-.74*smoothstep(32.,38.,dreamTime);
        #endif
        #include <opaque_fragment>`);
    };
    const mesh=new T.Mesh(mergeGeometries(parts),m);mesh.name=name;
    scene.add(mesh);parts.length=0;
  }
  function stone(x,y,z,w,h,d,color){
    const g=new T.IcosahedronGeometry(1,5),p=g.attributes.position,a=rnd()*10;
    const crest=[];
    for(let i=0;i<p.count;i++){
      const u=p.getX(i),v=p.getY(i),b=p.getZ(i);
      const f=1+.085*Math.sin(7*u+5*v+a)*Math.cos(6*b-4*v)+.055*Math.sin(14*v-4*b+a);
      crest.push(v,u+.21*b);
      const strata=.036*Math.sin(21*v+2*u+Math.sin(4*b+a));
      p.setXYZ(i,u*(f+strata)+.14*v,(v*f+Math.sign(x)*.21*u)*.9,b*(f+strata));
    }
    g.setAttribute('relief',new T.Float32BufferAttribute(crest,2));
    g.scale(w,h,d);g.rotateY(jitter(.34));g.translate(x,y,z);
    for(let i=0;i<p.count;i++){
      p.setY(i,Math.max(32,p.getY(i)));


    }
    add(g,color,.09);
  }
  // Interlocking strata leave the centre of the valley open to the three pools.
  const slate=[0x334359,0x435067,0x29394f,0x526077,0x38465b];
  for(const s of [-1,1]){
    for(let i=0;i<19;i++){
      const z=-129+i*14.2;
      const edge=z<0?78+(z+130)*.44:136+66*Math.sin(z*.021);
      for(let j=0;j<3;j++){
        const x=edge+(226-edge)*j/2;
        const h=6+Math.max(0,-z)*.31+(j+1)*(4+rnd()*6)+jitter(6);
        stone(s*x,36,z,31+rnd()*9,h,19+rnd()*10,slate[Math.floor(rnd()*5)]);
        if(j===0)stone(s*(x-22),36,z+7,17+rnd()*13,h*.49,17,0x536077);
      }
    }
    // Overlapping shelves taper into the lake, with their outer tips off the page.
    for(let i=0;i<6;i++){
      stone(s*(143+17*i),35,142-jitter(5),33,6+i*3,14+i,0x526079);
      stone(s*(164+14*i),44+i*2,134-jitter(5),32,4+i,16,0x33445d);
    }
    for(let i=0;i<9;i++){
      const x=127+12*i,z=18+i*3;
      stone(s*x,39+i*2,z,38,8+i,27,0x35445c);
    }
  }
  seed=314;
  for(let i=-6;i<=6;i++){
    const x=i*34;
    stone(x,38,-151,48,119+15*Math.cos(i*2)+rnd()*20,31,0x687e99);
    stone(x,35,-132,34,65+rnd()*24,20,0x435572);
  }
  for(const [x,z,w,top] of [[-12,-22,80,65],[12,-61,63,85],[35,-97,45,102]]){
    for(const side of [-1,1])for(let i=0;i<5;i++){
      const radius=15+rnd()*9;
      const edge=x+side*(w*.5+radius-2+i*2);
      stone(edge,36,z-i*8,radius,(top-32+i*2)*1.15,16,0x364963);
      stone(edge+side*16,36,z-i*8+8,24,(top-29+i*3)*1.15,21,0x475670);
      stone(edge-4*side,35,z+10-i*4,15,(top-37)*.93,13,0x2e415b);
    }
  }
  // Side outcrops conceal the cut faces of the three rock shelves.
  for(const [x,z,w,h] of [[-12,-22,80,65],[12,-61,63,85],[35,-97,45,102]]){
    for(const sign of [-1,1]){
      for(let i=0;i<4;i++){
        const px=x+sign*(w/2+8+i)+(z===-22?3:0)*i;
        stone(px-sign*3,h-13,z+5-10*i,13,17,15,0x384b63);
        stone(px+sign*6,h-23,z+11-10*i,16,15,13,0x334357);
      }
    }
  }
  for(let i=-6;i<=6;i++)stone(i*35,44,-161,43,133+12*Math.cos(i*1.1),19,0x60778f);
  const rockSeed=seed;
  stone(126,37,43,17,27,16,0x34445b);
  stone(126,37,99,16,24,10,0x233347);
  stone(104,37,98,10,16,8,0x304057);
  seed=rockSeed;
  flush('重岩 · 两岸');
  // Tapered fluted limbs, roots and fine twigs have closed ends.
  function limb(points,r,end,color){
    const path=new T.CatmullRomCurve3(points),steps=points.length*(r>5?5:2),sides=r>5?24:6;
    const frame=path.computeFrenetFrames(steps,false),a=[],idx=[],crest=[];
    for(let i=0;i<=steps;i++){
      const t=i/steps,center=path.getPointAt(t);
      const radius=(end+(r-end)*(1-t)**1.28)*(1+.095*Math.sin(24*t)+.048*Math.cos(49*t));
      for(let j=0;j<sides;j++){
        const angle=j*Math.PI*2/sides+.48*t;
        const k=radius*(1+.135*Math.cos(j*2.17+t*3)+jitter(.064));
        const q=center.clone().addScaledVector(frame.normals[i],k*Math.cos(angle)).addScaledVector(frame.binormals[i],k*Math.sin(angle));
        crest.push(Math.min(1,radius/10),j/sides*7+.19*Math.sin(t*18));
        a.push(...q.toArray());
        const u=i*sides+j,v=i*sides+(j+1)%sides;
        if(i)idx.push(u-sides,v-sides,u,u,v-sides,v);
      }
    }
    for(let j=1,k=steps*sides;j<sides-1;j++)idx.push(0,j+1,j,k,k+j,k+j+1);
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(a,3));g.setAttribute('relief',new T.Float32BufferAttribute(crest,2));g.setIndex(idx);add(g,color);
  }
  function spray(center,scale,color){
    for(let i=0;i<8;i++){
      const angle=i*2.4,rad=scale*(4+rnd()*6);
      const g=new T.OctahedronGeometry(1,1);
      g.scale(rad,.74*scale,rad*.46);g.rotateZ(jitter(.56));g.rotateY(angle);
      g.translate(center.x+Math.cos(angle)*rad,center.y+jitter(4*scale),center.z-Math.sin(angle)*rad);
      add(g,color,.25);
    }
  }
  function twig(p,d,k,level,wood,leaf){
    const mid=p.clone().addScaledVector(d,.5).add(V(jitter(4),jitter(4),jitter(4)));
    const q=p.clone().add(d);
    limb([p,mid,q],k,k*.44,wood);
    if(level===0){spray(q,.55+rnd()*.58,leaf);return}
    for(const side of [-1,1]){
      const dir=d.clone().applyAxisAngle(V(0,1,0),side*(.32+rnd()*.9)).multiplyScalar(.65);
      dir.y=jitter(12)+4;
      twig(q,dir,k*.59,level-1,wood,leaf);
    }
  }
  seed=844;
  for(let i=0;i<35;i++){
    const x=-219+13*i,z=-158+rnd()*25,y=132+rnd()*36;
    const end=V(x+jitter(18),y,z);
    limb([V(x,60,z),V(x+jitter(8),110,z+5),end],8,2,0x485c75);
    twig(end,V(jitter(32),13,jitter(13)),2.6,3,0x4c6076,0x697e98);
  }
  const treeSeed=seed;
  for(const side of [-1,1])for(let j=0;j<6;j++){
    const x=side*(63+23*j),z=-87-j*4;
    const crown=V(x+side*17,141+jitter(12),z);
    limb([V(x,67,z),V(x-side*9,95,z),V(x+side*8,115,z),crown],9,2.6,0x22354a);
    twig(crown,V(-side*23,14,5),3.5,3,0x25354b,0x4a6179);
  }
  seed=treeSeed;
  flush('远林');
  for(const s of [-1,1]){
    const left=s<0;
    const at=(x,y,z)=>V(s*x,y+(left?0:-9),z+(left?0:-48));
    const wood=left?0x252e40:0x293950;
    const trunk=left?[at(224,42,69),at(192,92,63),at(183,126,45),at(167,171,38),at(127,195,24),at(82,202,9)]:
      [at(175,50,71),at(159,89,62),at(172,126,42),at(154,157,41),at(137,184,36),at(103,201,31)];
    limb(trunk,left?30:21,6,wood);
    for(let i=0;i<9;i++){
      const a=i*2.4;
      const end=V(s*(167+Math.cos(a)*71),34,41+Math.sin(a)*77);
      const mid=trunk[1].clone().lerp(end,.46);mid.y=58+rnd()*12;
      limb([trunk[1],mid,end.clone().lerp(mid,.31).add(V(jitter(9),6,4)),end],13,1,wood);
    }
    for(let j=0;j<4;j++){
      const base=trunk[1];
      limb([base,at(185-j*8,74,83+j*4),at(168-j*9,66,93+j*4),at(151-j*6,62-j*4,92-j*3),
        at(134-j*6,44,86-j*4),at(114-j*5,33,88-j*5)],10-j,1.6,wood);
    }
    // Root shelves follow the bank down into the water instead of ending in air.
    const resume=seed;
    for(let j=0;j<5;j++){
      stone(s*(179-j*13),35,80-j*5,32,36-j*6,26,0x344659);
      stone(s*(181-j*10),35,98-j*2,27,23-j*4,17,0x405268);
    }
    seed=resume;
    const arm=left?[at(229,51,79),at(198,104,73),at(167,133,70),at(133,158,70),
       at(110,166,64),at(89,161,62),at(68,179,57),at(44,175,49),at(18,180,43),at(-9,180,31),at(-47,182,24)]:
       [trunk[2],at(152,141,47),at(124,161,42),at(97,165,39),at(76,174,31),at(58,187,19)];
    limb(arm,left?25:11,1.5,wood);
    for(let i=0;i<4;i++){
      const p=arm[arm.length-2-i];
      twig(p,V(-s*22,(i<2?9:-9)+jitter(7),jitter(13)),2.5,2,wood,0x354458);
    }
    for(let i=0;i<15;i++){
      const origin=trunk[3+i%3];
      const end=origin.clone().add(V(s*jitter(40),13+jitter(11),jitter(36)));
      limb([origin,origin.clone().lerp(end,.5).add(V(s*9,7,3)),end],6,2,wood);
      twig(end,V(s*jitter(37),11,jitter(27)),3.8,3,wood,[0x556479,0x334157,0x738298][i%3]);
    }
    for(let i=0;i<4;i++){
      const origin=trunk[2+i%2];
      twig(origin,V(s*42,18+i*6,jitter(12)),6,3,wood,0x455267);
    }
    if(!left){
      limb([V(161,80,19),V(142,73,61),V(127,68,94),V(121.5,57,96),V(118,38,105)],8,2.4,wood);
      limb([V(108,54,-39),V(102,92,-36),V(117,132,-49),V(147,163,-48)],6.5,2,wood);
      limb([V(135,47,16),V(141,95,0),V(158,127,-7)],6,2,wood);
    }
    flush(left?'古木 · 左':'古木 · 右');
  }
}
