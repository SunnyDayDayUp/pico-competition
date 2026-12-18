from pathlib import Path
import csv,json
from PIL import Image,ImageDraw,ImageFont
out=Path('output/playwright')
actions=['走路','作揖','骑马','盘腿坐','下跪']
groups=[['李徵 · 青年','李徵 · 诗人','李徵 · 领命','李徵 · 夜奔'],['袁傪 · 松下','袁傪 · 赶路','袁傪 · 长揖','袁傪 · 同榜'],['小吏 · 引路','小吏 · 录诗'],['旧日同年'],['李徵之妻'],['孩子'],['看榜人 '+str(i+1) for i in range(4)],['官署同僚 '+str(i+1) for i in range(2)]]
rows=json.loads((out/'review.json').read_text())
assert len(set(tuple(r[:3]) for r in rows))==95
with (out/'人物库动作检查.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['造型','动作','网页帧数','抽查帧','原始动作基准检测异常帧数','截图'])
 for i,v,a,n in rows:
  file=out/f'{i}-{v}-{a}.png'
  assert file.exists()
  check=list(csv.reader(open(f'motion/check{a}.csv')))[1:]
  assert len(check)==n
  w.writerow([groups[i][v],actions[a],n,int(n*[.2,.52,.3,.8,.8][a])+1,sum(any(map(int,r[1:])) for r in check),file.name])
for short in [True,False]:
 members=[(i,v) for i,g in enumerate(groups) for v in range(len(g)) if not short or i in (0,1,4,5) and not v]
 sheet=Image.new('RGB',(1480,140+230*len(members)),'#faf8f1');dr=ImageDraw.Draw(sheet)
 def label(x,y,s,size):
  dr.text((x,y),s,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Songti.ttc',size,index=1),fill='#183834',anchor='mm')
 label(166,50,'入卷  /  人物动作',34)
 for a,t in enumerate(actions):label(307+a*259,107,t,25)
 for row,(i,v) in enumerate(members):
  y=134+230*row
  label(90,y+106,groups[i][v],22)
  for a in range(5):
   im=Image.open(out/f'{i}-{v}-{a}.png');w,h=im.size
   im=im.crop((w/2-h*.58,0,w/2+h*.58,h)).resize((250,216),Image.Resampling.LANCZOS)
   sheet.paste(im,(182+259*a,y))
 sheet.save(out/('动作速览.jpg' if short else '全部造型.jpg'),quality=93)
