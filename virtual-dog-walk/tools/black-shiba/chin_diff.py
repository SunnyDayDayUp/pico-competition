"""Check that unrelated E2 surfaces and packed textures survived glTF export."""
from pathlib import Path
import hashlib, json, struct, sys
import numpy as np
base=Path(__file__).resolve().parents[2]/'models'/'black-shiba'
neck='--neck' in sys.argv
out=base/('e2-neck' if neck else 'e2-chin')
def read_model(path):
    with path.open('rb') as stream:
        stream.seek(12)
        size,tag=struct.unpack('<II',stream.read(8))
        gltf=json.loads(stream.read(size))
        size,tag=struct.unpack('<II',stream.read(8))
        blob=stream.read(size)
    def view(index):
        item=gltf['bufferViews'][index]
        start=item.get('byteOffset',0)
        return memoryview(blob)[start:start+item['byteLength']]
    def xyz(index):
        acc=gltf['accessors'][index]
        assert acc['componentType']==5126 and acc['type']=='VEC3'
        data=view(acc['bufferView'])
        return np.ndarray((acc['count'],3),buffer=data,dtype='<f4',offset=acc.get('byteOffset',0),
              strides=(gltf['bufferViews'][acc['bufferView']].get('byteStride',12),4)).copy()
    images=sorted(hashlib.sha256(view(i['bufferView'])).hexdigest() for i in gltf['images'])
    positions={}
    for mesh in gltf['meshes']:
        for part in mesh['primitives']:
            name=gltf['materials'][part['material']]['name']
            positions[name]=xyz(part['attributes']['POSITION'])
    return positions,images

a,ta=read_model(base/'e2-chin'/'shiba-chin.glb' if neck else base/'e2'/'shiba-e2.glb')
b,tb=read_model(out/('shiba-neck.glb' if neck else 'shiba-chin.glb'))
assert ta==tb and len(ta)==3
report={'identical_embedded_texture_count':len(ta),'matched_position_counts':{}}
def sorted_rows(xyz):
    return xyz[np.lexsort(xyz.T)]
if neck:assert set(a)==set(b)
for name in (list(a) if neck else ['Black Shiba • E2','Umber iris','Orbital folds','Guard hair']):
    def external(xyz):
        if name in ('Umber iris','Orbital folds'):return xyz
        x,y,z=xyz.T
        pad=.008 if name=='Guard hair' else 0
        inside=(abs(x)<.049+pad)&(y>.397-pad)&(y<.436+pad)&(z>.288-pad)&(z<.360+pad)
        if neck:
            if name not in ('Black Shiba • E2','Guard hair'):return xyz
            hair=name=='Guard hair'
            if hair:
                # A tuft can extend 13 mm beyond the attachment. Test all three
                # vertices together based on the middle of the short root edge.
                strands=xyz.reshape(-1,3,3)
                assert np.linalg.norm(strands[:,0]-strands[:,1],axis=1).max()<.0008
                x,y,z=strands[:,:2].mean(1).T
            inside=(abs(x)<.04)&(y>.34)&(y<.403)&(z>.241)&(z<.293)
            if hair:inside=inside.repeat(3)
        return xyz[~inside]
    first=sorted_rows(external(a[name]))
    second=sorted_rows(external(b[name]))
    assert np.array_equal(first,second),(name,first.shape,second.shape)
    report['matched_position_counts'][name]=len(first)
report['scope']='All iris and eyelid positions. Coat and hair outside the muzzle box, padded 8 mm for hairs.'
report['muzzle_box_xyz_m']=[[-.049,.049],[.397,.436],[.288,.36]]
if neck:
    report['scope']='All detail meshes, mandible and oral cavity. Coat outside the anterior neck box and all three vertices of each strand rooted outside it.'
    del report['muzzle_box_xyz_m']
    report['neck_box_xyz_m']=[[-.04,.04],[.34,.403],[.241,.293]]
print(report)
(out/'preservation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
