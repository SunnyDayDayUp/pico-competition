"""The same physical valley is used for arrival, conversation, departure and coda."""
from long_stage import *
import road_motion

from continuity import (YUAN as YX,HORSE as HX,DESK as SX,ATTENDANT as AX,
                        HORSE_SIZE,ATTENDANT_SIZE,SEATED_SIZE,COPYIST_SIZE,RED_EYES)

def clock(s,t):
    # Join the weather and slow idle cycles across cuts, including the return from memory.
    return {1:-22,2:0,3:16,9:48,10:103,11:178,12:234}[s.n]+t

def floorpos(x,y):return (x,y,land(x,y))
def wind(s,t):

    stop={2:(2,4,13,16),3:(3,6,27,32),11:(1,4,19,24)}.get(s.n)
    level=(1-ramp(t,*stop[:2])+ramp(t,*stop[2:])) if stop else 1
    t=clock(s,t)
    return (.48*sin(1.8*t)+.21*sin(3.4*t+.8)+.13*sin(.63*t))*level

def eyes(s,parent,p,curve,scale=1):
    assert s.n in RED_EYES
    b=Batch('43 暗红眼睛')
    for sign in (-1,1):
        x=sign*.307
        b.face([(x-.174,0,0),(x-.06,0,.073),(x+.11,0,.079),(x+.17,0,.03),(x+.04,0,-.073),(x-.1,0,-.055)],'b11819')
        oval(b,(x,-.021,.014),.039,.022,.06,'fa3630',6)
    ob=s.add(b,parent,s.ember);ob.location=cm(p)
    for t in s.ticks(2):
        f=curve(t)
        pose(ob,t,size=(scale*min(1,6*f),scale*f,scale*f))
    return ob

def reed(s):
    # The same detached sprig bridges the last page turn.
    b=Batch('44 书外芦苇')
    pts=[(i*.41,.13*sin(i/6),.023+.068*sin(i*pi/27)) for i in range(28)]
    line(b,pts,.026,'dbbb90',5)
    fold(b,[(3.2,.08,.08),(4.9,.036,.14),(6.1,-.18,.29),(7.31,-.61,.11),(8.21,-1.06,.03)],
          [.04,.44,.53,.29,.005],'7086a4','d9d5be',(0,0,1))
    for i in range(14,27):
        a=V(pts[i])
        for side in (-1,1):
            L=1.75*(1-(i-14)*.048)
            fold(b,[a,a+V((.46*L,.28*L*side,.14)),a+V((L,.42*L*side,.08))],
                 [.04,.147,.006],'f5e9cf' if i%2 else 'e6ceae',None,(0,0,1))
            # Fine silver awns picked out above each folded glume.
            for k in (-1,0,1):
                line(b,[a+V((L*.42,side*.26*L,.116)),
                        a+V((L*.85,side*(.38+k*.045)*L,.169)),
                        a+V((L*(1.16+.095*k),side*(.48+k*.076)*L,.113+.033*k))],
                     [.012,.009,.0025],'faf0d7',4)
    sprig=s.add(b)
    if s.n==12:
        sprig.location=cm((6,-19,.046))
        return
    for t in s.ticks():
        u=ramp(t,45,54)
        pose(sprig,t,(9+4*u,-10-7.6*u,3.49+.81*sin(pi*u)-1.18*u),
             (.21+.16*wind(s,t)*(1-u),-.64+.45*u,.78-.23*u))
def walk_scribe(s,rest=False):
    body=Batch('29 Scribe'); face=Batch('30 Profile'); bun=Batch('31 Hair')
    head(face,bun,True,True,identity="attendant")
    for b in (face,bun):move(b,(.136,0,4.14),.94,.066)
    line(body,[(0,0,3.51),(.126,0,4.11)],[.226,.191],skin)
    loft(body,[(0,0,.62,.81,.69),(-.068,0,1.6,.627,.56),(0,0,2.34,.415,.45),
            (.01,0,3.19,.559,.653),(.066,0,3.77,.293,.32)],'4b607b',n=20,pleat=.22)
    loft(body,[(0,0,2.26,.459,.48),(0,0,2.41,.447,.478)],ink)
    for side in (-1,1):
        line(body,[(.14,.23*side,3.79),(.434,.25*side,3.46),(.532,.03*side,3.21)],.043,ivory)
        line(body,[(0,.45*side,3.32),(.062,.676*side,2.64),(.534,.283*side,2.36)],[.341,.302,.224],indigo,10)
        oval(body,(.56,.129*side,2.39),.158,.174,.118,skin)
        if rest:
            line(body,[(0,.242*side,1.31),(0,.278*side,.22)],[.234,.161],ink)
            oval(body,(.115,.27*side,.123),.347,.168,.126,hair)
        line(body,[(.307,side*.505,2.481),(.39,side*.415,2.42)],[.267,.238],mist,10)
        line(body,[(.378,.437*side,2.449),(.395,.42*side,2.429)],.244,brass,9)
        for j in range(3):
            line(body,[(.563,side*(.078+.046*j),2.45),(.694,side*(.071+.043*j),2.39),
                       (.672,.042*side*j,2.31)],[.041,.04,.021],skin,6)
        fold(body,[(-.368,.249*side,2.295),(-.531,.373*side,1.6),(-.788,.463*side,.671)],
             [.111,.182,.29],indigo,'a6b6c1',side=(0,side,0))
    block(body,.456,0,2.341,.065,.208,.108,brass)
    block(body,-.38,-.64,1.893,.949,.37,.913,hide)
    block(body,-.38,-.65,2.249,1,.397,.174,'976039')
    for x in (-.738,-.068):
        block(body,x,-.655,1.904,.06,.41,.94,'9a754a')
        block(body,x,-.867,2.106,.095,.032,.088,brass)
    for i in range(3):
        line(body,[(-.66+i*.247,-.675,2.33),(-.83+i*.257,-.68,2.9+.091*i)],.083,ivory)
    line(body,[(0,.46,3.57),(.562,.15,3.21),(.46,-.46,2.74),(-.25,-.68,2.14)],.064,hide)
    g=s.group('Attendant')
    for b in body,face,bun:s.add(b,g)
    if not rest:
        # The hem follows the alternating knees. Shoes are independently planted.
        s.flex(s.p[29],'Hem',lambda x,y,z:(.15*np.clip((1.44-z)/.84,0,1)*np.sign(y),0,0),
               lambda t:.0 if s.n not in (1,2) else sin(road_motion.stride(s.n,t,True)[0])*road_motion.stride(s.n,t,True)[1],True,2)
        if s.n in (1,2):
            # The scribe hears the grass before he turns his body.
            for ob in (s.p[30],s.p[31]):
                pivot(ob,(.136,0,4.14))
                for t in s.ticks(2):
                    a,f=road_motion.stride(s.n,t,True)
                    turn=bell(t,.875,.4)*ramp(t,0,.38) if s.n==2 else 0
                    pose(ob,t,rot=(0,.033*f*sin(2*a)-.147*turn,.43*turn+.045*f*sin(a)))
    return g

def phase(s,t):
    return (t*4.2 if s.n==11 else min(t,18)*1.28)

def mount(s,rest=False,far=False):
    g=s.group('Horse')
    if rest:
        for p in standing(*HX,HORSE_SIZE):s.add(p,g)
    else:
        body,mane,tack=horse();saddle(tack)
        for b in (body,mane,tack,*rider()):s.add(b,g)
        # Inertia of the seated rider about the saddle, with a delayed response in the cloak.
        for ob in (s.p[23],s.p[24],s.p[25],s.p[26]):
            pivot(ob,(0,0,4.06))
            for t in s.ticks(2):
                a,f=(phase(s,t),1) if far else road_motion.stride(s.n,t)
                check=ramp(t,.25,.79)*(1-ramp(t,1.25,2.46)) if s.n==2 else 0
                pose(ob,t,rot=(.019*f*sin(a),.034*f*sin(2*a-.36)+.065*check,0))
        def ripple(x,y,z):
            a=np.clip((-x-.23)/3.65,0,1)**1.3
            return .081*a,.187*a,.329*a
        s.flex(s.p[25],'Cloak',ripple,lambda t:wind(s,t-.37),True)
    cage,glow=lantern((1.394,-1.177,3.454))
    arm=s.group('Lantern hinge',(1.394,-1.177,4.2),parent=g)
    for b in (cage,glow):s.add(move(b,(-1.394,1.177,-4.2)),arm,s.lit if b is glow else s.paper)
    if not far:
        s.glow((0,-.17,-.74),arm)
        for t in s.ticks(2):
            angle=.037*wind(s,t)
            if s.n in (1,2):
                phase0,f=road_motion.stride(s.n,t)
                angle+=.18*sin(phase0*2)*f
            if s.n==2:angle-=.75*sin(4.72*t)*exp(-.91*t)*(1-ramp(t,2.2,3.3))
            pose(arm,t,rot=(.043*wind(s,t-.2),angle,.027*wind(s,t-.41)))
        def tail(x,y,z):
            a=np.clip((-x-1.98)/1.8,0,1)
            return -.15*a,.51*a,.25*a
        s.flex(s.p[21],'Tail',tail,lambda t:wind(s,t-.12),True)
        def breath(x,y,z):
            a=np.exp(-((x-1.25)/.92)**2-((z-2.83)/.86)**2)
            return .047*a,y*a*.06,.05*a
        s.flex(s.p[20],'Breath',breath,lambda t:(.5-.5*cos(clock(s,t)*2.59)))
    return g

def arrival(s):
    road_motion.arrive(s,mount(s),walk_scribe(s))

def gust(s):
    for idx in (17,18):
        def sway(x,y,z):
            f=np.clip((z-4.6)/7.7,0,1.3)**1.58
            return 1.62*f,.29*f,-.56*f
        s.flex(s.p[idx],'Wind',sway,lambda t:wind(s,t),True)
        if s.n==2:
            def part(x,y,z):
                a=np.exp(-((x-9)/4.2)**2-((y+9)/5)**2)*np.clip((z-3.9)/4.4,0,1)**1.3
                return -2.24*a,-.24*a,-1.59*a
            s.flex(s.p[idx],'Alarm',part,lambda t:bell(t,.74,.48)+.18*bell(t,1.86,.23),step=2)
    for i in (13,14):
        def sway(x,y,z):
            a=np.clip((z-9)/10,0,1)*np.clip((x+20)/8,0,1)
            return .38*a,.16*a,.14*a
        s.flex(s.p[i],'Boughs',sway,lambda t:wind(s,t+.2),True)
    if s.n in (2,11):
        curve=(lambda t:ramp(t,.65,.95)*(1-ramp(t,1.64,1.97))) if s.n==2 else (lambda t:ramp(t,37,38.4)*(1-ramp(t,50,51.2)))
        eyes(s,None,(9.41,-11.5,6.23),curve,1.26 if s.n==2 else 1)
    for t in s.ticks(6):
        pose(s.p[11],t,(.58*sin(.27*clock(s,t)),0,.092*sin(.51*clock(s,t))))

def valley(s):
    gust(s)
    if s.n<=2:arrival(s)
    elif s.n==12:
        reed(s);s.cues=[[0,'空山'],[8,'桌上芦苇']];s.preview=1
    else:conversation(s)

def verse(s,g):
    # A planar mesh per glyph, with its top facing away from the writer (+X).
    # Bake the outlines before export; the GLB never needs a system font.
    font=bpy.data.fonts.load('/System/Library/Fonts/STHeiti Light.ttc')
    for j,text in enumerate(('此夕溪山对明月','不成长啸但成嗥')):
        for i,ch in enumerate(text):
            b=Batch('47 诗句'+str(j)+' · '+ch)
            curve=bpy.data.curves.new(ch,'FONT');curve.body=ch
            curve.font=font;curve.resolution_u=2
            tmp=bpy.data.objects.new('letter',curve)
            bpy.context.collection.objects.link(tmp)
            bpy.context.view_layer.update()
            mesh=tmp.to_mesh()
            xy=[(v.co.x,v.co.y) for v in mesh.vertices]
            if not xy:raise ValueError(ch)
            u,v=zip(*xy);cx=(min(u)+max(u))*.5;cy=(min(v)+max(v))*.5
            for f in mesh.polygons:
                b.face([(2.342-i*.154+.141*(xy[k][1]-cy),-.37+j*.41-.141*(xy[k][0]-cx),.753) for k in f.vertices],ink)
            tmp.to_mesh_clear()
            bpy.data.objects.remove(tmp,do_unlink=True)
            bpy.data.curves.remove(curve)
            letters=s.add(b,g)
            pivot(letters,(2.342-i*.154,-.37+j*.41,.753))
            if s.n==9:
                # Let each ideograph emerge under the brush, never stretch a line of type.
                a=42+6*j+.819*i
                for t in (0,a,a+.4,55):pose(letters,t,size=(ramp(t,a,a+.4),)*2+(1,))
    rolls=Batch('48 旧诗卷')
    for i in range(5):
        x=1.15+.43*(i%3)+.22*(i//3);z=.21+.35*(i//3)
        line(rolls,[(x,-2.32,z),(x,-1.18,z)],.206,'e7d7bb',14)
        line(rolls,[(x,-1.8,z),(x,-1.69,z)],.212,indigo,14)
        for r,c in ((.13,hide),(.105,'f8e7c2'),(.05,hide)):
            line(rolls,[(x,-2.344+r*.14,z),(x,-2.339+r*.14,z)],r,c,12)
    s.add(rolls,g)

def bow(s):
    g=s.group('Farewell',floorpos(*YX),SEATED_SIZE)
    lower=Batch('49 袁傪 · 长揖下摆')
    loft(lower,[(0,0,.073,1.07,.90),(-.15,0,.31,.934,.87),(0,0,1.72,.71,.6),(0,0,2.48,.53,.52)],indigo,n=24,pleat=.19)
    for k in (-1,1):oval(lower,(.19,k*.34,.123),.46,.19,.142,ink)
    s.add(lower,g)
    trunk=s.group('Waist',(0,0,2.37),parent=g)
    cape=Batch('50 袁傪 · 长揖拱手')
    loft(cape,[(0,0,-.22,.585,.58),(0,0,.55,.576,.589),(.055,0,1.31,.52,.75),(.132,0,1.63,.29,.32)],indigo,n=16)
    loft(cape,[(0,0,-.18,.608,.59),(0,0,.039,.62,.614)],hide)
    for k in (-1,1):
        line(cape,[(.034,.5*k,1.349),(.551,.731*k,.87),(1.267,.311*k,1.51)],[.405,.39,.351],indigo,12)
        fold(cape,[(.416,.66*k,1.022),(.731,.68*k,.41),(.69,.7*k,-.45)],[.578,.771,.396],indigo,brass)
        line(cape,[(.17,.242*k,1.68),(.51,.29*k,1.44),(.559,0,1.193)],.05,ivory)
        oval(cape,(1.32,.156*k,1.575),.229,.173,.158,skin)
        for j in range(4):
            y=k*(.047+.056*j)
            line(cape,[(1.41,y,1.63),(1.529,y,1.56),(1.482,y,1.454+j*.017)],[.055,.041,.022],skin)
        line(lower,[(.29,.497*k,2.362),(.497,.44*k,1.704),(.741,.431*k,.27)],.017,'536a87',5)
        fold(cape,[(-.324,.357*k,1.42),(-.515,.469*k,.611),
                   (-.712,.503*k,-.57),(-.856,.595*k,-1.32)],[.12,.315,.384,.015],indigo,brass)
    block(cape,.615,0,-.063,.074,.235,.169,brass)
    f=Batch('51 袁傪 · 颔首');head(f,f);move(f,(.21,0,1.954),1,.125)
    s.add(cape,trunk)
    face=s.add(f,trunk);pivot(face,(.21,0,1.954))
    # Stand in place. Switch the lower folds only when both heads line up.
    for t in (0,37-1/fps,37,42,43.8,56):
        pose(g,t,size=SEATED_SIZE*(1-ramp(t,42,43.8)) if t>=37 else 0)
    for t in s.ticks():
        pose(face,t,rot=(0,.126*ramp(t,37.45,38.59)*(1-ramp(t,41.3,42.8)),0))
        pose(trunk,t,rot=(0,.68*ramp(t,37.8,39.55)-.638*ramp(t,41,42.4),0))

def depart(s):
    rider_group=mount(s,far=True)
    companion=walk_scribe(s)
    for ob,delay in ((rider_group,0),(companion,2.36)):
        for t in s.ticks():
            u=clamp((t-43-delay)/(10.8 if not delay else 10.46))
            y=-5.84+10.63*u;x=roadx(y)
            ang=atan2(1,.06+1.342*cos(.44*y+.5))
            f=(.455-.312*u)*ramp(u,0,.123)*(1-ramp(u,.81,1))
            pose(ob,t,(x,y,land(x,y)+.084),(0,0,ang),f)

def take_seat(s,seated_group):
    # Walk the full path and bend into a kneel. The paper cut for the sleeves
    # changes only after both heads coincide, with the desk opening in front.
    walking=walk_scribe(s)
    def crouch(t):return ramp(t,17.95,18.75)
    def kneel(x,y,z):
        weight=np.clip((z-.18)/3.55,0,1)
        return weight*(.394+.018*x),.055*y*weight,-1.436*weight
    s.flex(s.p[29],'Kneel',kneel,crouch,step=2)
    for ob in (s.p[30],s.p[31]):
        pivot(ob,(.136,0,4.14))
        ratio=COPYIST_SIZE/ATTENDANT_SIZE
        for t in s.ticks(2,19,0):
            k=crouch(t)
            pose(ob,t,(.136+(.49*ratio-.136)*k,0,4.14+(2.49*ratio-4.14)*k),(0,.374*k,0))
    for t in s.ticks(2,19):
        u=ramp(t,15.5,18.125)
        x=AX[0]+(SX[0]-AX[0])*u
        y=AX[1]+(SX[1]-AX[1])*u
        turn=ramp(t,15,16.25)*(1-ramp(t,17.1,18.125))
        pose(walking,t,floorpos(x,y),(0,0,-1.269*turn))
    for t in (0,18.75-1/fps,18.75,55):
        pose(walking,t,size=ATTENDANT_SIZE if t<18.75 else 0)
    for ob in seated_group.children:
        number=int(ob.name[:2])
        if number in (29,30,31):
            for t in (0,18.75-1/fps,18.75,55):pose(ob,t,size=0 if t<18.75 else 1)
        elif number!=47:
            start={32:18.75,33:19.24,36:19.5,48:19.66}[number]
            for t in s.ticks(3,21):
                u=ramp(t,start,start+.875)
                pose(ob,t,size=(u,u,u))

def conversation(s):
    hg=mount(s,rest=True);hg.location=cm(floorpos(*HX));hg.scale=(HORSE_SIZE,)*3
    yg=s.group('Yuan seated',floorpos(*YX),SEATED_SIZE)
    for b in seated():s.add(b,yg)
    for i in (24,26):
        ob=s.p[i];pivot(ob,(.18,0,2.82))
        for t in s.ticks():
            pitch={3:.112*bell(t,11,1.22),9:.089*bell(t,35,2),10:.143*bell(t,61,2.8),11:.18*bell(t,18,1.46)}[s.n]
            pose(ob,t,rot=(0,pitch-.036,.027*sin(clock(s,t)*.62)))
    if s.n==3:
        fringe=Batch('77 草间前景')
        for side in (-1,1):
            for i in range(4):
                x=2.24+.14*i
                y=-8+side*(1.74+.32*i)
                fold(fringe,[(x,y,3.75),(x+.19,y-side*.34,5.61),(x+.41,y-side*.67,7.2),(x+.69,y-side*(.93+.18*i),8.39+i*.31)],[.18,.29,.193,.011],'758eaa','efe5cb',(1,0,0))
        s.add(fringe)
        sg=walk_scribe(s,True);sg.location=cm(floorpos(*AX));sg.scale=(ATTENDANT_SIZE,)*3
        for t in s.ticks(3,5):pose(yg,t,size=(SEATED_SIZE,SEATED_SIZE,SEATED_SIZE*(.91+.09*ramp(t,.05,1.17))))
        s.cues=[[1.4,'坐定'],[10.9,'倾听'],[26,'忆长安']]
        s.preview=11
        return
    sg=s.group('Copyist',floorpos(*SX),COPYIST_SIZE)
    pen=Batch('36 Brush')
    for b in scribe(pen,young=True,blank=True):s.add(b,sg)
    brush=s.add(pen,sg)
    pivot(brush,(1.154,-.369,1.58))
    verse(s,sg)
    def writing(t):
        return (ramp(t,20,21)*(1-ramp(t,32,33))+ramp(t,41,42)) if s.n==9 else (1-ramp(t,.07,1.26) if s.n==10 else 0)
    def stroke(t):
        if s.n==9 and t>=41:
            u=t-42
            if u<0:return .965*ramp(t,41,42)
            if 5.375<u<6:return .021+.944*ramp(u,5.375,6)
            return .021+.944*(1-clamp((u if u<6 else u-6)/5.375))
        if s.n==10:return .021*(1-ramp(t,0,.62))
        return (.12+.113*sin(7*t))*writing(t)
    def row(t):return .41*ramp(t,47.375,48) if s.n==9 else .41
    def lift(t):
        if s.n!=9:return 0
        return .205*bell(t,47.688,.18)+.089*bell(t,41.5,.33)
    def hand(x,y,z):
        return np.clip((x-.42)/.621,0,1)*np.clip((-y+.02)/.286,0,1)*np.clip((z-.56)/.742,0,1)
    s.flex(s.p[29],'Writing',lambda x,y,z:(hand(x,y,z),0*x,-.09*hand(x,y,z)),stroke,step=2)
    s.flex(s.p[29],'Line',lambda x,y,z:(0*x,hand(x,y,z),0*x),row)
    s.flex(s.p[29],'Change column',lambda x,y,z:(0*x,0*x,hand(x,y,z)),lift,step=2)
    def relax(t):return 0 if s.n==9 else ramp(t,.52,2.22) if s.n==10 else 1
    s.flex(s.p[29],'Withdraw',lambda x,y,z:(-.73*hand(x,y,z),-.05*hand(x,y,z),-.65*hand(x,y,z)),relax)
    for t in s.ticks(2):
        f=relax(t);u=stroke(t)
        pose(brush,t,(1.154+u+.702*f,-.369+row(t)-.76*f,1.58-.086*writing(t)-.756*f+lift(t)),
             (0,-1.29*f+.028*sin(clock(s,t)*18)*writing(t),0))
    for i in (30,31):
        ob=s.p[i];pivot(ob,(.405,0,2.349))
        for t in s.ticks():
            pose(ob,t,rot=(0,.053*sin(4*clock(s,t))*writing(t)-.16*relax(t),0))
    if s.n==9:
        s.preview=52.6;s.cues=[[21,'录旧诗'],[34,'停笔'],[42,'再取纸'],[53,'尾联']]
        take_seat(s,sg)
    elif s.n==10:
        s.preview=6;s.cues=[[.2,'末笔'],[2.6,'搁笔'],[61,'是虎啊']]
        def tense(x,y,z):
            f=np.clip((x-1.06)/.37,0,1)*np.clip((z-1)/.27,0,1)
            return -.082*f,0*x,-.09*f
        s.flex(s.p[23],'Tighten',tense,lambda t:bell(t,61,1.1))
    else:
        s.preview=39.7;s.cues=[[18,'应诺'],[39.7,'长揖'],[43,'收卷'],[47,'离去'],[55,'芦苇']]
        def rise(t):return ramp(t,35.875,37)
        def stand_delta(x,y,z):
            r=np.clip((z-.16)/1.31,0,1)
            return -.12*r,0*y,1.334*r
        for ident in (23,25):
            s.flex(s.p[ident],'Rise',stand_delta,rise,step=2)
        for ident in (24,26):
            for t in s.ticks(1,37,35):
                u=rise(t)
                pose(s.p[ident],t,(.18-.025*u,0,2.82+1.334*u),(.0,-.036+.125*u,.027*sin(clock(s,t)*.62)*(1-u)))
        for t in (0,37-1/fps,37,56):pose(yg,t,size=SEATED_SIZE if t<37 else 0)
        for ob,when in ((sg,41.18),(hg,42.58)):
            initial=COPYIST_SIZE if ob==sg else HORSE_SIZE
            for t in s.ticks(3,45,35):
                u=ramp(t,when,when+1.15)
                pose(ob,t,rot=(-1.39*u,0,0),size=(initial*(1-u),initial*(1-u)**2,initial*(1-u)))
        unrolled={ob:tuple(ob.location*100) for ob in sg.children if ob.name.startswith(('33','47'))}
        for t in s.ticks(3,45,38):
            width=1-.925*ramp(t,39,41)
            # Roll the writing into the paper at the near spindle, not through the table.
            for ob,(x,y,z) in unrolled.items():
                pose(ob,t,(1.137+(x-1.137)*width,y,z),size=(width,1,1))
        for ob in s.lights:
            for t in s.ticks(3,45,42):
                pose(ob,t,(0,-.17,-.74-60*ramp(t,42.42,43)))
        bow(s);depart(s);reed(s)
