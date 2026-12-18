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
for file in sorted(Path('/tmp').glob(f'dress-{a}-*')):
 if file.suffix:continue
 raw=np.fromfile(file,dtype='f').reshape(len(p),-1,3)
 faces=(np.arange(raw.shape[1]//4)[:,None]*4+np.array([0,1,2,0,2,3])).reshape(-1,3)
 rows=[]
 for j,v in enumerate(raw):
  robe=tree(v,faces)
  hit=robe.overlap(robe)
  count=sum(1 for x,y in hit if x<y and not np.any(np.all(v[faces[x]][:,None]==v[faces[y]][None,:],axis=2)))
  counts=[len(robe.overlap(tree(p[j,i],r))) if len(i) else 0 for i,r in groups[1:4]+groups[5:]]
  rows.append([*counts,count])
 print(file.name,np.count_nonzero(rows,axis=0),flush=True)
 np.savetxt(str(file)+".csvout",rows,fmt="%i")
