"""Bake the single protagonist's crossing into the page GLB, including visibility cuts."""
import json,struct,subprocess,copy

def bake(d,data,read,offset,primitive,append):
    cast,buf=read('../four-scenes/cast.glb')
    nodes=d['nodes']
    anim=d['animations'][0]
    # A private copy of the articulated lower body from page four; reuse page five's head.
    ids={}
    def create(key,node):
        ids[key]=len(nodes)
        node['name']='过场_'+key
        nodes.append(node)
    for i,key in [(20,'hat'),*enumerate(['lower0','lower1','upper0','upper1','shoe0','shoe1','body'],12)]:
        node=copy.deepcopy(cast['nodes'][i])
        p=copy.deepcopy(primitive(cast,i))
        def transfer(index):
            a=copy.deepcopy(cast['accessors'][index])
            view=copy.deepcopy(cast['bufferViews'][a['bufferView']])
            start=view['byteOffset']
            block=bytearray(buf[start:start+view['byteLength']])
            # Bring green cloth to the blue-grey palette of the page-five poet.
            if index==p['attributes']['COLOR_0']:
                for j,(r,g,b,alpha) in enumerate(struct.iter_unpack('<4H',bytes(block))):
                    if g>r and g>b:
                        struct.pack_into('<4H',block,8*j,r,int(.72*g),min(65535,int(1.8*b)),alpha)
            data.extend(bytes(-len(data)%4))
            view['byteOffset']=len(data)
            data.extend(block)
            a['bufferView']=len(d['bufferViews'])
            d['bufferViews'].append(view)
            d['accessors'].append(a)
            return len(d['accessors'])-1
        attrs={k:transfer(idx) for k,idx in p['attributes'].items()}
        p['indices']=transfer(p['indices'])
        p['attributes']=attrs
        node['mesh']=len(d['meshes'])
        d['meshes'].append({'primitives':[p]})
        create(key,node)
    create('head',copy.deepcopy(nodes[24]))
    create('walk',{'children':[v for k,v in ids.items() if k!='hat'],'scale':[0]*3})
    d['scenes'][0]['nodes'].append(ids['walk'])
    # Separate the two sleeves (including cuff panels and fingers) at their shoulders.
    # The source has hard edges and UV seams, so weld by position for connectivity only.
    body=nodes[ids['body']]
    prim=d['meshes'][body['mesh']]['primitives'][0]
    a=prim['attributes']['POSITION']
    points=[struct.unpack_from('<fff',data,offset(d,a)+12*j) for j in range(d['accessors'][a]['count'])]
    ix=prim['indices']
    indices=struct.unpack_from('<%dH'%d['accessors'][ix]['count'],data,offset(d,ix))
    groups={}
    for j in range(0,len(indices),3):
        part=set(points[v] for v in indices[j:j+3])
        for pt in list(part):
            part.update(groups.get(pt,()))
        for pt in part:
            groups[pt]=part
    buckets={0:[],1:[],-1:[]}
    for j in range(0,len(indices),3):
        part=groups[points[indices[j]]]
        side=0
        if min(pt[1] for pt in part)>.022 and max(pt[0] for pt in part)>.012:
            side=1 if sum(pt[2] for pt in part)>0 else -1
        buckets[side].extend(indices[j:j+3])
    def subset(v):
        idx=append(struct.pack('<%dH'%len(v),*v),'SCALAR',len(v),min=[min(v)],max=[max(v)])
        d['accessors'][idx]['componentType']=5123
        d['bufferViews'][-1]['target']=34963
        return idx
    prim['indices']=subset(buckets[0])
    for i,side in enumerate([1,-1]):
        sleeve=copy.deepcopy(prim)
        sleeve['indices']=subset(buckets[side])
        local=list(points)
        for k in set(buckets[side]):
            x,y,z=points[k]
            # Allow the wide cuffs to fall outside the robe instead of through the hips.
            reach=min(1,max(0,(x-.001)/.012))
            local[k]=(x,y-.034,z-side*.0058+side*.0068*reach)
        sleeve['attributes']['POSITION']=append(b''.join(struct.pack('<fff',*v) for v in local),
            'VEC3',len(local),min=list(map(min,zip(*local))),max=list(map(max,zip(*local))))
        create('arm'+str(i),dict(mesh=len(d['meshes']),translation=[0,.034,side*.0058]))
        d['meshes'].append({'primitives':[sleeve]})
        body.setdefault('children',[]).append(ids['arm'+str(i)])
    def track(node,path,keys,mode='LINEAR'):
        times,values=zip(*keys)
        fmt='VEC4' if path=='rotation' else 'VEC3'
        a=append(struct.pack('<%df'%len(times),*times),'SCALAR',len(times),min=[times[0]],max=[times[-1]])
        b=append(b''.join(struct.pack('<%df'%len(v),*v) for v in values),fmt,len(times))
        for idx in [a,b]:
            d['bufferViews'][d['accessors'][idx]['bufferView']].pop('target',None)
        anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=node,path=path)))
        anim['samplers'].append(dict(input=a,output=b,interpolation=mode))
    anim['channels']=[c for c in anim['channels'] if not (c['target']['node']==25 and c['target']['path']=='scale')]
    for c in anim['channels']:
        n=c['target']['node']
        sampler=anim['samplers'][c['sampler']]
        if n in (7,12,13,14,15):
            # Delay scroll and ink until the writer is seated, keeping the stop at 26s.
            a=sampler['input']
            times=[struct.unpack_from('<f',data,offset(d,a)+4*i)[0] for i in range(d['accessors'][a]['count'])]
            values=[15+(t-11)*11/15 if t<26 else t for t in times]
            idx=append(struct.pack('<%df'%len(values),*values),'SCALAR',len(values),min=[values[0]],max=[values[-1]])
            d['bufferViews'][d['accessors'][idx]['bufferView']].pop('target',None)
            sampler['input']=idx
    for n,when in [(25,9.6),(18,11.5),(21,11.5)]:
        track(n,'scale',[(0,nodes[n]['scale']),(when,[0]*3)],'STEP')
    track(ids['walk'],'scale',[(0,[0]*3),(9.6,[1.62]*3),(15,[0]*3)],'STEP')
    for n in [28,2,*range(10,12)]:
        size=nodes[n].get('scale',[1]*3)
        nodes[n]['scale']=[0]*3
        track(n,'scale',[(0,[0]*3),(15,size)],'STEP')
    for k,frames in json.loads(subprocess.check_output(['node','crossing.mjs'])).items():
        name,path=k.split(':')
        track(ids[name],path,frames)

    # Local +X is the face direction. Y turns the head, negative Z lowers the chin.
    # The red-robed clerk reacts first. The nearest clerk follows with smaller turns.
    from math import radians, sin, cos
    def reaction(role, cues):
        head=next(i for i in nodes[role]['children'] if '面容' in nodes[i]['name'])
        frames=[]
        for frame in range(120,292):
            t=frame/30
            a,b=next((a,b) for a,b in zip(cues,cues[1:]) if a[0]<=t<=b[0])
            u=(t-a[0])/(b[0]-a[0])
            f=u*u*(3-2*u)
            yaw,pitch=[radians(x+(y-x)*f)/2 for x,y in zip(a[1:],b[1:])]
            frames.append((t,[sin(yaw)*sin(pitch),sin(yaw)*cos(pitch),
                              cos(yaw)*sin(pitch),cos(yaw)*cos(pitch)]))
        track(head,'rotation',frames)
    reaction(21,[(4,0,0),(5.1,0,0),(5.54,-5,3),(6.12,24,-3),
                 (6.75,-27,-6),(7.34,19,-8),(7.9,-13,-10),
                 (8.53,-3,-17),(8.94,-3,-16),(9.7,0,0)])
    reaction(18,[(4,0,0),(5.69,0,0),(6.18,6,1),(6.8,24,-3),
                 (7.43,-20,-5),(8.1,14,-9),(8.64,-5,-14),
                 (9.04,-4,-13),(9.7,0,0)])

    from resignation import build
    build(d,data,append,track,offset,ids['hat'])
