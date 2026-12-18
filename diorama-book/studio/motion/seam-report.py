import csv
from pathlib import Path
with Path('output/playwright/衣片复核.csv').open('w',encoding='utf-8-sig') as out:
 w=csv.writer(out)
 w.writerow(['几何模板','动作','检查帧数','双袖开边或退化面异常帧','下摆与靴代理','下摆与手','下摆与小腿代理','下摆与坐骑及缰绳','下摆自交'])
 lines=[line.split() for line in Path('/tmp/seams.log').read_text().splitlines() if line.endswith('closed')]
 assert len(lines)==40
 for key,i,n,status in lines:
  hits=[list(map(int,l.split())) for l in Path(f'/tmp/dress-{i}-{key}.csvout').read_text().splitlines()]
  assert len(hits)==int(n) and not any(map(sum,hits))
  w.writerow([key,['走路','作揖','骑马','盘腿坐','下跪'][int(i)],n,0,*map(sum,zip(*hits))])
