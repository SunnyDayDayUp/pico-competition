"""Use the bundled VSE H.264 encoder for the first ten seconds of the study."""
import bpy,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
seq=s.sequence_editor_create()
farewell='farewell' in sys.argv
frames=sorted(Path('/tmp/rujuan-farewell' if farewell else '/tmp/rujuan-movie').glob('r-????.png'))
assert len(frames)==(228 if farewell else 240),len(frames)
strip=seq.strips.new_image(name='Opening',filepath=str(frames[0]),channel=1,frame_start=1)
for p in frames[1:]:strip.elements.append(p.name)
strip.frame_final_duration=len(frames)
s.frame_start=1;s.frame_end=len(frames)
s.render.resolution_x=936;s.render.resolution_y=624;s.render.resolution_percentage=100
s.render.fps=12 if farewell else 24
s.view_settings.view_transform='Standard'
s.render.filepath=str(root/'stories/sangetsuki-demo/previews'/('farewell-v0.3-reel.mp4' if farewell else 'reunion-v0.3-opening.mp4'))
s.render.use_file_extension=True
if hasattr(s.render.image_settings,'media_type'):s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.ffmpeg.audio_codec='NONE'
bpy.ops.render.render(animation=True)
