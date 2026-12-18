"""Create and test a static input for Rodin 3D Editing without saving the source scene."""
import bpy, bmesh, sys, json, struct, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
from studio import head_camera, make_studio, aim
from mathutils import Vector
root=src.parents[1]/"models"/"black-shiba"
out=root/"rodin-e"
out.mkdir(exist_ok=True)
path=out/"shiba-edit-input.glb"
assert Path(bpy.data.filepath).resolve()==(root/"black-shiba.blend").resolve()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
protected=[root/"black-shiba.blend",root/"black-shiba.glb"]
hashes=[sha(p) for p in protected]
scene=bpy.context.scene
coat=next(x for x in scene.objects if x.name.startswith("Coat •"))
features=next(x for x in scene.objects if x.name.startswith("Eyes, mouth"))
rig=next(x for x in scene.objects if x.type=="ARMATURE")
assert not rig.animation_data or not rig.animation_data.action
rig.data.pose_position='REST'
coat.modifiers['Contour subdivision'].levels=1
bpy.context.view_layer.update()
# The working object has no dependency on the character rig. Keep the outer
# corneal caps as landmarks so a mesh editor can see the intended expression.
bpy.ops.object.select_all(action='DESELECT')
dg=bpy.context.evaluated_depsgraph_get()
parts=[]
for object_,n in ((coat,'Body'),(features,'Landmarks')):
    mesh=bpy.data.meshes.new_from_object(object_.evaluated_get(dg),depsgraph=dg)
    mesh.transform(object_.matrix_world)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    weights=bm.verts.layers.deform.active
    if weights is not None:
        bm.verts.layers.deform.remove(weights)
    if object_==features:
        keep={'Nose leather','Orbital folds','Umber iris','Ivory toe fur','Smoky claw keratin','Paw pads'}
        remove=[]
        for face in bm.faces:
            mat=mesh.materials[face.material_index].name
            if (mat not in keep or
                (mat=='Orbital folds' and len(face.verts)==3) or
                (mat=='Umber iris' and face.calc_center_median().y>-.289)):
                remove.append(face)
        bmesh.ops.delete(bm,geom=remove,context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    assert not mesh.validate()
    obj=bpy.data.objects.new(n,mesh)
    scene.collection.objects.link(obj)
    obj.select_set(True)
    parts.append(obj)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
obj=parts[0]
obj.name='Shiba edit surface'
obj.data.name='Neutral standing shiba'
bpy.ops.object.material_slot_remove_unused()
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
    export_skins=False,export_animations=False,export_extras=False,export_cameras=False,
    export_lights=False,export_apply=True)
with path.open('rb') as f:
    magic,ver,total,size,chunk=struct.unpack('<4sIII4s',f.read(20))
    assert (magic,ver,total,chunk)==(b'glTF',2,path.stat().st_size,b'JSON')
    doc=json.loads(f.read(size))
assert len(doc['nodes'])==1 and len(doc['meshes'])==1 and not doc.get('skins') and not doc.get('animations')
assert len(doc['images'])==2 and all('bufferView' in i for i in doc['images'])
assert all('uri' not in b for b in doc['buffers'])
prims=doc['meshes'][0]['primitives']
assert all('JOINTS_0' not in p['attributes'] and 'WEIGHTS_0' not in p['attributes'] for p in prims)
counts={doc['materials'][p['material']]['name']:doc['accessors'][p['indices']]['count']//3 for p in prims}
assert set(counts)==keep|{'Double coat'} and counts['Orbital folds']==10752,counts
print('Surface:',counts,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
scene=bpy.context.scene
assert len(scene.objects)==1
obj=next(iter(scene.objects))
assert obj.type=='MESH' and not obj.data.validate()
assert len(obj.data.polygons)==sum(counts.values())
scene.render.image_settings.file_format='PNG'
make_studio(scene)
scene.cycles.samples=10
scene.render.resolution_percentage=65
for k in ['whole','head-quarter','head-front','head-side']:
    if k=='whole':
        cam=scene.camera
        cam.location=(-1.12,-1.50,.59)
        aim(cam,Vector((0,-.04,.27)))
        cam.data.lens=86;cam.data.shift_x=cam.data.shift_y=0
    else:
        head_camera(scene,k)
    scene.render.filepath=str(out/(k+'-input.png'))
    bpy.ops.render.render(write_still=True)
assert [sha(p) for p in protected]==hashes
report={'stage':'Rodin input only','source_sha256':dict(zip([p.name for p in protected],hashes)),
    'static_glb_sha256':sha(path),'triangles':counts,'total':sum(counts.values()),
    'embedded_images':len(doc['images']),'size_bytes':path.stat().st_size,'reimported':True}
(out/'input-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
