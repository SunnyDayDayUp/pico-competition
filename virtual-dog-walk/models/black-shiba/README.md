# 黑柴模型与动作编辑

`black-shiba.blend` 是 Blender 5.3.1 的动作编辑工程。网格、骨架、毛色和毛流法线贴图都在文件内。中立姿势为四脚站立，模型按米制作，导出的 GLB 面向 +Z，脚底位于地面。

## 近景对照

这次造型参考了 [Phil3D 的 Dog Shiba inu](https://sketchfab.com/3d-models/dog-shiba-inu-000be38eaf2d42b5a3fc71cb2d5608d7) 在交互预览中的正面、斜面与侧面，以及项目提供的追蝶录屏。网格、绑定、花纹和毛发均由本项目脚本生成。

- `head-study/compare.html` 包含八组近景。左图可切换网页参考与精修前版本，右图固定为精修后。可并排看、拖动分界或放大局部。正面、斜侧、侧面和仰视还可切换闭嘴、微张和张嘴，两个版本的张嘴预设分别是 11° 和 9°。网页截图保持原表情。
- `head-study/progress.jpg` 从左到右排列网页参考、精修前、精修后。`angles.jpg` 和 `details.jpg` 补充其他角度与局部放大。`checks.jpg` 记录眼裂变化和下颌试摆。以正面机位的 453 × 644 像素画幅计，两眼各自的可见角膜包围框从 72 × 55 像素缩至 67 × 49 像素。该数值通过对两版模型投射视线测量，网页机位通过五官位置估算。
- `eye-revision.jpg` 记录眼神精修前后，左边为正脸双眼，右边为斜侧单眼。两排使用相同机位和光照，上排为精修前，下排为当前版。
- `eyes.png`、`iris.png` 是当前双眼与单眼的原尺寸渲染。`reimport-eyes.png` 和 `reimport-eyes-look.png` 来自回读的 GLB，分别展示中立视线和双眼同步转动 8°。
- `expression.png` 用下颌、舌头和头部关节摆出张嘴抬头的表情。`reimport-expression.png` 是 GLB 回读后的同机位试摆。工程默认保留闭嘴站姿。
- `head-revision.jpg` 记录本轮精修前后的中立头部变化。两张前后对照图都保留历史渲染，不随构建自动覆盖。
- `head-front.png`、`head-quarter.png`、`head-side.png` 是当前模型的中立头部特写。相机参数见 `studio.py` 的 `head_camera`。
- `mouth-comparison.jpg` 左边是 15.45 秒的录屏，右边用下颌和舌头控制骨摆出近似表情。

## 调整神态

Blender 工程内有两个单帧姿势资产。选中骨架进入 Pose Mode，在 Asset Browser 里选 Current File，可调用 `Relaxed pant`（张嘴抬头）或 `Side glance`（双眼侧看）。也可以在 Action Editor 中选择对应名称并查看第 1 帧。已在重新打开的工程中检查两个姿势。默认未激活任何动作，GLB 只保存中立姿势和蒙皮。

在 Pose Mode 中选中 `Eye.L` 与 `Eye.R`，用全局 Z 轴转动两眼，建议先试 5° 到 8°。球形眼球各自以球心为轴，虹膜、瞳孔和外侧蓝灰色区域随眼球转动。眼睑、泪线和眼周 3,872 根网格短毛跟随头部，目前没有眨眼控制。虹膜上的细亮线和亮点部分使用顶点色，随光照变化的反射由材质提供。

双眼从零开始生成，眼裂轮廓、角膜曲率、瞳孔色带和眼周毛向由 `tools/black-shiba/eyes.py` 控制。`tools/black-shiba/muzzle.py` 调整上唇轮廓和下颌形态。下齿和下唇跟随 `Jaw`，舌面跟随 `Tongue`。细节网格在导出前合并，可以用顶点组或材质槽局部选取。

## 查看毛发

- 在 Blender 中按 Z 选择材质预览或渲染模式。实体视图可能无法显示毛尖的顶点色。工程里的 `Guard hairs • head, ruff, mantle and tail` 是可单独选择的针毛网格，与身体共用骨架。隐藏它能看到下层毛色和毛流法线贴图。
- 身体和头部另有 104,942 根针毛，每根使用带渐变顶点色的三角形，贴着身体毛流排列。毛根继承附近皮肤的蒙皮权重。毛发跟随动作，没有独立的动力学模拟。若要重新梳理各区的长度、密度和方向，可以调整 `tools/black-shiba/fringe.py` 并重新构建。
- `coat-detail.png` 与 `reimport-detail.png` 分别是工程和 GLB 回读后的同机位毛发特写。GLB 使用标准顶点色和蒙皮。保留导入的材质、顶点色与自定义法线以显示这些细节。Blender 工程关闭了针毛单独投影，GLB 在其他光照和阴影设置下可能稍有差别。

## 在 Blender 里摆姿势

1. 选中 **Black Shiba • Rig**，切到 **Pose Mode**。需要透视骨骼时，在骨架对象的 **Viewport Display** 里打开 **In Front**。
2. **Body** 控制骨盆、脊柱、胸、颈和头。**Face** 中的 `Jaw`、`Tongue`、`Eye.L/R`、`Ear.L/R` 可以单独转动。**Tail** 的六节骨骼沿卷尾依次排列。左右均以狗自身方向为准。
3. 四肢默认使用 FK，可直接旋转肩胛、上臂、前臂、大腿、小腿等关节。要用 IK 抬脚，先在骨架对象的 **Custom Properties** 将对应属性从 0 调到 1，再移动 **Foot IK targets** 集合中的同名骨骼。例如 `IK.Front.R` 控制右前腕，`IK.Hind.L` 控制左后跗关节。用脚掌骨微调落地角度。
4. 新建 Action，给骨骼的位置或旋转插入关键帧。导出使用 IK 的动作时，启用 glTF 动画采样，将约束求解结果烘焙到变形骨骼。

`black-shiba.glb` 包含蒙皮和材质，以中立姿势导出。`front.png` 是中立姿势。`comparison.jpg` 上排是 01-final-render.mp4 的四个裁切帧，下排是相应的临时摆姿渲染。`closeup.jpg` 放大前三个视角。相机和姿态均为估算。`reimport.png` 为 GLB 回读后的中立姿势。`pose-check.png` 演示抬爪、转头和张嘴。参考视频中的追蝶动作没有制作。

## 参考与限制

网页预览用于观察形态和神态，没有导入网页模型或贴图。另可参考 Blender 官方的 [Animal Fur Examples 毛发示例](https://www.blender.org/download/demo-files/#geometry-nodes)，本工程未引入其中的资产。当前脸颊比网页稍圆，白斑边界和胡须分布较规整。仰视时嘴角和下颌转折偏方，牙龈露出较多。眼部反光、牙齿明暗和毛尖轮廓会随观察角度及渲染器变化。

## 从源码重建

在 `virtual-dog-walk` 目录执行以下命令。首条命令会覆盖当前的 Blender 工程、GLB 和十四张渲染图。手工改动请先另存副本。第二条命令检查 GLB 的蒙皮、贴图、毛发顶点色和关节变形，也会检查双眼的旋转中心和眼睑稳定性，并重建五张回读预览。最后一条命令读取录屏并更新对照图，需要 Pillow、NumPy、SciPy 和 imageio-ffmpeg。

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/black-shiba/build.py
blender -b --factory-startup --python-exit-code 1 -P tools/black-shiba/verify.py
python3 tools/black-shiba/compare.py
```

要单独复现八个头部角度以及其中四个机位的闭嘴和微张姿势，可运行下面的命令。共输出 16 张图，不会修改保存的工程。交互页、头部对照图和眼神对照图保留了制作时的截图与历史渲染，重建模型不会刷新这些对照文件。

```bash
blender -b models/black-shiba/black-shiba.blend --python-exit-code 1 -P tools/black-shiba/head_study.py -- /tmp/black-shiba-views
```
