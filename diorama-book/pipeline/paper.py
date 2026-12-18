"""Small batch mesh builder. Author in centimetres, store positions in metres."""
import math, random
from functools import lru_cache
from mathutils import Vector
import numpy as np
import bpy

@lru_cache(None)
def color(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))
def tone(c,v=1):
    return tuple(min(1,a*v) for a in (color(c) if isinstance(c,str) else c))
def mix(a,b,t):
    return tuple(x*(1-t)+y*t for x,y in zip(tone(a),tone(b)))

def stock():
    # A tile of short fibres with broad areas of dilute ink. Baked for GLB.
    n=512
    rng=np.random.default_rng(707)
    noise=rng.normal(size=(n,n))
    paper=.912+.066*noise
    for length,amount in ((2,.045),(8,.033),(32,.031),(64,.018)):
        a=rng.normal(size=(n,n))
        for axis in (0,1):
            for j in range(int(math.log2(length))):
                a=(a+np.roll(a,2**j,axis))/math.sqrt(2)
        paper+=amount*a
    for x,y in rng.integers(0,n,(2800,2)):
        length=rng.integers(4,23)
        t=np.arange(length)
        paper[(y+t*int(rng.choice([-1,1])))%n,(x+np.int32(t*rng.uniform(-1.8,1.8)))%n]+=rng.uniform(-.09,.09)
    # Overlapping unbleached kozo strands, including a few denser knots.
    # Wrap every strand in UV so the deckle texture tiles on long surfaces.
    for x,y in rng.integers(0,n,(1150,2)):
        length=int(rng.integers(8,40))
        t=np.linspace(0,1,length)
        a=rng.uniform(-.44,.44)+(math.pi/2 if x%4==0 else 0)
        bend=rng.uniform(-2.,2.)*np.sin(math.pi*t)
        u=(x+np.rint(length*t*math.cos(a)-bend*math.sin(a)).astype(int))%n
        v=(y+np.rint(length*t*math.sin(a)+bend*math.cos(a)).astype(int))%n
        density=rng.uniform(-.22,.18)*np.sin(math.pi*t)
        paper[v,u]+=density
        paper[(v+1)%n,u]+=.43*density
    pixels=np.ones((n,n,4),np.float32)
    pixels[:,:,:3]=np.clip(paper,.48,1)[:,:,None]
    img=bpy.data.images.new('Mulberry paper',width=n,height=n,alpha=False)
    img.pixels.foreach_set(pixels.ravel())
    img.pack()
    mat=bpy.data.materials.new('Washi · pigment')
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.93
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=img
    attr=nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='Pigment'
    mul=nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type='MULTIPLY'
    mul.inputs[0].default_value=1
    nt.links.new(tex.outputs[0],mul.inputs[1])
    nt.links.new(attr.outputs[0],mul.inputs[2])
    nt.links.new(mul.outputs[0],bs.inputs['Base Color'])
    return mat

class Batch:
    def __init__(self,name):
        self.name=name
        self.v=[];self.faces=[];self.colors=[];self.uv=[]
    def face(self,points,c):
        start=len(self.v)
        self.faces.append(tuple(range(start,start+len(points))))
        colors=c if isinstance(c,list) else [c]*len(points)
        for (x,y,z),t in zip(points,colors):
            self.v.append((x*.01,y*.01,z*.01))
            self.colors.extend((*tone(t),1))
            self.uv.extend(((x+.38*y)/9,(z+.81*y)/9))
    def strip(self,left,right,c):
        for i in range(len(left)-1):
            self.face([left[i],right[i],right[i+1],left[i+1]],c(i) if callable(c) else c)
    def ribbon(self,pts,widths,c,side=(0,1,0)):
        # Side vector is perpendicular to the ribbon plane.
        pts=list(map(Vector,pts))
        sides=[(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).cross(Vector(side)).normalized()*widths[i]*.5 for i in range(len(pts))]
        self.strip([p+d for p,d in zip(pts,sides)],[p-d for p,d in zip(pts,sides)],c)
    def rod(self,pts,radii,c,n=6,edge=None):
        # Parallel transported axes keep bent branches continuous.
        pts=list(map(Vector,pts))
        rings=[]
        u=Vector((0,1,0))
        for i,(p,r) in enumerate(zip(pts,radii)):
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            if abs(u.dot(tangent))>.986:u=Vector((1,0,0))
            v=tangent.cross(u).normalized()
            u=v.cross(tangent).normalized()
            rings.append([p+r*(math.cos(j*math.tau/n)*u+math.sin(j*math.tau/n)*v) for j in range(n)])
        self.face(rings[0][::-1],c)
        for a,b in zip(rings,rings[1:]):
            for j in range(n):
                k=(j+1)%n
                self.face([a[j],a[k],b[k],b[j]],edge if edge and j==0 else tone(c,[1,.8,1.09,.7,1.24,.9][j%6]))
        self.face(rings[-1],c)
    def bake(self,mat):
        m=bpy.data.meshes.new(self.name)
        m.from_pydata(self.v,[],self.faces)
        m.update()
        assert len(m.loops)==len(self.v)
        m.color_attributes.new('Pigment','BYTE_COLOR','CORNER')
        m.color_attributes['Pigment'].data.foreach_set('color',np.array(self.colors,np.float32))
        m.uv_layers.new(name='Sheet').data.foreach_set('uv',np.array(self.uv,np.float32))
        m.materials.append(mat)
        ob=bpy.data.objects.new(self.name,m)
        bpy.context.collection.objects.link(ob)
        return ob
