"""Sheet inputs are unmodified clip crops and matched Blender cameras."""
from pathlib import Path
import sys
from PIL import Image,ImageFont,ImageDraw
output=Path(__file__).resolve().parents[2]/'models'/'black-shiba'/'e2-neck'
source=Path(sys.argv[1])
old,new=source/'before',source/'after'
ref=output/'frames'
mint='#94e5c5';white='#f4f6f6';grey='#b7c5d1';sand='#f8c287'
def title(w,h,text,labels):
    global canvas,draw
    canvas=Image.new('RGB',(w,h),'#111d26')
    draw=ImageDraw.Draw(canvas)
    label(29,48,text,34,white)
    for x,txt,color in labels:label(x,112,txt,26,color)
def label(x,y,txt,size,color):
    font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',size)
    draw.text((x,y),txt,anchor='lm',font=font,fill=color)
def tile(d,name,x,y,size,region=None):
    img=Image.open(d/(name+'.png')).convert('RGB')
    if region:
        img=img.crop(tuple(round(k*img.width/316) for k in region))
    canvas.paste(img.resize((size,size),Image.Resampling.LANCZOS),(x,y))
def save(name):
    canvas.save(output/name,quality=96,subsampling=0)
cols=[(28,'录屏参考',sand),(604,'下巴精修版',grey),(1180,'颈部精修版',mint)]
title(1768,1328,'黑柴 E2   /   颈前轮廓',cols)
for i,d in enumerate([ref,old,new]):
    x=cols[i][0]
    tile(d,'4.41',x,150,560)
    tile(d,'4.41',x,724,560,(16,91,187,262))
label(28,1306,'原录屏 4.41 秒。下排放大同一区域，录屏与模型的头部俯仰略有不同。',21,grey)
save('comparison.jpg')
title(1768,1908,'黑柴 E2   /   侧面、斜前方与正面',cols)
for i,d in enumerate([ref,old,new]):
    for j,stamp in enumerate(['4.41','14.20','15.45']):
        tile(d,stamp,cols[i][0],150+574*j,560)
label(28,1879,'录屏依次为 4.41 秒、14.20 秒、15.45 秒。右侧两列使用相同的姿势、相机和灯光。',21,grey)
save('reference.jpg')
title(1500,1636,'黑柴 E2   /   颈部活动检查',[(28,'抬头张嘴',white),(514,'低头',white),(1000,'侧前方',white)])
for i,d in enumerate([old,new]):
    y=149+i*731
    label(28,y+25,'调整前' if i==0 else '颈部精修',26,grey if i==0 else mint)
    for j,name in enumerate(['stretch','bend','turn']):
        tile(d,name,28+486*j,y+54,472)
        box=[(65,126,202,182),(75,155,212,211),(137,148,274,204)][j]
        img=Image.open(d/(name+'.png')).convert('RGB')
        crop=img.crop(tuple(round(k*img.width/316) for k in box))
        canvas.paste(crop.resize((472,193),Image.Resampling.LANCZOS),(28+486*j,y+533))
save('motion.jpg')
