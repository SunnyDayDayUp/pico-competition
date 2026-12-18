"""Run under Blender Python. BVH uses the baked joint poses, no reduced proxies."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mathutils.bvhtree import BVHTree
from model import *
from motion import sample
from bed import compression,world
poses=[sample(i/30) for i in range(751)]
meshes={n:xyz(n) for n in range(31,45)}
faces={n:arr(prim(n)['indices']).reshape(-1,3).tolist() for n in meshes}
morph={n:compression(poses,n,meshes[n]) for n in (31,32)}
def shape(i,n):
    pos,r=world(poses[i],n)
    v=meshes[n]
    if n in morph:
        targets,weights=morph[n]
        v=v+np.einsum('i,ijk->jk',weights[i],targets)
    return BVHTree.FromPolygons((np.einsum('ij,kj->ik',v,r)+pos).tolist(),faces[n],all_triangles=True)
pairs=[(41,42),(43,44),(38,40),(33,35),(34,36),(41,32),(42,32),(34,32),(36,32)]
pairs.extend((a,b) for a in (41,42,34,36) for b in (37,38,39,40,43,44))
stats={k:[] for k in pairs}
for i,p in enumerate(poses):
    bv={n:shape(i,n) for n in meshes}
    for k in pairs:
        a,b=k
        if bv[a].overlap(bv[b]):stats[k].append(i)
for k,indices in stats.items():
    if indices:print(k,len(indices),indices[:4],indices[-4:])
print('frames:',len(poses),'pairs:',len(stats))
import model
final=media.parent/json.loads((home/'variant.json').read_text())['model']
model.doc,model.data=read(final)
def solid(n):
    v=model.xyz(n)
    return BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
props={i:solid(i) for i in range(47,len(model.doc['nodes']))}
props[26]=BVHTree.FromPolygons(model.xyz(26).tolist(),arr(prim(26)['indices']).reshape(-1,3).tolist(),all_triangles=True)
door=model.xyz(46)
doorF=arr(prim(46)['indices']).reshape(-1,3).tolist()
contact={}
for i,p in enumerate(poses[:355]):
    origin,r=p[46]
    props[46]=BVHTree.FromPolygons((np.einsum('ij,kj->ik',door,r)+origin).tolist(),doorF,all_triangles=True)
    for n in meshes:
        person=shape(i,n)
        for item,obj in props.items():
            if obj.overlap(person):contact.setdefault((n,item),[]).append(i)
for k,values in contact.items():print('room',k,len(values),values[:4],values[-4:])

assert not contact and not any(stats.values()), "overlap in sampled poses"
