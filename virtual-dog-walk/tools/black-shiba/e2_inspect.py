"""Open the downloaded E2 GLB, record dimensions, and render actual geometry in four views."""
from pathlib import Path
import bpy, sys, numpy as np, json
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from e2_camera import whole,render,root,head_camera
from studio import make_studio
folder=root/'rodin'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(folder/'shiba.glb'))
scene=bpy.context.scene
meshes=[o for o in scene.objects if o.type=='MESH']
points=[]
for o in meshes:
    xyz=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',xyz)
    m=np.array(o.matrix_world)
    points.append(xyz.reshape(-1,3)@m[:3,:3].T+m[:3,3])
xyz=np.concatenate(points)
assert np.all(np.isfinite(xyz))
bounds=np.stack((xyz.min(0),xyz.max(0)))
lo,hi=bounds
center=(lo+hi)*.5
ntri=sum(len(o.data.loop_triangles) for o in meshes)
report=dict(meshes=[o.name for o in meshes],materials=[m.name for m in bpy.data.materials],
            images=[(im.name,list(im.size)) for im in bpy.data.images],triangles=ntri,verts=len(xyz),bounds=bounds.tolist())
print(report,flush=True)
(folder/'inspection.json').write_text(json.dumps(report,indent=2))
objects=[o for o in list(scene.objects) if not o.parent]
pivot=bpy.data.objects.new('Inspection',None)
scene.collection.objects.link(pivot)
for o in objects:o.parent=pivot
s=float(.625/max(hi-lo))
pivot.scale=(s,)*3
pivot.location=Vector((0,-.041,.269))-s*Vector(center)
bpy.context.view_layer.update()
make_studio(scene)
scene.cycles.samples=6
for a in (0,-90,180,-42):
    whole(scene,a,6,800)
    scene.camera.data.lens=98
    render(scene,folder/('inspect-%s.png'%a))

for name in ('head-quarter','head-front','head-side'):
    head_camera(scene,name)
    scene.render.resolution_percentage=56
    scene.cycles.samples=9
    render(scene,folder/(name+'.png'))
