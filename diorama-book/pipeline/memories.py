"""Paper stage machinery for the recollection spreads."""
from long_stage import *
from valley_stage import eyes
import memory_detail as detail
tea='905638';char='3a4255';rose='b36039';tile='40516a';jade='527662'
def room(b,x,y,z,w,h,wood=tea,wall='e2be87',roof=tile):
    detail.brackets(b,x,y,z,w,h,wood)
    # Cutaway hall with lattices and upturned, ribbed eaves.
    block(b,x,y+1.9,z+h*.5,w-.6,.29,h,wall)
    block(b,x,y,z,w+.34,4.8,.28,wood)
    for side in (-1,1):
        xx=x+side*(w*.5-.55)
        for dy in (-1.56,1.57):
            line(b,[(xx,y+dy,z),(xx,y+dy,z+h)],.235,wood,8)
            for a in (.24,h-.37,h-.08):
                block(b,xx,y+dy,z+a,.704,.683,.25,wood)
        for j in range(6):
            a=xx-side*(j*.35+.24)
            block(b,a,y+1.61,z+h*.575,.054,.13,h*.69,wood)
        for dy in (.21,.35,.69,.79,.91):block(b,xx-1.04*side,y+1.55,z+h*dy,2.08,.16,.068,wood)
    block(b,x,y-1.5,z+h-.18,w+.52,.46,.36,wood)
    for side in (-1,1):
        last=None
        for j in range(round(w*2)+1):
            u=2*j/round(w*2)-1
            row=[(x+u*(w*.51+.93*v),y+side*3.6*v,z+h+2.6*(1-v)**1.66+.15+abs(u)**6*(.42+.91*v)) for v in (0,.28,.6,.85,1)]
            if last:b.strip(last,row,roof)
            line(b,row,.065,tone(roof,1.62),5)
            if last:line(b,[last[-1],row[-1]],.08,brass)
            last=row
    line(b,[(x-w*.55,y,z+h+3.55),(x-w*.43,y,z+h+2.9),(x+w*.43,y,z+h+2.9),(x+w*.55,y,z+h+3.55)],.18,roof,7)

def tree(b,x,y,z,scale,bloom=False):
    def branch(p,a,length,r,depth):
        d=V((sin(a),random.uniform(-.25,.25),cos(a)))
        mid=p+d*length*.52+V((.14*length,0,0))
        end=p+d*length
        line(b,[p,mid,end],[r,r*.79,r*.55],'4d3840' if bloom else '25314a',6)
        if depth:
            for h in (-1,1):branch(end,a*.67+h*random.uniform(.37,.97),length*random.uniform(.52,.84),r*.6,depth-1)
        elif bloom:
            for j in range(4):
                center=end+V((random.uniform(-.45,.45),-.12*j,random.uniform(-.38,.38)))
                for k in range(5):
                    t=k*tau/5;u=V((cos(t),.18,sin(t)))*.27;v=V((-sin(t),0,cos(t)))*.134
                    b.face([center,center+u*.57+v,center+u*1.34,center+u*.63-v],random.choice(['ffc997','f29d71','ffe5b6']))
    branch(V((x,y,z)),.08,scale,.15*scale,4)

def base(s,hue='949eb4'):
    b=Batch('52 纸台')
    block(b,0,0,3.43,47,28,.19,hue)
    for j in range(4):
        block(b,0,-13.96+j*.046,3.15+j*.089,46.76,.17,.08,tone(hue,1-j*.07))
    s.add(b)

def scholar(s,where,angle,size,mode='li',gesture='rest',color=jade):
    g=s.group(mode,where,size);g.rotation_euler.z=angle
    b=Batch('53 衣褶与袖口')
    offic=mode=='official';young=mode in ('li','child','wife','friend')
    seated_pose=gesture in ('write','receive')
    h=1.01 if seated_pose else 2.23
    hem=.60 if mode=='li' else .82 if gesture=='carry' else .06
    loft(b,[(.15,0,hem,1.17 if seated_pose else .83,.876),(.03,0,hem+.23,.878,.776),(0,0,h,.469,.478),
            (0,0,h+.22,.46,.47),(.015,0,h+1.12,.54,.655),(.071,0,h+1.57,.288,.362)],color,n=20,pleat=.17)
    loft(b,[(0,0,h,.5,.501),(0,0,h+.131,.505,.506)],'314956' if not offic else hide)
    block(b,.503,0,h+.07,.066,.221,.144,brass)
    for side in (-1,1):
        line(b,[(.17,side*.288,h+1.57),(.426,side*.302,h+1.383),(.526,.064*side,h+.995)],.078,'223e50')
        if gesture!='carry' and mode!='li':oval(b,(.342,side*.267,.128),.39,.201,.12,ink)
        if gesture=='refuse' and side==-1:el=(.62,-.59,h+.726);tip=(1.16,-.55,h+1.49)
        elif gesture=='wave' and side==-1:el=(.26,-.91,h+1.82);tip=(.43,-1.15,h+2.407)
        elif gesture=='write':el=(.47,.69*side,h+.67);tip=(1.33,.33*side,h+(.74 if side<0 else .55))
        elif gesture=='receive':el=(.72,.683*side,h+.681);tip=(1.55,.32*side,h+1.295)
        elif gesture in ('give','carry'):el=(.62,.62*side,h+.741);tip=(1.49,.335*side,h+.631)
        elif gesture=='bag' and side==-1:el=(-.061,-.72,h+.541);tip=(.18,-.783,h-.118)
        else:el=(.075,side*.683,h+.47);tip=(.641,.164*side,h+.542)
        line(b,[(0,side*.45,h+1.196),el,tip],[.34,.343,.179],color,9)
        fold(b,[el,V(el).lerp(V(tip),.6),V(tip)+V((-.084,0,-.11 if gesture=='write' else -.49))],[.442,.539,.313],color,brass)
        cuff=V(tip).lerp(V(el),.183)
        line(b,[cuff,cuff.lerp(V(tip),.245)],[.241,.223],'dfcfa9',9)
        line(b,[V(tip)+V((-.052,.086*side,.067)),V(tip)+V((.143,.089*side,.096))],[.059,.038],skin,6)
        oval(b,tip,.144,.124,.152 if gesture!='refuse' else .24,skin)
    if gesture=='bag':
        block(b,.146,-.828,h-.71,1.16,.559,.881,hide)
        for dx in (-.36,.36):block(b,.146+dx,-.828,h-.71,.063,.59,.914,brass)
        line(b,[(-.206,-.824,h-.373),(-.132,-.824,h-.105),(.396,-.824,h-.105),(.485,-.824,h-.373)],.047,hide)
    line(b,[(.083,0,h+1.41),(.139,0,h+1.973)],[.218,.169],skin)
    s.add(b,g)
    f=Batch('54 面容与发带')
    who={'friend':'yuan','poet':'li','writer':'li'}.get(mode,mode)
    head(f,f,young=young,identity=who)
    ob=s.add(f,g);ob.location=cm((.173,0,h+1.863))
    return g,ob

def lantern_at(s,p,parent=None):
    b=Batch('55 纸灯')
    loft(b,[(0,0,-.68,.305,.304),(0,0,0,.547,.54),(0,0,.68,.321,.315)],'f6bd63',n=8)
    ob=s.add(b,parent,s.lit);ob.location=cm(p)
    s.glow(p,parent,.003)
    for t in s.ticks(6):pose(ob,t,rot=(.056*sin(1.6*t),.056*cos(1.6*t),0))
def bridge(s):
    base(s,'e3b477')
    b=Batch('56 长安街巷')
    for x,h,w in [(-18.66,4.28,7.32),(18.84,4.41,6.45)]:
        room(b,x,10.84,3.7,w,h,'946147','edc492','68677b')
    tree(b,0,-5,3.52,2.42,True)
    tree(b,-21,2.5,3.53,2.76,True)
    tree(b,21,2.5,3.53,2.76,True)
    s.add(b)
    def road(u):
        a=pi*u
        return V((-13.42*cos(a),-10+15.43*sin(a),3.72+3.34*sin(a)+1.08*exp(-((u-.50)/.09)**2)))
    way=Batch('57 过桥归家')
    last=None
    for i in range(-1,102):
        u=i*.01;p=road(u)
        d=V((cos(u*pi),-sin(u*pi),0))
        row=[p+d*v for v in (-1.85,1.85)]
        if last:
            way.strip(last,row,'ffdc98')
            for j in (0,1):
                lower=[]
                for q in (last[j],row[j]):
                    arch=sqrt(max(0,1-(q.x/5.29)**2))
                    lower.append((q.x,q.y,3.51+3.72*arch))
                way.strip([last[j],row[j]],lower,'c48d63')
                if abs(p.x)<5.91:line(way,lower,.106,'ffda98',6)
                line(way,[last[j],row[j]],.052,'fff3c7')
                if .419<u<.6:
                    a=V((0,0,1.14))
                    line(way,[last[j]+a,row[j]+a],.062,'8b4d35')
                    if i%3==0:line(way,[row[j],row[j]+a],[.084,.064],tea)
        last=row
    # Fallen petals, book stacks and low folded banks along the near page edge.
    rng=random.Random(17)
    for i in range(6):
        detail.bound(way,-19.16+.11*sin(i),-9.04,3.71+.351*i,2.76,1.79,[char,'855340',tea][i%3])
    bank=None
    for i in range(17):
        y=-3.82+.99*i
        extent=2.61+.36*sin(i*.47)
        x=.68*sin(i*.29)
        shore=[(x-extent,y,3.541),(x+extent,y,3.541)]
        if bank:way.strip(bank,shore,tone('829991',.99+.083*sin(i*3)))
        bank=shore
        line(way,[(x-.7,y,3.56),(x+.38,y,3.56)],[.032,.008],'f4e4bd',4)
    for i in range(21):
        x=-10.5+.99*i
        line(way,[(x,-5.7,3.56),(x,-5.7,4.4)],[.073,.05],tea)
    for h in [3.88,4.21]:line(way,[(-10.5,-5.7,h),(9.3,-5.7,h)],.051,tea)
    for j in range(11):
        x=-9.3+j*1.91
        crag(way,x,-5+sin(x)*1.44,3.46,1.55,1.12,rng.uniform(.67,1.84),'a67557')
    for j in range(96):
        x=rng.uniform(-18,18); y=rng.uniform(-13,-5)
        way.face([(x-.22,y,3.54),(x,y-.15,3.57),(x+.24,y,3.61),(x,y+.13,3.566)],rng.choice(['ffdcac','c67350','f0935f']))
    s.add(way)
    for i,(u,name,w) in enumerate([(0,'离家',7.8),(.287,'放榜',9.6),(.71,'初任',8.6),(1,'归家',8.45)]):
        p=road(u)
        # Houses flank the path, with space for the carrier and his case.
        house_x,y=[(-19.74,-5.14),(-9.25,10.28),(9.57,10.28),(19.78,-5.12)][i]
        b=Batch('58 '+name)
        h=[4.8,6.27,6.41,5.43][i]
        room(b,0,0,0,w,h,[tea,'8b3427','8b3427','834327'][i],
             ['d9b889','f3c276','d19d67','eabb8b'][i],['6b6255','544f58','37495c','535566'][i])
        block(b,0,0,-(p.z-3.46)*.5,w+.14,4.73,p.z-3.46,'bb8255')
        if i==1:
            block(b,.22,-4.27,-.23,9.6,4.75,.32,'c38e61')
            block(b,0,.53,3.13,7.1,.181,3.76,'ac4727')
            for j in range(12):
                x=-3.066+.555*j
                block(b,x,.37,3.21,.425,.046,3.16,'f8d490')
                for k in range(9):block(b,x,.33,4.56-k*.339,.1+.087*sin(k+j),.029,.106,'7a4e30')
        g=s.group(name,(house_x,y,p.z))
        s.add(b,g)
        detail.courtyard(s,g,i,w,h)
        if i:
            at=[0,6,19,25][i]
            for t in s.ticks(3,at+3,at):
                f=ramp(t,at,at+2.39)
                pose(g,t,size=(1,1,.055+.945*f))
    for i in range(4):
        a=road(.287)
        pos=(-13.38+i*1.43,5.64+.12*sin(i*4),a.z-.068)
        crowd,_=scholar(s,pos,1.64,.73,'extra','rest',['735649','ae7e55','9d6052','936f61'][i])
        for t in (0,8.48,9.55):pose(crowd,t,size=.73*ramp(t,8.48,9.55))
    friend,fh=scholar(s,(-7.09,6.82,road(.287).z-.068),-1.45,.88,'friend','wave',indigo)
    wife,_=scholar(s,(17.59,-10.85,3.59),-2.35,1.17,'wife','rest','c16b43')
    child,_=scholar(s,(9.52,-10.35,3.59),.022,.81,'child','receive','c87439')
    hero,face=scholar(s,(0,0,0),0,1.39,'li','give',jade)
    # The child reaches up while the father brings the brim down between them.
    child_sleeves=next(o for o in child.children if o.name.startswith('53 '))
    s.flex(child_sleeves,'Reach',lambda x,y,z:(.089*np.clip((x-.87)/.63,0,1),0,.273*np.clip((x-.87)/.63,0,1)),lambda t:ramp(t,37.63,40.62))
    for group,at in ((friend,8.5),(wife,26),(child,29)):
        initial=group.scale.x
        for t in (0,at,at+1.5):pose(group,t,size=initial*ramp(t,at,at+1.5))
    cap=Batch('59 官帽')
    loft(cap,[(0,0,0,.48,.39),(-.06,0,.371,.439,.357),(-.155,0,.622,.332,.291)],ink)
    loft(cap,[(0,0,.079,.523,.423),(0,0,.151,.526,.426)],brass,n=16)
    for sign in (-1,1):
        fold(cap,[(-.18,sign*.27,.214),(-.53,sign*.39,.108),(-.95,sign*.48,.052)],
             [.044,.11,.023],ink,brass)
    hat=s.add(cap,hero)
    case=Batch('60 旧书箱')
    detail.chest(case,1.38,0,2.309,1.061)
    bag=s.add(case,hero)
    for t in s.ticks(2):
        u=.283*ramp(t,1,10)+.424*ramp(t,17,24)+.293*ramp(t,27,36)
        p=road(u)
        turn=atan2(15.43*cos(pi*u),13.42*sin(pi*u))+.55*bell(t,15,1.12)-1.57*ramp(t,35,37)
        sit=ramp(t,38.4,41)
        walking=sum(ramp(t,a,a+.53)*(1-ramp(t,b-.53,b)) for a,b in [(1,10),(17,24),(27,36)])
        p.z+=.027+.063*walking*abs(sin(31*u*pi))
        pose(hero,t,p,(.022*walking*sin(31*u*pi),.188*sit,turn),(1.29,1.29,1.29-.408*sit))
        pose(face,t,rot=(0,.362*sit,.43*bell(t,15,1.22)))
        offer=ramp(t,35.5,38)
        pose(hat,t,(.17+1.32*offer-.115*sit,0,4.37-1.44*offer-.064*sit),
             (0,.16*offer-.33*sit,0),ramp(t,21.9,23))
        pose(bag,t,size=1-ramp(t,20,21.4))
    lantern_at(s,(1.38,-2.15,4.71),bpy.data.objects['归家'])
    s.cues=[[3,'提箱离家'],[14.9,'同榜中第'],[24.8,'初任江南尉'],[41.4,'归家递帽']];s.preview=41.5

def court(s):
    base(s)
    b=Batch('61 官署高堂')
    detail.chamber(s,s.n==5)
    if s.n==6:
        for m in reunion.mountains()[0:3]:s.add(m)
        room(b,-13,2.8,8.2,18,9.34,char,'8b9aaf')
        block(b,-13.37,1,5.86,17.76,12,4.62,'657996')
        for j in range(8):
            h=4.57-.567*j
            block(b,-4+j*.835,-2,3.5+h*.5,.835,9,h,'738299')
            block(b,-4+j*.835,-2,3.5+h,.963,9.12,.106,'c2c5c7')
        tree(b,19,4,3.51,4.14)
        tree(b,-21,6,8.1,3.46)
        # A white route across the grey plains, with a folded stone rail.
        for j in range(4):
            x=-5.52-j*4.5
            block(b,x,-5.43,9.32,.37,.42,2.29,'778ca2')
            oval(b,(x,-5.43,10.5),.31,.28,.27,'b2b9c6')
        block(b,-12.31,-5.43,9.97,13.65,.316,.243,'a8b7c5')
        block(b,-12.31,-5.43,8.86,13.65,.264,.18,'879cb1')
        b.ribbon([(7.2+.174*i+2.68*sin(i*.24),-2.1+i*.31,3.56) for i in range(44)],[1.23-.02*i for i in range(44)],'e8e1d3',(0,0,1))
        for j in range(15):crag(b,random.uniform(10,22),random.uniform(-12,-5),3.48,1.39,1.28,random.uniform(.33,1.8),'66798e')
        s.add(b)
        from blocking05 import handover
        handover(s,scholar)
        return
    room(b,-11.8,5.51,3.58,21.28,10,ink,'8490a3')
    room(b,11.6,5.5,3.58,20,10,hide,'788799')
    for j in range(15):block(b,6+.93*j,5.7,9.31,.111,.136,7,hide)
    tree(b,20,4.58,3.6,3.78)
    block(b,0,2,8,1.21,13,9,char)
    s.add(b)
    for i in range(2):scholar(s,(-19+i*3,-4+i*3,3.57),0,1.32,'official','give',['374358','63405b'][i])
    man,dispute_face=scholar(s,(-7.78,-3.3,3.58),pi,1.62,'poet','refuse','526580')
    g,f=scholar(s,(7.57,-5.87,3.53),0,1.58,'writer','write','526580')
    desk=Batch('63 书房')
    block(desk,14.11,-6.58,5.16,9.29,6,.301,'5b4141')
    for x in (9.83,17.86):
        for y in (-9,-4.18):block(desk,x,y,4.32,.35,.46,1.52,hide)
    for j in range(23):
        x=[4,20,21.49][j//8];z=3.65+.24*(j%8)
        block(desk,x,-7+.119*sin(j),z,2.61,2.78,.221,random.choice(['a18769','e6d4aa','525976']))
    block(desk,11.72,-6.36,5.342,4.68,3.73,.058,'eddebe')
    # Calligraphic ink broken into tapered strokes, added behind the moving nib.
    for j in range(6):
        marks=Batch('86 诗稿墨迹 '+str(j+1))
        for k in range(10):
            x=13.39-.363*k
            y=-5.137-.511*j
            h=.074+.046*sin(k*4+j)
            line(marks,[(x+.14,y-h,5.385),(x+.014,y+.069,5.385),(x-.108,y+h,5.385)],
                [.021,.034,.007],ink,4)
            line(marks,[(x+.043,y+h,5.384),(x-.037,y-h,5.384)],[.015,.027],ink,4)
        ob=s.add(marks)
        pivot(ob,(13.54,y,5.385))
        if j>=2:
            for t in s.ticks(3):
                u=ramp(t,11+(j-2)*3.55,14.15+(j-2)*3.55)
                pose(ob,t,size=(u,1,1))
    block(desk,15.32,-5.4,5.45,1.34,.94,.19,ink)
    for j in range(4):
        block(desk,3.07,3.4,5.25+j*1.62,3.77,1.8,.14,hide)
        for k in range(5):
            x=1.86+.61*k
            line(desk,[(x,2.53,5.65+j*1.62),(x,4.22,5.65+j*1.62)],.28,'c1a68a',9)
            line(desk,[(x,2.51,5.65+j*1.62),(x,2.58,5.65+j*1.62)],.12,hide,8)
    block(desk,-12,-2,5.37,3.4,6.17,.21,hide)
    block(desk,-12,-2,5.51,1.91,3.24,.06,'e4d0a1')
    for j in range(16):block(desk,-12.64+j%4*.39,-2.97+j//4*.6,5.56,.15,.197,.02,ink)
    for x in (-13.36,-10.66):
        for y in (-4.53,.53):block(desk,x,y,4.48,.26,.26,1.89,hide)
    s.add(desk)
    pen=Batch('36 Brush')
    line(pen,[(0,0,0),(-.107,0,.369),(-.18,0,.64)],[.009,.104,.053],ink)
    line(pen,[(-.178,0,.631),(-.61,0,2.09),(-1.08,0,3.37)],[.055,.057,.047],hide)
    line(pen,[(-.178,0,.631),(-.202,0,.715)],.072,brass)
    nib=s.add(pen)
    slip=Batch('64 书外诗稿')
    path=[(-7.8,5.39),(-9.63,5.35),(-10.18,4.52),(-11.71,3.79),(-14.54,3.6),(-15.65,3.28),(-16.22,2.58),(-16.83,.73),(-17.41,.24),(-19,.084),(-21,.026)]
    slip.strip([(14.2,y,z) for y,z in path],[(17.39,y,z+.06) for y,z in path],'fae7bd')
    for (y,z),(yy,zz) in zip(path,path[1:]):
        for x in (14.73,15.23,15.77,16.22,16.77):
            for u in (.12,.35,.63,.81):
                a=V((x,y,z)).lerp(V((x,yy,zz)),u)+V((0,-.06,.113))
                line(slip,[a,a+V((.124,.024,.01))],.018,ink,4)
    leaf=s.add(slip);pivot(leaf,(15.72,-7.8,5.39))
    lantern_at(s,(14.91,-4.27,6.15))
    for t in s.ticks():
        u=ramp(t,8,11)
        pose(dispute_face,t,rot=(0,-.192+.101*sin(3*t)*(1-u),0))
        pose(man,t,size=((1-ramp(t,9,12))*1.62,(1-ramp(t,9,12))*1.62,1.62*(1-ramp(t,9,12))),rot=(0,0,pi+.32*ramp(t,8,10)))
        man.location.z=.0358;key(man,"location",t)
        pose(f,t,rot=(0,.39+.062*sin(2.65*t)*u,0))
        writing=1-ramp(t,24.82,26.49)
        pose(nib,t,(9.99+.095*sin(t*7)*writing,-6.39+.092*cos(4*t)*writing,5.398+.043*(1+sin(13*t))*writing+.26*(1-writing)),
             (.04,.079*sin(7*t)*u*writing,0))
        pose(leaf,t,rot=(-.58*(1-ramp(t,11,20)),0,0),size=(1,ramp(t,11,20),ramp(t,11,20)))
    s.cues=[[4,'争辩'],[11,'辞官'],[19,'诗稿滑落'],[27,'停笔']];s.preview=7
def memory(s):
    if s.n==4:bridge(s)
    elif s.n<=6:court(s)
    else:stream(s)

def crag(b,x,y,z,w,d,h,c):
    rings=[]
    for r,a in ((1,0),(.87,.67),(.52,1)):
        ring=[]
        for i in range(9):
            u=i*tau/9;size=r*random.uniform(.81,1.16)
            ring.append((x+w*size*cos(u)+.17*w*a,y+d*size*sin(u),z+h*a*random.uniform(.9,1.05)))
        rings.append(ring+[ring[0]])
    for a,e in zip(rings,rings[1:]):b.strip(a,e,lambda i:tone(c,random.uniform(.65,1.31)))
    b.face(rings[-1][:-1],tone(c,1.42))
    line(b,rings[-1][0:4],.024,'95a1b3',4)

def stream(s):
    base(s,'30415b')
    inn=s.n==7
    for b in reunion.mountains()[0:4]:
        for i,v in enumerate(b.colors):
            if i%4!=3:b.colors[i]=v*(.61 if inn else .35)
        s.add(b)
    if inn:s.add(reunion.atmosphere()[1])
    rocks=Batch('65 溪岸岩石');woods=Batch('66 密林与树根')
    for sign in (-1,1):
        for j in range(17):
            y=12-j*1.52
            if inn and sign<0 and y<8:continue
            if inn and sign>0 and -8<y<1:continue
            for i in range(2):
                x=sign*(6+i*8+random.uniform(0,3)+max(0,-y)*.26)
                if sign>0 and y<-6 and abs(x-13)<5:continue
                crag(rocks,x,y,3.45,random.uniform(2,4.1),2.47,random.uniform(1.17,3.8)+max(0,y)*.34,'354665')
        for j in range(7):
            x=sign*random.uniform(8,21)
            y=random.uniform(1,10)
            if inn and sign<0:continue
            tree(woods,x,y,3.48,random.uniform(3.7,5.51))
        if not inn or sign>0:
            x=sign*17.86
            tree(woods,x,-10.42,3.39,5.02)
            for i in range(6):
                line(woods,[(x,-10.42,6.44),(x-sign*(i+1)*.46,-10.78+.28*i,4.73),(x-sign*(i+1)*1.22,-10.92+.4*i,3.54)],[.713,.443,.073],ink)
    s.add(rocks);s.add(woods)
    pool=Batch('67 溪潭')
    for j in range(52):
        y=-13.78+j*.417;w=12-max(0,y+8)*.574
        pool.face([(-w,y,3.613),(w,y,3.613),(w,y+.417,3.613),(-w,y+.417,3.613)],tone('203754',.93+.18*sin(j*3.4)))
    for i in range(155):
        y=random.uniform(-13.45,-2)
        x=random.uniform(-8,8)
        pool.ribbon([(x,y,3.63),(x+.614,y+.064,3.63),(x+1.33,y,3.63)],[.004,.047,.003],random.choice(['526f8e','273a53','415872']),(0,0,1))
    s.add(pool)
    water=random.Random(238)
    for j in range(3):
        b=Batch('68 叠瀑 '+str(j+1))
        z=3.63+j*1.95
        y=-3+j*3.24;x=(-1,1.18,.23)[j];w=5.31-j*.947
        block(b,x,y+1.7,(3.5+z+1.81)*.5,w*2.16,3.56,z+1.81-3.5,'34425a')
        row=None
        for i in range(54):
            a=x-w+i*2*w/53
            L=water.uniform(-.13,.13)
            strip=[(a+u*.16,y+v+L,z+h+water.uniform(-.026,.026)) for u,(v,h) in enumerate([(3.7,1.9),(.52,1.99),(-.04,1.946),(-.41,1.79),(-.64,1.39),(-.73,.66),(-.81,.16),(-1.21,.048)])]
            if row:b.strip(row,strip,water.choice(['506989','93acc1','5c719a','b6c5d8','7189b0']))
            row=strip
            if i%3==0:line(b,strip,.027,'cad9e2',4)
            oval(b,(a+.97,y-.93+L,z+.109),.224,.228,.141+water.random()*.147,'b2c7dc',6)
        s.add(b)
        for a in range(3):
            drops=Batch('69 飞沫')
            for _ in range(13):
                px=water.uniform(-w,w)+x+.71
                py=y-.84+water.uniform(-.12,.08)
                line(drops,[(px,py,z+1.65),(px+.027,py-.021,z+1.52)],[.024,.046],'eef0ee',4)
            ob=s.add(drops)
            for t in s.ticks(2):
                u=(t*1.81+a/3+j*.1)%1
                pose(ob,t,(0,-.44*u*u,-1.48*u*u))
    for i in range(3):
        ring=Batch('70 水纹')
        pts=[(cos(k*tau/56),.72*sin(k*tau/56),0) for k in range(57)]
        ring.ribbon(pts,[.009]*57,'90a7b7',(0,0,1))
        ob=s.add(ring)
        for t in s.ticks(3):
            u=(t/6+i/3)%1
            f=(1.3+u*4.21)*ramp(u,0,.04)*(1-ramp(u,.88,1))
            pose(ob,t,(1,-9,3.659+i*.01),size=f)
    detail.reedbeds(s,inn)
    if inn:
        detail.inn_window(s)
        b=Batch('71 汝水客舍')
        room(b,-14.37,1,3.88,16.82,9.16,ink,'56647b')
        block(b,-14.4,-3.52,3.69,17,13,.43,'64738a')
        block(b,-17,-1.86,4.72,8.11,4.25,1.58,hide)
        block(b,-17,-1.86,5.69,8.2,4.299,.44,'b0bbcd')
        oval(b,(-19,-1.86,6.17),1,1.626,.333,ivory)
        for j in range(8):line(b,[(-13+j*.31,-.23,4),(-13+j*.31,-.23,11.81)],.046,'243145')
        for j in range(5):block(b,-11.94,-.21,5.2+j*1.366,2.37,.12,.083,ink)
        for j in (-1,1):
            oval(b,(-15.37,-7.43+j*.53,4.12),.891,.432,.248,ink)
            oval(b,(-15.61,-7.43+j*.53,4.31),.48,.313,.115,'7f8396')
        for x in (9,13,17,21):crag(b,x,-3.1,3.42,3.6,2.35,1.32,'435375')
        # Open lattice door and folded bedclothes.
        for i in range(9):
            x=-8.29-.36*i
            block(b,x,-.28-.36*i,7.61,.115,.104,7.47,hide)
        for z in (4.19,5.34,8.89,10.94):
            line(b,[(-8.29,-.28,z),(-11.17,-3.16,z)],.104,hide)
        for i in range(5):
            block(b,-14.69+i*.59,-1.86,6.09,.65,4.267,.14+.164*sin(i*2.37),'7387a4')
        s.add(b)
        from blocking05 import crossing
        crossing(s)
    else:
        b=Batch('72 藏身石隙')
        crag(b,13,-4.77,4.89,4.49,2.71,1.44,'31445c')
        crag(b,10,-6.6,3.43,1.7,2.1,1.97,'33425b')
        crag(b,16,-6,3.51,2.19,1.68,2.27,'414c62')
        # A tapered rock slit behind the eyes, with a slanting stone lip.
        loft(b,[(13.1,-6.66,4.3,1.72,.53),(13.38,-6.73,5.24,1.82,.49),
                (13.04,-6.62,5.93,1.55,.47),(13.41,-6.39,6.18,.66,.29)],'101c2a',n=7)
        for side in (-1,1):
            line(b,[(13.17+side*2.56,-6.52,6.11),(13.14+side*1.65,-7.18,5.95),
                    (13.07+side*1.25,-7.51,5.04)],[.54,.29,.057],'34415a')
            fold(b,[(13.14+side*1.72,-7.36,4.36),(13.16+side*1.34,-7.79,5.25),
                    (13.24+side*.96,-7.72,5.56)],[.27,.128,.016],'546981')
        s.add(b)
        g=s.group('山林深处')
        eyes(s,g,(0,0,0),lambda t:ramp(t,1,2.22)*(1-ramp(t,36,39))*(1-bell(t,19,.212)),1.37)
        for t in s.ticks(2):
            u=ramp(t,1,13)
            pose(g,t,(18.71-5.5*u,-1-6.47*u,7.65-2.09*u+.44*sin(3*t)*(1-u)+.11*sin(.55*t)))
        s.cues=[[4,'穿林'],[15,'石隙'],[19,'闭眼'],[39,'归寂']];s.preview=15
