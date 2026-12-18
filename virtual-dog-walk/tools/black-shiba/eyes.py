"""Spherical, individually pivoted eyes and fitted palpebral folds.

These dimensions are centimetres on the finished head. The socket is measured
after subdivision so changing the forehead does not scale or shear the cornea.
"""
from math import sin, cos, pi, exp, sqrt
import numpy as np
from mathutils import Vector

def ramp(x,a,b):
    u=max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)

def color_mesh(obj,colors):
    ca=obj.data.color_attributes.new(name="Detail pigment",type="FLOAT_COLOR",domain="POINT")
    # Roll off bright guard-hair tips while retaining their hue.
    rgba=np.ascontiguousarray(colors,dtype=np.float32)
    peak=rgba[:,:3].max(axis=1)
    high=peak>.43
    rgba[high,:3]*=((.43+.20*np.tanh((peak[high]-.43)/.20))/peak[high])[:,None]
    ca.data.foreach_set("color",rgba.ravel())
    tree=obj.data.materials[0].node_tree
    node=tree.nodes.get(ca.name) or tree.nodes.new("ShaderNodeVertexColor")
    node.name=ca.name
    node.layer_name=ca.name
    tree.links.new(node.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])

def recess(skin):
    # Sink the medial side of the socket beneath the nictitating fold.
    for vertex in skin.data.vertices:
        x,y,z=vertex.co*100
        dx,dy,dz=abs(x)-2.84,y+30.014,z-47.074
        if abs(dx)>2 or abs(dz)>1.6 or abs(dy)>2:continue
        u=.9152*dx+.403*dy
        d=.403*dx-.9152*dy
        drop=.316*exp(-((u+.715)/.723)**2-((dz+.33)/.54)**2-((d-.13)/.58)**2)
        # Inset the globe while preserving a raised lateral brow. The
        # aperture stays clear even during the maximum sideways glance.
        drop+=.323*exp(-((u+.01)/.98)**4-((dz-.003)/.647)**4-((d-.033)/.675)**2)
        vertex.co-=Vector((.403 if x>0 else -.403,-.9152,0))*drop*.01
    skin.data.update()
    import bpy
    bpy.context.view_layer.update()

def build(s,ename,surface,mesh_part,iris,fold):
    # Nasal and temporal axes are mirrored. Orient the visual axes towards
    # an object ahead of the muzzle, independently of the skull normals.
    n=np.array([s*.403,-.9152,0.])
    n/=np.linalg.norm(n)
    h=np.array([-s*n[1],s*n[0],0.])
    up=np.array([0.,0.,1.])
    anchor=np.array([s*2.84,-30.014,47.074])
    R=1.40
    offset=-1.203
    z0=.106
    pivot=anchor+offset*n+z0*up
    yaw=-.292
    axis=cos(yaw)*n+sin(yaw)*h
    lateral=cos(yaw)*h-sin(yaw)*n
    def pigment(theta,t):
        # The blue-grey peripheral reflection softens the transition from the
        # limbus to a very small area of warm exposed sclera at the canthus.
        radius=theta*R
        x,z=radius*cos(t),radius*sin(t)
        polar=sin(39*t+.93*sin(5*t)+radius*2.1)**2
        band=ramp(radius,.482,.575)*(1-ramp(radius,.746,.824))
        umber=band*(.69+.36*polar)*(.92-.68*sin(t))
        slate=ramp(radius,.755,.943)*(.63+.37*ramp(x,.2,.99))*(.90-.395*sin(t))
        sclera=ramp(radius,1.072,1.247)*ramp(x,.80,1.12)
        rgb=np.array([.0032,.0035,.0056])
        rgb+=np.array([.012,.011,.014])*umber
        rgb+=np.array([.046,.050,.064])*slate+np.array([.216,.183,.145])*sclera
        # Broad reflected sky, fine streaks and a pin of light below the
        # upper lid. A low roughness lobe also moves with the viewing angle.
        sky=exp(-((z+.40)/.185)**2-((x-.30)/.72)**4)
        rgb+=np.array([.013,.012,.016])*sky
        a=x-.216+s*.178
        glint=.209*exp(-(a/.049)**2-((z-.205)/.045)**2)
        glint+=.074*exp(-((a-.102*s)/.027)**2-((z-.225)/.030)**2)
        arc=z-.129-.103*x+.261*(x-.22)**2
        glint+=.081*exp(-((x-.26)/.431)**6)*(exp(-(arc/.014)**2)+.59*exp(-((arc+.071)/.022)**2))
        glint+=.081*exp(-((z-.233-.42*(x-.18))/.020)**2-((x-.32)/.167)**2)
        glint+=.048*exp(-((z+.229+.36*(x-.74))/.075)**2-((x-.75)/.26)**2)
        rgb+=glint*np.array([.85,.928,1])
        return (*rgb,1.)
    pts=[(pivot+axis*R)*.01]
    fs=[];colors=[pigment(0,0)]
    # Concentrate rings in the visible iris. Close the globe around its pole
    # for a constant silhouette under eye rotation.
    angles=np.r_[np.linspace(.018,1.19,59),np.linspace(1.29,pi-.14,13)]
    segs=96
    for i,theta in enumerate(angles):
        start=len(pts)
        for j in range(segs):
            t=2*pi*j/segs
            ray=axis*cos(theta)+(lateral*cos(t)+up*sin(t))*sin(theta)
            pts.append((pivot+ray*R)*.01)
            colors.append(pigment(theta,t))
            a=start+j;b=start+(j+1)%segs
            fs.append((0,a,b) if not i else (a-segs,a,b,b-segs))
    back=len(pts);pts.append((pivot-axis*R)*.01);colors.append(colors[-1])
    for j in range(segs):
        fs.append((back,back-segs+(j+1)%segs,back-segs+j))
    eye=mesh_part("Globe and iris",pts,fs,iris,ename,raw=True)
    color_mesh(eye,colors)
    # Continuous rim cross-section, from the inside of the sphere through
    # the wet margin and lid crease to the short-haired orbital ridge.
    def edge(t):
        a,b=cos(t),sin(t)
        x=.795*a-.026+.026*b*b
        if b>0:
            y=-.047+.138*a+.639*b*(1+.016*a)*(.966+.034*b)
        else:
            # The lower lid runs almost straight to the medial canthus
            # and curves upwards around the outermost third of the iris.
            y=-.047+.138*a+.337*b*(1+.376*a)*(1.26-.26*b*b)
        return x,y
    def project(x,y):
        p=anchor+h*x+up*y
        loc=surface.ray_cast((p+2.3*n)*.01,-n, .05)[0]
        assert loc is not None,(x,y)
        skin=(np.array(loc)*100-p)@n
        ball=offset+sqrt(max(0,R*R-x*x-(y-z0)**2))
        return p,skin,ball
    def section(t,k):
        x,y=edge(t)
        upper=sin(t)>0
        m=abs(sin(t))
        width=.42+.58*m**.64
        # Fold the medial canthus down, sweeping up into the outer corner.
        dx,dy=x,y-z0
        r=sqrt(dx*dx+dy*dy)
        delta=[0,.013,.023,.037,.058,.081,.104,.159,.233,.31,.414,.572,.773][k]
        scale=width if k<7 else width+(1-width)*(k-6)/6
        x+=dx/r*delta*scale
        y+=dy/r*delta*scale
        p,skin,ball=project(x,y)
        loft=[-.035,.019,.029,.038,.049,.043,.031,.096,.119,.072,.006,-.042,-.105][k]
        loft*=width*(1 if upper else .69)
        d=max(ball,skin)+loft
        if k==0:d=ball-.038
        if k>=8:d=max(skin+loft,ball+.038)
        return (p+d*n)*.01
    def coat_color(p,c,t,k,noise):
        # Draw the tips through the boundary of the eyebrow and the grey
        # guard hairs in the cheek coat, in the same frontal projection.
        from markings import portrait
        x,y=portrait(p*np.array([100,-100,100]))
        mix=ramp(k,4.4,8.48)
        arch=exp(-((x-80)/20)**2-((y-329-.018*(x-78)**2)/6.1)**2)
        patch=exp(-((x-94)/12)**2-((y-365+.47*(x-92))/6.5)**2)
        cheek=exp(-((x-79)/19)**2-((y-368)/6.1)**2)
        fleck=arch*.93+patch*1.53+.96*cheek
        # Break up the silvery tips with clumps of dark guard hairs.
        value=(.021+.048*noise)+fleck*(.061+.254*noise)
        gray=np.array([value*.95,value,value*1.12])
        plume=exp(-((x-52)/14)**4-((y-312)/25)**4)
        plume*=ramp(346-y,0,13)
        brown=np.array([.423,.267,.154])*(.57+.46*noise)
        fur=gray*(1-plume)+brown*plume
        return c*(1-mix)+mix*fur
    count=224
    pts=[];fs=[];colors=[]
    for k in range(13):
        for j in range(count):
            t=j*2*pi/count
            pts.append(section(t,k))
            lower=sin(t)<0
            mottling=(.5+.5*cos(86*t+1.59*k+1.7*sin(t*23)+.41*sin(67*t+3*k)))**3
            dark=[.002,.007,.012,.007,.004,.004,.003,.009,.018,.022,.018,.017,.015][k]
            c=np.array([dark,dark*.975,dark*1.06])
            if k in (1,2,3) and lower:
                c+=np.array([.056,.072,.099])*[.5,1.,.43][k-1]*(-sin(t))**.65
            if k>=7:
                c+=np.array([.039,.041,.047])*mottling*[.11,.62,1.,.73,.51,.21][k-7]
                if lower:
                    c+=np.array([.063,.067,.078])*(.66+1.26*mottling)*exp(-((cos(t)-.62)/.61)**2)
            if k>=5:c=coat_color(pts[-1],c,t,k,mottling)
            if lower and 3<=k<=7:
                c+=np.array([.072,.078,.105])*(.24+.76*mottling)*max(0,cos(t)+.2)**2
            if not lower and k in (5,6):
                c+=np.array([.014,.013,.014])*mottling
            colors.append((*c,1.))
            a=k*count+j;b=k*count+(j+1)%count
            if k:fs.append((a-count,a,b,b-count))
    # Tapered, rooted hairs break up the margin. Sweep away from the
    # inner canthus and fan laterally through the pale temporal patch.
    rng=np.random.default_rng(814+s)
    for _ in range(1936):
        t=rng.uniform(0,2*pi)
        k=rng.integers(7,12)
        alpha=rng.uniform()
        p=section(t,k)*(1-alpha)+section(t,k+1)*alpha
        along=section(t+.017,k)-section(t-.017,k)
        side=along/np.linalg.norm(along)
        along=section(t,k+1)-section(t,k-1)
        along/=np.linalg.norm(along)
        upper=sin(t)>0
        length=rng.uniform(.00091,.00235)
        taper=rng.uniform(.000046,.000116)
        comb=rng.uniform(-.28,.31)+(-.45 if upper else .45)
        end=p+length*(along+comb*side+n*.425)
        p-=.000067*n
        start=len(pts)
        pts.extend([p+side*taper,p-side*taper,end])
        fs.append((start,start+1,start+2))
        fleck=exp(-((cos(t)-(.22 if upper else .64))/.65)**2)
        v=rng.uniform(.012,.049)+(.24 if upper else .376)*rng.random()**2*fleck
        c=np.array([v*.93,v,v*1.13])
        c=.25*c+.75*coat_color(p,c,t,k,rng.random()**2)
        if upper and cos(t)<-.2:c*=1.22
        colors.extend([(*(.48*c),1.),(*(.48*c),1.),(*c,1.)])
    lids=mesh_part("Lids and tear film",pts,fs,fold,"Head",raw=True)
    color_mesh(lids,colors)
    return (Vector(pivot*.01),Vector((pivot+axis*R)*.01))
