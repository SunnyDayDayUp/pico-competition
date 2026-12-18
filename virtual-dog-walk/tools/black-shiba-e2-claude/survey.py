"""Print the structure of the E2 Blender file: objects, bones, materials, vertex groups."""
import bpy
from mathutils import Vector

for ob in bpy.data.objects:
    print("OBJ", ob.name, ob.type, "parent=", ob.parent.name if ob.parent else None,
          "loc", tuple(round(v, 3) for v in ob.location), "rot", tuple(round(v, 3) for v in ob.rotation_euler),
          "scale", tuple(round(v, 3) for v in ob.scale), "hide", ob.hide_viewport, ob.hide_render)
    if ob.type == "MESH":
        me = ob.data
        me.calc_loop_triangles()
        ws = [ob.matrix_world @ v.co for v in me.vertices]
        lo = Vector((min(v.x for v in ws), min(v.y for v in ws), min(v.z for v in ws)))
        hi = Vector((max(v.x for v in ws), max(v.y for v in ws), max(v.z for v in ws)))
        print("  verts", len(me.vertices), "tris", len(me.loop_triangles), "bounds", [round(x, 3) for x in lo], [round(x, 3) for x in hi])
        print("  materials", [m.name if m else None for m in me.materials])
        per = {}
        for p in me.polygons:
            per[p.material_index] = per.get(p.material_index, 0) + (len(p.vertices) - 2)
        print("  tris per material slot", per)
        print("  uv", [u.name for u in me.uv_layers], "colors", [(c.name, c.domain, c.data_type) for c in me.color_attributes])
        print("  attrs", [a.name for a in me.attributes if not a.is_internal])
        print("  vgroups", len(ob.vertex_groups), [g.name for g in ob.vertex_groups])
        print("  modifiers", [(m.name, m.type) for m in ob.modifiers])
        print("  shape keys", [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None)
    if ob.type == "ARMATURE":
        print("  custom props", {k: ob[k] for k in ob.keys()})
        for b in ob.data.bones:
            print("  BONE", b.name, "parent=", b.parent.name if b.parent else None, "deform", b.use_deform,
                  "head", [round(x, 3) for x in (ob.matrix_world @ b.head_local)],
                  "tail", [round(x, 3) for x in (ob.matrix_world @ b.tail_local)], "connect", b.use_connect)
        for pb in ob.pose.bones:
            if pb.constraints:
                print("  CON", pb.name, [(c.type, getattr(c, "subtarget", ""), getattr(c, "chain_count", ""), c.influence) for c in pb.constraints])
        print("  collections", [c.name for c in ob.data.collections_all])
        print("  drivers", [(d.data_path, d.driver.expression) for d in (ob.animation_data.drivers if ob.animation_data else [])])
for m in bpy.data.materials:
    print("MAT", m.name, "blend", getattr(m, "surface_render_method", None), "backface", m.use_backface_culling)
    if m.node_tree:
        for n in m.node_tree.nodes:
            extra = ""
            if n.type == "TEX_IMAGE" and n.image:
                extra = f"{n.image.name} {tuple(n.image.size)}"
            if n.type == "BSDF_PRINCIPLED":
                extra = "base=%s rough=%s metal=%s" % (tuple(round(v, 3) for v in n.inputs["Base Color"].default_value), round(n.inputs["Roughness"].default_value, 3), round(n.inputs["Metallic"].default_value, 3))
            print("   node", n.type, n.name, extra)
        for l in m.node_tree.links:
            print("   link", l.from_node.name, l.from_socket.name, "->", l.to_node.name, l.to_socket.name)
for a in bpy.data.actions:
    print("ACTION", a.name, tuple(a.frame_range))
for i in bpy.data.images:
    print("IMG", i.name, tuple(i.size), i.packed_file is not None, i.colorspace_settings.name)
print("FPS", bpy.context.scene.render.fps, "unit", bpy.context.scene.unit_settings.scale_length)
