"""Bake steps to GLB. Stance targets stay in book space, including during turns."""
from long_stage import *
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from bisect import bisect_left

def terrain(s):
    # Ray cast against the actual triangles (including the crown of the bridge).
    meshes=[s.p[i] for i in ([57,95] if s.n==4 else [3,4])]
    trees=[]
    for ob in meshes:
        m=ob.data
        trees.append(BVHTree.FromPolygons([v.co*100 for v in m.vertices],[p.vertices[:] for p in m.polygons]))
    def height(x,y):
        top=[tree.ray_cast((x,y,20),(0,0,-1),20)[0] for tree in trees]
        return max([p.z for p in top if p is not None] or [3.53 if s.n==4 else land(x,y)])
    return height

def segment(s,parent,name,widths,c):
    batch=Batch(name)
    line(batch,[(0,0,0),(0,0,1)],widths,c,9)
    oval(batch,(0,0,0),widths[0],widths[0],widths[0]*.56,c,8)
    ob=s.add(batch,parent)
    ob.rotation_mode='QUATERNION'
    def set_frame(t,a,b):
        d=b-a
        q=V((0,0,1)).rotation_difference(d)
        if q.dot(ob.rotation_quaternion)<0:q.negate()
        ob.rotation_quaternion=q;key(ob,'rotation_quaternion',t)
        pose(ob,t,a,size=(1,1,max(.001,d.length)))
    return set_frame

def foot(s,parent,horse,side,front):
    name='45 马腿' if horse else '53 李徵步履' if s.n==4 else '29 小吏步履'
    b=Batch(name+' · 足底')
    if horse:
        loft(b,[(0,0,0,.231,.15),(0,0,.093,.217,.147),(-.08,0,.26,.128,.111)],'473a35',n=10)
        loft(b,[(0,0,0,.233,.157),(0,0,.04,.233,.153)],'292737',n=10)
        upper=segment(s,parent,name+' · 肩',(.456,.308),ivory)
        middle=segment(s,parent,name+' · 膝',(.322,.162),ivory)
        lower=segment(s,parent,name+' · 胫',(.161,.103),ivory)
        pastern=segment(s,parent,name+' · 系',(.145,.121),'e2d6bd')
    else:
        oval(b,(.028,0,.133),.368,.172,.117,hair)
        loft(b,[(.035,0,0,.362,.169),(.035,0,.052,.369,.171)],'514038',n=12)
        upper=segment(s,parent,name+' · 膝',(.236,.185),ink)
        lower=segment(s,parent,name+' · 胫',(.192,.137),ink)
    shoe=s.add(b,parent)
    shoe.rotation_mode='QUATERNION'
    def update(t,p,q,lift,rear):
        if q.dot(shoe.rotation_quaternion)<0:q.negate()
        shoe.rotation_quaternion=q;key(shoe,'rotation_quaternion',t)
        pose(shoe,t,p)
        ankle=p+q@V((-.08 if horse else -.084,0,.214 if horse else .16))
        if horse:
            a=V((1.39*front,.42*side,2.94))
            carpus=a.lerp(ankle,.55)+V(((.48*lift+.84*rear+.05) if front==1 else -.31-.31*lift,0,.08+.18*lift))
            joint=a.lerp(carpus,.43)+V((-.12 if front==1 else .386,0,.02))
            fetlock=ankle.lerp(carpus,.237)+V((-.103,0,0))
            upper(t,a,joint);middle(t,joint,carpus);lower(t,carpus,fetlock);pastern(t,fetlock,ankle)
        else:
            hip=V((0,.237*side,1.89))
            bend=sqrt(max(.018,.92**2-.25*(ankle-hip).length_squared))
            knee=hip.lerp(ankle,.51)+V((.62*bend+.13*lift,0,0))
            upper(t,hip,knee);lower(t,knee,ankle)
    return update

def bake(s,actor,horse=False):
    ground=terrain(s)
    first,last={1:(0,22),2:(0,16),4:(0,44),9:(14.8,18.71),11:(43 if horse else 45.36,53.8 if horse else 55.99)}[s.n]
    ts=list(s.ticks(1,last,first))
    legs=[(side,f) for f in ((1,-1) if horse else (0,)) for side in (-1,1)]
    rest=[V((1.44 if f>0 else -1.34 if f<0 else .097,(.42 if horse else .288)*side,0)) for side,f in legs]
    rows=[];d=[0.]
    for i,t in enumerate(ts):
        s.scene.frame_set(round(t*fps))
        m=actor.matrix_world.copy()
        m.translation*=100
        scale=max(.00001,actor.scale.x)
        yaw=actor.rotation_euler.z
        targets=[m@p for p in rest]
        if i:
            prev=rows[-1]
            step=max((a-b).xy.length for a,b in zip(targets,prev[3]))/max(.19,scale)
            d.append(d[-1]+min(.19,step))
        rows.append((m,scale,yaw,targets,actor.rotation_euler.to_quaternion()))
    period=2.85 if horse else 2.02
    # Plan separate walks between narrative stops. Both feet settle at each
    # stop, even if the next move is a pivot rather than forward translation.
    stops={4:[1,10,13,15,17,24,27,37],2:[.88,1.41,2.68,3.4,11.5,14.65],
           9:[15,18.125],1:[22],11:[]}[s.n]
    cuts=sorted({0,len(ts)-1,*[min(len(ts)-1,bisect_left(ts,t)) for t in stops]})
    # Order the four beats hind-left, fore-left, hind-right, fore-right.
    order=[2,0,3,1] if horse else [0,1]
    plan=[[] for _ in legs]
    for left,right in zip(cuts,cuts[1:]):
        dist=d[right]-d[left]
        if dist<.001:continue
        count=max(len(legs),round(dist*len(legs)/period)+len(legs)-1)
        beat=dist/count
        for beat_id in range(count):
            j=order[beat_id%len(legs)]
            centre=d[left]+beat*(beat_id+.5)
            half=beat*(.78 if horse else .47)
            dest=right if beat_id+len(legs)>=count else min(right,bisect_left(d,centre+.5*len(legs)*beat))
            start=max(d[left],centre-half)
            end=min(d[right],centre+half)
            # Snap the double-support instant to the export grid. Without this,
            # two alternating swings can straddle the same pair of GLB frames.
            if not horse:
                start=d[min(right,bisect_left(d,start))]
                end=d[min(right,bisect_left(d,end))]
            if end>start:plan[j].append((start,end,dest))
    for j,(side,f) in enumerate(legs):
        update=foot(s,actor,horse,side,f)
        windows=plan[j]
        anchors=[0]+[dest for _,_,dest in windows]
        targets=[]
        for k in anchors:
            m,scale,yaw,pts,q=rows[k]
            p=pts[j].copy()
            r=Quaternion((0,0,1),yaw)
            # Fit the contact plane from the heel and toe; retain the yaw of the footprint.
            dx=r@V((.265*scale,0,0));dy=r@V((0,.134*scale,0))
            def h(v):return ground(v.x,v.y)
            slope=lambda v:atan2(h(p+v)-h(p-v),max(.01,2*v.length))
            q=r@Quaternion((0,1,0),-slope(dx))@Quaternion((1,0,0),slope(dy))
            # Include the corners of the shoe at the bridge lip and the book fold.
            length,width=(.23,.15) if horse else (.36,.17)
            rim=[q@V(((length*cos(a)+(.035 if not horse else 0))*scale,width*sin(a)*scale,0))
                 for a in (k*pi/6 for k in range(12))]
            p.z=max([h(p)]+[h(p+v)-v.z for v in rim])+.008
            if s.n==4:
                p.z=max(p.z,max(h(p+v*f)-v.z*f for v in rim for f in (.25,.5,.75))+.012)
                # Accommodate the small transverse strips marking the return slope.
                p.z+=.025
            targets.append((p,q))
        a=0
        for i,t in enumerate(ts):
            m,scale,yaw,pts,rot=rows[i]
            while a+1<len(windows) and d[i]>=windows[a][1]:a+=1
            begin,end,_=windows[a]
            gap=d[anchors[a+1]]-d[anchors[a]]
            u=ramp(d[i],begin,end)
            p0,q0=targets[a];p1,q1=targets[a+1]
            p=p0.lerp(p1,u)
            lift=sin(pi*u)*min(1,gap/(.54*period))
            p.z+=lift*(.42 if horse else .294)*scale
            q=q0.slerp(q1,u)
            rear=0
            if scale<.105:
                p=rest[j].copy();q=Quaternion()
            else:
                p=m.inverted()@p;q=rot.inverted()@q
                if s.n==4:
                    # The torso compresses during the handoff. Keep the shoe plane
                    # independent of non-uniform scaling at the waist.
                    normal=(m.to_3x3().transposed()@(rot@q@V((0,0,1)))).normalized()
                    q=(q@V((0,0,1))).rotation_difference(normal)@q
                if s.n==2 and f==1:
                    rear=ramp(t,.10,.81)*(1-ramp(t,1.48,2.67))
                    p=p.lerp(rest[j]+V((.52 if side<0 else -.26,0,1.15 if side<0 else .73)),rear)
                    q=q.slerp(Quaternion((0,1,0),.58),rear)
            update(t,p,q,lift,rear)
    s.scene.frame_set(0)
