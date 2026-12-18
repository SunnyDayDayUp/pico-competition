"""Render E2 or the chin revision with the previously calibrated video cameras."""
from pathlib import Path
import sys,bpy
from mathutils import Matrix
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from studio import set_view,reference_pose,turn,smile_pose
out=Path(sys.argv[-1])
out.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
scene.cycles.samples=15
scene.render.image_settings.file_format='PNG'
scene.render.resolution_x=scene.render.resolution_y=1040
scene.render.resolution_percentage=100
for label,view,x,y,width in [('4.41','side',126,137,237),('14.20','portrait',387,122,224),('15.45','face',385,129,240)]:
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    set_view(scene,view)
    reference_pose(rig,view)
    if label=='15.45':
        turn(rig,'Head','Z',-7)
        turn(rig,'Head','X',-2.55)
        smile_pose(rig)
    cam=scene.camera.data
    cam.lens*=600/width
    cam.shift_x=(cam.shift_x*600+x-300)/width
    cam.shift_y=(cam.shift_y*600+300-y)/width
    scene.render.filepath=str(out/('ref-'+label+'.png'))
    bpy.ops.render.render(write_still=True)
