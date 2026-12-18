"""The second spread uses the same paper valley and its own 52 second action."""
from pathlib import Path
import sys, bpy
from math import sin,cos,pi,exp,atan2,sqrt
import numpy as np
from mathutils import Vector as V
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from paper import Batch
from figures import (line,loft,oval,fold,move,head,horse,saddle,lantern,rider,scribe,
                     skin,hair,indigo,ink,brass,mist,ivory,hide)
from reunion import land,roadx
folder=here.parent/'stories/sangetsuki-demo'
out=folder/'build/farewell-v0.3'
bpy.ops.wm.open_mainfile(filepath=str(folder/'build/reunion-v0.2.blend'))
scene=bpy.context.scene
fps=24
scene.render.fps=fps
scene.frame_start=0
scene.frame_end=fps*52
scene.frame_set(0)
parts={int(o.name[:2]):o for o in scene.objects if o.name[:2].isdigit()}
paper=parts[1].data.materials[0]
lit=parts[28].data.materials[0]
warm=bpy.data.objects['Lantern glow']
for i in range(20,29):bpy.data.objects.remove(parts.pop(i),do_unlink=True)
deliver=list(parts.values())
def key(o,prop,k):o.keyframe_insert(data_path=prop,frame=k)
def clamp(f):return max(0,min(1,f))
def ease(x):
    a=clamp(x)
    return a*a*(3-2*a)
def ramp(t,a,b):return ease((t-a)/(b-a))
def still(t):return 1-ramp(t,16,19)+ramp(t,29,32)
def breeze(t):return still(t)*(.43+.41*ramp(t,31,38))*(.63*sin(t*1.8)+.27*sin(t*2.74+.5))
def group(name,x,y,s=1,z=None):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob)
    ob.location=(.01*x,.01*y,.01*(land(x,y) if z is None else z))
    ob.scale=(s,s,s)
    deliver.append(ob)
    return ob
def add(batch,parent=None,mat=paper):
    ob=batch.bake(mat)
    if parent:ob.parent=parent
    parts[int(ob.name[:2])]=ob
    deliver.append(ob)
    return ob
def pivot(ob,cm):
    vec=V(cm)*.01
    for v in ob.data.vertices:v.co-=vec
    ob.location=vec
def flex(idx,name,fn,weight,signed=False,step=4):
    ob=parts[idx]
    if not ob.data.shape_keys:ob.shape_key_add(name='Basis')
    basis=ob.data.shape_keys.key_blocks[0]
    pts=np.empty(len(basis.data)*3,dtype='f')
    basis.data.foreach_get('co',pts)
    xyz=pts.reshape(-1,3)*100
    change=np.stack(fn(*xyz.T),axis=1)*.01
    for sign in ([1,-1] if signed else [1]):
        sk=ob.shape_key_add(name=name+(' back' if sign<0 else ''),from_mix=False)
        sk.data.foreach_set('co',(pts+sign*change.flatten()).astype('f'))
        for k in range(0,scene.frame_end+1,step):
            sk.value=clamp(sign*weight(k/fps))
            key(sk,'value',k)
from figures import seated, standing
scale=.91
hx,hy=-15.21,-4.86
hg=group('Horse at rest',hx,hy,scale)
for part in standing(hx,hy,scale):add(part,hg)
cage,light=lantern((1.394,-1.177,3.454))
add(cage,hg);add(light,hg,lit)

deliver.append(warm)
yg=group('Listening',-6.50,-6.83,scale)
for p in seated():add(p,yg)
sg=group('Poem',-11.77,-9.64,scale)
pen=Batch('36 Lifted brush')
for p in scribe(pen):add(p,sg)
add(pen,sg)
pivot(parts[36],(1.154,-.369,1.58))
for i in (24,26):pivot(parts[i],(.18,0,2.82))
for i in (30,31):pivot(parts[i],(.405,0,2.349))
# Ink gathers at the last stroke. The tip lifts off the paper and holds.
def arm(x,y,z):
    a=np.exp(-((x-1.14)/.39)**2-((y+.37)/.32)**2-((z-1.58)/.4)**2)
    return -.056*a,a*.035,-.118*a
def press(t):return (1-ramp(t,2.1,3.26))*(.85+.105*sin(t*9))
flex(29,'Wrist',arm,press,step=2)
for k in range(0,42*fps+1,2):
    t=k/fps
    p=press(t)
    brush=parts[36]
    brush.location=(V((1.154,-.369,1.58))+p*V((-.056,.035,-.118)))*.01
    brush.rotation_euler=(p*.14*sin(7*t),.067*p*sin(t*8.1)-.087*(1-p),p*.026)
    key(brush,'location',k);key(brush,'rotation_euler',k)
    # Hold the whole cast completely still through the family request.
    nod=.066*ramp(t,5.4,7.3)-.057*ramp(t,8.2,10)+.139*ramp(t,30.2,32.4)-.178*ramp(t,33.1,36.5)
    for i in (24,26,30,31):
        a=nod if i in (24,26) else -.168*ramp(t,3.3,5.8)+.109*ramp(t,32,34.3)
        parts[i].rotation_euler.y=a
        key(parts[i],'rotation_euler',k)
def breath(x,y,z):
    f=np.exp(-((x-1.25)/.92)**2-((z-2.83)/.86)**2)
    return .047*f,y*f*.06,.05*f
flex(20,'Breath',breath,lambda t:still(t)*(.5-.5*cos(t*2.59)))
def tail(x,y,z):
    a=np.clip((-x-1.98)/1.8,0,1)
    return -.15*a,.41*a,.25*a
flex(21,'Horsehair',tail,lambda t:breeze(t-.12),True)
def reed(x,y,z):
    a=np.clip((z-4.8)/8,0,1.3)**1.55
    return a*1.64,a*.33,-a*.54
for i in (17,18):flex(i,'Reeds',reed,breeze,True)
def branch(x,y,z):
    a=np.clip((z-9)/10,0,1)*np.clip((x+20)/8,0,1)
    return .38*a,.16*a,.14*a
for i in (13,14):flex(i,'Bough',branch,lambda t:breeze(t+.19),True)
def ribbon(x,y,z):
    a=np.clip((-x-.27)/1.6,0,1)
    return -.087*a,.189*a,.261*a
flex(24,'Ribbons',ribbon,breeze,True)
# A folded hill marks the viewpoint of the next spread.
hill=Batch('37 Distant hill')
row=[(-5.7,5.7),(-4.6,6.19),(-3.91,6.327),(-3.42,6.649),(-2.38,6.886),(-1.58,6.573),(-.66,6.18),(.01,5.89),(.44,5.33)]
crest=[(x,6.69+.18*sin(i),z) for i,(x,z) in enumerate(row)]
hill.strip([(x-.38,y-1.2,3.65) for x,y,z in crest],crest,lambda i:['91a0b6','8599ae','a9b7bb'][i%3])
hill.ribbon(crest,[.063]*len(crest),'d9cbb2')
add(hill)
# A separate layer of cut-paper mist passes beside the book. Keep the paper visible.
cloud=Batch('38 Mist at the margin')
for i in range(3):
    pts=[(j*.47-6,-15.54-.39*i+.24*sin(.43*j),3.79-.28*i+.148*sin(j*.336+i)) for j in range(26)]
    cloud.ribbon(pts,[.014+(.145-.034*i)*sin(j*pi/25)**1.4 for j in range(26)],['cccbd1','fbefdb','b4c1c6'][i])
fog=add(cloud)
ear=Batch('39 Escaping plume')
stem=[(19.76+6.37*(i/15)**1.63,-10.78-.14*i,land(19.76,-10.78)+5.305*sin(1.45*i/15)-.11) for i in range(16)]
ear.ribbon(stem,[.064]*16,'d5be98')
for j in range(7,16):
    a=V(stem[j])
    for side in (-1,1):
        v=V((.817,0,.285+.462*side))*(1.53-j*.057)
        ear.ribbon([a,a+v*.61+V((0,0,.167)),a+v],[.041,.117,.008],'f9dfb6')
plume=add(ear)
pivot(plume,stem[0])
# A leaf unfurls as it leaves the miniature. Its last point is at table height.
leaf=Batch('35 Unfolding leaf')
vein=[(-1.29,0,.019),(-.71,0,.12),(.03,0,.198),(.75,0,.113),(1.42,0,.032)]
for s,c in ((1,'c77631'),(-1,'eeb65b')):
    edge=[(x,s*w,.033+.021*(i%2)) for i,((x,_,_),w) in enumerate(zip(vein,[.014,.56,.721,.485,.011]))]
    leaf.strip(vein,edge,c)
    for j in (1,2,3):line(leaf,[vein[j-1],edge[j]],[.024,.007],'f2cc78',4)
line(leaf,[(-1.62,0,.016),*vein],[.019,.039,.029,.02,.015,.006],'e7bd67',4)
fall=add(leaf)
for k in range(0,scene.frame_end+1,2):
    t=k/fps
    u=ramp(t,36,51.3)
    fog.location=((-.039+.172*u),0,.0015*sin(2*pi*u))
    fog.scale=(u**.52,)*3
    key(fog,'location',k);key(fog,'scale',k)
    plume.rotation_euler.y=-.49+.548*ramp(t,35,42)+breeze(t)*.113
    key(plume,'rotation_euler',k)
    v=clamp((t-39.04)/10.68)
    a=ease(v)
    f=sin(pi*v)
    x=-18.62-8.04*a+1.374*f*sin(5*pi*v)
    y=-6-11.21*a+1.74*f*sin(4*pi*v)
    z=12.42*(1-v**1.26)+.584*sin(8*pi*v)*f
    fall.location=(x*.01,y*.01,max(.00013,z*.01))
    fall.scale=(.312+.86*ease((v-.442)/.529),)*3
    fall.rotation_euler=(1.072*sin(9*pi*v)*f,1.127*cos(7*pi*v)*f-.18*(1-a),-.54+2*pi*a+.811*sin(5*pi*v))
    for prop in ('location','rotation_euler','scale'):key(fall,prop,k)
# A paper-theatre scene change. The foreground folds into the page, revealing
# the same traveller mounted in the middle distance and the attendant on foot.
for g,start in [(sg,39.1),(yg,39.66),(hg,40.09)]:
    for k in range(38*fps,43*fps+1,2):
        t=k/fps
        f=ramp(t,start,start+1.48)
        g.rotation_euler.x=-1.41*f
        size=scale*(1-ramp(f,.76,1))
        g.scale=(size,size*(1-.974*ramp(f,.02,.57)),size)
        key(g,'rotation_euler',k);key(g,'scale',k)
# As the lantern folds, the world light descends below the opaque paper.
warm.parent=None
warm.animation_data_clear()
for t,z in [(0,.01*land(hx,hy)+.0347),(40.1,.01*land(hx,hy)+.0347),(40.77,.024),(41.38,-.88),(52,-.88)]:
    warm.location=(hx*.01+.0127,hy*.01-.0141,z)
    key(warm,'location',round(t*fps))
riders=group('Travellers on the road',0,0)
walker=group('Following on foot',0,0)
def combine(name,sections):
    merged=Batch(name)
    for b in sections:
        offset=len(merged.v)
        merged.faces.extend(tuple(offset+i for i in face) for face in b.faces)
        merged.v.extend(b.v);merged.uv.extend(b.uv);merged.colors.extend(b.colors)
    return merged
b,m,tack=standing(0,0,1,True)
b.name='40 Departing horse'
add(b,riders)
add(combine('41 Mounted traveller',[m,tack,*rider()]),riders)
traveller=Batch('42 Walking scribe')
loft(traveller,[(0,0,1.042,.779,.62),(-.06,0,2.29,.508,.44),(.032,0,3.438,.57,.597),(.153,0,3.831,.296,.274)],indigo,pleat=.21,n=16)
fh=Batch('Scribe');head(fh,fh,True);move(fh,(.234,0,4.121),.911,.1)
for side in [-1,1]:
    line(traveller,[(0,.52*side,3.391),(-.095,side*.68,2.712),(.493,side*.531,2.39)],[.316,.33,.241],mist)
    line(traveller,[(0,.27*side,1.434),(.003,side*.258,.28),(.31,side*.26,.146)],[.227,.171,.162],ink)
line(traveller,[(-.53,0,3.631),(-.562,0,2.212)],[.371,.481],hide)
add(combine('42 Walking scribe',[traveller,fh]),walker)
def step(x,y,z):
    foot=np.clip((1.99-z)/1.79,0,1)
    return .585*foot*np.sign(x)*np.sign(y),np.zeros_like(x),.059*foot
def stride(x,y,z):
    f=np.clip((1.51-z)/1.287,0,1)
    return .55*f*np.sign(y),np.zeros_like(x),.088*f
def gait(t):return sin(t*10.96)*ramp(t,40,41)
flex(40,'Walk',step,gait,True,2)
flex(42,'Stride',stride,gait,True,2)
for g,t0,delay in ((riders,41.64,0),(walker,42.03,1.08)):
    for k in range(0,scene.frame_end+1,2):
        t=k/fps
        u=clamp((t-40.56-delay)/9.27)
        y=-5.7+14.74*u
        x=roadx(y)
        scale0=(.473-.37*u)*ramp(t,t0,t0+.94)*(1-ramp(u,.879,1))
        heading=atan2(1,.06+1.342*cos(.44*y+.5))
        reach=max(.04,(1.52 if g==riders else .19)*scale0)
        front=land(x+reach*cos(heading),y+reach*sin(heading))
        back=land(x-reach*cos(heading),y-reach*sin(heading))
        ground=(front+back)*.5+.066+.044*scale0*sin(t*22)
        g.location=(.01*x,.01*y,.01*ground)
        g.rotation_euler=(0,-atan2(front-back,reach*2),heading)
        g.scale=(scale0,)*3
        for prop in ('location','rotation_euler','scale'):key(g,prop,k)
# A warmer light above the saddle, and the first pale daylight over the pass.
for ob in scene.objects:
    if ob.type=='LIGHT' and ob.data.type=='AREA':
        if ob.data.energy<.2:
            ob.location=(-.186,-.031,.119)
            ob.data.energy=.094
        elif ob.location.y>0:
            ob.data.color=(1,.771,.513)
            ob.data.energy=10.8
scene.world.color=(.565,.611,.776)
scene.frame_set(0)
for ob in scene.objects:ob.select_set(False)
for ob in deliver:ob.hide_set(False);ob.select_set(True)
warm.data.energy=.00145*4*pi/683
bpy.ops.export_scene.gltf(filepath=str(out)+'.glb',export_format='GLB',use_selection=True,
    export_vertex_color='ACTIVE',export_lights=True,export_yup=True,export_animations=True,
    export_animation_mode='SCENE',export_anim_scene_split_object=False,export_frame_range=True,
    export_morph=True,export_morph_animation=True,export_morph_normal=False,export_force_sampling=True)
warm.data.energy=.029
warm.hide_set(True)
scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(out)+'.blend',compress=True)
