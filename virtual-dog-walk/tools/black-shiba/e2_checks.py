"""Audit the reopened Blender file and compare both exported skeletons."""
from pathlib import Path
import bpy, numpy as np, json,struct,hashlib,sys
sys.dont_write_bytecode=True
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parents[2]/'models'/'black-shiba'/'e2'
neck='--neck' in sys.argv
chin='--chin' in sys.argv
previous=root/'shiba-e2.glb' if chin else root.parent/'black-shiba.glb'
if chin:root=root.with_name('e2-chin')
model=root/('shiba-chin.glb' if chin else 'shiba-e2.glb')
if neck:
    root=root.with_name('e2-neck')
    previous=root.parent/'e2-chin'/'shiba-chin.glb'
    model=root/'shiba-neck.glb'
assert Path(bpy.data.filepath).resolve()==model.with_suffix('.blend').resolve()
def document(path):
    with path.open('rb') as f:
        f.seek(12);n,kind=struct.unpack('<II',f.read(8))
        return json.loads(f.read(n))
def graph(g):
    joints=g['skins'][0]['joints']
    names={i:g['nodes'][i]['name'] for i in joints}
    return {names[i]:sorted(names[k] for k in g['nodes'][i].get('children',[]) if k in names) for i in joints}
old,actual=map(document,(previous,model))
assert graph(old)==graph(actual)
out={'exported_joints':len(graph(actual)),'hierarchy_matches':True}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in json.loads((root.parent/'rodin-e'/'input-check.json').read_text())['source_sha256'].items():
    assert sha(root.parent/p)==h
out['original_hashes_match']=True
if chin or neck:
    key='chin_sha256' if neck else 'e2_sha256'
    out[key]={p.name:sha(p) for p in (previous,previous.with_suffix('.blend'),previous.with_name('preview.html'))}
    assert out[key][previous.name]==json.loads(previous.with_name('checks.json').read_text())['export_sha256']
    assert len(old['images'])==len(actual['images'])==3
out['triangles']=sum(actual['accessors'][p['indices']]['count']//3 for m in actual['meshes'] for p in m['primitives'])
sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
assert len(rig.data.bones)==41
assert all(i.packed_file for i in bpy.data.images if i.type=='IMAGE')
out['packed']={i.name:list(i.size) for i in bpy.data.images if i.type=='IMAGE'}
out['hair_count']=len(next(o.data for o in sc.objects if o.name.startswith('Guard hairs')).polygons)
out['poses']=[a.name for a in bpy.data.actions]
assert {'Side glance','Relaxed pant'}<=set(out['poses'])
for o in sc.objects:
    if o.type=='MESH':
        assert not o.data.validate(verbose=True),o.name
        assert o.find_armature()==rig
checks={}
for side in ('.L','.R'):
    for part,bone in [('Front','Forearm'),('Hind','Shin')]:
        name='IK.'+part+side
        ctrl=rig.pose.bones[name]
        rig[name]=1.0;rig.update_tag();bpy.context.view_layer.update()
        m=ctrl.matrix.copy();m.translation.z+=.020;ctrl.matrix=m
        bpy.context.view_layer.update()
        err=(rig.pose.bones[bone+side].tail-ctrl.head).length
        assert err<.0015,err
        checks[name]=round(err*1000,5)
        ctrl.matrix_basis=Matrix.Identity(4);rig[name]=0.;rig.update_tag();bpy.context.view_layer.update()
out['ik_20mm_error_mm']=checks
out['export_sha256']=sha(model)
print(out)
(root/'checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
