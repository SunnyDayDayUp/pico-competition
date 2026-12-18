"""Small architectural and natural paper-cut assemblies, in stage centimetres."""
from long_stage import *

def brackets(b,x,y,z,w,h,wood):
    # Outward-stepping brackets and a shadow line under the tiled eaves.
    for side in (-1,1):
        xx=x+side*(w/2-.55)
        for i in range(3):
            block(b,xx,y-1.68-.22*i,z+h-.9+.257*i,.6+.45*i,.6+.33*i,.22,wood)
            block(b,xx,y-2.005-.39*i,z+h-.87+.257*i,.42+.25*i,.035,.047,brass)
    block(b,x,y-1.763,z+h-.281,w,.046,.057,'cda674')

def bound(b,x,y,z,w,d,cover):
    block(b,x,y,z,w,d,.29,'e0c79e')
    for a in (-1,1):block(b,x,y,z+.154*a,w+.04,d+.05,.038,cover)
    block(b,x-w*.44,y,z,w*.128,d+.06,.34,cover)
    for i in range(4):
        block(b,x-w*.445,y+d*(i-.5*3)*.253,z+.018,w*.154,.036,.348,'ccac6f')
    block(b,x+.25*w,y+.05*d,z+.177,.18*w,.64*d,.016,ivory)

def chest(b,x,y,z,w):
    # Same pair of brass straps and front clasp on the departure and appointment pages.
    block(b,x,y,z,w,.661*w,.76*w,hide)
    block(b,x,y,z+.222*w,w*1.038,w*.69,w*.174,'744932')
    for side in (-1,1):
        block(b,x+side*.324*w,y,z,w*.048,w*.709,w*.78,brass)
    block(b,x,y-.36*w,z+.13*w,.145*w,.047*w,.19*w,brass)
    block(b,x,y-.39*w,z+.131*w,.055*w,.018*w,.074*w,ink)
    line(b,[(x+w*a,y,z+w*h) for a,h in [(-.18,.36),(-.156,.515),(.156,.515),(.18,.36)]],.035*w,'896444')

def lamp(b,x,y,z,hue):
    loft(b,[(x,y,z-.68,.29,.29),(x,y,z-.33,.513,.513),(x,y,z+.33,.513,.513),(x,y,z+.68,.29,.29)],hue,n=12,pleat=.11)
    for sign in (-1,1):
        line(b,[(x,y,z+.613*sign),(x,y,z+.766*sign)],.331,'733822',10)
    line(b,[(x,y,z-.7),(x,y,z-1.43)],[.085,.117],'b6422a')
    line(b,[(x,y,z+.7),(x,y,z+1.58)],.035,hide)

def courtyard(s,g,i,w,h):
    """A humble book room, the vermilion list, a court, a lantern-lit home."""
    b=Batch(['80 离家 · 旧书','81 放榜 · 朱绶','82 初任 · 官案','83 归家 · 暖灯'][i])
    if i==0:
        for j in range(3):
            block(b,-2,.94,.48+1.25*j,3.08,1.44,.12,hide)
            for k in range(3):bound(b,-2.19+.044*k,.98,.71+j*1.25+k*.358,2.15,1.24,['445563','753f34','917751'][k])
        for a in (-3.43,-.61):block(b,a,1,2.14,.119,1.42,4.26,hide)
        # Hung bamboo blind
        for j in range(13):block(b,2,.343,h-.42-j*.167,2.54,.14,.141,tone('bb9157',1+.072*sin(j)))
        for x in (1.18,2.82):block(b,x,.24,h-1.43,.062,.05,2.22,hide)
    elif i==1:
        for side in (-1,1):
            fold(b,[(0,-1.86,h-.46),(2*side,-2.07,h-1.15),(3.94*side,-1.94,h-.48),(4.08*side,-2,h-2.47)],[.23,.39,.48,.141],'ab3020',brass)
            oval(b,(3.94*side,-2.06,h-.55),.35,.24,.37,'c33f20')
        for j in range(12):
            block(b,-3.066+.555*j,.324,1.87,.208,.044,.174,'b13924')
    elif i==2:
        block(b,0,.16,1.49,5.46,1.55,.22,'793020')
        for side in (-1,1):
            block(b,side*2.27,.16,.78,.33,1.41,1.43,hide)
            for k in range(3):
                line(b,[(side*1.73,-.35,1.82+k*.318),(side*1.73,.84,1.82+k*.318)],.165,ivory,9)
        block(b,0,.08,1.81,.55,.55,.49,'ae3020')
        block(b,0,-1.83,h-.768,3.28,.24,.986,'223747')
        for sign in (-1,1):block(b,0,-1.96,h-.768+sign*.417,3.24,.022,.055,brass)
        for j in range(3):
            line(b,[(-.83+j*.83,-1.973,h-.85),(-.83+j*.83,-1.973,h-.64)],.128,brass,6)
    else:
        for side in (-1,1):
            xx=side*1.29
            block(b,xx,1.41,2.72,2.56,.11,4.95,'a4452c')
            for j in range(3):
                for k in range(4):
                    oval(b,(xx+(j-1)*.734,1.32,1.04+k*.968),.082,.06,.084,brass,6)
            oval(b,(side*.37,1.29,2.43),.174,.09,.19,brass,7)
        lamp(b,-2.72,-1.87,3.79,'f09639')
    s.add(b,g)

def screen(b,x,y,z,w,h):
    # Hand-cut landscape in three washes, spanning five silk panels.
    block(b,x,y,z,w,.13,h,'657587')
    for j in range(5):
        xx=x+w*((j+.5)/5-.5)
        block(b,xx,y-.094,z,w*.196,.073,h*.951,'c4bcaa')
    for j,hue in enumerate(('9d9c98','79828a','465568')):
        prev=None
        for k in range(51):
            u=k/50
            top=z+h*(.104-j*.16+.09*sin(12*u+2*j)+.096*sin(24*u+5*j)+.034*cos(143*u))
            xx=x+w*.49*(2*u-1)
            row=[(xx,y-.15-j*.025,z-h*.451),(xx,y-.15-j*.025,top)]
            if prev:b.strip(prev,row,tone(hue,1+.054*sin(k)))
            prev=row
    for i in range(6):block(b,x+w*(i*.2-.5),y-.23,z,.095,.079,h,hide)
    oval(b,(x+.22*w,y-.17,z+.274*h),h*.091,.024,h*.091,'a4553a',16)
    block(b,x-w*.423,y-.23,z+.292*h,.27,.049,.36,'9e4639')

def chamber(s,study):
    b=Batch('84 官署 · 山水屏')
    x,y,z=(-11.8,6.73,8.54) if study else (-13,4,12.99)
    screen(b,x,y,z,11.28,6.41)
    for side in (-1,1):
        u=x+side*6.25
        block(b,u,y-.63,z-3.28,.81,.83,3.02,'37333b')
        loft(b,[(u,y-.63,z-2,.43,.43),(u,y-.63,z-1.08,.55,.55),(u,y-.63,z-.77,.277,.277)],'967253')
        line(b,[(u,y-.63,z-.82),(u,y-.63,z-.573)],.185,brass,8)
    s.add(b)
    if not study:return
    b=Batch('85 书斋 · 文房')
    # Warm paper windows contrast with the court across the spine.
    for j in range(14):
        block(b,6.465+.93*j,5.823,9.31,.872,.084,6.89,tone('cfaa77',.62+.42*exp(-((j-8)/3.2)**2)))
    for h in (5.87,6.4,9.33,12.27,12.79):block(b,12.51,5.59,h,13.15,.11,.129,hide)
    for j in range(5):
        line(b,[(16.44,-5.09,5.39),(16.39,-5.09,6.4),(16.15+.17*j,-5.1,7.7+.33*sin(j*6.8))],[.04,.051,.055],brass)
    loft(b,[(16.44,-5.09,5.32,.36,.36),(16.44,-5.09,6.37,.398,.398)],'725441',n=12)
    for j in range(3):bound(b,13.27,-4.48,5.532+j*.358,1.97,1.146,['435360','804535','384859'][j])
    block(b,15.58,-7.11,5.53,.45,.41,.439,'922f25')
    oval(b,(15.58,-7.11,5.81),.178,.179,.15,brass,8)
    s.add(b)

def inn_window(s):
    b=Batch('87 客舍 · 月窗')
    for x in (-19.54,-15.44):
        block(b,x,2.41,8.56,3.797,.22,6.62,'8297b5')
        for j in range(7):block(b,x+(j-3)*.593,2.23,8.56,.091,.161,6.64,ink)
        for h in (-3.27,-2.54,0,2.54,3.27):
            block(b,x,2.15,8.56+h,3.91,.139,.111,ink)
    for i in range(13):
        block(b,-22.4+i*1.352,-5.72,3.908,.021,8.25,.012,'455270')
    for i in range(5):
        block(b,-17.03,-3.57+.139*i,5.93,7.98,.057,.011,'566588')
    block(b,-20.56,-1.86,5.97,.156,4.22,.112,'7289a1')
    s.add(b)

def reedbeds(s,inn):
    b=Batch('88 溪岸 · 蕨叶与苔草')
    r=random.Random(857)
    for side in (-1,1):
        if side<0 and inn:continue
        for j in range(25):
            y=r.uniform(-13.32,-8.77)
            x=side*r.uniform(9,21.8)
            for k in range(6):
                length=r.uniform(.61,2.61)
                a=r.uniform(-1.03,1.03)
                fold(b,[(x,y,3.5),(x+.32*a*length,y-.1,3.52+.61*length),
                        (x+a*length,y-.15,3.52+length*(1-.52*abs(a)))],
                        [.047,.193,.013],r.choice(['364957','486475','3a5260','708596']))
        for j in range(35):
            x=side*r.uniform(7,21.31)
            y=r.uniform(2,10)
            h=r.uniform(8.36,13.49)
            ang=r.uniform(-.27,.27)
            line(b,[(x,y,3.48),(x+ang*h*.44,y,h*.86),(x+ang*h,y,h+2.32)],[.172,.091,.044],'22334c',5)
            for k in range(5):
                z=h+2.32-.38*k
                u=x+ang*h-.51*k*ang
                outward=(-1)**k
                for i in range(3):
                    fold(b,[(u,y,z),(u+.64*outward,y-.16*i,z+.32*i),(u+(1.59-.234*i)*outward,y-.3,z+.4*i-.34)],
                        [.044,.244,.013],r.choice(['32445a','3d5766','283958']))
    s.add(b)
    b=Batch('89 溪潭 · 山影')
    for j in range(106):
        y=r.uniform(-13.51,-6.26)
        x=r.uniform(-7.51,7.6)
        spread=r.uniform(.255,1.23)
        b.ribbon([(x-spread,y,3.64),(x,y,3.64),(x+spread,y+.033,3.64)],
            [.002,.072,.002],r.choice(['425773','5b7292','17273d','213048']),(0,0,1))
    for i in range(2):
        for side in (-1,1):
            x=side*(6.17+.96*i)
            for k in range(14):
                y=-8.77-.32*k
                dx=x+sin(k+i)*.41+side*k*.11
                height=3.648+.003*i
                b.ribbon([(dx-.36,y,height),(dx,y+.052,height),(dx+.386,y,height)],
                         [.013,.152,.019],'172739',(0,0,1))
    ob=s.add(b)
    s.flex(ob,'Ripple',lambda x,y,z:(.17*np.sin(y*4+x),.045*np.sin(x),0),lambda t:sin(t*1.92),True)
