"""Build a metres/Y-up glTF park and its Kotlin collision manifest together.
Only static scenery lives here. Dog, ball, target and user are runtime entities.
"""
import struct,json,math,random
from pathlib import Path
from math import sin,cos,pi,sqrt
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ASSETS=ROOT/'app/src/park/assets/park'
KOTLIN=ROOT/'app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park'
ASSETS.mkdir(parents=True,exist_ok=True)
R=random.Random(414)
rand=R.uniform
def rgb(h):
    if isinstance(h,str):
        return tuple((c/255)**2.2 for c in bytes.fromhex(h))
    return h
def tint(h,m):return tuple(min(1,max(0,c*m)) for c in rgb(h))
def sub(a,b):return tuple(i-j for i,j in zip(a,b))
def add(a,b):return tuple(i+j for i,j in zip(a,b))
def scale(a,k):return tuple(i*k for i in a)
def length(a):return sqrt(sum(i*i for i in a))
def norm(a):return scale(a,1/max(1e-9,length(a)))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
up=(0,1,0)
materials={'Lawn':'leafy_grass','Walkway':'gravelly_sand','Wood':'wood_table_001','Garden':None,'Canopy':None,'Meadow':None,'Horizon':None,'Sky':None}
parts={}
def tri(a,b,c,color,mat='Garden',uv=None,ns=None):
    p=parts.setdefault(mat,[])
    if ns is None:ns=[norm(cross(sub(b,a),sub(c,a)))]*3
    if uv is None:uv=[(0,0)]*3
    if isinstance(color,list):colors=color
    else:colors=[rgb(color)]*3
    p.extend(t+n+rgb(h)+v for t,n,h,v in zip((a,b,c),ns,colors,uv))
def quad(a,b,c,d,col,mat='Garden',u=1,v=1):
    tri(a,b,c,col,mat,[(0,0),(0,v),(u,v)])
    tri(a,c,d,col,mat,[(0,0),(u,v),(u,0)])
def box(x,y,z,w,h,l,col,mat='Garden',yaw=0,slope=0):
    def pt(dx,dy,dz):
        dx,dy,dz=dx*w/2,dy*h/2,dz*l/2
        dx,dy=dx*cos(slope)-dy*sin(slope),dx*sin(slope)+dy*cos(slope)
        return x+dx*cos(yaw)+dz*sin(yaw),y+dy,z-dx*sin(yaw)+dz*cos(yaw)
    a,b,c,d,e,f,g,j=[pt(*k) for k in [(-1,1,-1),(-1,1,1),(1,1,1),(1,1,-1),(-1,-1,-1),(-1,-1,1),(1,-1,1),(1,-1,-1)]]
    for q,m,u,v in [((a,b,c,d),1,w,l),((e,j,g,f),.58,l,w),((f,g,c,b),.91,h,w),((e,a,d,j),.9,w,h),((b,a,e,f),.79,h,l),((d,c,g,j),.81,h,l)]:
        quad(*q,tint(col,m),mat,u/1.2,v/1.2)
def tube(a,b,r,s,col,n=8,mat='Garden'):
    axis=norm(sub(b,a));u=norm(cross(axis,up if abs(axis[1])<.9 else (1,0,0)));v=cross(axis,u)
    for i in range(n):
        def rim(t):return add(scale(u,cos(t*2*pi/n)),scale(v,sin(t*2*pi/n)))
        l,k=rim(i),rim(i+1)
        p,q=add(a,scale(l,r)),add(a,scale(k,r))
        o,d=add(b,scale(l,s)),add(b,scale(k,s))
        quad(p,q,d,o,tint(col,.91+.08*cos(i)),mat)
        if s:tri(b,o,d,col,mat)
        if r:tri(a,q,p,col,mat)
def post(x,y,z,h,r,col,n=9,top=None,mat='Garden'):
    tube((x,y,z),(x,y+h,z),r,r if top is None else top,col,n,mat)
def egg(x,y,z,sx,sy,sz,col,mat='Garden',n=7,m=4,noise=.09,band=None):
    rings=[]
    rot=rand(0,6)
    for j in range(m+1):
        a=j*pi/m
        row=[]
        for i in range(n):
            t=rot+2*pi*(i+.4*(j%2))/n
            N=(sin(a)*cos(t),cos(a),sin(a)*sin(t))
            k=1+rand(-noise,noise) if j not in (0,m) else 1
            p=(x+sx*N[0]*k,y+sy*N[1]*k,z+sz*N[2]*k)
            nn=norm((N[0]/sx,N[1]/sy,N[2]/sz))
            row.append((p,nn,tint(col,.77+.28*N[1]+rand(-noise,noise))))
        rings.append(row)
    for j in range(m):
        for i in range(n):
            a,b,c,d=rings[j][i-1],rings[j][i],rings[j+1][i],rings[j+1][i-1]
            for t in ([(a,b,c)] if j else [])+([(a,c,d)] if j!=m-1 else []):
                colors=[q[2] for q in t]
                if band and abs(j+.5-m/2)<1:
                    colors=[tint(band,.88+.12*q[1][1]) for q in t]
                tri(*(q[0] for q in t),colors,mat,ns=[q[1] for q in t])
def export(name):
    blob=bytearray()
    doc={'asset':{'version':'2.0','generator':'Virtual Dog Walk / Park'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'buffers':[]}
    def view(data,target=None):
        while len(blob)%4:blob.append(0)
        v={'buffer':0,'byteOffset':len(blob),'byteLength':len(data)}
        if target:v['target']=target
        doc['bufferViews'].append(v);blob.extend(data)
        return len(doc['bufferViews'])-1
    def acc(values,key):
        data=np.ascontiguousarray(values,dtype='<f4' if key else '<u4')
        o={'bufferView':view(data.tobytes(),34962 if key else 34963),'componentType':5126 if key else 5125,'count':len(data),'type':('VEC'+str(data.shape[1])) if key else 'SCALAR'}
        if key=='POSITION':o.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        doc['accessors'].append(o)
        return len(doc['accessors'])-1
    count=0
    for mat,rows in parts.items():
        texture=materials[mat]
        pbr={'metallicFactor':0,'roughnessFactor':.9}
        if texture:
            data=(HERE/'textures'/(texture+'.jpg')).read_bytes()
            i=len(doc.setdefault('images',[]))
            doc['images'].append({'bufferView':view(data),'mimeType':'image/jpeg','name':texture})
            doc.setdefault('textures',[]).append({'source':i})
            pbr['baseColorTexture']={'index':i}
        material={'name':mat,'doubleSided':True,'pbrMetallicRoughness':pbr}
        if mat=='Sky':
            doc['extensionsUsed']=['KHR_materials_unlit']
            material['extensions']={'KHR_materials_unlit':{}}
        i=len(doc['nodes'])
        doc['materials'].append(material)
        v=np.array(rows,dtype=np.float32)
        v,idx=np.unique(v,axis=0,return_inverse=True)
        attrs={'POSITION':acc(v[:,:3],'POSITION'),'NORMAL':acc(v[:,3:6],'NORMAL'),'COLOR_0':acc(v[:,6:9],'COLOR_0')}
        if texture:attrs['TEXCOORD_0']=acc(v[:,9:11],'TEXCOORD_0')
        doc['scenes'][0]['nodes'].append(i)
        doc['nodes'].append({'name':mat,'mesh':i})
        doc['meshes'].append({'name':mat,'primitives':[{'material':i,'attributes':attrs,'indices':acc(idx.ravel(),None)}]})
        count+=len(rows)//3
    while len(blob)%4:blob.append(0)
    doc['buffers'].append({'byteLength':len(blob)})
    js=json.dumps(doc,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    data=struct.pack('<4sIIII',b'glTF',2,len(js)+len(blob)+28,len(js),0x4e4f534a)+js+struct.pack('<II',len(blob),0x004e4942)+blob
    (ASSETS/(name+'.glb')).write_bytes(data)
    print(name,count,'triangles',len(data),'bytes')
    parts.clear()
objects=[]
def item(kind,x,z,w,d,h,r=0):objects.append((kind,x,z,w,d,h,r))

# Sunlit commons, earth path with alternating stone borders.
def grass(x,z):
    light=.88+.073*sin(1.62*x+z)*cos(1.89*z)+.068*sin(x*.73-z*.4)
    for tx,tz in trees:
        a=(tx+.86-x)**2+(tz+.7-z)**2
        light*=1-.45*math.exp(-.31*a)
    return (.41*light,1.*light,.31*light)
trees=[(-8.5,-3.5),(8,-3.5),(1.5,-4.2)]
def terrain():
    for i in range(80):
        for j in range(40):
            x,z=i*.25-10,j*.25-5
            pts=[(x,0,z),(x,0,z+.25),(x+.25,0,z+.25),(x+.25,0,z)]
            for ids in [(0,1,2),(2,3,0)]:
                tri(*(pts[k] for k in ids),[grass(pts[k][0],pts[k][2]) for k in ids],'Lawn',[(pts[k][0]/2.8,pts[k][2]/2.8) for k in ids])
    def path(x,z,w,d):
        quad((x,.007,z),(x,.007,z+d),(x+w,.007,z+d),(x+w,.007,z),(.95,.99,1.),'Walkway',w/1.42,d/1.42)
    path(-7,2.89,12.65,1.26);path(-7,4.15,1.5,.85)
    for i in range(29):
        for z in (2.89,4.15):
            if z>4 and i<4:continue
            box(-6.78+.436*i,.01,z,.428,.023,.105,R.choice(['bba887','ccbc9d','d2c199','baa785']))
    for i in range(5):
        box(5.65,.01,3.018+.252*i,.09,.025,.245,'cabea3')
    for i in range(250):
        x,z=rand(-6.98,5.49),rand(2.94,4.11)
        r=rand(.009,.031)
        tri((x-r,.009,z),(x+.3*r,.009,z+r),(x+r,.009,z-.31*r),R.choice(['9c815f','ad9477','c8ad87','8b7254']))
    for i in range(4100):
        x,z=rand(-9.95,9.95),rand(-4.95,4.95)
        if z>2.8 and -7.07<x<5.73 and (z<4.23 or x<-5.42):continue
        if -6.14<x<-3.76 and -2.34<z<-.66:continue
        h=rand(.025,.094)*(1 if abs(z)>3.35 or abs(x)>6.8 else .51)
        c=R.choice(['87a345','99ae41','aec555','628739','80a646'])
        for j in range(3):
            t=rand(0,6.28)
            u,v=x+.035*cos(t),z+.035*sin(t)
            tri((u-.008,0,v),(u+.008,.001,v+.013),(u+.02*cos(t)+.011,h*rand(.68,1.24),v+.022*sin(t)),[rgb('436e31'),rgb('497737'),rgb(c)],'Meadow',ns=[up]*3)
def fence():
    timber='a36b42'
    for z in [-4.96,4.96]:
        for x0,x1 in ([(-10,10)] if z<0 else [(-10,-7),(-5.5,10)]):
            steps=math.ceil((x1-x0)/1.83)
            for j in range(steps+1):
                x=x0+j*(x1-x0)/steps
                box(x,.565,z,.117,1.13,.117,timber)
                box(x,1.15,z,.147,.061,.147,'734a33')
            for y in (.30,.71,1.04):box((x0+x1)/2,y,z,x1-x0,.119,.058,'bc8350')
            for j in range(int((x1-x0)/.23)):box(x0+.13+j*.23,.542,z,.076,.98,.04,'98603c')
    for x in [-9.96,9.96]:
        for j in range(1,6):
            z=-5+10*j/6
            box(x,.565,z,.117,1.13,.117,timber)
            box(x,1.15,z,.147,.061,.147,'734a33')
        for y in (.30,.71,1.04):box(x,y,0,.058,.119,10,'bc8350')
        for j in range(43):box(x,.542,-4.87+j*.23,.04,.98,.076,'98603c')
    for y in (.24,.985):box(-6.25,y,4.96,1.47,.116,.13,'35625a')
    for j in range(8):box(-6.883+j*.181,.558,4.96,.084,1.02,.065,'457668')
    box(-6.25,.625,4.86,1.52,.087,.04,'35625a',slope=.48)
def bush(x,y,z,r,c):
    egg(x,y,z,r,.81*r,r,c,'Canopy',8,5,.16)
    for j in range(7):
        a=j*2.4
        egg(x+.65*r*cos(a),y+.36*r*sin(j),z+.65*r*sin(a),r*.54,r*.53,r*.55,tint(c,rand(.8,1.3)),'Canopy',6,3,.15)
def tree(x,z,s=1,far=False):
    def pt(u,v,w):return (x+s*u,v*s,z+s*w)
    bark='70513c'
    tube(pt(0,0,0),pt(.12,2.44,-.05),.263*s,.134*s,bark,8)
    for j in range(6):
        a=j*2.41
        dx,dz=cos(a),sin(a)
        tube(pt(.072,1.25+.18*j,0),pt(1.01*dx,2.73+.155*j,1.01*dz),.119*s,.049*s,bark,6)
        if not far:tube(pt(.04,.36,0),pt(.52*dx,.018,.52*dz),.137,.035,bark,5)
    for i in range(10 if not far else 5):
        a=2.4*i
        r=rand(.81,1.32) if i<7 else rand(.1,.69)
        u,v,w=pt(cos(a)*r,3.03+.173*i,sin(a)*r)
        t=s*rand(1.02,1.4)
        c=R.choice(['5b8c41','79a23c','50834a','679542','95b543'] if not far else ['83a860','71986a','659476','518363'])
        egg(u,v,w,t,t*.82,t*.93,c,'Horizon' if far else 'Canopy',8 if not far else 6,5 if not far else 3,.19)
        if far:continue
        for j in range(16):
            ang=rand(0,6.28);q=rand(-.7,.88)
            px=u+cos(ang)*t*sqrt(1-q*q);pz=w+sin(ang)*t*sqrt(1-q*q);py=v+t*.79*q
            egg(px,py,pz,.33*s,.28*s,.36*s,tint(c,rand(.67,1.45)),'Canopy',5,3,.17)
        for j in range(170):
            ang=rand(0,6.28);q=rand(-.96,.96)
            d=rand(.82,1.04)*t
            dx,dy,dz=cos(ang)*sqrt(1-q*q),q,sin(ang)*sqrt(1-q*q)
            p=(u+dx*d,v+dy*d*.83,w+dz*d);width=.060*s
            edge=(-dz*width,.018,dx*width)
            n=norm((dx,dy+.5,dz))
            tri(add(p,edge),sub(p,edge),add(p,(dx*.098,-.068+dy*.102,dz*.092)),tint(c,rand(.64,1.61)),'Canopy',ns=[n]*3)

def flower(x,z,y,c):
    h=rand(.125,.265)
    tri((x-.009,y,z),(x+.008,y,z+.01),(x,y+h,z),'598338','Meadow',ns=[up]*3)
    a=(x,y+h,z)
    for i in range(4):
        t=2*i+8*x
        u=.094*cos(t);v=.094*sin(t)
        base=(x,y+.045,z)
        tip=(x+u,y+.109+sin(t)*.029,z+v)
        mid=(x+.53*u-.24*v,y+.095,z+.53*v+.24*u)
        tri(base,mid,tip,'729c30','Meadow',ns=[up]*3)
        tri(base,tip,(mid[0]+.48*v,mid[1]-.023,mid[2]-.48*u),'50782d','Meadow',ns=[up]*3)

    for i in range(5):
        t=1.25664*i
        p=add(a,(.043*cos(t),.018,.043*sin(t)))
        o=(-.026*sin(t),0,.026*cos(t))
        tri(sub(p,o),add(p,o),a,c,'Meadow',ns=[up]*3)
    tri((x-.008,y+h+.004,z-.006),(x+.009,y+h+.004,z-.007),(x,y+h+.005,z+.011),'efb532','Meadow',ns=[up]*3)
def flowers(x,z,y,r,count):
    for i in range(count):
        a=rand(0,6.28);d=r*sqrt(R.random())
        flower(x+d*cos(a),z+d*sin(a),y,R.choice(['fff2cc','fff7ef','ffcc3e','ed7956','ffbe27','ece5f9']))
def furniture():
    # Broad training platform. Entry face +Z, top 45 cm. Deck markings are part of its geometry.
    x,z=-4.95,-1.52
    item('DECK',x,z,2.3,1.6,.45)
    box(x,.214,z,2.248,.405,1.544,'ffffff','Wood')
    for i in range(10):
        box(x,.421,z-.72+.16*i,2.3,.058,.154,tint('d49358',rand(.78,1.2)))
    for sign in [-1,1]:
        for y in (.105,.32):
            box(x,y,z+.777*sign,2.24,.18,.032,'99613b')
            box(x+1.123*sign,y,z,.046,.18,1.56,'a77549')
        box(x+1.044*sign,.451,z,.038,.003,1.55,'ffebbc')
        for sign2 in [-1,1]:
            box(x+1.04*sign,.2,z+.755*sign2,.133,.4,.109,'35675e')
            for yy in [.11,.315]:
                tube((x+1.04*sign,yy,z+.807*sign2),(x+1.04*sign,yy,z+.816*sign2),.016,.016,'cbb393')
    for sx in [-.24,.24]:
        p=x+sx;q=z+sx*.47
        post(p,.45,q+.05,.003,.105,'ffedbf',18)
        for a in [-1.02,-.35,.35,1.02]:post(p+.157*sin(a),.45,q-.155*cos(a),.003,.04,'fff0cd')
    # Bench, picnic surface and its open underside.
    x,z=-2,-4.25
    item('BENCH',x,z,1.6,.52,.45)
    for i in range(4):box(x,.42,z-.193+i*.128,1.6,.06,.116,'bf834c')
    for i in range(3):box(x,.58+i*.121,z-.246,1.6,.096,.052,'bb7946')
    for dx in [-.59,.59]:
        for dz in [-.20,.20]:box(x+dx,.19,z+dz,.064,.38,.062,'374946')
        box(x+dx,.382,z,.07,.054,.485,'33473f');box(x+dx,.589,z-.271,.06,.55,.055,'33473f')
    x,z=6.5,2.25
    item('TABLE',x,z,2.,1.5,.75)
    for j in range(9):box(x,.725,z-.666+.1665*j,2,.05,.16,tint('be8054',rand(.8,1.16)))
    for sx in [-.84,.84]:
        for sz in [-.59,.59]:
            box(x+sx,.35,z+sz,.111,.7,.111,'754c31')
            item('LEG',x+sx,z+sz,.111,.111,.7)
    # Circular planter and herbaceous border.
    x,z=7.5,-.8
    item('PLANTER',x,z,2.,2.,.4,1.)
    post(x,0,z,.395,.922,'544331',30)
    for i in range(30):
        a=2*pi*i/30
        box(x+sin(a)*.94,.20,z+cos(a)*.94,.194,.4,.126,R.choice(['d1baa2','b69b82','dac3ac']),yaw=a)
    for i in range(21):
        t=i*2.4
        r=.15+(.72-.15)*i/20
        egg(x+r*cos(t),.458,z+r*sin(t),.19,.124,.19,'679137','Canopy',7,4,.18)
    flowers(x,z,.473,.887,250)
    item('HEDGE',5.5,-4.52,3.,.65,.76)
    for i in range(7):bush(4.33+.38*i,.37,-4.52,rand(.37,.48),R.choice(['587b30','44652e','668937']))
    # Kennel with a recessed entrance, overlapping sage roof boards and a bowl.
    x,z=-9.,1.5
    item('HOUSE',x,z,1.12,1.13,1.08)
    box(x,.36,z,1,.72,1,'ad5e3a')
    for i in range(7):box(x,.059+.1*i,z+.5,1.026,.096,.033,'d8814c')
    box(x,.211,z+.531,.465,.39,.03,'382822')
    tube((x,.407,z+.522),(x,.407,z+.549),.232,.232,'302322',20)
    for sx in [-1,1]:
        box(x+sx*.479,.375,z+.511,.052,.75,.078,'ffe1aa')
        for i in range(8):box(x+sx*.295,.862,z-.534+.153*i,.715,.053,.158,tint('28615c',rand(.88,1.22)),slope=-sx*.515)
        box(x+sx*.295,.859,z+.64,.72,.092,.061,'f6dfac',slope=-sx*.515)
    tri((x-.55,.7,z+.51),(x+.55,.7,z+.51),(x,1.03,z+.51),'c5793d')
    box(x,.74,z+.549,.45,.115,.042,'fff0d7')
    post(x+.66,0,z+.58,.122,.121,'cd5735',16,.165)
    post(x+.66,.123,z+.58,.004,.139,'6fb5c4',16)
    item('BOWL',x+.66,z+.58,.33,.33,.13,.165)
    # Lamp and planting strips.
    item('LAMP',-4.5,4.6,.24,.24,2.4,.12)
    post(-4.5,0,4.6,2.32,.053,'244536',10,.033)
    post(-4.5,0,4.6,.26,.106,'334336',10,.077)
    post(-4.5,2.16,4.6,.31,.119,'ffde94',8,.166)
    post(-4.5,2.47,4.6,.162,.228,'345354',8,.02)
    for i in range(8):
        a=i*pi/4
        tube((-4.5+.115*cos(a),2.16,4.6+.115*sin(a)),(-4.5+.17*cos(a),2.47,4.6+.17*sin(a)),.012,.012,'345354')
    for x0,z0 in [(-8.7,-4.43),(-7.0,-4.46),(-4.7,-4.51),(-9.43,-1.87),(-9.46,.27),(-9.56,3.35),(.16,-4.45),(3.36,-4.56),(9.52,1.8)]:
        bush(x0,.265,z0,.386,'719345')
        item('HEDGE',x0,z0,.97,.89,.66)
        flowers(x0+.09,z0+.27,.04,.471,34)
    for i in range(27):
        xx,zz=(-9.55,rand(-4.4,4.47)) if i%2 else (rand(-9.1,9.1),-4.68)
        if (abs(xx+2)<1.05 and zz<-4) or (abs(zz-1.5)<1.04 and xx<-8):continue
        flowers(xx,zz,0,.26,13)
def horizon():
    quad((-43,-.055,-43),(-43,-.055,43),(43,-.055,43),(43,-.055,-43),'7ba35e','Horizon')
    for i in range(68):
        a=i*2*pi/68
        x,z=sin(a)*rand(12.2,16.0),cos(a)*rand(7.5,12.)
        bush(x,.63,z,rand(1.02,1.65),R.choice(['5c8440','537546','629249','779e3a']))
        if i%2==0:tree(x*1.17,z*1.27,rand(.77,1.48),True)
    for i in range(33):
        a=2*pi*i/33
        egg(27*sin(a),-1.6,27*cos(a),rand(4,8),rand(4,10),6,R.choice(['9fba9c','83a998','80ac96']),'Horizon',8,5,.13)
    for i in range(60):
        for j in range(14):
            def point(x,z):
                a=x*2*pi/60;e=(z-2)*pi/24
                color=rgb(['eaf2da','eff7eb','e6f3ec','d5eff7','a8d9f3','8ec9ec','80bee6','75b6e0','6dacdc','6aa7da','65a5d9','62a2d6','61a0d5','60a0d4','60a0d4'][z])
                return (60*sin(a)*cos(e),60*sin(e),60*cos(a)*cos(e)),color
            a,b,c,d=[point(i+u,j+v) for u,v in [(0,0),(0,1),(1,1),(1,0)]]
            for t in [(a,b,c),(a,c,d)]:tri(*(v[0] for v in t),[v[1] for v in t],'Sky')
def layout():
    data='''// Generated with park.glb by tools/park/park_scene.py, coordinates in metres.
package com.example.virtualdogwalk.p4e7a91c2.park

object PocketPark {
    val gate = Vec(-6.25, 3.54)
    val spawn = Vec(-6.15, 1.28)
    val bounds = Rect(Vec(0.0,0.0),20.0,10.0)
    val paths = listOf(Rect(Vec(-.675,3.52),12.65,1.26),Rect(Vec(-6.25,4.575),1.5,.85))
    val fixtures = listOf(
'''
    for kind,x,z,w,d,h,r in objects:
        fmt=lambda num:str(float(round(num,4)))
        data+=f'        Fixture(Kind.{kind}, Rect(Vec({fmt(x)}, {fmt(z)}), {fmt(w)}, {fmt(d)}), {fmt(h)}, {fmt(r)}),\n'
    (KOTLIN/'PocketPark.kt').write_text(data+'    )\n    fun map() = SurfaceMap(bounds, paths, fixtures)\n}\n')
terrain();fence();furniture()
for x,z in trees:
    tree(x,z);item('TREE',x,z,.52,.52,4.,.26)
    flowers(x,z,0,.62,53)
horizon();layout()
export('park')
# One continuous surface. The stripe shares the same radius as the shell.
egg(0,0,0,.029,.029,.029,'ff6536','Garden',36,24,0,band='ffedb6')
export('ball')
