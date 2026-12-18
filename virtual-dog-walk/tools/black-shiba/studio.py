"""Comparison cameras and temporary evaluation poses. All distances are metres."""
from math import radians, sin, cos
import bpy
from mathutils import Vector, Matrix
from anatomy import VIEWS

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def set_view(scene,name):
    cam=scene.camera
    if name=="front":
        params=(0,3.5,9.1,300,289,0,0)
    else:
        params=VIEWS[name]
    az,el,k,cx,cy,_,_=params; a,b=radians(az),radians(el)
    at=Vector((0,-.04,.27))
    cam.location=at+2.10*Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    aim(cam,at);cam.data.type="PERSP";cam.data.sensor_width=36
    cam.data.lens=36*k*210/600
    cam.data.shift_x=(300-cx)/600;cam.data.shift_y=(cy-300)/600

def make_studio(scene):
    scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.view_settings.view_transform="Standard";scene.view_settings.look="None"
    scene.world=bpy.data.worlds.new("Neutral reference environment");scene.world.use_nodes=True
    tree=scene.world.node_tree
    bg=tree.nodes["Background"];bg.inputs[0].default_value=(.73,.78,.84,1);bg.inputs[1].default_value=.39
    back=tree.nodes.new("ShaderNodeBackground");back.inputs[0].default_value=(.68,.68,.68,1)
    ray=tree.nodes.new("ShaderNodeLightPath");mix=tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(ray.outputs["Is Camera Ray"],mix.inputs[0])
    tree.links.new(bg.outputs[0],mix.inputs[1]);tree.links.new(back.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes["World Output"].inputs["Surface"])
    for name,pos,energy,size in [("Window",(-.50,-1.04,1.20),18,.71),
                                 ("Bounce",(.64,-.42,.62),5.4,.74),
                                 ("Overhead",(.36,.54,1.20),11,.91)]:
        data=bpy.data.lights.new(name,"AREA");data.energy=energy;data.shape="DISK";data.size=size
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
        o.location=pos;aim(o,(0,-.06,.27));o.hide_set(True)
    cam=bpy.data.objects.new("Reference camera",bpy.data.cameras.new("Perspective"))
    scene.collection.objects.link(cam);scene.camera=cam;set_view(scene,"portrait");cam.hide_set(True)
    scene.render.resolution_x=1152;scene.render.resolution_y=1152;scene.render.resolution_percentage=100

def turn(rig,name,axis,degrees):
    pb=rig.pose.bones[name];m=Matrix.Rotation(radians(degrees),4,axis)
    m.translation=pb.head-m@pb.head
    pb.matrix=m@pb.matrix;bpy.context.view_layer.update()

def reference_pose(rig,view):
    if view not in VIEWS:return
    _,_,_,_,_,yaw,pitch=VIEWS[view]
    # The quarter views show the same braced forelimbs and a trailing hind leg.
    # Only the stills use these FK offsets. The saved bind pose is symmetric.
    for name,w in [("Nape",.30),("Head",.70)]:
        turn(rig,name,"Z",-yaw*w);turn(rig,name,"X",-pitch*w)
    # Tail rotations are relative to the same unmodified six-joint spiral.
    rotations={
        "side":[(9,-2,-2),(0,7,-1),(1,3,-2)],
        "back":[(2,0,-7),(11,16,-21),(3,-13,-23),(-1,-23,-14)],
        "portrait":[(6,-17,11),(8,11,0),(-1,14,1),(-5,13,9)]
    }
    for i,angles in enumerate(rotations.get(view,rotations["portrait"]),1):
        for axis,angle in zip("XYZ",angles):
            if angle:turn(rig,"Tail.%02d"%i,axis,angle)
    if view=="back":
        turn(rig,"Head","X",9)
        turn(rig,"Nape","X",5)
        turn(rig,"Head","Z",-5)
    for suffix,s in [(".L",1),(".R",-1)]:
        if view in ("portrait","face","side","back"):
            turn(rig,"Thigh"+suffix,"X",s*.7+5.45 if view=="side" else (-s*5+5 if view=="back" else -s*7.2))
            turn(rig,"UpperArm"+suffix,"X",s*1.6+.45 if view=="side" else -s*1.32+2.0)
        if view=="side":
            turn(rig,"Shin"+suffix,"X",1.1)
            turn(rig,"Hock"+suffix,"X",-8.7)
            turn(rig,"HindPaw"+suffix,"X",3.5-s*.7)
        if view in ("portrait","face"):
            turn(rig,"Thigh"+suffix,"Y",-s*(5.5 if s<0 else 1.2))
            turn(rig,"Hock"+suffix,"Y",-s*3.8)
            turn(rig,"Forearm"+suffix,"Y",s*2.12)
            turn(rig,"FrontPaw"+suffix,"Z",s*9)

def coat_detail(scene,rig):
    set_view(scene,"portrait")
    reference_pose(rig,"portrait")
    # Fill the frame optically so single hairs remain visible at 1:1.
    camera=scene.camera.data
    x,y,width=388,147,285
    camera.lens*=600/width
    camera.shift_x=(camera.shift_x*600+x-300)/width
    camera.shift_y=(camera.shift_y*600+300-y)/width
    scene.render.resolution_x=scene.render.resolution_y=1280
    scene.render.resolution_percentage=100

def head_camera(scene,view):
    """Close studies of the neutral expression, in centimetres."""
    az,el,dist,k,ctr,w,h,xy={
        "head-front":(0,5.7,63,24.6,(0,25,46.7),916,701,(455,350)),
        "head-side":(-93,7.2,61,28,(0,29,46.7),845,651,(365,317)),
        "head-quarter":(-36,5,65,24.6,(0,29,46.7),795,644,(375,318))
    }[view]
    a,b=radians(az),radians(el)
    at=Vector((ctr[0],-ctr[1],ctr[2]))*.01
    cam=scene.camera
    cam.location=at+.01*dist*Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    aim(cam,at)
    cam.data.lens=36*dist*k/w
    cam.data.shift_x=(w/2-xy[0])/w
    cam.data.shift_y=(xy[1]-h/2)/w
    scene.render.resolution_x=w*2
    scene.render.resolution_y=h*2

def head_detail(scene,view,x,y,w,h,factor):
    head_camera(scene,"head-"+view)
    cam=scene.camera.data
    w0=scene.render.resolution_x/2
    h0=scene.render.resolution_y/2
    cam.lens*=w0/w
    cam.shift_x=(cam.shift_x*w0+x-w0/2)/w
    cam.shift_y=(cam.shift_y*w0+h0/2-y)/w
    scene.render.resolution_x=w*factor
    scene.render.resolution_y=h*factor

def smile_pose(rig):
    turn(rig,"Jaw","X",9)
    turn(rig,"Tongue","X",9.9)
    t=rig.pose.bones["Tongue"]
    m=t.matrix.copy()
    m.translation+=Vector((0,.002,.0102))
    t.matrix=m
    bpy.context.view_layer.update()

def face_poses(rig):
    """Keep static editing examples in the blend. Leave the bind pose active."""
    data=rig.animation_data_create()
    for name,parts in (("Relaxed pant",("Head","Jaw","Tongue")),
                       ("Side glance",("Eye.L","Eye.R"))):
        action=bpy.data.actions.new(name)
        action.use_fake_user=True
        data.action=action
        if name=="Relaxed pant":
            turn(rig,"Head","X",-2.5)
            smile_pose(rig)
        else:
            for part in parts:turn(rig,part,"Z",8)
        for part in parts:
            pb=rig.pose.bones[part]
            rot="rotation_quaternion" if pb.rotation_mode=="QUATERNION" else "rotation_euler"
            for prop in ("location",rot):
                pb.keyframe_insert(data_path=prop,frame=1,group=part)
        data.action=None
        action.asset_mark()
        for part in parts:rig.pose.bones[part].matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
    # Clear the pose action only. Removing animation_data would also erase IK drivers.
    data.action=None

def render_views(scene,out):
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    def reset():
        for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
        for name in rig.keys():
            if name.startswith("IK."):rig[name]=0.0
        rig.update_tag();bpy.context.view_layer.update()
    for view in ["portrait","side","face","back","front"]:
        reset();set_view(scene,view);reference_pose(rig,view)
        scene.render.filepath=str(out/(view+".png"));bpy.ops.render.render(write_still=True)
    reset()
    for view in ("head-front","head-side","head-quarter"):
        head_camera(scene,view)
        scene.render.filepath=str(out/(view+".png"))
        bpy.ops.render.render(write_still=True)
    reset()
    head_detail(scene,"front",455,340,284,106,4)
    scene.render.filepath=str(out/"eyes.png")
    bpy.ops.render.render(write_still=True)
    head_detail(scene,"quarter",328,302,126,100,6)
    scene.render.filepath=str(out/"iris.png")
    bpy.ops.render.render(write_still=True)
    turn(rig,"Head","X",-2.5)
    smile_pose(rig)
    head_detail(scene,"front",455,382,518,494,3)
    scene.render.filepath=str(out/"expression.png")
    bpy.ops.render.render(write_still=True)
    reset()
    set_view(scene,"face")
    reference_pose(rig,"face")
    turn(rig,"Head","Z",-7)
    turn(rig,"Head","X",-2.55)
    smile_pose(rig)
    scene.render.resolution_x=scene.render.resolution_y=960
    scene.render.filepath=str(out/"mouth.png")
    bpy.ops.render.render(write_still=True)
    reset()
    coat_detail(scene,rig)
    scene.render.filepath=str(out/"coat-detail.png")
    bpy.ops.render.render(write_still=True)
    reset()
    scene.render.resolution_x=scene.render.resolution_y=940
    turn(rig,"Nape","Z",-12);turn(rig,"Head","Z",-10);turn(rig,"Jaw","X",12)
    turn(rig,"Tongue","X",-4.6)
    tongue=rig.pose.bones["Tongue"]
    m=tongue.matrix.copy()
    m.translation+=Vector((-.003,-.008,0))
    tongue.matrix=m
    bpy.context.view_layer.update()
    turn(rig,"Ear.L","Y",12);turn(rig,"Tail.02","Y",12)
    name="IK.Front.R";rig[name]=1;rig.update_tag();bpy.context.view_layer.update()
    target=rig.pose.bones[name];m=target.matrix.copy();m.translation+=Vector((-.006,-.043,.072))
    target.matrix=m;bpy.context.view_layer.update()
    set_view(scene,"portrait");scene.render.filepath=str(out/"pose-check.png")
    bpy.ops.render.render(write_still=True)
