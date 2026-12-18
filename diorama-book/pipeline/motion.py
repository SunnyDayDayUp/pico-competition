"""V0.3. Animate a copy of the approved scene, in metres, Blender Z up."""
from pathlib import Path
import sys, bpy
from math import sin,cos,pi,exp
import numpy as np
from mathutils import Vector as V
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from paper import Batch
folder=here.parent/'stories/sangetsuki-demo'
out=folder/'build/reunion-v0.3'
bpy.ops.wm.open_mainfile(filepath=str(folder/'build/reunion-v0.2.blend'))
scene=bpy.context.scene
fps=24
duration=38
scene.render.fps=fps
scene.frame_start=0
scene.frame_end=duration*fps
scene.frame_set(0)
parts={int(o.name[:2]):o for o in scene.objects if o.name[:2].isdigit()}
paper=parts[1].data.materials[0]
warm=bpy.data.objects['Lantern glow']
def key(o,prop,k):
    o.keyframe_insert(data_path=prop,frame=k)

def sat(x):return max(0,min(1,x))
def smooth(x):
    a=sat(x)
    return a*a*(3-2*a)
def bell(t,c,w):return exp(-((t-c)/w)**2)
def breeze(t):
    return (.83+.17*sin(2.04*t))*(1-smooth((t-7.3)/2.15))+.21*smooth((t-12)/4)*(1-smooth((t-34)/4))
def wave(t,delay=0):
    u=t-delay
    return breeze(t)*(.57*sin(2.08*u)+.26*sin(3.37*u+.4)+.12*sin(.97*u))

# Fixed roots. Positive/negative targets share a weight but never fire together.
def flex(idx,fields):
    ob=parts[idx]
    basis=ob.shape_key_add(name='Basis')
    pts=np.empty(len(basis.data)*3,dtype='f')
    basis.data.foreach_get('co',pts)
    xyz=pts.reshape(-1,3)*100
    for title,func,curve,signed in fields:
        change=np.stack(func(*xyz.T),axis=1)*.01
        for sign in ([1,-1] if signed else [1]):
            sk=ob.shape_key_add(name=title+(' away' if sign<0 else ''),from_mix=False)
            sk.data.foreach_set('co',(pts+sign*change.flatten()).astype('f'))
            for k in range(0,scene.frame_end+1,3):
                sk.value=sat(sign*curve(k/fps))
                key(sk,'value',k)

def reed(x,y,z):
    return np.clip((z-4.7)/7.8,0,1.3)**1.57
def drift(x,y,z):
    a=reed(x,y,z)
    return a*1.66,a*.29,-a*.59
def passby(x,y,z):
    a=reed(x,y,z)*np.exp(-((x-7.2)/4.8)**2-((y+5)/5.6)**2)
    return a*2.65,-a*.84,-a*1.35
for i in [17,18]:
    flex(i,[('Crosswind',drift,lambda t:wave(t,.25),True),
        ('Parting',passby,lambda t:bell(t,1.03,.43)+.19*bell(t,1.89,.23),False)])
def pine(x,y,z):
    f=np.clip((z-9)/10,0,1)*np.clip((x+20)/8,0,1)
    return .36*f,.17*f,.19*f
for i in [13,14]:flex(i,[('Branch',pine,lambda t:wave(t,-.45),True)])
def cloak(x,y,z):
    f=np.clip((-x-12.25)/3.75,0,1)**1.45
    return -.12*f,.29*f,.51*f
flex(25,[('Cloak',cloak,lambda t:wave(t,.36),True)])
def tail(x,y,z):
    f=np.clip((-x-13.75)/1.92,0,1)
    return -.2*f,.54*f,.23*f
flex(21,[('Tail',tail,lambda t:wave(t,.7)*.73+.24*bell(t,14,.48),True)])
def breath(x,y,z):
    f=np.exp(-((x+10.87)/.91)**2-((z-6.36)/.85)**2)
    return .044*f,(y+7)*f*.058,.047*f
flex(20,[('Breath',breath,lambda t:(.5-.5*cos(t*2.52+.6*sin(.7*t)))*(.52+.37*bell(t,10,3)),False)])
def mist(x,y,z):return np.ones_like(x)*.59,np.zeros_like(x),.07*np.cos(x)
flex(11,[('Valley mist',mist,lambda t:sin(.35*t)*breeze(t),True)])
# Keep the actual light, shade, ribs and handle on one pivot at the saddle.
pivot=V((-.113,-.0756,.07575))
for ob in (parts[27],parts[28],warm):
    base=ob.location.copy()
    ob.rotation_mode='XYZ'
    for k in range(0,3*fps+1):
        t=k/fps
        a=.58*sin(2*pi*t/1.28)*exp(-.83*t)*(1-smooth((t-2.12)/.44))
        ob.rotation_euler=(.12*a,a,0)
        ob.location=pivot+ob.rotation_euler.to_matrix()@(base-pivot)
        key(ob,'rotation_euler',k);key(ob,'location',k)

# A brief broken stripe at grass height. No tiger body is hidden behind the page.
tiger=Batch('34 Vanishing stripes')
xs=np.linspace(-1.95,1.95,22)
arch=[(x,0,.54-.15*x*x+.11*sin(1.9*x)) for x in xs]
tiger.ribbon(arch,[.06+.77*max(0,1-(x/1.95)**2) for x in xs],'64412d')
for j in (3,6,10,13,16,18):
    x,y,z=arch[j]
    tiger.ribbon([(x,-.022,z+.28),(x-.078,-.024,z+.09),(x+.155,-.032,z-.31)],[.17,.22,.017],'201f28')
shadow=tiger.bake(paper)
for k in range(0,2*fps+1):
    u=sat((k/fps-.26)/1.21)
    vis=smooth(u/.24)*(1-smooth((u-.53)/.44))
    shadow.location=(.016+.088*u,-.047+.035*u,.049+.018*sin(pi*u))
    shadow.scale=(vis,vis,vis)
    key(shadow,'location',k);key(shadow,'scale',k)
# One folded leaf, shed from the outer bough, fluttering over the edge to the desk.
leaf=Batch('35 Fallen leaf')
spine=[(-.93,0,.025),(-.48,0,.092),(.07,0,.144),(.48,0,.11),(.94,0,.02)]
for s,c in [(-1,'b36728'),(1,'e9aa4e')]:
    border=[(x,s*w,.014+.045*i%0.062) for i,((x,y,z),w) in enumerate(zip(spine,[0,.289,.405,.259,0]))]
    leaf.strip(spine,border,c)
    for j in range(1,4):
        leaf.rod([spine[j-1],border[j]],[.017,.006],'f9c975',4)
leaf.rod([(-1.17,0,.01),*spine],[.013,.024,.02,.014,.01,.004],'efbe6c',4)
fall=leaf.bake(paper)
for k in range(0,10*fps+1):
    t=k/fps
    u=sat((t-2.12)/6.38)
    a=smooth(u)
    f=sin(pi*u)
    x=-21.67-5.84*a+1.86*f*sin(5*pi*u)
    y=-5.8-5.36*a+1.15*f*sin(4*pi*u)
    z=13.92*(1-u**1.2)+.52*sin(8*pi*u)*f
    fall.location=(x*.01,y*.01,max(.00003,z*.01))
    fall.rotation_euler=(.95*sin(9*pi*u)*f,1.25*cos(6*pi*u)*f+.38*(1-a),-.46+pi*2*a+.76*sin(5*pi*u))
    fall.scale=(.68+.19*a,)*3
    for prop in ('location','rotation_euler','scale'):key(fall,prop,k)
scene.frame_set(0)
# Only deliver assets and the lantern, never the review table and studio lamps.
for ob in scene.objects:
    ob.select_set(False)
for ob in [*parts.values(),shadow,fall,warm]:
    ob.hide_set(False);ob.select_set(True)
warm.data.energy=.00145*4*pi/683
bpy.ops.export_scene.gltf(filepath=str(out)+'.glb',export_format='GLB',use_selection=True,
    export_vertex_color='ACTIVE',export_lights=True,export_yup=True,export_animations=True,
    export_animation_mode='SCENE',export_anim_scene_split_object=False,export_frame_range=True,
    export_morph=True,export_morph_animation=True,export_morph_normal=False,export_force_sampling=True)
warm.data.energy=.034
warm.hide_set(True)
scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(out)+'.blend',compress=True)
