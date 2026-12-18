"""Rebuild page 5 with the office and home eaves of page 4. All distances in metres."""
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

base=Path('../../../stories/sangetsuki-long/media/cf7506aacb706f4853fb81502fa87efb78676f5012f88ee259830d13dfc66f80.glb')
d,data=read(base)
src,binary=read('../four-scenes/chang-an.glb')
p=primitive(d,5)
idx=p['indices']
a=d['accessors'][idx]
fmt={5123:'H',5125:'I'}[a['componentType']]
off=offset(d,idx)
indices=struct.unpack_from('<'+str(a['count'])+fmt,data,off)
pos=offset(d,p['attributes']['POSITION'])
keep=[]
for i in range(0,len(indices),3):
    tri=indices[i:i+3]
    if min(struct.unpack_from('<f',data,pos+12*v+4)[0] for v in tri)<.126:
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

for i in [174,175,176,177,179,*range(181,224)]:
    graft(i,[.000475,.00044,.00042],[-.112,.0305,-.084])
for i in [243,246,249,*range(251,295)]:
    graft(i,[.000435,.000255,.00030],[.122,.034,-.080])
for i in [247,248]:
    graft(i,[.00039,.000244,.00029],[.122,.036,-.095])
graft(450,[.00043,.00048,.00043],[-.087,.037,-.16])
# Reuse the tiled eaves as two smaller, receding roof tiers.
for tier,(sx,sy,sz,y) in enumerate([(.00059,.00031,.00042,.078),(.00045,.00036,.00036,.099)]):
    for i in range(182,207):
        mesh=next(n['mesh'] for n in d['nodes'] if n['name'].startswith(f'长安四景 {i} '))
        d['scenes'][0]['nodes'].append(len(d['nodes']))
        d['nodes'].append(dict(name=f'远楼 {tier} {i}',mesh=mesh,scale=[sx,sy,sz],translation=[13*sx,y,-.267-60*sz]))

def blossom(x,y,z,size,color):
    graft(450,[size]*3,[x-size*735,y+size*4,z-size*347])
    node=d['nodes'][-1]
    node['name']='庭院花树 '+str(len(d['nodes']))
    attr=d['meshes'][node['mesh']]['primitives'][0]['attributes']['COLOR_0']
    start=offset(d,attr)
    for j in range(start,start+12*d['accessors'][attr]['count'],12):
        r,g,b=struct.unpack_from('<fff',data,j)
        if r>.32:
            struct.pack_into('<fff',data,j,*(v*(.38+.57*r) for v in color))
for sign in [-1,1]:
    blossom(sign*.263,.022,-.018,.00067 if sign==-1 else .00076,(1,.68,.62) if sign==-1 else (.96,.28,.066))
    blossom(sign*.251,.026,.091,.00031,(1,.84,.66))
    blossom(sign*.113,.02,-.181,.00076,(1,.7,.64))

import subprocess,tempfile
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node','garden.mjs',tmp],check=True)
    raw=(Path(tmp)/'garden.bin').read_bytes()
    for group in json.loads((Path(tmp)/'garden.json').read_text()):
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
from crossing import bake
bake(d,data,read,offset,primitive,append)
d['buffers'][0]['byteLength']=len(data)
header=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
Path('unsent.glb').write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(data)+len(header),len(header),0x4e4f534a)+header+struct.pack('<II',len(data),0x004e4942)+data)
