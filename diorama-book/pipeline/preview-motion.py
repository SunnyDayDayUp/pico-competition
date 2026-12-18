"""Render the opening of the 38s GLB study for offline review."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
folder=Path(__file__).resolve().parents[1]/'stories/sangetsuki-demo'
bpy.ops.wm.open_mainfile(filepath=str(folder/'build/reunion-v0.3.blend'))
s=bpy.context.scene
s.render.film_transparent=False
s.render.use_persistent_data=True
s.render.resolution_x=936;s.render.resolution_y=624
s.render.resolution_percentage=100
s.cycles.samples=4
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.cycles.use_animated_seed=False
cam=s.camera
cam.data.lens=57
cam.location=Vector((-.025,-.91,.51))
cam.rotation_euler=(Vector((-.017,0,.069))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath='/tmp/rujuan-movie/r-'
s.render.image_settings.file_format='PNG'
s.render.image_settings.compression=14
s.frame_start=0;s.frame_end=239;s.frame_step=1
if 'checks' in sys.argv:
    for i in [19,130,212]:
        s.frame_set(i)
        s.render.filepath='/tmp/rujuan-check-%d.png'%i
        bpy.ops.render.render(write_still=True)
else:bpy.ops.render.render(animation=True)
