"""Build SHA-addressed glTF motion data for the studio. Per-frame positions in 0.1 mm units."""
import os,sys,json,numpy as np,gzip,hashlib,struct
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]/'人物库/基准/v1/动作/重制'
sys.path.insert(0,str(root))
scene=int(sys.argv[1])
if scene==4:import flow as k
else:import four as k
tags=[]
for name,n,*_ in k.meta:
 key=name.split('.')[0].split(' ')[0]
 if '资产' in name or key in ['袖缘','袖里','大袖','拢袖']:continue
 tags.extend([key]*n)
tags=np.array(tags)
assert len(tags)==len(k.P)
# Pose reference frame at the neck, fit axes to original face samples.
ids=k.idx['head'][::23]
P=k.P[ids].astype(float)
inv=np.linalg.pinv(np.c_[P,np.ones(len(P))])
local=np.array([[0,.004,1.529,1],[.1,.004,1.529,1],[0,.104,1.529,1],[0,.004,1.629,1]])@inv
frames=[]
for j in range(round(k.dur[scene]*30)):
 v,f,_=k.model(scene,j/30)
 if j==0:
  parts=np.full(len(v),-1,int)
  for i,ns in enumerate([['长袍'],['象牙白交领'],['圆领缘','绲边'],['乌革带'],['带銙','金钉'],['靴面'],['靴底'],['手掌','指节','拇指']]):
   parts[np.flatnonzero(np.isin(tags,ns))]=i
  p=len(k.P);mount=False
  for a in k.extras:
   n=len(a)
   if n==len(k.horse):mount=True
   parts[p:p+n]=12 if mount else {56:8,1968:9,192:10,2240:11}.get(n,-1)
   if n==56 and scene==2 and a[:,2].max()>1.6:parts[p:p+n]=12
   p+=n
  F=f[(parts[f]>=0).all(1)]
  # Weld coincident vertices only inside the same material and source mesh region.
  used=np.unique(F)
  key=np.c_[parts[used],k.P[used.clip(max=len(k.P)-1)],np.where(used<len(k.P),0,used)]
  _,first,reverse=np.unique(key,axis=0,return_index=True,return_inverse=True)
  pick=used[first];idx=np.full(len(v),-1);idx[used]=reverse.ravel()
  faces=idx[F].astype('<u2');assert len(pick)<65535
  colors=np.clip(v[pick,5:8],0,255).astype('u1')
  types=parts[pick].astype('u1')
  print(scene,len(pick),len(F),flush=True)
 xyz=np.vstack([v[pick,:3],local@v[ids,:3]])[:,[0,2,1]]*[-1,1,1]
 assert np.isfinite(xyz).all() and abs(xyz).max()<3.27
 frames.append(np.rint(xyz*10000).astype('<i2'))
arr=np.stack(frames);arr[1:]=np.diff(arr,axis=0)
raw=faces.tobytes()+types.tobytes()+colors.tobytes()+arr.tobytes()
packed=gzip.compress(raw,compresslevel=3,mtime=0)
info=dict(asset={'version':'2.0','generator':'Rujuan motion v1'},buffers=[dict(byteLength=len(packed))],bufferViews=[dict(buffer=0,byteLength=len(packed))],extras=dict(vertices=len(pick),indices=faces.size,frames=len(frames),fps=30,codec='gzip-delta16-v1',segment=scene))
def chunk(data,typ,pad):
 data+=pad*((-len(data))%4);return struct.pack('<I',len(data))+typ+data
body=chunk(json.dumps(info).encode(),b'JSON',b' ')+chunk(packed,b'BIN\0',b'\0')
data=struct.pack('<4sII',b'glTF',2,12+len(body))+body
name=hashlib.sha256(data).hexdigest()+'.glb'
(here.parents[1]/'stories/sangetsuki-long/media'/name).write_bytes(data)
(here/('asset%d.txt'%scene)).write_text(name)
print(name,len(data))
