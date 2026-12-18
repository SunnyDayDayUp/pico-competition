"""Evaluate the anterior neck at rest, during flexion and extension, and with yaw."""
from pathlib import Path
import sys,bpy,numpy as np,json
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from fringe import read
from studio import turn,smile_pose
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
skin=next(o for o in scene.objects if o.name.startswith('Coat'))
me=skin.data
rest=read(me.vertices,'co',3)
x,y,z=rest.T
area=(abs(x)<.046)&(y<-.232)&(y>-.2924)&(z>.337)&(z<.4003)
tri=read(me.polygons,'vertices',3,np.int32)
sel=area[tri].any(1)
near=(abs(x)<.065)&(y<-.213)&(z>.31)&(z<.438)
idx=tri[near[tri].any(1)]
sel=area[idx].any(1)
def inspect():
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    pts=read(skin.evaluated_get(dg).data.vertices,'co',3).astype(float)
    assert np.isfinite(pts).all()
    tree=BVHTree.FromPolygons((pts*100).tolist(),idx.tolist(),all_triangles=True)
    bad={(i,j) for i,j in tree.overlap(tree) if i<j and (sel[i] or sel[j]) and not set(idx[i])&set(idx[j])}
    a,b,c=pts[idx[sel]].transpose(1,0,2)
    assert np.min(np.linalg.norm(np.cross(b-a,c-a),axis=1))>0
    return {'intersecting_pairs':len(bad),'max_motion_mm':round(float(np.linalg.norm(pts[area]-rest[area],axis=1).max())*1000,4)}
poses={}
for key,delta,axis in [('neutral',(0,0,0),'X'),('raise',(-5,-8,-6),'X'),('lower',(5,8,6),'X'),('left',(3,5,11),'Z'),('right',(-3,-5,-11),'Z')]:
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    for name,angle in zip(['Neck','Nape','Head'],delta):
        if angle:turn(rig,name,axis,angle)
    if key=='raise':smile_pose(rig)
    poses[key]=inspect()
    print(key,poses[key])
Path(sys.argv[-1]).write_text(json.dumps(poses,indent=2)+'\n')
