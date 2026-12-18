"""Build 黑柴E2-claude: a headset-ready, animated version of the E2 black Shiba.

Run on the copied E2 project (the original under models/black-shiba/e2 is never touched):

    Blender -b models/black-shiba-e2-claude/source/shiba-e2.blend --python-exit-code 1 \
        -P tools/black-shiba-e2-claude/build_runtime.py

What it does
  1. Decimates the coat and the eye/mouth detail meshes.
  2. Keeps a fraction of the guard hairs, makes them wider, and colours them from the
     coat texture (UV lookup) instead of vertex colours.
  3. Shrinks the three 4K textures.
  4. Adds foot controls and keys three looping clips: Walk, Idle, Pant.
  5. Saves shiba-e2-claude.blend and exports shiba-e2-claude.glb.

Blender frame: Z up, the dog faces -Y, its left side is +X. The GLB faces glTF +Z.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "models", "black-shiba-e2-claude"))
OUT_BLEND = os.path.join(OUT_DIR, "shiba-e2-claude.blend")
OUT_GLB = os.path.join(OUT_DIR, "shiba-e2-claude.glb")

# ---- budgets -------------------------------------------------------------------------
COAT_RATIO = 0.17                      # 202,888 -> ~34,500 triangles
DETAIL_RATIO = {"Buccal lining": 0.4, "Tongue": 0.25, "Ivory": 0.6,
                "Umber iris": 0.08, "Orbital folds": 0.25, "Vibrissae": 1.0}
HAIR_KEEP = 14000                      # of 139,951 single-triangle hairs
HAIR_WIDEN, HAIR_LENGTHEN = 2.6, 1.2
TEXTURE_SIZE = {"Sable coat.png": 2048, "texture_normal": 2048,
                "texture_metallic-texture_roughness": 1024}

# ---- animation -----------------------------------------------------------------------
FPS = 30
WALK_FRAMES, IDLE_FRAMES, PANT_FRAMES = 18, 90, 60
HALF_STRIDE = 0.085                    # paw travel on the ground is 2 x this
DUTY = 0.62                            # share of the cycle a paw is on the ground
WALK_SPEED = 2 * HALF_STRIDE / DUTY / (WALK_FRAMES / FPS)   # m/s the app should move the dog
BODY_DROP = 0.012                      # the walk carries the body a little lower
FRONT_LIFT, HIND_LIFT = 0.045, 0.035

random.seed(7)
np.random.seed(7)
scene = bpy.context.scene
arm = bpy.data.objects["Black Shiba • Rig"]
coat = bpy.data.objects["Coat • E2"]
detail = bpy.data.objects["Eyes, mouth and whiskers • E2"]
hair = bpy.data.objects["Guard hairs • head, ruff, mantle and tail"]


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def decimate(ob, ratio):
    if ratio >= 1.0:
        return
    activate(ob)
    mod = ob.modifiers.new("Reduce", "DECIMATE")
    mod.ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)


# ======================================================================================
# 1. Guard hairs (done first: the UV lookup wants the full-resolution coat)
# ======================================================================================
cme = coat.data
cme.calc_loop_triangles()
cverts = [v.co.copy() for v in cme.vertices]
ctris = [tuple(t.vertices) for t in cme.loop_triangles]
cloops = [tuple(t.loops) for t in cme.loop_triangles]
cuv = cme.uv_layers["UVMap"].data
bvh = BVHTree.FromPolygons(cverts, ctris)

hme = hair.data
n_hair = len(hme.polygons)
assert all(len(p.vertices) == 3 for p in hme.polygons[:100])
pos = np.empty(len(hme.vertices) * 3, dtype=np.float32)
hme.vertices.foreach_get("co", pos)
pos = pos.reshape(-1, 3)
tri = np.empty(len(hme.loops), dtype=np.int32)
hme.loops.foreach_get("vertex_index", tri)
tri = tri.reshape(-1, 3)
P = pos[tri]                                                   # (hairs, 3, 3)
edge = np.stack([np.linalg.norm(P[:, (i + 1) % 3] - P[:, (i + 2) % 3], axis=1) for i in range(3)], axis=1)
tip_i = edge.argmin(axis=1)                                    # the tip is opposite the shortest edge
rows = np.arange(n_hair)
tip = P[rows, tip_i]
base_a, base_b = P[rows, (tip_i + 1) % 3], P[rows, (tip_i + 2) % 3]
root = (base_a + base_b) / 2
length = np.linalg.norm(tip - root, axis=1)

# Long hairs make the silhouette, so they are more likely to stay.
prob = length / length.sum()
keep = np.zeros(n_hair, dtype=bool)
keep[np.random.choice(n_hair, size=HAIR_KEEP, replace=False, p=prob)] = True

new = P.copy()
new[rows, tip_i] = root + (tip - root) * HAIR_LENGTHEN
new[rows, (tip_i + 1) % 3] = root + (base_a - root) * HAIR_WIDEN
new[rows, (tip_i + 2) % 3] = root + (base_b - root) * HAIR_WIDEN
pos[tri.reshape(-1)] = new.reshape(-1, 3)
hme.vertices.foreach_set("co", pos.reshape(-1))

# Colour each hair from the coat texture under its root.
uvs = np.zeros((n_hair, 2), dtype=np.float32)
for i in np.nonzero(keep)[0]:
    p = Vector(root[i].tolist())
    hit, _n, fi, _d = bvh.find_nearest(p)
    a, b, c = ctris[fi]
    w = poly_3d_calc([cverts[a], cverts[b], cverts[c]], hit)
    la, lb, lc = cloops[fi]
    uv = cuv[la].uv * w[0] + cuv[lb].uv * w[1] + cuv[lc].uv * w[2]
    uvs[i] = (uv.x, uv.y)
layer = hme.uv_layers.new(name="UVMap")
layer.data.foreach_set("uv", np.repeat(uvs, 3, axis=0).reshape(-1))

# Remember the hand-set normals (they follow the skin), drop the unwanted hairs, restore.
normals = np.empty(len(hme.loops) * 3, dtype=np.float32)
hme.corner_normals.foreach_get("vector", normals)
normals = normals.reshape(-1, 3)[np.repeat(keep, 3)]

bm = bmesh.new()
bm.from_mesh(hme)
bm.faces.ensure_lookup_table()
doomed = set()
for f in bm.faces:
    if not keep[f.index]:
        doomed.update(f.verts)
bmesh.ops.delete(bm, geom=list(doomed), context="VERTS")
bm.to_mesh(hme)
bm.free()
assert len(hme.polygons) == HAIR_KEEP and len(hme.loops) == len(normals)
hme.normals_split_custom_set([tuple(n) for n in normals.tolist()])
for name in [c.name for c in hme.color_attributes]:
    hme.color_attributes.remove(hme.color_attributes[name])

coat_image = bpy.data.images["Sable coat.png"]
hair_mat = bpy.data.materials.new("Guard hair • textured")
hair_mat.use_nodes = True
hair_mat.use_backface_culling = False
nt = hair_mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = coat_image
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.89
hme.materials.clear()
hme.materials.append(hair_mat)
print(f"HAIR kept {len(hme.polygons)} of {n_hair}")

# ======================================================================================
# 2. Coat and face details
# ======================================================================================
before = tri_count(coat)
decimate(coat, COAT_RATIO)
print(f"COAT {before} -> {tri_count(coat)} triangles")

before = tri_count(detail)
detail_name = detail.name
activate(detail)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="MATERIAL")
bpy.ops.object.mode_set(mode="OBJECT")
parts = [o for o in bpy.data.objects if o.type == "MESH" and o not in (coat, hair)]
for part in parts:
    mat = part.data.materials[part.data.polygons[0].material_index].name
    n0 = tri_count(part)
    decimate(part, DETAIL_RATIO[mat])
    print(f"  DETAIL {mat}: {n0} -> {tri_count(part)}")
bpy.ops.object.select_all(action="DESELECT")
for part in parts:
    part.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
detail = bpy.context.view_layer.objects.active
detail.name = detail_name
print(f"DETAIL {before} -> {tri_count(detail)} triangles")

# ======================================================================================
# 3. Textures
# ======================================================================================
for name, size in TEXTURE_SIZE.items():
    img = bpy.data.images[name]
    img.scale(size, size)
    img.pack()
    print(f"TEXTURE {name} -> {size}")

# ======================================================================================
# 4. Rig controls
# ======================================================================================
# Read the hand-made "Relaxed pant" pose before touching the rig.
ad = arm.animation_data or arm.animation_data_create()
pant_pose = {}
src = bpy.data.actions.get("Relaxed pant")
if src:
    ad.action = src
    try:
        ad.action_slot = src.slots[0]
    except Exception:
        pass
    scene.frame_set(1)
    bpy.context.view_layer.update()
    for b in arm.pose.bones:
        loc, rot, _s = b.matrix_basis.decompose()
        if loc.length > 1e-6 or rot.angle > 1e-5:
            pant_pose[b.name] = (loc.copy(), rot.copy())
    ad.action = None
print("PANT POSE bones:", {k: round(math.degrees(v[1].angle), 1) for k, v in pant_pose.items()})

for d in list(ad.drivers):
    ad.drivers.remove(d)

# A foot control per leg: a free copy of the wrist / hock bone. The leg reaches for it and
# the wrist / hock copies its rotation, so paws stay level however the leg swings.
LEGS = {"Front": ("Forearm", "Carpus"), "Hind": ("Shin", "Hock")}
activate(arm)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for leg, (_ik_bone, foot_bone) in LEGS.items():
    for s in (".L", ".R"):
        srcb = eb[foot_bone + s]
        fb = eb.new(f"Foot.{leg}{s}")
        fb.head, fb.tail, fb.roll = srcb.head.copy(), srcb.tail.copy(), srcb.roll
        fb.parent = eb["Root"]
        fb.use_deform = False
eb["Root"].use_deform = True           # keep a single root joint in the export
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
for b in pb:
    b.rotation_mode = "QUATERNION"
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)
for leg, (ik_bone, foot_bone) in LEGS.items():
    for s in (".L", ".R"):
        for c in list(pb[ik_bone + s].constraints):
            pb[ik_bone + s].constraints.remove(c)
        c = pb[ik_bone + s].constraints.new("IK")
        c.target, c.subtarget, c.chain_count = arm, f"Foot.{leg}{s}", 2
        c = pb[foot_bone + s].constraints.new("COPY_ROTATION")
        c.target, c.subtarget = arm, f"Foot.{leg}{s}"
        c.target_space = c.owner_space = "WORLD"

FWD, UP, SIDE = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))   # SIDE = dog's left
IDENT = Quaternion()


def rest3(name):
    return arm.data.bones[name].matrix_local.to_3x3()


def set_loc(name, offset, frame):
    """offset is in armature space."""
    pb[name].location = rest3(name).inverted() @ offset
    pb[name].keyframe_insert("location", frame=frame)


def set_rot(name, rotations, frame, local=None):
    """rotations: (armature-space axis, radians) pairs applied in order, on top of an
    optional bone-local quaternion."""
    q = Quaternion()
    for axis, ang in rotations:
        q = Quaternion(axis, ang) @ q
    r = rest3(name).to_quaternion()
    out = r.inverted() @ q @ r
    if local is not None:
        out = out @ local
    pb[name].rotation_quaternion = out
    pb[name].keyframe_insert("rotation_quaternion", frame=frame)


def set_scale(name, xyz, frame):
    pb[name].scale = xyz
    pb[name].keyframe_insert("scale", frame=frame)


def smooth(u):
    return u * u * (3 - 2 * u)


def new_action(name):
    for b in pb:
        b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)
    act = bpy.data.actions.new(name)
    ad.action = act
    return act


def linear(act):
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"


FEET = ("Foot.Hind.L", "Foot.Front.L", "Foot.Hind.R", "Foot.Front.R")
# Front paws rest slightly behind the shoulder; centring them under it keeps the reach even.
FOOT_BIAS = {"Front": 0.02, "Hind": 0.0}


def rest_feet(frame):
    for name in FEET:
        set_loc(name, Vector(), frame)
        set_rot(name, [], frame)


# ---- Walk: lateral sequence (left hind, left front, right hind, right front) -----------
PHASE = {"Foot.Hind.L": 0.0, "Foot.Front.L": 0.25, "Foot.Hind.R": 0.5, "Foot.Front.R": 0.75}


def foot_path(p, lift_height):
    """Cycle phase -> (forward offset, lift, toe-down pitch in 0..1)."""
    p %= 1.0
    if p < DUTY:
        return HALF_STRIDE - 2 * HALF_STRIDE * (p / DUTY), 0.0, 0.0
    u = (p - DUTY) / (1 - DUTY)
    lift = lift_height * math.sin(math.pi * u) ** 0.8
    fold = math.sin(math.pi * min(1.0, u / 0.75)) * (1 - 0.35 * u)   # paw folds early in the swing
    return -HALF_STRIDE + 2 * HALF_STRIDE * smooth(u), lift, fold


walk = new_action("Walk")
for f in range(WALK_FRAMES + 1):
    t = f / WALK_FRAMES
    w = 2 * math.pi * t
    for name, ph in PHASE.items():
        front = "Front" in name
        fwd, lift, fold = foot_path(t + ph, FRONT_LIFT if front else HIND_LIFT)
        set_loc(name, FWD * (fwd + FOOT_BIAS["Front" if front else "Hind"]) + UP * lift, f)
        set_rot(name, [(SIDE, math.radians(48 if front else 30) * fold)], f)
        if front:   # the shoulder blade slides with the leg
            s = name[-2:]
            set_loc("Scapula" + s, FWD * (0.016 * fwd / HALF_STRIDE) + UP * (0.004 * fold), f)
    set_loc("Pelvis", UP * (-BODY_DROP + 0.003 * math.cos(2 * w + 0.4)) + SIDE * (0.004 * math.sin(w)), f)
    set_rot("Pelvis", [(UP, math.radians(3.0) * math.sin(w)), (FWD, math.radians(2.2) * math.sin(w))], f)
    set_rot("Spine", [(UP, math.radians(-3.0) * math.sin(w))], f)
    set_rot("Chest", [(UP, math.radians(-2.5) * math.sin(w + 1.57)), (FWD, math.radians(-2.0) * math.sin(w + 1.57)),
                      (SIDE, math.radians(0.8) * math.sin(2 * w))], f)
    set_rot("Neck", [(SIDE, math.radians(2.0) * math.sin(2 * w + 0.6)), (UP, math.radians(1.5) * math.sin(w + 1.57))], f)
    set_rot("Nape", [(SIDE, math.radians(1.0) * math.sin(2 * w + 0.9))], f)
    set_rot("Head", [(SIDE, math.radians(-2.6) * math.sin(2 * w + 0.7)), (UP, math.radians(1.5) * math.sin(w))], f)
    for i, amp in enumerate((5.0, 4.0, 3.0, 2.0)):
        set_rot(f"Tail.0{i + 1}", [(FWD, math.radians(amp) * math.sin(w - 0.5 * i))], f)
    for s in (".L", ".R"):
        set_rot("Ear" + s, [(SIDE, math.radians(2.0) * math.sin(2 * w + 1.2))], f)
linear(walk)

# ---- Idle: standing, breathing, a slow look and one ear flick -----------------------------
idle = new_action("Idle")
for f in range(IDLE_FRAMES + 1):
    t = f / IDLE_FRAMES
    w = 2 * math.pi * t
    breath = math.sin(2 * w)                                   # two breaths per loop
    rest_feet(f)
    set_loc("Pelvis", UP * (0.0012 * breath), f)
    set_rot("Pelvis", [], f)
    set_scale("Spine", (1 + 0.012 * breath, 1, 1 + 0.012 * breath), f)
    set_scale("Chest", (1 + 0.010 * breath, 1, 1 + 0.010 * breath), f)
    set_rot("Chest", [(SIDE, math.radians(-0.8) * breath)], f)
    set_rot("Neck", [(SIDE, math.radians(0.8) * math.sin(2 * w - 0.5)), (UP, math.radians(3.0) * math.sin(w))], f)
    set_rot("Head", [(SIDE, math.radians(1.0) * math.sin(2 * w - 0.9)), (UP, math.radians(4.0) * math.sin(w)),
                     (FWD, math.radians(2.0) * math.sin(w + 0.8))], f)
    for i, amp in enumerate((6.0, 5.0, 3.0)):
        set_rot(f"Tail.0{i + 1}", [(FWD, math.radians(amp) * math.sin(2 * w - 0.6 * i))], f)
    flick = math.exp(-((t - 0.62) / 0.025) ** 2)               # a quick twitch of the left ear
    set_rot("Ear.L", [(SIDE, math.radians(1.2) * breath - math.radians(14) * flick)], f)
    set_rot("Ear.R", [(SIDE, math.radians(1.2) * breath)], f)
linear(idle)

# ---- Pant: happy, mouth open, tongue out, tail wagging ---------------------------------
def blend(name, k):
    """Bone-local share k of the hand-made 'Relaxed pant' pose."""
    if name not in pant_pose:
        return Vector(), IDENT.copy()
    loc, rot = pant_pose[name]
    return loc * k, IDENT.slerp(rot, k)


pant = new_action("Pant")
PANT_BEATS, WAG_BEATS = 8, 5
for f in range(PANT_FRAMES + 1):
    t = f / PANT_FRAMES
    w = 2 * math.pi * t
    puff = math.sin(PANT_BEATS * w)
    wag = math.sin(WAG_BEATS * w)
    rest_feet(f)
    set_loc("Pelvis", UP * (0.001 * puff) + SIDE * (0.003 * wag), f)
    set_rot("Pelvis", [(UP, math.radians(1.6) * wag)], f)
    set_rot("Spine", [(UP, math.radians(-1.6) * wag)], f)
    set_scale("Spine", (1 + 0.010 * puff, 1, 1 + 0.010 * puff), f)
    set_scale("Chest", (1 + 0.008 * puff, 1, 1 + 0.008 * puff), f)
    for name in pant_pose:
        if name in ("Jaw", "Tongue") or name not in pb:
            continue
        loc, rot = blend(name, 1.0)
        pb[name].location = loc
        pb[name].keyframe_insert("location", frame=f)
        extra = [(UP, math.radians(1.5) * math.sin(w))] if name == "Head" else []
        set_rot(name, extra, f, local=rot)
    for name, k in (("Jaw", 0.86 + 0.14 * puff), ("Tongue", 0.9 + 0.1 * math.sin(PANT_BEATS * w - 0.8))):
        loc, rot = blend(name, k)
        pb[name].location = loc
        pb[name].keyframe_insert("location", frame=f)
        set_rot(name, [], f, local=rot)
    for i, amp in enumerate((16.0, 12.0, 8.0, 5.0)):
        set_rot(f"Tail.0{i + 1}", [(FWD, math.radians(amp) * math.sin(WAG_BEATS * w - 0.5 * i))], f)
    for s in (".L", ".R"):
        set_rot("Ear" + s, [(SIDE, math.radians(-4.0) + math.radians(1.0) * puff)], f)
linear(pant)

bpy.ops.object.mode_set(mode="OBJECT")
ad.action = None
for b in pb:
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)
for act in (walk, idle, pant):
    track = ad.nla_tracks.new()
    track.name = act.name
    track.strips.new(act.name, 0, act).name = act.name
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, IDLE_FRAMES
arm["walk_speed_m_per_s"] = round(WALK_SPEED, 3)

# ======================================================================================
# 5. Save and export
# ======================================================================================
arm.name, coat.name = "Black Shiba E2-claude • Rig", "Coat • E2-claude"
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.object.select_all(action="DESELECT")
for ob in (arm, coat, detail, hair):
    ob.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB, export_format="GLB", export_yup=True, use_selection=True,
    export_animations=True, export_animation_mode="NLA_TRACKS",
    export_force_sampling=True, export_def_bones=True, export_skins=True,
    export_frame_range=False, export_optimize_animation_size=False,
    export_image_format="JPEG", export_jpeg_quality=90,
)
total = sum(tri_count(o) for o in (coat, detail, hair))
print(f"TRIANGLES total {total}")
print(f"WALK_SPEED {WALK_SPEED:.3f} m/s; clip lengths: Walk {WALK_FRAMES / FPS:.3f}s, "
      f"Idle {IDLE_FRAMES / FPS:.3f}s, Pant {PANT_FRAMES / FPS:.3f}s")
print(f"EXPORTED {OUT_GLB} {os.path.getsize(OUT_GLB) / 1e6:.1f} MB")
