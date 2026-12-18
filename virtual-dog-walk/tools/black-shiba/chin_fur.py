"""Root short, tapered strands on the new external muzzle only."""
import bpy
import numpy as np
from e2_fit import ease
from fringe import read,unit,create_hair

def graft(skin,hair,pig):
    mesh=skin.data
    pts=read(mesh.vertices,'co',3)*100.
    normals=read(mesh.vertices,'normal',3)
    m=read(mesh.polygons,'material_index',1,np.int32).ravel()
    tri=read(mesh.polygons,'vertices',3,np.int32)[m==2]
    a,b,c=pts[tri].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    rng=np.random.default_rng(704)
    ids=tri[rng.choice(len(area),int(area.sum()*156),p=area/area.sum())]
    n=len(ids)
    r=lambda:rng.random(n)
    u=np.sqrt(r());v=r()
    coeff=np.stack([1-u,u*v,u*(1-v)],1)
    def interp(attr):return (attr*coeff[:,:,None]).sum(1)
    root=interp(pts[ids]);normal=unit(interp(normals[ids]))
    x,y,z=root.T; f=-y
    cheek=ease(f,34,29.2)
    lower=ease(z,42.25,41.68)
    curl=.5*np.sin(6*x+2.8*f-2*z)+.5*np.cos(3*x+3.3*f+6*z)
    flow=np.stack(((.57-.71*lower*cheek)*np.tanh(x*1.3)+curl*.17,np.ones(n),
                   -.36-.37*lower+.12*curl),1)
    tangent=unit(flow-normal*(flow*normal).sum(1,keepdims=True))
    tangent=unit(tangent+np.cross(normal,tangent)*(.19*curl+.43*(r()-.5))[:,None])
    span=np.cross(tangent,normal)
    rgb=interp(pig[ids])
    wet=ease(rgb.mean(axis=1),.45,.16)
    length=(.19+cheek*.25+.065*lower)*(.7+.56*r()+.14*curl)*(1-.64*wet)
    halfwidth=(.007+.012*r()+.004*cheek)*(1-.52*wet)
    tip=root+length[:,None]*(tangent+normal*(.19+.21*r())[:,None])
    centre=root-normal*(.078*length)[:,None]
    ext=halfwidth[:,None]*(span+normal*(r()-.5)[:,None]*.9)
    pos=np.stack([centre-ext,centre+ext,tip],1).reshape(-1,3)*.01
    vn=unit(normal+span*(r()-.5)[:,None]*.54)
    shade=rgb*(.78+.55*r()+.048*curl)[:,None]
    color=np.ones((n,3,4),np.float32)
    color[:,:,:3]=np.clip(np.stack([shade*.91,shade*.91,shade*(.91+.28*r())[:,None]],1),0,1)
    obj=create_hair(skin,mesh,pts,pos,vn,color,ids,interp)
    obj.data.materials[0]=hair.data.materials[0]
    bpy.ops.object.select_all(action='DESELECT')
    for o in (hair,obj):o.select_set(True)
    bpy.context.view_layer.objects.active=hair
    bpy.ops.object.join()
    print('Regrown short hairs',n,flush=True)
