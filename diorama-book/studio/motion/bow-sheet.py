from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import csv
out=Path('output/playwright')
names=[a[0] for a in list(csv.reader((out/'人物库动作检查.csv').open(encoding='utf-8-sig')))[1::5]]
shot=sorted(out.glob('bow-?-?.png'));assert len(shot)==len(names)==19
sheet=Image.new('RGB',(1440,1380),'#f8f6ee');d=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Songti.ttc',21,index=1)
for j,p in enumerate(shot):
 im=Image.open(p);w,h=im.size
 im=im.crop((w/2-h*.27,h*.27,w/2+h*.27,h*.61)).resize((344,218),Image.Resampling.LANCZOS)
 x,y=360*(j%4),276*(j//4)
 sheet.paste(im,(x+8,y+8));d.text((x+180,y+247),names[j],fill='#183834',font=font,anchor='mm')
d.text((1260,1230),'作揖  ·  第 102 帧',font=font,fill='#183834',anchor='mm')
sheet.save(out/'十九造型-袖口复查.jpg',quality=94);sheet.resize((864,828)).save(out/'bowcheck.png')
