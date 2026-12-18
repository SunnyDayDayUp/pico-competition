from PIL import Image,ImageDraw
import glob
from pathlib import Path
out=Path('output/playwright')
files=sorted(out.glob('?-?-?.png'))
a=Image.new('RGB',(1100,190*((len(files)+4)//5)),'white')
for k,p in enumerate(files):
 im=Image.open(p);w,h=im.size
 a.paste(im.crop((w/2-h*.58,0,w/2+h*.58,h)).resize((220,190)),(k%5*220,k//5*190))
a.save(out/'grid.png')
