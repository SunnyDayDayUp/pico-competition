"""Chang'an in spring: connected courtyards unfolding around the footbridge."""
from long_stage import *
from layers07 import wash,tuft
from grove07 import shelf

def blossom(b,x,y,z,h,span,seed):
    r=random.Random(seed)
    def spray(anchor,w):
        for j in range(32):
            theta=2.4*j
            p=anchor+V((cos(theta)*w,sin(theta)*w*.55,r.uniform(-.27,.42)*w))*sqrt(j/32)
            scale=r.uniform(.14,.34)*min(w,1.44)
            c=r.choice(['fac091','ffa765','ffe6ae','db773c','ffda94','ffcc81'])
            if j%3==1:
                line(b,[anchor,p],[.05,.016],'783e35',4)
            for k in range(5):
                a=k*tau/5+theta
                u=V((cos(a),.35*sin(a),sin(a)))*scale
                v=V((-sin(a),.21,cos(a)))*scale*.44
                b.face([p,p+u*.69+v,p+u,p+u*.56-v],[tone(c,.58),c,tone(c,1.19),c])
    def branch(a,length,angle,w,n):
        m=a+V((sin(angle+.14)*length*.47,r.uniform(-.34,.32),cos(angle)*length*.57))
        end=a+V((sin(angle)*length,r.uniform(-.69,.72),cos(angle)*length))
        line(b,[a,m,end],[w,w*.73,w*.51],'54373a',7)
        b.ribbon([a+V((0,-w,0)),m+V((0,-.74*w,0)),end+V((0,-.53*w,0))],
                 [w*.21,w*.23,w*.09],'ce7b3e')
        if n==0:spray(end,span*r.uniform(.72,1.42))
        else:
            for sign in (-1,1):
                branch(end,length*r.uniform(.61,.94),angle*.63+sign*r.uniform(.49,1.09),w*.63,n-1)
    branch(V((x,y,z)),h*.39,r.uniform(-.19,.12),h*.046,3)

def tiled_wall(b,path):
    for i,((x,y,z),(xx,yy,zz)) in enumerate(zip(path,path[1:])):
        for sign in [-1,1]:
            y1=y+sign*.19;y2=yy+sign*.19
            b.face([(x,y1,3.48),(xx,y2,3.48),(xx,y2,zz),(x,y1,z)],'c89666')
            b.strip([(x,y+sign*.49,z-.11),(xx,yy+sign*.49,zz-.11)],
                    [(x,y,z+.26),(xx,yy,zz+.26)],'615158')
            line(b,[(x,y+sign*.49,z-.12),(xx,yy+sign*.49,zz-.12)],.06,'aa6940',5)
        for u in np.arange(0,1,.31/max(.32,abs(xx-x))):
            v=x+u*(xx-x);t=y+(yy-y)*u;h=z+u*(zz-z)
            line(b,[(v,t-.5,h-.1),(v,t,h+.29),(v,t+.5,h-.1)],.053,'81665c',5)
        if i%2==0:block(b,x,y,(z+3.48)/2,.35,.49,z-3.46,'7d4730')

def skyline(b,r):
    # Dense but low contrast lifting into the distance, in three planes.
    wash(b,-23,23,14.62,lambda x:15.86+1.13*cos(.34*x)+.38*cos(.81*x)-7.72*(x/23)**8,3.26,'d9a272','ffddb2',61,.4)
    for k in range(2):
        for j in range(10):
            x=-20.4+j*4.43+r.uniform(-.69,.77)
            z=(13.87-2.57*k)+r.uniform(-.94,.99)-4.38*(x/22)**4
            y=13.82-1.57*k+.22*cos(5*j)
            w=r.uniform(1.96,3.59)
            roof=['a67561','926356'][k]
            for i in range(2 if j%3==1 else 1):
                v=z+i*1.79;w*=1-i*.32
                block(b,x,y,v-1.42,w*1.53,.64,2.98,'ebb075')
                for m in range(-3,4):
                    block(b,x+w*m*.185,y-.34,v-.62,w*.058,.06,.88,'bc845b')
                for side in (-1,1):
                    edge=[(x+u*w,y+.018,v+1.03+.41*abs(u)**5) for u in (-.69,.69)]
                    lower=[(x+u*w,y+.72*side,v+.71*abs(u)**5) for u in (-1,-.82,-.57,0,.57,.82,1)]
                    b.strip(lower,[V(edge[0]).lerp(V(edge[1]),u) for u in (0,.09,.215,.5,.785,.91,1)],roof)
                    line(b,lower,.064,'eabe82',4)
                line(b,edge,.09,roof,5)

def town(s):
    rng=random.Random(407)
    b=Batch('93 长安 · 暮色重檐')
    skyline(b,rng)
    s.add(b)
    b=Batch('94 春坞 · 杏花')
    # Layer the roofs with trees, leaving a clear passage along the player's arc.
    for j,(x,y,h,w) in enumerate([(-20,7.1,12.4,1.63),(-17.56,8.1,9.91,1.36),
        (19.41,6.53,12.9,1.76),(21.1,6.74,9.7,1.24),(-3.33,-2.48,5.11,.97),
        (4.03,-2.63,4.69,1.13),(-1.02,-7.44,6.7,1.27),
        (-22.78,-9.67,5.14,.73),(22.12,-9.7,5.57,.72)]):
        blossom(b,x,y,3.53,h,w*1.13,51+j)
    branches=s.add(b)
    s.flex(branches,'Breeze',lambda x,y,z:(.047*np.sin(x/2)*np.maximum(z-5,0)/7,0*x,.043*np.cos(x*.8+z)),lambda t:.6*sin(t*.99),True,step=6)
    b=Batch('95 巷陌 · 园墙与石岸')
    tiled_wall(b,[(-22.73,-.75,6.42),(-19.5,.5,6.7),(-16.73,1,6.18)])
    tiled_wall(b,[(16.43,1.1,6.61),(20.59,.32,6.45),(22.85,-1,6.2)])
    tiled_wall(b,[(-9.14,-3.66,5.17),(-7.5,-2.41,5.77),(-3.44,-1.18,5.47)])
    tiled_wall(b,[(3.95,-1.32,5.37),(7.22,-2.38,5.68),(9.14,-3.48,5.18)])
    # A shaded stair on the return slope, set flush with the existing paper path.
    for i in range(12):
        u=.77+.221*(i/12)
        x=-13.42*cos(pi*u);y=-10+15.43*sin(pi*u);z=3.72+3.34*sin(pi*u)
        dx=1.54*cos(u*pi);dy=-1.54*sin(u*pi)
        line(b,[(x-dx,y-dy,z+.004),(x+dx,y+dy,z+.004)],.016,'cc9458',5)
        line(b,[(x-dx,y-dy-.074,z+.001),(x+dx,y+dy-.074,z+.001)],.014,'ffefaf',4)
    for side in (-1,1):
        for j in range(11):
            x=side*(2.87+.29*cos(j*.62)+.84*rng.random())
            y=-3.72+j*.89
            shelf(b,x,y,3.5,.86,.81,rng.uniform(.22,.68),'947054',rng)
        for i in range(31):
            x=side*rng.uniform(4.23,8.96);y=rng.uniform(-5.33,-1.62)
            h=rng.uniform(.7,1.99)+max(y,0)*.42
            shelf(b,x,y,3.5,1.65,1.18,h,rng.choice(['996342','ab7447','ab7d5f']),rng)
            for j in range(3):tuft(b,(x-.63+j*.48,y,3.38+h),rng.uniform(.48,1.24),rng.choice(['e79a42','b95024','edbf66','bf702c']),rng)
    # Ground cover gathers under boughs instead of being scattered over the path.
    for cx,cy,w in [(-4,-10,4),(4,-9,4),(-21,-12,1),(21,-12,1),(-8,-6.17,1.23),(7,-6,1.03)]:
        for j in range(14):
            x=cx+rng.uniform(-w,w);y=cy+rng.uniform(-1.81,1.68)
            h=rng.uniform(.34,1.21)
            shelf(b,x,y,3.5,1,.74,h,'935f45',rng)
            for k in range(5):
                tuft(b,(x+.64*cos(k*1.25),y+.43*sin(k*1.25),3.44+h),rng.uniform(.33,.8),rng.choice(['e59739','af501e','ffc973']),rng)
    for j in range(196):
        x=rng.uniform(-21,21);y=rng.uniform(-13.58,-6.38)
        if abs(x)>12 and abs(x)<17:continue
        b.face([(x-.12,y,3.555),(x,y+.07,3.574),(x+.15,y,3.57),(x+.015,y-.07,3.54)],rng.choice(['b4572a','ffcf88','cf7a35']))
    s.add(b)
    # Finer eaves, receding door frames and warm lit paper in the two houses.
    for i,name in enumerate(('离家','放榜','初任','归家')):
        g=bpy.data.objects[name]
        w,h=[(7.8,4.8),(9.6,6.27),(8.6,6.41),(8.45,5.43)][i]
        b=Batch(str(96+i)+' '+name+' · 檐瓦')
        for sign in (-1,1):
            for j in range(10):
                u=sign*(j+.4)/10
                x=u*(w*.51+.93)
                v=h+.15+abs(u)**6*1.33
                line(b,[(x,-3.56,v),(x,-3.76,v-.04)],[.125,.119],'76514a' if i!=2 else '665859',7)
                line(b,[(x,-3.75,v-.04),(x,-3.78,v-.04)],.052,'dfa75c',7)
            if i==3:
                x=sign*(w/2-1.13)
                block(b,x,.55,2.42,1.36,.13,4.7,'ffc877')
                for k in range(6):block(b,x-.65+k*.26,.46,2.42,.055,.06,4.7,'713722')
                for k in range(6):block(b,x,.46,.12+k*.92,1.36,.06,.07,'773519')
            if i<3:
                line(b,[(sign*(w/2-.55),-1.56,1.12),(sign*(w/2-.55),-1.56,1.22)],.275,'d88b46',8)
        s.add(b,g)
    for light in s.lights:light.data.energy*=6.8
    s.glow((14.43,-6.79,6.59),None,.007)
    s.glow((-10.11,4.42,10.48),None,.005)
    # A few petals fall off-centre as Li walks across the bridge.
    for j in range(5):
        b=Batch('100 花落')
        for k in range(5):
            a=k*tau/5
            u=V((cos(a),.43,sin(a)))*.128
            v=V((-sin(a),0,cos(a)))*.07
            b.face([(0,0,0),u*.64+v,u,u*.64-v],'f8a858')
        petal=s.add(b)
        for t in s.ticks(3):
            u=((t+1.1*j)/7.7)%1
            pose(petal,t,(-5.39+2.44*j+1.32*sin(7*u+j),-6.7+.79*cos(5*u+j),10.6-7*u),
                 (u*6,j+u*8,2*u),ramp(u,0,.14)*(1-ramp(u,.94,1)))
