"""Import a GLB, print stats, and render preview views.

Usage: Blender -b -P inspect_glb.py -- <in.glb> <out_dir> [frame ...]
"""
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out_dir = argv[0], argv[1]
# optional: <ActionName> <cycle fraction> ... e.g. Walk 0 0.25 0.5 0.75
action_name = argv[2] if len(argv) > 2 else None
fracs = [float(f) for f in argv[3:]]
os.makedirs(out_dir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups or (o.type == "MESH" and not o.name.startswith("Icosphere"))]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
dg = bpy.context.evaluated_depsgraph_get()


def bounds():
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    dg.update()
    for o in meshes:
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        for v in me.vertices:
            w = eo.matrix_world @ v.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        eo.to_mesh_clear()
    return lo, hi


tris = 0
for o in meshes:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
    print(f"MESH {o.name}: verts={len(o.data.vertices)} tris={len(o.data.loop_triangles)} "
          f"mats={[m.name for m in o.data.materials]} uv={[u.name for u in o.data.uv_layers]} "
          f"vgroups={len(o.vertex_groups)}")
for img in bpy.data.images:
    print(f"IMAGE {img.name}: {img.size[0]}x{img.size[1]}")
for m in bpy.data.materials:
    if m.use_nodes:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b:
            print(f"MAT {m.name}: " + ", ".join(
                f"{k}={'tex' if b.inputs[k].is_linked else round(b.inputs[k].default_value, 3) if not hasattr(b.inputs[k].default_value, '__len__') else 'col'}"
                for k in ("Base Color", "Metallic", "Roughness", "Normal")))
for a in arms:
    print(f"ARMATURE {a.name}: bones={len(a.data.bones)}")
for act in bpy.data.actions:
    print(f"ACTION {act.name}: range={tuple(act.frame_range)}")
frames = []
if action_name:
    act = bpy.data.actions[action_name]
    for a in arms:
        a.animation_data.action = act
        for tr in a.animation_data.nla_tracks:
            tr.mute = True
    a0, a1 = act.frame_range
    frames = [a0 + (a1 - a0) * f for f in fracs]
    bpy.context.scene.frame_set(int(a0))
lo, hi = bounds()
print(f"TOTAL tris={tris}")
print(f"BOUNDS (blender Z-up) min={tuple(round(c, 3) for c in lo)} max={tuple(round(c, 3) for c in hi)} "
      f"size={tuple(round(c, 3) for c in (hi - lo))}")

# --- render ---
scene = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        pass
scene.render.resolution_x = scene.render.resolution_y = 800
scene.render.film_transparent = False
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.55, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.view_settings.view_transform = "Standard"

center = (lo + hi) / 2
radius = (hi - lo).length / 2
cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam_data.type = "ORTHO"; cam_data.ortho_scale = radius * 2.1
sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 2.5
sun = bpy.data.objects.new("sun", sun_d); scene.collection.objects.link(sun)

# glTF +Z forward == Blender -Y forward. Views named from the dog's perspective.
views = {"front": (0, -1, 0.15), "back": (0, 1, 0.15), "left": (1, 0, 0.1), "right": (-1, 0, 0.1),
         "three_quarter": (0.8, -1, 0.45), "top": (0, -0.01, 1)}


def render(tag):
    for name, d in views.items():
        d = Vector(d).normalized()
        cam.location = center + d * radius * 4
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.rotation_euler = (-(d + Vector((0.3, 0, 0.8)))).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{tag}{name}.png")
        bpy.ops.render.render(write_still=True)


if frames:
    for f in frames:
        scene.frame_set(int(f), subframe=f - int(f))
        dg.update()
        views_bak = dict(views)
        views.clear(); views.update({"side": (1, 0, 0.05), "three_quarter": views_bak["three_quarter"], "front": views_bak["front"]})
        render(f"{action_name}_{frames.index(f)}_")
        views.clear(); views.update(views_bak)
else:
    render("")
