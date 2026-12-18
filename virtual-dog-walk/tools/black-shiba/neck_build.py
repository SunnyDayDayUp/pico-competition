"""Local throat correction in the preserved E2 chin revision, measurements in cm."""
import bpy,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from fringe import read,unit
from e2_fit import ease
from neck_views import run
root=base.parents[1]/'models'/'black-shiba'
assert Path(bpy.data.filepath).resolve()==(root/'e2-chin'/'shiba-chin.blend').resolve()
out=root/'e2-neck'
out.mkdir(exist_ok=True)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
skin,hair,details=[next(o for o in scene.objects if o.name.startswith(prefix)) for prefix in ('Coat','Guard hairs','Eyes, mouth')]
s=skin.data
h=hair.data
original=read(s.vertices,'co',3)
tri=read(s.polygons,'vertices',3,np.int32)
mats=read(s.polygons,'material_index',1,np.int32).ravel()
norm=read(s.vertices,'normal',3).astype(float)
p=original*[100,-100,100]
x,f,z=p.T
def bound(x,z):
    # Lateral taper on the two sides of the white bib. Leave the cheek pads
    # and boundary of the lower lip untouched.
    u=z-37.
    return 26.86+.57*u+.112*np.maximum(z-38.04,0.)**2-.071*x*x
def excess(d):
    return .5*(d+np.sqrt(d*d+.2**2))*ease(d,-.66,-.02)
mask=ease(z,34.25,35.85)*ease(z,40.02,39.0)*ease(abs(x),3.85,2.18)*ease(f,24.21,25.65)
mask[np.unique(tri[mats!=0])]=0
# Unroll the downward-facing underside of the old tuft before reducing its
# projection. The small stretch along Z keeps neighbouring rows separated.
lift=.278*excess(f-bound(x,z))*mask*ease(z,39.13,37.05)
proj=excess(f-bound(x,z+lift))*mask*.934
delta=np.c_[np.zeros(len(z)),-proj,lift]
affected=np.flatnonzero((proj+lift)>0)
new=original.copy()
new[affected]+=delta[affected]*[.01,-.01,.01]
print('body changes',len(affected),'max retraction cm',round(proj.max(),4),'max lift',round(lift.max(),4),flush=True)
s.vertices.foreach_set('co',new.ravel());s.update()
normal=read(s.vertices,'normal',3).astype(float)

# Recompute the smooth neck chain in the revised rest space. The old centre
# was held too strongly by Head after the excess tuft was compressed.
chain=['Chest','Neck','Nape','Head']
field=np.zeros((len(p),4))
group_indices=[skin.vertex_groups[n].index for n in chain]
neighbour=ease(f,23.3,25.0)*ease(z,34.15,35.39)*ease(z,40.02,39.01)*ease(abs(x),4.26,2.68)
neighbour[np.unique(tri[mats!=0])]=0.
ix=np.flatnonzero(neighbour>0)
for i in np.flatnonzero((f>22.)&(z>32)&(z<42)&(abs(x)<6)):
    for g in s.vertices[int(i)].groups:
        if g.group in group_indices:field[i,group_indices.index(g.group)]=g.weight
assert np.allclose(field[ix].sum(1),1.,atol=2.e-6)
def bind_patch(obj,indices,values):
    groups=[obj.vertex_groups[n] for n in chain]
    for g in groups:g.remove(indices.ravel().tolist())
    for ids,row in zip(indices.tolist(),values.tolist()):
        for group,weight in zip(groups,row):
            if weight>1e-7:group.add(ids,weight,'REPLACE')
fx=-new[ix,1].astype(float)*100
zx=new[ix,2].astype(float)*100
head=ease(zx+.36*(fx-23),34.6,42.3)
nape=ease(zx+.20*(fx-18),34.1,39.95)
neck=ease(zx+.20*(fx-18),27.,36.)
target=np.c_[(1-head)*(1-nape)*(1-neck),(1-head)*(1-nape)*neck,(1-head)*nape,head]
field[ix]+=(target-field[ix])*neighbour[ix,None]
bind_patch(skin,ix[:,None],field[ix])

def reattach():
    # Each disconnected triangle is a strand. Transfer roots by barycentric
    # interpolation. Rotate the taper with the local surface frame, retaining
    # fibre length, colour, custom normal and the existing rig attachment.
    local=(f>22)&(z>32)&(z<41.9)&(abs(x)<6.)
    tri_local=tri[local[tri].all(1)&((mats==0)|(mats==2))]
    tree=BVHTree.FromPolygons(p.tolist(),tri_local.tolist(),all_triangles=True)
    H=read(h.vertices,'co',3)
    faces=read(h.polygons,'vertices',3,np.int32)
    assert np.array_equal(faces.ravel(),np.arange(len(H)))
    base=H.reshape(-1,3,3)[:,:2].mean(1)*[100,-100,100]
    u,v,t=base.T
    cand=np.flatnonzero((v>23.64)&(t>33.6)&(t<40.43)&(abs(u)<4.37)&(v<30.18))
    result=[tree.find_nearest(r) for r in base[cand]]
    ids=tri_local[[r[2] for r in result]]
    a,b,c=p[ids].transpose(1,0,2)
    tri_norm=np.cross(b-a,c-a)
    loc=np.array([r[0][:] for r in result])
    def area(s,t):return (np.cross(s-loc,t-loc)*tri_norm).sum(1)
    bary=np.stack([area(b,c),area(c,a),area(a,b)],1).clip(0)
    bary/=bary.sum(1,keepdims=True)
    assert np.isfinite(bary).all()
    def blend(attr):return (attr[ids]*bary[:,:,None]).sum(1)
    shift=blend(new-original)
    n0=unit(blend(norm));n1=unit(blend(normal))
    dist=np.asarray([r[3] for r in result])
    moving=(np.linalg.norm(shift,axis=1)>1e-8)&(dist<.075)&(v[cand]<29.24)
    assert np.max(dist)<.075
    bind=(blend(neighbour[:,None])[:,0]>0.)&(v[cand]<29.24)
    values=blend(field)[bind]
    assert np.allclose(values.sum(1),1.,atol=1e-5)
    bind_patch(hair,faces[cand[bind]],values)
    k=cand[moving]
    anchor=base[k]*[.01,-.01,.01]
    src=H[faces[k]].astype(float)
    offset=src-anchor[:,None,:]
    rot=np.cross(n0[moving],n1[moving])[:,None,:]
    dot=(n0[moving]*n1[moving]).sum(1)[:,None,None]
    first=np.cross(rot,offset)
    posed=src+shift[moving,None,:]+first+np.cross(rot,first)/np.maximum(1e-6,1+dot)
    assert np.isfinite(posed).all()
    # Retain a short soft edge below the jaw. The guard hair follows the
    # new slope and projects very slightly beyond the undercoat.
    xk,fk,zk=base[k].T
    fluff=ease(zk,34.5,36.3)*ease(zk,40.,38.4)*ease(abs(xk),3.8,2.)*ease(fk,25.2,27.)
    lift=(.038+.077*np.sin(16.304*k)**2)*fluff
    posed[:,2]+=n1[moving]*lift[:,None]*.01
    H[faces[k]]=posed
    h.vertices.foreach_set('co',H.ravel());h.update()
    print('strands moved',len(k),'initial root depth mm (p99)',round(float(np.quantile(dist[moving],.99))*10,3),flush=True)
reattach()
bpy.context.view_layer.update()
if '--audit' in sys.argv:pass
elif '--draft' in sys.argv:
    run(sys.argv[-1],True)
else:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    for o in (skin,hair,details,rig):o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    rig.data.bones['Root'].use_deform=True
    bpy.ops.export_scene.gltf(filepath=str(out/'shiba-neck.glb'),export_format='GLB',use_selection=True,
        export_apply=True,export_animations=False,export_def_bones=True,export_image_format='AUTO')
    rig.data.bones['Root'].use_deform=False
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'shiba-neck.blend'),compress=True)
