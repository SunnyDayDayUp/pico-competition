"""重新导入 shiba-b.glb，验证并渲染预览图。

运行：
  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/dog-b/render_previews.py
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
OUT_DIR = os.path.join(PROJECT, "models", "dog-b")
GLB = os.path.join(OUT_DIR, "shiba-b.glb")
PREV = os.path.join(OUT_DIR, "previews")
os.makedirs(PREV, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
for o in scene.objects:  # 导入器给骨骼加的显示用图标不参与渲染
    if o.type == "MESH" and o not in meshes:
        o.hide_render = True
rigs = [o for o in scene.objects if o.type == "ARMATURE"]
rig = rigs[0]

# ---- 验证 ----
dg = bpy.context.evaluated_depsgraph_get()
tris = 0
lo = Vector((1e9,) * 3)
hi = Vector((-1e9,) * 3)
for o in meshes:
    me = o.data
    tris += sum(len(p.vertices) - 2 for p in me.polygons)
    for v in me.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))
size = hi - lo
print("[verify] meshes=%d tris=%d bones=%d" % (len(meshes), tris, len(rig.data.bones)))
# Blender 坐标 -> glTF：X=x, Y=z, Z=-y
print("[verify] bbox glTF  min=(%.3f, %.3f, %.3f) max=(%.3f, %.3f, %.3f)" % (
    lo.x, lo.z, -hi.y, hi.x, hi.z, -lo.y))
print("[verify] size  width(X)=%.3f height(Y)=%.3f length(Z)=%.3f" % (size.x, size.z, size.y))
for a in bpy.data.actions:
    r = a.frame_range
    print("[verify] action %s frames %.0f-%.0f (%.2fs @%dfps)" % (
        a.name, r[0], r[1], (r[1] - r[0]) / scene.render.fps, scene.render.fps))
print("[verify] materials:", [m.name for m in bpy.data.materials])
print("[verify] images:", [(i.name, tuple(i.size)) for i in bpy.data.images])

# ---- 场景 ----
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.world = world
sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = 2.5
sun_d.angle = math.radians(20)
sun = bpy.data.objects.new("sun", sun_d)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
scene.collection.objects.link(sun)
cam_d = bpy.data.cameras.new("cam")
cam_d.type = "ORTHO"
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
CENTER = Vector((0, 0, 0.29))


def set_action(name):
    ad = rig.animation_data or rig.animation_data_create()
    for t in ad.nla_tracks:
        t.mute = True
    if name is None:
        ad.action = None
        for pb in rig.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        return None
    act = next(a for a in bpy.data.actions if a.name.split(".")[0].split("_")[0] == name or a.name == name)
    ad.action = act
    try:
        if ad.action_slot is None and act.slots:
            ad.action_slot = act.slots[0]
    except Exception as e:
        print("slot:", e)
    return act


def shot(path, az, el, scale=0.78, res=(900, 760), center=CENTER):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = center + d * 3.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_d.ortho_scale = scale
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def montage(paths, cols, out):
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        a = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
    h, w = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    canvas = np.ones((rows * h, cols * w, 4), dtype=np.float32) * 0.5
    canvas[..., 3] = 1
    for i, im in enumerate(imgs):
        r, c = i // cols, i % cols
        y0 = (rows - 1 - r) * h
        canvas[y0:y0 + h, c * w:(c + 1) * w] = im
    o = bpy.data.images.new("m", cols * w, rows * h)
    o.pixels.foreach_set(canvas.ravel())
    o.filepath_raw = out
    o.file_format = "PNG"
    o.save()
    bpy.data.images.remove(o)


only = os.environ.get("DOGB_ONLY", "")

# 静态四视图（azimuth：0=正面，90=狗的左侧面朝相机... 以 -Y 为正面）
set_action(None)
scene.frame_set(0)
if only in ("", "static"):
    shot(os.path.join(PREV, "side.png"), 90, 3)
    shot(os.path.join(PREV, "front.png"), 0, 3)
    shot(os.path.join(PREV, "back.png"), 180, 8)
    shot(os.path.join(PREV, "three_quarter.png"), 38, 14)
    shot(os.path.join(PREV, "head.png"), 28, 8, scale=0.30, center=Vector((0, -0.30, 0.46)))
    shot(os.path.join(PREV, "top.png"), 90, 80)

tmp = os.environ.get("DOGB_TMP", PREV)
for name, n, cols in (("Walk", 8, 4), ("Idle", 4, 4)):
    if only not in ("", "anim"):
        break
    act = set_action(name)
    f0, f1 = act.frame_range
    paths = []
    for i in range(n):
        fr = f0 + (f1 - f0) * i / n
        scene.frame_set(int(round(fr)))
        p = os.path.join(tmp, "_%s_%02d.png" % (name, i))
        shot(p, 90 if name == "Walk" else 40, 4, scale=0.80, res=(560, 440))
        paths.append(p)
    montage(paths, cols, os.path.join(PREV, "%s_frames.png" % name.lower()))
    if name == "Walk":
        paths2 = []
        for i in range(4):
            fr = f0 + (f1 - f0) * i / 4
            scene.frame_set(int(round(fr)))
            p = os.path.join(tmp, "_%s_f_%02d.png" % (name, i))
            shot(p, 30, 12, scale=0.80, res=(560, 440))
            paths2.append(p)
        montage(paths2, 4, os.path.join(PREV, "walk_frames_34.png"))
        paths += paths2
    for p in paths:
        os.remove(p)
print("[verify] previews written to", PREV)
