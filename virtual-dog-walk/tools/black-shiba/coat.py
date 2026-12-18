"""Paint a UV coat atlas and tangent normals from the authored surface sections."""
import numpy as np
import bpy
import markings
from pathlib import Path
import tempfile

SIZE=2048
PAD=6
# x, y, width, height in pixels (bottom-left origin).
TILES={"body":(0,0,1152,2048),"Fore.L":(1152,0,448,592),"Fore.R":(1600,0,448,592),
       "Hind.L":(1152,592,448,592),"Hind.R":(1600,592,448,592),
       "tail":(1152,1184,576,480),"jaw":(1728,1184,320,480),"ear.L":(1152,1664,448,384),"ear.R":(1600,1664,448,384)}

def uv(key,u,v):
    x,y,w,h=TILES[key]
    return ((x+PAD+u*(w-2*PAD))/SIZE,(y+PAD+v*(h-2*PAD))/SIZE)

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def step(x,mid,width):
    return smooth((x-mid)/width+.5)

def mix(a,b,t): return a+(b-a)*t[...,None]

def hash2(x,y):
    q=np.sin(x*127.1+y*311.7)*43758.5453123
    return q-np.floor(q)

def noise(x,y):
    i=np.floor(x);j=np.floor(y);a=smooth(x-i);b=smooth(y-j)
    return ((1-a)*hash2(i,j)+a*hash2(i+1,j))*(1-b)+((1-a)*hash2(i,j+1)+a*hash2(i+1,j+1))*b

def evaluate(key,u,v,rings):
    nv,nu,_=rings.shape
    t=v*(nv-1); i=np.minimum(t.astype(int),nv-2); t=t-i
    s=u*nu; j=s.astype(int)%nu; s=s-np.floor(s)
    p=(rings[i,j]*(1-s[...,None])+rings[i,(j+1)%nu]*s[...,None])*(1-t[...,None])
    p+=(rings[i+1,j]*(1-s[...,None])+rings[i+1,(j+1)%nu]*s[...,None])*t[...,None]
    x,f,z=p.transpose(2,0,1);x=np.abs(x)
    # Coarse colour masks are in centimetres. Directional noise displaces
    # mask edges and adds individual guard hairs running along the UV grain.
    width=151 if key=="body" else 67
    drift=1.3*np.sin(v*11+u*7)+.32*np.sin(v*37-u*19)
    across=u*width+drift
    fiber=noise(across*4.9+noise(across*1.5,v*72)*.9,v*(328 if key=="body" else 158))
    under=noise(across*1.4,v*(142 if key=="body" else 69))
    tip=noise(across*7.1,v*(445 if key=="body" else 98))
    fringe=.74*(fiber-.5)+.50*(under-.5)+.16*np.sin(f*2.3+z*3.5)
    black=np.array([.069,.069,.078])
    buff=np.array([.68,.54,.41])
    light=np.array([.72,.669,.601])
    col=np.zeros(p.shape)+black
    if key=="body" or key.startswith(("Fore","Hind")):
        # The low bib splits into two lobes, leaving a dark island at the sternum.
        chest=step(f,10.45,3.0)*(1-step(z+fringe,23.80+.186*(f-6)+.32*np.sin(x*1.44)+1.67*step(x,5.22,2.26),1.7))*step(z+fringe,21.45,1.32)
        chest*=(1-step(f,26,3))*(1-step(x,8.62+.085*(z-23),1.8))
        chest*=1-.99*np.exp(-(x/1.79)**4-((z-22.13)/1.86)**4)
        underbelly=(1-step(z+fringe,21.8,3))*step(-f,2,6)*.68*(1-step(x,4.5,2))
        vent=step(-f,21.4,2.8)*(1-step(z+fringe,26.5,3.5))*(1-step(x,5.6,2))
        cream=np.maximum.reduce([chest,underbelly,vent])*step(z,16.5,4)
        col=mix(col,light,cream*.93)
    if key=="body":
        painted=markings.pigment(p,fiber,under,tip)
        face=step(f,23.6,3.6)*step(z,35.2,5.2)
        col=mix(col,painted,face)
        # The seam is a ring on the lower surface of the whisker pad.
        # Continue it to the rear corner without a second painted smile.
        edge=np.minimum(u,1-u)*48
        start=step(f+fringe*.084,34.21,1.12)
        lip=step(edge+fringe*.30,17.12+.53*step(f,37,2.7),1.72)
        col=mix(col,np.array([.090,.059,.078]),lip*start*step(39.68-f,.09,.16))
        throat=step(z+fringe,36.9+.48*x,2.25)*step(f,24,3)*(1-step(z+fringe,40.7,1.75))*(1-step(x,5.2,2.6))
        col=mix(col,np.array([.48,.43,.42]),throat*.14)
        # Ruff hairs fan across the low neck; silver tipping is broken up
        # by the darker undercoat rather than forming a solid collar.
        ring=np.exp(-((z-(28.9+.24*x+.38*(22-f)))/2.05)**2)*step(f,13,6)*(1-step(f,29.5,4))
        col+=ring[...,None]*(.059+.212*step(fiber+.4*under,.75,.37))[...,None]
    elif key.startswith(("Fore","Hind")):
        rear=key.startswith("Hind")
        inner=1-step(x,6.12,1.79)
        line=(12.8 if rear else 10.46)+2.1*np.sin(f*.47)+3.25*inner
        tan=(1-step(z+fringe,line,2.8))
        # Keep a narrow black strip down the back of the carpus.
        if not rear:
            tan*=1-.80*(1-step(f,12.2,1.65))*step(z,8.4+np.sin(x*1.13),3.6)
        col=mix(col,buff,tan)
        pale=1-step(z+fringe,3.15+.71*np.sin(x*1.8)+(1.8 if rear else .7)*inner,2.65)
        inner_leg=inner*(1-step(z,20.1,4))*.76
        if rear:
            streak=step(f+fringe,-19.3+.51*(z-10),1.9)
            inner_leg=np.maximum(inner_leg,(1-step(x,6.63+2.98*streak,2.8))*(1-step(z,21,4))*.67)
            tan*=1-.81*(1-streak)*step(z,8.6,2.3)
            inner_leg*=.26+.74*streak
        else:
            inner_leg=np.maximum(inner_leg,.74*step(f,12.37,1.4)*(1-step(z,18.55,2.7))*(1-step(x,7.15,1.6)))
            inner_leg*=step(f,10.6,2.4)
            tan*=1-.88*step(x,6.42,1.65)*step(z,9.0,1.8)
        col=mix(col,light,np.maximum(pale,inner_leg))
        # Toe clefts on the forward face of the paw.
        pawf=13.55 if not rear else -18.5
        slots=np.exp(-(np.sin((x-6.65)*np.pi/.91)/.24)**2)
        col*=1-(slots*step(f,pawf+1.1,1.2)*(1-step(z,1.5,1.1))*.24)[...,None]
    elif key=="jaw":
        col=mix(col,np.array([.643,.574,.53]),np.ones_like(x)*.97)
        front=step(f,31.41,1.83)
        rim=step(np.cos(2*np.pi*u)+fringe*.29,.245-.274*step(f,34.,2.),.61)
        rim=np.maximum(rim,step(f,34.95,.91)*step(z,41.49+.13*x,.76))
        col=mix(col,np.array([.094,.061,.074]),rim*front)
        col+=(front*(.101*step(fiber,.62,.38)+.154*step(fiber,.79,.24))*step(z,40.79,.46)*(1-step(z,41.67,.67)))[...,None]
        col*=1-(.092*step(f,34.34,2.4))[...,None]
    elif key.startswith("ear"):
        # Folded helix, velvety inner wall, pale hairs and dark concha.
        bowl=step(v+fringe*.015,.547,.125)
        wall=step(v,.551,.15)
        col=mix(col,np.array([.332,.265,.233]),bowl)
        inner=np.exp(-((x-4.53)/.53)**2-((z-51.36)/1.06)**2)
        outer=np.exp(-((x-6.99)/.58)**2-((z-51.31)/1.45)**2)
        roll=np.exp(-((x-7.02)/.62)**2-((z-50.29)/.26)**2)
        pocket=np.exp(-((x-6.98)/.60)**2-((z-49.82)/.17)**2)
        cup=np.exp(-((x-5.29)/1.03)**2-((z-50.0)/.91)**2)
        deep=1-step(z+.27*fringe,49.57+.26*np.cos(1.4*x),1.65)
        col=mix(col,black,np.maximum.reduce([1.28*cup,.93*deep,pocket]).clip(0,1)*wall)
        col+=((.235*inner+.21*outer+.234*roll)*bowl)[...,None]*np.array([1.,.88,.74])
        col+=bowl[...,None]*(.109*(fiber-.5)+.079*(under-.5))[...,None]
    else:
        col+=.004*step(v,.3,.5)[...,None]
    soft=step(f,22,7)*step(z,35.6,4)
    if key.startswith("ear") or key=="jaw":soft=np.ones_like(f)
    contrast=1-.36*soft
    lightness=.978+contrast*(.125*(under-.45)+.185*(fiber-.42)+.07*(tip-.5))
    # Soft charcoal undercoat with sparse lighter individual tips.
    col=col*lightness[...,None]+(.030*step(fiber,.73,.21)*under*contrast)[...,None]
    # Fine guard hairs break up the dark mantle without broad specular sheen.
    short=noise(across*10+1.25*under,v*(510 if key=="body" else 211))
    col+=(contrast*(.036*(short-.44)+.031*(tip-.5)))[...,None]
    if key=="body":
        mantle=1-step(col.mean(axis=2),.175,.26)
        col+=(contrast*mantle*(.085*(fiber-.46)+.049*(under-.48)+.053*step(fiber,.86,.18)))[...,None]
    relief=(.65*fiber+.23*under+.12*tip-.5)*(1-.32*soft)+.5
    return np.clip(col,0,1),relief

def packed_image(name,data,noncolor):
    # OpenImageIO writes exact sRGB/normal bytes, with the correct scanline order.
    import OpenImageIO as oiio
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/(name+".png")
        writer=oiio.ImageOutput.create(str(path))
        spec=oiio.ImageSpec(SIZE,SIZE,3,oiio.UINT8)
        writer.open(str(path),spec);writer.write_image(np.ascontiguousarray(data[::-1]));writer.close()
        im=bpy.data.images.load(str(path));im.name=name
        if noncolor: im.colorspace_settings.name="Non-Color"
        im.pack();im.filepath="//"+name+".png"
        return im

def paint(atlas,mat):
    rgb=np.zeros((SIZE,SIZE,3),np.uint8)
    normals=np.zeros_like(rgb);normals[:]=[128,128,255]
    for key,(x,y,w,h) in TILES.items():
        for start in range(0,h,96):
            lo=max(0,start-1);hi=min(h,start+97)
            gy,gx=np.mgrid[lo:hi,0:w]
            u=np.clip((gx+.5-PAD)/(w-2*PAD),0,1)
            v=np.clip((gy+.5-PAD)/(h-2*PAD),0,1)
            col,relief=evaluate(key,u,v,atlas[key])
            dy,dx=np.gradient(relief)
            direction=np.stack((-dx*.87,-dy*.87,np.ones_like(dx)),axis=-1)
            direction/=np.linalg.norm(direction,axis=-1)[...,None]
            count=min(96,h-start);sl=slice(start-lo,start-lo+count)
            rgb[y+start:y+start+count,x:x+w]=(col[sl]*255+.5).astype(np.uint8)
            normals[y+start:y+start+count,x:x+w]=((direction[sl]*.5+.5)*255+.5).astype(np.uint8)
    tree=mat.node_tree;bs=tree.nodes.get("Principled BSDF")
    for title,img,dest in [("Coat pigment",rgb,"Base Color"),("Guard hair relief",normals,"Normal")]:
        node=tree.nodes.new("ShaderNodeTexImage")
        node.image=packed_image(title,img,dest=="Normal")
        node.label=title
        output=node.outputs["Color"]
        if dest=="Normal":
            normal=tree.nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value=.52
            tree.links.new(output,normal.inputs["Color"]);output=normal.outputs["Normal"]
        tree.links.new(output,bs.inputs[dest])
    return rgb
