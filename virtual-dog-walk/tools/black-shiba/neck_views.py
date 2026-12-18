"""Matched render crops of the neck using the calibrated clip angles and a neutral rig."""
from pathlib import Path
import bpy,sys
from math import radians,sin,cos
from mathutils import Matrix,Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from studio import set_view,reference_pose,aim,turn,smile_pose

def run(out,draft=False):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    cam=sc.camera
    sc.render.image_settings.file_format='PNG'
    sc.cycles.samples=6 if draft else 14
    sc.render.resolution_x=sc.render.resolution_y=474 if draft else 950
    sc.render.resolution_percentage=100
    cam.data.sensor_fit='HORIZONTAL'
    shots=[('4.41','side',161,192,316), ('14.20','portrait',357,184,318),
           ('15.45','face',356,180,318),('profile',None,-91,3,0),('turn',None,-58,0,0),
           ('open',None,93,-6,9),('stretch',None,74,0,9),('bend',None,66,7,0)]
    for key,view,x,y,w in shots:
        if draft and key in ('stretch','bend','15.45'):continue
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        if view:
            set_view(sc,view)
            reference_pose(rig,view)
            if view=='face':
                turn(rig,'Head','Z',-7);turn(rig,'Head','X',-2.55)
                smile_pose(rig)
            c=cam.data
            c.lens*=600/w
            c.shift_x=(c.shift_x*600+x-300)/w
            c.shift_y=(c.shift_y*600+300-y)/w
        else:
            az,el=radians(x),radians(y)
            at=Vector((0,-.253,.389))
            if key=='stretch':
                turn(rig,'Neck','X',-5)
                turn(rig,'Nape','X',-8)
                turn(rig,'Head','X',-6)
                at.z+=.02
            if key=='bend':
                turn(rig,'Neck','X',5)
                turn(rig,'Nape','X',8)
                turn(rig,'Head','X',6)
                at.z-=.018
            if w:smile_pose(rig)
            cam.location=at+1.28*Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
            cam.data.shift_x=cam.data.shift_y=0
            cam.data.lens=36*1.28/(.265 if key in ('stretch','bend') else .244)
            aim(cam,at)
        sc.render.filepath=str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    run(sys.argv[-1],'--draft' in sys.argv)
