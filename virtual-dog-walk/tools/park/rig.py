"""Extract the actual GLB bind hierarchy for the portable motion solver."""
from pathlib import Path
import json, struct
import numpy as np
root = Path(__file__).resolve().parents[2]
model = root / 'app/src/park/assets/park/shiba.glb'
dest = root / 'app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/ShibaBind.kt'

def fix_paw_weights():
    """Clean stray chest weights on the forefeet, including short hairs.
    The skin is modified only in the park GLB. The source rig stays intact.
    """
    glb = bytearray(model.read_bytes())
    end = 20 + struct.unpack_from('<I',glb,12)[0]
    data = json.loads(glb[20:end])
    joints = [data['nodes'][i]['name'] for i in data['skins'][0]['joints']]
    def array(i):
        a = data['accessors'][i]
        view = data['bufferViews'][a['bufferView']]
        dtype = {5121:'u1',5123:'<u2',5126:'<f4'}[a['componentType']]
        off = end+8+view.get('byteOffset',0)+a.get('byteOffset',0)
        cols = int(a['type'][-1])
        return np.ndarray((a['count'],cols),dtype,glb,off,
            strides=(view.get('byteStride',cols*np.dtype(dtype).itemsize),np.dtype(dtype).itemsize))
    for mesh in data['meshes']:
        for pr in mesh['primitives']:
            attr = pr['attributes']
            xyz, ids, w = [array(attr[k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
            if (xyz[:,1]>.18).all(): continue
            y = xyz[:,1]
            for side in ['L','R']:
                paw = [joints.index(n+'.'+side) for n in ('UpperArm','Forearm','Carpus','FrontPaw')]
                leg = np.isin(ids,paw)
                chest = ids==joints.index('Chest')
                leg_sum = (leg*w).sum(axis=1)
                mask = (leg_sum>.04)&(y<.19)&((chest*w).sum(axis=1)>0)
                # Cap non-leg influence progressively into the axilla.
                t = np.clip((y-.139)/.051,0,1)
                cap = t*t*(3-2*t)
                excess = np.maximum(0,(w*chest).sum(axis=1)-cap)
                mask &= excess>1e-7
                w[mask] += leg[mask]*w[mask]*(excess[mask]/leg_sum[mask])[:,None] - chest[mask]*excess[mask,None]
                assert np.min(w)>-1e-6
                assert np.max(np.abs(w.sum(axis=1)-1))<1e-5
    model.write_bytes(glb)

def generate():
    fix_paw_weights()
    glb = model.read_bytes()
    data = json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
    nodes = data['nodes']
    order = data['skins'][0]['joints']
    lines = ['// From shiba.glb via tools/park/rig.py. Local translations in metres, XYZW quaternions.',
             'package com.example.virtualdogwalk.p4e7a91c2.park', '', 'internal val shibaBind = arrayOf(']
    parents = {c:p for p in order for c in nodes[p].get('children',[])}
    def fmt(v):
        return ', '.join(str(round(float(x),9)) for x in v)
    for i in order:
        n = nodes[i]
        parent = order.index(parents[i]) if i in parents else -1
        assert parent < order.index(i) and all(abs(s-1)<1e-5 for s in n.get('scale',[]))
        pos = fmt(n.get('translation',[0]*3))
        q = fmt(n.get('rotation',[0,0,0,1]))
        lines.append(f'    Bind("{n["name"]}", {parent}, P3({pos}), Q({q})),')
    dest.write_text('\n'.join(lines)+'\n)\n')

if __name__ == '__main__':
    generate()
