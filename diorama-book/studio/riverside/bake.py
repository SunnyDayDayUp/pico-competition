"""Export the adapted single shot as an immutable, separate GLB."""
from model import *
from motion import sample
import hashlib
def accessor(rows,index=False):
    rows=np.array(rows,dtype='<u2' if index else '<f4')
    assert np.isfinite(rows).all()
    data.extend(bytes(-len(data)%4))
    doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=rows.nbytes))
    data.extend(rows.tobytes())
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews'])-1,componentType=5123 if index else 5126,count=len(rows),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[rows.shape[1]],min=rows.min(0).tolist(),max=rows.max(0).tolist()))
    return len(doc['accessors'])-1
def quat(r):
    # Largest quaternion component for stability at 180 degrees.
    q=np.empty(4)
    k=np.argmax([*(2*r.diagonal()-r.trace()),r.trace()])
    if k==3:
        q[3]=np.sqrt(1+r.trace())/2
        for i in range(3):q[i]=(r[i-1,i-2]-r[i-2,i-1])/(4*q[3])
    else:
        a,b=(k+1)%3,(k+2)%3
        q[k]=np.sqrt(1+2*r[k,k]-r.trace())/2
        q[a]=(r[a,k]+r[k,a])/(4*q[k])
        q[b]=(r[b,k]+r[k,b])/(4*q[k])
        q[3]=(r[b,a]-r[a,b])/(4*q[k])
    return q
# Split the authored lattice panel at its actual hinge.
room=prim(26)
v=xyz(26)
f=arr(room['indices']).reshape(-1,3)
mask=((abs(v[:,0]+8.29+v[:,2]-.28)<.15)&(v[:,2]>.15)&(v[:,2]<3.3)&(v[:,1]>3.8)&(v[:,1]<11.5))[f].all(1)
assert sum(mask)==188
room['indices']=accessor(f[~mask & (v[f,1].min(1)<11.9)].reshape(-1,1),True)
idx,local=np.unique(f[mask].flatten(),return_inverse=True)
attrs={}
for key,i in room['attributes'].items():
    values=arr(i)[idx]
    if key=='POSITION':values-=np.array([-.0829,0,.0028])
    if key=="COLOR_0":values=values/65535.
    attrs[key]=accessor(values)
doc['meshes'].append(dict(primitives=[dict(attributes=attrs,indices=accessor(local.reshape(-1,1),True),material=room['material'])]))
doc['scenes'][0]['nodes'].append(len(doc['nodes']))
doc['nodes'].append(dict(name='71 客舍门扇',mesh=len(doc['meshes'])-1))
old=doc['animations'][0]
clip=dict(name='汝水夜半 · 循声渡溪',channels=[],samplers=[])
doc['animations']=[clip]
for c in old['channels']:
    if c['target']['node']<31:
        clip['channels'].append(dict(c,sampler=len(clip['samplers'])))
        clip['samplers'].append(old['samplers'][c['sampler']])
frames=[sample(i/30) for i in range(751)]
times=accessor(np.arange(751).reshape(-1,1)/30)
for node in frames[0]:
    pos=np.array([f[node][0] for f in frames])*.01
    rot=np.array([quat(f[node][1]) for f in frames])
    for i in range(1,len(rot)):
        if rot[i]@rot[i-1]<0:rot[i]*=-1
    for key,values in [('translation',pos),('rotation',rot)]:
        doc['nodes'][node][key]=values[0].tolist()
        clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=node,path=key)))
        clip['samplers'].append(dict(input=times,output=accessor(values)))
from bed import compression
for node in (31,32):
    targets,weights=compression(frames,node,xyz(node))
    prim(node)['targets']=[dict(POSITION=accessor(v*.01)) for v in targets]
    doc['meshes'][doc['nodes'][node]['mesh']]['weights']=weights[0].tolist()
    clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=node,path='weights')))
    clip['samplers'].append(dict(input=times,output=accessor(weights.reshape(-1,1))))
from inn import furnish
furnish(doc,accessor)

# Copy the study roof from 请指正, retaining its pigment, normals and paper UVs.
tiles,buf=read(home.parent/'web/unsent/unsent.glb')
parts={key:[] for key in ('POSITION','NORMAL','COLOR_0','TEXCOORD_0')}
for n in tiles['nodes']:
    if not n['name'].startswith('长安四景 ') or not 251<=int(n['name'].split()[1])<=277:continue
    attrs=tiles['meshes'][n['mesh']]['primitives'][0]['attributes']
    for key in parts:
        a=tiles['accessors'][attrs[key]]
        view=tiles['bufferViews'][a['bufferView']]
        assert a['componentType']==5126
        w=2 if key=='TEXCOORD_0' else 3
        values=np.frombuffer(buf,'<f4',count=w*a['count'],offset=view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
        scale=np.array([.000401,.00034,.000267])
        if key=='POSITION':values=(values+[15,-404.5,-64])*scale+[-.1437,.121,-.01]
        if key=='NORMAL':
            values=values/scale
            values/=np.maximum(np.linalg.norm(values,axis=1,keepdims=True),1e-8)
        parts[key].append(values)
assert len(parts['POSITION'])==27
roof={k:accessor(np.concatenate(v)) for k,v in parts.items()}
doc['meshes'].append(dict(primitives=[dict(attributes=roof,material=room['material'])]))
doc['scenes'][0]['nodes'].append(len(doc['nodes']))
doc['nodes'].append(dict(name='71 请指正 · 青瓦屋脊',mesh=len(doc['meshes'])-1))
data.extend(bytes(-len(data)%4))
doc['buffers'][0]['byteLength']=len(data)
header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
raw=struct.pack('<4s4I',b'glTF',2,28+len(data)+len(header),len(header),0x4e4f534a)+header+struct.pack('<II',len(data),0x004e4942)+data
name=hashlib.sha256(raw).hexdigest()+'.glb'
(media/name).write_bytes(raw)
(home/'variant.json').write_text(json.dumps({'model':'media/'+name,'source':'media/'+source.name,'fps':30},indent=2)+'\n')
print(name)
