"""Matched, unmodified Cycles views of the original or fitted character."""
from pathlib import Path
import sys,bpy
from mathutils import Matrix
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from studio import head_camera,smile_pose,turn,reference_pose,set_view
from e2_camera import whole,render,root
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
assert not rig.animation_data or not rig.animation_data.action
original=Path(bpy.data.filepath).stem=='black-shiba'
out=root/('original' if original else 'fitted')
out.mkdir(exist_ok=True)
scene.cycles.samples=12
for name in ('whole','front','back','side','head-front','head-side','head-quarter','smile','portrait','back-clip','profile-clip','pose'):
    if name in ('whole','front','back','side'):
        whole(scene,{'whole':-43,'front':0,'back':172,'side':-90}[name],6,1050)
    elif name in ('portrait','back-clip','profile-clip'):
        mode={'portrait':'portrait','back-clip':'back','profile-clip':'side'}[name]
        set_view(scene,mode);reference_pose(rig,mode)
        scene.render.resolution_x=scene.render.resolution_y=990
        scene.render.resolution_percentage=100
    elif name=='pose':
        whole(scene,-42,10,1024)
        for n,a,d in [('Head','Z',20),('Head','X',-3),('Forearm.R','X',-32),('UpperArm.R','X',28),('Ear.L','Y',13),('Tail.03','X',14)]:
            turn(rig,n,a,d)
        smile_pose(rig)
    else:
        if name=='smile':
            turn(rig,'Head','X',-2.5)
            smile_pose(rig)
        head_camera(scene,name if name!='smile' else 'head-quarter')
        scene.render.resolution_percentage=81
    render(scene,out/(name+'.png'))
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
