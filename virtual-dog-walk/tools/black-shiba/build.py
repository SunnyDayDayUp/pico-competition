"""Build the reference black Shiba from anatomical sections in centimetres.
Run: blender -b --factory-startup -P tools/black-shiba/build.py
The only inputs are the sections, coat masks and rig landmarks in this directory.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from math import sin, cos, pi, radians, exp
import numpy as np
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import coat
import anatomy
import eyes
import muzzle

OUT = HERE.parents[1] / "models" / "black-shiba"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
TAU = 2 * pi

# Modelling axes: lateral, forward, up. Blender metres, facing -Y.
def world(p):
    x,f,z=anatomy.coordinates(p)
    return Vector((x*.01,-f*.01,z*.01))

def material(name, rgb, rough):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Roughness"].default_value = rough
    return m

fur = material("Double coat", (.018,.016,.017), .88)
fur.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.16
lip = material("Lip leather", (.009,.004,.006), .82)
nose = material("Nose leather", (.013,.014,.018), .352)
nose.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.454
eye_axes={}
pad = material("Paw pads", (.054,.037,.039), .8)
horn = material("Smoky claw keratin", (.12,.088,.065), .48)
tongue = material("Tongue", (.248,.056,.071), .574)
iris = material("Umber iris", (.045,.021,.009), .213)
iris.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.052
whisker = material("Vibrissae", (.029,.024,.026), .78)
ridge_fur = material("Orbital folds",(.014,.015,.018),.84)
ridge_fur.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.076
toe_fur = material("Ivory toe fur", (.391,.322,.271), .94)
teeth = material("Ivory", (.275,.244,.229), .63)

bones = {}
def bone(name, head, tail, parent=None):
    bones[name] = (head,tail,parent)
    return name

def chain(names, points, parent):
    for name, a, b in zip(names,points,points[1:]):
        parent = bone(name,a,b,parent)

bone("Root",(0,0,0),(0,4,0))
axial = ["Pelvis","Spine","Chest","Neck","Nape","Head"]
chain(axial,[(0,-18,31),(0,-9,31),(0,4,31),(0,14.5,34),(0,20,39),
             (0,25,44),(0,35.6,44)],"Root")
bone("Jaw",(0,27,42),(0,38.8,40.8),"Head")
bone("Tongue",(0,32.3,40.8),(0,39,40.9),"Jaw")

def side(s): return ".L" if s == 1 else ".R"

def falloff_weights(p, names, softness):
    pos = np.asarray(p)
    values = []
    for name in names:
        a,b,_ = bones[name]
        a = np.asarray(a)
        d = np.asarray(b)-a
        # Shorten segments slightly so the joint line blends on both sides.
        t = np.clip(np.dot(pos-a,d)/np.dot(d,d), .12,.88)
        values.append(np.sum((pos-a-t*d)**2))
    dist = np.array(values)
    w = np.exp(-(dist-dist.min())/(2*softness**2))
    top = np.argsort(w)[-4:]
    return {names[i]:w[i]/sum(w[top]) for i in top if w[i]>1e-10}

verts, weights, faces, uvfaces = [],[],[],[]
def vertex(p, w):
    verts.append(world(p))
    weights.append(w)
    return len(verts)-1

def skin_face(ids, uv):
    faces.append(ids)
    uvfaces.append(uv)

# Atlas entries store ring positions so coat masks use anatomical coordinates.
atlas = {}
def loft_uv(key, points, loops, omit=None):
    rows = len(points)
    n = len(loops[0])
    atlas[key] = np.asarray(points)
    for i in range(rows-1):
        for j in range(n):
            if omit and omit(i,j): continue
            k = (j+1)%n
            ids = [loops[i][j],loops[i][k],loops[i+1][k],loops[i+1][j]]
            uv = [(j/n,i/(rows-1)),((j+1)/n,i/(rows-1)),
                  ((j+1)/n,(i+1)/(rows-1)),(j/n,(i+1)/(rows-1))]
            skin_face(ids,[coat.uv(key,*p) for p in uv])

def cap(loop,key,v):
    skin_face(loop,[coat.uv(key,j/len(loop),v) for j in range(len(loop))])

# Sagittal stations from the croup to the nasal bridge. The local transverse
# plane rotates gradually at the withers and poll. Each ring has a separate
# dorsal and ventral depth, allowing a tucked waist and a deep brisket.
profile = [
 (-24,28,1.7,3,4,2),(-23,29,5.5,6.3,8,3),(-21,29.3,7.3,7.8,9.2,3),
 (-17.5,29.8,8.4,8.1,10.1,3),(-13.8,30.0,8.1,7.6,9.6,1),
 (-10,30.1,7.2,7.1,8.7,0),(-5,30,7.2,7.1,9.1,0),(0,29.8,8.3,7.5,10.6,1),
 (5,29.9,9.0,7.7,11.3,3),(9,30.6,9.0,7.5,11.6,9),
 (13,31.6,8.6,7.0,11,20),(16.4,33,8.05,7.5,10.0,32),
 (18.9,35.5,7.64,7.78,8.6,47),(20.9,38.5,7.58,7.73,8.45,52),
 (22.5,41.2,7.54,7.13,8.05,49),(24.6,43.05,7.5,6.15,7.35,34),
 (26.6,44.1,7.7,5.75,6.55,17),(28.6,44.45,7.6,5.45,6.05,7),
 (30.4,44.55,6.95,5.05,5.3,0),(32.05,44.5,6.12,4.05,4.45,-5),
 (33.55,44.0,5.2,3.25,3.65,-8),(34.7,43.5,4.52,2.55,2.68,-9),
 (36.1,43.0,3.95,2.09,1.86,-8),(37.8,42.85,3.33,1.73,1.35,-5),
 (39.0,42.85,2.58,1.43,1.14,-3),(39.65,42.92,1.82,.98,.79,-2)]
# Insert transverse sections through the stop and whisker pads so the orbital
# cavity and the two lobes of the muzzle survive skinning and subdivision.
controls=np.asarray(profile)
def section(i,t):
    a,b=controls[i:i+2]
    m=(b-controls[i-1])*.5
    n=(controls[min(i+2,len(controls)-1)]-a)*.5
    return (2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*m+(-2*t**3+3*t*t)*b+(t**3-t*t)*n
profile=[v for i,row in enumerate(controls[:-1]) for v in
         ([row,section(i,.333),section(i,.667)] if row[0]>=24.5 else [row])]+[controls[-1]]
N=48
torso=[]; bodyrings=[]
for f,z,w,top,bottom,tilt in profile:
    loop=[]; pts=[]
    for j in range(N):
        a=TAU*j/N
        d=cos(a)*(top if cos(a)>0 else bottom)
        p=(w*sin(a),f-sin(radians(tilt))*d,z+cos(radians(tilt))*d)
        # Lateral cheek ruff and brow arch break the cone of the muzzle.
        xx,ff,zz=p
        if 20<f<29 and cos(a)<0:
            # The underside of the throat must advance continuously as it
            # turns into the jaw, even when Nape and Head are rotated.
            ff+=np.interp(f,[20,20.9,22.5,24.6,25.3,25.9,26.6,27.3,27.9,29], [0,-.32,-.85,-.52,-.27,.02,.20,.22,.13,0])*cos(a)**4
        cheek=.24*exp(-((ff-27.9)/3.6)**2-((zz-42.65)/2.9)**2)
        brow=.36*exp(-((ff-31.3)/1.7)**2-((zz-46.9)/.97)**2)
        pad_volume=.36*exp(-((ff-36.1)/1.7)**2-((zz-42.55)/1.0)**2)
        stop=-.38*exp(-((ff-33.35)/1.06)**2)*max(0,cos(a))**3
        forehead=.15*exp(-((ff-31.55)/2.15)**2)*max(0,cos(a))**2
        flews=-.50*exp(-((ff-36.2)/2.1)**2)*max(0,-cos(a))
        ruff=.22*exp(-((ff-27)/2.0)**2-((zz-41)/2.5)**2)
        p=(xx*(1+(cheek+brow+ruff)/7+pad_volume/4),ff,zz+stop+forehead+flews)
        # Recess the orbit between the zygomatic arch and the prominent brow.
        xx,ff,zz=p
        def relief(cf,cz,wf,wz):
            return exp(-((ff-cf)/wf)**2-((zz-cz)/wz)**2)
        socket=relief(32.75,46.0,1.9,1.00)
        arch=relief(31.7,44.7,2.15,.77)
        ridge=relief(31.7,47.35,1.85,.82)
        pad_mass=relief(36.85,42.55,2.47,1.25)
        sculpt=-.53*socket+.30*arch+.29*ridge+.42*pad_mass
        dorsal=max(0,cos(a))
        zz+=.37*ridge-.47*relief(33.7,46.7,1.0,1.55)*dorsal
        # Round paired flews and the central groove beneath the nose.
        zz+=(-.338*pad_mass+.22*exp(-(xx/.78)**2)*relief(38,41.7,2.1,1.5))*max(0,-cos(a))
        zz+=.21*relief(36.9,41.1,1.98,.86)*max(0,-cos(a))
        p=(xx+sculpt*sin(a),ff,zz)
        pts.append(p)
        # Jaw remains a separate hinged organ. Face and forehead track Head.
        names=axial if f<27 else ["Nape","Head"]
        mix=falloff_weights((0,f,z),names,2.25) if f<30 else {"Head":1}
        loop.append(vertex(p,mix))
        if f>19:
            pt=anatomy.cranium(verts[loop[-1]])
            verts[loop[-1]]=muzzle.flews(pt,min(j,N-j))
    if f>39.55:
        # Tuck the cap inside the nasal plane. A closed, rounded distal
        # turn prevents a flat triangular patch below the philtrum.
        for k,idx in enumerate(loop):
            v=verts[idx]; v.y+=.0016*(abs(v.x)/.015)**2
    torso.append(pts); bodyrings.append(loop)
holes=[(2,5,"Hind"),(8,11,"Fore")]
def omit(i,j):
    return any(a<=i<b and (8<=j<21 or 27<=j<40) for a,b,_ in holes)
loft_uv("body",torso,bodyrings,omit)
cap(bodyrings[0],"body",0)
cap(bodyrings[-1],"body",1)

def rim_indices(a,b,j0,j1):
    return ([(i,j0) for i in range(a,b)]+[(b,j) for j in range(j0,j1)]
            +[(i,j1) for i in range(b,a,-1)]+[(a,j) for j in range(j1,j0,-1)])

# Independently rigged, small facial and paw components. All have their own
# local deform groups even though the exported details share a mesh.
parts=[]
def mesh_part(name, pts, fs, mat, group, subdiv=0, raw=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(pts if raw else [world(p) for p in pts],[],fs)
    data.update()
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for poly in data.polygons: poly.use_smooth=True
    g=obj.vertex_groups.new(name=group)
    g.add(range(len(pts)),1,"REPLACE")
    if subdiv:
        mod=obj.modifiers.new("Smooth contours","SUBSURF");mod.levels=subdiv
    parts.append(obj)
    return obj

def oval(name,c,axes,mat,group,nu=16,nv=10):
    c=np.array(c); axes=np.asarray(axes)
    pts=[c-axes[2]]
    for k in range(1,nv):
        lat=pi*(k/nv-.5)
        for j in range(nu):
            t=TAU*j/nu
            pts.append(c+cos(lat)*(cos(t)*axes[0]+sin(t)*axes[1])+sin(lat)*axes[2])
    pts.append(c+axes[2])
    fs=[]
    for j in range(nu):
        q=(j+1)%nu
        fs.extend([(0,1+j,1+q),(len(pts)-1,len(pts)-1-nu+q,len(pts)-1-nu+j)])
        for k in range(nv-2):
            a=1+k*nu
            fs.append((a+j,a+nu+j,a+nu+q,a+q))
    return mesh_part(name,pts,fs,mat,group)

def ell(name,c,r,mat,b):
    return oval(name,c,np.diag(r),mat,b)

def line_mesh(name, points, radii, mat, group, n=8):
    pts=[];fs=[]
    path=np.array(points)
    for i,p in enumerate(path):
        axis=path[min(len(path)-1,i+1)]-path[max(0,i-1)]
        axis=axis/np.linalg.norm(axis)
        ref=(0,0,1) if abs(axis[2])<.9 else (0,1,0)
        u=np.cross(axis,ref);u/=np.linalg.norm(u); v=np.cross(axis,u)
        for j in range(n):
            t=TAU*j/n
            pts.append(p+radii[i]*(u*cos(t)+v*sin(t)))
            if i:
                a=(i-1)*n; q=(j+1)%n
                fs.append((a+j,a+q,a+n+q,a+n+j))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
    return mesh_part(name,pts,fs,mat,group)

for a,b,kind in holes:
    fore=kind=="Fore"
    centers=([(6.0,13.4,32),(6.6,14.2,29),(6.85,10.7,19.4),(6.6,12.25,5.2),
              (6.65,13.05,2.2),(6.65,16.45,1.05)] if fore else
             [(5.8,-17.7,30.8),(6.6,-12.65,18.55),(6.65,-20.65,8.4),
              (6.65,-19.15,2.5),(6.65,-15.9,1.05)])
    names=(["Scapula","UpperArm","Forearm","Carpus","FrontPaw"] if fore
           else ["Thigh","Shin","Hock","HindPaw"])
    # Successive horizontal sections sculpt the elbow, pastern, thigh and hock.
    sections=([(6.65,12.25,23.4,3.25,4.05),(6.8,10.95,20,2.5,3.05),
               (6.8,11.15,17.6,2.04,2.45),(6.72,11.7,13.7,1.73,1.95),
               (6.65,12.05,9.5,1.5,1.53),(6.62,12.15,6.4,1.36,1.43),
               (6.63,12.15,5.0,1.52,1.6),(6.65,12.6,3.6,1.46,1.64)]
              if fore else
              [(6.65,-15.4,24.1,3.9,6.0),(6.85,-13.6,20.2,3.1,4.9),
               (6.8,-13.15,17.4,2.75,3.6),(6.7,-15.65,14.2,2.26,3.55),
               (6.6,-18.4,11,1.7,2.7),(6.6,-20.35,9.0,1.5,2.1),
               (6.62,-20.7,7.9,1.46,1.55),(6.64,-20.2,6.3,1.25,1.37),
               (6.65,-19.75,4.4,1.23,1.33),(6.65,-19.4,3.35,1.37,1.5)])
    foot=13.55 if fore else -18.5
    sections += [(6.65,foot,2.6,1.97,2.38),(6.65,foot+.6,1.55,2.1,2.64),
                 (6.65,foot+.68,.6,1.99,2.48),(6.65,foot+.55,.13,1.65,2.05)]
    for s in [1,-1]:
        suffix=side(s); ns=[n+suffix for n in names]
        chain(ns,[(s*x,f,z) for x,f,z in centers],"Chest" if fore else "Pelvis")
        rim=rim_indices(a,b,8 if s==1 else 27,21 if s==1 else 40)
        real=np.array([torso[i][j] for i,j in rim])
        # Match the socket perimeter to a circular limb without twisting it.
        cx,cf,_,rx,rf=sections[0]
        angles=np.linspace(0,TAU,len(rim),endpoint=False)
        def ringxy(t): return np.stack((s*(cx+rx*np.cos(t)),cf+rf*np.sin(t)),axis=-1)
        choices=[o+d*angles for d in [-1,1] for o in angles]
        angles=min(choices,key=lambda t:np.sum((ringxy(t)-real[:,:2])**2))
        loops=[[bodyrings[i][j] for i,j in rim]]; pts=[real]
        for cx,cf,z,rx,rf in sections:
            bulge=.16*exp(-((z-(22 if fore else 21))/4.5)**2)
            row=[(s*(cx+rx*cos(t)*(1+bulge*(1 if fore else 1.7)*max(0,cos(t)))),
                  cf+rf*sin(t)*(1+.15*max(0,-sin(t))*exp(-((z-23)/5)**2)),z) for t in angles]
            pts.append(row)
            loops.append([vertex(p,falloff_weights(p,ns,1.65 if z>7 else .95)) for p in row])
        for pos,(ii,jj) in enumerate(rim):
            # Smooth the limb roots into shoulder and pelvis at their shared ring.
            idx=loops[0][pos]
            p=real[pos]
            amount=np.clip((32-p[2])/18,.07,.57)
            old=weights[idx]
            joint=ns[1 if fore else 0]
            weights[idx]={**{k:v*(1-amount) for k,v in old.items()},joint:amount}
        key=kind+suffix
        loft_uv(key,pts,loops)
        cap(loops[-1],key,1)
        # Toe ends and keratin tips follow the terminal foot joint.
        for k,dx in enumerate([-1.35,-.45,.45,1.35]):
            tip=foot+2.35+(0.47 if k in (1,2) else 0)
            c=(s*(6.65+dx),tip,.91)
            oval("Toe", (c[0],tip-.47,.94),[(.56,0,0),(0,1.29,-.17),(0,.06,.82)],toe_fur,ns[-1])
            claw0=(c[0],tip+.56,.77)
            line_mesh("Claw", [claw0,(c[0],tip+.94,.61),(c[0],tip+1.13,.35)],
                      [.205,.14,.018],horn,ns[-1])
            ell("Digital pad",(c[0],tip-.36,.30),(.46,.76,.30),pad,ns[-1])
        ell("Metapodial pad",(s*6.65,foot-.05,.30),(1.32,1.13,.30),pad,ns[-1])

# Double-curved tail follows an oblique spiral lying above one hip.
tail_path=[(0,-20.8,34.8,2.0),(.2,-22.5,37.15,2.76),(.7,-23.15,40.4,3.1),
           (1.4,-22.25,43.15,3.1),(2.15,-19.8,45.10,3.0),(2.8,-16.7,45.65,2.9),
           (3.4,-13.75,44.85,2.75),(4,-12.0,42.7,2.55),(4.65,-12.2,40.1,2.24),
           (5.3,-14.15,38.7,1.95),(5.7,-16.5,38.8,1.62),(5.8,-17.65,40.0,1.05),
           (5.8,-17.6,41.15,.25)]
# The tip turns across the right haunch. Viewed from the camera in front,
# the far side of the loop is occluded; the rear view reveals the opening.
tail_path=[(-1.27*x-.44*(f+20.8)+.127*(z-34.8),f-.09*(z-34.8)+3.78-.42*(f+20.8),
            34.8+.616*(z-34.8)-.70*min(1,max(0,(i-6)/3)),r*1.16)
           for i,(x,f,z,r) in enumerate(tail_path)]
tail_pos=np.array([r[:3] for r in tail_path])
tail_keys=[0,2,4,6,8,10,12]
tail_names=["Tail.%02d"%i for i in range(1,len(tail_keys))]
chain(tail_names,tail_pos[tail_keys],"Pelvis")
rows=[]; loops=[]
for i,(x,f,z,r) in enumerate(tail_path):
    direction=tail_pos[min(i+1,len(tail_path)-1)]-tail_pos[max(i-1,0)]
    u=np.cross(direction,[1,0,0]);u/=np.linalg.norm(u)
    v=np.cross(u,direction);v/=np.linalg.norm(v)
    row=[tail_pos[i]+r*(u*cos(TAU*j/20)+v*sin(TAU*j/20)) for j in range(20)]
    rows.append(row)
    local=tail_names[max(0,(i-2)//2):min(len(tail_names),i//2+2)]
    loops.append([vertex(p,falloff_weights(tail_pos[i],local,1.15)) for p in row])
loft_uv("tail",rows,loops)
cap(loops[0],"tail",0);cap(loops[-1],"tail",1)

# Build the ears as cupped shells; posterior fur wraps around the leading rim.
for s in [1,-1]:
    name="Ear"+side(s)
    bone(name,(s*4.7,26.4,48),(s*6.30,27.65,54.13),"Head")
    # Finished skull coordinates. A slightly swept-back outside margin,
    # sloped leading edge and asymmetric pocket form the pinna in profile.
    contour=np.array([
        (2.34,48.09),(2.36,49.73),(2.92,50.85),(4.15,51.86),
        (5.18,52.91),(6.16,53.62),(6.68,53.92),(7.21,53.85),
        (7.53,53.48),(7.65,52.58),(7.62,51.71),(7.58,50.95),
        (7.56,50.51),(7.58,50.19),(7.38,49.87),(7.25,49.53),
        (7.19,49.02),(6.86,48.19),(6.26,47.51),(5.36,47.42),
        (4.33,47.69),(3.14,47.97)])
    mid=np.array([5.74,50.68])
    rows=[];loops=[]
    # Sweep one closed surface from the back, over a rounded helix, into
    # the concha. Compress the fold towards the tip and bury its inner foot.
    sections=[(.048,-2.09),(.45,-1.79),(.79,-1.21),(.94,-.61),
              (1,-.135),(1.004,.095),(.970,.236),(.894,.277),
              (.839,.083),(.763,-.117),(.61,-.333),(.42,-.506),
              (.29,-.66),(.139,-.71),(.032,-.74)]
    for k,(sc,depth) in enumerate(sections):
        row=[];loop=[]
        for x,z in mid+sc*(contour-mid):
            outer=exp(-((x-7.08)/.68)**2)
            pocket=outer*exp(-((z-49.85)/.17)**2)
            roll=outer*exp(-((z-50.28)/.31)**2)
            cup=exp(-((x-5.39)/.92)**2-((z-49.93)/.76)**2)
            f=24.34+.341*(z-50.45)-.307*(x-5.8)
            f+=.31*exp(-((x-4.28)/1.27)**2)-.36*exp(-((x-3.15)/.72)**2)
            f+=depth*(1-.27*np.clip((z-50)/4,0,1))
            f+=.384*roll-.21*pocket-.342*cup*(k>7)
            f+=.39*outer*exp(-((z-51.55)/1.47)**2)
            if k>6:
                f+=.31*exp(-((x-6.34)/.53)**2-((z-50.75)/.38)**2)
                f-=.138*exp(-((x-5.71)/1.3)**2-((z-51.62)/.34)**2)
            f-=.34*exp(-((x-6.24)/1.7)**2-((z-48.9)/1.1)**2)
            # The base blends into the temple and barely moves under FK.
            w=muzzle.ease((z-48.39)/2.53)*muzzle.ease((x-2.71)/1.65)
            x-=.325*exp(-((z-49.0)/1.12)**2)*muzzle.ease((x-5.22)/1.76)
            row.append((s*x,f,z));loop.append(len(verts))
            verts.append(Vector((s*x,-f,z))*.01)
            weights.append({name:w,"Head":1-w})
        rows.append(row);loops.append(loop)
    loft_uv("ear"+side(s),rows,loops)
    cap(loops[0],"ear"+side(s),0);cap(loops[-1],"ear"+side(s),1)

# An independently skinned, furred mandible can open under the muzzle.
rows=[];loops=[]
for dims in muzzle.stations:
    row=[];loop=[]
    for p,w in muzzle.chin(*dims,36):
        row.append(p)
        loop.append(len(verts))
        verts.append(Vector((p[0],-p[1],p[2]))*.01)
        weights.append({"Jaw":w,"Head":1.-w})
    rows.append(row);loops.append(loop)
loft_uv("jaw",rows,loops)
cap(loops[0],"jaw",0);cap(loops[-1],"jaw",1)

def attach_skin():
    data=bpy.data.meshes.new("Anatomical quad cage")
    data.from_pydata(verts,[],faces);data.update()
    obj=bpy.data.objects.new("Coat • body, limbs, ears and tail",data)
    scene.collection.objects.link(obj);data.materials.append(fur)
    layer=data.uv_layers.new(name="Coat atlas")
    for poly,coords in zip(data.polygons,uvfaces):
        poly.use_smooth=True
        for i,uv in zip(poly.loop_indices,coords): layer.data[i].uv=uv
    groups={name:obj.vertex_groups.new(name=name) for name in bones}
    for i,w in enumerate(weights):
        top=sorted(w.items(),key=lambda kv:-kv[1])[:4]
        total=sum(v for _,v in top)
        for k,v in top:
            if v>0: groups[k].add([i],v/total,"REPLACE")
    mod=obj.modifiers.new("Contour subdivision","SUBSURF");mod.levels=2;mod.render_levels=2
    return obj

skin=attach_skin()
eyes.recess(skin)
# Fit lid rims and whisker roots onto the smoothed head, not the control cage.
from mathutils.bvhtree import BVHTree
surface=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())
def on_surface(p):
    origin=world(p)
    hit,n,_,_=surface.find_nearest(origin)
    # All face landmarks lie above the fully rotated portion of the neck.
    result=np.array(p).copy()
    for _ in range(12):
        error=hit-world(result)
        result+=np.array([error.x,-error.y,error.z])*100
    return result


# A convex nasal plane with two comma-shaped depressions, alar rims
# and a recessed central column. The upper edge rolls onto the bridge.
def nose_plane(u,v):
    a=abs(u)
    # The sides are rounded at the top and tucked in beneath the nostrils.
    width=2.061*(1-.348*v**4-.136*v**2+.057*v-.112*max(0,-v)**2)
    x=u*width
    z=43.413+1.238*v-.191*a**3+.20*a**2*(1-v)-.112*max(0,v)**3*a*a
    z+=.035*(1-v)*exp(-(u/.14)**2)-.044*max(0,-v)**3*exp(-(x/.581)**4)
    # Rounded nares open into a curved channel under a fleshy alar hood.
    dx=abs(x)-.942
    dz=z-43.315+.049*dx+.77*max(dx,0)**2
    cavity=((dx+.072*dz)/.516)**2+(dz/(.448-.093*dx))**2
    groove=.066*exp(-(x/.104)**2)*max(0,.59-v)
    f=40.216-.258*a**2-.274*v**2+.043*v-.383*a**8-.205*v**8
    f+=.128*exp(-((cavity-1.26)/.85)**2)*(.84+.63*v)-.379*exp(-cavity*1.26)-groove
    f+=.135*exp(-((dx-.41)/.36)**2-((dz-.111)/.24)**2)
    f-=.11*exp(-((z-43.09+.24*(abs(x)-1.3))/.124)**2)*np.clip((abs(x)-.92)*3,0,1)
    f-=.101*exp(-((z-43.62)/.21)**2-((abs(x)-.61)/.191)**2)
    f+=.012*sin(u*63+sin(v*18)+sin(8*v+u*4))*cos(v*72+sin(u*22)+sin(23*u-7*v))
    return (x,f,z),cavity
pts=[];fs=[];nasal_color=[]
nx,nz=64,42
for i in range(nz+1):
    for j in range(nx+1):
        u,v=2*j/nx-1,2*i/nz-1
        point,depth=nose_plane(u,v)
        pts.append(point)
        # Keep the occlusion gradient continuous through subdivision.
        occlusion=.075+.925*float(anatomy.smooth((depth-.40)/1.10))
        gray=(.015+.056*exp(-((v-.64)/.274)**2)+.021*exp(-((u-.18)/.124)**2-((v-.37)/.17)**2)) *occlusion*(.84+.26*sin(43*u+v*19)*cos(46*v+u*7)+.17*cos(u*74-v*8))
        nasal_color.append((gray,gray*1.08,gray*1.32,1.0))
        if i and j:
            q=len(pts)-1
            fs.append((q-nx-2,q-nx-1,q,q-1))
# Sweep the perimeter back into the whisker pads.
edge=list(range(nx))+[i*(nx+1)+nx for i in range(nz)]+list(range(len(pts)-1,len(pts)-nx-1,-1))+[i*(nx+1) for i in range(nz,0,-1)]
for scale,offset in [(.94,.28),(.72,.89)]:
    start=len(pts); n=len(edge)
    for j,k in enumerate(edge):
        x,f,z=pts[k]
        nasal_color.append(nasal_color[k])
        pts.append((scale*x,f-offset,43.32+(z-43.32)*scale-.27*offset*max(0,z-43.64)))
        fs.append((edge[(j+1)%n],k,start+j,start+(j+1)%n))
    edge=list(range(start,start+n))
fs.append(tuple(reversed(edge)))
rhinarium=mesh_part("Rhinarium",pts,fs,nose,"Head",1)
attribute=rhinarium.data.color_attributes.new(name="Detail pigment",type="FLOAT_COLOR",domain="POINT")
for item,color in zip(attribute.data,nasal_color):item.color=color
tree=nose.node_tree
node=tree.nodes.new("ShaderNodeVertexColor");node.layer_name=attribute.name
tree.links.new(node.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])
# Lower lip, pale chin and a narrow oral cavity leave a seam that opens with Jaw.
# Inner cheek folds stretch from the upper lip to the jaw. Their side
# walls stay inside the fur in the bind pose and frame the tongue at gape.
lining=material("Buccal lining",(.014,.006,.009),.78)
lining.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.1
# Stretch a pair of cheek walls with the gape. Keep the front of each
# fold open so the tongue can slide along the dental arcade.
sections=[(30.6,2.34,41.72,40.66),(32.8,3.09,41.83,40.75),
          (34.15,3.27,41.86,40.89),(35.5,3.01,41.92,41.02),
          (36.01,2.83,42.04,41.28),(36.38,2.74,42.11,41.49),
          (36.6,2.68,42.22,41.62)]
for s in [1,-1]:
    pts=[];fs=[];stretch=[]
    for j,(f,w,zt,zb) in enumerate(sections):
        for k in range(12):
            t=k/11
            x=s*w*(.846-.161*t-.012*sin(t*pi))
            pts.append((x,f-.93*sin(pi*t)*j/6,zt+(zb+.42-zt)*t))
            stretch.append(t)
            if j and k:
                a=len(pts)-1
                fs.append((a-13,a-12,a,a-1))
    cavity=mesh_part("Inner cheek",pts,fs,lining,"Head",2)
    jaw_group=cavity.vertex_groups.new(name="Jaw")
    for i,w in enumerate(stretch):
        cavity.vertex_groups["Head"].add([i],float(1-w),"REPLACE")
        jaw_group.add([i],float(w),"REPLACE")
ell("Oral floor",(0,35.55,41.61),(1.92,3.01,.27),lining,"Jaw")
ell("Palate",(0,35.96,41.79),(2.76,3.10,.329),lining,"Head")
# Smooth tongue with a shallow median groove and a rounded, mobile tip.
pts=[];fs=[]
for j,(f,w,z,r) in enumerate([(32,.55,41.57,.31),(33.41,1.79,41.66,.45),
          (35.5,1.75,41.74,.46),(37.3,1.52,41.83,.42),(38.06,1.46,41.89,.398),
          (38.73,1.28,41.93,.34),(39.08,.95,41.93,.233),(39.25,.58,41.93,.17),
          (39.31,.21,41.93,.062)]):
    for i in range(24):
        t=i*TAU/24
        pts.append(((1.035+.168*muzzle.ease((f-35.72)/2.78))*w*sin(t),f-.38,z+r*(cos(t)-.223*exp(-(sin(t)/.158)**2)*max(0,cos(t)))))
        if j:
            a=j*24+i;b=j*24+(i+1)%24
            fs.append((a-24,b-24,b,a))
fs.extend([tuple(range(24)),tuple(range(len(pts)-24,len(pts)))])
mesh_part("Tongue",pts,fs,tongue,"Tongue",2)
for s in [1,-1]:
    # Lower incisors and canine follow the mandible.
    for i in range(3):
        ell("Incisor",(s*(.19+.362*i),38.82-.073*i*i,41.95-.044*i),
            (.213,.155,.093),teeth,"Jaw")
    line_mesh("Lower canine",[(s*1.693,38.19,41.63),(s*1.67,38.22,41.96),
              (s*1.69,38.14,42.163),(s*1.746,37.96,42.26)],
              [.226,.191,.123,.043],teeth,"Jaw",14)
    line_mesh("Canine",[(s*2.08,37.21,41.91),(s*2.01,37.34,41.715),
              (s*1.92,37.18,41.39),(s*1.968,37.04,41.314)],
              [.256,.222,.144,.056],teeth,"Head",14)
    for i in range(3):
        f=35.47+i*.538
        x=2.12-i*.132
        line_mesh("Premolar",[(s*x,f,41.68),(s*x,f,41.54),(s*(x-.075),f-.04,41.459)],
                  [.21,.169,.059],teeth,"Head",12)
    # Lip pigment follows the folded perimeter of the upper mesh itself.
    ename="Eye"+side(s)
    eye_axes[ename]=eyes.build(s,ename,surface,mesh_part,iris,ridge_fur)
    bone(ename,*eye_axes[ename],"Head")
    # Vibrissae form several fan-shaped rows at the corner of each pad.
    for k in range(13):
        col=k%4;row=k//4
        f=35.84+col*.762+.205*sin(k*7)
        z=42.39+row*.429+.14*cos(k*1.38)
        x=np.interp(f,[35,38.8],[4.02,2.62])
        start=on_surface(np.array((s*x,f,z)))
        ell("Whisker follicle",start,(.032,.037,.034),lip,"Head")
        reach=2.94+1.11*sin(k*1.92)+row*.794
        path=[start+np.array((s*reach*t,
               (col-1.5)*.65*t-.996*t*t,(.71+.48*row+.65*sin(k*3.47))*t-(1.893+.58*sin(k*5))*t*t)) for t in np.linspace(0,1,11)]
        line_mesh("Whisker",path,np.linspace(.02,.0026,len(path)),whisker,"Head",5)
    for k in range(19):
        f=35.28+(k%6)*.66; z=42.18+(k//6)*.36+.17*sin(k*2.13)
        x=np.interp(f,[35,38.5],[4.13,2.94])
        root=on_surface(np.array((s*x,f,z)))
        ell("Whisker pore",root,(.031,.038,.035),lip,"Head")

# Align normals consistently after the mirrored patches are stitched.
def fix_normals(obj):
    import bmesh
    bm=bmesh.new();bm.from_mesh(obj.data)
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context="VERTS")
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data);bm.free();obj.data.update()

for obj in [skin]+parts: fix_normals(obj)
for obj in parts:
    if not obj.data.color_attributes.get("Detail pigment"):
        ca=obj.data.color_attributes.new(name="Detail pigment",type="FLOAT_COLOR",domain="POINT")
        ca.data.foreach_set("color",np.ones(4*len(obj.data.vertices),dtype=np.float32))
pigment=coat.paint(atlas,fur)
from fringe import add_fringe
fringe=add_fringe(skin,pigment)

rig_data=bpy.data.armatures.new("Black Shiba • FK")
rig=bpy.data.objects.new("Black Shiba • Rig",rig_data)
scene.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name,(a,b,parent) in bones.items():
    joint=rig_data.edit_bones.new(name);joint.head,joint.tail=eye_axes[name] if name in eye_axes else (world(a),world(b))
    if parent:
        joint.parent=rig_data.edit_bones[parent]
        joint.use_connect=(joint.head-joint.parent.tail).length<.00001
    joint.use_deform=name!="Root"
bpy.ops.object.mode_set(mode="OBJECT")
rig_data.display_type="STICK"
for obj in [skin,fringe]+parts:
    obj.parent=rig
    mod=obj.modifiers.new("Skin binding","ARMATURE");mod.object=rig
# Sequential FK joints are arranged in named bone collections for editing.
for b in rig_data.bones:
    n=b.name
    category=("Tail" if n.startswith("Tail.") else "Face" if n.split(".")[0] in
              ("Ear","Eye","Jaw","Tongue") else "Legs"+n[-2:] if n.endswith((".L",".R")) else "Body")
    coll=rig_data.collections.get(category) or rig_data.collections.new(category)
    coll.assign(b)

# Merge facial details by material for fewer runtime nodes/draw calls.
for mesh in parts:
    for mod in list(mesh.modifiers):
        if mod.type=="SUBSURF":
            bpy.context.view_layer.objects.active=mesh
            bpy.ops.object.modifier_apply(modifier=mod.name)
            # Subdivision of a rigid detail can round its weight above one.
            if len(mesh.vertex_groups)==1:
                mesh.vertex_groups[0].add(list(range(len(mesh.data.vertices))),1.0,"REPLACE")
            else:
                for vertex in mesh.data.vertices:
                    weights_here=[(g.group,max(0,g.weight)) for g in vertex.groups]
                    total=sum(w for _,w in weights_here)
                    for index,w in weights_here:
                        mesh.vertex_groups[index].add([vertex.index],w/total,"REPLACE")
bpy.ops.object.select_all(action="DESELECT")
for mesh in parts: mesh.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
details=bpy.context.object; details.name="Eyes, mouth, claws and whiskers"
details.data.name="Eyes, muzzle and feet"
for bound in (skin,details,fringe):
    assert not bound.data.validate(verbose=True),bound.name
bpy.ops.object.select_all(action="DESELECT")
for obj in [rig,skin,details,fringe]: obj.select_set(True)
bpy.context.view_layer.objects.active=rig
skin.modifiers["Contour subdivision"].levels=1
bpy.ops.export_scene.gltf(filepath=str(OUT/"black-shiba.glb"),export_format="GLB",
                         use_selection=True,export_apply=True,export_animations=False)

skin.modifiers["Contour subdivision"].levels=2

# Proof poses are temporary. Save the editable file in its neutral stance.
def pose_check():
    def positions():
        dg=bpy.context.evaluated_depsgraph_get()
        mesh=skin.evaluated_get(dg).data
        co=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get("co",co)
        return co.reshape(-1,3)
    rest=positions()
    for name in ["Head","Forearm.L","Shin.R","Tail.03","Ear.L"]:
        pb=rig.pose.bones[name];pb.rotation_mode="XYZ";pb.rotation_euler.x=.32
        bpy.context.view_layer.update()
        distance=np.linalg.norm(positions()-rest,axis=1)
        assert np.isfinite(distance).all() and distance.max()>.003, name
        print("Pose test",name,round(distance.max()*100,2),"cm",int((distance>.001).sum()),"vertices")
        pb.rotation_euler.x=0;bpy.context.view_layer.update()
pose_check()
from posing import add_foot_targets
add_foot_targets(rig)
from studio import make_studio, render_views, face_poses
face_poses(rig)
make_studio(scene)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
for area in bpy.context.screen.areas:
    if area.type=="VIEW_3D":
        sp=area.spaces.active;sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_distance=1.05;sp.region_3d.view_location=(0,-.06,.25)
        sp.shading.color_type="TEXTURE";sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"black-shiba.blend"))
render_views(scene,OUT)
