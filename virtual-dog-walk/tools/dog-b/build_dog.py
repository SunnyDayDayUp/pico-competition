"""路线 B：全部用代码做一只黑柴（几何、贴图、骨骼、动画），导出 GLB。

运行：
  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/dog-b/build_dog.py

约定：建模时用 (x, f, z)：x 向狗的左侧，f 向前，z 向上，单位米。
Blender 里狗面朝 -Y（y = -f），导出 glTF 后面朝 +Z、+Y 向上。
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
OUT_DIR = os.path.join(PROJECT, "models", "dog-b")
TEX_DIR = os.path.join(OUT_DIR, "textures")
GLB_PATH = os.path.join(OUT_DIR, "shiba-b.glb")

VOXEL = 0.0045
TARGET_TRIS = 24000
TEX_SIZE = 1024
FPS = 30

# --------------------------------------------------------------------------
# 形体参数（f, z, a=横向半宽, b=矢状面内半厚 [, x 偏移]）
# --------------------------------------------------------------------------
TORSO = [
    (-0.215, 0.325, 0.034, 0.040),
    (-0.185, 0.318, 0.074, 0.070),
    (-0.130, 0.312, 0.084, 0.076),
    (-0.050, 0.312, 0.082, 0.070),
    (0.030, 0.294, 0.090, 0.092),
    (0.100, 0.281, 0.092, 0.107),
    (0.160, 0.292, 0.080, 0.094),
    (0.200, 0.305, 0.055, 0.066),
]
NECK = [
    (0.110, 0.300, 0.074, 0.095),
    (0.165, 0.355, 0.070, 0.086),
    (0.210, 0.405, 0.064, 0.072),
    (0.245, 0.440, 0.056, 0.056),
]
MUZZLE = [
    (0.280, 0.432, 0.042, 0.036),
    (0.312, 0.428, 0.033, 0.030),
    (0.338, 0.425, 0.028, 0.026),
    (0.358, 0.423, 0.023, 0.022),
]
SKULL = ((0.0, 0.258, 0.448), (0.064, 0.062, 0.057))
CHEEK = ((0.040, 0.262, 0.436), (0.037, 0.042, 0.031))
BROW = ((0.022, 0.296, 0.468), (0.022, 0.022, 0.016))

FRONT_X, HIND_X = 0.052, 0.058
FRONT_LEG = [
    (0.140, 0.300, 0.036, 0.054),
    (0.128, 0.215, 0.032, 0.042),
    (0.124, 0.130, 0.025, 0.028),
    (0.126, 0.055, 0.022, 0.023),
    (0.130, 0.014, 0.022, 0.024),
]
HIND_LEG = [
    (-0.140, 0.300, 0.036, 0.072, -0.012),
    (-0.118, 0.215, 0.036, 0.056, -0.003),
    (-0.150, 0.150, 0.025, 0.032, 0.0),
    (-0.168, 0.120, 0.021, 0.024, 0.0),
    (-0.160, 0.050, 0.020, 0.021, 0.0),
    (-0.155, 0.014, 0.021, 0.022, 0.0),
]
FRONT_PAW = ((0.144, 0.020), (0.026, 0.036, 0.020))   # (f,z),(rx,rf,rz)
HIND_PAW = ((-0.140, 0.020), (0.025, 0.034, 0.020))

EAR = [  # f, z, a, b, x
    (0.242, 0.482, 0.024, 0.012, 0.040),
    (0.240, 0.500, 0.027, 0.012, 0.043),
    (0.246, 0.525, 0.019, 0.010, 0.048),
    (0.254, 0.550, 0.007, 0.007, 0.053),
]

TAIL_C = (-0.152, 0.436)


def tail_point(theta_deg):
    """卷尾中心线：绕 TAIL_C 的螺旋，theta 从 250° 递减到 -40°。"""
    u = (250.0 - theta_deg) / 250.0
    r = 0.045 - 0.016 * u
    t = math.radians(theta_deg)
    return (TAIL_C[0] + r * math.cos(t), TAIL_C[1] + r * math.sin(t))


def tail_path():
    pts = [(-0.200, 0.345, 0.034, 0.034)]
    for th in range(250, -1, -25):
        u = (250.0 - th) / 250.0
        f, z = tail_point(th)
        rad = 0.035 - 0.012 * u ** 1.5
        pts.append((f, z, rad, rad))
    return pts


# --------------------------------------------------------------------------
# 几何
# --------------------------------------------------------------------------
def B(x, f, z):
    return Vector((x, -f, z))


def catmull(pts, n):
    P = np.array(pts, dtype=float)
    k = len(P)
    out = []
    for i in range(n):
        u = i / (n - 1) * (k - 1)
        j = min(int(u), k - 2)
        t = u - j
        p0, p1, p2, p3 = P[max(j - 1, 0)], P[j], P[j + 1], P[min(j + 2, k - 1)]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


def add_tube(bm, pts, x0=0.0, mirror=1.0, nseg=20, samples=None):
    pts = [tuple(p) + ((0.0,) if len(p) == 4 else ()) for p in pts]
    S = catmull(pts, samples or (len(pts) * 4))
    rings = []
    n = len(S)
    tang = []
    for i in range(n):
        a, b = S[max(i - 1, 0)], S[min(i + 1, n - 1)]
        t = np.array([b[0] - a[0], b[1] - a[1]])
        t /= np.linalg.norm(t) + 1e-9
        tang.append(t)
    for i in range(n):
        f, z, a, b, xo = S[i]
        t = tang[i]
        nf, nz = -t[1], t[0]
        ring = []
        for k in range(nseg):
            ang = 2 * math.pi * k / nseg
            c, s = math.cos(ang), math.sin(ang)
            ring.append(bm.verts.new(B(mirror * (x0 + xo) + a * c, f + b * s * nf, z + b * s * nz)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    for idx, sign in ((0, -1.0), (n - 1, 1.0)):
        f, z, a, b, xo = S[idx]
        t = tang[idx]
        d = 0.6 * min(a, b) * sign
        c = bm.verts.new(B(mirror * (x0 + xo), f + t[0] * d, z + t[1] * d))
        for k in range(nseg):
            bm.faces.new((rings[idx][k], rings[idx][(k + 1) % nseg], c))


def add_ellipsoid(bm, center, radii):
    x, f, z = center
    rx, rf, rz = radii
    m = Matrix.Translation(B(x, f, z)) @ Matrix.Diagonal((rx, rf, rz, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0, matrix=m)


def build_raw_mesh():
    bm = bmesh.new()
    add_tube(bm, TORSO, nseg=28, samples=40)
    add_tube(bm, NECK, nseg=24, samples=16)
    add_tube(bm, MUZZLE, nseg=20, samples=12)
    add_ellipsoid(bm, SKULL[0], SKULL[1])
    add_tube(bm, tail_path(), nseg=18, samples=44)
    for s in (1.0, -1.0):
        add_ellipsoid(bm, (s * CHEEK[0][0], CHEEK[0][1], CHEEK[0][2]), CHEEK[1])
        add_ellipsoid(bm, (s * BROW[0][0], BROW[0][1], BROW[0][2]), BROW[1])
        add_tube(bm, FRONT_LEG, x0=FRONT_X, mirror=s, samples=28)
        add_tube(bm, HIND_LEG, x0=HIND_X, mirror=s, samples=32)
        add_ellipsoid(bm, (s * FRONT_X, FRONT_PAW[0][0], FRONT_PAW[0][1]), FRONT_PAW[1])
        add_ellipsoid(bm, (s * HIND_X, HIND_PAW[0][0], HIND_PAW[0][1]), HIND_PAW[1])
        add_tube(bm, EAR, mirror=s, nseg=16, samples=14)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("raw")
    bm.to_mesh(me)
    bm.free()
    return me


def eval_mesh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    return me


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def build_body():
    raw = build_raw_mesh()
    obj = bpy.data.objects.new("ShibaB", raw)
    bpy.context.scene.collection.objects.link(obj)
    m = obj.modifiers.new("remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = VOXEL
    m.adaptivity = 0.0
    s = obj.modifiers.new("smooth", "SMOOTH")
    s.factor = 0.5
    s.iterations = 5
    me = eval_mesh(obj)
    obj.modifiers.clear()
    obj.data = me
    t = obj.modifiers.new("tri", "TRIANGULATE")
    d = obj.modifiers.new("dec", "DECIMATE")
    d.ratio = min(1.0, TARGET_TRIS / max(1, tri_count(me)))
    me2 = eval_mesh(obj)
    obj.modifiers.clear()
    obj.data = me2
    # 脚底落到 z=0
    zmin = min(v.co.z for v in me2.vertices)
    for v in me2.vertices:
        v.co.z -= zmin
    me2.polygons.foreach_set("use_smooth", [True] * len(me2.polygons))
    me2.update()
    print("[dog-b] body tris:", tri_count(me2), "zshift:", -zmin)
    return obj


# --------------------------------------------------------------------------
# 贴图
# --------------------------------------------------------------------------
def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def unwrap(obj):
    activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(75), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")


def new_image(name, float_buffer=False, color=False):
    img = bpy.data.images.new(name, TEX_SIZE, TEX_SIZE, alpha=False, float_buffer=float_buffer)
    img.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return img


def bake_emit(obj, mat, socket, img):
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(socket, em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    activate(obj)
    bpy.ops.object.bake(type="EMIT", margin=8, use_clear=True)
    nt.nodes.remove(tex)
    nt.nodes.remove(em)


def sstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def value_noise(size, cells, rng):
    g = rng.random((cells + 1, cells + 1)).astype(np.float32)
    u = np.linspace(0, cells, size, endpoint=False)
    i = u.astype(int)
    t = (u - i).astype(np.float32)
    t = t * t * (3 - 2 * t)
    a = g[i][:, i] * (1 - t)[None, :] + g[i][:, i + 1] * t[None, :]
    b = g[i + 1][:, i] * (1 - t)[None, :] + g[i + 1][:, i + 1] * t[None, :]
    return a * (1 - t)[:, None] + b * t[:, None]


def coat_colors(P, N):
    """P, N: (h, w, 3) Blender 物体空间的位置和法线。返回线性 RGB。"""
    x, f, z = P[..., 0], -P[..., 1], P[..., 2]
    nf, nz = -N[..., 1], N[..., 2]
    ax = np.abs(x)
    j = 0.0025 * (np.sin(310 * x + 170 * f) + np.sin(270 * z - 230 * f + 1.3))
    zj = z + j

    tan = np.zeros_like(x)
    wht = np.zeros_like(x)

    # 腿：下段浅褐，爪子白
    leg = sstep(0.215, 0.185, z)
    front = sstep(0.0, 0.03, f)
    hind = 1 - front
    inner_f = sstep(FRONT_X + 0.004, FRONT_X - 0.012, ax)
    inner_h = sstep(HIND_X + 0.004, HIND_X - 0.012, ax)
    tan = np.maximum(tan, front * sstep(0.175 + 0.05 * inner_f, 0.135 + 0.05 * inner_f, zj))
    back_h = sstep(-0.3, -0.8, nf)  # 后腿背面（"裤子"）颜色浅
    tan = np.maximum(tan, hind * leg * sstep(0.125 + 0.07 * inner_h, 0.090 + 0.07 * inner_h, zj))
    tan = np.maximum(tan, hind * 0.8 * back_h * sstep(0.30, 0.26, zj) * sstep(-0.15, -0.18, f)
                     * sstep(0.03, 0.06, z))
    wht = np.maximum(wht, sstep(0.052, 0.034, zj))

    # 腹部
    body = sstep(-0.21, -0.17, f) * sstep(0.21, 0.17, f)
    under = 0.22 * sstep(-0.6, -0.9, nz) * sstep(0.30, 0.26, z) * sstep(0.16, 0.19, z) * body
    tan = np.maximum(tan, under)
    wht = np.maximum(wht, 0.35 * sstep(-0.8, -0.98, nz) * sstep(0.30, 0.26, z) * sstep(0.16, 0.19, z) * body)

    # 胸口白斑 + 喉部
    chest_z = sstep(0.365, 0.335, zj) * sstep(0.165, 0.195, zj)
    chest = sstep(0.25, 0.65, nf) * sstep(0.052, 0.032, ax + 0.5 * j) * chest_z * sstep(0.12, 0.16, f)
    chest_t = sstep(0.05, 0.45, nf) * sstep(0.062, 0.044, ax + 0.5 * j) * sstep(0.375, 0.345, zj) \
        * sstep(0.155, 0.185, zj) * sstep(0.10, 0.14, f)
    tan = np.maximum(tan, chest_t)
    wht = np.maximum(wht, chest)
    throat = sstep(0.15, 0.6, 0.6 * nf - 0.8 * nz) * sstep(0.050, 0.028, ax) \
        * sstep(0.33, 0.36, z) * sstep(0.430, 0.410, z) * sstep(0.15, 0.18, f)
    tan = np.maximum(tan, throat)
    wht = np.maximum(wht, 0.9 * sstep(0.3, 0.75, 0.6 * nf - 0.8 * nz) * sstep(0.040, 0.020, ax)
                     * sstep(0.34, 0.37, z) * sstep(0.430, 0.410, z) * sstep(0.16, 0.19, f))

    # 脸：下半部"里白"，中间一圈浅褐，吻部上方和额头黑
    face = sstep(0.225, 0.257, f + 0.6 * (ax - 0.03)) * sstep(0.385, 0.400, z)
    muz = sstep(0.292, 0.322, f)
    line = 0.431 - 0.012 * muz + 0.25 * np.maximum(0.0, 0.03 - ax) * (1 - muz)
    tan = np.maximum(tan, face * sstep(line + 0.012, line - 0.001, zj))
    wht = np.maximum(wht, face * sstep(line - 0.001, line - 0.013, zj))
    # 吻部两侧到鼻梁旁浅褐
    tan = np.maximum(tan, muz * sstep(0.007, 0.016, ax) * sstep(0.452, 0.442, z) * sstep(0.39, 0.41, z))
    # 眉点
    d = np.sqrt((ax - 0.022) ** 2 + (z - 0.479) ** 2)
    brow = sstep(0.0080, 0.0045, d) * sstep(0.27, 0.29, f)
    tan = np.maximum(tan, brow)
    wht = np.maximum(wht, 0.12 * brow)
    # 耳朵内侧
    ear_xc = 0.043 + (z - 0.497) * 0.19
    ear_a = np.maximum(0.004, 0.028 - (z - 0.497) * 0.40)
    ear_in = sstep(0.25, 0.7, nf) * sstep(0.497, 0.510, z) * sstep(0.80, 0.45, np.abs(ax - ear_xc) / ear_a)
    tan = np.maximum(tan, 0.85 * ear_in)
    wht = np.maximum(wht, 0.25 * ear_in)

    black = np.array([0.020, 0.019, 0.020], dtype=np.float32)
    tanc = np.array([0.560, 0.330, 0.150], dtype=np.float32)
    cream = np.array([0.860, 0.810, 0.720], dtype=np.float32)
    col = black[None, None, :] * (1 - tan[..., None]) + tanc[None, None, :] * tan[..., None]
    col = col * (1 - wht[..., None]) + cream[None, None, :] * wht[..., None]
    # 黑毛的侧光：背上略带灰棕
    top = sstep(0.2, 0.9, nz) * (1 - np.maximum(tan, wht))
    col += top[..., None] * np.array([0.012, 0.011, 0.010], dtype=np.float32)
    return col


def make_textures(obj):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.render.bake.use_selected_to_active = False

    mat = bpy.data.materials.new("bake_tmp")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    obj.data.materials.append(mat)
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    pos_img = new_image("pos", float_buffer=True)
    nrm_img = new_image("nrm", float_buffer=True)
    bake_emit(obj, mat, geo.outputs["Position"], pos_img)
    bake_emit(obj, mat, geo.outputs["Normal"], nrm_img)

    def px(img):
        a = np.empty(TEX_SIZE * TEX_SIZE * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(TEX_SIZE, TEX_SIZE, 4)[..., :3]

    P, N = px(pos_img), px(nrm_img)
    ln = np.linalg.norm(N, axis=-1, keepdims=True)
    N = N / np.maximum(ln, 1e-6)
    col = coat_colors(P, N)
    rng = np.random.default_rng(7)
    noise = (0.5 * value_noise(TEX_SIZE, 256, rng) + 0.3 * value_noise(TEX_SIZE, 96, rng)
             + 0.2 * value_noise(TEX_SIZE, 24, rng))
    col = col * (0.82 + 0.36 * noise[..., None])
    col = np.clip(col, 0, 1)

    base = new_image("shiba_b_basecolor", color=True)
    rgba = np.concatenate([col, np.ones((TEX_SIZE, TEX_SIZE, 1), np.float32)], axis=-1)
    # 线性 -> sRGB（图像按 sRGB 存）
    srgb = np.where(rgba[..., :3] <= 0.0031308, rgba[..., :3] * 12.92,
                    1.055 * np.power(np.maximum(rgba[..., :3], 1e-8), 1 / 2.4) - 0.055)
    rgba[..., :3] = srgb
    # byte 图像的 pixels 按显示值（sRGB）写入
    base.pixels.foreach_set(rgba.astype(np.float32).ravel())
    os.makedirs(TEX_DIR, exist_ok=True)
    base.filepath_raw = os.path.join(TEX_DIR, "shiba_b_basecolor.png")
    base.file_format = "PNG"
    base.save()

    # 法线贴图：拉长的噪声当毛流，烘焙成切线空间法线
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (520.0, 150.0, 300.0)
    nz1 = nt.nodes.new("ShaderNodeTexNoise")
    nz1.inputs["Scale"].default_value = 1.0
    nz1.inputs["Detail"].default_value = 3.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz1.inputs["Vector"])
    nt.links.new(nz1.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    nmap = new_image("shiba_b_normal")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = nmap
    nt.nodes.active = tex
    scene.cycles.samples = 4
    activate(obj)
    bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", margin=8, use_clear=True)
    nmap.filepath_raw = os.path.join(TEX_DIR, "shiba_b_normal.png")
    nmap.file_format = "PNG"
    nmap.save()

    # 最终材质
    obj.data.materials.clear()
    bpy.data.materials.remove(mat)
    fur = bpy.data.materials.new("ShibaFur")
    fur.use_nodes = True
    nt = fur.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t1 = nt.nodes.new("ShaderNodeTexImage")
    t1.image = base
    t2 = nt.nodes.new("ShaderNodeTexImage")
    t2.image = nmap
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t1.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t2.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    obj.data.materials.append(fur)
    bpy.data.images.remove(pos_img)
    bpy.data.images.remove(nrm_img)


def glossy_mat(name, color, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = rough
    return m


def build_eyes_nose(body):
    """眼睛和鼻子：独立的小部件，贴着身体表面放。"""
    me = body.data
    bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices],
                               [tuple(p.vertices) for p in me.polygons])
    bm = bmesh.new()
    mats = []  # 每个面的材质槽
    def blob(center, radii, slot):
        n0 = len(bm.faces)
        m = Matrix.Translation(center) @ Matrix.Diagonal((*radii, 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0, matrix=m)
        bm.faces.ensure_lookup_table()
        for fa in bm.faces[n0:]:
            fa.material_index = slot
            fa.smooth = True
    for s in (1.0, -1.0):
        o = B(s * 0.030, 0.60, 0.4570)
        hit = bvh.ray_cast(o, Vector((0, 1, 0)))  # 向后（-f）
        if hit[0] is None:
            raise RuntimeError("eye ray missed")
        r = 0.0082
        c = hit[0] + Vector((0, 1, 0)) * (0.45 * r) - Vector((s * 0.001, 0, 0))
        blob(c, (r, r, r), 1)
    hit = bvh.ray_cast(B(0, 0.60, 0.4275), Vector((0, 1, 0)))
    c = hit[0] + Vector((0, 1, 0)) * 0.003
    blob(c, (0.0125, 0.010, 0.0095), 2)
    me2 = bpy.data.meshes.new("eyes_nose")
    bm.to_mesh(me2)
    bm.free()
    me2.uv_layers.new(name="UVMap")
    o = bpy.data.objects.new("eyes_nose", me2)
    bpy.context.scene.collection.objects.link(o)
    return o


# --------------------------------------------------------------------------
# 骨架
# --------------------------------------------------------------------------
def bone_table():
    """name -> (head(x,f,z), tail(x,f,z), parent, deform)"""
    T = {}
    T["root"] = ((0, 0, 0), (0, 0.10, 0), None, False)
    T["pelvis"] = ((0, -0.165, 0.315), (0, -0.065, 0.318), "root", True)
    T["spine1"] = ((0, -0.065, 0.318), (0, 0.040, 0.305), "pelvis", True)
    T["spine2"] = ((0, 0.040, 0.305), (0, 0.150, 0.305), "spine1", True)
    T["neck"] = ((0, 0.130, 0.315), (0, 0.215, 0.415), "spine2", True)
    T["head"] = ((0, 0.215, 0.415), (0, 0.315, 0.430), "neck", True)
    tp = [(-0.200, 0.350)] + [tail_point(t) for t in (235, 160, 80, 0)]
    par = "pelvis"
    for i in range(4):
        n = "tail%d" % (i + 1)
        T[n] = ((0, tp[i][0], tp[i][1]), (0, tp[i + 1][0], tp[i + 1][1]), par, True)
        par = n
    for side, s in (("L", 1.0), ("R", -1.0)):
        T["ear." + side] = ((s * 0.042, 0.240, 0.490), (s * 0.052, 0.252, 0.547), "head", True)
        x = s * FRONT_X
        T["upperarm." + side] = ((x, 0.138, 0.290), (x, 0.124, 0.196), "spine2", True)
        T["forearm." + side] = ((x, 0.124, 0.196), (x, 0.127, 0.052), "upperarm." + side, True)
        T["frontpaw." + side] = ((x, 0.127, 0.052), (x, 0.158, 0.010), "forearm." + side, True)
        x = s * HIND_X
        T["thigh." + side] = ((x, -0.138, 0.300), (x, -0.108, 0.205), "pelvis", True)
        T["shin." + side] = ((x, -0.108, 0.205), (x, -0.168, 0.122), "thigh." + side, True)
        T["hindfoot." + side] = ((x, -0.168, 0.122), (x, -0.159, 0.048), "shin." + side, True)
        T["hindpaw." + side] = ((x, -0.159, 0.048), (x, -0.130, 0.010), "hindfoot." + side, True)
    return T


def build_armature():
    arm = bpy.data.armatures.new("ShibaRig")
    obj = bpy.data.objects.new("ShibaRig", arm)
    bpy.context.scene.collection.objects.link(obj)
    activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    T = bone_table()
    for name, (h, t, par, deform) in T.items():
        eb = arm.edit_bones.new(name)
        eb.head = B(*h)
        eb.tail = B(*t)
        eb.roll = 0.0
        eb.use_deform = deform
        if par:
            eb.parent = arm.edit_bones[par]
            eb.use_connect = (eb.head - eb.parent.tail).length < 1e-5
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def skin(body, extra, rig):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    empty = [v.index for v in body.data.vertices if not v.groups]
    print("[dog-b] vertex groups:", len(body.vertex_groups), "unweighted verts:", len(empty))
    if not body.vertex_groups or len(empty) > 0.02 * len(body.data.vertices):
        raise RuntimeError("automatic weights failed")
    limit_tail_weights(body)
    # 眼睛鼻子完全跟头
    vg = extra.vertex_groups.new(name="head")
    vg.add([v.index for v in extra.data.vertices], 1.0, "REPLACE")
    extra.data.materials.append(body.data.materials[0])
    extra.data.materials.append(glossy_mat("ShibaEye", (0.030, 0.014, 0.008), 0.12))
    extra.data.materials.append(glossy_mat("ShibaNose", (0.012, 0.012, 0.012), 0.32))
    for m in extra.data.materials[1:]:
        body.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT")
    extra.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    return body


def limit_tail_weights(body):
    """卷尾离背很近，自动权重可能互相串：背上的点不跟尾巴，尾巴上的点不跟脊柱。"""
    me = body.data
    names = {g.index: g.name for g in body.vertex_groups}
    tail_groups = [g for g in body.vertex_groups if g.name.startswith("tail")]
    other = [g for g in body.vertex_groups if not g.name.startswith("tail")]
    for v in me.vertices:
        f, z = -v.co.y, v.co.z
        d = math.hypot(f - TAIL_C[0], z - TAIL_C[1])
        on_tail = (z > 0.398 and f < -0.07 and d < 0.100) and abs(v.co.x) < 0.045
        w = {names[g.group]: g.weight for g in v.groups}
        if on_tail:
            tw = sum(w.get(g.name, 0) for g in tail_groups)
            if tw < 0.999 and z > 0.415:
                for g in other:
                    if g.name in w and g.name != "pelvis":
                        g.remove([v.index])
                if tw < 1e-4:
                    # 找最近的尾骨
                    best = min(range(4), key=lambda i: (Vector((f, z)) - Vector(
                        tail_point((235, 160, 80, 0)[i]))).length)
                    body.vertex_groups["tail%d" % (best + 1)].add([v.index], 1.0, "REPLACE")
        elif z < 0.395:
            for g in tail_groups[1:]:
                if g.name in w:
                    g.remove([v.index])
    activate(body)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)


# --------------------------------------------------------------------------
# 动画
# --------------------------------------------------------------------------
def Rplane(a):
    """在 (f, z) 矢状面内转 a 弧度（f 转向 z 为正）。"""
    return Matrix.Rotation(-a, 3, "X")


def Ryaw(a):
    return Matrix.Rotation(a, 3, "Z")


def Rroll(a):
    return Matrix.Rotation(a, 3, "Y")


class Animator:
    def __init__(self, rig):
        self.rig = rig
        self.T = bone_table()
        self.order = list(self.T.keys())
        self.rest = {n: rig.data.bones[n].matrix_local.to_3x3() for n in self.order}
        self.head = {n: rig.data.bones[n].head_local.copy() for n in self.order}
        self.tailp = {n: rig.data.bones[n].tail_local.copy() for n in self.order}

    @staticmethod
    def fz(v):
        return (-v.y, v.z)

    def ang(self, n):
        h, t = self.fz(self.head[n]), self.fz(self.tailp[n])
        return math.atan2(t[1] - h[1], t[0] - h[0])

    def length(self, n):
        return (self.tailp[n] - self.head[n]).length

    def fk(self, D, offset):
        pos = {}
        for n in self.order:
            p = self.T[n][2]
            if p is None:
                pos[n] = self.head[n].copy()
            else:
                pos[n] = pos[p] + D.get(p, Matrix.Identity(3)) @ (self.head[n] - self.head[p])
                if n == "pelvis":
                    pos[n] = pos[n] + offset
        return pos

    def ik2(self, S, Tg, n1, n2, knee_forward):
        """S, Tg: (f, z)。返回两段骨的绝对角。"""
        l1, l2 = self.length(n1), self.length(n2)
        dx, dz = Tg[0] - S[0], Tg[1] - S[1]
        d = math.hypot(dx, dz)
        d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, d))
        base = math.atan2(dz, dx)
        a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
        best = None
        for sgn in (1, -1):
            a1 = base + sgn * a
            K = (S[0] + l1 * math.cos(a1), S[1] + l1 * math.sin(a1))
            # 目标点按夹紧后的距离重算
            Tc = (S[0] + d * math.cos(base), S[1] + d * math.sin(base))
            a2 = math.atan2(Tc[1] - K[1], Tc[0] - K[0])
            key = K[0] if knee_forward else -K[0]
            if best is None or key > best[0]:
                best = (key, a1, a2)
        return best[1], best[2]

    def solve_legs(self, D, offset, feet):
        """feet[name] = (toe_df, toe_dz, paw_pitch, foot_delta)。往 D 里填四条腿。"""
        pos = self.fk(D, offset)
        for side in ("L", "R"):
            # 前腿
            df, dz, pitch, _ = feet["front." + side]
            paw = "frontpaw." + side
            toe = self.fz(self.tailp[paw])
            wr = self.fz(self.head[paw])
            rel = (wr[0] - toe[0], wr[1] - toe[1])
            c, s = math.cos(-pitch), math.sin(-pitch)
            W = (toe[0] + df + rel[0] * c - rel[1] * s, toe[1] + dz + rel[0] * s + rel[1] * c)
            S = self.fz(pos["upperarm." + side])
            a1, a2 = self.ik2(S, W, "upperarm." + side, "forearm." + side, knee_forward=False)
            D["upperarm." + side] = Rplane(a1 - self.ang("upperarm." + side))
            D["forearm." + side] = Rplane(a2 - self.ang("forearm." + side))
            D[paw] = Rplane(-pitch)
            # 后腿
            df, dz, pitch, fd = feet["hind." + side]
            paw = "hindpaw." + side
            foot = "hindfoot." + side
            toe = self.fz(self.tailp[paw])
            an = self.fz(self.head[paw])
            rel = (an[0] - toe[0], an[1] - toe[1])
            c, s = math.cos(-pitch), math.sin(-pitch)
            A = (toe[0] + df + rel[0] * c - rel[1] * s, toe[1] + dz + rel[0] * s + rel[1] * c)
            fa = self.ang(foot) + fd
            H = (A[0] - self.length(foot) * math.cos(fa), A[1] - self.length(foot) * math.sin(fa))
            S = self.fz(pos["thigh." + side])
            a1, a2 = self.ik2(S, H, "thigh." + side, "shin." + side, knee_forward=True)
            D["thigh." + side] = Rplane(a1 - self.ang("thigh." + side))
            D["shin." + side] = Rplane(a2 - self.ang("shin." + side))
            # 夹紧后跗骨方向按实际踝点修正
            K = (S[0] + self.length("thigh." + side) * math.cos(a1),
                 S[1] + self.length("thigh." + side) * math.sin(a1))
            Hh = (K[0] + self.length("shin." + side) * math.cos(a2),
                  K[1] + self.length("shin." + side) * math.sin(a2))
            fa2 = math.atan2(A[1] - Hh[1], A[0] - Hh[0])
            D[foot] = Rplane(fa2 - self.ang(foot))
            D[paw] = Rplane(-pitch)

    def apply(self, D, offset, frame, scale=None):
        I = Matrix.Identity(3)
        for n in self.order:
            pb = self.rig.pose.bones[n]
            p = self.T[n][2]
            Dp = D.get(p, I) if p else I
            Db = D.get(n, None)
            if Db is None:
                Db = Dp  # 没指定就跟父骨走
                D[n] = Db
            M = self.rest[n]
            basis = M.inverted() @ Dp.inverted() @ Db @ M
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = basis.to_quaternion()
            pb.location = (M.inverted() @ offset) if n == "pelvis" else Vector((0, 0, 0))
            pb.scale = scale.get(n, (1, 1, 1)) if scale else (1, 1, 1)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            if n == "pelvis":
                pb.keyframe_insert("location", frame=frame)
            if n == "spine2":
                pb.keyframe_insert("scale", frame=frame)


def new_action(rig, name):
    if rig.animation_data is None:
        rig.animation_data_create()
    act = bpy.data.actions.new(name)
    rig.animation_data.action = act
    try:
        slot = act.slots.new(id_type="OBJECT", name=rig.name)
        rig.animation_data.action_slot = slot
    except Exception as e:  # 旧版 API
        print("[dog-b] slot api:", e)
    return act


def push_nla(rig, act, name):
    rig.animation_data.action = None
    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.name = name
    tr.mute = True


WALK_FRAMES = 22
WALK_STRIDE = 0.130
WALK_DUTY = 0.62


def walk_foot(p, front):
    """p: 相位 0..1。返回 (toe_df, toe_dz, paw_pitch, hindfoot_delta)。"""
    L, duty = WALK_STRIDE, WALK_DUTY
    p = p % 1.0
    if p < duty:
        u = p / duty
        df = L / 2 - L * u
        dz = 0.0
        roll = max(0.0, (u - 0.62) / 0.38)
        pitch = math.radians(34 if front else 30) * roll * roll
        fd = -0.10 * u
    else:
        s = (p - duty) / (1 - duty)
        e = s * s * (3 - 2 * s)
        df = -L / 2 + L * e
        dz = (0.034 if front else 0.030) * math.sin(math.pi * s) ** 1.3
        pitch = math.radians(34 if front else 30) * (1 - s) ** 2 + math.radians(22) * math.sin(math.pi * s) \
            - math.radians(8) * s ** 3
        fd = -0.10 * (1 - s) - 0.30 * math.sin(math.pi * s)
    return (df, dz, pitch, fd)


def make_walk(an, rig):
    act = new_action(rig, "Walk")
    phase = {"hind.L": 0.0, "front.L": 0.25, "hind.R": 0.5, "front.R": 0.75}
    for fr in range(WALK_FRAMES + 1):
        t = fr / WALK_FRAMES
        w = 2 * math.pi * t
        D = {}
        off = Vector((0.0045 * math.sin(w + 0.4), 0.0, -0.009 + 0.0035 * math.cos(2 * w)))
        D["pelvis"] = Ryaw(math.radians(3.0) * math.sin(w)) @ Rroll(math.radians(2.0) * math.sin(w + 1.2))
        D["spine1"] = Ryaw(math.radians(0.8) * math.sin(w))
        D["spine2"] = Ryaw(math.radians(-2.6) * math.sin(w)) @ Rroll(math.radians(-1.5) * math.sin(w + 1.2))
        nod = math.radians(2.2) * math.sin(2 * w + 0.6)
        D["neck"] = D["spine2"] @ Rplane(nod - math.radians(4))
        D["head"] = Ryaw(math.radians(-1.0) * math.sin(w)) @ Rplane(-0.5 * nod - math.radians(2))
        D["ear.L"] = D["head"] @ Rplane(math.radians(1.5) * math.sin(2 * w + 1.5))
        D["ear.R"] = D["head"] @ Rplane(math.radians(1.5) * math.sin(2 * w + 1.9))
        prev = D["pelvis"]
        for i in range(4):
            sw = math.radians(2.0 + 1.6 * i) * math.sin(w - 0.5 * i)
            prev = Ryaw(sw) @ D["pelvis"] if i == 0 else Ryaw(sw - math.radians(2.0 + 1.6 * (i - 1))
                                                              * math.sin(w - 0.5 * (i - 1))) @ prev
            D["tail%d" % (i + 1)] = prev
        feet = {k: walk_foot(t - ph + WALK_DUTY * 0.5, k.startswith("front")) for k, ph in phase.items()}
        an.solve_legs(D, off, feet)
        an.apply(D, off, fr)
    push_nla(rig, act, "Walk")
    return act


IDLE_FRAMES = 90


def make_idle(an, rig):
    act = new_action(rig, "Idle")
    for fr in range(IDLE_FRAMES + 1):
        t = fr / IDLE_FRAMES
        w = 2 * math.pi * t
        br = 0.5 - 0.5 * math.cos(2 * w)  # 每 1.5 秒一次呼吸
        D = {}
        off = Vector((0.0, 0.0, -0.002 + 0.0022 * br))
        D["pelvis"] = Matrix.Identity(3)
        D["spine1"] = Rplane(math.radians(0.5) * br)
        D["spine2"] = Rplane(math.radians(0.9) * br)
        D["neck"] = Rplane(math.radians(-0.6) * br) @ Ryaw(math.radians(1.5) * math.sin(w))
        D["head"] = Ryaw(math.radians(3.0) * math.sin(w)) @ Rplane(math.radians(1.0) * math.sin(w + 0.8))
        D["ear.L"] = D["head"] @ Rplane(math.radians(2.5) * max(0.0, math.sin(3 * w)) ** 4)
        D["ear.R"] = D["head"]
        prev = D["pelvis"]
        tot = 0.0
        for i in range(4):
            a = math.radians(3.0 + 2.5 * i) * math.sin(3 * w - 0.6 * i)
            D["tail%d" % (i + 1)] = Ryaw(a)
        feet = {k: (0.0, 0.0, 0.0, 0.0) for k in ("front.L", "front.R", "hind.L", "hind.R")}
        an.solve_legs(D, off, feet)
        s = 1.0 + 0.018 * br
        an.apply(D, off, fr, scale={"spine2": (s, 1.0, s)})
    push_nla(rig, act, "Idle")
    return act


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


# --------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    os.makedirs(OUT_DIR, exist_ok=True)

    body = build_body()
    unwrap(body)
    make_textures(body)
    extra = build_eyes_nose(body)
    rig = build_armature()
    body = skin(body, extra, rig)

    an = Animator(rig)
    make_walk(an, rig)
    make_idle(an, rig)
    reset_pose(rig)
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH, export_format="GLB", use_selection=True, export_yup=True,
        export_animations=True, export_animation_mode="NLA_TRACKS", export_skins=True,
        export_force_sampling=True, export_frame_range=False, export_apply=False,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "shiba-b.blend"))
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print("[dog-b] DONE tris=%d bones=%d walk_speed=%.3f m/s glb=%s" % (
        tris, len(rig.data.bones), WALK_STRIDE / (WALK_DUTY * WALK_FRAMES / FPS), GLB_PATH))


if __name__ == "__main__":
    main()
