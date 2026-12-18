# 黑柴E2-claude

在 Codex 的「黑柴 E2 原版」基础上做的头显运行版：减面、削减针毛、缩小贴图，并加了三段循环动画。E2 原版（`models/black-shiba/e2/`）没有改动，这里的 `source/` 是它的原样副本，所有加工都从副本出发。

## 文件

- `shiba-e2-claude.glb`：应用加载的模型，5 MB。已复制到 `app/src/main/assets/models/`。
- `shiba-e2-claude.blend`：对应的 Blender 5.3.1 工程，含骨架、脚部控制骨和三段动作。
- `source/shiba-e2.blend`、`source/shiba-e2.glb`：E2 原版的副本，构建输入，不要手改。
- `previews/`：Blender 回读渲染和模拟器截图。

## 和 E2 原版的差别

| | E2 原版 | E2-claude |
| --- | --- | --- |
| 三角面 | 401,763 | 62,203 |
| 其中身体 | 202,888 | 34,489 |
| 其中眼、口、胡须 | 58,924 | 13,714 |
| 其中针毛 | 139,951 根 | 14,000 根 |
| 贴图 | 3 张 4096 | 底色和法线 2048，金属度/粗糙度 1024，JPEG |
| GLB 大小 | 67 MB | 5 MB |
| 动画 | 无 | Walk、Idle、Pant |
| 关节 | 37 | 37，名称和层级不变 |

- 针毛按长度加权抽样保留，长毛（颈毛、尾巴）更容易留下；每根加宽到 2.6 倍、加长到 1.2 倍。
- 针毛颜色改为按毛根位置采样身体底色贴图，不再依赖顶点色。
- 眼球和眼周仍用顶点色，在模拟器里显示正常。

## 动画

| 片段 | 时长 | 内容 |
| --- | --- | --- |
| `Walk` | 0.6 秒 | 原地走，侧对步（左后、左前、右后、右前）。应用按 0.457 m/s 移动小狗时脚不打滑 |
| `Idle` | 3 秒 | 站立呼吸，缓慢转头，左耳抖一下，尾巴轻摆 |
| `Pant` | 2 秒 | 张嘴吐舌喘气，摇尾巴。张嘴姿势取自 E2 工程里的 Relaxed pant |

走路时四只脚由 `Foot.Front.L/R`、`Foot.Hind.L/R` 四根控制骨驱动（腕和跗关节的位置与朝向），导出时已烘焙到变形骨骼，GLB 里没有这四根骨头。

## 约定

和 `models/dog-a` 相同：glTF +Y 向上，面朝 +Z，脚底在 y = 0，单位米。身高约 0.53 m，体长约 0.65 m。

## 验证过什么

- Blender 回读 GLB：三个蒙皮网格、37 根骨骼、三段动作都在；走路四个相位和喘气的渲染见 `previews/`。
- 模拟器（Pico_Emulator_6_3）：应用加载成功，日志列出 `[Walk, Idle, Pant]` 并播放 Walk；近景截图里毛色、胡须、眼睛和针毛都正常，见 `previews/emulator-close.png`。
- 没做的：没在真机头显上看过，也没测帧率；动画只看了静帧，没看连续播放；Idle 和 Pant 没在应用里播放过。

## 已知问题

- 导出时 Blender 提示身体网格「not valid」，以及每个顶点超过 4 个骨骼权重时只保留最大的 4 个。目前没看到由此引起的破面。
- 减面没有专门保护嘴缝和 UV 接缝，近看嘴角可能有细缝。
- 眼睑不能眨眼（E2 原版就没有这个控制）。
- 走路时身体压低 1.2 cm，和 Idle 之间切换需要应用做过渡混合。

## 重新构建

在 `virtual-dog-walk` 目录执行。会覆盖本目录的 `.blend` 和 `.glb`，不动 `source/`。

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b models/black-shiba-e2-claude/source/shiba-e2.blend --python-exit-code 1 \
   -P tools/black-shiba-e2-claude/build_runtime.py
cp models/black-shiba-e2-claude/shiba-e2-claude.glb app/src/main/assets/models/
# 回读检查并渲染（可选）
$B -b -P tools/dog-a/inspect_glb.py -- models/black-shiba-e2-claude/shiba-e2-claude.glb /tmp/e2c Walk 0 0.25 0.5 0.75
```

面数、针毛数量、贴图尺寸、步幅和节奏都是 `build_runtime.py` 顶部的常量。`survey.py` 打印工程结构，`contact_sheet.py` 把多张图拼成一张（本机没有 Pillow，用 Blender 自带的 NumPy）。
