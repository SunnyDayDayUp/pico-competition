"""Instance the library apricot twice, applying the gold palette to this copy only."""
import struct, math

def plant(d, data, tree, binary, offset, flowers):
    base = {k:len(d[k]) for k in ('nodes','meshes','materials','textures','samplers','images','accessors','bufferViews')}
    for n in tree['nodes'][1:]:
        attrs = n['extensions']['EXT_mesh_gpu_instancing']['attributes']
        # Keep a smaller sample of blooms for the book scale, with larger petals.
        stride = 5 if n['name'].startswith('Bloom') else 3
        for key, i in attrs.items():
            a = tree['accessors'][i]
            fmt = '<ffff' if key=='ROTATION' else '<fff'
            size = struct.calcsize(fmt)
            start = offset(tree,i)
            for j,src in enumerate(range(0,a['count'],stride)):
                vals = struct.unpack_from(fmt,binary,start+src*size)
                if key=='SCALE':
                    vals = [v*(2.65 if stride==5 else 2.25) for v in vals]
                struct.pack_into(fmt,binary,start+j*size,*vals)
            a['count'] = j+1
            attrs[key] += base['accessors']
        # The library petals have 8 rows of 7 vertices per petal, leaves 11 by 5.
        # Retain the original outline and bend each row around its centre fold.
        if n['name'].startswith('Bloom') or n['name']=='Leaf':
            leaf=n['name']=='Leaf'
            pos=tree['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']
            start=offset(tree,pos)
            cols,rows=(5,11) if leaf else (7,40)
            for i in range(rows):
                row=start+12*i*cols
                edge=struct.unpack_from('<fff',binary,row)
                mid=struct.unpack_from('<fff',binary,row+12*(cols//2))
                width=sum((a-b)**2 for a,b in zip(edge,mid))**.5
                for k in range(cols):
                    idx=row+k*12+(8 if leaf else 4)
                    value=struct.unpack_from('<f',binary,idx)[0]
                    struct.pack_into('<f',binary,idx,value+.55*width*(1-abs(2*k/(cols-1)-1)))
            coords=list(struct.iter_unpack('<fff',binary[start:start+12*tree['accessors'][pos]['count']]))
            tree['accessors'][pos].update(min=list(map(min,zip(*coords))),max=list(map(max,zip(*coords))))
        if n['name']=='Leaf': continue
        colors = tree['meshes'][n['mesh']]['primitives'][0]['attributes']['COLOR_0']
        start = offset(tree,colors)
        for j in range(start,start+12*tree['accessors'][colors]['count'],12):
            r,g,b = struct.unpack_from('<fff',binary,j)
            if r>.55:
                struct.pack_into('<fff',binary,j,min(1,r*1.15),min(.88,.29+.76*b),.012+.108*b)
    for v in tree['bufferViews']: v['byteOffset']=v.get('byteOffset',0)+len(data)
    for a in tree['accessors']: a['bufferView']+=base['bufferViews']
    for image in tree['images']: image['bufferView']+=base['bufferViews']
    for tex in tree['textures']:
        tex['sampler']+=base['samplers']
        tex['source']+=base['images']
    for mat in tree['materials']:
        for props in (mat,mat['pbrMetallicRoughness']):
            for key,value in props.items():
                if key.endswith('Texture'): value['index']+=base['textures']
    for mesh in tree['meshes']:
        for p in mesh['primitives']:
            p['indices']+=base['accessors']
            p['material']+=base['materials']
            for k in p['attributes']: p['attributes'][k]+=base['accessors']
    for n in tree['nodes']: n['mesh']+=base['meshes']
    for k in base:
        if k!='nodes': d[k].extend(tree[k])
    data.extend(binary)
    for k in ('extensionsRequired','extensionsUsed'): d[k]=tree[k]
    for name,xyz,s in [('驿亭',[.337,.011,-.152],.024)]:
        root=len(d['nodes'])
        d['scenes'][0]['nodes'].append(root)
        d['nodes'].append(dict(name=name+'·黄花杏树',translation=xyz,scale=[s]*3,children=list(range(root+1,root+1+len(tree['nodes'])))))
        for n in tree['nodes']: d['nodes'].append(dict(n,name=name+n['name']))

    # Reuse the folded library petals on the hand-shaped flowering boughs.
    for i,f in enumerate(flowers):
        a=f['angle']/2
        b=(1.22+f['lean'])/2
        rot=[math.sin(b)*math.cos(a),-math.sin(b)*math.sin(a),math.cos(b)*math.sin(a),math.cos(b)*math.cos(a)]
        d['scenes'][0]['nodes'].append(len(d['nodes']))
        d['nodes'].append(dict(name=f'堂前{i}Bloom{i%3}',mesh=tree['nodes'][1+i%3]['mesh'],
            translation=[x*.001 for x in f['xyz']],rotation=rot,scale=[f['size']/27]*3))
