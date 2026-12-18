"""Rebuild page 6 with a tiled hall and riverside pavilion. Distances in metres."""
import json, struct
from pathlib import Path

def read(path):
    with open(path,'rb') as f:
        f.seek(12)
        size,kind=struct.unpack('<II',f.read(8))
        doc=json.loads(f.read(size))
        f.read(8)
        return doc,bytearray(f.read())

def offset(doc,idx):
    a=doc['accessors'][idx]
    return doc['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)

def primitive(doc,n):
    return doc['meshes'][doc['nodes'][n]['mesh']]['primitives'][0]
base=Path('../../../stories/sangetsuki-long/media/e35f2420e015d012fb10ee2236f8b91c87f1c7b62566212142a310cec096a803.glb')
d,data=read(base)
src,binary=read('../four-scenes/chang-an.glb')
p=primitive(d,7)
idx=p['indices']
a=d['accessors'][idx]
fmt={5123:'H',5125:'I'}[a['componentType']]
off=offset(d,idx)
indices=struct.unpack_from('<'+str(a['count'])+fmt,data,off)
pos=offset(d,p['attributes']['POSITION'])
keep=[]
for i in range(0,len(indices),3):
    tri=indices[i:i+3]
    if min(struct.unpack_from('<f',data,pos+12*v+4)[0] for v in tri)<.166:
        keep.extend(tri)
struct.pack_into('<'+str(len(keep))+fmt,data,off,*keep)
a.update(count=len(keep),min=[min(keep)],max=[max(keep)])
def append(raw,kind,count,**extra):
    data.extend(b'\0'*(-len(data)%4))
    d['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw),target=34962))
    data.extend(raw)
    d['accessors'].append(dict(bufferView=len(d['bufferViews'])-1,componentType=5126,count=count,type=kind,**extra))
    return len(d['accessors'])-1

def graft(i,scale,translate):
    name=src['nodes'][i]['name']
    attr=primitive(src,i)['attributes']
    attrs={}
    count=src['accessors'][attr['POSITION']]['count']
    for key,acc in attr.items():
        width=2 if key=='TEXCOORD_0' else 3
        start=offset(src,acc)
        raw=binary[start:start+count*width*4]
        extra={}
        if key=='COLOR_0' and name in ('正脊','垂脊','筒瓦与板瓦','望板'):
            for j,(r,g,b) in enumerate(struct.iter_unpack('<fff',bytes(raw))):
                struct.pack_into('<fff',raw,j*12,r*.18,r*.31,r*.35)
        if key=='POSITION':
            extra={k:src['accessors'][acc][k] for k in ('min','max')}
        attrs[key]=append(raw,'VEC'+str(width),count,**extra)
    d['meshes'].append(dict(primitives=[dict(attributes=attrs,material=0)]))
    d['scenes'][0]['nodes'].append(len(d['nodes']))
    d['nodes'].append(dict(name=f'长安四景 {i} {name}',mesh=len(d['meshes'])-1,scale=scale,translation=translate))


# The foundation, painted screen, original stairs, dry tree and all actors stay in place.
for i in [174,175,176,177,179,*range(181,224)]:
    graft(i,[.00050,.000442,.000392],[-.1235,.076,-.055])
# Small wayside pavilion beyond the right edge of the folios.
for i in [174,175,176,177,179,*range(181,224)]:
    graft(i,[.000193,.000292,.000255],[.291,.017,-.112])
import subprocess,tempfile
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node','valley.mjs',tmp],check=True)
    flowers=json.loads((Path(tmp)/'flowers.json').read_text())
    # Keep the source indices stable for the baked character animation.
    d['scenes'][0]['nodes']=[i for i in d['scenes'][0]['nodes'] if i not in (2,3,4)]
    raw=(Path(tmp)/'valley.bin').read_bytes()
    for group in json.loads((Path(tmp)/'valley.json').read_text()):
        count=group['count']
        verts=list(struct.iter_unpack('<9f',raw[group['offset']:group['offset']+36*count]))
        attrs={}
        for k,key in enumerate(['POSITION','NORMAL','COLOR_0']):
            vals=[v[k*3:k*3+3] for v in verts]
            extra={}
            if k==0:
                extra=dict(min=list(map(min,zip(*vals))),max=list(map(max,zip(*vals))))
            attrs[key]=append(b''.join(struct.pack('<fff',*v) for v in vals),'VEC3',count,**extra)
        material=len(d['materials'])
        m=dict(name=group['name'],doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.85))
        if '绢芯' in group['name']:
            m['emissiveFactor']=[1,.55,.16]
        d['materials'].append(m)
        d['meshes'].append(dict(primitives=[dict(attributes=attrs,material=material)]))
        d['scenes'][0]['nodes'].append(len(d['nodes']))
        d['nodes'].append(dict(name=group['name'],mesh=len(d['meshes'])-1))

data.extend(b'\0'*(-len(data)%4))

from flight import flock
flock(d,append)
from apricot import plant
plant(d,data,*read(base.parent/'283dad8709af0374f6cb714491aa1f0632190fd0f9432de047cf05f1f34cf03c.glb'),offset,flowers)
d['buffers'][0]['byteLength']=len(data)
header=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
Path('eastbound.glb').write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(data)+len(header),len(header),0x4e4f534a)+header+struct.pack('<II',len(data),0x004e4942)+data)
