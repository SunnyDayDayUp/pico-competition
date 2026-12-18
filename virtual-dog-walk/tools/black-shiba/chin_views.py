"""Matched mouth cameras for E2 and its independent lower jaw revision."""
import sys,bpy
from math import sin,cos,radians
from mathutils import Vector,Matrix
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import turn,smile_pose,aim,head_camera,coat_detail
def inspect(out,small=True,quick=False):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    scene=bpy.context.scene
    cam=scene.camera
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    scene.cycles.samples=6 if small else 16
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=520 if small else 1000
    scene.render.resolution_y=346 if small else 666
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
    cam.data.shift_x=cam.data.shift_y=0
    for angle in ([0,9] if small else [0,5,9,14]):
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        if angle:
            if angle==9:smile_pose(rig)
            else:
                turn(rig,'Jaw','X',angle)
                turn(rig,'Tongue','X',angle*1.1)
                pb=rig.pose.bones['Tongue']
                m=pb.matrix.copy();m.translation+=Vector((0,.002,.0102))*(angle/9)
                pb.matrix=m
                bpy.context.view_layer.update()
        for name,az,el in [('front',0,6),('side',-90,3),('angle',-37,4),('low',-40,-27),('bottom',0,-52),('opposite',77,-2)]:
            if quick and name in ('opposite','bottom'):continue
            if not angle and quick and name=='front':continue
            a,e=radians(az),radians(el)
            target=Vector((0,-.320,.420 if angle else .425))
            cam.location=target+Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))*.54
            aim(cam,target)
            cam.data.lens=155 if name in ('side','opposite') else 131
            scene.render.filepath=str(out/f'{name}-{angle}.png')
            bpy.ops.render.render(write_still=True)
    if not small:
        for name in ['quarter','front','side','portrait']:
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update()
            if name=='portrait':
                coat_detail(scene,rig)
            else:
                if name!='side':smile_pose(rig)
                head_camera(scene,'head-'+name)
                scene.render.resolution_percentage=74
            scene.render.filepath=str(out/f'head-{name}.png')
            bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    inspect(args[0],'--draft' in args)
