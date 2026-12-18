"""Comb a second, skinned layer of tapered guard hairs over the short undercoat.

Each root inherits a barycentric mix of the skin weights and pigment from the
coat atlas. Mesh fibres keep the groom in ordinary glTF viewers and FK poses.
"""
import numpy as np
import bpy

def read(collection, key, k, dtype=np.float32):
    a=np.empty(len(collection)*k,dtype)
    collection.foreach_get(key,a)
    return a.reshape(-1,k)

def unit(v):
    return v/np.maximum(1.e-8,np.linalg.norm(v,axis=-1,keepdims=True))

def add_fringe(skin,pixels):
    rng=np.random.default_rng(970)
    surface=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    surface.calc_loop_triangles()
    tris=surface.loop_triangles
    coords=read(surface.vertices,"co",3)*100
    normals=read(surface.vertices,"normal",3)
    vi=read(tris,"vertices",3,np.int32)
    loops=read(tris,"loops",3,np.int32)
    uv=read(surface.uv_layers.active.data,"uv",2)*pixels.shape[0]
    a,b,c=coords[vi].transpose(1,0,2)
    area=.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
    x,y,z=((a+b+c)/3).T
    f=-y
    # Identify the anatomical charts at their centres, even across UV seams.
    u,v=uv[loops].mean(axis=1).T
    tail=(u>=1152)&(u<1728)&(v>=1184)&(v<1664)
    pinna=(u>=1152)&(v>=1664)
    face=(f>21)&(z>36)&~pinna
    jaw=face&(z<42.47)&(f<30.8)
    ruff=(f>12)&(z>20)&(z<39)&~face
    # Extra density where the long underfur graduates into short hair.
    density=np.select([z<1.4,tail,pinna,jaw,face,ruff,z<18],
                      [0,14,57,57,82,22,6],default=11)
    # Keep strands out of the eye itself and off the wet lower lip.
    sockets=(f>28.6)&(f<31.58)&(z>46.22)&(z<47.95)&(np.abs(np.abs(x)-2.83)<1.11)
    density[sockets]=0
    density[(f>29.2)&(z<42.24)]=12
    density[(f>35.2)&(z<44.85)&(np.abs(x)<1.72)]=0
    sel=np.repeat(np.arange(len(vi)),np.floor(area*density+rng.random(len(area))).astype(int))
    tail,pinna,face,jaw,ruff=(m[sel] for m in [tail,pinna,face,jaw,ruff])
    n=len(sel)
    print("Skinned guard hairs:",n)
    rand=lambda: rng.random(n)
    bary=rng.dirichlet(np.ones(3),size=n)
    def calc(arr):return (arr*bary[:,:,None]).sum(axis=1)
    ids=vi[sel]
    p=calc(coords[ids]);normal=unit(calc(normals[ids]))
    uvp=calc(uv[loops[sel]])
    x,y,z=p.T;f=-y
    # Tufts vary together across small patches. Follow the spine then
    # turn down over the ribs, and fan outward from the bridge of the nose.
    tuft=.5*np.sin(3.5*x+1.2*z+.95*f)+.5*np.sin(4.4*z-2.1*f+.4*x)
    across=np.tanh(x*.73)
    flow=np.stack((.34*across, np.ones(n),-.52-.32*np.tanh(33-z)),axis=1)
    flow[z<22]=[0,.17,-1]
    flow[ruff]=np.stack((.3*across[ruff],.44*np.ones(ruff.sum()),-np.ones(ruff.sum())),axis=1)
    flow[face]=np.stack((.73*across[face],np.ones(face.sum()),.9*np.tanh((z[face]-44.8)*.85)),axis=1)
    # Forehead hair rises between the eyes, the cheeks fan out and
    # the bridge hairs lie close and run along the length of the snout.
    brow=face&(f>26.7)&(z>47.5)
    flow[brow]=np.stack((.33*across[brow],np.full(brow.sum(),.71),np.ones(brow.sum())),axis=1)
    bridge=face&(f>30.6)&(z>44.15)&(np.abs(x)<2.48)
    flow[bridge]=np.stack((.28*across[bridge],np.ones(bridge.sum()),np.full(bridge.sum(),.38)),axis=1)
    cheek=face&(f>25)&(f<33.4)&(z<46)&(z>41.5)&(np.abs(x)>2.82)
    flow[cheek,2]=-.32+.157*tuft[cheek]
    flow[jaw]=np.stack((-.53*across[jaw]+.25*tuft[jaw],np.full(jaw.sum(),.80),-np.ones(jaw.sum())),axis=1)
    flow[pinna]=np.stack((.41*across[pinna],np.zeros(pinna.sum()),np.ones(pinna.sum())),axis=1)
    # Along the UV V axis of the spiral, from the base towards the tip.
    ta,tb,tc=coords[ids[tail]].transpose(1,0,2)
    ua,ub,uc=uv[loops[sel[tail]]].transpose(1,0,2)
    db,dc=ub-ua,uc-ua
    flow[tail]=unit((tc-ta)*db[:,:1]-(tb-ta)*dc[:,:1])*np.sign(db[:,:1]*dc[:,1:]-dc[:,:1]*db[:,1:])
    comb=(f>20)&(z>32)&(z<42)
    flow[comb,0]+=.47*tuft[comb]
    flow[comb,1]+=.39
    tangent=unit(flow-normal*(flow*normal).sum(1,keepdims=True))
    tangent=unit(tangent+np.cross(normal,tangent)*(.192*tuft+.33*(rand()-.5))[:,None])
    side=np.cross(tangent,normal)
    # A shallow lift gives each hair its own edge at grazing angles.
    size=np.select([tail,pinna,jaw,face,ruff,z<16],[1.03,.428,.84,.44,.95,.48],default=.94)
    size=np.where(face,.358,size)
    size=np.where(cheek,.454,size)
    size=np.where(brow,.38,size)
    size=np.where(jaw,.626,size)
    size=np.where(face&(f>30),.214,size)
    size=np.where(pinna,.193,size)
    length=size*(.57+.65*rand()+.107*tuft)
    lift=.148+.23*rand()+.044*tuft
    halfwidth=(.019+.025*rand())*np.minimum(1.,size+.24)
    short=face|pinna
    halfwidth[short]*=.819
    lift[short]*=.982
    tip=p+length[:,None]*(tangent+normal*lift[:,None])
    root=p-normal*np.minimum(.054,.105*length)[:,None]
    span=halfwidth[:,None]*(side+normal*(rand()-.5)[:,None]*.85)
    points=np.stack((root-span,root+span,tip),axis=1).reshape(-1,3)*.01
    vn=unit(normal+side*(rand()-.5)[:,None]*.46)
    # Sample the root in sRGB. Each strand has its own depth and a light
    # catching tip, with a few silver awns in the charcoal mantle.
    ix,iy=np.floor(uvp).astype(int).T
    coat=pixels[iy,ix].astype(float)/255
    value=coat.mean(axis=1)
    light=np.clip(1-2.5*value,0,1)
    glint=(.017+.058*rand()**3+.068*(rand()>.945))*light
    glint[short]*=.873
    scale=.70+.53*rand()+tuft*.1
    scale[short]=.996+.78*(scale[short]-.96)
    base=coat*scale[:,None]
    ends=np.clip(base*(.95+.28*rand())[:,None]+glint[:,None],0,1)
    color=np.ones((n,3,4),np.float32)
    color[:,:,:3]=np.clip(np.stack([base*.89,base*.89,ends],axis=1),0,1)
    return create_hair(skin,surface,coords,points,vn,color,ids,calc)

def create_hair(skin,surface,coords,points,vn,color,ids,calc):
    n=len(ids)
    mesh=bpy.data.meshes.new("Tapered guard hairs")
    mesh.vertices.add(n*3);mesh.loops.add(n*3);mesh.polygons.add(n)
    mesh.vertices.foreach_set("co",np.ascontiguousarray(points.ravel(),np.float32))
    mesh.loops.foreach_set("vertex_index",np.arange(n*3,dtype=np.int32))
    mesh.polygons.foreach_set("loop_start",np.arange(0,n*3,3,dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth",np.ones(n,bool))
    mesh.update(calc_edges=True)
    mesh.normals_split_custom_set_from_vertices(np.repeat(vn,3,axis=0).tolist())
    ca=mesh.color_attributes.new(name="Strand pigment",type="BYTE_COLOR",domain="POINT")
    ca.data.foreach_set("color_srgb",color.ravel())
    hair=bpy.data.materials.new("Guard hair")
    hair.use_nodes=True
    tree=hair.node_tree;bs=tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value=.89
    bs.inputs["Specular IOR Level"].default_value=.12
    node=tree.nodes.new("ShaderNodeVertexColor");node.layer_name=ca.name
    tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
    mesh.materials.append(hair)
    obj=bpy.data.objects.new("Guard hairs • head, ruff, mantle and tail",mesh)
    obj.visible_shadow=False
    bpy.context.scene.collection.objects.link(obj)
    groups=[obj.vertex_groups.new(name=g.name) for g in skin.vertex_groups]
    source=np.zeros((len(coords),len(groups)),np.float32)
    for vert in surface.vertices:
        for g in vert.groups:source[vert.index,g.group]=g.weight
    w=calc(source[ids])
    keep=np.argpartition(w,-4,axis=1)[:,-4:]
    weight=np.take_along_axis(w,keep,axis=1)
    weight/=weight.sum(axis=1,keepdims=True)
    for i,(names,row) in enumerate(zip(keep.tolist(),weight.tolist())):
        for j,val in zip(names,row):
            if val>1e-6:groups[j].add([3*i,3*i+1,3*i+2],val,"REPLACE")
    return obj
