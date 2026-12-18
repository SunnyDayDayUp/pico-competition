"""Sample animated triangle intersections in the long edition. Contacts include intentional touches."""
import sys,os,json,bpy,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).parent))
from long_versions import revision
root=Path(__file__).resolve().parents[1]/'stories/sangetsuki-long'
book=json.loads((root/'book.json').read_text())
def family(o):
    while o.parent:o=o.parent
    return o.name
def audit(n):
    page=book['pages'][n-1]
    ver=revision(n) if os.getenv('CURRENT') else book['assets'][page['id']+'-mini']['prototypeVersion']
    bpy.ops.wm.open_mainfile(filepath=str(root/'build'/(page['id']+'-v'+ver+'.blend')))
    s=bpy.context.scene
    ids={1:range(20,32),2:range(20,32),3:range(20,32),4:[53,54,59,60],5:[53,54],6:[53,54,64],7:range(73,79),8:[43],9:range(20,32),10:range(20,32),11:[*range(20,32),49,50,51],12:[]}[n]
    obs=[o for o in s.objects if o.type=='MESH' and o.name[:2].isdigit() and int(o.name[:2]) not in [1,2,3,4,35,52,90,100]]
    parts={o:int(o.name.split()[0].split('.')[0]) for o in obs}
    actors=[o for o in obs if parts[o] in ids]
    if n in [1,2,11]:actors.extend([o for o in obs if parts[o] in [45,101,102]])
    cache={};polys={};hits=defaultdict(list)
    def geom(o):
        if o in cache:return cache[o]
        ob=o.evaluated_get(dg)
        mat=np.array(ob.matrix_world)
        if abs(np.linalg.det(mat[:3,:3]))<1.e-9:return None
        mesh=ob.data
        v=np.empty(3*len(mesh.vertices),dtype=np.float32);mesh.vertices.foreach_get('co',v)
        v=(v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*100
        lo,hi=v.min(0),v.max(0)
        def tree():
            if o not in polys:
                mesh.calc_loop_triangles()
                f=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',f)
                polys[o]=f.reshape(-1,3).tolist()
            return BVHTree.FromPolygons(v.tolist(),polys[o],all_triangles=True)
        cache[o]=[lo,hi,None,tree,v]
        return cache[o]
    def label(o):
        tag='sole' if '足底' in o.name else 'leg' if '步履' in o.name else ''
        return (family(o) if o.parent else '')+str(parts[o])+tag
    def mobile(o):return o.animation_data or o.data.shape_keys or (o.parent and (o.parent.animation_data or o.parent.parent))
    for frame in range(0,s.frame_end+1,int(os.getenv('STEP','12'))):
        cache={o:g for o,g in cache.items() if not mobile(o)}
        s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
        for a in actors:
            ga=geom(a)
            if not ga:continue
            for b in obs:
                if family(a)==family(b) or (b in actors and a.name>=b.name):continue
                if parts[b] in (11,12,27,28,100,36,43,62) or (n in (9,10,11) and parts[b] in (47,48)):continue
                gb=geom(b)
                if not gb or (ga[0]>gb[1]).any() or (ga[1]<gb[0]).any():continue
                for g in (ga,gb):
                    if g[2] is None:g[2]=g[3]()
                pairs=ga[2].overlap(gb[2])
                cnt=len(pairs)
                if cnt and os.getenv('DETAIL') and not hits[label(a)+'/'+label(b)]:
                    pts=ga[4][np.array([polys[a][i] for i,_ in pairs])].reshape(-1,3)
                    print('XYZ',n,a.name,b.name,frame/24,pts.min(0).round(2),pts.max(0).round(2),flush=True)
                if cnt:hits[label(a)+'/'+label(b)].append((frame/24,cnt))
    print('CONTACT',n,ver,[(k,l[0][0],l[-1][0],max(v for t,v in l)) for k,l in sorted(hits.items())],flush=True)
    Path('/tmp/rujuan-%s-%s.json'%(n,ver)).write_text(json.dumps(hits,ensure_ascii=False))
for i in sys.argv[sys.argv.index('--')+1:]:audit(int(i))
