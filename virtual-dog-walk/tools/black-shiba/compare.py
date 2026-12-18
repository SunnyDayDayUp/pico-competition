"""Run from virtual-dog-walk with Pillow, NumPy, SciPy and imageio-ffmpeg."""
from io import BytesIO
import subprocess
import numpy as np
from scipy import ndimage
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path

def capture(t):
    raw=subprocess.check_output([get_ffmpeg_exe(),'-loglevel','error','-ss',str(t),
        '-i','references/clips/01-final-render.mp4','-vf','crop=1100:830:270:30',
        '-frames:v','1','-f','image2pipe','-vcodec','png','-'])
    im=Image.open(BytesIO(raw)).convert('RGB')
    labels,_=ndimage.label(np.min(np.asarray(im),axis=2)<177)
    main=np.bincount(labels.ravel())[1:].argmax()+1
    y,x=ndimage.find_objects(labels)[main-1]
    r=.56*max(x.stop-x.start,y.stop-y.start)
    a,b=(x.start+x.stop)/2,(y.start+y.stop)/2
    return im.crop((a-r,b-r,a+r,b+r)).resize((600,600),Image.Resampling.LANCZOS)
root=Path('models/black-shiba')
sheet=Image.new('RGB',(2430,1280),'#161921')
detail=Image.new('RGB',(1470,850),'#161921')
font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',20)
for j,(ref,v,t) in enumerate([('three','portrait',14.20),('profile','side',4.41),('face','face',14.70),('back','back',6.91)]):
 for i,f in enumerate([None,root/(v+'.png')]):
  im=(capture(t) if i==0 else Image.open(f)).convert('RGB').resize((600,600),Image.Resampling.LANCZOS)
  sheet.paste(im,(j*610,i*640+40))
  label=(f'01-final-render   /   {t:.2f} s' if i==0 else 'Blender   /   '+v)
  ImageDraw.Draw(sheet).text((j*610+10,i*640+7),label,font=font)
  if j<3:
   x,y=[(276,16),(10,48),(262,18)][j]
   detail.paste(im.crop((x,y,x+244,y+212)).resize((488,424)),(j*490,i*426))
for im,n in [(sheet,'comparison'),(detail,'closeup')]:
 im.save(root/(n+".jpg"),quality=96)

mouth=Image.new("RGB",(1206,600),"#161921")
mouth.paste(capture(15.45),(0,0))
mouth.paste(Image.open(root/"mouth.png").convert("RGB").resize((600,600),Image.Resampling.LANCZOS),(606,0))
mouth.save(root/"mouth-comparison.jpg",quality=96)
