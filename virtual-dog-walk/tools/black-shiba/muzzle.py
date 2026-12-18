"""Upper flews and lower dental arcade in finished head coordinates (cm)."""
from math import sin, cos, exp, pi
import numpy as np
from mathutils import Vector

def ease(x):
    t=min(1,max(0,x))
    return t*t*(3-2*t)

def flews(point,j):
    # Running under the lightly rounded whisker pads, ring vertex 18 is the
    # free lip edge. The last six vertices turn up into the roof of the mouth.
    x,y,z=point*100
    f=-y
    if f<29.28 or j<13:return point
    s=-1 if x<0 else 1
    alpha=ease((f-29.28)/2.10)
    rim=np.interp(f,[29.4,30.67,31.59,32.3,33.1,34.56,35.33,35.8,36.11],
                     [2.81,2.85,2.84,2.75,2.57,2.21,1.92,1.51,.99])
    level=np.interp(f,[29.28,30.8,31.57,32.68,33.73,34.83,35.75,36.1],
                       [41.6,41.88,42.14,42.03,41.91,41.89,41.92,42.09])
    lift=ease((f-34.36)/1.82)
    if j<18:
        # Maintain the cheek's width at the root. Add a small crease
        # just above the commissure and let the front of the pad hang down.
        a=(j-12)/6
        w=alpha*ease((a-.10)/.89)
        h=level+(1-a)*(1.92-.89*lift)
        x1=rim+.78*(1-a)+.134*sin(pi*a)
        z+=(h-z)*w
        x+=(s*x1-x)*w
    else:
        r=(j-18)/6
        x+=(s*rim*(1-r**1.39)-x)*alpha
        under=.156*ease(r*4)+.20*r
        z+=(level+under*(1-lift)+lift*(.015+.126*exp(-((r-1)/.251)**2))-z)*alpha
        f+=alpha*lift*.097*(r-.22)
    return Vector((x,-f,z))*.01

# Forward position, half-width, top of gum, bottom of chin. At the back
# the ramus meets the throat, while the lower incisors sit inside the lip.
stations=[
    (26.1,1.4,42.47,39.3),(27.74,2.11,42.79,39.25),
    (28.97,2.68,42.84,39.66),(29.94,2.86,42.71,39.72),
    (30.61,2.99,42.57,39.83),(31.13,2.84,42.41,40.06),
    (31.56,2.65,42.36,40.17),(32.1,2.43,42.26,40.41),
    (32.71,2.29,42.21,40.65),(33.39,2.15,42.13,40.72),
    (34.13,2.02,42.11,40.88),(34.77,1.91,42.12,41.02),
    (35.20,1.63,42.19,41.05),(35.47,1.27,42.23,41.10),
    (35.66,.85,42.27,41.26),(35.80,.21,42.28,41.81)]
def chin(f,w,top,bottom,count):
    row=[]
    for j in range(count):
        t=2*pi*j/count
        side=abs(sin(t))
        # Softly squared U-section with a rolled rim on either side.
        frac=.5+.5*cos(t)
        x=w*np.sign(sin(t))*side**.97*(.676+.46*frac)
        z=bottom+(top-bottom)*(.5+np.sign(cos(t))*.50*abs(cos(t))**.915)
        # Taper from the pale chin into the corner of the open mouth.
        z+=.144*side**2*ease((f-32.65)/2.30)
        x*=1-.064*ease((f-32.19)/1.68)*(1-frac)
        z+=.106*exp(-((side-.72)/.19)**2)*frac**5
        wt=frac*ease((f-31.48)/2.33)+(1-frac)*ease((f-28.34)/4.98)
        row.append(((x,f,z),wt))
    return row
