from pathlib import Path
import bpy,numpy as np
import json,struct,sys
path=Path(__file__).resolve().parents[2]/"models/black-shiba/black-shiba.glb"
e2 = '--' in sys.argv and '--e2' in sys.argv[sys.argv.index('--')+1:]
chin = '--' in sys.argv and '--chin' in sys.argv[sys.argv.index('--')+1:]
neck = '--' in sys.argv and '--neck' in sys.argv[sys.argv.index('--')+1:]
if neck:
    e2=chin=True
    path=path.parent/'e2-neck'/'shiba-neck.glb'
elif chin:
    e2=True
    path=path.parent/'e2-chin'/'shiba-chin.glb'
elif e2:
    path=path.parent/'e2'/'shiba-e2.glb'
with path.open('rb') as f:
    magic,version,total=struct.unpack("<4sII",f.read(12))
    assert magic==b"glTF" and version==2 and total==path.stat().st_size
    size,tag=struct.unpack("<II",f.read(8))
    doc=json.loads(f.read(size))
    n,tag=struct.unpack("<II",f.read(8)); blob=f.read(n)
def values(idx):
    a=doc["accessors"][idx];v=doc["bufferViews"][a["bufferView"]]
    dtype={5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
    k={"VEC3":3,"VEC4":4,"MAT4":16,"SCALAR":1}[a["type"]]
    o=v.get("byteOffset",0)+a.get("byteOffset",0)
    d=np.dtype(dtype)
    result=np.ndarray((a["count"],k),buffer=blob,dtype=d,offset=o,strides=(v.get("byteStride",d.itemsize*k),d.itemsize))
    if a.get("normalized"):return result/np.iinfo(d).max
    return result
assert len(doc['skins'])==1
jcount=len(doc['skins'][0]['joints']); ntri=0
for image in doc['images']:assert 'bufferView' in image
for mesh in doc['meshes']:
    for p in mesh['primitives']:
        attr=p['attributes'];w=values(attr['WEIGHTS_0']);j=values(attr['JOINTS_0'])
        assert np.isfinite(w).all() and np.allclose(w.sum(axis=1),1,atol=1e-5)
        assert j.max()<jcount and w.min()>=0
        ntri+=doc['accessors'][p['indices']]['count']//3
        if doc['materials'][p['material']]['name'] in ('Umber iris','Orbital folds','Nose leather'):
            color=values(attr["COLOR_0"])[:,:3]
            assert np.isfinite(color).all() and color.min()>=0 and color.max()<.65 and np.ptp(color)>.004
        if doc['materials'][p['material']]['name']=='Guard hair':
            fibers=values(attr['COLOR_0'])[:,:3]
            assert np.isfinite(fibers).all() and np.ptp(fibers)>.12
            print("Pigmented guard hairs:",doc['accessors'][p['indices']]['count']//3)
        if chin and doc['materials'][p['material']]['name'] in ('Chin • short coat','Labial rim','Mouth interior'):
            color=values(attr['COLOR_0'])[:,:3]
            assert np.isfinite(color).all() and np.ptp(color)>.002 and color.min()>=0
        elif 'COLOR_0' in attr and doc['materials'][p['material']]['name'] not in ('Umber iris','Orbital folds','Guard hair','Nose leather'):
            assert (values(attr['COLOR_0'])>.99).all(),doc['materials'][p['material']]['name']
print("GLB verified:",ntri,"triangles;",jcount,"joints;",len(doc['images']),"embedded texture maps")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
rig=next(o for o in bpy.context.scene.objects if o.type=="ARMATURE")
skin=next(o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("Coat"))
def positions(o):
    dg=bpy.context.evaluated_depsgraph_get()
    mesh=o.evaluated_get(dg).data
    arr=np.zeros(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get("co",arr)
    return arr.reshape(-1,3)
hair=next(o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("Guard hairs"))
# Exercise each pivot independently after glTF import. The globe must
# rotate about its centre without pulling on either eyelid or the other eye.
details=next(o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("Eyes"))
points=positions(details)
for name in ("Eye.L","Eye.R"):
    index=details.vertex_groups[name].index
    mask=np.array([any(g.group==index and g.weight>.999 for g in v.groups)
                   for v in details.data.vertices])
    assert mask.sum()>5000
    pb=rig.pose.bones[name]
    pivot=np.asarray(pb.head)
    radius=np.linalg.norm(points[mask]-pivot,axis=1)
    assert np.allclose(radius,.014,atol=1e-6),name
    pb.rotation_mode="XYZ"
    for a in (-.19,.19):
        pb.rotation_euler.z=a
        bpy.context.view_layer.update()
        posed=positions(details)
        assert np.max(np.abs(posed[~mask]-points[~mask]))<1e-6
        assert np.allclose(np.linalg.norm(posed[mask]-pivot,axis=1),radius,atol=1e-6)
        assert np.linalg.norm(posed[mask]-points[mask],axis=1).max()>.002
    pb.rotation_euler.z=0
    bpy.context.view_layer.update()
    print(name,"verified rigid eye pivot and fixed lids",int(mask.sum()),"vertices")
rest=positions(skin)
rest_hair=positions(hair)
# The tongue should articulate without moving either lip or lower teeth.
idx=details.vertex_groups['Tongue'].index
blade=np.array([any(g.group==idx and g.weight>.999 for g in v.groups)
                for v in details.data.vertices])
pb=rig.pose.bones['Tongue']
pb.rotation_mode='XYZ'
pb.rotation_euler.x=.21
bpy.context.view_layer.update()
movement=np.linalg.norm(positions(details)-points,axis=1)
assert movement[blade].max()>.002 and movement[~blade].max()<1e-6
print("Tongue independent movement",int(blade.sum()),"vertices")
pb.rotation_euler.x=0
bpy.context.view_layer.update()
if chin:
    idx=details.vertex_groups['Jaw'].index
    lower=np.array([any(g.group==idx and g.weight>.999 for g in v.groups)
                    for v in details.data.vertices])
    from mathutils import Matrix
    from math import radians
    jaw=rig.pose.bones['Jaw']
    jaw.rotation_mode='XYZ'
    for angle in (5,9,14,0):
        jaw.rotation_euler.x=radians(angle)
        bpy.context.view_layer.update()
        dx=positions(skin)-rest
        dy=positions(details)-points
        norms=np.linalg.norm(dy,axis=1)
        assert np.isfinite(dx).all() and np.isfinite(dy).all()
        stationary=(rest[:,1]<-.16)&(rest[:,2]>.444)
        assert np.max(np.linalg.norm(dx[stationary],axis=1))<1.e-6
        if angle:
            assert norms[lower].min()>.004
            moving=positions(details)[lower]
            err=np.linalg.norm((moving[1:]-moving[0]),axis=1)-np.linalg.norm((points[lower][1:]-points[lower][0]),axis=1)
            assert np.abs(err).max()<1.e-6
        else:
            assert np.max(abs(dx))<1.e-6 and np.max(abs(dy))<1.e-6
        print('Jaw test',angle,'deg, lower teeth movement mm',round(float(norms[lower].max())*1000,3))
for name in (["Neck","Nape"] if neck else [])+["Jaw","Tail.03","Forearm.R","Shin.L","Ear.R","Ear.L","Head"]:
    pb=rig.pose.bones[name];pb.rotation_mode="XYZ";pb.rotation_euler.x=.25
    bpy.context.view_layer.update()
    dist=np.linalg.norm(positions(skin)-rest,axis=1)
    assert dist.max()>.002, name
    movement=np.linalg.norm(positions(hair)-rest_hair,axis=1)
    assert np.isfinite(movement).all() and movement.max()>.001,name
    print("Moving hair vertices:",name,int((movement>.001).sum()))
    print("Reimport deformation:",name,round(dist.max()*100,2),"cm")
    pb.rotation_euler.x=0;bpy.context.view_layer.update()
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import make_studio, coat_detail, head_detail, turn, smile_pose
make_studio(bpy.context.scene)
sc=bpy.context.scene;sc.render.resolution_percentage=100
if e2: sc.cycles.samples=14
sc.render.filepath=str(path.with_name("reimport.png"));bpy.ops.render.render(write_still=True)
head_detail(sc,"front",455,340,284,106,4)
for suffix,yaw in [("",0),("-look",8)]:
    for eye in ("Eye.L","Eye.R"):
        turn(rig,eye,"Z",yaw)
    sc.render.filepath=str(path.with_name("reimport-eyes"+suffix+".png"))
    bpy.ops.render.render(write_still=True)
for eye in ("Eye.L","Eye.R"):
    turn(rig,eye,"Z",-8)
turn(rig,"Head","X",-2.5)
smile_pose(rig)
head_detail(sc,"front",455,382,518,494,3)
sc.render.filepath=str(path.with_name("reimport-expression.png"))
bpy.ops.render.render(write_still=True)
from mathutils import Matrix
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
coat_detail(sc,rig)
sc.render.filepath=str(path.with_name("reimport-detail.png"))
bpy.ops.render.render(write_still=True)
