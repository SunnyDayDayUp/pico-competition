"""Render the second page or a short, silent review reel."""
from pathlib import Path
import bpy,sys
from mathutils import Vector
folder=Path(__file__).resolve().parents[1]/'stories/sangetsuki-demo'
bpy.ops.wm.open_mainfile(filepath=str(folder/'build/farewell-v0.3.blend'))
s=bpy.context.scene
s.render.use_persistent_data=True
s.cycles.use_animated_seed=False;s.cycles.max_bounces=2;s.cycles.samples=6
s.render.image_settings.file_format='PNG'
s.render.image_settings.compression=15
cam=s.camera
def aim(tag):
    pos,target,lens={
      'front':((-.024,-.91,.51),(-.006,0,.067),54),
      'ink':((-.055,-.324,.167),(-.106,-.072,.059),50),
      'road':((.087,-.53,.411),(-.035,.01,.061),54),
      'people':((-.03,-.471,.214),(-.104,-.061,.074),56)
    }[tag]
    cam.location=pos;cam.data.lens=lens
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
if 'movie' in sys.argv:
    s.cycles.samples=4;s.frame_step=2
    s.render.resolution_x=936;s.render.resolution_y=624
    root=Path('/tmp/rujuan-farewell')
    root.mkdir(exist_ok=True)
    # All passages are played in real time. Four cuts avoid shortening the pauses in the GLB.
    for tag,first,last in [('ink',1,5),('people',30,33),('front',39,43),('road',43,47),('front',47,51)]:
        if 'fold-only' in sys.argv and first!=39:continue
        aim(tag);s.frame_start=first*24;s.frame_end=last*24-1
        s.render.filepath=str((Path('/tmp/rujuan-fold') if 'fold-only' in sys.argv else root)/'r-')
        bpy.ops.render.render(animation=True)
else:
    for tag,t in [('front',6),('ink',3.5),('people',20),('road',44),('front',51)]:
        aim(tag)
        s.frame_set(round(t*24))
        s.render.filepath=str(folder/'previews'/('farewell-v0.3-'+('end' if t==51 else tag)+'.png'))
        bpy.ops.render.render(write_still=True)
