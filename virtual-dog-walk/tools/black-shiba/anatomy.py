"""Shared centimetre-space fit for the surface, facial features and joints.

The profile and two front-quarter captures constrain nose-to-stop length,
poll height, eye-to-ear spacing and croup-to-withers distance. Smooth fields
keep transitions continuous between individually measured landmarks.
"""
import numpy as np

def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def bell(t,center,width):
    return np.exp(-((t-center)/width)**2)

def shape(points):
    x,f,z=np.moveaxis(np.asarray(points),-1,0)
    head=smooth((f-10)/15)*smooth((z-26)/15)
    snout=smooth((f-31)/9)*head
    haunch=smooth((-f-2)/12)
    ears=smooth((z-50.2)/4.1)*head
    hind=haunch*smooth((25-z)/12)
    fore=smooth((f-4)/5)*smooth((25-z)/12)
    cheek=bell(f,28.3,3.2)*bell(z,43.5,2.3)
    crown=bell(f,27,4.6)*bell(z,51.8,1.6)
    # Keep the compact hind stance of the neutral rig. In the film the dog
    # is braced asymmetrically; that spread belongs to the comparison pose.
    lateral=x*(1-.128*head+.153*ears-.018*cheek-.207*fore+.073*hind)
    forward=f-2.45*head-2.32*snout-5.11*haunch+1.06*ears
    height=z-1.03*head+.24*snout-.123*(z-45)*head+.61*crown+.12*ears
    height-=.65*bell(z,20.2,4.8)*smooth((f+6)/15)*(1-head)
    # Deepen the throat and soften the stop into the nasal bridge.
    height-=1.16*bell(f,28,4.7)*bell(z,40,2.7)
    height+=.49*bell(f,37,3.4)*bell(z,46,1.6)
    lateral*=1-.105*bell(f,32,4)*bell(z,44,2.2)
    # A softer break at the stop, an oval skull, and full lower cheeks.
    forward-=.81*bell(f,31.8,1.8)*bell(z,51.3,1.6)
    forward-=.85*bell(f,27.4,2.4)*bell(z,36.6,2.7)
    height-=.62*bell(f,36,4.6)*bell(z,41.3,2.6)
    lateral*=1-.065*bell(f,29.3,4.5)*bell(z,43,1.85)+.040*bell(f,26.5,4.2)*bell(z,48.5,2.6)
    height+=.43*bell(f,26,5.7)*bell(z,51.3,2.35)
    height+=1.22*bell(f,11.4,8.3)*smooth((z-32)/5)
    height-=.59*bell(f,12.8,7.2)*bell(z,21.7,4)
    height+=.45*bell(f,-5,13)*smooth((z-32)/5)
    # Narrow the stance while retaining width across the carpal pads.
    lateral+=.143*(x-np.sign(x)*6.65)*fore
    # Bridge the jowl into the upper neck. Keep a convex zygomatic arch
    # beneath each lid and distribute the shoulder bulk along the ribcage.
    forward+=.98*bell(f,27.6,2.5)*bell(z,37.2,2.6)
    forward-=.47*bell(f,30.7,2.8)*bell(z,50.9,1.39)
    height+=.31*snout+.17*bell(f,36,4)*bell(z,44,2.4)
    lateral*=1-.094*bell(f,14,7.6)*bell(z,22.6,6)-.062*bell(f,-15,8)*bell(z,25,6)
    lateral*=1-.074*bell(f,22.3,5.8)*bell(z,39.4,4.9)
    forward+=.58*bell(f,13,4.4)*bell(z,23.75,3.44)
    forward-=.65*bell(f,7,5.6)*bell(z,28,6)
    lateral*=1-.046*bell(f,-14.3,9)*bell(z,30,5)
    height-=.34*bell(f,12,5)*bell(z,22,3.55)
    forward+=.46*bell(f,26.8,4.7)*bell(z,38.6,2.7)
    lateral*=1-.032*bell(f,25.1,4.1)*bell(z,42.1,3)
    height+=.38*bell(f,18.2,3.9)*bell(z,44.7,4.5)
    height-=.17*bell(f,35.2,2.9)*bell(z,42,2.7)
    # Close portrait fit. Separate the width of the upper orbit from that
    # of the zygoma and whisker pads and give the forehead a shallow cleft.
    lateral*=1-.120*bell(f,33.5,2.10)*bell(z,47.79,1.85)
    lateral*=1-.144*bell(f,37.7,3.15)*bell(z,43.1,2.15)
    forward-=.24*bell(x,0,.62)*bell(z,50,2.4)*bell(f,31,2.9)
    forward-=.40*bell(f,33.3,2.8)*bell(z,47.6,1.55)
    forward+=.24*bell(f,39,2.35)*bell(z,42.6,2.1)
    height-=.58*bell(f,39,3.75)*bell(z,43.13,1.52)
    height-=.28*bell(f,36,3.8)*bell(z,44.9,1.47)
    height-=.39*crown+.56*ears
    lateral+=.031*x*ears
    height-=.15*bell(x,0,.72)*bell(z,52,1.5)
    height-=.48*bell(f,27.6,3.4)*bell(z,38.3,2.38)
    # Break before the bridge and volume above the supraorbital ridge.
    forward+=.85*bell(f,31.3,1.64)*bell(z,50.0,1.42)
    forward-=.51*bell(f,34.5,1.92)*bell(z,47.4,1.28)
    height-=.37*bell(f,35.1,1.74)*bell(z,46.3,1.18)
    height+=.33*bell(f,25.9,5)*bell(z,51.98,1.38)
    height-=.21*bell(f,39.7,2.44)*bell(z,45.25,1.17)
    lateral*=1-.057*bell(f,29.4,4.1)*bell(z,45.2,1.55)
    lateral*=1+.07*bell(f,28,3.5)*bell(z,42.15,1.64)
    forward-=.46*bell(f,27.5,3)*bell(z,38.3,2.35)
    lateral*=1+.085*bell(f,26.7,4.8)*bell(z,43.43,2.74)
    lateral*=1-.066*bell(f,27,4.6)*bell(z,46.6,2.05)
    height-=.247*bell(f,35.5,3.6)*bell(z,42.0,1.27)
    height+=.26*bell(f,38.42,1.62)*bell(z,43.03,1.07)
    forward-=.34*bell(f,33.25,1.72)*bell(z,47.73,1.22)
    # Blend cheek bulge down into the jowl rather than ending at eye height.
    lateral*=1+.019*bell(f,29,4.65)*bell(z,41.6,1.84)
    height-=.23*bell(f,29.5,4.0)*bell(z,40.0,1.72)
    height-=.30*bell(f,34.3,2.7)*bell(z,42.04,1.47)
    height-=.12*bell(f,40.1,1.76)*bell(z,43.07,.91)
    forward-=.08*bell(f,34.3,1.76)*bell(z,47.36,1.25)
    forward+=.22*bell(f,31.76,1.72)*bell(z,49.55,1.45)
    lateral*=1+.036*bell(f,27.8,4.7)*bell(z,44.13,1.33)
    height-=.155*bell(f,34.6,1.74)*bell(z,46.4,1.21)
    lateral*=1+.040*bell(f,26.7,4.55)*bell(z,44.95,1.54)
    forward+=.36*bell(f,33.68,1.52)*bell(z,47.25,1.08)
    height+=.27*bell(f,35.7,2.51)*bell(z,46.15,1.42)
    return np.stack([lateral,forward,height],axis=-1)

def coordinates(points):
    x,f,z=np.moveaxis(np.asarray(points),-1,0)
    w=np.clip((z-33)/9,0,1)*np.clip((f-16)/9,0,1)
    a=np.radians(5)*w
    snout=smooth((f-31)/8)
    df,dz=f-23,z-41
    p=np.stack([x*(1+w*(.025-.035*snout)),
                23+np.cos(a)*df-np.sin(a)*dz+1.35*w*snout,
                41+np.sin(a)*df+np.cos(a)*dz+w*(1.85-1.85*snout)],axis=-1)
    return shape(p)

def cranium(point):
    """Sculpt the dorsal muzzle, supraorbital ridge and cheeks on the skin cage.
    Leave the separate nose, mandible and globes in their own local space.
    """
    from math import exp
    from mathutils import Vector
    x,y,z=point*100
    f=-y
    if f<17 or z<35:return point
    a=abs(x)
    def g(v,mu,r):return exp(-((v-mu)/r)**2)
    # A shallow crown above a slightly wider temporal arch.
    height=.172*g(a,2.36,1.20)*g(f,25,2.64)*g(z,50.6,1.22)
    height-=.17*g(f,27.35,1.61)*g(z,50,1.4)
    width=1-.049*g(z,47.95,1.31)*g(f,26.1,3.20)
    width+=.035*g(z,44.15,2.1)*g(f,25.5,3.34)
    width-=.038*g(z,45,1.75)*g(f,33.45,2.72)
    # Build up the brow above a recessed orbital seat. Sweep the bone back
    # towards the cheek rather than stopping the ridge at the outer canthus.
    forward=.28*g(a,2.85,1.72)*g(z,48.19,.68)*g(f,29.78,1.43)
    forward+=.105*g(a,2.53,1.53)*g(z,46.16,.58)*g(f,30.31,1.22)
    forward+=.115*g(a,0,2.4)*g(z,48.65,1.0)*g(f,29.31,1.74)
    forward-=.097*g(a,2.9,1.02)*g(z,47.16,.47)*g(f,30.1,1.19)
    # The bridge slopes uninterrupted to the upper margin of the rhinarium.
    height+=g(z,45.53,1.44)*g(a,0,2.43)*(.492*g(f,35.10,1.65)+.042*g(f,32.95,2.14))
    height-=.086*g(f,30.8,.88)*g(a,0,1.45)*g(z,47.1,1.05)
    return Vector((x*width,-(f+forward),z+height))*.01

# The measurements refer to 600 px square crops of recording frames at
# 4.41, 14.20 and 14.70 s. Also used by the comparison cameras.
VIEWS={
    "side":(72.6,4.85,8.17,301,291,3.75,-4.90),
    "portrait":(-19.45,7.67,9.21,302.6,285.9,-14.5,3.18),
    "face":(-17.7,7.8,9.19,314.1,285.0,7.64,3.55),
    "back":(162.3,56,7.12,278,291,0,0),
}
def project(points,view,head_pose=False):
    p=np.asarray(points)
    az,el,scale,cx,cy,yaw,pitch=VIEWS[view]
    if head_pose:
        a,b=np.radians([yaw,pitch])
        x,y,z=np.moveaxis(p-[0,21.4,43.4],-1,0)
        xf=np.cos(a)*x-np.sin(a)*y
        yf=np.sin(a)*x+np.cos(a)*y
        p=np.stack([xf, np.cos(b)*yf-np.sin(b)*z,np.sin(b)*yf+np.cos(b)*z],axis=-1)+[0,21.4,43.4]
    a,b=np.radians([az,el])
    towards=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
    right=np.array([np.cos(a),-np.sin(a),0]);up=np.cross(right,towards)
    p=p-[0,4,27]
    factor=scale/(1-(p@towards)/210)
    return cx+factor*(p@right),cy-factor*(p@up)
