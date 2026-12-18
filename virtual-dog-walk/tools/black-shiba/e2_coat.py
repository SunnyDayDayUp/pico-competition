"""Generate the groom on the fitted surface and correct painted details at moving parts."""
import numpy as np
import bpy,struct,json
from pathlib import Path
from e2_fit import ease,bell,lip
from fringe import unit,create_hair
import tempfile, OpenImageIO as oiio

def paint(root,mat,xyz,raw,inds,uv,inside):
    # Work with packed albedo in sRGB. Keep the original UV charts and PBR maps.
    with (root/'rodin'/'shiba.glb').open('rb') as f:
        f.seek(12);n,t=struct.unpack('<II',f.read(8));g=json.loads(f.read(n));f.read(8)
        v=g['bufferViews'][g['images'][1]['bufferView']]
        f.seek(v['byteOffset'],1)
        with tempfile.TemporaryDirectory() as folder:
            path=str(Path(folder)/'E2.png')
            Path(path).write_bytes(f.read(v['byteLength']))
            image=oiio.ImageInput.open(path)
            pixels=image.read_image(format=oiio.UINT8)[::-1,:,:3].copy();image.close()
            size=len(pixels)
            assert size==pixels.shape[1]==4096
            # Rasterise surface-space cleanup onto existing charts. Remove baked-on extra
            # whiskers, baked eyelight streaks, and some of the lighting on the short coat.
            verts=xyz[inds]
            xx,ff,zz=verts.mean(1).T
            sel=np.flatnonzero((ff>24)&(zz>39)&(zz<50)&~inside)
            seen=np.zeros((size,size),bool)
            for start in range(0,len(sel),512):
                k=sel[start:start+512]
                q=uv[k]*size-.5
                lo=np.floor(q.min(1)-1.6).astype(int)
                extent=np.ceil(q.max(1)+1.7).astype(int)-lo
                num=extent[:,0]*extent[:,1]
                if num.sum()>10000000: raise ValueError('bad UV')
                id=np.repeat(np.arange(len(q)),num)
                j=np.arange(len(id))-(np.cumsum(num)-num)[id]
                ix,iy=(lo[id]+np.stack((j%extent[id,0],j//extent[id,0]),axis=1)).T
                a=q[:,0];b=q[:,1]-a;c=q[:,2]-a
                det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
                du=ix-a[id,0];dv=iy-a[id,1]
                d=np.where(abs(det)<1.e-10,1.e-10,det)
                s=(du*c[id,1]-dv*c[id,0])/d[id]
                t=(dv*b[id,0]-du*b[id,1])/d[id]
                bary=np.stack([1-s-t,s,t],axis=1)
                valid=(bary.min(1)>-.105)&(abs(det[id])>.02)
                sel_i=id[valid];ix=ix[valid];iy=iy[valid]
                b=bary[valid].clip(0,1);b/=b.sum(1,keepdims=True)
                x,f,z=np.sum(verts[k[sel_i]]*b[:,:,None],axis=1).T
                x=abs(x)
                rgb=pixels[iy,ix].astype(float)
                bright=rgb.mean(1)
                # Preserve nostrils, the dark bridge, and the corners of the mouth.
                pad=ease(x,1.05,2.05)*ease(z,41.96,42.84)*ease(z,45.53,44.20)*ease(f,25.6,29.5)
                pad*=1-.95*ease(z,43.88,44.69)*ease(f,28,32.4)
                pad*=ease(z,42.18,42.54)
                level=185+7*np.sin(x+z)
                target=level[:,None]*np.array([1.05,1,.94])
                alpha=pad*(.66+.31*ease(bright,178,82))
                rgb+=(target-rgb)*alpha[:,None]
                # The moving eyes already have their own eyelids and reflections.
                socket=(((x-2.84)/1.56)**2+((z-47.12)/.97)**2)**.5
                blend=ease(socket,1.82,.96)*ease(f,26.8,28.74)*ease(z,48.20,47.65)
                silver=bell(x,3.02,1.01)*bell(z,46.46+.16*(x-2.9),.267)
                under=np.array([36,36,39])+silver[:,None]*np.array([52,52,54])
                rgb+=(under-rgb)*blend[:,None]*.905
                # Break up the two hard-edged black lines in the outer cheek.
                mask=bell(f,27.5,2.0)*bell(x,5.61,1.39)*bell(z,43.08,1.15)
                rgb+=(target-rgb)*mask[:,None]*.64
                mask=~seen[iy,ix]
                pixels[iy[mask],ix[mask]]=np.clip(rgb[mask],0,255)
                seen[iy,ix]=True
            dest=str(Path(folder)/'Sable coat.png')
            im=oiio.ImageOutput.create(dest);im.open(dest,oiio.ImageSpec(size,size,3,oiio.UINT8))
            im.write_image(np.ascontiguousarray(pixels[::-1]));im.close()
            new=bpy.data.images.load(dest);new.pack();new.filepath='//Sable coat.png'
            for node in mat.node_tree.nodes:
                if node.type=='TEX_IMAGE' and node.image.name=='texture_diffuse':node.image=new
    return pixels

def groom(skin,xyz,raw,inds,uv,inside,pixels):
    # Root placement is stratified by anatomical region. Use surface area in cm².
    rng=np.random.default_rng(16319)
    a,b,c=xyz[inds].transpose(1,0,2)
    area=.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
    centers=(a+b+c)/3
    x,f,z=centers.T;x=abs(x)
    head=(z>36)&(f>18)
    fringe=(z>=23)&(z<40)&(f>9)
    ear=head&(z>49.3)&(x>3)
    tail=(z>35)&(f<-9)
    density=np.select([ear,head,tail,fringe,z<3,z<18],[59,84,22,32,0,7],default=12)
    density[((z>46.45)&(z<48.18)&(abs(x-2.84)<1.08)&(f>28.2))|
            ((f>34.20)&(x<1.85)&(z>42.76)) | ((f>29.9)&(z<42.41)&(z>41.16))|inside]=0
    sel=np.repeat(np.arange(len(area)),(area*density+rng.random(len(area))).astype(np.int32))
    n=len(sel)
    ids=inds[sel]
    bary=rng.dirichlet([1,1,1],n)
    def calc(a):return (a*bary[:,:,None]).sum(1)
    normals=np.empty((len(xyz),3),np.float32)
    skin.data.vertices.foreach_get('normal',normals.ravel())
    norm=unit(calc(normals[ids]))
    p=calc(xyz[ids])*[1,-1,1]
    x,y,z=p.T;f=-y
    rand=lambda:rng.random(n)
    wave=.20*np.sin(3*x+z+f)*np.sin(2*z+x-.4*f)
    flow=np.stack((np.tanh(x*.7)*.31,np.ones(n),-.7-.19*np.tanh(33-z)),1)
    def direct(region,xval,yval,zval):
        flow[region]=np.stack([np.broadcast_to(v,(n,))[region] for v in (xval,yval,zval)],1)
    head,ear,fringe,tail=(k[sel] for k in (head,ear,fringe,tail))
    direct(z<18,.08*np.tanh(x),.19,-1)
    direct(fringe,.28*np.tanh(x),.53,-1.)
    direct(head,.72*np.tanh(x),1.,.66*np.tanh(z-44.76))
    direct(head&(z>46),.4*np.tanh(x),.95,1.)
    direct(ear,.34*np.tanh(x),.08,1.)
    direct(head&(abs(x)<2.4)&(f>30.2),.24*np.tanh(x),1.,.28)
    direct(tail,-.68,.64*np.tanh(-x-3.3),np.tanh(x+2.5))
    tangent=unit(flow-norm*(flow*norm).sum(1,keepdims=True))
    tangent=unit(tangent+np.cross(norm,tangent)*(wave+.36*(rand()-.5))[:,None])
    side=np.cross(tangent,norm)
    size=np.select([ear,head&(f>30),head,fringe,tail,z<18],[.22,.22,.455,.93,1.14,.37],default=.83)
    length=size*(.52+.73*rand()+wave*.26)
    halfwidth=(.014+.023*rand())*np.minimum(1.,size+.29)
    tip=p+length[:,None]*(tangent+norm*(.163+.212*rand())[:,None])
    root=p-norm*np.minimum(.045,.108*length)[:,None]
    span=halfwidth[:,None]*(side+norm*(rand()-.5)[:,None]*.54)
    points=np.stack([root-span,root+span,tip],axis=1).reshape(-1,3)*.01
    vn=unit(norm+side*(rand()-.5)[:,None]*.48)
    u,v=(calc(uv[sel])*len(pixels)).astype(int).clip(0,len(pixels)-1).T
    base=pixels[v,u].astype(float)/255
    base*= (.80+.40*rand()+wave*.16)[:,None]
    glint=(.013+.06*rand()**3+.037*(rand()>.94))*np.clip(1-base.mean(1)*2,0,1)
    ends=base*(.92+.34*rand())[:,None]+glint[:,None]
    color=np.ones((n,3,4),np.float32)
    color[:,:,:3]=np.clip(np.stack([base*.89,base*.89,ends],axis=1),0,1)
    print('E2 hairs',n,flush=True)
    return create_hair(skin,skin.data,xyz,points,vn,color,ids,calc)
