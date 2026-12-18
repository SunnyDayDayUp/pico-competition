"""blender -b --factory-startup --python-exit-code 1 -P pipeline/build.py -- front side overhead"""
import bpy,sys,json,time
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from paper import stock
import reunion, figures
folder=here.parent/'stories/sangetsuki-demo'
cfg=json.loads((folder/'scenes/reunion.json').read_text())
for sub in ['previews','build']:(folder/sub).mkdir(exist_ok=True)
name='reunion-v'+cfg['revision']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
paper=stock()
obs=[part.bake(paper) for part in reunion.build(cfg)]
cast=figures.caravan(cfg)
lit=paper.copy()
lit.name='Lantern rice paper'
bs=lit.node_tree.nodes.get('Principled BSDF')
bs.inputs['Emission Color'].default_value=(1,.383,.056,1)
bs.inputs['Emission Strength'].default_value=4
for part in cast:
    obs.append(part.bake(lit if part.name.startswith('28 ') else paper))
lamp=sum((v.co for v in obs[-1].data.vertices),Vector())/len(obs[-1].data.vertices)
bpy.ops.object.light_add(type='POINT',location=lamp+Vector((0,-.0037,.0036)))
warm=bpy.context.object
warm.name='Lantern glow'
# glTF exports luminous intensity (cd), Cycles renders radiant power (W).
warm.data.energy=.00145*4*3.14159265/683
warm.data.color=(1,.36,.066)
warm.data.shadow_soft_size=.006
warm.data.use_shadow=False
print('geometry',len(obs),sum(len(ob.data.polygons) for ob in obs),flush=True)
out=folder/'build'/name
bpy.ops.export_scene.gltf(filepath=str(out)+'.glb',export_format='GLB',export_yup=True,
    export_vertex_color='ACTIVE',export_animations=False,export_cameras=False,export_lights=True,export_image_format='AUTO')
warm.data.energy=.034
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=10
scene.cycles.max_bounces=3
scene.cycles.use_denoising=True
scene.render.resolution_x=1320;scene.render.resolution_y=880
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Dusk')
scene.world.color=(.46,.54,.75)
def point_at(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(loc,energy,size,col):
    bpy.ops.object.light_add(type='AREA',location=loc)
    ob=bpy.context.object
    ob.data.energy=energy;ob.data.shape='DISK';ob.data.size=size
    ob.data.color=col
    point_at(ob,(0,0,.08))
bpy.ops.object.light_add(type='AREA',location=(-.175,-.046,.128))
rim=bpy.context.object
rim.data.energy=.062
rim.data.size=.034
rim.data.color=(1,.55,.214)
point_at(rim,(-.118,-.07,.076))
light((-.44,-.22,.49),4.7,.31,(1,.79,.57))
light((.1,.38,.4),8.4,.32,(1,.83,.66))
light((.45,-.41,.29),2.9,.38,(.65,.76,1))
bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,-.001))
ground=bpy.context.object;ground.name='Preview only - table'
mat=bpy.data.materials.new('Slate');mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.026,.014,.011,1)
ground.data.materials.append(mat)
bpy.ops.object.camera_add()
cam=bpy.context.object;scene.camera=cam
cam.data.lens=62;cam.data.clip_start=.005
def aim(tag):
    cam.location=Vector(cfg['views'][tag])*.01
    cam.data.lens=54 if tag=='side' else 61
    if tag=='detail':
        cam.data.lens=52
        point_at(cam,(-.119,-.07,.073))
    else:point_at(cam,(0,0,.072))
# Set a useful viewport and keep studio equipment out of the editable scene view.
for ob in scene.objects:
    if ob not in obs:ob.hide_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.shading.color_type='VERTEX'
            view.region_3d.view_distance=.83
            view.region_3d.view_location=(0,0,.075)
            view.overlay.show_overlays=False
aim('front')
bpy.ops.wm.save_as_mainfile(filepath=str(out)+'.blend',compress=True)
for tag in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['front']):
    aim(tag)
    scene.render.filepath=str(folder/'previews'/(name+'-'+tag+'.png'))
    bpy.ops.render.render(write_still=True)

# Reuse the studio lighting to review the companion separately, outside spread 1.
for ob in obs:ob.hide_render=True
warm.hide_render=True
rim.hide_render=True
props=[part.bake(paper) for part in figures.scribe()]
bpy.ops.object.select_all(action='DESELECT')
for ob in props:ob.select_set(True)
bpy.context.view_layer.objects.active=props[0]
bpy.ops.export_scene.gltf(filepath=str(folder/'build'/'farewell-scribe.glb'),export_format='GLB',
    use_selection=True,export_vertex_color='ACTIVE',export_yup=True,export_animations=False)
cam.location=(.056,-.102,.061)
cam.data.lens=55
point_at(cam,(.007,0,.015))
scene.render.filepath=str(folder/'previews'/'farewell-scribe.png')
bpy.ops.render.render(write_still=True)
