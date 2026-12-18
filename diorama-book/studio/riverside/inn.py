"""Furnish the cutaway behind the walking lane. Y is up, positions in cm."""
import numpy as np
from math import sin,cos,pi
from random import Random

def furnish(doc,accessor):
    rng=Random(7)
    pts=[];colors=[];norms=[]
    wood='56453b';dark='372e2a';trim='786048';flax='9c9076';ivory='aba18b'
    def face(c,*vs):
        a,b,d=map(np.array,vs[:3])
        n=np.cross(b-a,d-a)
        n=n/max(np.linalg.norm(n),1e-10)
        tone=(np.array(list(bytes.fromhex(c)))/255)**2.2*rng.uniform(.92,1.06)
        for k in ([0,1,2,0,2,3] if len(vs)==4 else [0,1,2]):
            pts.append(vs[k]);norms.append(n);colors.append(tone)
    def box(x,y,z,w,h,l,c):
        a=[(x+i*w*.5,y+j*h*.5,z+k*l*.5) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
        for ids in [(4,5,7,6),(0,2,3,1),(2,6,7,3),(0,1,5,4),(0,4,6,2),(1,3,7,5)]:
            face(c,*(a[i] for i in ids))
    def turn(x,y,z,profile,c):
        for (u,r),(v,s) in zip(profile,profile[1:]):
            for i in range(12):
                def at(a,h,b):return x+b*cos(a*pi/6),y+h,z+b*sin(a*pi/6)
                face(c,at(i,u,r),at(i,v,s),at(i+1,v,s),at(i+1,u,r))
    def emit(name,light=False):
        mat=dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(roughnessFactor=.93,metallicFactor=0))
        if light:mat['emissiveFactor']=[1,.52,.13]
        doc['materials'].append(mat)
        attrs=dict(POSITION=accessor(np.array(pts)*.01),NORMAL=accessor(norms),COLOR_0=accessor(colors))
        doc['meshes'].append(dict(primitives=[dict(attributes=attrs,material=len(doc['materials'])-1)]))
        doc['scenes'][0]['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(dict(name=name,mesh=len(doc['meshes'])-1))
        pts.clear();norms.clear();colors.clear()
    # Lime plaster and woodwork, preserving the moonlit lattice on the left.
    # Worn earthen plaster with fine cracks and exposed lath.
    box(-10.1,8.42,-1.38,6.95,8.9,.16,'8c7c65')
    for h in (4.35,11.84,12.55):box(-14.3,h,-1.18,15.9,.26,.28,dark)
    for x in (-21.76,-13.45,-7.1):box(x,8.53,-1.15,.27,9.2,.29,wood)
    for x,y,r in [(-12.3,7.8,.81),(-8.45,5.13,.74),(-10.8,11.3,.57),(-7.82,9,.48)]:
        for j in range(13):
            a,b=j*2*pi/13,(j+1)*2*pi/13
            face('70614f',(x,y,-1.28),(x+r*cos(a),y+r*1.4*sin(a),-1.28),(x+r*cos(b),y+r*1.4*sin(b),-1.28))
        for j in range(-3,4):box(x,y+j*r*.32,-1.24,r*(1.75-.085*j*j),.055,.045,'504338')
    for x,y in [(-11.4,11.7),(-9.2,8.5),(-7.9,11.7),(-12.55,7.8)]:
        for j in range(9):
            u,v=x+rng.uniform(-.28,.28),y-rng.uniform(.15,.43)
            face('453d37',(x,y,-1.22),(x+.024,y,-1.22),(u+.015,v,-1.22),(u,v,-1.22))
            x,y=u,v
    # A small rough board bench and a straw-bound earthenware jar.
    for x in (-12.58,-10.57):
        for z in (-.48,.68):box(x,4.72,z,.16,1.58,.17,dark)
    for i in range(4):box(-11.55,5.53,-.55+i*.43,2.54,.17,.412,wood)
    turn(-11.68,5.62,.19,[(0,.35),(.44,.59),(.84,.52),(1,.27),(1.13,.32),(1.19,.27),(1.1,.18)],'635346')
    for y in (.38,.46,.54):turn(-11.68,5.62,.19,[(y,.6),(y+.04,.61)],'9b845c')
    box(-9.23,10.4,-.99,2.61,.18,.31,wood)
    for x in (-9.76,-8.72):
        box(x,9.62,-.77,.065,1.6,.07,flax)
        for k in range(21):
            h=rng.uniform(.35,1.82)
            turn(x+rng.uniform(-.25,.25)*h,10.1-h,-.7+rng.uniform(-.14,.18),[(-.42,.01),(-.14,.11),(.35,.01)],rng.choice(['707349','767041','87653e','585f40']))
        box(x,9.91,-.62,.32,.12,.16,flax)
    emit('71 旧墙与木凳')
    # A free-standing linen curtain at the head of the unchanged V0.8 bed.
    box(-17.36,11.62,4.05,9.05,.12,.12,trim)
    for i in range(38):
        def linen(k,u):
            return (-21.8+(1.88-u*.86)*k/38,11.58-u*(7.18+.15*sin(k*.6)+.17*cos(k*2.71)),4.04+.14*cos(k*.95)+.25*sin(u*pi))
        for j in range(14):
            face("6a675b" if (9<i<23 and 7<j<11) or (23<i<33 and 2<j<5) else flax if i%7 else ivory,linen(i,j/14),linen(i,(j+1)/14),linen(i+1,(j+1)/14),linen(i+1,j/14))
    box(-21.25,6.73,4.19,1.45,.21,.17,trim)
    emit('71 床侧布帘')
    # Lamp table to the left of the shoes.
    for x in [-21.93,-19.48]:
        for z in [5.41,7.02]:box(x,4.73,z,.16,1.66,.16,dark)
    for k in range(5):
        box(-20.71,5.58,5.39+.4*k,2.95+rng.uniform(-.08,.08),.24,.392,wood if k%2 else trim)
        for j in range(5):
            box(-20.71+rng.uniform(-.55,.55),5.702,5.24+.4*k+.05*j,rng.uniform(.34,1.56),.005,.011,dark)
    turn(-21.18,5.71,5.94,[(0,.31),(.39,.49),(.68,.32),(.78,.15),(.89,.24),(.91,.05)],'70442a')
    turn(-20.02,5.71,6.58,[(0,.22),(.3,.42),(.35,.41),(.2,.28),(.2,0)],'ae814c')

    emit('71 灯案与陶碗')
    turn(-21.18,6.61,5.94,[(0,.1),(.23,.17),(.62,.02)],'ffe7aa')
    emit('71 油灯火芯',True)
