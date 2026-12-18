"""Night-clothes Li, authoring in cm, Y up, +X travel. Targets are world-space."""
from math import sin,cos,pi,sqrt
import numpy as np
from model import xyz
V=np.array
S=1.36
Y=V([0.,1.,0.])
X=V([1.,0.,0.])
def rot(a):
    c,s=cos(a),sin(a)
    return V([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a):
    c,s=cos(a),sin(a)
    return V([[c,-s,0],[s,c,0],[0,0,1]])
def unit(a): return a/np.linalg.norm(a)
def clamp(x):return max(0,min(x,1))
def ease(x):
    x=clamp(x)
    return x*x*(3-2*x)
def mix(a,b,k):return a+(b-a)*k
def ramp(t,a,b):return ease((t-a)/(b-a))
def bell(t,c,r):return 1-ease(abs(t-c)/r)
def through(t,keys):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<b:return mix(x,y,ramp(t,a,b))
    return keys[-1][1]
def foot(t,keys):
    # A foot stays in world space throughout stance, including the turn at the bed.
    p=V(keys[0])
    for a,b,x,z,yaw,h in keys[1:]:
        if t<=a:break
        u=ramp(t,a,b)
        p=mix(p,V([x,0,z,yaw]),u)
        p[1]+=h*sin(pi*u)
    return p

# Two feet pass in front of the bed, behind the shoes. The left hand opens the lattice.
steps=[
 [(-16.32,0,5.32,-pi/2),(3.32,3.87,-15.26,5.0,-.48,.37),(4.33,4.82,-12.81,4.91,0,.43),(5.3,5.76,-10.13,4.88,0,.41),(6.29,6.83,-8.47,5.24,0,.4),(10.86,11.34,-7.08,5.52,0,.54)],
 [(-17.48,0,5.32,-pi/2),(3.84,4.34,-14.15,6.02,-.1,.46),(4.8,5.31,-11.52,5.98,0,.45),(5.8,6.31,-9.32,6.15,0,.38),(6.85,7.28,-8.04,6.41,0,.34),(10.36,10.86,-8.77,6.41,0,.22)]]
# Flight durations, measured on the miniature. A 7 cm figure represents 1.73 m.
jumps=[(11.8,12.5,-6.32,-.49,3.914,4.2),(13.5,14.2,.45,7.64,4.2,4.8)]
gravity=981*7/173
sole={i:xyz(i) for i in (41,42,43,44)}
def sample(t):
    R=lambda a,b:ramp(t,a,b)
    B=lambda a,b:bell(t,a,b)
    awake=R(1.42,2.06)
    sit=R(.88,1.92)
    pivot=R(1.53,2.54)
    up=R(2.68,3.42)
    bend=R(14.46,16.21)
    stride=R(3.32,3.86)*(1-R(6.8,7.33))
    yaw=-pi/2*pivot*(1-R(3.22,4.38))
    x=through(t,[(0,-16.9),(3.26,-16.9),(3.9,-15.62)])
    if 3.9<=t<6.3:x=-15.62+2.6*(t-3.9)
    if t>=6.3:x=-9.38+2.6*(min(t-6.3,.9)-(min(t-6.3,.9)**2)/1.8)
    if t>7.2:x+=through(t,[(7.2,0),(9.8,0),(10.78,-.36),(11.2,.03)])
    z=through(t,[(0,4.18),(2.73,4.18),(3.37,5.82),(4.37,5.47),(5.95,5.47),(7.2,5.83),(11.3,5.83),(11.8,6.1)])
    z=mix(2.34,z,pivot)
    floor=3.914
    air=0
    # Continuous horizontal takeoff and landing velocities. The stone takes a
    # braking step, then a second push. Vertical motion is ballistic in flight.
    if t>=11.2:x=-8.18+1.86*((t-11.2)/.6)**2.65
    for j,(a,b,left,right,lo,hi) in enumerate(jumps):
        if t<a:break
        u=clamp((t-a)/(b-a))
        air=sin(pi*u)
        floor=mix(lo,hi,u)+.5*gravity*(b-a)**2*u*(1-u)
        x=mix(left,right,u)
        if t>b:
            dt=t-b
            speed=(right-left)/(b-a)
            brake=.106 if not j else .21
            x+=speed*brake*(1-(1-min(1,dt/brake))**2)*.5
            if not j:
                x+=(.45-x)*clamp((t-13.4)/.1)**2
    # Separate the loading and recovery beats from the two flights.
    load=.55*B(11.48,.32)+.61*B(12.71,.21)+.49*B(13.27,.23)+.68*B(14.44,.24)
    if t>14.2:x-=.44*R(14.5,15.32)
    crawl=clamp((t-16.25)/7.95)*10
    # Ease the start and end but keep the middle at a steady cadence.
    if crawl<1:crawl=crawl*crawl*(2-crawl)
    elif crawl>9:crawl=10-(10-crawl)**2*(crawl-8)
    x+=crawl*1.045
    phase=pi*crawl
    angle=.48*(1-awake)-.115*B(2.16,.28)+.57*B(2.88,.46)+.075*up+.13*stride+.19*B(6.26,.69)+.17*B(8.1,.67)
    angle+=.35*load+.28*air+.21*R(10.74,11.66)*(1-R(11.8,12.48))
    angle+=.57*R(14.42,14.68)*(1-R(14.68,16.04))+1.28*bend
    angle+=.022*sin(3*t)+.033*sin(phase)*bend
    angle=mix(-1.52,angle,sit)
    hip=2.045-.065*stride*sin((t-3.31)*pi*2.03)**2-.18*B(10.7,.48)-load-.32*air*air
    hip-=.77*bend+.47*R(14.44,14.75)*(1-R(14.75,16.21))
    hip+=.035*sin(2*phase)*bend
    hip=mix(1.93+.03*awake,hip,up)
    hip=mix(2.17,hip,R(1.37,2.44))
    # Keep the planted leg within reach when the pelvis travels past the stance foot.
    feet=[foot(t,k) for k in steps]
    if t>=11.34:
        for i,f in enumerate(feet):
            for j,(a,b,left,right,lo,hi) in enumerate(jumps):
                lead=i==1-j
                start=a-(.46 if j==0 else .18) if lead else a
                if t<start:continue
                u=clamp((t-start)/(b-start))
                target=right+(.28 if lead else -.32)
                f[0]=mix(f[0],target,ease(u))
                f[1]=(1.31 if lead else .95)*sin(pi*u)
                f[2]=mix(f[2],6.1+(i-.5)*1.06,ease(u))
                if a<t<b:
                    # Swing forward relative to the pelvis; no trailing stretched leg.
                    v=(t-a)/(b-a)
                    f[0]+=sin(pi*v)*((.98 if lead else -.76)+.56*sin(2*pi*v))
            if t>=14.2:
                u=R(14.26+i*.44,14.65+i*.44)
                f[0]=mix(f[0],8.42+(.49 if not i else -.56),u)
                f[1]=.28*sin(pi*u)
                if t>=15.13:
                    v=R(15.13+.53*i,15.61+.53*i)
                    f[0]=mix(f[0],8.2785-1.32+(i-.5)*.56,v)
                    f[1]=.22*sin(pi*v)
    def tread(off):
        k=min(9,int(crawl))
        if k%2!=off:k-=1
        if k<0:return -crawl*1.045,0
        start=0 if k<2 else k-.5
        stop=10 if k>=8 else k+1.5
        u=ramp(crawl-k,.04,.93)
        return (mix(start,stop,u)-crawl)*1.045,.44*sin(pi*u)
    if t>=16.25:
        for i,f in enumerate(feet):
            dx,lift=tread(i)
            f[0]=x-1.32+dx+(i-.5)*.56*(1-ramp(crawl-i,.04,.93))
            f[1]=lift
    swivel=rot(yaw)
    origin=V([x,floor,z])
    for i,f in enumerate(feet):
        length2=((f[0]-x)**2+(f[2]-z)**2)/S**2
        if t>3.25:hip=min(hip,.104+f[1]/S+sqrt(max(0,2.14**2-length2)))
    result={45:(origin,swivel),32:(V([0,hip,0]),rz(-angle))}
    look=.55*(1-awake)-.24*B(2.02,.43)+.25*B(10.87,.75)+.17*air
    turn=.79*B(2.46,.86)+.56*B(7.65,.57)-.43*B(8.57,.48)
    look=mix(-.97+.17*B(.83,.43),look,sit)
    result[31]=(V([.154,1.868,0]),rot(turn)@rz(.82*angle-look+.025*sin(t*3)))
    door=.7854+1.04*R(5.76,6.88)
    result[46]=(V([-8.29,0,.28]),rot(door))
    for i,side in enumerate((-1,1)):
        for arm in (False,True):
            node=(33 if arm else 37)+2*i
            tip=(41 if arm else 43)+i
            length=1.035 if arm else 1.08
            if not arm:
                f=feet[i]
                start=V([0,hip,side*.298])
                drop=R(1.87+.09*i,2.56+.09*i)
                tilt=1.31*(1-drop)-.55*R(15.13+i*.53,15.61+i*.53)-.32*air+.19*f[1]*(1-air)
                orient=rot(f[3]-yaw)@rz(tilt)
                end=swivel.T@(V([f[0],floor+f[1],f[2]])-origin)/S
                end=mix(V([2.055-.28*B(1.86,.48),1.76+.42*B(1.93,.45),side*.41]),end,drop)
                orient=rz(tilt) if drop<1 else orient
                end[1]-=np.einsum("ij,j->i",sole[tip],orient[1]).min()
            else:
                start=V([1.26*sin(angle),hip+1.26*cos(angle),side*.605])
                swing=-(feet[i][0]-x)/S
                wrist=V([.36+.85*swing,-1.78+.28*abs(swing),side*.23])
                wrist=mix(V([.6,-.93,side*.22]),wrist,R(2.27,3.43))
                wrist+=V([.46,-.15,side*.08])*B(2.1,.39)
                wrist+=V([-.89,.51,side*.13])*(B(11.46,.42)+B(13.22,.3))
                wrist=mix(wrist,V([-.9*side*(1 if t<13 else -1),-.61,side*.49]),air)
                wrist=mix(V([1.69,-.37,side*.34]),wrist,sit)
                end=start+wrist
                tilt=-1.27*sit+.71*air
                if i==0:
                    reach=R(5.31,5.76)*(1-R(6.29,6.8))
                    handle=V([-8.29,7.22,.28])+rot(door)@V([-2.71,0,2.71])
                    end=mix(end,(handle-origin)/S-V([.46+.093*R(5.76,6.31),0,0]),reach)
                    tilt=mix(tilt,0,reach)
                plant=R(14.35+.22*i,15.55+.27*i)
                dx,lift=tread(1-i)
                contact=V([(8.2785-x+1.045*crawl+dx)/S+1.68, .104+lift/S,side*.65])
                end=mix(end,contact,plant)
                # Carry the wrist clear of the robe during the backswing.
                end[2]=side*mix(1.065,.85,plant)+side*.08*air
                if i==0:end[2]=mix(end[2],(handle-origin)[2]/S,reach)
                end[0]+=.67*B(15.1,.54)*(1-R(15.24,15.52))
                if i==0:
                    end[1]+=.89*R(3.47,3.96)*(1-R(4.89,5.36))
                tilt*=1-plant
                orient=rz(tilt)
                end[1]=max(end[1],.49*(1-plant)-np.einsum("ij,j->i",sole[tip],orient[1]).min())
            d=end-start
            if np.linalg.norm(d)>2*length-.001:
                d=unit(d)*(2*length-.001)
                end=start+d
            # Project the bend pole into the plane normal to the bone axis.
            axis=unit(d)
            pole=V([-.85+.59*bend,-.32,side*(.88+.44*bend)]) if arm else V([1.,-.24,side*(.22+.94*bend)])
            if t<2.6:
                # Raise the knee above the mattress while the legs swing out.
                pole=mix(V([0.,1. if not arm else .1,side*(.16 if not arm else .9)]),pole,R(1.88,2.36))
            pole=unit(pole-axis*np.dot(axis,pole))
            joint=start+d*.5+pole*sqrt(max(0,length**2-.25*np.dot(d,d)))
            for k,(p,q) in enumerate(((start,joint),(joint,end))):
                axis=unit(q-p)
                cross=unit(np.cross(axis,V([0.,0.,1.])))
                result[node+k]=(p,np.column_stack([axis,-cross,np.cross(axis,-cross)]))
            result[tip]=(end,orient)
    return result
