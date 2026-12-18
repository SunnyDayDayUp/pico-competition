"""Page 5: one official cap, following the animated head until resignation."""
from math import sin,cos,pi,sqrt
import struct

def mul(a,b):
    x,y,z,w=a
    X,Y,Z,W=b
    return (w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z)

def turn(q,v):
    return mul(mul(q,(*v,0)),(-q[0],-q[1],-q[2],q[3]))[:3]

def mix(a,b,t):
    return [x+(y-x)*t for x,y in zip(a,b)]

def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)

def build(d,data,append,track,offset,hat):
    nodes=d['nodes']
    roots=d['scenes'][0]['nodes']
    def node(name,**props):
        nodes.append(dict(name=name,**props))
        return len(nodes)-1
    def material(name,c):
        d['materials'].append(dict(name=name,pbrMetallicRoughness=dict(
            baseColorFactor=[*c,1],metallicFactor=0,roughnessFactor=.72)))
        return len(d['materials'])-1
    wood=material('乌木匣',[.094,.031,.013])
    band=material('匣扣',[.54,.29,.073])
    def attr(points):
        return append(b''.join(struct.pack('<3f',*v) for v in points),'VEC3',len(points),
                      min=list(map(min,zip(*points))),max=list(map(max,zip(*points))))
    points=[];normals=[]
    for i in range(3):
        for sign in [-1,1]:
            n=[0,0,0];n[i]=sign
            for u,v in [(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)]:
                a=[0,0,0];a[i]=sign*.5
                a[(i+1)%3]=(u-.5)*sign;a[(i+2)%3]=v-.5
                points.append(a);normals.append(n)
    attrs=dict(POSITION=attr(points),NORMAL=attr(normals))
    unit={}
    for m in [wood,band]:
        unit[m]=len(d['meshes'])
        d['meshes'].append(dict(primitives=[dict(attributes=attrs,material=m)]))
    def plank(parent,m,w,h,z,x,y,depth):
        nodes[parent]['children'].append(node('匣板'+str(len(nodes)),mesh=unit[m],
            translation=[x,y,depth],scale=[w,h,z]))
    case=node('官帽匣',translation=[-.044,.0354,.012],scale=[.76]*3,children=[])
    roots.append(case)
    plank(case,wood,.045,.018,.032,0,.009,0)
    for side in [-1,1]:
        plank(case,wood,.045,.017,.002,0,.0265,.015*side)
        plank(case,wood,.002,.017,.028,.0215*side,.0265,0)
        plank(case,band,.0455,.001,.0004,0,.021,.0161*side)
        plank(case,band,.0004,.001,.032,.0226*side,.021,0)
    lid=node('帽匣盖',translation=[0,.035,-.016],children=[])
    nodes[case]['children'].append(lid)
    plank(lid,wood,.046,.003,.033,0,.0015,.016)
    plank(lid,band,.006,.005,.001,0,0,.033)
    def hinge(t):
        r=-.76*(1-ease((t-9.48)/.43))
        return [sin(r),0,0,cos(r)]
    nodes[lid]['rotation']=hinge(0)
    track(lid,'rotation',[(i/60,hinge(i/60)) for i in range(568,596)])
    # The original page-five head animation is sampled at 24 fps.
    clip=d['animations'][0]
    paths={(c['target']['node'],c['target']['path']):clip['samplers'][c['sampler']] for c in clip['channels']}
    def pose(n,key,i):
        a=paths[n,key]['output']
        k=4 if key=='rotation' else 3
        return struct.unpack_from('<'+'f'*k,data,offset(d,a)+4*k*i)
    def worn(i):
        facing=pose(25,'rotation',i)
        orient=mul(facing,pose(24,'rotation',i))
        neck=turn(facing,pose(24,'translation',i))
        crown=turn(orient,(-.00015,.00265,0))
        return [x+1.62*(a+b) for x,a,b in zip(nodes[25]['translation'],neck,crown)],orient
    # Leave the head after both clerks have finished shaking theirs.
    start=208/24
    times=[i/24 for i in range(209)]
    poses=[worn(i) for i in range(209)]
    p,q=poses[-1]
    end=[-.04745,.0354+.018*.76+.00005,.012]
    for i in range(1,52):
        t=start+i/60
        times.append(t)
        u=min(1,i/45)
        pos=mix(p,end,ease((u-.11)/.73))
        pos[1]=p[1]+.015*sin(min(1,u/.32)*pi/2)-(p[1]+.015-end[1])*max(0,(u-.32)/.68)**2
        if i>45:pos[1]=end[1]+.001*sin(pi*(i-45)/6)
        r=mix(q,(0,-1,0,0),ease((u-.15)/.65))
        r=[x/sqrt(sum(y*y for y in r)) for x in r]
        tilt=.135*sin(pi*min(1,u/.84))
        poses.append((pos,mul(r,(0,0,sin(tilt),cos(tilt)))))
    nodes[hat].update(name='李徵乌纱帽',translation=poses[0][0],rotation=poses[0][1],scale=[1.62]*3)
    roots.append(hat)
    for k,key in enumerate(['translation','rotation']):
        track(hat,key,[(t,v[k]) for t,v in zip(times,poses)])
