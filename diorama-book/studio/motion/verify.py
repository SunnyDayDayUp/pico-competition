"""Run in Blender. Check the decoded web meshes, after welding and quantization."""
from pathlib import Path
import numpy as np,sys,struct,gzip,json,csv
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
a=int(sys.argv[-1])
data=(root.parents[1]/'stories/sangetsuki-long/media'/json.loads((root/'clips.json').read_text())[a]).read_bytes()
n=struct.unpack_from('<I',data,12)[0]
m=json.loads(data[20:20+n])['extras']
b=gzip.decompress(data[n+28:]);N=m['vertices'];L=m['indices']
f=np.frombuffer(b,'<u2',L).reshape(-1,3);tag=np.frombuffer(b,'u1',N,2*L)
p=np.frombuffer(b,'<i2',offset=L*2+4*N).reshape(m['frames'],N+4,3).cumsum(0,dtype=np.int16).astype('f')*.0001
def group(t):
 faces=f[np.isin(tag[f[:,0]],t)]
 ids,r=np.unique(faces,return_inverse=True)
 return ids,r.reshape(-1,3)
groups=[group(t) for t in [[0,11],[5,6],[7],[8],[10],[12]]]
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
with (root/f'check{a}.csv').open('w') as h:
 w=csv.writer(h);w.writerow(['帧','靴与袍','手与袍','小腿与袍','袖口与袍','坐骑及缰绳与袍','袍面相交','小腿未接触靴'])
 for j,v in enumerate(p):
  tr=[tree(v[i],r) if len(i) else None for i,r in groups]
  robe=tr[0]
  counts=[len(robe.overlap(t)) if t else 0 for t in tr[1:]]
  ids,q=groups[0];points=v[ids]
  count=sum(1 for x,y in robe.overlap(robe) if x<y and not np.any(np.all(points[q[x]][:,None]==points[q[y]][None,:],axis=2)))
  left=tr[3].overlap(tr[1])
  feet=set(int(groups[3][1][x,0])//56 for x,y in left)
  w.writerow([j+1,*counts,count,int(len(feet)<2)])
