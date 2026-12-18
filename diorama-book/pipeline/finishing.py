"""Long-edition rim light, studio table and one continuous leaf across the first turn."""
import bpy
from math import sin,cos,pi
from paper import Batch,mix

def margin(s):
    if s.n not in (1,2):return
    from long_stage import pose,clamp,ramp
    leaf=Batch('35 一叶越界')
    # A creased, two-tone blade. Its central vein is a genuine fold.
    rib=[]
    for sign in (-1,1):
        seam=[];edge=[]
        for j in range(15):
            v=j/14;x=1.37*(v-.53)
            w=.302*sin(pi*v)**.83*(.91+.09*(-1)**j)
            z=.085*(1-v)*cos(pi*v)
            seam.append((x,.061*sin(pi*v),z))
            edge.append((x-.08*w,.061*sin(pi*v)+sign*w,z+w*.31))
        leaf.strip(seam,edge,lambda j:mix('8e492c' if sign>0 else 'b06837','efb764',j/16))
        for j in (3,6,9):
            leaf.rod([seam[j],edge[j+2]],[.007,.002],'f3c977',4)
        rib=seam
    leaf.rod([(-.94,0,.115)]+rib,[.016]+[.013-.0008*j for j in range(15)],'ecc179',4)
    ob=s.add(leaf)
    # Drift past the left edge before descending to the tabletop. On the next
    # page the same leaf finishes settling without jumping to a new location.
    for t in s.ticks(2):
        now=t-(22 if s.n==1 else 0)
        u=clamp((now+6.6)/7)
        out=ramp(u,0,.77)
        drop=ramp(u,.72,1)
        rock=sin(5*pi*u)*(1-drop)
        x=-16.65-10.26*out+1.15*rock
        y=-2.7-8.82*ramp(u,.04,1)+.68*sin(4*pi*u)
        z=15.31-10.96*u-4.30*drop+.27*rock
        pose(ob,t,(x,y,z),(.78*rock,.49*sin(3*pi*u),.42+5.25*u),ramp(now,-6.61,-6.23))

def table():
    # Independent of the exported geometry. Warm, narrow pores run across the desk.
    mat=bpy.data.materials.new('Walnut · long grain')
    mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.68
    coord=nt.nodes.new('ShaderNodeTexCoord')
    stretch=nt.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(2.4,43,3)
    nt.links.new(coord.outputs['Object'],stretch.inputs[0])
    grain=nt.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=5.2
    grain.inputs['Detail'].default_value=5.
    grain.inputs['Roughness'].default_value=.72
    grain.inputs['Distortion'].default_value=.38
    nt.links.new(stretch.outputs[0],grain.inputs[0])
    dye=nt.nodes.new('ShaderNodeValToRGB')
    for p,pos,c in zip(dye.color_ramp.elements,(.215,.77),[(.008,.003,.002,1),(.077,.033,.019,1)]):
        p.position=pos;p.color=c
    nt.links.new(grain.outputs['Fac'],dye.inputs[0])
    nt.links.new(dye.outputs[0],bs.inputs['Base Color'])
    return mat

def grade(s,light):
    # The first and last valley share a warm back edge and cool frontal fill.
    warm=s.n==4
    cold=s.n in (7,8)
    s.scene.world.color=(.48,.315,.185) if warm else (.143,.213,.406) if cold else (.222,.292,.439)
    light((-.38,.176,.345),6.85 if not cold else 3.85,(1,.62,.3) if not cold else (.62,.75,1),.19)
    light((.26,-.47,.45),3.34,(1,.85,.68) if warm else (.71,.805,1),.48)
    light((-.44,-.37,.29),1.48,(1,.78,.59) if not cold else (.7,.78,.98),.4)
    light((.4,.32,.44),3.68,(1,.76,.53) if warm else (.79,.83,1),.27)
