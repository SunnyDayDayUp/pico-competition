"""Check actual baked STEP tracks in both playback directions, including cut boundaries."""
from bisect import bisect_right
import json,struct

with open('unsent.glb','rb') as f:
    f.seek(12)
    length,_=struct.unpack('<II',f.read(8))
    d=json.loads(f.read(length))
    f.read(8)
    buf=f.read()

def values(idx):
    a=d['accessors'][idx]
    off=d['bufferViews'][a['bufferView']]['byteOffset']+a.get('byteOffset',0)
    width={'SCALAR':1,'VEC3':3}[a['type']]
    return [struct.unpack_from('<'+'f'*width,buf,off+i*width*4)[0] for i in range(a['count'])]

clip=d['animations'][0]
tracks={}
cuts=set()
for c in clip['channels']:
    s=clip['samplers'][c['sampler']]
    if c['target']['path']=='scale' and s.get('interpolation')=='STEP':
        k=d['nodes'][c['target']['node']]['name']
        times=values(s['input'])
        cuts.update(times)
        tracks[k]=(times,values(s['output']))
def shown(name,t):
    times,scales=tracks[name]
    return scales[bisect_right(times,t)-1]>0
samples=sorted({i/30 for i in range(1021)}|{t+dt for t in cuts for dt in [-.00001,0,.00001] if t+dt>=0})
for t in samples+samples[::-1]:
    assert sum(shown(n,t) for n in ['poet','过场_walk','writer'])==1,t
    assert shown('writer',t)==shown('36 Brush',t)==(t>=15),t
    assert all(shown(n,t)==(t<11.5) for n in ['official','official.001']),t
print(len(samples),'sample times checked in both directions')
