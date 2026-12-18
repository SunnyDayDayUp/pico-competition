"""Moonlit pool. Three bent falls, a low inlet, and two interlocking paper crowns."""
from long_stage import *
from layers07 import wash,distance_layers,tuft
from valley_stage import eyes

def shelf(b,x,y,z,w,d,h,hue,r):
    # Sloping shelves with an exposed cut and a much darker underside.
    n=13
    edge=[V((w*cos(tau*i/n)*r.uniform(.82,1.12),d*sin(tau*i/n)*r.uniform(.83,1.13),h*r.uniform(-.13,.13))) for i in range(n)]
    slant=r.uniform(-.23,.23)
    last=None
    for f,u,c in [(1,0,.38),(.94,.47,.78),(.81,.76,1.17),(.77,.79,1.72),(.39,.98,1.27)]:
        row=[V((x+.34*w*u,y,z+u*h))+V((a.x*f,a.y*f,(a.z+a.x*slant)*u)) for a in edge]
        row.append(row[0])
        if last:b.strip(last,row,lambda j:tone(hue,c*(.83+.22*sin(5*j))))
        last=row
    b.face(last[:-1],tone(hue,1.35))

def canopy(b,p,w,c,r):
    x,y,z=p
    for j in range(14):
        a=j*2.39996;L=w*sqrt(j/14)
        q=V((x+L*cos(a),y+.56*L*sin(a),z+.22*L*sin(3*a)-.15*L))
        d=r.uniform(.23,.45)*w
        # Fanned slips with a silvery leaf edge.
        for k in range(7):
            v=tau*k/7
            dv=V((cos(v),sin(v)*.64,.31*cos(v*2)+r.uniform(-.18,.36)))*d
            side=V((-.27*dv.y,.24*dv.x,.16*d))
            tip=q+dv
            main=tone(c,r.uniform(.51,1.55))
            b.face([q,q+.61*dv+side,tip,q+.54*dv-side],
                   [tone(main,.67),main,mix(main,'bcc9d8',.27 if k%3==0 else .045),main])

def boughs(s,r):
    wood=Batch('66 岸松 · 盘根'); leaves=Batch('92 墨叶 · 拱冠')
    for sign in (-1,1):
        def chain(points,radii,col):
            pts=[V((x*sign,y,z)) for x,y,z in points]
            if len(pts)>3:
                cuts=[(i,u) for i in range(len(pts)-1) for u in (.18,.82)]
                pts=[pts[0]]+[pts[i].lerp(pts[i+1],u) for i,u in cuts]+[pts[-1]]
                radii=[radii[0]]+[(1-u)*radii[i]+u*radii[i+1] for i,u in cuts]+[radii[-1]]
            line(wood,pts,radii,col,9)
            for f in (-.64,-.2,.44):
                q=[p+V((sign*f*w,-w*sqrt(1-f*f),w*.08)) for p,w in zip(pts,radii)]
                wood.ribbon(q,[.128*w for w in radii],tone(col,1.95 if f<0 else .58))
                if f<-.3:wood.ribbon([a+V((0,-.024,.019)) for a in q],[.031*w for w in radii],'98a4b0')
        cy=-4.3 if sign<0 else -2.2
        chain([(19,cy,3.66),(18.24,cy,6.93),(19.42,cy+.3,10.3),(18.1,cy+.6,13.8),(15.42,cy+.72,16.7),(13.3,cy,18.3),(9.21,cy,19.9),(3.07,cy+1,20.34)],
              [2.36,1.46,1.28,.99,.84,.61,.43,.1],'19273a')
        for j in range(8):
            a=r.uniform(-.73,.75)
            length=r.uniform(3.4,9.91)
            # Keep a passage around the concealed eyes.
            y1=cy-.6-j*.79
            chain([(18.57+a,cy,7.6),(18.24-1.67*a,cy-1.1,6.11),(17.2-.34*length,y1,4.91),(18.72-length,y1-.64,3.52)],
                  [.64,.46,.25,.035],'24364c')
        for j,(x,y,z,l,h) in enumerate([(18.72,cy,10.6,6.91,3.73),(18.2,cy,13.75,-4.61,4.67),(15.42,cy,16.7,7.65,.68),(13.3,cy,18.1,3.42,2.12),(9.21,cy,19.9,7.41,-.24)]):
            if sign>0 and j==0:y+=.64
            m=V((x-l*.45,y-.56,z+h*.71))
            chain([(x,y,z),m,(x-l*.69,y+.19,z+h*.76),(x-l,y,z+h)],[.62,.43,.217,.075],'203249')
            for k in range(4):
                u=.23+k*.247
                p=m.lerp(V((x-l,y,z+h)),u)
                q=p+V((r.uniform(-2.1,2.1),r.uniform(-1.1,1.4),r.uniform(.46,2.41)))
                chain([p,p.lerp(q,.5)+V((.56,0,0)),q],[.21,.153,.039],'25344b')
                canopy(leaves,(sign*q.x,q.y,q.z),r.uniform(1.47,2.67),'30465e' if k%2 else '263a55',r)
        rr=random.Random(741+sign)
        for k in range(18):
            x=(3.25+k*1.03)*sign
            z=20.4-abs(x)*.133+1.36*sin(x*.69)+1.2*cos(.51*x)
            canopy(leaves,(x,cy+rr.uniform(-1.1,2.24),z),rr.uniform(1.74,2.92),'304863' if k%3 else '233552',rr)
        for j in range(6):
            x=sign*(8.65+2.34*j);y=4.5+r.uniform(-2.18,2.15)
            line(wood,[(x,y,4.7),(x-.64*sign,y,9),(x-.3*sign,y,12),(x+sign,y,14)],[.67,.54,.29,.09],'25364d')
            for k in range(3):
                canopy(leaves,(x+r.uniform(-1.57,1.57),y,12.68+k*.86),1.89,'354d64',r)
    s.add(wood)
    leaf=s.add(leaves)
    s.flex(leaf,'Breath',lambda x,y,z:(.058*np.sin(.51*x+z),0*x,.067*np.cos(.81*x)),lambda t:sin(.69*t)*.7,True,step=8)

def lake(s,r):
    b=Batch('67 静潭 · 青墨')
    # Short, wavering strokes map reflected branches into the water plane.
    # The illustrated reflection also survives in GLB without screen-space passes.
    def color_at(x,y):
        u=(-y+4.5)/19
        X=x+(.04+.47*u)*sin(y*28+x*.46)+.23*sin(17*y+x*.64)+.19*cos(x*.33-y*69)
        w=abs(X)
        t=exp(-((X-.79*sin(y*.59))/(1.8+2.2*u))**2)
        light=(.47+.14*sin(3.4*y+x*.33)+.16*sin(y*8))*t+.24*exp(-(X/10)**2)
        c=mix('111d30','6286a8',light)
        # Mirrored tree trunks, canopy and the opening at the far end.
        bark=min(abs(w-(13.6-5.76*u+1.44*sin(u*6))),abs(w-(10.72-6.66*u+1.16*cos(u*7.4))))
        dark=clamp(.88*exp(-(bark/.81)**2)+.59*clamp((w-8+3.74*sin(y*.73+X*.5))/4)+.43*clamp((u-.73)*4))
        return mix(c,'070e1c',dark)
    last=None
    for j in range(118):
        y=-14.18+j*.164
        row=[]
        for k in range(99):
            x=-22.74+k*45.48/98
            row.append(((x,y,3.634+.006*sin(4*y+2*x)),color_at(x,y)))
        if last:
            for k in range(98):
                quad=[last[k],last[k+1],row[k+1],row[k]]
                b.face([p for p,c in quad],[c for p,c in quad])
        last=row
    lake=s.add(b);mat=s.paper.copy();mat.name='Ink · pool'
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.31
    lake.data.materials[0]=mat
    mir=Batch('89 水中倒影 · 碎银')
    for k in range(590):
        y=r.uniform(-13.95,3.42)
        x=r.uniform(-15,15)
        w=r.uniform(.15,1.97)
        c=mix(color_at(x,y),'bfcee1',r.uniform(.024,.22)*(.48+exp(-(x/4)**2)))
        mir.ribbon([(x-w*.41,y,3.65),(x,y+.037,3.65),(x+w*.59,y-.03,3.65)],[.004,r.uniform(.01,.069),.004],c,(0,0,1))
    # Mirror the branch silhouettes in broken strips submerged in the moving wash.
    shadow=random.Random(118)
    for sign in (-1,1):
        for j in range(5):
            end=shadow.uniform(1.7,7.8)
            def branch(t):
                x=sign*(14.7-(14.7-end)*t+.71*sin(t*8+j))
                y=-5.6-1.16*j-t*3.78+.27*sin(t*13+j)
                return V((x,y,3.657))
            for k in range(45):
                u=k/45; a=branch(u);b1=branch(u+.021)
                if shadow.random()>.18:
                    mir.ribbon([a,b1],[.35*(1-u)+.024,.32*(1-u)+.021],'0d192a',(0,0,1))
                if u<.49:continue
                for m in range(6):
                    x=a.x+shadow.uniform(-1.42,1.42)
                    y=a.y+shadow.uniform(-.68,.68)
                    if y<-14.1:continue
                    d=shadow.uniform(.06,.48)
                    mir.ribbon([(x-d,y,3.655),(x,y+.026,3.655),(x+d,y+.004,3.655)],[.013,shadow.uniform(.06,.18),.004],shadow.choice(['101b2c','15243a','203449']),(0,0,1))
    m=s.add(mir)
    s.flex(m,'Reflections',lambda x,y,z:(.29*np.cos(y*13),.053*np.sin(x*2),0*x),lambda t:sin(1.51*t),True,step=6)
    for j in range(3):
        ring=Batch('70 细涟漪')
        for i in range(7):
            start=i*tau/7+r.uniform(0,.17)
            u=[start+k*.042 for k in range(18)]
            ring.ribbon([(cos(a),.91*sin(a),0) for a in u],[.001+.012*sin(k*pi/17) for k in range(18)],'87a0b8' if i%2 else '4b6982',(0,0,1))
        ob=s.add(ring)
        for t in s.ticks(3):
            f=(t/9.67+j/3)%1
            pose(ob,t,(-.64,-9.27,3.668+j*.007),size=(.82+4.2*f)*ramp(f,0,.05)*(1-ramp(f,.92,1)))

def cascade(s,r):
    for j,(x,y,z,width,height) in enumerate([(0,2.18,3.63,4.88,2.11),(1.19,5.29,5.73,3.32,1.75),(-.22,8.19,7.44,2.18,1.37)]):
        b=Batch('68 叠瀑 '+str(j+1))
        shelf(b,x-.31,y+2,3.36,width*1.67,2.03,z+height-3.93,'344963',r)
        last=None
        for k in range(87):
            a=k/43-1
            top=z+height+.081*sin(a*7)+.068*cos(a*14)
            lip=y-.28+.48*sin(4.7*a+j)+.19*sin(9*a)
            p=x+a*width
            row=[]
            for u,v,h in [(0,2.64,1),(.16,.9,1),(.25,0,.98),(.39,-.47,.88),(.59,-.87,.45),(.8,-1.25,.062),(1,-1.94,.012)]:
                row.append((p+a*.56*u+.28*sin(5*u+a*3),lip+v+.15*sin(4*a+u)+.052*sin(k*3),z+(top-z)*h+.042*cos(a*41+u)))
            if last:
                white=clamp(.51+.21*sin(9*a)+.19*cos(23*a)+r.uniform(-.143,.143))
                for m,(u,v) in enumerate(zip((.08,.31,.83,.64,.23,.51),(.31,.83,.64,.23,.51,.015))):
                    c,d=[mix('304767','e2ecf4',clamp(t*white*1.38)) for t in [u,v]]
                    b.face([last[m],row[m],row[m+1],last[m+1]],[c,c,d,d])
            last=row
            if k%3==0:
                b.ribbon([V(t)+V((0,-.037,.025)) for t in row[1:6]],[.01,.033,.078,.043,.009],'c2d2e0',(0,1,1))
            if k%2:
                oval(b,V(row[-2])+V((0,-.08,.13)),.22,.17,r.uniform(.082,.204),'9db6cb',5)
        foam=random.Random(981+j)
        for i in range(165):
            a=foam.uniform(-1,1)
            p=x+a*(width+.46)
            v=y+.48*sin(4.7*a+j)+.19*sin(9*a)-1.61-foam.uniform(0,.65)
            l=foam.uniform(.08,.54)
            b.ribbon([(p-l,v,z+.028),(p,v+.041,z+.039),(p+l,v,z+.031)],[.018,.073,.004],foam.choice(['8399ae','99abc5','d6e3e8']),(0,0,1))
        s.add(b)
        for i in range(3):
            drops=Batch('69 飞沫')
            for _ in range(20):
                a=r.uniform(-.97,.97);d=x+width*a
                v=y+.48*sin(4.7*a+j)+.19*sin(9*a)-.65
                line(drops,[(d,v,z+height-.07),(d+.06,v,z+height-.28)],[.023,.007],'ecf4ff',4)
            ob=s.add(drops)
            for t in s.ticks(2):
                u=(t*1.6+i/3)%1
                pose(ob,t,(-.21*u,-.83*u,-u*u*(height-.11)),size=1)

def grove(s):
    from memories import base
    base(s,'203147')
    r=random.Random(708)
    distance_layers(s,True)
    lake(s,r)
    cascade(s,r)
    rock=Batch('65 深潭两岸');fern=Batch('88 岩隙苔草')
    for sign in (-1,1):
        for i in range(30):
            y=-12.42+i*.86
            # The inlet narrows upstream. Keep the gap at the right root clear.
            edge=13.62-7.88*ramp(y,-8,6)+1.24*cos(.56*y+sign)
            if sign>0 and -11<y<-4.2:edge+=2.4
            x=sign*(edge+3.18)
            for k in range(2):
                p=sign*(20.42+r.uniform(-1.24,.17)) if k else x
                d=r.uniform(1.2,2.45)
                h=r.uniform(.57,1.77)+ramp(y,-10,9)*(2.52+k*3.21)
                if sign==1 and -11<y<1:h*=.62
                shelf(rock,p,y,3.44,r.uniform(2.41,4.25),d,h,'273953' if i%2 else '364b61',r)
                if i%2==0:
                    for l in range(3):tuft(fern,(p-.88*sign+.61*l,y,3.4+h*.92),r.uniform(.36,.86),'47607a',r)
        for i in range(7):
            shelf(rock,sign*(12.15+i*1.54),-13.24+.49*cos(i),3.33,2.38,1.31,.33+i*.132,'273a53',r)
    s.add(rock);s.add(fern)
    boughs(s,r)
    slit=Batch('72 树根下的石隙')
    shelf(slit,13.8,-5.91,3.55,4.72,2.19,3.51,'111c2b',r)
    line(slit,[(17.72,-7.6,7.67),(15.32,-7.39,6.72),(12.58,-7.71,6.11),(10.36,-7.76,4.05)],[.89,.72,.46,.15],'1d293c',9)
    for k in range(3):
        shelf(slit,11.75+k*1.94,-8.77+.38*k,3.46,1.84,1.14,.74+.19*k,'2e435e',r)
    s.add(slit)
    g=s.group('山林深处')
    # Occlude the pair behind the near rock before it appears in the root gap.
    def visibility(t):
        cover=ramp(t,7.8,8.52)*(1-ramp(t,11.84,12.58))
        return ramp(t,1,2.22)*(1-cover)*(1-ramp(t,36,39))*(1-bell(t,19,.212))
    eyes(s,g,(0,0,0),visibility,1.06)
    s.ember.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.135
    for t in s.ticks(2):
        u=ramp(t,1,13)
        pose(g,t,(16.18-2.97*u,-1-7.26*u,8.4-2.86*u+1.36*sin(pi*u)+.44*sin(3*t)*(1-u)+.077*sin(.55*t)))
    s.cues=[[4,'穿林'],[15,'石隙'],[19,'闭眼'],[39,'归寂']];s.preview=15
