"""Neutral stance reference and repeatable model inspection cameras."""
from pathlib import Path
from math import cos,sin,radians
import bpy,sys
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from studio import aim,turn,head_camera
root=Path(__file__).resolve().parents[2]/"models"/"black-shiba"/"e2"
def whole(scene,az=-43,pitch=8,size=1920):
    cam=scene.camera
    at=Vector((0,-.041,.269))
    a,e=radians(az),radians(pitch)
    cam.location=at+2.23*Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.data.type='PERSP'
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    cam.data.lens=111 if abs(az)!=90 else 103
    cam.data.shift_x=cam.data.shift_y=0
    aim(cam,at)
    scene.render.resolution_percentage=100
    scene.render.resolution_x=scene.render.resolution_y=size
def render(scene,path):
    scene.render.filepath=str(path)
    scene.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    assert not rig.animation_data or not rig.animation_data.action
    turn(rig,"Nape","Z",-4)
    turn(rig,"Head","Z",-5)
    turn(rig,"Head","X",-1)
    for i,rot in enumerate([(6,-17,11),(8,11,0),(-1,14,1),(-5,13,9)],1):
        for ax,angle in zip("XYZ",rot):
            if angle:turn(rig,"Tail.%02d"%i,ax,angle)
    whole(scene)
    scene.cycles.samples=20
    render(scene,root/'inputs'/'standing.png')
