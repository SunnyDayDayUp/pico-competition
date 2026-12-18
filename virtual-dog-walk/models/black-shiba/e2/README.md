# 黑柴 E2

打开 `preview.html` 可离线比较 E2 和原版，点击左上角的按钮切换。两个版本共用相机位置，初始闭嘴。可切换张嘴、拖动旋转、右键平移、双击聚焦。页面内嵌两份完整模型，约 129 MiB，需支持 WebGL 2 的浏览器。

## 文件

- `shiba-e2.blend` 是 Blender 5.3.1 动作编辑工程。保留原版骨架和两个单帧表情资产。姿势库有 Relaxed pant 和 Side glance。脚掌的 IK 控制可用，使用方法见上一级 README。
- `shiba-e2.glb` 是闭嘴站姿的蒙皮模型。37 个关节名称及层级与原版相同，GLB 无内置动画。网格共 401,763 个三角面，其中独立针毛 139,951 根，另有眼周短毛和胡须。三张 4096 × 4096 贴图均已内嵌。
- `comparison.jpg` 是录屏、原版与融合版的三视角对比。`heads.jpg` 对比原版、直接生成结果和融合版头部。`motion.jpg` 和 `reimport*.png` 用于查看口腔、视线和关节变化。
- `checks.json` 记录重新打开工程、关节层级、四脚 IK 和源文件校验结果。`rodin/inspection.json` 是未加工下载文件的检查数据。
- `inputs/` 保存站姿渲染、原录屏抽帧和图生图说明。`guide.png` 是 2K 建模参考，`rodin/shiba.glb` 是生成的静态网格。两者均为中间产物。

## 生成记录

通过中国区 PICO AI 生成服务执行两次任务。Seedream 5 Pro 使用 standing.png 与 14.20 秒、14.70 秒录屏帧，任务 ID 为 `47fe0e72-31fd-462b-8316-440933069870`。Rodin 2.5 Extreme High 使用 guide.png 单图生成，目标 200,000 面，开启高质量纹理，任务 ID 为 `6b6dd421-e9d9-4e16-844a-d977a93cec5b`。生成前后积分差 496，未重新提交任务。

## 融合和检查

在下载网格上恢复中立头位，调整后腿间距、卷尾、下颌和胸前轮廓。按原眼窝位置拟合，沿嘴缝切分上唇和下颌，装入原始眼球、牙齿、舌头和胡须。根据现有骨架重算蒙皮，在新的表面按面积分配毛根，采样毛色和混合关节权重。保留生成的法线和金属度／粗糙度贴图，局部修正底色中的眼部反光和绘制的胡须。

已回读 GLB，检查蒙皮权重、纹理与顶点色，并测试眼球、舌头、下颌、耳朵、头、尾巴及前后肢。工程包含四个 IK 目标，导出时排除。眼睑仍随头部运动，没有独立眨眼。单图生成推断了背部、腿内侧与卷尾背面的细节。侧面尾巴偏实，眉斑偏亮，张嘴时嘴角仍宽。大角度张嘴或摆尾可能出现拉伸。当前只验证了 Blender 和网页，未替换应用资源或测量头显性能。

## 在本地复现

从 virtual-dog-walk 目录运行。使用现有生成结果，无需重新上传或消费积分。会重写 E2 对应输出文件，请先另存需要保留的手工修改。

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/black-shiba/e2_inspect.py
blender -b models/black-shiba/black-shiba.blend --python-exit-code 1 -P tools/black-shiba/e2_build.py
blender -b models/black-shiba/e2/shiba-e2.blend --python-exit-code 1 -P tools/black-shiba/e2_checks.py
blender -b --factory-startup --python-exit-code 1 -P tools/black-shiba/verify.py -- --e2
blender -b models/black-shiba/black-shiba.blend --python-exit-code 1 -P tools/black-shiba/e2_render.py
blender -b models/black-shiba/e2/shiba-e2.blend --python-exit-code 1 -P tools/black-shiba/e2_render.py
python3 tools/black-shiba/e2_sheets.py
python3 tools/black-shiba/preview/pack.py --e2
```

对照图使用 Pillow 和 macOS 的华文黑体。网页打包依赖 three 0.185.1 与 esbuild 0.28.2，默认从 tools/black-shiba/preview/node_modules 加载，也可通过 NODE_PATH 和 ESBUILD 指定已安装的位置。
