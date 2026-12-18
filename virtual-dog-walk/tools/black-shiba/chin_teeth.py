"""Reshape only the four 14-sided canines that the E2 lip cut distorted."""
import numpy as np
import bmesh
from mathutils import Vector
def canines(detail):
    data=detail.data
    bm=bmesh.new()
    bm.from_mesh(data)
    ivory=data.materials.find('Ivory')
    layer=bm.verts.layers.deform.active
    target={v for f in bm.faces if f.material_index==ivory for v in f.verts}
    count=0
    while target:
        seed=target.pop()
        todo=[seed];island=[seed]
        while todo:
            v=todo.pop()
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in target:
                    todo.append(w)
                    island.append(w)
                    target.remove(w)
        if len(island)!=56:continue
        lower=seed[layer].get(detail.vertex_groups['Jaw'].index,0.)>.99
        sign=np.sign(seed.co.x)
        count+=1
        bmesh.ops.delete(bm,geom=island,context='VERTS')
        # x, forward, z, transverse and sagittal radii in cm, from root to cusp
        knots=([[1.176,34.188,41.735,.161,.186],[1.208,34.24,41.949,.167,.184],
                [1.264,34.287,42.119,.143,.147],[1.332,34.294,42.303,.106,.109],
                [1.374,34.26,42.426,.072,.084],[1.419,34.203,42.524,.036,.052],
                [1.433,34.159,42.558,.018,.029]] if lower else
               [[1.514,33.769,42.26,.178,.212],[1.54,33.812,42.091,.169,.192],
                [1.544,33.83,41.978,.124,.146],[1.53,33.803,41.862,.083,.095],
                [1.497,33.745,41.784,.045,.051],[1.47,33.695,41.73,.016,.024]])
        group=detail.vertex_groups['Jaw' if lower else 'Head'].index
        rings=[]
        for x,f,z,rx,ry in knots:
            ring=[]
            for a in np.arange(20)*np.pi/10:
                v=bm.verts.new(Vector((sign*x+rx*np.cos(a),-f+ry*np.sin(a),z))*.01)
                v[layer][group]=1.
                ring.append(v)
            rings.append(ring)
        faces=[]
        for a,b in zip(rings,rings[1:]):
            for i in range(len(a)):
                faces.append(bm.faces.new((a[i-1],a[i],b[i],b[i-1])))
        faces.extend([bm.faces.new(rings[0][::-1]),bm.faces.new(rings[-1])])
        for f in faces:f.material_index=ivory;f.smooth=True
        bmesh.ops.recalc_face_normals(bm,faces=faces)
    assert count==4
    bm.to_mesh(data);bm.free()
    data.update()
