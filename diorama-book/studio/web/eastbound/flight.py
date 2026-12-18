"""Bake the receding flock into the original 32-second clip."""
from math import sin, cos, pi
import struct

def flock(d, append):
    nodes=d['nodes']
    clip=d['animations'][0]
    def values(rows, **kw):
        width=len(rows[0])
        raw=b''.join(struct.pack('<'+'f'*width,*row) for row in rows)
        return append(raw, 'SCALAR' if width==1 else 'VEC'+str(width),len(rows),**kw)
    def part(points):
        attrs=dict(POSITION=values(points,min=list(map(min,zip(*points))),max=list(map(max,zip(*points)))))
        d['meshes'].append(dict(primitives=[dict(attributes=attrs,material=mat)]))
        return len(d['meshes'])-1
    mat=len(d['materials'])
    d['materials'].append(dict(name='雁影',doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[.027,.044,.054,1],metallicFactor=0)))
    body=part([(0,0,-.005),(-.001,0,.002),(.001,0,.002),(0,.001,-.004),(0,-.001,.003),(0,.001,.002)])
    wings=[]
    for s in (-1,1):
        a,b,c,e,f=[(s*x*.001,y*.001,z*.001) for x,y,z in [(0,0,-1),(0,0,1),(6,3,-1),(6,2,1.5),(13,1,3)]]
        wings.append(part([a,b,c,b,c,e,c,e,f]))
    times=[i/16 for i in range(513)]
    def samples(rows,**kw):
        idx=values(rows,**kw)
        d['bufferViews'][d['accessors'][idx]['bufferView']].pop('target',None)
        return idx
    clock=samples([(t,) for t in times],min=[0],max=[32])
    def track(node,path,rows):
        clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=node,path=path)))
        clip['samplers'].append(dict(input=clock,output=samples(rows)))
    for i in range(7):
        root=len(nodes)
        d['scenes'][0]['nodes'].append(root)
        nodes.append(dict(name=f'WildGoose{i}',mesh=body,children=[root+1,root+2]))
        motion=[];scale=[];angles=[]
        for t in times:
            u=min(1,t/(29+.46*i))
            phase=t*(1.36+.019*i)*2*pi+i*1.7
            angle=.56*sin(phase)*min(1,max(0,.78+sin(t*1.55+i*.24)))
            angles.append(angle)
            size=(1-u)**.78
            scale.append((size,)*3)
            motion.append((.166-.293*u+.032*(i-3)*(1-.73*u),
                           .236+.044*u-.009*abs(i-2)*(1-u)+.004*sin(t*.61+i*.48)-.001*angle,
                           -.213-.107*u+.006*abs(i-2)*(1-u)))
        nodes[root].update(translation=motion[0])
        track(root,'translation',motion)
        track(root,'scale',scale)
        for k,s in enumerate((-1,1)):
            nodes.append(dict(name=f'FlightWing{i}_{k}',mesh=wings[k]))
            track(root+1+k,'rotation',[(0,0,s*sin(a/2),cos(a/2)) for a in angles])
