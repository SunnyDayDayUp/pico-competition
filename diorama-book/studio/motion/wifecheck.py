from pathlib import Path
import numpy as np,sys,json,csv
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
for a in range(5):
 file=Path('/tmp/wcheck'+str(a))
 meta=json.loads(file.with_suffix('.json').read_text())
 rows=[]
 values=np.fromfile(file,dtype='f').reshape(-1,sum(n for n,f in meta.values()),3)
 for j,v in enumerate(values):
  b={};k=0
  for name,(n,f) in meta.items():
   b[name]=tree(v[k:k+n],np.array(f).reshape(-1,3));k+=n
  def hit(x,y):return int(bool(b[x].overlap(b[y])))
  def anyhit(group,others):return int(any(hit(i,l) for i in group for l in others))
  assert not any('silk' in name for name in b), 'Unexpected scarf mesh'
  assert all(name in b for name in ['wife-bodice','wife-knot-0','wife-knot-1','wife-tie-0','wife-tie-1'])
  D=['skirt'];S=['closed-sleeve-0','closed-sleeve-1']
  rows.append([anyhit(S,D),hit(*S),anyhit(S,['horse']) if a==2 else 0,anyhit(D,['hands','boots','shins']+(['horse'] if a==2 else []))])
 print(a,len(rows),np.sum(rows,0),flush=True)
 np.savetxt('/tmp/wout%d'%a,rows,fmt='%d')
with (root.parent/'output/playwright/李徵之妻-衣片检测.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['动作','帧','袖与裙','左右袖','袖与马','裙与手靴小腿及马'])
 for i,action in enumerate(['走路','作揖','骑马','盘腿坐','下跪']):
  for j,line in enumerate(Path('/tmp/wout%d'%i).read_text().splitlines(),1):
   w.writerow([action,j,*line.split()])
