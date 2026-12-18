"""Route A: clean the AI-generated static Shiba, add armature, skin, Walk + Idle, export GLB.

Usage: Blender -b -P rig_dog_a.py -- <static.glb> <out.glb> [out.blend]

Landmarks below are in the generated model's own frame (dog faces +X, Z up, body length 1.0,
centred on its bounding box). They were read off orthographic renders of this specific
model (task 6937d91c); a regenerated model needs new landmarks.
Output frame (Blender): faces -Y (= glTF +Z), feet on z=0, origin between the four paws,
scaled so the withers are WITHERS_M high.
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
OUT_BLEND = argv[2] if len(argv) > 2 else None

WITHERS_M = 0.38
FPS = 30
WALK_FRAMES = 20          # 0.667 s per cycle
STRIDE = 0.20             # metres the paw travels on the ground per cycle
STANCE = 0.65             # fraction of the cycle a paw is on the ground
LIFT = 0.035
IDLE_FRAMES = 60

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
scene.render.fps = FPS

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
assert len(meshes) == 1, meshes
dog = meshes[0]
me = dog.data
me.transform(dog.matrix_world)
dog.parent = None
dog.matrix_world = Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o is not dog:
        bpy.data.objects.remove(o)
dog.name = "ShibaA"
me.name = "ShibaA"

# ---------- 1. remove floating fragments ----------
bm = bmesh.new(); bm.from_mesh(me)
# The generator splits vertices along UV seams; weld them so the surface is connected
# (UVs live on face corners, so they are unaffected).
n0 = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
print(f"WELD verts {n0} -> {len(bm.verts)}")
bm.verts.ensure_lookup_table()
bm.verts.index_update()
seen, islands = set(), []
for v in bm.verts:
    if v.index in seen:
        continue
    stack, comp = [v], []
    seen.add(v.index)
    while stack:
        a = stack.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen:
                seen.add(b.index); stack.append(b)
    islands.append(comp)
islands.sort(key=len, reverse=True)
total = len(bm.verts)
for i, comp in enumerate(islands):
    c = sum((v.co for v in comp), Vector()) / len(comp)
    print(f"ISLAND {i}: verts={len(comp)} centroid={tuple(round(x, 3) for x in c)}")
# Keep the main body; drop small islands that sit below the belly line (z < 0 here),
# i.e. the stray paw-like fragments. Small islands on the head (eyes etc.) are kept.
drop = []
for comp in islands[1:]:
    c = sum((v.co for v in comp), Vector()) / len(comp)
    if len(comp) < 0.05 * total and c.z < 0.0:
        drop.extend(comp)
print(f"CLEAN removed_verts={len(drop)} of {total}")
bmesh.ops.delete(bm, geom=drop, context="VERTS")
bm.to_mesh(me); bm.free()
me.validate()
me.update()

# ---------- 2. measure, then move into the output frame ----------
cos = [v.co.copy() for v in me.vertices]
zmin = min(c.z for c in cos)
# top of the back just behind the neck ruff
withers_z = max(c.z for c in cos if -0.10 < c.x < 0.05 and abs(c.y) < 0.05)
low = [c for c in cos if c.z < zmin + 0.04]
feet = {}
for key, fx, fy in (("F.L", 1, 1), ("F.R", 1, -1), ("H.L", -1, 1), ("H.R", -1, -1)):
    pts = [c for c in low if (c.x > -0.1) == (fx > 0) and (c.y > 0) == (fy > 0)]
    feet[key] = sum(pts, Vector()) / len(pts)
    print(f"FOOT {key}: n={len(pts)} centroid={tuple(round(x, 3) for x in feet[key])}")
pivot = sum(feet.values(), Vector()) / 4
pivot.z = zmin
scale = WITHERS_M / (withers_z - zmin)
print(f"MEASURE zmin={zmin:.3f} withers_z={withers_z:.3f} scale={scale:.4f} pivot={tuple(round(x, 3) for x in pivot)}")

ROT = Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1)))   # +X forward -> -Y forward
XFORM = Matrix.Diagonal((scale,) * 3 + (1,)) @ ROT.to_4x4() @ Matrix.Translation(-pivot)
me.transform(XFORM)
me.update()


def T(x, y, z):
    return XFORM @ Vector((x, y, z))


# ---------- 3. armature ----------
FY = (abs(feet["F.L"].y) + abs(feet["F.R"].y)) / 2     # lateral offset of front legs
HY = (abs(feet["H.L"].y) + abs(feet["H.R"].y)) / 2
FWX = (feet["F.L"].x + feet["F.R"].x) / 2               # paw centre, front
HWX = (feet["H.L"].x + feet["H.R"].x) / 2

# name: (head, tail, parent, connected)
B = {
    "root":   ((pivot.x, 0, zmin), (pivot.x, 0, zmin + 0.08), None, False),
    "hips":   ((-0.42, 0, 0.13), (-0.27, 0, 0.13), "root", False),
    "spine1": ((-0.27, 0, 0.13), (-0.07, 0, 0.12), "hips", True),
    "spine2": ((-0.07, 0, 0.12), (0.12, 0, 0.12), "spine1", True),
    "chest":  ((0.12, 0, 0.12), (0.24, 0, 0.16), "spine2", True),
    "neck":   ((0.24, 0, 0.16), (0.33, 0, 0.24), "chest", True),
    "head":   ((0.33, 0, 0.24), (0.49, 0, 0.21), "neck", True),
    "tail1":  ((-0.44, 0, 0.17), (-0.485, 0, 0.24), "hips", False),
    "tail2":  ((-0.485, 0, 0.24), (-0.43, 0, 0.30), "tail1", True),
    "tail3":  ((-0.43, 0, 0.30), (-0.33, 0, 0.30), "tail2", True),
    "tail4":  ((-0.33, 0, 0.30), (-0.24, 0, 0.22), "tail3", True),
}
for s, sy in ((".L", 1), (".R", -1)):
    fy, hy = sy * FY, sy * HY
    B["ear" + s] = ((0.33, sy * 0.06, 0.33), (0.36, sy * 0.075, 0.41), "head", False)
    B["scapula" + s] = ((0.16, fy, 0.13), (0.215, fy, 0.0), "chest", False)
    B["upper_arm" + s] = ((0.215, fy, 0.0), (0.172, fy, -0.11), "scapula" + s, True)
    B["forearm" + s] = ((0.172, fy, -0.11), (0.183, fy, -0.335), "upper_arm" + s, True)
    B["front_paw" + s] = ((0.183, fy, -0.335), (FWX + 0.03, fy, zmin + 0.015), "forearm" + s, True)
    B["thigh" + s] = ((-0.39, hy, 0.09), (-0.32, hy, -0.09), "hips", False)
    B["shin" + s] = ((-0.32, hy, -0.09), (-0.455, hy, -0.19), "thigh" + s, True)
    B["hock" + s] = ((-0.455, hy, -0.19), (-0.45, hy, -0.35), "shin" + s, True)
    B["hind_paw" + s] = ((-0.45, hy, -0.35), (HWX + 0.03, hy, zmin + 0.015), "hock" + s, True)
    # IK targets: same rest orientation as the paw bone so the paw can copy their rotation
    B["ik_front" + s] = (B["front_paw" + s][0], B["front_paw" + s][1], "root", False)
    B["ik_hind" + s] = (B["hind_paw" + s][0], B["hind_paw" + s][1], "root", False)
NON_DEFORM = {"root"} | {n for n in B if n.startswith("ik_")}

arm_data = bpy.data.armatures.new("ShibaA_Rig")
arm = bpy.data.objects.new("ShibaA_Rig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for name, (h, t, parent, conn) in B.items():
    eb = arm_data.edit_bones.new(name)
    eb.head, eb.tail = T(*h), T(*t)
    eb.use_deform = name not in NON_DEFORM
for name, (h, t, parent, conn) in B.items():
    if parent:
        eb = arm_data.edit_bones[name]
        eb.parent = arm_data.edit_bones[parent]
        eb.use_connect = conn
bpy.ops.object.mode_set(mode="OBJECT")

# ---------- 4. skin ----------
bpy.ops.object.select_all(action="DESELECT")
dog.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
unweighted = sum(1 for v in me.vertices if not any(g.weight > 1e-4 for g in v.groups))
print(f"SKIN groups={len(dog.vertex_groups)} unweighted_verts={unweighted} of {len(me.vertices)}")

# ---------- 5. constraints ----------
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
for b in pb:
    b.rotation_mode = "QUATERNION"
for s in (".L", ".R"):
    c = pb["forearm" + s].constraints.new("IK")
    c.target, c.subtarget, c.chain_count = arm, "ik_front" + s, 2
    c = pb["hock" + s].constraints.new("IK")
    c.target, c.subtarget, c.chain_count = arm, "ik_hind" + s, 3
    for paw, tgt in (("front_paw", "ik_front"), ("hind_paw", "ik_hind")):
        c = pb[paw + s].constraints.new("COPY_ROTATION")
        c.target, c.subtarget = arm, tgt + s
        c.target_space = c.owner_space = "WORLD"

FWD = Vector((0, -1, 0)); UP = Vector((0, 0, 1)); SIDE = Vector((1, 0, 0))   # SIDE = dog's left


def rest3(name):
    return arm_data.bones[name].matrix_local.to_3x3()


def set_loc(name, world_offset, frame):
    pb[name].location = rest3(name).inverted() @ world_offset
    pb[name].keyframe_insert("location", frame=frame)


def set_rot(name, rotations, frame):
    """rotations: list of (armature-space axis, radians), applied in order."""
    q = Quaternion()
    for axis, ang in rotations:
        q = Quaternion(axis, ang) @ q
    r = rest3(name).to_quaternion()
    pb[name].rotation_quaternion = r.inverted() @ q @ r
    pb[name].keyframe_insert("rotation_quaternion", frame=frame)


def smooth(u):
    return u * u * (3 - 2 * u)


def foot(p):
    """Phase p in [0,1) -> (forward offset, lift, toe pitch)."""
    p %= 1.0
    if p < STANCE:
        return STRIDE / 2 - STRIDE * (p / STANCE), 0.0, 0.0
    u = (p - STANCE) / (1 - STANCE)
    return -STRIDE / 2 + STRIDE * smooth(u), LIFT * math.sin(math.pi * u), math.sin(math.pi * u)


def new_action(name):
    act = bpy.data.actions.new(name)
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    return act


def reset_pose():
    for b in pb:
        b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)


def make_cyclic_linear(act):
    try:
        curves = [fc for layer in act.layers for strip in layer.strips
                  for cb in strip.channelbags for fc in cb.fcurves]
    except AttributeError:
        curves = list(act.fcurves)
    for fc in curves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


# Lateral-sequence walk: left hind, left front, right hind, right front.
PHASE = {"ik_hind.L": 0.0, "ik_front.L": 0.25, "ik_hind.R": 0.5, "ik_front.R": 0.75}

walk = new_action("Walk")
reset_pose()
for f in range(WALK_FRAMES + 1):
    t = f / WALK_FRAMES
    w = 2 * math.pi * t
    for name, ph in PHASE.items():
        fwd, lift, toe = foot(t + ph)
        set_loc(name, FWD * fwd + UP * lift, f)
        # toes drop while the paw is in the air
        set_rot(name, [(SIDE, math.radians(-28) * toe)], f)
    # body: two small bobs per cycle, hips and shoulders counter-sway
    set_loc("hips", UP * (0.004 * math.cos(2 * w)) + SIDE * (0.005 * math.sin(w)), f)
    set_rot("hips", [(UP, math.radians(4) * math.sin(w)), (FWD, math.radians(2.5) * math.sin(w))], f)
    set_rot("spine1", [(UP, math.radians(-3) * math.sin(w))], f)
    set_rot("chest", [(UP, math.radians(-4) * math.sin(w + 1.57)), (FWD, math.radians(-2) * math.sin(w + 1.57))], f)
    set_rot("neck", [(SIDE, math.radians(2.5) * math.sin(2 * w + 0.6))], f)
    set_rot("head", [(SIDE, math.radians(-2) * math.sin(2 * w + 0.6)), (UP, math.radians(2) * math.sin(w))], f)
    set_rot("tail1", [(FWD, math.radians(5) * math.sin(w))], f)
    set_rot("tail2", [(FWD, math.radians(4) * math.sin(w - 0.6))], f)
    for s, sg in ((".L", 1), (".R", -1)):
        set_rot("ear" + s, [(SIDE, math.radians(2) * math.sin(2 * w + 1.0))], f)
make_cyclic_linear(walk)

idle = new_action("Idle")
reset_pose()
for f in range(IDLE_FRAMES + 1):
    t = f / IDLE_FRAMES
    w = 2 * math.pi * t
    for name in PHASE:
        set_loc(name, Vector(), f)
        set_rot(name, [], f)
    set_loc("hips", UP * (0.0015 * math.sin(w)), f)
    set_rot("hips", [], f)
    set_rot("spine1", [], f)
    set_rot("chest", [(SIDE, math.radians(-1.2) * math.sin(w))], f)
    set_rot("neck", [(SIDE, math.radians(1.0) * math.sin(w - 0.5))], f)
    set_rot("head", [(SIDE, math.radians(1.2) * math.sin(w - 0.9)), (UP, math.radians(2.5) * math.sin(w))], f)
    set_rot("tail1", [(FWD, math.radians(9) * math.sin(3 * w))], f)
    set_rot("tail2", [(FWD, math.radians(7) * math.sin(3 * w - 0.7))], f)
    for s in (".L", ".R"):
        set_rot("ear" + s, [(SIDE, math.radians(1.5) * math.sin(2 * w))], f)
make_cyclic_linear(idle)
bpy.ops.object.mode_set(mode="OBJECT")

# One NLA track per action so the exporter writes both clips.
ad = arm.animation_data
ad.action = None
for act, n in ((walk, WALK_FRAMES), (idle, IDLE_FRAMES)):
    tr = ad.nla_tracks.new(); tr.name = act.name
    st = tr.strips.new(act.name, 0, act)
    st.name = act.name
    tr.mute = False
scene.frame_start, scene.frame_end = 0, WALK_FRAMES

if OUT_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", export_yup=True,
    export_animations=True, export_animation_mode="NLA_TRACKS",
    export_force_sampling=True, export_def_bones=True, export_skins=True,
    export_frame_range=False, export_optimize_animation_size=False,
)
print(f"EXPORTED {OUT}")
