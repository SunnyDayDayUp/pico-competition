"""Staging for the two recollection spreads. All coordinates in centimetres."""
from long_stage import *
from memory_detail import chest

def handover(s,scholar):
    y=-3.32
    officer,face=scholar(s,(-7.34,y,8.18),0,1.37,'official','carry','773e54')
    li,chin=scholar(s,(8.8,y,3.55),pi,1.62,'poet','receive','596f84')
    box=Batch('60 旧书箱')
    chest(box,11.6,-4.2,4.46,2.44)
    s.add(box)

    # The edge nearest the official stays pinned to his palms while unrolling.
    scroll=s.group('Writ')
    sheet=Batch('62 委任状')
    length=1.29
    block(sheet,.5,0,0,1,1.74,.032,'ffe7ae')
    for j in range(6):
        block(sheet,.41+.062*(j%3),.56-j*.18,.021,.52,.04,.008,hide)
    for side in (-1,1):
        block(sheet,.5,.774*side,.021,.942,.026,.007,'ac7442')
    block(sheet,.79,-.57,.024,.17,.21,.012,'bc3928')
    block(sheet,.79,-.57,.032,.102,.132,.008,'ffdea0')
    block(sheet,.79,-.57,.039,.047,.061,.006,'a74326')
    paper=s.add(sheet,scroll)
    ends=[]
    for k in range(2):
        roller=Batch('63 卷轴')
        line(roller,[(0,-1.05,0),(0,1.05,0)],.084,hide)
        line(roller,[(0,-.87,0),(0,.87,0)],.106,'eebf70')
        for side in (-1,1):
            line(roller,[(0,.89*side,0),(0,1.02*side,0)],.097,brass,9)
        ends.append(s.add(roller,scroll))
    # Set each foot down on an actual tread. The trailing foot joins on the flat.
    path=[(-7.34,8.18),(-6.21,8.18),(-5.12,8.18)]
    path.extend((-4.04+.835*j,8.13-.567*j) for j in range(8))
    path.extend([(3.05,3.55),(3.05,3.55),(2.72,3.55),(2.72,3.55)])
    shoes=[]
    for side in (-1,1):
        shoe=Batch('64 官靴')
        line(shoe,[(0,0,.16),(0,0,1.55)],[.19,.28],'512c40')
        oval(shoe,(.083,0,.14),.302,.226,.14,ink)
        oval(shoe,(.082,0,.057),.303,.231,.059,'886252')
        shoes.append(s.add(shoe))
    withdraw=lambda t:ramp(t,27,28.6)
    s.flex(s.p[53],'Draw closer',lambda x,y,z:(-.26*np.clip((x-.8)/.67,0,1),0,0),withdraw)
    for t in s.ticks(2):
        phase=12*clamp((t-15.75)/9)+2*ramp(t,28.6,30.3)
        feet=[]
        for k,shoe in enumerate(shoes):
            j=int(phase)
            prev=max(0,j-(j+k)%2)
            nxt=min(prev+2 if prev else 2-k,len(path)-1)
            u=clamp(phase-(nxt-1))
            a,h=path[prev];b,z=path[nxt]
            x=a+(b-a)*ramp(u,0,.83)
            height=h+(z-h)*ramp(u,.61,1)+.36*sin(pi*u)
            pose(shoe,t,(x,y+(k-.5)*.77,height))
            feet.append((x,height))
        x,z=np.mean(feet,axis=0)
        pose(officer,t,(x,y,z))
        pose(face,t,rot=(0,.12+.174*bell(t,14,2)+.18*bell(t,26,1),0))
        pose(chin,t,rot=(0,.084+.379*ramp(t,25.7,29),0))
        open_=ramp(t,12,15.25)
        w=.23+(length-.23)*open_
        pose(paper,t,size=(w,1,1))
        pose(ends[1],t,(w,0,0))
        offer=ramp(t,24.7,26.5)
        take=withdraw(t)
        # Once both hands meet, anchor to Li even as the officer steps back.
        pose(scroll,t,(min(x+2.04,5.09)*(1-take)+5.51*take,y,
                       (z+3.94)*(1-take)+7.49*take),
             (0,-.96+1.115*offer,0))
    s.cues=[[4,'高堂'],[14,'展卷'],[21,'下阶'],[26.5,'递交'],[29,'领命']]
    s.preview=26.5

def limb(s,g,arm):
    """Two rigid links with an independent hand or foot, solved in the root frame."""
    length=1.035 if arm else 1.08
    name='75 衣袖' if arm else '76 裤脚'
    upper=Batch(name)
    line(upper,[(0,0,0),(length,0,0)],[.33,.276],'a6b8cd',9)
    oval(upper,(0,0,0),.34,.32,.32,'a6b8cd')
    lower=Batch(name)
    oval(lower,(0,0,0),.28,.28,.28,'a6b8cd')
    line(lower,[(0,0,0),(.68,0,0)],[.265,.154],'98acc1',9)
    line(lower,[(.59,0,0),(.69,0,0)],.136,'617694',9)
    line(lower,[(.65,0,0),(length,0,0)],[.128,.082],skin,8)
    tip=Batch('77 空手' if arm else '78 赤足')
    oval(tip,(.108,0,0),.217 if arm else .32,.139,.105,skin)
    if not arm:
        for k in range(5):
            oval(tip,(.381-.012*k,(k-2)*.046,-.031),.088-.007*k,.027,.044,skin,6)
    if arm:
        line(tip,[(.103,0,0),(.186,-.158,-.027),(.249,-.168,-.056)],[.059,.051,.028],skin,5)
        for i in range(4):
            line(tip,[(.22,(i-1.5)*.057,0),(.396,(i-1.5)*.077,-.056)],[.04,.026],skin,5)
    a,b,c=[s.add(obj,g) for obj in (upper,lower,tip)]
    for ob in (a,b):ob.rotation_mode='QUATERNION'
    def update(t,start,end,tilt):
        d=end-start
        if d.length>2*length-.001:d=d.normalized()*(2*length-.001)
        end=start+d
        pole=V((d.z,0,-d.x)).normalized()*(1 if arm else -1)
        joint=start+d*.5+pole*sqrt(length**2-.25*d.length_squared)
        # Keep the paper cuff clear of the bank even at full knee flexion.
        if not arm and t>15 and joint.z<.33:
            sidePole=d.normalized().cross(pole)
            if sidePole.y*start.y<0:sidePole.negate()
            for k in range(1,13):
                a0=k*pi/24
                joint=start+d*.5+(pole*cos(a0)+sidePole*sin(a0))*sqrt(length**2-.25*d.length_squared)
                if joint.z>=.33:break
        for ob,p,q in [(a,start,joint),(b,joint,end)]:
            pose(ob,t,p)
            rot=V((1,0,0)).rotation_difference(q-p)
            if rot.dot(ob.rotation_quaternion)<0:rot.negate()
            ob.rotation_quaternion=rot
            key(ob,'rotation_quaternion',t)
        pose(c,t,end,(0,tilt,0))
    return update

def crossing(s):
    shore=Batch('79 踏石与河岸')
    loft(shore,[(0,-6.1,3.46,2.1,1.8),(.04,-6.1,4.03,1.84,1.49),(0,-6.1,4.2,1.45,1.28)],'607795',n=8)
    loft(shore,[(14,-5.86,3.39,9.1,3.36),(14,-5.86,4.46,8.68,2.62),(14,-5.86,4.8,8.3,2.04)],'435777',n=14)
    s.add(shore)
    scale=1.36
    g=s.group('RiverLi',(-13,-6.1,3.905),scale)
    body=Batch('73 李徵 · 寝衣')
    loft(body,[(-.12,0,-.6,.64,.71),(0,0,0,.48,.5),(0,0,.33,.421,.48),
               (0,0,1.29,.55,.644),(.033,0,1.58,.24,.27)],'adbdcf',n=16,pleat=.12)
    loft(body,[(0,0,.08,.475,.547),(0,0,.24,.459,.528)],'425878')
    for side in (-1,1):
        line(body,[(.19,side*.24,1.55),(.46,side*.3,1.25),(.498,0,.942)],.061,'526686')
        fold(body,[(-.28,.345*side,.24),(-.45,.534*side,-.443),(-.75,.38*side,-1.21)],
             [.233,.451,.082],'8499b5')
    line(body,[(0,0,1.39),(.132,0,1.95)],[.214,.17],skin)
    spine=s.add(body,g)
    f=Batch('74 李徵 · 发带')
    head(f,f,identity='li',loose=True)
    face=s.add(f,spine);face.location=cm((.154,0,1.868))
    limbs={(arm,side):limb(s,g,arm) for arm in (False,True) for side in (-1,1)}
    for t in s.ticks(1):
        walk=ramp(t,4.5,11.5)
        start=ramp(t,4.5,6)*(1-ramp(t,10.5,11.5))
        first=clamp((t-11.5)/1.25)
        second=clamp((t-13.25)/1.25)
        air=4*(first*(1-first)+second*(1-second))
        crouch=sum(bell(t,c,.244) for c in (11.17,12.94,14.7))
        crawl=ramp(t,14.52,16.13)
        # Brake at the midpoint so his hands finish behind the tree, on solid ground.
        run=ramp(t,16,24.5)
        if t>20.25:
            coast=clamp((t-20.25)/2.625)
            run=.5+1.5*2.625/8.5*(coast-.5*coast**2)
        stride=(6.23*walk+12.39*run)/scale
        motion=start+ramp(t,16,16.93)*(1-ramp(t,22,22.875))
        x=-12.98+6.23*walk+6.75*first+7.21*second+12.39*run
        z=3.905+.295*first+.6*second+2.61*air
        pose(g,t,(x,-6.1,z))
        angle=.078+.235*start+.383*air+.51*crouch+1.285*crawl+.036*sin(t*2)
        hip=2.092-.72*crawl-.52*crouch-.348*air-.082*motion*abs(sin(pi*stride/1.37))
        pose(spine,t,(0,0,hip),(0,angle,0))
        pose(face,t,rot=(0,-.84*angle-.32*bell(t,3,.73)+.052*sin(4*t),.55*bell(t,2,.64)))
        for (arm,side),update in limbs.items():
            # Opposite hand and foot plant together. During support, travel of the
            # body cancels the local stride so the planted contact stays put.
            # Fixed alternating contact points, with a half-step at both ends.
            dist=(12.39 if crawl else 6.23)/scale
            progress=run if crawl else walk
            beats=8 if crawl else 5
            off=int(arm==(side>0))
            beat=min(beats-1,int(progress*beats))
            swing=beat if beat%2==off else beat-1
            before=0 if swing<2 else (swing-.5)/beats
            after=1 if swing+2>=beats else (swing+1.5)/beats
            phase=ramp(progress*beats-swing,.03,.97)
            step=-progress*dist if swing<0 else (before+(after-before)*phase-progress)*dist
            lift=0 if swing<0 else .39*sin(pi*phase)
            lead=side*(1-2*second)
            if arm:
                startpt=V((1.26*sin(angle),.5*side,hip+1.26*cos(angle)))
                free=V((.21+.72*step+air*(.37-.87*lead),.713*side,-1.825+.84*air+.36*crouch))
                hand=startpt+free
                plant=V((1.66+step,side*.62,.12+lift))
                end=hand.lerp(plant,crawl)
                if crawl>0:end.z=max(end.z,.12+.53*(1-crawl))
                tilt=(1.23-air*.68)*(1-crawl)
            else:
                startpt=V((0,side*.298,hip))
                end=V((step-.65*crawl+air*(.94*lead-.42),side*.409,
                       .122+lift+air*(.63+.23*lead)))
                tilt=.42*air+.106*lift
            update(t,startpt,end,tilt)
    s.cues=[[2,'客舍惊醒'],[9,'空手奔出'],[12.125,'跃向溪石'],[13.875,'跃上对岸'],[16,'伏地'],[20,'爬行入林']]
    s.preview=13.875
