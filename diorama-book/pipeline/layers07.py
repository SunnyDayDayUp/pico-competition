"""Curved cut-paper washes, tree silhouettes and broken ink edges for the three studies."""
from long_stage import *

def wash(b,x0,x1,y,topline,base,crest,foot,seed,depth=.65,edge=None,trees=0):
    rng=random.Random(seed)
    n=round((x1-x0)*4)
    prev=None
    for i in range(n+1):
        x=x0+i*(x1-x0)/n
        h=topline(x)+rng.uniform(-.067,.067)
        y0=y+depth*(.35*sin(x*.51+seed)-.92*(x/23)**2+.22*sin(x*1.21))
        row=[(x,y0-u*depth*.76,h+(base-h)*u) for u in (0,.09,.31,.66,1)]
        def dye(u):
            return mix(crest,foot,min(1,u*(1.12 if seed==68 else 2.43)))
        if prev:
            for j,(u,v) in enumerate(zip((0,.09,.31,.66),(.09,.31,.66,1))):
                tint=.98+.05*sin(.28*x+seed)+rng.uniform(-.025,.025)
                c,e=tone(dye(u),tint),tone(dye(v),tint)
                b.face([prev[j],prev[j+1],row[j+1],row[j]],[c,e,e,c])
            cap=[(a,d+.113,f) for a,d,f in [prev[0],row[0]]]
            b.strip([prev[0],row[0]],cap,edge or tone(crest,1.14))
            b.strip(cap,[(a,d,base) for a,d,f in cap],crest)
            if edge and i%5!=1:
                b.ribbon([prev[0],row[0]],[.058,.029],edge)
        prev=row
        if trees and rng.random()<trees:
            # Sparse ink marks in relief, not a repeated printed treeline.
            pinelet(b,x,y0-.084,h-.088,rng.uniform(.36,1.31),tone(crest,.55),rng)

def pinelet(b,x,y,z,h,c,r):
    lean=r.uniform(-.31,.31)
    b.ribbon([(x,y,z),(x+lean*h,y,z+h)],[h*.069,.025],c)
    for k in range(5):
        u=.38+k*.145
        w=h*(1.12-u)*r.uniform(.37,.87)
        xx=x+h*u*lean
        b.face([(xx-w,y,z+h*u),(xx-w*.23,y-.032,z+h*(u+.14)),(xx+w*.26,y,z+h*(u+.12)),(xx+w,y,z+h*(u-.02)),(xx,y-.01,z+h*(u-.04))],tone(c,.86+k*.069))

def distance_layers(s,night):
    b=Batch('90 远岫 · 暮色')
    wash(b,-22.9,22.9,14.96,lambda x:18.3+.37*sin(.33*x)+.19*sin(.94*x)-5.3*(x/23)**8,
        3.15,'172238' if night else '233958','71819a' if night else '8eaccf',68,.24)
    for i,(y,h) in enumerate([(13.22,14.28),(11.03,11.95),(8.42,9.72),(5.14,7.44)]):
        def skyline(x):
            rim=h-1.44*exp(-((x-1.6)/4.28)**2)+.71*sin(x*.46+1.87*i)+.36*cos(.94*x+i)+.18*sin(1.81*x)+.73*cos(x*.153+i)+.97*abs(x/23)-6*(x/23)**10
            return max(3.4,rim-(4.4*exp(-(x/5.8)**4) if night and i>=2 else 0))
        wash(b,-22.74,22.74,y,skyline,3.32,
             (['425775','33445f','243653','192948'] if night else ['73839b','506785','3e5474','354965'])[i],
             (['a5b1bd','8496b4','627b98','375374'] if night else ['efdec3','dfdfd6','cad0d7','abbacb'])[i],
             20+i,1.17,None,.12+.055*i)
    s.add(b)

def tuft(b,p,w,c,r):
    # Small cut leaves wrap around an irregular crown.
    x,y,z=p
    for j in range(10):
        a=tau*j/10
        l=r.uniform(.52,1.16)*w
        u=V((l*cos(a),l*sin(a)*.57,l*r.uniform(.06,.42)))
        v=V((-.24*u.y,.21*u.x,.22*l))
        o=V((x,y,z))
        b.face([o,o+.57*u+v,o+u,o+.58*u-v],tone(c,r.uniform(.73,1.28)))

def alarm(s):
    # Keep the contour of the original pass and the physical road. Shorten the
    # rear folds to clear the multiple intermediate ink washes.
    for n in range(5,12):
        o=s.p[n]
        for v in o.data.vertices:
            x,y,z=v.co*100
            if n==11:z*=.82
            else:z=3.3+(z-3.3)*(.91 if n in (6,7) else .71)
            v.co=cm((x,y,z))
    s.p[12].location=cm((-.9,-2.3,-1.42))
    distance_layers(s,False)
    # A separate bent middle ground behind the road. Stop below the sightline
    # to the horse and at the white edge of the road.
    b=Batch('91 坡脚与疏松')
    for j in range(3):
        y=3.71-1.05*j
        end=roadx(y)-2.82
        wash(b,-22.7,end,y,lambda x:3.7+max(0,min(1,(end-x)/7))*(2.6-.61*j+.63*sin(.53*x+j*2)+.19*cos(x*.77)),3.26,
             ['465a78','536480','324769'][j],['bfcad6','acb7c5','8f9fb5'][j],42+j,.77,None,.18 if j==0 else .045)
    s.add(b)
    # More dilute distant grass, less contrast on the treeline and the flat glade.
    for idx in (3,4,5,6,7,8,9,10,11,17,18,19):
        ob=s.p[idx];attr=ob.data.color_attributes['Pigment']
        colors=np.empty(len(attr.data)*4,dtype='f');attr.data.foreach_get('color',colors)
        a=colors.reshape(-1,4)[:,:3]
        if idx in (3,4,19):
            points=np.empty(len(ob.data.vertices)*3,dtype='f')
            ob.data.vertices.foreach_get('co',points)
            x,y,z=points.reshape(-1,3).T*100
            pool=np.exp(-((x+4.48)/6.8)**2-((y+5.7)/4.8)**2)[:,None]
            a[:]=a*(np.array([.35,.46,.66])+.42*pool)+pool*np.array([.10,.048,.012])
            if idx==19:a[:]=a*.28+np.array([.131,.164,.213])
        elif idx in (17,18):a[:]=a*np.array([.66,.75,.89])
        elif idx==11:a[:]*=.8
        else:a[:]=a*.67+np.array([.041,.057,.08])
        attr.data.foreach_set('color',colors)
    # A continuous balanced paper foreground across the alarm and retreat.
    # Scale is common to the two travellers and returns to 1 at both page joins.
    # Lift the overhanging bough above the rider, including every wind target.
    for n in (13,14):
        mesh=s.p[n].data
        for shape in mesh.shape_keys.key_blocks:
            for pt in shape.data:
                x,y,z=pt.co*100
                k=ramp(x,-17,-5.4)
                pt.co.z+=.057*k*(1-.48*ramp(z,14.4,20))
                pt.co.y+=.032*k+.017
                pt.co.x-=.018*k+.014
        for v,p in zip(mesh.vertices,mesh.shape_keys.key_blocks[0].data):v.co=p.co
    # Leave space behind the tail during the turn.
    for v in s.p[19].data.vertices:
        x,y,z=v.co*100
        if -12<x<-7 and -2<y<0:v.co.z*=.75
    horse=s.p[20].parent
    scribe=s.p[29].parent
    from road_motion import placement
    for foot,actor in enumerate((horse,scribe)):
        for t in s.ticks(1):
            pos,rot,size=placement(2,t,bool(foot))
            x,y,z=pos;rx,pitch,yaw=rot
            stop=ramp(t,.06,.84)*(1-ramp(t,1.41,2.65))
            near=1+.78*ramp(t,0,.88)*(1-ramp(t,3.21,13.4))
            if not foot:
                yaw+=.60*stop
                pitch-=.342*stop
                # Rear fetlocks stay on the paper as the chest lifts.
                z+=size*(1.39*near*sin(.477)-.168)*stop
            else:
                # The scribe recoils two short paces down the same road. His
                # silhouette must clear the tucked hoof, even from a high view.
                dodge=ramp(t,.1,.78)*(1-ramp(t,3.39,7.5))
                y0=y
                y-=2.24*dodge
                x+=(roadx(y)-roadx(y0))
                z+=land(x,y)-land(pos[0],y0)
                pitch+=.061*stop
                yaw-=.18*stop
            pose(actor,t,(x,y,z),(rx,pitch,yaw),size*near)
    for n in (23,24,25,26):
        for t in s.ticks(2):
            from road_motion import stride
            a,f=stride(2,t)
            check=ramp(t,.18,.79)*(1-ramp(t,1.29,2.56))
            pose(s.p[n],t,rot=(.019*f*sin(a),.034*f*sin(2*a-.36)+.153*check,-.055*check))
    for light in s.lights:light.data.energy*=6.2
    s.ember.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.47
    s.preview=1.08
