"""Short, silent 1x detail reel from the actual long-edition scenes."""
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
import bpy,json,tempfile,sys
root=Path(__file__).resolve().parents[1]/'stories/sangetsuki-long'
pages=json.loads((root/'book.json').read_text())['pages']
cache=Path(tempfile.gettempdir())/'rujuan-reel-07'
cache.mkdir(exist_ok=True)
# Number, offset, duration, camera and centre (cm).
clips=[
 (2,0,4,None,None),(2,5.5,4,None,None),(2,13,3,None,None),
 (4,2,2,None,None),(4,13,3,None,None),(4,19,5,None,None),
 (4,37,5,(11,-34,14),(16,-9,6.3)),
 (8,10,6,None,None),(8,17,3,(8,-38,13),(13,-6,5.9))]
def frames(i):
    return [cache/f'{i:02}-{j:04}.png' for j in range(round(clips[i][2]*12))]
def render(i):
    n,start,duration,cam,at=clips[i]
    stem=pages[n-1]['id']+'-v0.7'
    bpy.ops.wm.open_mainfile(filepath=str(root/'build'/(stem+'.blend')))
    s=bpy.context.scene
    if cam:
        s.camera.location=Vector(cam)*.01
        s.camera.rotation_euler=(Vector(at)*.01-s.camera.location).to_track_quat('-Z','Y').to_euler()
        s.camera.data.lens=56
    s.render.use_persistent_data=True
    s.cycles.samples=2;s.cycles.max_bounces=2;s.cycles.use_animated_seed=False
    s.render.resolution_x=900;s.render.resolution_y=600;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.compression=8
    for j,path in enumerate(frames(i)):
        s.frame_set(round(start*24)+j*2)
        if i in (1,5,7):
            a=(.24 if i!=5 else -.22)*sin(pi*j/(len(frames(i))-1))
            s.camera.location=Vector((.94*sin(a),-.94*cos(a),.56))
            s.camera.rotation_euler=(Vector((0,-.01,.082))-s.camera.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
def encode():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    paths=[p for i in range(len(clips)) for p in frames(i)]
    assert all(p.is_file() for p in paths)
    seq=s.sequence_editor_create()
    strip=seq.strips.new_image(name='Review',filepath=str(paths[0]),channel=1,frame_start=1)
    for p in paths[1:]:strip.elements.append(p.name)
    strip.frame_final_duration=len(paths)
    s.frame_start=1;s.frame_end=len(paths)
    s.render.resolution_x=900;s.render.resolution_y=600;s.render.resolution_percentage=100
    s.render.fps=12;s.view_settings.view_transform='Standard'
    s.render.filepath=str(root/'previews'/'sangetsuki-v0.7.mp4')
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.audio_codec='NONE'
    bpy.ops.render.render(animation=True)
for arg in sys.argv[sys.argv.index('--')+1:]:
    if arg=='encode':encode()
    elif arg=='all':
        for i in range(len(clips)):render(i)
    else:render(int(arg))
