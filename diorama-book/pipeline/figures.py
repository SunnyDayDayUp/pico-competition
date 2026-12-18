"""Folded paper figures for Sangetsuki. Local +X is the direction of travel."""
from math import pi, tau, cos, sin
from random import Random
from mathutils import Vector as V
from paper import Batch, tone
from reunion import land

ink='172337'
indigo='2e4467'
mist='657d99'
ivory='eee3ce'
pearl='c6bfb7'
hide='48302b'
brass='d2a369'
skin='e3ae87'
hair='231e25'

# A loft section is a centre and two half axes. The ring winding follows its axis.
def loft(b, sections, c, axis='z', n=10, pleat=0, twist=0):
    u,v={'z':(V((1,0,0)),V((0,1,0))),'x':(V((0,1,0)),V((0,0,1)))}[axis]
    rings=[]
    for i,(x,y,z,a,d) in enumerate(sections):
        ring=[]
        for j in range(n):
            t=tau*j/n+twist
            f=1-pleat*(j%2)*(1-i/len(sections))
            ring.append(V((x,y,z))+f*(a*cos(t)*u+d*sin(t)*v))
        rings.append(ring)
    b.face(rings[0][::-1],c)
    for i,(r,s) in enumerate(zip(rings,rings[1:])):
        for j in range(n):
            k=(j+1)%n
            b.face([r[j],r[k],s[k],s[j]],tone(c,1+.053*sin(j*13+i*3)))
    b.face(rings[-1],c)

def oval(b,p,rx,ry,rz,c,n=10):
    x,y,z=p
    loft(b,[(x,y,z+rz*sin(t),rx*cos(t),ry*cos(t)) for t in (-1.42,-.88,-.32,.32,.88,1.42)],c,n=n)

def line(b,pts,r,c,n=6):
    b.rod(pts,([r]*len(pts) if isinstance(r,(float,int)) else r),c,n)

def block(b,x,y,z,w,d,h,c):
    loft(b,[(x,y,z+s*h*.5,w*.7071,d*.7071) for s in (-1,1)],c,n=4,twist=pi/4)

def fold(b,pts,widths,c,edge=None,side=(0,1,0)):
    # A folded ribbon with distinct lit and shadowed faces and a gilt cut edge.
    pts=list(map(V,pts))
    a=[];d=[];mid=[]
    for i,p in enumerate(pts):
        normal=V(side).normalized()
        t=(pts[min(len(pts)-1,i+1)]-pts[max(0,i-1)]).normalized()
        w=t.cross(normal).normalized()*widths[i]*.5
        a.append(p+w);d.append(p-w);mid.append(p-normal*(widths[i]*.115))
    b.strip(a,mid,c);b.strip(mid,d,tone(c,.67))
    if edge:line(b,a,.012,edge,4)

def horse(resting=False):
    b=Batch('20 White horse')
    m=Batch('21 Mane and tail')
    tack=Batch('22 Bridle and saddle')
    # Barrel with croup, girth and raised withers.
    loft(b,[(-2,0,2.87,.25,.36),(-1.78,0,2.88,.65,.72),(-1.34,0,2.9,.81,.85),
      (-.86,0,2.85,.74,.75),(-.18,0,2.81,.79,.81),(.5,0,2.82,.84,.9),
      (1.24,0,2.89,.78,.91),(1.67,0,3,.7,.84),(1.95,0,3.13,.46,.61),
      (2.04,0,3.21,.17,.31)],ivory,'x',14)
    loft(b,[(1.36,0,2.76,.6,.55),(1.47,0,3.22,.82,.71),(1.69,0,3.76,.79,.57),
      (2.03,0,4.43,.64,.44),(2.35,0,5.02,.51,.35),(2.73,0,5.47,.38,.31),
      (2.93,0,5.67,.23,.23)],'e6dac9',n=12)
    # The head tapers to the muzzle. The brow, ears, eye and nostril read in profile.
    loft(b,[(2.54,0,5.32,.21,.31),(2.83,0,5.36,.39,.54),(3.1,0,5.33,.42,.51),
      (3.37,0,5.25,.33,.39),(3.66,0,5.11,.25,.27),(3.99,0,4.98,.256,.248),
      (4.16,0,4.94,.19,.16)],ivory,'x',12)
    loft(b,[(3.85,0,4.98,.24,.22),(4.06,0,4.96,.277,.254),(4.2,0,4.92,.225,.186),
      (4.23,0,4.92,.174,.12)],'a89a8f','x',10)
    for s in (-1,1):
        y=s*.204
        loft(b,[(2.82,y,5.65,.136,.124),(2.91,y*1.12,5.94,.099,.084),
                (3.035,y*1.42,6.22,.009,.012)],ivory,n=7)
        b.face([(2.97,y*1.54,5.88),(2.82,y*1.44,5.87),(3.02,y*1.48,6.17)],'987968')
        oval(b,(3.38,s*.327,5.4),.084,.04,.061,hair,8)
        oval(b,(3.41,s*.365,5.419),.018,.012,.018,'fff7e3',6)
        oval(b,(4.10,s*.25,5.017),.055,.025,.034,'473c3d',6)
        line(b,[(3.8,s*.22,4.82),(4.03,s*.222,4.83),(4.18,s*.182,4.84)],.015,hide,4)
        line(tack,[(2.76,s*.24,5.74),(3.04,s*.433,5.4),(3.84,s*.278,4.85)],.044,hide)
        line(tack,[(3.76,0,5.36),(3.81,s*.252,5.14),(3.88,s*.277,4.87),(3.77,0,4.77)],.048,hide)
        line(tack,[(3.23,0,5.83),(3.1,s*.414,5.55),(2.78,s*.373,5.22),(2.77,0,4.76)],.037,hide)
        for x,y1,z in [(3.84,.28,4.88),(3.055,.453,5.42)]:oval(tack,(x,y1*s,z),.061,.032,.065,brass,7)
        # Angled cheek, poll and shoulder planes. Keep the jaw clear of the bit.
        line(b,[(3.225,.382*s,5.478),(3.347,.363*s,5.489),(3.469,.291*s,5.427)],
             [.005,.024,.006],'b2a28d',5)
        fold(b,[(2.817,.373*s,5.318),(3.032,.418*s,5.158),(3.178,.361*s,4.995),
                (3.309,.284*s,4.943)],[.019,.157,.145,.008],'d2c3ad',side=(0,-s,0))
        fold(b,[(2.553,.354*s,5.19),(2.219,.429*s,4.825),(1.839,.573*s,4.028),
                (1.506,.749*s,3.524)],[.019,.177,.194,.011],'fff2db',side=(0,-s,0))
        fold(b,[(-1.087,.69*s,3.331),(-1.417,.816*s,2.882),(-1.579,.788*s,2.511)],
             [.012,.211,.011],'e7d6bf',side=(0,-s,0))
        # Brass bit rings and stitched leather noseband.
        line(tack,[(3.84+.094*cos(tau*i/10),s*.31,4.88+.094*sin(tau*i/10))
                   for i in range(11)],.017,brass,4)
        line(tack,[(3.753,.064*s,5.399),(3.802,.278*s,5.14),(3.861,.313*s,4.941)],.012,brass,4)
        # The two reins meet the rider's hands.
        if resting:
            line(tack,[(3.84,s*.296,4.88),(3.57,s*.411,4.09),(3.196,s*.527,3.476),
                       (2.812,s*.576,3.31),(2.34,s*.667,3.432),(1.652,s*.674,3.652),
                       (.889,s*.616,3.984)],.032,hide)
        else:
            line(tack,[(3.84,s*.296,4.88),(3.17,s*.466,4.67),(2.43,s*.555,4.63),
                       (1.61,s*.45,4.81),(.97,s*.29,5.02)],.034,hide)
    for j in range(14):
        t=j/13
        x=2.84-1.87*t;z=5.88-1.95*t+.19*sin(pi*t)
        fold(m,[(x+.1,0,z-.24),(x,-.06,z),(x-.25,-.19,z-.067),(x-.48,-.32,z-.27+.09*sin(j*2))],
             [.1,.21,.18,.01],['fff2d5','dfc9a6','f9e7c9'][j%3])
    for j in range(5):
        y=(j-2)*.061
        fold(m,[(2.952,y,5.806),(3.108,y*1.39,5.913),(3.303,y*1.62,5.782),
                (3.522,y*1.578,5.621+.044*sin(j*1.93))],[.05,.107,.108,.01],
             ['ecd8b5','fff4e1'][j%2],side=(0,0,1))
    for j in range(8):
        f=j/7
        fold(m,[(-1.72,0,3.39),(-2.25,.24-f*.5,3.23),(-2.56,.36-f*.72,2.82),
          (-2.86-.38*f,.38-f*.76,2.06+.37*f),(-3.49-.36*f,.31-.6*f,1.51+.48*f),
          (-3.86+.13*sin(4*j),.25-f*.46,.61+f*.9)],
          [.16,.27,.43,.39,.29,.014],['eedab5','fff2d5','baa88c','ece2cb'][j%4])
    return b,m,tack

def legs(b,origin,scale):
    # Three hooves follow the actual ground. The near foreleg folds at the carpus.
    for x,y,hock,ankle in [(-1.38,-.384,-1.94,-2.05),(-1.29,.4,-1,-.51),(1.38,.41,1.46,1.53)]:
        foot=(land(origin[0]+scale*(ankle+.09),origin[1]+scale*y)-origin[2])/scale
        hind=x<0
        joints=[(x,y,2.93),(x+(.28 if hind else .025),y,2.29),(hock,y,1.42),
                (hock,y,1.28),(ankle-.06,y,foot+.5),(ankle,y,foot+.37),(ankle+.05,y,foot+.245)]
        line(b,joints,[.503,.359,.18,.141,.09,.137,.099],ivory,9)
        loft(b,[(ankle+.132,y,foot-.042,.229,.16),(ankle+.11,y,foot+.05,.227,.156),
          (ankle+.046,y,foot+.263,.14,.136)],'433c3e',n=8)
    line(b,[(1.44,-.413,3.04),(1.51,-.442,2.42),(1.99,-.442,2.59),
            (2.86,-.446,2.72),(3.02,-.45,2.52),(2.93,-.451,1.91),
            (2.86,-.46,1.72),(2.74,-.46,1.64)],[.44,.315,.25,.167,.146,.085,.142,.101],ivory,9)
    line(b,[(2.75,-.46,1.65),(2.64,-.46,1.54),(2.58,-.46,1.35)],[.113,.164,.162],'473a36',8)

def saddle(b):
    for s in (-1,1):
        # Layered blue saddle blanket, braid, strap and stirrup.
        rows=[]
        for x in (-.98,-.86,-.73,-.32,.08,.48,.87,1.04,1.14):
            rows.append([(x,y*s,z+.105*x*x) for y,z in [(0,3.85),(.56,3.59),(.85,3.13),(.87,2.42),(.885,2.24),(.886,2.17)]])
        for j in range(len(rows)-1):b.strip(rows[j],rows[j+1],lambda i: 'b78d59' if i==4 or j in [0,7] else ('374967' if i!=3 else ink))
        line(b,[(-.16,s*.88,3.31),(-.11,s*.937,2.42),(-.06,s*.946,1.97),(.16,s*.946,1.88),(.34,s*.946,1.97),(.24,s*.946,2.41),(.16,s*.86,3.31)],.045,brass)
        for x in (-.72,.9):
            line(b,[(x,s*.61,3.61),(x,s*.91,3.18),(x,s*.93,2.45)],.047,hide)
            oval(b,(x,s*.935,2.51),.06,.034,.065,brass,7)
        line(b,[(1.31,s*.62,3.78),(1.86,s*.677,3.32),(2.04,0,3.05)],.086,hide)
        # Paired lozenges woven into each end of the saddle cloth.
        for x in (-.464,.579):
            for r,c in [(.164,'c18e54'),(.099,ink)]:
                b.face([(x+dx,s*(.9-.024*r),2.655+dz) for dx,dz in
                        [(0,r*1.36),(r,0),(0,-r*1.36),(-r,0)]],c)
        for f in range(6):
            x=-.82+.36*f; z=2.18+.105*x*x
            fold(b,[(x,.875*s,z),(x-.018,.887*s,z-.078),(x-.057,.888*s,z-.157)],
                 [.069,.079,.01],'bb8650',side=(0,-s,0))
    oval(b,(0,0,3.79),1.18,.79,.259,hide)
    for x in (-.91,.85):oval(b,(x,0,3.94),.178,.63,.325,'895f47')

def head(b,hat,scribe=False,young=False,identity=None,loose=False):
    """One face per identity, in chin space. Age and dishevelment are overlays."""
    who=identity or ('attendant' if scribe else 'yuan')
    # Each profile sets cheek width, jaw width, chin height and outer brow.
    width,jaw,chin,arch={
        'yuan':(.296,.254,-.268,.137), 'li':(.269,.181,-.294,.193),
        'attendant':(.32,.237,-.236,.153), 'official':(.304,.226,-.282,.116),
        'wife':(.278,.195,-.233,.162), 'child':(.328,.233,-.191,.168),
        'extra':(.288,.218,-.252,.142)
    }[who]
    small=who in ('attendant','child')
    # Ring corners describe the temple, cheek and nose plane. All ink strokes
    # that follow use the same widths instead of a second floating face.
    sections=[(chin,.191,.322,jaw*.45),(-.159,.061,.367,jaw),
              (-.035,-.024,.395,width*.965),(.103,-.04,.392,width),
              (.285,-.035,.359,width*.96),(.403,-.014,.263,width*.69)]
    rings=[]
    for z,x0,x1,w in sections:
        side=[(x1,0,z),(x1-.019,w*.41,z),(x1-.075,w*.743,z),
              (x1-.18,w*.967,z),(x0,w,z)]
        rings.append(side+[(x,-y,z) for x,y,z in side[:0:-1]])
    b.face(rings[0][::-1],skin)
    for j,(r1,r2) in enumerate(zip(rings,rings[1:])):
        b.strip(r2+r2[:1],r1+r1[:1],lambda i:tone(skin,(.88,1.0,1.04,.99,.92)[j]*(1-.06*min(i,9-i))))
    b.face(rings[-1],skin)
    oval(b,(-.085,0,.096),.313,width+.014,.395,hair)
    tip=.452 if small else .502 if who=='li' else .483
    for sign in (-1,1):
        y=sign*width
        b.face([(.38,0,.15),(.376,.226*y,-.04),(tip,0,-.02)],tone(skin,1.11 if sign<0 else .91))
        b.face([(.376,.226*y,-.04),(.382,0,-.062),(tip,0,-.02)],tone(skin,.71))
        # A thin crescent of paper under the ink lid.
        outer=.087 if who=='li' else .069
        lid=[(.315,.805*y,outer),(.361,.595*y,.073),(.382,.346*y,.05)]
        b.face([*lid,(.368,.55*y,.031)],'ffedce')
        line(b,lid,[.004,.014,.006],hair,4)
        line(b,[(.371,.528*y,.041),(.371,.528*y,.067)],[.015,.018],ink,5)
        line(b,[(.238,.951*y,arch-.018),(.303,.79*y,arch),(.362,.525*y,.152),
                (.379,.312*y,.121)],[.003,.021,.026,.012],hair,5)
        oval(b,(.035,y,.008),.085,.055,.112,skin,7)
        line(b,[(.079,1.111*y,.023),(.047,1.197*y,.048),(.008,1.158*y,.019),
                (.045,1.178*y,-.041)],[.01,.016,.013,.005],'a96950',4)
        end=-.151 if who=='li' else -.073 if small else -.11
        fold(b,[(.008,1.01*y,.288),(.063,1.045*y,.146),(.101,1.034*y,.032),
                (.163,.961*y,end)],[.152,.105,.081,.018],hair,side=(0,-sign,0))
        if who=='li':
            fold(b,[(.087,1.013*y,.216),(.14,1.022*y,.122),(.209,y,.043),
                    (.23,.925*y,-.033)],[.066,.05,.025,.002],'342a2a',side=(0,-sign,0))
        mouth=-.106 if small else -.129
        line(b,[(.385,0,mouth),(.377,.208*y,mouth-.003),
                (.359,.364*y,mouth+(.018 if small else -.005))],[.006,.009,.002],'8a4d42',4)
        if who=='yuan' and not young:
            line(b,[(.395,0,-.081),(.385,.299*y,-.082),(.342,.56*y,-.123),
                    (.329,.585*y,-.18)],[.019,.03,.018,.003],hair,5)
            fold(b,[(.222,.671*y,-.195),(.248,.557*y,-.285),(.343,.388*y,-.41)],
                 [.041,.103,.009],hair,side=(0,-sign,0))
        if who=='li' and not young:
            line(b,[(.394,0,-.082),(.379,.32*y,-.087),(.344,.543*y,-.124)],
                 [.006,.014,.003],'533635',4)
            for k in range(4):
                x=.392-.009*k
                line(b,[(x,(.074+.11*k)*y,-.082-.004*k),
                        (x-.002,(.088+.11*k)*y,-.113-.004*k)],[.005,.0015],'583e35',3)
    if who=='yuan' and not young:
        loft(b,[(.388,0,-.493,.012,.03),(.328,0,-.357,.076,.121),
                (.282,0,-.245,.082,.144),(.314,0,-.196,.047,.083)],hair,n=8)
        for k in (-1,0,1):
            line(b,[(.357,k*.062,-.227),(.403,k*.052,-.349),(.401,k*.024,-.477)],
                 [.005,.008,.002],'443437',3)
    if who not in ('official','yuan') or (who=='yuan' and young):
        # Li's ribbon crossing and pin are stable identifiers in all four outfits.
        bun=.231 if who in ('li','wife') else .177
        tie='c28a4d' if who=='li' else '813d32' if who=='wife' else ink
        loft(hat,[(-.048,0,.228,.397,width+.021),(-.043,0,.364,.386,width+.016),
            (-.084,0,.457,.295,.236),(-.122,0,.498,.182,.18)],'292530',n=12)
        oval(hat,(-.184,0,.539),bun,bun*.96,bun,hair)
        loft(hat,[(-.164,0,.468,bun+.012,bun),(-.17,0,.517,bun+.016,bun)],tie,n=10)
        if who in ('li','wife'):
            line(hat,[(-.356,-.394,.499),(.079,.369,.55)],[.033,.021],brass,6)
            line(hat,[(-.356,-.394,.499),(-.316,-.322,.504)],[.046,.034],hide,5)
        for sign in (-1,1):
            size=1 if who=='li' else .53
            fold(hat,[(-.305,sign*.019,.473),(-.35-.338*size,sign*.113,.317),
                      (-.34-.718*size,sign*.243,.18+sign*.093),
                      (-.34-1.08*size,sign*.32,.102+sign*.133)],
                 [.086,.119,.105,.05],tie,side=(0,1,0))
            if loose:
                fold(hat,[(-.081,sign*.253,.221),(-.276,sign*.274,.046),
                         (-.435,sign*.221,-.196),(-.626,sign*.256,-.317)],
                    [.095,.093,.049,.003],hair)
    else:
        loft(hat,[(-.03,0,.25,.412,.364),(-.06,0,.47,.408,.353),(-.109,0,.5,.305,.294),
                  (-.179,0,.825,.286,.281),(-.17,0,.87,.259,.254)],'182439',n=12)
        loft(hat,[(-.053,0,.44,.416,.365),(-.056,0,.465,.414,.364)],brass,n=12)
        # Stitched front band and folded crown, kept with the head during turns.
        for s in (-1,1):
            line(hat,[(.312,s*.079,.49),(.161,s*.161,.539),(.076,s*.176,.842)],
                 [.013,.019,.011],'35415a',4)
            line(hat,[(.24,s*.255,.301),(.016,s*.36,.324),(-.225,s*.318,.32)],
                 [.005,.013,.005],'53617b',4)
            fold(hat,[(-.31,s*.21,.31),(-.69,s*.247,.27),(-1.09,s*.32,.28+s*.08),
                    (-1.55,s*.385,.137+s*.19),(-1.91,s*.414,.047+.158*s)],
                    [.074,.127,.14,.122,.028],ink,'93765b' if s==1 else None)

def move(part,offset,scale=1,tilt=0):
    ox,oy,oz=offset
    part.v=[(.01*ox+scale*(x*cos(tilt)+z*sin(tilt)),.01*oy+scale*y,
             .01*oz+scale*(z*cos(tilt)-x*sin(tilt))) for x,y,z in part.v]
    return part

def sash(b,x,z):
    # The same engraved plaque is worn on horseback and under the pine.
    block(b,x,0,z,.057,.367,.181,brass)
    block(b,x+.035,0,z,.017,.284,.122,hide)
    b.face([(x+.047,dy,z+dz) for dy,dz in [(-.112,0),(0,.05),(.112,0),(0,-.05)]],brass)

def draped_sleeve(b,x,y,z,sign):
    fold(b,[(x-.64,sign*(y+.215),z+.19),(x-.456,sign*(y+.21),z-.187),
            (x-.376,sign*(y+.19),z-.469),(x-.21,sign*(y+.073),z-.579),
            (x+.026,sign*y,z+.007)], [.11,.412,.374,.186,.032],
         '243b5e','a28761',side=(0,-sign,0))
    line(b,[(x-.568,sign*(y+.231),z+.06),(x-.465,sign*(y+.234),z-.221),
            (x-.35,sign*(y+.212),z-.408)],[.006,.024,.003],'43577a',4)

def rider():
    b=Batch('23 Yuan Can')
    hat=Batch('24 Futou and ribbons')
    cape=Batch('25 Travelling cloak')
    face=Batch('26 Listening face')
    head(face,hat)
    for p in (face,hat):move(p,(.36,0,6.593),1,-.045)
    line(b,[(.226,0,6.08),(.32,0,6.63)],[.223,.211],skin)
    loft(b,[(-.128,0,3.789,.59,.56),(-.138,0,4.164,.507,.534),(-.076,0,4.713,.411,.424),
          (.073,0,5.469,.462,.548),(.129,0,5.99,.399,.661),(.18,0,6.2,.25,.311)],indigo,n=16,pleat=.125)
    loft(b,[(-.11,0,4.54,.477,.49),(-.065,0,4.785,.456,.466)],hide,n=12)
    for s in (-1,1):
        line(b,[(.056,.17*s,6.292),(.329,.31*s,6.052),(.5,.186*s,5.726),(.497,0,5.56)],.073,ivory)
        line(b,[(.006,s*.462,4.066),(.586,s*.91,3.523),(.058,s*.976,2.466)],[.397,.312,.183],indigo,9)
        line(b,[(.142,s*.967,2.829),(.057,s*.976,2.089),(.315,s*.97,2.031),(.48,s*.959,2.105)],[.201,.151,.136,.065],hair,8)
        fold(b,[(-.33,s*.447,4.515),(.128,s*.77,3.938),(.26,s*1.127,3.51),(-.132,s*1.165,3.044),(-.71,s*1.127,2.838)],
             [.51,1.079,1.186,.744,.05],mist,brass,side=(0,-s,0))
        # Elbow tucked behind the wrist as he reins in.
        line(b,[(.041,.482*s,5.87),(-.162,.715*s,5.57),(-.259,.742*s,4.996),
                (.152,.687*s,4.934),(.558,.551*s,5.042)],[.364,.352,.375,.368,.285],indigo,10)
        line(b,[(.415,.596*s,5.035),(.602,.511*s,5.049)],[.306,.291],mist,10)
        line(b,[(.59,.511*s,5.04),(.865,.365*s,5.057)],[.186,.122],hide,8)
        line(b,[(.813,.386*s,5.047),(.85,.378*s,5.054)],[.142,.14],brass,8)
        oval(b,(.969,.289*s,5.03),.165,.129,.129,skin)
        line(b,[(.944,.362*s,5.093),(1.071,.34*s,5.02)],[.058,.052],skin)
        draped_sleeve(b,.589,.737,5.01,s)
        for k in range(4):
            z=4.955+k*.049
            line(b,[(.977,.368*s,z),(1.071,.34*s,z-.009),(1.11,.286*s,z-.024)],
                 [.041,.031,.02],skin,5)
        line(b,[(.538,.56*s,5.047),(.567,.54*s,5.053)],[.305,.298],'d5c3a0',10)
    sash(b,.395,4.665)
    # A single pleated surface spreads behind the shoulders, split into flying tips.
    rows=[]
    for j in range(19):
        f=(j-9)/9
        t=abs(f)
        lift=.184*cos(f*pi*3)
        rows.append([(-.033+.16*t,.395*f,6.205-.17*t),(-.673+.119*t,.719*f,5.83-.096*t),
          (-1.226+.163*t,.79*f,5.528-.271*t+lift*.3),(-1.962,.895*f,5.21-.525*t+lift),
          (-2.761,.912*f,5.145-.706*t+lift),(-3.562+.529*t,1.132*f,4.921-.717*t+lift),
          (-4.202+.63*t-.161*sin(f*8),1.15*f,4.639-.85*t+lift)])
    for j,(a,d) in enumerate(zip(rows,rows[1:])):
        cape.strip(a,d,lambda i:tone(['243650','314763','1c304e','344d6b'][j%4],.94+i*.033))
    for j in (0,6,12,18):line(cape,rows[j],.018 if j in (0,18) else .01,brass,4)
    for j in (-1,-2):
        line(cape,[r[j] for r in rows],.012,'927955' if j==-1 else '52637e',4)
    return b,hat,cape,face

def lantern(point):
    cage=Batch('27 Brass lantern')
    glow=Batch('28 Amber paper light')
    x,y,z=point
    line(cage,[(.799,-.614,4.035),(1.284,-.912,4.275),(x,-1.131,4.2),(x,y,z+.423)],.039,hide)
    line(cage,[(x-.23,y,z+.36),(x,y,z+.65),(x+.23,y,z+.36)],.025,brass)
    for s in (-1,1):
        block(cage,x,y,z+s*.361,.725,.636,.101,hide)
        block(cage,x,y,z+s*.303,.666,.578,.039,brass)
        for t in (-1,1):
            for a,d in [(s*.308,t*.263),(s*.105,t*.263),(s*.305,t*.09)]:
                block(cage,x+a,y+d,z,.038,.038,.62,hide)
        block(cage,x,y,z+s*.137,.645,.543,.024,hide)
    loft(cage,[(x,y,z+.403,.485,.43),(x,y,z+.53,.236,.21)],'76503a',n=4,twist=pi/4)
    # Copper eaves and a short silk knot below the light.
    for dy in (-.321,.321):
        line(cage,[(x-.41,y+dy,z+.446),(x-.238,y+dy,z+.403),(x+.238,y+dy,z+.403),
                   (x+.41,y+dy,z+.446)],[.024,.037,.037,.024],brass,5)
    line(cage,[(x,y,z-.41),(x,y,z-.5),(x,y,z-.56)],[.025,.068,.035],brass)
    for j in (-1,0,1):
        fold(cage,[(x,y+.024*j,z-.54),(x-.042,y+.049*j,z-.639),
                   (x-.083+.058*j,y+.065*j,z-.791+.038*j)],[.046,.079,.021],
             '95482f',side=(0,1,0))
    block(glow,x,y,z,.601,.509,.604,'ffb443')
    return cage,glow

def caravan(cfg):
    x,y,_=cfg['reservedCm']['horseAndRider']
    origin=(x,y,land(x,y));scale=cfg['figureScale']
    b,m,t=horse()
    legs(b,origin,scale);saddle(t)
    lamp=(1.394,-1.177,3.454)
    return [move(p,origin,scale) for p in (b,m,t,*rider(),*lantern(lamp))]

def scribe(pen=None,young=False,blank=False):
    """The companion only appears on the second spread. Local ground is z=0."""
    robe=Batch('29 Scribe')
    face=Batch('30 Scribe profile')
    hat=Batch('31 Scribe cap')
    table=Batch('32 Writing desk')
    paper=Batch('33 Scroll and brush')
    head(face,hat,True,young)
    for p in (face,hat):move(p,(.49,0,2.49),.857,.44)
    line(robe,[(.182,0,1.993),(.374,0,2.48)],[.197,.151],skin)
    loft(robe,[(-.311,0,.052,1.222,.949),(-.224,0,.187,.887,.809),
               (-.167,0,.49,.611,.552),(-.147,0,.828,.54,.51),(-.104,0,1.27,.421,.451),
               (.078,0,1.842,.478,.632),(.145,0,2.101,.219,.316)],'4b607b',n=24,pleat=.173)
    loft(robe,[(-.15,0,.92,.526,.501),(-.116,0,1.056,.507,.491)],ink,n=12)
    for s in (-1,1):
        oval(robe,(.134,s*.339,.307),.726,.336,.28,'405271')
        line(robe,[(.114,.183*s,2.11),(.463,.32*s,1.929),(.557,.109*s,1.764),(.529,0,1.701)],.045,'ecdfc3')
        line(robe,[(-.05,s*.447,1.815),(-.172,s*.64,1.226),(.441,s*.66,1.024)],
             [.312,.316,.285],indigo,9)
        end=(1.154,-.369,1.58) if s<0 else (1.33,.52,.848)
        line(robe,[(.324,s*.666,1.072),(.563,s*.619,1.112),(.861,s*.522,1.322 if s<0 else .947),end],
             [.281,.272,.227,.105],mist,9)
        oval(robe,end,.143,.102,.107,skin)
        if s<0:
            for k in range(3):
                z=1.54+.049*k
                line(robe,[(1.127,-.453,z),(1.218,-.417,z),(1.217,-.345,z-.017)],
                     [.037,.032,.02],skin,5)
            line(robe,[(1.08,-.327,1.558),(1.173,-.311,1.635)],[.05,.032],skin)
        else:
            for k in range(4):
                y=.454+.049*k
                line(robe,[(1.353,y,.842),(1.468,y,.81),(1.53-.023*abs(1.5-k),y,.777)],
                     [.035,.026,.02],skin,5)
        fold(robe,[(-.382,s*.348,1.796),(-.561,s*.42,1.167),(-.681,s*.473,.432),
             (-1.104,s*.602,.153),(-1.569,s*.692,.072)],[.116,.28,.394,.278,.012],indigo,brass)
    block(table,1.806,0,.622,1.871,2.271,.177,hide)
    block(table,1.806,0,.51,1.77,2.14,.082,'865c3f')
    for dx in (-.71,.71):
        for dy in (-.911,.911):
            block(table,1.806+dx,dy,.256,.167,.171,.515,hide)
            block(table,1.806+dx,dy,.086,.177,.181,.059,brass)
    for side in (-1,1):
        block(table,1.806,side*1.127,.603,1.834,.026,.04,brass)
        for x in (1.036,2.575):
            block(table,x,side*1.086,.491,.17,.121,.094,'81593e')
    # The inkstone sits beyond the scroll's rollers on the far edge.
    block(table,2.665,-.312,.755,.153,.49,.079,ink)
    oval(table,(2.665,-.312,.798),.065,.165,.016,'101821',8)
    block(paper,1.837,0,.728,1.41,1.72,.032,'f7e5bc')
    for x in (1.137,2.529):
        line(paper,[(x,-.932,.821),(x,.932,.821)],.096,'debe87',12)
        line(paper,[(x,-.967,.821),(x,.967,.821)],.038,hide)
        for side in (-1,1):
            line(paper,[(x,.894*side,.821),(x,.934*side,.821)],.099,brass,8)
            line(paper,[(x,.967*side,.821),(x,1.002*side,.821)],.052,hide,8)
    for y in (-.801,.801):
        block(paper,1.837,y,.746,1.284,.012,.003,'b18b67')
    # Suggest columns of ink at book scale, with the right side of the scroll
    # at the writer's right. Taper the ends of the strokes like a dry brush.
    rng=Random(42)
    for j in range(0 if blank else 7):
        for i in range(7 if j<6 else 4):
            x=2.345-i*.161
            y=-.648+j*.209
            for k in range(rng.randint(3,6)):
                px=x+rng.uniform(-.051,.048)
                py=y+rng.uniform(-.059,.024)
                dx,dy=rng.choice([(-.083,.01),(-.061,-.044),(.008,.082),(-.022,.071)])
                paper.ribbon([(px,py,.751),(px+dx*.63,py+dy*.48,.7515),
                       (px+dx,py+dy,.752)],[.009,.016,.002],ink,(0,0,1))
    if pen is None:pen=paper
    line(pen,[(1.053,-.382,2.039),(1.154,-.369,1.58),(1.334,-.35,1.003)],.033,'4b3024')
    line(pen,[(1.334,-.35,1.003),(1.353,-.35,.944),(1.397,-.34,.835)],[.031,.05,.006],ink)
    line(pen,[(1.309,-.353,1.09),(1.329,-.35,1.02)],.039,brass,6)
    return robe,face,hat,table,paper

# Yuan is listening with his hands resting on the two raised knees.
def seated():
    robe=Batch('23 Yuan Can seated')
    hat=Batch('24 Ribbons')
    skirt=Batch('25 Pleated hem')
    face=Batch('26 Listening')
    head(face,hat)
    for b in (face,hat):move(b,(.235,0,2.99),1,.036)
    line(robe,[(.134,0,2.46),(.216,0,3.028)],[.212,.194],skin)
    loft(robe,[(-.18,0,.16,.94,.86),(-.17,0,.526,.746,.801),(-.121,0,1.18,.538,.583),
      (-.06,0,1.68,.454,.484),(.026,0,2.21,.513,.698),(.139,0,2.59,.307,.381)],indigo,n=20,pleat=.19)
    loft(robe,[(-.099,0,1.42,.533,.558),(-.087,0,1.555,.515,.537)],hide,n=14)
    loft(skirt,[(.155,0,.025,1.989,1.165),(.33,0,.163,1.532,1.025),(.504,0,.455,1.085,.944),
       (.831,0,.947,.728,.838),(1.037,0,1.297,.423,.642),(1.021,0,1.39,.26,.446)],'405579',n=30,pleat=.198)
    for side in [-1,1]:
        line(robe,[(.057,.235*side,2.697),(.456,.302*side,2.425),(.551,.089*side,2.114)],.058,ivory)
        line(robe,[(0,side*.461,2.266),(-.103,side*.631,1.927),(.101,side*.733,1.436),(.689,side*.643,1.526),(.946,side*.533,1.532)],[.366,.339,.371,.301,.229],indigo,10)
        line(robe,[(.727,.59*side,1.519),(.927,.546*side,1.528)],[.318,.253],mist,9)
        line(robe,[(.921,.511*side,1.522),(1.141,.446*side,1.508)],[.146,.128],hide)
        oval(robe,(1.219,.448*side,1.495),.184,.132,.11,skin)
        for j in range(4):
            y=side*(.362+j*.056)
            line(robe,[(1.279,y,1.512),(1.405,y,1.431),(1.442,y,1.313+.019*j)],[.039,.037,.028],skin)
        fold(skirt,[(-.327,.3*side,2.464),(-.527,.53*side,1.848),(-.76,.608*side,.683),
           (-1.134,.673*side,.187),(-1.963,.837*side,.033)],[.112,.299,.431,.549,.033],indigo,brass)
        line(skirt,[(1.134,.65*side,1.222),(1.383,.793*side,.747),(1.627,.815*side,.284),(1.873,.896*side,.048)],.022,'889ab1')
        draped_sleeve(robe,.92,.794,1.483,side)
        line(robe,[(.881,.564*side,1.529),(.909,.553*side,1.528)],[.277,.266],'d5c3a0',9)
        line(robe,[(1.193,.399*side,1.543),(1.271,.323*side,1.488),(1.311,.303*side,1.442)],
             [.061,.048,.027],skin)
    sash(robe,.444,1.483)
    return robe,hat,skirt,face
# Horse at rest. Use slack reins, four weight-bearing legs and a lower head.
def standing(x,y,scale,marching=False):
    def ease(t):
        u=max(0,min(1,t))
        return u*u*(3-2*u)
    body,mane,tack=horse(resting=not marching)
    for s in (-1,1):
        for rear in (False,True):
            hip=-1.35 if rear else 1.416
            knee=hip-.192 if rear else hip+.04
            foot=hip+s*(.43 if rear else .25)
            y1=s*.411
            ground=0 if marching else (land(x+scale*foot,y+scale*y1)-land(x,y))/scale
            line(body,[(hip,y1,2.931),(hip+(.32 if rear else .036),y1,2.354),
                       (knee,y1,1.455),(knee,y1,1.269),(foot-.09,y1,ground+.58),
                       (foot,y1,ground+.394),(foot+.03,y1,ground+.213)],
                 [.499,.346,.186,.145,.106,.136,.107],ivory,9)
            loft(body,[(foot+.135,y1,ground-.049,.224,.168),(foot+.118,y1,ground+.072,.218,.161),
                (foot+.037,y1,ground+.259,.151,.137)],'433c3e',n=8)
    saddle(tack)
    if not marching:
        for b in (body,mane,tack):
            for i,(a,d,z) in enumerate(b.v):
                f=ease((a*100-1.42)/2.45)*ease((z*100-3.18)/1.31)
                b.v[i]=(a-.0022*f,d,z-.0079*f)
    return body,mane,tack

