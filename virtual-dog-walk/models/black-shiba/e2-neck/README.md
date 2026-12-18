# 黑柴 E2 颈部精修版

[3D 对照页](preview.html) 可离线查看两版模型，初始为颈部近景。用「调整前」和「颈部精修」在同一机位切换。「侧面」和「另一侧」可检查从下颌到胸前的轮廓。

本版从 [上版下巴精修工程](../e2-chin/shiba-chin.blend) 另存。以 01-final-render.mp4 的 4.41 秒为侧面依据，14.20 秒和 15.45 秒复核白毛的范围。收回喉部局部网格，最远向内约 15.2 毫米。同步调整 4,798 根毛发的位置和方向，重新计算前颈皮肤和毛根的骨骼权重。保留下巴、唇缘、口腔和胸前花纹。侧面下颌仍比录屏略厚，白色喉毛的分界也更清晰。

- [侧面对照](comparison.jpg) 与 [三角度对照](reference.jpg) 使用同一机位的两版渲染和原视频截帧，参考姿势与渲染略有不同。
- [抬头与低头对照](motion.jpg) 使用临时试摆。静止、抬头、低头和左右转头的前颈表面均未检测到非相邻三角面互穿，见 [五组姿势记录](neck-poses.json)。测试只覆盖这些姿势及前颈主体表面。
- [Blender 工程](shiba-neck.blend) 保留四脚 IK 和姿势库。[蒙皮 GLB](shiba-neck.glb) 保留 37 个关节、三张 4K 贴图和 145,367 根独立毛发，默认闭嘴，无内置动画。浏览器可直接调节开合幅度。
- [工程检查](checks.json)、[GLB 回读变形测试](deformation-check.txt) 和 [修改范围核对](preservation.json) 记录验证结果。应用资源没有改动，尚未测量头显性能。

## 在 virtual-dog-walk 目录下复现

使用 Blender 5.3.1、NumPy、Pillow、macOS 华文黑体及预览工具注明的前端依赖。下列命令会重建本版输出，保留上版工程。

```bash
set -e
d=models/black-shiba/e2-neck
old=models/black-shiba/e2-chin/shiba-chin.blend
new=$d/shiba-neck.blend
t=tools/black-shiba
scratch=$(mktemp -d)
blender -b "$old" --python-exit-code 1 -P "$t/neck_build.py"
blender -b "$new" --python-exit-code 1 -P "$t/neck_check.py" -- "$d/neck-poses.json"
blender -b "$new" --python-exit-code 1 -P "$t/e2_checks.py" -- --neck
blender -b --factory-startup --python-exit-code 1 -P "$t/verify.py" -- --neck
python3 "$t/chin_diff.py" --neck
blender -b "$old" --python-exit-code 1 -P "$t/neck_views.py" -- "$scratch/before"
blender -b "$new" --python-exit-code 1 -P "$t/neck_views.py" -- "$scratch/after"
python3 "$t/neck_sheets.py" "$scratch"
python3 "$t/preview/pack.py" --neck
```
