"""Fit the downloaded mesh to the original face / limb rig. Work in cm, x, forward, up."""
import numpy as np
from mathutils.bvhtree import BVHTree

def ease(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def bell(x,a,b):return np.exp(-((x-a)/b)**2)
def lip(f):
    return np.interp(f,[28,28.7,29.4,30.4,31.5,32.5,33.1],[42.22,42.17,41.91,41.69,41.54,41.47,41.56])
def get_surface(o):
    import bpy
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return BVHTree.FromPolygons([v.co*100 for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])

def adapt(p,skin):
    # Correct the generator's ~10 degree head turn (mirrored ICP) before fitting the eyes.
    x,f,z=p.T.copy()
    sign=np.sign(x)
    head=ease(z,31,41)*ease(f,7,16)
    a=np.radians(10.10)*head
    dx=x+.107*head
    x=dx*np.cos(a)+(f-23)*np.sin(a)
    f=23-dx*np.sin(a)+(f-23)*np.cos(a)
    z+=.0054*dx*head
    raw=np.stack((x,f,z),axis=1)
    # Neutralise foot offsets. Keep paw contact and most of the new leg contours.
    hind=ease(-f,3,8)
    fore=ease(f,4,9)
    low=ease(z,31,10)
    f-=hind*np.interp(z,[0,4,10,18,30,36,48],[5.25,5.19,5.1,4.16,4.8,2.7,1])
    f-=hind*low*sign*.52
    x*=1-hind*np.interp(z,[0,8,17,25,33,39],[.285,.197,.157,.10,.035,0])
    x-=fore*low*.50
    f+=fore*low*(sign*.63-1.64)
    z-=.088*hind*ease(z,3,0)
    z=np.maximum(z,0)
    # Arc the heavy outer lobe over the back while easing into the anchored tail root.
    curl=ease(z+.54*(-f-19),34.05,38.32)*ease(-f,10,18)*ease(z,30,34)
    curl=np.maximum(curl,ease(z,37.4,40.1)*ease(-f,10,14))
    theta=-.47*curl
    u=x.copy();v=f+21.65
    x=u*np.cos(theta)+v*np.sin(-theta)-.83*curl
    f=-21.65+u*np.sin(theta)+v*np.cos(theta)+1.48*curl
    f+=1.35*ease(-u,2,8)*curl
    z+=curl*(.47-.181*(z-41)-1.17*ease(-u,5,10))
    # Ease in the pointed sternum left in the reconstruction.
    chest=ease(f,13,24)*ease(35-z,0,6)*ease(z,17,22)
    f-=chest*(.68+2.45*bell(x,0,2.2)*bell(z,23.66,1.60))
    # Centre the muzzle and restore the original reach for the tongue and incisors.
    x+=head*(.14+.193*ease(f,28,33))*ease(f,23,28)
    f+=head*ease(f,21,28)*(2.41-.49*ease(f,32,34.5))
    z+=head*(.52*ease(f,22,27)-.24*ease(f,29,32))
    # Round the angular underside of the generated chin.
    z+=.37*ease(f,32.9,34.36)*ease(z,41.6,40.5)
    x*=1+.066*ease(f,30,34)*ease(z,43.6,42)
    # Locate the lid seat on the authored surface. Only replace the socket itself.
    surf=get_surface(skin)
    r=np.sqrt(((abs(x)-2.84)/1.56)**2+((z-47.08)/1.13)**2)
    for i in np.flatnonzero((r<1.96)&(f>26.0)):
        pos=surf.ray_cast((x[i],-37,z[i]),(0,1,0),14)[0]
        if pos is not None:
            f[i]+=(-pos.y-f[i])*ease(r[i],1.94,.94)*ease(f[i],26,27.1)
    # Cushion the infraorbital rim and bring the lower lip just ahead of the incisors.
    f+=bell(abs(x),2.92,1.14)*bell(z,46.31,.49)*ease(f,27.4,29.8)*.113
    f+=.32*ease(f,33.7,35.2)*ease(z,42.17,41.73)
    z+=.078*ease(f,33.6,35.1)*ease(z,42.28,41.57)
    # Small lateral displacement restores the nose to the sagittal plane.
    x+=.115*ease(f,32,35.78)
    return np.stack([x,f,z],axis=1),raw

def weights(coords,raw,rig):
    names=[b.name for b in rig.data.bones]
    w=np.zeros((len(coords),len(names)),np.float32)
    x,f,z=coords.T
    ax=abs(x)
    def put(n,v):
        w[:,names.index(n)]=v
    def paired(name,v):
        put(name+'.L',v*(x>0))
        put(name+'.R',v*(x<0))
    # Control a thick curl with a single monotonic arc parameter, not nearest-tip weights.
    tail=ease(z,35.6,39.8)*ease(-f,9.0,14.5)
    tail=np.maximum(tail,ease(-f,23,26)*ease(z,32,36)*ease(-x,1,7))
    t=np.clip(.285+.131*(z-36)+.198*(f+24)-.267*x,0,5)
    t=np.clip(t-.35*ease(x,0,4),0,5)
    for k in range(6):put('Tail.%02d'%(k+1),tail*np.maximum(0,1-abs(t-k)))
    leg=(1-tail)*ease(z,29.3,17.95)*ease(ax,1.7,4.3)
    hind=leg*ease(-f,5,12)
    fore=leg*ease(f,4,9.65)
    rem=1-tail-hind-fore
    for strength,chain,cut in [(fore,['FrontPaw','Carpus','Forearm','UpperArm','Scapula'],[(1.42,3.0),(3.85,6.6),(15.7,20.72),(25.6,30.7)]),
                              (hind,['HindPaw','Hock','Shin','Thigh'],[(1.55,3.42),(6.29,10.61),(15.6,21.4)])]:
        prev=np.ones(len(x))
        for bone,(l,h) in zip(chain,cut):
            a=ease(z,l,h);paired(bone,strength*(prev-a));prev=a
        paired(chain[-1],strength*prev)
    head=rem*ease(f,7,17)*ease(z+.36*(f-23),34.6,42.3)
    ear=head*ease(z+.40*(ax-4),48.3,52.6)*ease(ax,1.7,3.9)
    paired("Ear",ear)
    X,F,Z=raw.T
    jaw=head*ease(F,28.27,31.72)*ease(lip(F)-Z,-.024,.015)*ease(z,36.3,39.97)
    jaw*=1-.38*ease(ax,1.4,3.0)*ease(F,32.7,28.8)
    put('Jaw',jaw)
    put('Head',head-ear-jaw)
    rem=rem-head
    nape=ease(z+.2*(f-18),34.1,39.95)*ease(f,9,18)
    neck=ease(z+.2*(f-18),27,36)*ease(f,8,17)
    put('Nape',rem*nape)
    put('Neck',rem*(1-nape)*neck)
    spine=rem*(1-nape)*(1-neck)
    put('Pelvis',spine*ease(f,-6,-18))
    put('Chest',spine*ease(f,-1,11))
    put('Spine',spine*(1-ease(f,-6,-18)-ease(f,-1,11)))
    w=np.maximum(w,0)
    assert np.allclose(w.sum(1),1.,atol=1e-5)
    return names,w

def apply_weights(obj,names,w):
    groups=[obj.vertex_groups.new(name=n) for n in names]
    idx=np.argpartition(w,-4,axis=1)[:,-4:]
    vals=np.take_along_axis(w,idx,axis=1)
    vals/=vals.sum(axis=1,keepdims=True)
    for i,(indices,weights_) in enumerate(zip(idx.tolist(),vals.tolist())):
        for k,weight in zip(indices,weights_):
            if weight>1.e-6:groups[k].add([i],weight,'REPLACE')

def open_mouth(points,raw,indices,uv):
    # Bisect only triangles crossed by the lip curve. Each half gets its
    # own rim and UV coordinates. The upper and lower rims turn into the mouth.
    sd=raw[:,2]-lip(raw[:,1])
    near=(raw[indices,1].mean(axis=1)>28.10)
    crossed=(sd[indices].min(axis=1)<0)&(sd[indices].max(axis=1)>=0)&near
    base=indices[~crossed].tolist()
    vertices=points.tolist()
    refs=raw.tolist()
    uvs=uv.tolist()
    borders={}
    lining=[]
    depths=(0,.033,.090,.18,.32,.52,.76,1)
    def edge(i,j,sign):
        key=tuple(sorted((i,j)))+(sign,)
        if key in borders:return borders[key]
        t=sd[i]/(sd[i]-sd[j])
        pt=points[i]+(points[j]-points[i])*t
        r=raw[i]+(raw[j]-raw[i])*t
        offset=ease(r[1],28.1,29.14)
        r[2]=lip(r[1])+sign*.035
        pt[2]+=sign*.018*offset
        first=len(vertices)
        for depth in depths:
            p=pt.copy()
            p[0]*=1-.975*depth*offset
            p[1]-=depth*depth*offset*ease(p[1],31,36.1)*5.65
            p[2]+=sign*offset*(.17*ease(depth,0,.15)+depth*.145)
            vertices.append(p.tolist());refs.append(r.tolist());uvs.append((uv[i]+(uv[j]-uv[i])*t).tolist())
        borders[key]=first
        return first
    for ids in indices[crossed]:
        cuts=[]
        for sign in (1,-1):
            poly=[];rim=[]
            for i,j in zip(ids,np.roll(ids,-1)):
                a=(sd[i]>=0)==(sign>0)
                b=(sd[j]>=0)==(sign>0)
                if a:poly.append(int(i))
                if a!=b:
                    ix=edge(i,j,sign)
                    poly.append(ix);rim.append(ix)
            for k in range(2,len(poly)):base.append([poly[0],poly[k-1],poly[k]])
            i,j=rim
            for k in range(len(depths)-1):
                lining.extend([[i+k,j+k,j+k+1],[i+k,j+k+1,i+k+1]])
            cuts.append((i+len(depths)-1,j+len(depths)-1))
        (i,j),(l,m)=cuts
        lining.extend([[i,j,m],[i,m,l]])
    xyz=np.array(vertices)
    # Weld seams duplicated during UV unwrapping, while keeping corner UVs.
    welded,source,inv=np.unique(xyz.round(6),axis=0,return_index=True,return_inverse=True)
    tri=np.asarray(base+lining)
    typ=np.arange(len(tri))>=len(base)
    inds=inv.ravel()[tri]
    valid=np.all(inds!=np.roll(inds,1,axis=1),axis=1)
    # Fair each rim along its length, without smoothing across the mouth opening.
    lower=source>=len(points)
    ring=(source-len(points))%len(depths)
    edges=np.concatenate([inds[:,[0,1]],inds[:,[1,2]],inds[:,[2,0]]])
    i,j=edges.T
    a,b=edges[lower[i]&lower[j]&(ring[i]==ring[j])&(ring[i]!=len(depths)-1)].T
    for _ in range(4):
        delta=np.zeros_like(welded)
        np.add.at(delta,a,welded[b]-welded[a]);np.add.at(delta,b,welded[a]-welded[b])
        denom=np.bincount(np.r_[a,b],minlength=len(welded)).clip(min=1)
        welded+=.46*delta/denom[:,None]
    return welded,np.asarray(refs)[source],inds[valid],np.asarray(uvs)[tri[valid]],typ[valid]
