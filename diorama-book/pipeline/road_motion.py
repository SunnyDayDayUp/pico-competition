"""The approach and the alarm share one road, one stop and a continuous cast."""
from math import pi, sin, cos, atan2
from bisect import bisect_left
from reunion import roadx,land
from long_stage import ramp,pose,clamp
from continuity import HORSE,ATTENDANT,HORSE_SIZE,ATTENDANT_SIZE

# Sample arc length once so turns do not make either traveller speed up.
ys=[5.12-i*.01 for i in range(2014)]
distance=[0.]
for y0,y1 in zip(ys,ys[1:]):
    distance.append(distance[-1]+((y1-y0)**2+(roadx(y1)-roadx(y0))**2)**.5)
STOP=distance[1077]
GAP=4.93

def on_road(d):
    i=max(1,min(len(ys)-1,bisect_left(distance,d)))
    u=(d-distance[i-1])/(distance[i]-distance[i-1])
    y=ys[i-1]-.01*u
    return roadx(y),y,atan2(-1,-.06-1.342*cos(.44*y+.5))

def approach(t):
    # Ease into the final halt, with a constant speed through the central bend.
    return (min(t,18)+2*(1-(1-clamp((t-18)/4))**2))/20

def travel(page,t,foot=False):
    if page==1:
        u=approach(t)
        return 2.17+(STOP-2.17)*u+(GAP-2.75)*u*u*foot,1-ramp(t,19,22)
    if foot:
        return 12.75*ramp(t,3.4,12.9)+1.1*ramp(t,12.9,14.5),ramp(t,3.1,4)*(1-ramp(t,13.6,14.7))
    return 2.2*ramp(t,2.55,5.05)+10.8*ramp(t,4.3,11.3)+2.7*ramp(t,10,14),ramp(t,2.48,3.1)*(1-ramp(t,13.4,14.48))

def stride(page,t,foot=False):
    d,f=travel(page,t,foot)
    return d*(3.93 if foot else 2.09),f

def placement(page,t,foot=False):
    d,_=travel(page,t,foot)
    size=ATTENDANT_SIZE if foot else HORSE_SIZE
    if page==1:
        u=approach(t)
        x,y,yaw=on_road(d+2.75*foot)
        scale=size*(.4+.6*(u*.52+u*u*.48))
        turn=0
    else:
        x,y,yaw=on_road(STOP+GAP*foot)
        scale=size
        if foot:
            u=ramp(t,3.42,12.96)
            # Walk around the near side of the horse. Finish by its shoulder.
            x+=(ATTENDANT[0]-x)*u
            y+=(ATTENDANT[1]-y)*u-1.60*sin(pi*u)
            yaw+=(-pi+.24-yaw)*ramp(t,2,3.94)-.59*ramp(t,5,11)- (pi-.35)*ramp(t,11.4,14.6)
            yaw+=.7*ramp(t,.2,.96)*(1-ramp(t,1.62,2.52))
        else:
            u=ramp(t,3.72,11.47)
            x+=(HORSE[0]-x)*u
            y+=(HORSE[1]-y)*u+.295*sin(pi*u)
            yaw+=.52*ramp(t,.12,.85)*(1-ramp(t,1.87,2.73))
            yaw+=(-pi-.146-yaw)*ramp(t,2.55,4.88)- (pi-.146)*ramp(t,10.37,14.3)
        turn=ramp(t,3.75,5.3)
    f=.27 if foot else 1.36
    dz=land(x+scale*f*cos(yaw),y+scale*f*sin(yaw))-land(x-scale*f*cos(yaw),y-scale*f*sin(yaw))
    pitch=-atan2(dz,2*f*scale)*(.22 if foot else .86)
    alarm=ramp(t,.1,.82)*(1-ramp(t,1.31,2.37)) if page==2 else 0
    if not foot:pitch-=.135*alarm
    else:pitch-=.16*alarm
    if page==2:pitch*=1-ramp(t,12.9,14.75)
    phase,amount=stride(page,t,foot)
    z=land(x,y)+.081*(1-turn)+.035*amount*abs(sin(phase))
    if not foot:z+=.168*alarm
    return (x,y,z),(0,pitch,yaw),scale

def arrive(s,horse,scribe):
    for t in s.ticks(1):
        pose(horse,t,*placement(s.n,t))
        pose(scribe,t,*placement(s.n,t,True))
    if s.n==1:
        s.cues=[[2,'远处'],[10,'过弯'],[17.5,'近前'],[22,'路中停步']]
        s.preview=17.5
    else:
        s.cues=[[1.26,'路中受惊'],[4.55,'转向'],[8.2,'让至左侧'],[15,'松下停稳']]
        s.preview=1.26
