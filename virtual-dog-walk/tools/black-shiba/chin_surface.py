"""Reconstruct only the lower muzzle of the saved E2 mesh, in centimetres.
Coordinates are lateral, forward, up. The perimeter is shared with the old skin.
"""
import numpy as np
from collections import defaultdict
from e2_fit import ease,bell

def signed(p):
    x,f,z=np.moveaxis(p,-1,0)
    scallop=.27*bell(z,42.64,.41)+.14*bell(z,43.06,.31)
    return np.minimum(f-29.24+scallop,43.54-1.04*ease(f,30.7,35.5)-z)

def cut(coords,tris,uv,weight):
    d=signed(coords)
    intact=d[tris].max(1)<=0
    boundary=~intact & (d[tris].min(1)<0)
    verts=coords.tolist()
    faces=tris[intact].tolist()
    uvs=list(uv[intact])
    w=weight.tolist()
    cache={}
    adj=defaultdict(list)
    for t,q in zip(tris[boundary],uv[boundary]):
        poly=[];tex=[];edge=[]
        for i in range(3):
            j=(i+1)%3
            a,b=t[i],t[j]
            if d[a]<=0:
                poly.append(a);tex.append(q[i])
            if d[a]*d[b]<0:
                k=tuple(sorted((int(a),int(b))))
                h=d[a]/(d[a]-d[b])
                if k not in cache:
                    cache[k]=len(verts)
                    verts.append((coords[a]*(1-h)+coords[b]*h).tolist())
                    w.append((weight[a]*(1-h)+weight[b]*h).tolist())
                poly.append(cache[k]);tex.append(q[i]*(1-h)+q[j]*h)
                edge.append(cache[k])
        i,j=edge
        adj[i].append(j);adj[j].append(i)
        for k in range(2,len(poly)):
            faces.append((poly[0],poly[k-1],poly[k]))
            uvs.append([tex[0],tex[k-1],tex[k]])
    assert all(len(v)==2 for v in adj.values())
    loop=[next(iter(adj))]
    while True:
        n=next((pt for pt in adj[loop[-1]] if pt not in loop),None)
        if n is None:break
        loop.append(n)
    assert len(loop)==len(adj)
    return np.array(verts),np.array(faces),np.asarray(uvs),np.array(w),np.array(loop)

def dist(p):
    a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return a/a[-1]

def sample(path,t,attr=None):
    a=dist(path)
    return np.stack([np.interp(t,a,v) for v in (path if attr is None else attr).T],axis=-1)

def smoothcurve(vals,t):
    y=np.array(vals,dtype=float)
    m=np.gradient(y)
    # Slope-limited cubic interpolation, flat at the centre for a rounded chin.
    m[0]=0.
    m[1:-1]*=(np.diff(y)[1:]*np.diff(y)[:-1]>0)
    u=np.clip(t,0,1)*(len(y)-1)
    j=np.minimum(u.astype(int),len(y)-2)
    v=u-j
    return y[j]+(y[j+1]-y[j])*v*v*(3-2*v)+v*(1-v)*((1-v)*m[j]-v*m[j+1])

def bridge(a,b,pa,pb):
    i=j=0;tri=[]
    while i<len(a)-1 or j<len(b)-1:
        if j==len(b)-1 or i<len(a)-1 and pa[i+1]<pb[j+1]:
            tri.append([a[i],a[i+1],b[j]]);i+=1
        else:
            tri.append([a[i],b[j+1],b[j]]);j+=1
    return tri

def rebuild(co,faces,uv,w,loop,names,edgecolor):
    # Separate the two cheek corners, the whisker-pad margin, and the throat.
    def nearest(x,z):return np.linalg.norm(co[loop]-[x,29.24,z],axis=1).argmin()
    loop=np.roll(loop,-nearest(-4.45,43.54))
    if nearest(4.4,43.54)>nearest(-3.3,41.74):loop=np.r_[loop[0],loop[:0:-1]]
    a,b,c=nearest(4.4,43.54),nearest(3.38,42.05),nearest(-3.35,41.78)
    assert 0<a<b<c
    top=loop[:a+1];right=loop[a:b+1];bottom=loop[b:c+1][::-1];left=np.r_[loop[c:],loop[0]][::-1]
    # x paths sample equal lengths on each half, so the nose and incisors line up.
    n=145
    s=np.linspace(-1,1,n)
    t=abs(s)
    side=np.sign(s)
    def along(ids,attr=None):
        p=co[ids];i=abs(p[:,0]).argmin()
        h=dist(p)[i]
        return sample(p,np.where(s<0,h*(s+1),h+s*(1-h)),None if attr is None else attr[ids])
    top_p=along(top);bot_p=along(bottom)
    tc=along(top,edgecolor);bc=along(bottom,edgecolor)
    def curve(v):return smoothcurve(v,t)
    def xcurve(v):
        a=curve(v)
        k=t<.1
        a[k]=v[1]*10*t[k]
        return a*side
    def loc(x,f,z):return np.stack([xcurve(x),curve(f),curve(z)],axis=1)
    # Outer flews slightly overlap the recessed lower lip. Lower canines sit
    # inside the rounded U, leaving a soft dark rim in front of the teeth.
    upper=loc([0,.85,1.61,2.24,2.66,2.88,3.07,3.24,3.42,3.78,4.22],
              [35.55,35.50,35.32,34.89,34.44,33.65,32.86,31.98,31.12,30.28,29.24],
              [41.865,41.815,41.844,41.91,41.97,42.08,42.17,42.235,42.27,42.43,42.66])
    lower=loc([0,.69,1.27,1.69,1.915,2.105,2.325,2.70,3.16,3.54,3.87],
              [35.20,35.12,34.9,34.54,34.07,33.48,32.80,31.98,31.12,30.28,29.24],
              [41.963,41.96,41.965,41.994,42.02,42.06,42.085,42.125,42.24,42.31,42.31])
    lower_edge=loc([0,.65,1.22,1.65,1.89,2.09,2.27,2.51,2.91,3.25,3.6],
              [35.10,35.03,34.83,34.50,34.02,33.48,32.80,31.98,31.12,30.28,29.24],
              [41.59,41.6,41.62,41.67,41.69,41.69,41.67,41.72,41.78,41.93,42.12])
    chin=loc([0,.57,1.05,1.49,1.78,1.96,2.08,2.22,2.43,2.73,3.49],
             [34.49,34.41,34.18,33.9,33.58,33.05,32.42,31.64,30.93,30.11,29.24],
             [40.88,40.91,40.99,41.05,41.11,41.12,41.14,41.20,41.27,41.47,41.94])
    # Taper the lateral body of the mandible and lift the two corners
    # of the lower arcade by a few millimetres in the shared head frame.
    arc=.165*ease(t,.035,.355)*ease(t,.805,.51)
    lower[:,2]+=arc
    lower_edge[:,2]+=arc*.79
    chin[:,2]+=arc*.53
    # Section endpoints at the cheek form a continuous soft commissure.
    opening=ease(t,.91,.705)
    inner=np.stack([side*np.sin(t*1.63)*1.8,29.73+1.73*(1-t),41.99-.04*t],1)
    profile=[]
    def section(pos,wt,pigment,mat=2):
        profile.append((pos.copy(),np.broadcast_to(wt,t.shape).copy(),pigment,mat))
    def mix(a,b,r):return a+(b-a)*np.asarray(r)[...,None]
    def rgb(v):return np.broadcast_to(np.array(v,dtype=float)/255,(n,3)).copy()
    dark=rgb([42,33,36]);gums=rgb([46,24,30])
    cream=rgb([185,171,154]);muzzle=rgb([188,177,166])
    rim=rgb([49,40,41]);lining=rgb([27,14,20])
    lipfade=ease(t,.98,.73)
    weight=ease(t,.942,.39)
    section(top_p,0,tc)
    for u in np.linspace(0,1,12)[1:]:
        a=mix(top_p,upper,u)
        a[:,0]+=side*.09*np.sin(np.pi*u)*ease(t,0,.26)
        a[:,1]+=.032*np.sin(np.pi*u)*(1.-ease(t,.24,.57))
        tone=mix(tc,muzzle,.52*ease(u,0,.86))
        tone=mix(tone,rgb([94,80,78]),.53*bell(s,0,.23)*u)
        tone=mix(tone,rgb([41,30,34]),.86*bell(s,0,.026)*u)
        tone=mix(tone,dark,lipfade*ease(u,.64,1))
        section(a,0,tone)
    # Oral ceiling, yielding side folds and a floor carried by the jaw.
    for u in [.019,.045,.085,.154,.285,.48,.70,.90,1]:
        a=mix(upper,inner,u*opening)
        a[:,2]+=(.135*ease(u,0,.10)+.062*u)*opening
        section(a,0,mix(dark,lining,min(1,u*9)),3 if u<.12 else 4)
    roof=profile[-1][0]
    floor=mix(lower,inner,opening);floor[:,2]-=.32*opening
    for v in [.10,.22,.36,.5,.64,.78,.90,1]:
        a=mix(roof,floor,v)
        a[:,0]-=.21*side*np.sin(np.pi*v)*ease(t,0,.5)*opening
        section(a,v*weight,lining,4)
    for u in [.83,.66,.47,.31,.22,.163,.126,.093,.07,.05,.03,.015,0]:
        a=mix(lower,inner,u*opening)
        a[:,2]+=(-.25*ease(u,0,.11)-.07*u+.089*bell(u,.058,.028))*opening
        section(a,weight,mix(rim,gums,ease(u,.02,.14)),3 if u<=.093 else 4)
    roll_index=len(profile)-1
    for v in np.linspace(0,1,9)[1:]:
        a=mix(lower,lower_edge,v)
        a[:,0]+=.066*np.sin(v*np.pi)*side*ease(t,0,.28)
        a[:,1]+=.078*np.sin(v*np.pi)*ease(t,.52,.1)
        shade=mix(rim,rgb([90,72,70]),ease(v,.58,1)*.72)
        section(a,weight,shade,3)
    for v in np.linspace(0,1,10)[1:]:
        a=mix(lower_edge,chin,v)
        a[:,1]+=.094*np.sin(v*np.pi)*ease(t,.66,0)
        a[:,2]-=.038*np.sin(v*np.pi)
        shade=mix(rgb([75,64,64]),cream,ease(v,.04,.98)*(.75+.21*ease(t,.15,.63)))
        section(a,weight,shade)
    # Wrap under the mandible. Continue the back of the chin into the throat
    # and distribute hinge rotation along its length instead of bending the tip.
    for v in np.linspace(0,1,24)[1:]:
        a=mix(chin,bot_p,v)
        a[:,0]*=1+.075*np.sin(v*np.pi)
        a[:,2]-=.153*np.sin(np.pi*v)**.76*ease(t,1,.41)
        a[:,2]-=.085*np.sin(np.pi*v)**2*ease(t,1,.47)
        a[:,2]-=.035*np.sin(np.pi*v)*ease(t,.72,0.)
        a[:,1]+=np.sin(v*np.pi)*.11
        shade=mix(mix(rgb([163,144,126]),cream,ease(v,0,.48)),bc,ease(v,.47,1))
        section(a,weight*(1.-ease(v,.05,1.0)),shade)
    p=np.array([row[0] for row in profile])
    wt=np.array([row[1] for row in profile])
    col=np.array([row[2] for row in profile])
    # Scattered pigment at the dry lip margin, limited to the regenerated coat.
    rng=np.random.default_rng(326)
    row=np.arange(len(p))[:,None]
    dry=(row<11)|(row>roll_index+7)
    softness=1+.046*rng.normal(size=wt.shape)*dry
    col*=softness[...,None]
    m=len(p)
    # Spread the strip over the two narrow undisturbed edges on the cheek.
    y=np.arange(m)
    stage=np.interp(y,[0,11,roll_index,roll_index+8,roll_index+17,m-1],[0,.32,.49,.61,.74,1.])
    for sign,ids in [(-1,left),(1,right)]:
        phase=sample(co[ids],stage)
        alpha=ease(s*sign,.735,1.)[None,:,None]
        tgt=phase[:,None,:].copy()
        tgt=np.broadcast_to(tgt,p.shape).copy()
        slope=.305+.096*ease(tgt[:,:,2],42.82,43.50)
        slope+=.06*ease(tgt[:,:,2],42.46,42.06)
        tgt[:,:,0]-=sign*(1-t[None,:])*9.*slope
        tgt[:,:,1]+=(1-t[None,:])*(9.+(29.24-tgt[:,:,1])*3.)
        p=mix(p,tgt,alpha[:,:,0])
        col=mix(col,np.broadcast_to(sample(co[ids],stage,edgecolor[ids])[:,None,:],col.shape),alpha[:,:,0])

    # Preserve the light scattering of the old, normal-mapped cheeks.
    cream_edge=ease(p[:,:,1],30.71,29.30)*ease(p[:,:,2],41.67,42.43)
    col+=np.minimum(col*.065,.055)*cream_edge[:,:,None]
    # The edges delimit the patch. Join the first strip directly to the
    # existing contour, retaining every original perimeter vertex once.
    grid=np.arange((m-2)*(n-2)).reshape(m-2,n-2)+len(co)
    extra=[];mats=[]
    for i in range(m-3):
        for j in range(n-3):
            v=grid[i,j]
            extra.extend([[v,v+1,v+n-2],[v+1,v+n-1,v+n-2]])
            material=profile[i+2][3] if t[j+1]<.858 else 2
            mats.extend([material]*2)
    # Map the existing top by arclength split at its sagittal landmark.
    def arc(ids):
        path=co[ids];a=dist(path);h=a[abs(path[:,0]).argmin()]
        return np.where(a<=h,a/h/2,.5+.5*(a-h)/(1-h))
    for ids,innerids,param,param2 in ((top,grid[0],arc(top),(s[1:-1]+1)*.5),
                                    (bottom,grid[-1],arc(bottom),(s[1:-1]+1)*.5),
                                    (left,grid[:,0],dist(co[left]),stage[1:-1]),
                                    (right,grid[:,-1],dist(co[right]),stage[1:-1])):
        sidefaces=bridge(ids,innerids,param,param2)
        extra.extend(sidefaces);mats.extend([2]*len(sidefaces))
    delta=wt[1:-1,1:-1].ravel()
    groups=np.zeros((len(delta),len(names)))
    groups[:,names.index('Jaw')]=delta
    groups[:,names.index('Head')]=1.-delta
    jawpos=p[1:-1,1:-1].reshape(-1,3)
    pigment=col[1:-1,1:-1].reshape(-1,3)
    points=np.vstack([co,jawpos]);W=np.vstack([w,groups])
    colors=np.vstack([edgecolor,pigment])
    triangles=np.vstack([faces,np.asarray(extra)])
    materials=np.r_[np.zeros(len(faces),int),mats]
    uv=np.concatenate((uv,np.zeros((len(extra),3,2))))
    # Rounded gingival ridges bury the tooth roots and follow each dental arcade.
    # Closed tubes, tapered into the floor/roof of the oral cavity.
    def ridge(nodes,which):
        nonlocal points,W,colors,triangles,materials,uv
        nrows=65
        p=sample(np.asarray(nodes),np.linspace(0,1,nrows))
        tangent=np.gradient(p[:,:2],axis=0)
        tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
        normal=np.c_[-tangent[:,1],tangent[:,0],np.zeros(nrows)]
        phi=np.arange(16)*np.pi/8
        profile=(normal[:,None,:]*np.cos(phi)[None,:,None]*.225+
                 np.sin(phi)[None,:,None]*[0,0,.207])
        scale=.22+.78*ease(np.minimum(np.arange(nrows),np.arange(nrows)[::-1]),0,6)
        surface=p[:,None,:]+profile*scale[:,None,None]
        verts=np.vstack([surface.reshape(-1,3),p[[0,-1]]])
        newcol=np.stack([np.full(len(verts),a) for a in [64,31,36]],1)/255
        weights=np.zeros((len(verts),len(names)));weights[:,names.index(which)]=1.
        ids=np.arange(nrows*16).reshape(nrows,16)
        fs=[]
        for j in range(16):
            k=(j+1)%16
            for row,nxt in zip(ids,ids[1:]):
                fs.extend(((row[j],row[k],nxt[k]),(row[j],nxt[k],nxt[j])))
            fs.extend(((ids.size,j,k),(ids.size+1,ids[-1,k],ids[-1,j])))
        triangles=np.vstack([triangles,np.asarray(fs)+len(points)])
        materials=np.r_[materials,np.full(len(fs),4)]
        uv=np.concatenate([uv,np.zeros((len(fs),3,2))])
        points=np.vstack([points,verts]);W=np.vstack([W,weights]);colors=np.vstack([colors,newcol])
    half=np.array([[0,34.625,41.72],[.38,34.58,41.71],[.69,34.42,41.71],
         [1.11,34.22,41.72],[1.32,33.94,41.74],[1.5,33.35,41.74],[1.59,32.35,41.6]])
    ridge(np.vstack([half[:0:-1]*[-1,1,1],half]),'Jaw')
    for sign in [-1,1]:
        ridge(np.array([[1.31,34.23,42.29],[1.51,33.92,42.19],[1.44,33.18,42.14],
             [1.47,32.65,42.12],[1.57,32.20,42.13],[1.59,31.73,42.24]])*[sign,1,1],'Head')
    keep,remap=np.unique(triangles,return_inverse=True)
    return points[keep],remap.reshape(-1,3),materials,uv,W[keep],colors[keep]
