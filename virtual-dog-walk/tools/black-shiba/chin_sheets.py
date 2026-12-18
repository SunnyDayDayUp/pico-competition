"""Compose comparison sheets using the original E2 and revised Blender renders."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
scratch=Path(sys.argv[1])
model=Path(__file__).resolve().parents[2]/'models'/'black-shiba'
out=model/'e2-chin'
old,new=scratch/'fullold',scratch/'fullnew'
ivory='#F4F6F4';gray='#AFBECB';green='#9BE9CE';amber='#F2C18A'
def label(x,y,message,size,color):
    font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',size)
    draw.text((x,y),message,font=font,fill=color,anchor='lm')
def start(w,h,title,subtitle):
    global im,draw
    im=Image.new('RGB',(w,h),'#111D26')
    draw=ImageDraw.Draw(im)
    label(32,47,title,36,ivory)
    label(32,98,subtitle,22,gray)
def tile(x,y,path,w,h,box=None):
    src=Image.open(path).convert('RGB')
    if box:src=src.crop(box)
    assert abs(src.width/src.height-w/h)<.003
    im.paste(src.resize((w,h),Image.Resampling.LANCZOS),(x,y))
def save(name):
    im.save(out/(name+'.jpg'),quality=95,subsampling=0)
def columns(names,width):
    for j,(text,color) in enumerate(names):
        label(32+(width+16)*j,158,text,28,color)
pair=[('E2 原版',gray),('下巴精修',green)]
start(1680,1844,'黑柴 E2   /   下巴与唇缘','同一相机、灯光和骨骼姿势。三组均张嘴 9°，从侧前方逐步转到下方。')
columns(pair,800)
for i,p in enumerate([old,new]):
    for j,name in enumerate(['angle-9','side-9','bottom-9']):
        tile(32+i*816,195+549*j,p/(name+'.png'),800,533)
save('comparison')
start(1656,1820,'黑柴 E2   /   录屏与头部模型','录屏分别截于 15.45 秒、14.20 秒和 4.41 秒。两版模型共用机位，头部俯仰和开口幅度与录屏略有差异。')
columns([('录屏参考',amber),*pair],520)
for i,(stamp,x,y,w) in enumerate([('15.45',372,127,230),('14.20',387,122,224),('4.41',126,137,236)]):
    path=(out if i==0 else model/'e2'/'inputs')/('clip-'+stamp+'.png')
    r=w//2
    tile(32,195+536*i,path,520,520,(x-r,y-r,x+r,y+r))
    for j,p in enumerate([old,new]):
        tile(568+j*536,195+536*i,p/('ref-'+stamp+'.png'),520,520)
save('reference')
start(1680,1844,'黑柴 E2   /   下颌开合','从左至右分别为闭嘴、微张、自然张嘴和大幅张嘴。各列仅改变下颌和舌头的姿势。')
columns([(f'{d}°',green) for d in (0,5,9,14)],392)
for j,d in enumerate((0,5,9,14)):
    for i,name in enumerate(['front','angle','side','opposite','low','bottom']):
        tile(32+j*408,195+i*270,new/(name+'-'+str(d)+'.png'),392,261)
save('poses')
