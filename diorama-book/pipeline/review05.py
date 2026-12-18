"""Render a silent motion review at original speed; use Blender background mode."""
import bpy,sys,tempfile
from pathlib import Path
from mathutils import Vector
folder=Path(__file__).resolve().parents[1]/'stories/sangetsuki-long'
work=Path(tempfile.gettempdir())/'sangetsuki-motion-05'
work.mkdir(exist_ok=True)
clips=[('night-road',0,22),('rustle',0,16),('eastbound',10,31),('riverside',5,25)]
def render(index,from_sec=0):
    page,start,end=clips[index]
    bpy.ops.wm.open_mainfile(filepath=str(folder/'build'/(page+'-v0.5.blend')))
    s=bpy.context.scene
    s.render.use_persistent_data=True
    s.cycles.samples=2;s.cycles.max_bounces=2;s.cycles.use_animated_seed=False
    s.render.resolution_x=864;s.render.resolution_y=576;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.compression=10
    # Tighter fixed camera so the movement is readable on small displays.
    target=[(-.043,-.042,.063),(-.043,-.042,.063),(.003,-.031,.078),(0,-.035,.067)][index]
    s.camera.location=[(-.043,-.633,.41),(-.043,-.633,.41),(.004,-.632,.344),(0,-.886,.421)][index]
    s.camera.rotation_euler=(Vector(target)-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera.data.lens=(61,61,70,54)[index]
    for k in range(max(round(12*from_sec),12*start),12*end):
        s.frame_set(2*k)
        s.render.filepath=str(work/f'{index}-{k:04}.png')
        bpy.ops.render.render(write_still=True)

def encode():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    seq=s.sequence_editor_create()
    frames=[work/f'{i}-{j:04}.png' for i,(_,a,b) in enumerate(clips) for j in range(12*a,12*b)]
    assert all(p.is_file() for p in frames)
    strip=seq.strips.new_image(name='Review',filepath=str(frames[0]),channel=1,frame_start=1)
    for p in frames[1:]:strip.elements.append(p.name)
    strip.frame_final_duration=len(frames)
    s.frame_start=1;s.frame_end=len(frames)
    s.render.resolution_x=864;s.render.resolution_y=576;s.render.resolution_percentage=100
    s.render.fps=12;s.view_settings.view_transform='Standard'
    s.render.filepath=str(folder/'previews'/'sangetsuki-v0.5.mp4')
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.audio_codec='NONE'
    bpy.ops.render.render(animation=True)
for arg in sys.argv[sys.argv.index('--')+1:]:
    if arg=='encode':encode()
    else:
        clip,_,start=arg.partition('@')
        render(int(clip)-1,float(start or 0))
