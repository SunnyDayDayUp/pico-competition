"""Blender E2 lower mandible refinement. Read only the approved E2 asset."""
import bpy,bmesh,sys,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import chin_surface as chin
from chin_views import inspect
from e2_fit import apply_weights,ease,bell
from fringe import read
from mathutils import Vector
from mathutils.bvhtree import BVHTree
src=base.parents[1]/'models'/'black-shiba'/'e2'
out=src.with_name('e2-chin')
out.mkdir(exist_ok=True)
assert Path(bpy.data.filepath).resolve()==(src/'shiba-e2.blend').resolve()
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
skin,details,hair=[next(o for o in scene.objects if o.name.startswith(key)) for key in ['Coat','Eyes, mouth','Guard hairs']]
body=skin.data
co=read(body.vertices,'co',3)*[100,-100,100]
tri=read(body.polygons,'vertices',3,np.int32)
sel=read(body.polygons,'material_index',1,np.int32).ravel()==0
uv=read(body.uv_layers.active.data,'uv',2).reshape(-1,3,2)
names=[g.name for g in skin.vertex_groups]
w=np.zeros((len(co),len(names)),np.float32)
for v in body.vertices:
    for g in v.groups:w[v.index,g.group]=g.weight
co,tri,uv,w,loop=chin.cut(co,tri[sel],uv[sel],w)
# Direct sampling of the packed E2 surface pigment at the shared cut.
image=next(n.image for n in skin.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('Sable'))
n=image.size[0]
data=np.empty(n*n*4,np.float32)
image.pixels.foreach_get(data)
coords=(uv.reshape(-1,2)*n).astype(int).clip(0,n-1)
colors=np.zeros_like(co)
colors[tri.ravel()]=data.reshape(n,n,4)[coords[:,1],coords[:,0],:3]
del data
points,tri,mat,uv,W,pig=chin.rebuild(co,tri,uv,w,loop,names,colors)
mesh=bpy.data.meshes.new('E2 • continuous lower muzzle')
mesh.from_pydata((points*[.01,-.01,.01]).tolist(),[],tri.tolist())
for m in body.materials:mesh.materials.append(m)
for title,rough,spec in [('Chin • short coat',.94,.10),('Labial rim',.54,.22),('Mouth interior',.84,.055)]:
    m=bpy.data.materials.new(title)
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Specular IOR Level'].default_value=spec
    c=tree.nodes.new('ShaderNodeVertexColor')
    c.layer_name='Chin pigment'
    tree.links.new(c.outputs['Color'],bs.inputs['Base Color'])
    mesh.materials.append(m)
mesh.polygons.foreach_set('material_index',mat.astype(np.int32))
mesh.polygons.foreach_set('use_smooth',np.ones(len(mat),bool))
layer=mesh.uv_layers.new(name='UVMap')
layer.data.foreach_set('uv',np.ascontiguousarray(uv.ravel(),np.float32))
ca=mesh.color_attributes.new(name='Chin pigment',type='BYTE_COLOR',domain='POINT')
ca.data.foreach_set('color_srgb',np.ascontiguousarray(np.c_[pig.clip(0,1),np.ones(len(pig))],np.float32).ravel())
mesh.update(calc_edges=True)
assert not mesh.validate(verbose=True)
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
def local(e):
    a=e.verts[0].co*100
    return -a.y>28.97 and 37.7<a.z<43.6
bad=[e for e in bm.edges if local(e) and not e.is_manifold]
print('nonmanifold',len(bad),[(tuple(round(y*100,3) for y in e.verts[0].co),len(e.link_faces)) for e in bad[:4]],flush=True)
assert not bad
bm.to_mesh(mesh);bm.free()
skin.data=mesh
skin.vertex_groups.clear()
apply_weights(skin,names,W)
mesh.update()
bpy.context.view_layer.update()
# Fit the lower canine pair, incisors and tongue inside the new rolled edge.
d=details.data
bm=bmesh.new();bm.from_mesh(d)
def subset(label):
    return set(v for f in bm.faces if d.materials[f.material_index].name==label for v in f.verts)
# Discard the flat internal mouth shell. The new mesh includes a continuous cavity.
bmesh.ops.delete(bm,geom=list(subset('Buccal lining')),context='VERTS')
bm.to_mesh(d);bm.free()
d.update()
teeth=set()
for poly in d.polygons:
    if d.materials[poly.material_index].name=='Ivory':teeth.update(poly.vertices[:])
for i in teeth:
    v=d.vertices[i]
    if any(g.group==details.vertex_groups['Jaw'].index for g in v.groups):
        v.co.y+=.0033
        v.co.x*=.947
        if abs(v.co.x)<.009:
            v.co.z-=.00155-.00085*ease(abs(v.co.x)*100,0,.80)
    else:
        v.co.y+=.001
        v.co.z+=.0039+.0026*ease(v.co.z*100,41.50,41.91)
from chin_teeth import canines
canines(details)
tongue=details.vertex_groups['Tongue'].index
for v in d.vertices:
    if any(g.group==tongue for g in v.groups):
        v.co.y+=.0032
        v.co.z-=.00195*ease(-v.co.y*100,31.8,34.9)
        v.co.z+=.00065*ease(abs(v.co.x)*100,.17,1.05)
        v.co.x*=1.085
# Resettle the whisker bases on the new cheek.
bpy.context.view_layer.update()
tree=BVHTree.FromPolygons([v.co*100 for v in mesh.vertices],tri[mat!=4].tolist(),all_triangles=True)
tubes=sorted({i for f in d.polygons if d.materials[f.material_index].name=='Vibrissae' for i in f.vertices})
for tube in np.array(tubes).reshape(26,11,5):
    root=np.mean([d.vertices[int(i)].co[:] for i in tube[0]],0)*100
    if chin.signed(root*[1,-1,1])<-.05: continue
    sign=np.sign(root[0])
    loc=tree.ray_cast((7.0*sign,root[1],root[2]),(-sign,0,0),6.6)[0]
    if loc is None:loc=tree.find_nearest(root)[0]
    delta=Vector(loc)-Vector(root)
    delta.x-=.046*sign
    for j,ring in enumerate(tube):
        for i in ring:d.vertices[int(i)].co+=delta*(.01*(1-.097*j))
d.update()
# Only touch the strands whose original attachment fell inside the cut.
h=hair.data
roots=read(h.vertices,'co',3).reshape(-1,3,3)[:,:2].mean(1)*[100,-100,100]
mask=chin.signed(roots)>-.03
print('replace',mask.sum(),flush=True)
bm=bmesh.new()
bm.from_mesh(h);bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.faces[int(i)] for i in np.flatnonzero(mask)],context='FACES')
bm.to_mesh(h);bm.free()
h.update()
bpy.context.view_layer.update()
from chin_fur import graft
graft(skin,hair,pig)
bpy.context.view_layer.update()
if '--draft' in sys.argv:
    inspect(sys.argv[-1],True,'--quick' in sys.argv)
else:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    for o in [skin,details,hair,rig]:o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    rig.data.bones['Root'].use_deform=True
    bpy.ops.export_scene.gltf(filepath=str(out/'shiba-chin.glb'),export_format='GLB',use_selection=True,
                              export_apply=True,export_animations=False,export_def_bones=True,export_image_format='AUTO')
    rig.data.bones['Root'].use_deform=False
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'shiba-chin.blend'),compress=True)
