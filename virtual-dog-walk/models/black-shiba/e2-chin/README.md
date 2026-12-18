# 黑柴 E2 下巴精修版

打开 [3D 对照页](preview.html)，点「下巴」或「仰视」，然后在「E2 原版」和「下巴精修」之间切换。相机和张嘴角度会保持一致。拖动「开合」可检查 0° 至 14° 的变化，「张嘴」按钮在 0° 和 9° 间切换。页面内嵌两份完整模型，可离线使用，约 176 MiB。浏览器需支持 WebGL 2。

## 文件与动作编辑

- [Blender 工程](shiba-chin.blend) 保留中立站姿、四脚 IK 控制和 Relaxed pant、Side glance 两个表情姿势。编辑时可选中骨架，在姿态模式下绕 X 轴旋转 Jaw。Tongue 独立控制舌头，建议从 Relaxed pant 开始微调。网页为了方便对比固定了头部朝向。
- [蒙皮 GLB](shiba-chin.glb) 包含 37 个关节、428,079 个三角面、145,367 根独立毛发和三张 4096 × 4096 贴图。初始闭嘴。网页中的开合动作由骨骼即时驱动，文件没有内置动画片段。
- [下巴特写](comparison.jpg) 对比两版张嘴 9° 时的侧前方、侧面和下方。[录屏对照](reference.jpg) 使用 01-final-render.mp4 的三帧，参考图受原录屏分辨率限制。[开合检查](poses.jpg) 包含六个方向和四档张嘴角度。reimport 开头的图片来自重新载入 GLB 后的渲染。

## 这次改了什么

沿 E2 的嘴角、口鼻下缘和喉部保留一圈共享边界，局部重建唇缘、下颌和口腔内壁。重新设置口角到喉部的下颌权重，调整牙龈、犬齿、门牙、舌尖与局部胡须根部的位置。在这片区域移除 3,313 根旧毛，按新的表面和骨骼权重补种 8,729 根短毛。新增表面用顶点色控制毛色和唇缘，原有三张贴图不变。

[检查记录](checks.json) 记录骨架层级、贴图、四脚控制和文件校验值。[局部修改核对](preservation.json) 对比了新旧 GLB 的贴图、眼球、眼睑及口鼻区域以外的主体与毛发顶点坐标。[变形测试](deformation-check.txt) 包括下颌往返、牙齿随动和舌头独立控制。

正面张嘴时唇缘比录屏更规整，舌面也偏平。大幅张嘴时嘴角会绷直。原来靠耳侧的浅色毛纹保留。仅检查了 Blender 和浏览器，尚未在 PICO 头显上测试性能。E2 原版和应用内资源均未替换。

## 本地重建

在 virtual-dog-walk 下执行，使用 Blender 5.3.1、NumPy、Pillow 及预览工具注明的 Three.js 和 esbuild 版本。制图使用 macOS 华文黑体。重跑会覆盖本目录的对应文件，已有手工编辑时请先另存。

```bash
set -e
tools=tools/black-shiba
models=models/black-shiba
base=$models/e2/shiba-e2.blend
edit=$models/e2-chin/shiba-chin.blend
blender -b "$base" --python-exit-code 1 -P "$tools/chin_build.py"
blender -b "$edit" --python-exit-code 1 -P "$tools/e2_checks.py" -- --chin
blender -b --factory-startup --python-exit-code 1 -P "$tools/verify.py" -- --chin
python3 "$tools/chin_diff.py"
python3 "$tools/preview/pack.py" --chin
scratch=$(mktemp -d)
for program in chin_match chin_views; do
    blender -b "$base" --python-exit-code 1 -P "$tools/$program.py" -- "$scratch/fullold"
    blender -b "$edit" --python-exit-code 1 -P "$tools/$program.py" -- "$scratch/fullnew"
done
python3 "$tools/chin_sheets.py" "$scratch"
```
