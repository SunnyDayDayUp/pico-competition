"""Build the reusable moonlit book stage. Run via pipeline/build.py in Blender."""
from math import sin,cos,pi,tau,sqrt,exp
import random
from mathutils import Vector
from paper import Batch,mix,tone

def top(x,y):
    return 2.84+.56*sin(pi*abs(x)/26)**1.4-.38*exp(-abs(x)*1.45)+.06*cos(y*.29+x*.12)
def roadx(y):
    return -1.75+3.05*sin(.44*y+.5)+.06*y
def land(x,y):
    t=max(0,min(1,(y+15)/29))
    return top(x,y)+.045+(.2+.8*t)*max(0,min(1,(24-abs(x))*.5))*(
        .13+.24*t+(.18+.32*t)*sin(x*.45+y*.18)**2+.14*cos(x*.7-y*.32)**2+
        (1-exp(-((x-roadx(y))/6)**2))*(1.7*t+.32*(1+sin(x*.54-y*.22))))

def binding():
    b=Batch('01 Cloth binding')
    # Rounded navy linen cover, recessed channels on either side of the hinge.
    def rim(x,y,r,z):
        return [(a*(x-r)+r*cos(i*pi/2+j*pi/10),c*(y-r)+r*sin(i*pi/2+j*pi/10),z)
                for i,(a,c) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for j in range(6)]
    rings=[rim(25-d,16-d,.38,z) for d,z in [(.14,.01),(.02,.095),(0,.22),(0,.43),(.075,.52),(.17,.565)]]
    b.face(rings[0][::-1],'13243c');b.face(rings[-1],'253957')
    for i,(a,d) in enumerate(zip(rings,rings[1:])):
        b.strip(a+[a[0]],d+[d[0]],['182740','243960','132846','384e70','263b5a'][i])
    for off in [.23,.31]:
        r=rim(25-off,16-off,.35,.575)
        b.ribbon(r+[r[0]],[.037]*(len(r)+1),'c3a477',(0,0,1))
    for sign in (-1,1):
        for x in (1.3,1.43):
            b.rod([(sign*x,-15.98,.36),(sign*x,15.98,.36)],[.27,.27],'132038',8)
    # Threaded headbands curve through the recess at either end of the fold.
    for y in (-15.46,15.46):
        for k in range(-4,5):
            x=.134*k
            b.rod([(x,y*.978,.53),(x,y,.72),(x,y,1.17-.034*abs(k)),(x,y*.977,1.35)],
                  [.073,.086,.084,.071],('b2915c','233654','596271')[k%3],6)
    p=Batch('02 Deckled folios')
    # Generate the deckle once per edition. Never consume the landscape's seed
    # for new decorative details, so every opened spread has the same binding.
    deckle=random.Random(1301)
    for sign in (-1,1):
        xs=[sign*j for j in [.02,.14,.32,.56,.88,1.4,2.1,3.2,5,7,9,11,14,17,20,22,23.6,24.28]]
        ys=[-15.36+i*30.72/75 for i in range(76)]
        loop=[(x,ys[0]) for x in xs]+[(xs[-1],y) for y in ys[1:]]+[(x,ys[-1]) for x in xs[-2::-1]]+[(xs[0],y) for y in ys[-2::-1]]
        if sign<0:loop.reverse()
        prev=None
        for i in range(31):
            t=i/30; dx=random.uniform(-.08,.08);dy=random.uniform(-.07,.07)
            pts=[]
            for x,y in loop:
                j=abs(x)/24.28
                pts.append((x+sign*j*(dx-.16*t+random.uniform(-.042,.042)),y+(dy+random.uniform(-.064,.064))*y/15.36,.56+(top(x,y)-.56)*t+random.uniform(-.016,.016)))
            if prev:
                col=random.choice(['d1b48f','efdbba','a2805e','dfc099','e7cfa8','c8aa86'])
                # Continuous shadows between signatures and paler cut edges.
                p.strip(prev+[prev[0]],pts+[pts[0]],lambda j:[
                    tone(col,v*deckle.uniform(.975,1.025)) for v in (.71,1.04,1.04,.71)])
                if i in (7,14,22,30):
                    # A slightly proud fore-edge catches the light from the left.
                    line=[(x+sign*.033*(abs(x)/24)**5,y+.049*(y/15.36)**7,z-.004) for x,y,z in pts]
                    p.strip(pts+[pts[0]],line+[line[0]],'f3dbb7')
            else:p.face(pts[::-1],'98826c')
            prev=pts
        for a,d in zip(xs,xs[1:]):
            p.strip([(a,y,top(a,y)) for y in ys],[(d,y,top(d,y)) for y in ys],'efe3cd')
    return b,p

def valley():
    b=Batch('03 Ink wash terrain')
    road=Batch('04 The returning path')
    def pigment(x,y):
        edge=min(1,(23.4-abs(x))*.54,(y+15)*.34)
        t=.48+.24*sin(x*.32+y*.46)+.14*cos(x*.61-y*.42)+.22*sin(.77*y+x*.13)
        t+=.075*sin(1.61*x-.95*y)*sin(.75*x+.87*y)
        shade=mix('b4bed0','374e70',min(.96,max(0,t)))
        # Pooling at the foot of the hills and a scraped light gutter.
        dist=abs(x-roadx(y))
        col=mix('f1ddbe',shade,max(0,edge)*min(1,.55+.58*dist/6))
        shade=.25*exp(-((dist-(1.97-1.63*(y+15)/29))/.58)**2)
        shade+=.31*exp(-((x+20)/3.3)**2-((y+6)/4.5)**2)
        return tone(col,1-shade)
    prev=None
    for j in range(85):
        y=-14.92+j*29.8/84
        row=[]
        for i in range(121):
            x=(i-60)*.39
            row.append((x,y,land(x,y)))
        if prev:
            for i in range(120):
                points=[prev[i],prev[i+1],row[i+1],row[i]]
                fade=random.uniform(.96,1.025)
                b.face(points,[tone(pigment(x0,y0),fade) for x0,y0,_ in points])
        prev=row
    prev=None
    for j in range(135):
        t=j/134
        y=-14.85+t*28.3
        x=roadx(y)
        w=(2.04-1.76*t)*(.97+.09*sin(y*1.8))
        row=[(a,y,land(a,y)+.075) for a in [x+w*(i-9)/9 for i in range(19)]]
        if prev:
            for i in range(18):
                c='c9bca7' if i in (0,17) else ('ead8bc' if i in (1,2,15,16) else 'f5e7cf')
                road.face([prev[i],prev[i+1],row[i+1],row[i]],tone(c,random.uniform(.963,1.02)))
        prev=row
    # Swept pigment runs parallel to the single paper road.
    rng=random.Random(267)
    for _ in range(145):
        y=rng.uniform(-14.65,6)
        d=rng.uniform(-.94,.94)
        length=rng.uniform(.11,.88)
        points=[]
        for k in range(4):
            u=y+length*k/3
            x=roadx(u)+d*(2.04-1.76*(u+14.85)/28.3)*(.97+.09*sin(u*1.8))
            points.append((x,u,land(x,u)+.088))
        road.ribbon(points,[.003,.031,.02,.002],rng.choice(('dec9a9','eddaba','f5eacc')),(0,0,1))
    return b,road

def ridge(name,profile,base_y,hue,basecolor,depth):
    # Each ridge is a folded, double-sided sheet. Its lit cut edge has thickness.
    b=Batch(name)
    nodes=[]
    for (x,h),(x1,h1) in zip(profile,profile[1:]):
        n=max(2,round((x1-x)/.72))
        for j in range(n):
            u=j/n
            nodes.append((x+(x1-x)*u,h+(h1-h)*u+random.uniform(-.21,.21)))
    nodes.append(profile[-1])
    folds=[]
    rng=random.Random(name)
    for j,(x,h) in enumerate(nodes):
        z=top(x,base_y)-.08
        y=base_y+depth*(.23*sin(j*1.2)+.21*cos(j*.54)+random.uniform(-.095,.095))
        drift=2.6*sin(x*.31)-1.6*cos(x*.29)
        folds.append([(x+u*drift*min(1,(23-abs(x))/3)+.23*sin(j*1.1+u*7),y-(1-u)*.06-u*depth*1.42+sin(u*5+j*.6)*.26,z+h*(1-u)+.19*sin(u*13+j*.24)) for u in [0,.018,.19,.43,.75,1]])
    for j,(a,d) in enumerate(zip(folds,folds[1:])):
        # Long tonal changes follow the folds, with lighter ink near the mist.
        t=min(1.09,max(.24,.71+(a[0][1]-d[0][1])*.77+random.uniform(-.13,.08)))
        for k in range(5):
            c0=mix(tone(hue,t),basecolor,[.015,.038,.17,.49,.81][k])
            c1=mix(tone(hue,t),basecolor,[.038,.17,.49,.81,1][k])
            b.face([a[k+1],d[k+1],d[k]],[c1,c1,c0])
            b.face([a[k+1],d[k],a[k]],[tone(c1,1.1),tone(c0,1.18),tone(c0,1.12)])
            if k<3 and j%3!=1:
                # Dry-brush strokes cling to individual triangular fold planes.
                # Barycentric endpoints keep every slash on its own plane.
                p,q,r=map(Vector,(a[k],a[k+1],d[k]))
                p.y-=.021;q.y-=.021;r.y-=.021
                for u in (.07,.18,.36):
                    x=p.lerp(r,u)
                    z=x.lerp(q,rng.uniform(.29,.97))
                    width=rng.uniform(.023,.078)
                    b.face([x,z,x.lerp(r,width)],mix(c0,tone(hue,.22),.48))
            if k==0 and j%4!=0:
                for m in [0,1]:
                    p=Vector(a[0]).lerp(Vector(d[0]),random.uniform(.1,.9))
                    end=p.lerp(Vector(a[3]),random.uniform(.3,.95))
                    p.y-=.05;end.y-=.05
                    b.ribbon([p,end],[random.uniform(.01,.04),.003],tone(hue,.52))
        b.strip([a[0],d[0]],[(v[0],v[1]+.13,v[2]+.01) for v in [a[0],d[0]]],'f9deb3')
        cut=rng.uniform(.045,.127)
        b.strip([a[0],d[0]],[(v[0],v[1]-.036,v[2]-cut) for v in [a[0],d[0]]],'f5d9ac')
    # Carry a folded back skin down to the plane, wider than the crest.
    back=[(r[0][0],r[0][1]+.13,r[0][2]+.01) for r in folds]
    foot=[(r[0][0],r[0][1]+.29,top(r[0][0],base_y)) for r in folds]
    b.strip(back,foot,hue)
    for i in (0,-1):
        b.face(folds[i]+[foot[i],back[i]],basecolor)
    for i in range(len(folds)-1):
        b.face([folds[i][-1],folds[i+1][-1],foot[i+1],foot[i]],basecolor)
    return b

def mountains():
    return [
      ridge('05 Distant range',[(-23,1),(-20,5),(-16,7),(-12,12),(-9,11),(-5,9),(-2,5),(1,3.65),(4,6),(8,9),(12,10),(16,11),(20,6),(23,2)],14.5,'9faec4','f1dfbd',.61),
      ridge('06 Snow ridge',[(-23,1),(-21,6),(-17,9),(-15,8),(-12,12),(-10,14),(-9,13),(-7,17.2),(-5.9,15),(-4.8,15.3),(-3.5,12.8),(-2.6,13.3),(-1.2,8),(1.2,3),(4,2),(8,1)],12.4,'51688c','cad4dd',1.65),
      ridge('07 Eastern range',[(-5,1),(-1,2),(3,4),(6,7.4),(9,11),(10,10.5),(12.2,14),(13,13.5),(14.5,15.2),(17,10.4),(18.2,11.2),(21,7),(23,2)],11.65,'425778','b8c8d5',1.58),
      ridge('08 Pass',[(-23,1),(-21,6),(-16,8),(-12,9.8),(-9.8,8.3),(-8.4,9.2),(-5,6.8),(-2,4.8),(1.5,2.4),(5.6,6.2),(8,8.9),(10,7.3),(13,9),(16,8),(20,5),(23,1)],9.35,'384d6c','b1bece',1.18),
      ridge('09 West foothill',[(-23,1),(-21,5),(-18,6.8),(-14,6),(-11,5),(-9,4),(-6,5.4),(-4,4.3),(-2,3.7),(.5,1.2)],6,'4e6786','afbdcd',1.2),
      ridge('10 East foothill',[(1,1),(3,3),(6,4),(10,7.8),(15,6.5),(17,7.9),(21,5.3),(23,1)],5.7,'2e4866','889db6',1.08)]

def atmosphere():
    b=Batch('11 Cloud scrolls')
    for x,y,z,l,c in [(-13,10.7,13.6,15,'d2dbe4'),(-7.6,10.5,11.2,13,'b4c5d3'),(14,10.1,13.1,14,'e9dfc9'),(7.4,8.1,9.7,11,'a4b5c8'),(-12,5,8.5,11,'b2c4d6'),(12,4.4,7.9,13,'c7cfd1')]:
        # Long, torn curls of mist. Two return strokes have different lengths.
        def wisp(t):
            return (x+l*(t-.5)+.62*sin(4*pi*t),y-.38*sin(tau*t),
                    z+.38*sin(6*t+.6)+.31*sin(t*13))
        ts=[j/64 for j in range(65)]
        widths=[.004+sin(pi*u)**1.4*(.53+.32*sin(11*u)) for u in ts]
        b.ribbon([wisp(u) for u in ts],widths,c)
        for start,stop,offset in ((8,56,-.22),(17,39,.29)):
            pts=[(a,d-.049,e+offset) for a,d,e in (wisp(u) for u in ts[start:stop+1])]
            b.ribbon(pts,[sin(pi*k/(stop-start))*.088+.004 for k in range(len(pts))],'f2dfbc')
    moon=Batch('12 Waning moon')
    # Two intersecting circles leave a narrow, curved crescent.
    r=1.54;cx=18.1;cy=13.86;cz=19.34
    a=[];d=[]
    for j in range(65):
        t=(j/64-.5)*2*1.38
        a.append((cx+r*cos(t),cy,cz+r*sin(t)))
        d.append((cx+r*(cos(t)-.53*(cos(t)-cos(1.38)))-.015,cy+.025,cz+r*sin(t)))
    moon.strip(a,d,lambda k:mix('f9d7a5','fff2cb',.5+.5*sin(pi*k/64)))
    back=[(x,y+.095,z) for x,y,z in a]
    inner=[(x,y+.095,z) for x,y,z in d]
    moon.strip(a,back,'ecce9d');moon.strip(d,inner,'bfa984')
    moon.strip(inner,back,'ecd6ae')
    return b,moon

def pine():
    b=Batch('13 Old pine · folded trunk')
    n=Batch('14 Old pine · needles')
    bark='233249'
    def limb(pts,r):
        b.rod(pts,r,bark,7)
        # Long bark plates folded over the front, with broken gold cut edges.
        for j in range(len(pts)-1):
            a,d=map(Vector,pts[j:j+2])
            tangent=d-a
            across=tangent.cross(Vector((0,-1,0))).normalized()
            for k in (-1,0,1):
                offset=.48*k+.08*sin(j*3+k)
                p=a+across*(offset*r[j])+Vector((0,-.93*r[j],0))
                q=d+across*((offset+.11)*r[j+1])+Vector((0,-.96*r[j+1],0))
                m=p.lerp(q,.55)+Vector((0,-.13*r[j],.02))
                edge=across*(.24*r[j])
                b.face([p-edge,m,q,p+edge],['354358','192538','293952'][k+1])
                if k==-1 or (j+k)%3==0:
                    b.ribbon([p-edge,m,q],[.017,.087*r[j],.011],'d6b27f' if k<0 else '7a8082')
    limb([(-20,-6.4,3),(-21,-6.8,4.8),(-20.8,-6.4,7.2),(-19.2,-6.6,9.35),(-18.6,-6,11.8),(-16.8,-5.5,12.75),(-15.9,-5.5,14.8),(-14,-5.7,15.7),(-14.4,-5.6,17.1),(-12.4,-5.5,18.25),(-12,-5.6,19.1)],[1.48,1,.86,.83,.73,.62,.54,.46,.36,.26,.11])
    for x,y,z in [(-17,-8,3.2),(-21.7,-10,3.4),(-18,-4,3.45),(-23,-5,3.05),(-22,-8.1,3.45)]:
        limb([(-20.9,-6.6,5.2),((x-20.6)*.5,(y-6.3)*.5,3.9),(x,y,z)],[.74,.41,.05])
    arms=[
     [(-16.1,-5.6,14.7),(-14.6,-5.8,14.9),(-12,-6.3,14.15),(-10,-6.3,14.5),(-8,-6.8,13.5),(-5.4,-6.6,13.4),(-3.3,-6.4,12.45),(-1.6,-6.4,12.7)],
     [(-14.3,-5.6,17),(-12.5,-5.4,17.9),(-10.3,-5,17.6),(-8.4,-5,17.9),(-6.2,-5.25,17.4)],
     [(-14.1,-5.5,16.7),(-15.3,-5.3,18.2),(-16.7,-5.6,18.7),(-18.1,-5.3,18.3),(-19.4,-5.2,19)],
     [(-18.5,-6.1,11.5),(-19.2,-5.7,13.4),(-20.6,-6.1,14.2),(-21.7,-5.8,13.9),(-23.1,-5.8,14.85)],
     [(-17.6,-5.9,12.2),(-16.6,-4.7,12.3),(-15.8,-4,11.8),(-14.3,-4,11.8),(-13.2,-3.6,12.3)],
     [(-14.1,-5.7,15.6),(-13.5,-7,15.9),(-12.1,-7.8,15.3),(-10.2,-8.4,15.65)]]
    def fan(x,y,z,w):
        # Irregular fans of die-cut pine needles, individually silhouetted.
        c=random.choice(['1e304a','152844','2c445f','253b5a'])
        for j in range(11):
            angle=.11+2.92*j/10+random.uniform(-.08,.08)
            l=random.uniform(.84,1.1)*w
            a=Vector((x,y,z));d=a+Vector((l*cos(angle),random.uniform(-.15,.15)*l,l*sin(angle)*.87))
            mid=a.lerp(d,.60)
            tip=random.choice(['e6c397','75808a','b79b74'])
            n.ribbon([a,mid,d],[.052*w,.096*w,.013*w],
                     lambda k:c if not k else [c,c,tip,tip])
    arms.extend([
      [(-12.4,-5.5,18.25),(-12,-5.6,19),(-10.6,-5.4,19.7),(-9,-5.4,19.2)],
      [(-15.2,-5.5,18),(-16,-5.8,19.15),(-15.5,-6,20.03),(-14,-6,20.36),(-12.6,-6,20.2)]])
    for arm in arms:
        limb(arm,[.32*(1-j/len(arm))+.025 for j in range(len(arm))])
        for i,(x,y,z) in enumerate(arm[1:]):
            for j in range(2):
                end=(x+random.uniform(-1.18,1.18),y+random.uniform(-.7,.7),z+random.uniform(.23,1.08))
                mid=((x+end[0])/2,y,z+.24)
                b.rod([(x,y,z),mid,end],[.09,.055,.015],bark,4)
                for k in range(3):
                    fan(end[0]+(k-1)*.55,end[1]+random.uniform(-.18,.18),end[2]-.2*abs(k-1),random.uniform(.57,1.2))
    return b,n

def forest():
    b=Batch('15 Distant pines')
    for x,y,z,scale in [(-11,4.7,6.5,1.6),(-8,4.3,6.1,1.25),(-6.25,4.25,6,1.3),(2.9,7.9,6.9,.91),(6,4,6.7,1.4),(9,4,7.8,1.77),(13,4.1,8.4,1.9),(18,4.4,8.3,1.37)]:
        for j in range(4):
            a=x+random.uniform(-1.5,1.5); t=z+scale*random.uniform(.33,1.1)-.46
            c=random.choice(['374b66','293d58','435775'])
            b.ribbon([(a,y,land(a,y)-.18),(a-.12,y,t-.35),(a+.08,y,t)],[.09,.067,.038],c)
            for off in (-1,0,1):
                u=a+.24*scale*off;v=t-abs(off)*random.uniform(.18,.44)
                b.ribbon([(a,y,t-.55),(u,y,v)],[.064,.025],c)
                for k in range(3):
                    px=u+random.uniform(-.19,.19)
                    b.face([(px+scale*.16*cos(j*tau/9),y-.015*k-.058*off,v+.14*sin(j*tau/9)+random.uniform(-.035,.035)) for j in range(9)],c)
    return b

def rockery():
    b=Batch('16 Folded outcrops')
    rng=random.Random(371)
    for x,y,w,h in [(-21,-10,3.25,3.4),(-18.3,-11.4,3,2.4),(-16.2,-12,2,1.05),(-14.4,-12,1,1),(-8.5,-13.6,1.9,.84),(-7,-13.3,1,.65),(11,-13,2.3,1.2),(15,-12.8,3.1,2.4),(18,-11,3.3,3.1),(21,-10,2.3,3.5),(22,-5.8,1.6,2.8),(-22,-1,1.3,2.3)]:
        ring=[];mid=[]
        lean=rng.uniform(-.42,.38)
        slope=rng.uniform(-.24,.26)
        for i in range(7):
            t=tau*i/7
            dx=w*cos(t);dy=w*.62*sin(t)
            ring.append((x+dx,y+dy,land(x+dx,y+dy)-.19))
            mid.append((x+dx*rng.uniform(.47,.92)+w*lean*.31,y+dy*rng.uniform(.5,.86),
                        land(x,y)+h*min(.96,max(.18,random.uniform(.29,.82)+slope*cos(t)))))
        tip=(x+lean*w,y-.12*w,land(x,y)+h)
        for j in range(7):
            k=(j+1)%7
            b.face([ring[j],ring[k],mid[k],mid[j]],random.choice(['253350','2c3e58','40526a']))
            b.face([mid[j],mid[k],tip],random.choice(['344765','51617c','70809a']))
            if j%3==0:
                h=Vector(tip)+Vector((-.015,-.018,.024))
                v=Vector(mid[j])+Vector((-.018,-.019,.021))
                b.ribbon([v,h],[.073,.029],'edc993')
            if j in (3,4,5):
                # Offset clefts along a side of the fold rather than converging
                # on the same point. The cut rock keeps an asymmetric silhouette.
                for u in (.12,.23,.61):
                    a=Vector(mid[j]).lerp(Vector(mid[k]),u)
                    d=a.lerp(Vector(tip),rng.uniform(.26,.74))
                    d=d.lerp(Vector(mid[k]),.21)
                    a.y-=.022;d.y-=.018
                    b.ribbon([a,d],[rng.uniform(.031,.061),.005],'394764')
        if h>1.3:
            for j in range(3):
                x0=x+(.72+.14*j)*w*(1 if x<0 else -1)
                y0=y-.33*w+.27*j
                z0=land(x0,y0)
                for k in range(5):
                    delta=.22*(k-2)+rng.uniform(-.11,.11)
                    rise=rng.uniform(.29,.85)
                    b.ribbon([(x0,y0,z0-.07),(x0+.27*delta,y0,z0+.71*rise),(x0+delta,y0+.06,z0+rise)],
                             [.063,.112,.007],rng.choice(('596b80','304359','998c7a')))
    return b

def reeds():
    blades=Batch('17 Silvergrass · blades')
    seed=Batch('18 Silvergrass · silk')
    rng=random.Random(817)
    for i in range(158):
        x=random.uniform(2.3,20.35);y=random.uniform(-12.9,2.8)
        if x<roadx(y)+2.75:continue
        z=land(x,y)-.14
        h=(1.96+6.2*((y+13)/16)**.82+1.52*x/22)*random.uniform(.65,1.19)
        bend=min(21.5-x,random.uniform(.24,.56)*h)
        for j in range(5):
            ht=h*random.uniform(.45,.95)
            end=bend*random.uniform(-.54,1.22)
            drift=random.uniform(-1,1)
            c=random.choice(['627794','334763','a6afb3','2a4366','71859b','425c77','acb7c1'])
            line=[];width=[]
            for k in range(7):
                t=k/6
                line.append(Vector((x+end*t*t+end*.22*t,y+drift*t,z+ht*(1.68*t-.81*t*t))))
                width.append((.085+.18*sin(pi*t))*(1-t**4)+.006)
            blades.ribbon(line,width,c,(drift*.6,1,0))
            if j%3==0:blades.ribbon([v+Vector((0,-.018,0)) for v in line],[.037-.005*k for k in range(7)],'d4c2a5')
        if i%3==0:continue
        line=[Vector((x+bend*(j/9)**1.85,y-.2*j/9,z+h*(1.34*j/9-.34*(j/9)**2))) for j in range(10)]
        seed.ribbon(line,[.051-.026*j/9 for j in range(10)],'ddc9a8')
        a=line[-1]
        size=random.uniform(1.45,2.27)
        def stalk(t):return a+Vector((size*t,-.035*t,size*(.87*t-.59*t*t)))
        seed.ribbon([stalk(j/9) for j in range(10)],[.076-.068*j/9 for j in range(10)],'fbdfba')
        # Loose fine awns curve back down around the denser centre of the head.
        for k in range(6):
            t=.143*k
            p=stalk(t)
            L=size*rng.uniform(.39,.67)*(1-.55*t)
            pts=[p+Vector((L*q,.073*sin(pi*q+k),L*q*(.42-.63*t-.75*q+.24*sin(2*k))))
                 for q in (0,.34,.75,1)]
            seed.ribbon(pts,[.026,.052,.034,.006],rng.choice(('d4c3ab','fff0d1','f4e5cc')))
        for j in range(17):
            t=j/19
            length=size*random.uniform(.16,.31)*(1-t*.59)
            v=stalk(t);d=v+Vector((length,random.uniform(-.11,.11),length*((.95 if j%2==0 else -.42)-t*.72)))
            seed.ribbon([v,v.lerp(d,.52)+Vector((0,0,.026)),d],[.022,.053,.009],random.choice(['ffe3bd','f1e3d1','d8b78f']))
    return blades,seed

def flecks():
    b=Batch('19 Ink tufts')
    for i in range(740):
        x=random.uniform(-22.5,20);y=random.uniform(-13.7,7)
        if abs(x-roadx(y))<2.3 or (x<-7 and x>-16 and y<-4 and y>-9):continue
        c=random.choice(['57688a','71829d','8895aa','9ba8b6','acb4be'])
        z=land(x,y)
        size=random.uniform(.12,.62)
        for j in range(4):
            a=x+random.uniform(-.23,.23)
            l=size*random.uniform(.44,1)
            b.ribbon([(a,y,z-.04),(a+.11,y,z+l*.5),(a+.18+l*.36,y,z+l*.61)],[l*.14,l*.1,.005],c)
    return b

def build(cfg):
    random.seed(cfg['seed'])
    return [*binding(),*valley(),*mountains(),*atmosphere(),*pine(),forest(),rockery(),*reeds(),flecks()]
