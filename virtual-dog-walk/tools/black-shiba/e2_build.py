"""Blender integration of Rodin geometry with the authored armature, eyes and mouth."""
import bpy,bmesh,sys,os,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from e2_fit import adapt,weights,apply_weights,open_mouth,lip,ease
from e2_camera import root,whole,render,head_camera
from fringe import read
from studio import turn,smile_pose
from mathutils import Vector
draft='--test' in sys.argv
scene=bpy.context.scene
assert Path(bpy.data.filepath).resolve()==(root.parent/'black-shiba.blend').resolve()
bpy.context.preferences.filepaths.save_version=0
rig=next(o for o in scene.objects if o.type=='ARMATURE')
old=next(o for o in scene.objects if o.name.startswith('Coat •'))
details=next(o for o in scene.objects if o.name.startswith('Eyes, mouth'))
oldhair=next(o for o in scene.objects if o.name.startswith('Guard hairs'))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.gltf(filepath=str(root/'rodin'/'shiba.glb'))
donor=next(o for o in bpy.context.selected_objects if o.type=='MESH')
mesh=donor.data
mat=mesh.materials[0];mat.name='Black Shiba • E2'
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Specular IOR Level'].default_value=.21
for n in mat.node_tree.nodes:
    if n.type=='NORMAL_MAP':n.inputs['Strength'].default_value=.63
    if n.type=='TEX_IMAGE':
        assert n.image.packed_file
pts=read(mesh.vertices,'co',3).astype(float)*[32.35,-32.35,32.35]+[0,3.8,26.96]
mesh.calc_loop_triangles()
tri=read(mesh.loop_triangles,'vertices',3,np.int32)
tuv=read(mesh.uv_layers.active.data,'uv',2)
uv=np.zeros((len(pts),2))
uv[read(mesh.loops,'vertex_index',1,np.int32).ravel()]=tuv
assert np.max(abs(uv[read(mesh.loops,'vertex_index',1,np.int32).ravel()]-tuv))<1.e-6
new,raw=adapt(pts,old)
xyz,ref,inds,tex,inside=open_mouth(new,raw,tri,uv)
print('Mouth liner faces',inside.sum())
from e2_coat import paint,groom
pixels=paint(root,mat,xyz,ref,inds,tex,inside)
mesh=bpy.data.meshes.new('Rodin • fitted surface')
mesh.from_pydata((xyz*[.01,-.01,.01]).tolist(),[],inds.tolist())
mesh.materials.append(mat)
liner=bpy.data.materials['Buccal lining']
liner.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.005,.0021,.0038,1)
liner.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.026
mesh.materials.append(liner)
mesh.polygons.foreach_set('material_index',inside.astype(np.int32))
mesh.polygons.foreach_set('use_smooth',np.ones(len(inds),bool))
layer=mesh.uv_layers.new(name="UVMap")
layer.data.foreach_set('uv',tex.ravel().astype(np.float32))
mesh.update()
assert not mesh.validate(verbose=True)
skin=bpy.data.objects.new('Coat • E2',mesh)
scene.collection.objects.link(skin)
names,w=weights(xyz,ref,rig)
apply_weights(skin,names,w)
def bind(o):
    o.parent=rig
    mod=o.modifiers.new('Skin binding','ARMATURE');mod.object=rig
bind(skin)
for o in (donor,oldhair,old):bpy.data.objects.remove(o,do_unlink=True)
# Keep original pivoted eyes, lids, canines, incisors and independent tongue.
bm=bmesh.new()
bm.from_mesh(details.data)
removed=[]
for face in bm.faces:
    name=details.data.materials[face.material_index].name
    if name not in {'Orbital folds','Umber iris','Ivory','Tongue','Buccal lining','Vibrissae'}:
        removed.append(face)
bmesh.ops.delete(bm,geom=removed,context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bm.to_mesh(details.data);bm.free()
details.name="Eyes, mouth and whiskers • E2"
# The old iris and the new socket meet at the orbital margin.
# Recess the outer silver edge, soften the iris reflection and tuck in the tongue.
group=details.vertex_groups['Tongue'].index
for vertex in details.data.vertices:
    if any(g.group==group and g.weight>.8 for g in vertex.groups):
        vertex.co.y+=.0037
        vertex.co.z-=.0012
teeth_positions=set()
for poly in details.data.polygons:
    if details.data.materials[poly.material_index].name=='Ivory':teeth_positions.update(poly.vertices[:])
for i in teeth_positions:
    v=details.data.vertices[i]
    if any(g.group==details.vertex_groups['Head'].index and g.weight>.99 for g in v.groups):
        v.co.z-=.0031
    if v.co.y<-.343 and abs(v.co.x)<.012:
        v.co.y+=.0044
        v.co.z-=.0017
mask=np.zeros(len(details.data.vertices),bool)
for poly in details.data.polygons:
    if details.data.materials[poly.material_index].name=='Orbital folds':
        mask[list(poly.vertices)]=True
# Conform the bases of each of the 26 real whisker tubes to the new pads.
from e2_fit import get_surface
bpy.context.view_layer.update()
face_bvh=get_surface(skin)
tubes=sorted({v for poly in details.data.polygons if details.data.materials[poly.material_index].name=='Vibrissae' for v in poly.vertices})
assert len(tubes)==26*55
coords=read(details.data.vertices,'co',3)*100
for group in np.array(tubes).reshape(26,11,5):
    base=coords[group[0]].mean(0)
    sign=np.sign(base[0])
    hit=face_bvh.ray_cast((7.0*sign,float(base[1]),float(base[2])),(-sign,0,0),6.6)[0]
    if hit is None:hit=face_bvh.find_nearest(base)[0]
    delta=np.asarray(hit)-base
    delta[0]-=.036*sign
    coords[group]+=delta*(1-np.linspace(0.,.88,11))[:,None,None]

dx=abs(coords[:,0])-2.84;dz=coords[:,2]-47.074
radius=((dx/.89)**2+((dz-.09-.14*dx)/.57)**2)**.5
coords[:,1]+=mask*(.101*ease(radius,1.12,1.61))
details.data.vertices.foreach_set('co',np.ascontiguousarray(coords*.01,np.float32).ravel())
details.data.update()
attr=details.data.color_attributes.active_color
if attr and attr.domain=='POINT':
    c=read(attr.data,'color',4);c[mask,:3]*=.84
    iris=np.zeros(len(mask),bool)
    for poly in details.data.polygons:
        if details.data.materials[poly.material_index].name=='Umber iris':iris[list(poly.vertices)]=True
    spark=np.exp(-((dx+.17)/.098)**2-((dz-.244)/.097)**2)
    c[iris,:3]=np.minimum(c[iris,:3]+spark[iris,None]*.31,.58)
    attr.data.foreach_set('color',c.ravel())

bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
details.select_set(True);bpy.context.view_layer.objects.active=details
bpy.ops.object.material_slot_remove_unused()
# Blend smooth-shaded muzzle facets and soften the generated neck tufts.
bm=bmesh.new();bm.from_mesh(skin.data)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
vs=[]
for v in bm.verts:
    xx,yy,zz=v.co*100
    if (20<zz<39.6 and -yy>8) or (zz>46 and zz<50 and -yy<26 and -yy>17) or (abs(xx)<1.5 and 48.7<zz<52):
        vs.append(v)
for i in range(4):
    bmesh.ops.smooth_vert(bm,verts=vs,factor=.48,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.to_mesh(skin.data);bm.free()
skin.data.update()
xyz=read(skin.data.vertices,'co',3)*[100,-100,100]
bpy.data.materials['Guard hair'].name='Unlinked groom'
hair=groom(skin,xyz,ref,inds,tex,inside,pixels)
bind(hair)
bpy.context.view_layer.update()
scene.cycles.samples=9
if draft:
    for label in ('side','rear','whole','head-quarter','smile','open'):
        if label in ('whole','side','rear'):whole(scene,{'whole':-43,'side':-90,'rear':174}[label],size=1440)
        elif label=='open':head_camera(scene,'head-front')
        else:head_camera(scene,'head-quarter' if label=='smile' else label)
        if label=='smile':smile_pose(rig)
        scene.render.resolution_percentage=48
        import tempfile
        render(scene,Path(tempfile.gettempdir())/('shiba-e2-'+label+'-test.png'))
else:
    bpy.ops.object.select_all(action='DESELECT')
    for o in [skin,details,hair,rig]:o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    # Keep the unweighted root for motion clips while excluding the four IK controls.
    rig.data.bones['Root'].use_deform=True
    bpy.ops.export_scene.gltf(filepath=str(root/'shiba-e2.glb'),export_format='GLB',use_selection=True,
                              export_apply=True,export_animations=False,export_def_bones=True,export_image_format='AUTO')
    rig.data.bones['Root'].use_deform=False
    from posing import ensure_foot_drivers
    ensure_foot_drivers(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'shiba-e2.blend'),compress=True)

