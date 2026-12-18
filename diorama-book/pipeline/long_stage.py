"""Shared studio, animation utilities and export for the twelve-spread edition.
Author in centimetres, +X right, +Y upstage. GLB is in metres, Y-up.
"""
from pathlib import Path
import bpy,sys,json,random,os
import numpy as np
from math import sin,cos,pi,exp,sqrt,atan2,tau
from mathutils import Vector as V
from paper import Batch,stock,tone,mix
from figures import (loft,oval,block,fold,line,move,head,horse,saddle,lantern,rider,scribe,
    seated,standing,ink,indigo,ivory,brass,skin,hair,mist,hide)
from reunion import land,roadx,top
import reunion
from long_versions import revision
import finishing
from continuity import VALLEY, DURATIONS

root=Path(__file__).resolve().parents[1]/'stories/sangetsuki-long'
fps=24
def clamp(u):return max(0,min(1,u))
def ramp(t,a,b):
    u=clamp((t-a)/(b-a))
    return u*u*(3-2*u)
def bell(t,c,w):return exp(-((t-c)/w)**2)
def cm(p):return V(p)*.01
def key(ob,prop,t):
    ob.keyframe_insert(data_path=prop,frame=round(t*fps))
def pose(ob,t,pos=None,rot=None,size=None):
    if pos is not None:
        ob.location=cm(pos);key(ob,'location',t)
    if rot is not None:
        ob.rotation_euler=rot;key(ob,'rotation_euler',t)
    if size is not None:
        ob.scale=(size,)*3 if isinstance(size,(float,int)) else size
        key(ob,'scale',t)
def pigment(base,title,c,power):
    m=base.copy()
    m.name=title
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(*c,1)
    bs.inputs['Emission Strength'].default_value=power
    return m

def pivot(ob,p):
    q=cm(p)
    for v in ob.data.vertices:v.co-=q
    ob.location+=q

class Stage:
    def __init__(self,index):
        self.n=index
        self.page=json.loads((root/'book.json').read_text())['pages'][index-1]
        self.duration=self.page['seconds']
        assert self.duration==DURATIONS[index-1]
        self.stem=self.page['id']+'-v'+revision(index)
        self.output=Path(os.environ.get('RUJUAN_OUT',root))
        for sub in ['build','previews']:(self.output/sub).mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version=0
        self.scene=s=bpy.context.scene
        s.render.fps=fps;s.frame_start=0;s.frame_end=fps*self.duration;s.frame_set(0)
        self.paper=stock()
        self.lit=pigment(self.paper,'Amber',(1,.345,.044),3.1)
        self.ember=pigment(self.paper,'Garnet',(.9,.001,.001),1.25)
        self.obs=[];self.p={};self.lights=[]
        self.preview=0
        self.cues=[]
        random.seed(1942)
        for p in (reunion.build({'seed':1942}) if index in VALLEY else reunion.binding()):
            if index==3 and p.name.startswith('12 '):continue
            self.add(p)
    def ticks(self,step=3,end=None,start=0):
        for k in range(int(start*fps),round((end or self.duration)*fps)+1,step):yield k/fps
    def group(self,name,p=(0,0,0),scale=1,parent=None):
        ob=bpy.data.objects.new(name,None)
        bpy.context.collection.objects.link(ob);ob.parent=parent
        ob.location=cm(p);ob.scale=(scale,)*3
        self.obs.append(ob);return ob
    def add(self,b,parent=None,mat=None):
        ob=b.bake(mat or self.paper);ob.parent=parent
        self.obs.append(ob)
        if ob.name[:2].isdigit():self.p[int(ob.name[:2])]=ob
        return ob
    def glow(self,p,parent=None,intensity=.00145):
        light=bpy.data.lights.new('Paper glow','POINT')
        light.color=(1,.36,.066);light.energy=intensity*4*pi/683
        light.shadow_soft_size=.007;light.use_shadow=False
        ob=bpy.data.objects.new('Paper glow',light)
        bpy.context.collection.objects.link(ob)
        ob.location=cm(p);ob.parent=parent
        self.obs.append(ob);self.lights.append(ob)
    def flex(self,ob,name,delta,weight,signed=False,step=4):
        if not ob.data.shape_keys:ob.shape_key_add(name='Basis')
        basis=ob.data.shape_keys.key_blocks[0]
        v=np.empty(len(basis.data)*3,dtype='f');basis.data.foreach_get('co',v)
        x,y,z=v.reshape(-1,3).T*100
        change=np.stack(np.broadcast_arrays(*delta(x,y,z)),axis=1).flatten()*.01
        for sign in ([1,-1] if signed else [1]):
            sk=ob.shape_key_add(name=name+(' back' if sign<0 else ''),from_mix=False)
            sk.data.foreach_set('co',(v+sign*change).astype('f'))
            for t in self.ticks(step):
                sk.value=clamp(sign*weight(t));key(sk,'value',t)
    def finish(self):
        finishing.margin(self)
        s=self.scene;s.frame_set(0)
        path=self.output/'build'/self.stem
        bpy.ops.object.select_all(action='DESELECT')
        for ob in self.obs:ob.select_set(True)
        bpy.context.view_layer.objects.active=self.p[1]
        bpy.ops.export_scene.gltf(filepath=str(path)+'.glb',export_format='GLB',use_selection=True,
            export_vertex_color='ACTIVE',export_lights=True,export_yup=True,export_animations=True,
            export_animation_mode='SCENE',export_anim_scene_split_object=False,export_frame_range=True,
            export_morph=True,export_morph_animation=True,export_morph_normal=False,export_force_sampling=True)
        for ob in self.lights:ob.data.energy*=22
        s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=8;s.cycles.max_bounces=3
        s.cycles.use_denoising=True
        s.render.resolution_x=1440;s.render.resolution_y=960;s.render.resolution_percentage=100
        s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
        s.world=bpy.data.worlds.new('Wash')
        def aim(ob,p):ob.rotation_euler=(V(p)-ob.location).to_track_quat('-Z','Y').to_euler()
        def light(pos,power,color,size):
            bpy.ops.object.light_add(type='AREA',location=pos)
            o=bpy.context.object;o.data.energy=power;o.data.size=size;o.data.color=color
            aim(o,(0,0,.065))
        finishing.grade(self,light)
        bpy.ops.mesh.primitive_plane_add(size=9,location=(0,0,-.001))
        bpy.context.object.data.materials.append(finishing.table())
        bpy.ops.object.camera_add()
        cam=bpy.context.object;s.camera=cam
        cam.location=(0,-.903,.552 if self.n!=12 else .617)
        cam.data.lens=60;cam.data.clip_start=.001
        aim(cam,(0,-.01,.082 if self.n!=12 else .061))
        s.frame_set(round(self.preview*fps))
        s.render.filepath=str(self.output/'previews'/(self.stem+'.png'))
        bpy.ops.wm.save_as_mainfile(filepath=str(path)+'.blend',compress=True)
        bpy.ops.render.render(write_still=True)
        path.with_suffix(path.suffix+'.json').write_text(json.dumps(dict(cues=self.cues,preview=self.preview),ensure_ascii=False))
        print('READY',self.stem,flush=True)
