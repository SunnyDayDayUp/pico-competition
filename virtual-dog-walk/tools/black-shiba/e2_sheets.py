"""Layout of labelled, matched 3D renders and their source frames."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
folder=Path(__file__).resolve().parents[2]/'models'/'black-shiba'/'e2'
bg='#101a24';ivory='#f5f7f8';grey='#b0c0cb';green='#8fe1c5';amber='#f4b273'
def sheet(w,h,title):
    global im, d
    im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
    label(28,46,title,34,ivory)
def label(x,y,t,size,color):
    font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',size)
    d.text((x,y),t,font=font,fill=color,anchor='lm')
def tile(x,y,file,w,h):
    obj=Image.open(folder/file).convert('RGB')
    k=min(w/obj.width,h/obj.height)
    obj=obj.resize((round(k*obj.width),round(k*obj.height)),Image.Resampling.LANCZOS)
    color=obj.getpixel((0,0)); d.rectangle((x,y,x+w-1,y+h-1),fill=color)
    im.paste(obj,(x+(w-obj.width)//2,y+(h-obj.height)//2))
def save(filename):
    im.save(folder/filename,quality=96,subsampling=0)
sheet(1888,1610,'黑柴   /   头部精修对照')
for i,(t,col,sub) in enumerate([('原版  ·  A',grey,'original'),('Rodin 直接输出',amber,'rodin'),('E2  ·  融合并绑定',green,'fitted')]):
    x=28+616*i;label(x,104,t,26,col)
    for j,pose in enumerate(['front','quarter','side']):
        tile(x,137+477*j,sub+'/head-'+pose+'.png',600,461)
label(28,1581,'中心列保留生成时的头部偏转。两侧均使用中立站姿。三列使用相同的灯光和近似机位。',22,grey)
save('heads.jpg')
sheet(1692,1832,'黑柴   /   录屏与模型')
for i,(t,col,sub) in enumerate([('录屏参考',amber,'inputs'),('原版  ·  A',grey,'original'),('E2  ·  融合并绑定',green,'fitted')]):
    x=28+550*i;label(x,103,t,25,col)
    for j,(pose,stamp) in enumerate([('portrait','14.20'),('profile-clip','4.41'),('back-clip','6.91')]):
        name='clip-'+stamp if i==0 else pose
        tile(x,138+549*j,sub+'/'+name+'.png',535,535)
label(28,1798,'参考帧依次为 14.20 秒、4.41 秒和 6.91 秒。两版 Blender 渲染使用相同机位和试摆，姿势与录屏略有差异。',21,grey)
save('comparison.jpg')
sheet(1660,1285,'黑柴   /   E2 骨骼和毛发检查')
for i,(name,txt) in enumerate([('fitted/pose','Blender  ·  转头、抬爪与摆尾'),('reimport-expression','GLB  ·  张嘴与吐舌'),('reimport-eyes','GLB  ·  中立视线'),('reimport-eyes-look','GLB  ·  双眼转动 8°')]):
    x=25+i%2*814;y=101+(i//2)*828
    label(x,y,txt,25,green if i!=0 else amber)
    tile(x,y+30,name+'.png',797,774 if i<2 else 298)
save('motion.jpg')
