"""Render the eight calibrated head views from a saved Blender file.
Pass an output directory after --. The source scene is left untouched on disk.
"""
from pathlib import Path
import bpy,sys
from mathutils import Vector,Quaternion,Matrix
from math import sin,cos,radians
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import turn
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root.mkdir(parents=True,exist_ok=True)
# azimuth, elevation, roll, px per cm, distance (cm), horizontal & vertical shifts
params={
    "straight": (0.26047, 8.44679, -1.42055, 25.35245, 53.97653, 228.1865, 321.68709),
    "quarter": (-31.68778, 3.82273, -3.85726, 27.23329, 40.35344, 251.78745, 308.08292),
    "other": (26.3365, 8.19685, 0.99344, 25.11854, 42.83772, 220.09419, 321.05175),
    "three": (-68.02477, 1.22574, -3.21127, 24.65147, 37.90724, 186.10486, 306.62389),
    "side": (-93.17702, 1.25555, -5.37214, 25.59163, 49.0471, 152.89624, 293.85547),
    "low": (-40.43416, -21.8955, 1.73548, 23.47381, 38.40567, 232.65004, 345.01572),
    "over": (-0.99865, 48.00038, 0.13188, 25.28279, 49.39329, 238.15695, 275.25882),
    "eyes": (0.03703, 12.75556, -0.78241, 42.74071, 20.09694, 228.90882, 313.18855),
}
scene=bpy.context.scene
cam=scene.camera
scene.cycles.samples=16
scene.render.resolution_x=906
scene.render.resolution_y=1288
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
rig=next(o for o in scene.objects if o.type=='ARMATURE')
rig.animation_data_create().action=bpy.data.actions['Relaxed pant']
scene.frame_set(1)
def shot(name,args):
    az,el,tilt,k,d,cx,cy=args
    a,b,t=map(radians,(az,el,tilt))
    target=Vector((0,-.28,.468));cam.location=target+d*.01*Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    cam.rotation_euler=((target-cam.location).to_track_quat('-Z','Y')@Quaternion((0,0,1),-t)).to_euler()
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
    cam.data.lens=36*d*k/453
    cam.data.shift_x=(453/2-cx)/453
    cam.data.shift_y=(cy-644/2)/453
    scene.render.filepath=str(root/(name+'.png'));bpy.ops.render.render(write_still=True)
for name,data in params.items():
    shot(name,data)

# Keep the head fixed when isolating the jaw rotation and tongue motion.
rig.animation_data_clear()
for bone in ("Jaw","Tongue"):
    rig.pose.bones[bone].matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
for angle in (0,6):
    if angle:
        turn(rig,"Jaw","X",angle)
        turn(rig,"Tongue","X",1.6)
        t=rig.pose.bones['Tongue']
        m=t.matrix.copy()
        m.translation+=Vector((0,.004,.004))
        t.matrix=m
        bpy.context.view_layer.update()
    for name in ('straight','quarter','side','low'):
        shot(name+str(angle),params[name])
