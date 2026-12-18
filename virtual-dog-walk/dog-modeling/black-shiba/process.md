# 从追蝶录屏到可编辑的黑柴

[返回手册](../README.md)　·　[问题与验收](lessons.md)　·　[资产快照](assets.json)

这份记录按制作决策排列。每节的脚本和图片都指向当时留下的材料。原片是网页模型的录屏，镜头和狗同时运动。它能约束外形、颜色与神态，无法直接给出真实尺寸、看不见的背面或跑步落脚顺序。

## 1　先把“像不像”拆成可复看的画面

主要依据是本机 [01-final-render.mp4](../../references/clips/01-final-render.mp4)，补充依据是用户指定的 [Phil3D 黑柴网页预览](https://sketchfab.com/3d-models/dog-shiba-inu-000be38eaf2d42b5a3fc71cb2d5608d7)。网页便于放大五官、转到低角度。录屏用来复核最终外观。网页模型的网格和贴图没有导入工程。

| 片内秒数 | 留存的参考图 | 最有判断力的部位 | 容易看错的地方 |
| ---: | --- | --- | --- |
| 4.41 | [侧面](../../models/black-shiba/e2/inputs/clip-4.41.png) | 鼻尖到额鼻交界、下颌厚度、喉部到胸骨的过渡、背线 | 头抬得更高会让前颈看起来更短 |
| 6.91 | [后上方](../../models/black-shiba/e2/inputs/clip-6.91.png) | 尾根、弯向、尾尖相对背中线的位置、躯干宽度 | 水平翻转会改变尾卷方向，尾尖被挡时只记可见段 |
| 14.20 | [斜前方](../../models/black-shiba/e2/inputs/clip-14.20.png) | 颊宽、耳根、眉点、黑颈巾和胸前白斑中间的黑毛 | 透视会让近侧眼、耳显大 |
| 14.70 | [偏正脸](../../models/black-shiba/e2/inputs/clip-14.70.png) | 眼距、眼裂长宽、两侧口吻、眉斑明度 | 亮点和反光不等于瞳孔边界 |
| 15.45 | [口部](../../models/black-shiba/e2-chin/clip-15.45.png) | 嘴角弧度、下唇、舌头与白喉毛 | 开口角度会改变下巴的投影厚度 |

[15 种显示模式索引](../../references/README.md)补充了这五帧看不清的东西。02、03 用于观察骨架和影响范围。04 把底色从光照中分出来，05–10 中的粗糙度、法线与反射帮助区分蓬松毛面和湿润眼鼻。11、12 用统一材质看轮廓。13–15 辅助判断布线、法线和 UV。录屏分辨率不足时，不把遮挡区域当成已知事实。

**有效的对照顺序**是先匹配头部俯仰、相机方位和主体大小，再匹配下颌开合，然后锁定相机、姿势与灯光切换版本。先看轮廓，再看明暗与毛色。参考和模型机位是估计值，两个模型之间的同机位差异更可靠。见[四角度首轮对照](../../models/black-shiba/comparison.jpg)和[机位与摆姿代码](../../tools/black-shiba/studio.py)。

## 2　先做可控的黑柴原版

用户希望保留后续动作编辑能力。我们用 [build.py](../../tools/black-shiba/build.py) 建立躯干、四肢、耳、尾等网格和骨架，通过 [anatomy.py](../../tools/black-shiba/anatomy.py) 在同一坐标系内调整表面和关节比例。工作中的局部拟合常使用厘米，最终 glTF 使用米，+Y 朝上、+Z 朝前，四爪之间的地面是原点。左右按狗自身判断。

- **头部**　把[眼球和眼睑](../../tools/black-shiba/eyes.py)、[口鼻和下颌](../../tools/black-shiba/muzzle.py)分别处理。眼球绕自身球心转，眼睑跟随头部。下齿随 Jaw，舌头有独立的 Tongue。这样才能单独测试侧看、开口和吐舌。
- **神态**　[头部八机位](../../tools/black-shiba/head_study.py)包括正面、两侧斜前、近侧面、侧面、仰视、俯视和眼部特写。四个机位另拍闭嘴与微张。首轮眼部在 453 × 644 等效画幅下，单眼可见角膜框从 72 × 55 调至 67 × 49 像素。这个数只说明该机位上两版的变化。见[眼神变化](../../models/black-shiba/eye-revision.jpg)和[交互近景](../../models/black-shiba/head-study/compare.html)。
- **毛被**　用[花纹](../../tools/black-shiba/markings.py)定义毛色分区，用[毛流贴图](../../tools/black-shiba/coat.py)表现细密底毛，再由 [fringe.py](../../tools/black-shiba/fringe.py) 补轮廓针毛。近看需要能分辨出毛尖。原版有 104,942 根独立针毛，另有眼周短毛。毛根随蒙皮运动，没有单根毛发动力学。
- **可编辑性**　保留[四脚 IK 目标](../../tools/black-shiba/posing.py)和两项单帧姿势 Relaxed pant、Side glance。导出给引擎的是 37 个关节。四个 IK 控制留在 Blender 工程。对需要离线播放的动作，导出时将控制骨的求解结果采样到变形骨。

原版的贡献延续到了 E2。后来换了大部分身体表面，前面做的眼口结构、骨架、站姿和对照机位仍能使用。[原版编辑与重建说明](../../models/black-shiba/README.md)

## 3　为什么保留两条生成记录

早期准备的 [Rodin 编辑输入](../../models/black-shiba/rodin-e/input-check.json)是从黑柴原版整理的静态 GLB，共 112,128 个三角面。[编辑说明](../../models/black-shiba/rodin-e/edit-brief.txt)写了希望保留的比例与允许修改的部位。现存记录只证明输入通过回读。不能据此把这份 GLB 写成下一轮的实际生成输入。

E2 有完整的[生成记录](../../models/black-shiba/e2/README.md)。当时通过中国区 PICO AI 生成服务完成两步。

| 步骤 | 输入如何分工 | 输出与取舍 |
| --- | --- | --- |
| Seedream 5 Pro | [原版站姿](../../models/black-shiba/e2/inputs/standing.png)确定四脚、角度和画面范围，14.20 与 14.70 秒两帧提供头脸、毛色和神态。见[原始说明](../../models/black-shiba/e2/inputs/brief.txt) | [2K 建模参考图](../../models/black-shiba/e2/guide.png)。保留单犬、全身、自然站立、四爪分开、闭嘴和均匀背景 |
| Rodin 2.5 Extreme High | 只用上一行的参考图，目标 20 万三角面，开启高质量纹理 | [静态网格](../../models/black-shiba/e2/rodin/shiba.glb)，[检查记录](../../models/black-shiba/e2/rodin/inspection.json)显示一个网格、一个材质和三张 4K 贴图。文件中无蒙皮 |

两次任务合计记录到 496 积分差额，不能据此推算其他任务的价格。任务 ID 保存在 E2 说明里。要复现融合步骤，可直接读取本地静态输出。单图推断出的背面、腿内侧和尾尖接合位置仍需多角度复核。其他讨论过的工具与 3DGS 没有进入这份成品的已证实依赖链。

## 4　融合时，先把偏头和落脚修回中立

![从左到右为自建原版、直接生成的静态网格、融合绑定后的 E2，逐行比较正面、斜面和侧面](../../models/black-shiba/e2/heads.jpg)

中列保留生成结果的偏头。若直接在这个姿态上补眼口，一侧眼窝和鼻梁看起来会偏。实际处理顺序见 [e2_build.py](../../tools/black-shiba/e2_build.py)、[e2_fit.py](../../tools/black-shiba/e2_fit.py) 和 [e2_coat.py](../../tools/black-shiba/e2_coat.py)。

1. 把静态表面换算到原骨架尺度，局部校正约 10.1° 的偏头，恢复脚底平面和后腿间距，调卷尾、胸骨尖与口吻前伸量。换输入后这些数都要重估。
2. 在原版表面投射眼窝，保留可转动的眼球和眼睑。沿唇线切分跨缝三角面，给上下唇各自的边界和 UV，内翻形成口腔。装回牙齿、舌头与胡须。
3. 重算蒙皮。卷尾沿根到尖的顺序分配六节权重，避免空间上接近的尾尖和尾根带动彼此。每顶点取主要的四个影响并重新归一化。
4. 保留生成的法线与金属度／粗糙度贴图，从底色清掉画进去的额外胡须和眼部亮斑。在新表面按三角形面积和区域密度种毛，毛根插值采样颜色和骨骼权重。鼻头、眼口和口腔单独避让。
5. 用[全身对照](../../models/black-shiba/e2/comparison.jpg)检查 14.20、4.41 和 6.91 秒三组画面，再看[抬爪、眼球和开口](../../models/black-shiba/e2/motion.jpg)。用户要求保留 E2，后续只在新版本做局部修改。

## 5　听到“其他都好”，先圈出哪些地方不能动

**下巴一轮。** 用户认可整体，指出下巴不对。我们用[相同 9° 张嘴角度](../../models/black-shiba/e2-chin/comparison.jpg)逐步转到下方看唇缘。沿嘴角、口吻下缘和喉部保留共享边界，重建下颌和口腔内壁，重分下颌权重，微调牙龈、牙齿、舌尖和胡须根。移除 3,313 根旧毛，补种 8,729 根短毛。新表面用顶点色接上原花纹，三张原贴图保持一致。见[六视角 × 四档开口](../../models/black-shiba/e2-chin/poses.jpg)和[保留范围记录](../../models/black-shiba/e2-chin/preservation.json)。

**前颈一轮。** 用户随后指出喉部突起。侧面录屏能把喉部和下巴分开判断。先用 4.41 秒确定投影，再用 14.20、15.45 秒复核白喉毛和胸斑。只在前颈局部抬起下翻的毛簇底面、收回突出部分，最大回收约 15.2 毫米。同步移动和调整 4,798 根毛，重算胸、颈、后颈和头的影响。检查了[侧面、斜前与正面](../../models/black-shiba/e2-neck/reference.jpg)以及[抬头低头](../../models/black-shiba/e2-neck/motion.jpg)。用户认可这一版，随后进入公园阶段。

![左为录屏，中为下巴精修版，右为颈部精修版。下排放大喉部和下颌交界](../../models/black-shiba/e2-neck/comparison.jpg)

## 6　运行版另做，回到动作里验收

[公园导出脚本](../../tools/park/runtime.py)从颈部精修工程出发，分别减面身体和眼口细节。针毛按长度加权，保留 23,500 根，宽度乘 2、长度乘 1.08，保留自定义法线。底色与法线降到 2048，金属度／粗糙度降到 1024。导出随后调用 [rig.py](../../tools/park/rig.py) 清理前脚和短毛上多余的胸部权重，从实际 GLB 写出 [ShibaBind.kt](../../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/ShibaBind.kt)。

公园 GLB 含 Walk、Idle、Pant、Run、Jump、Pick 六段预制动画。公园实时行为由 Kotlin 计算，网页还用 [reaction.js](../../tools/park/web/reaction.js) 驱动眼睑。单独打开 GLB 看不到全部交互。默认应用则从较早的 E2 副本减面，文件与公园版不可混用。

## 复现要点

从对应版本说明进入重建步骤，顺序为[原版](../../models/black-shiba/README.md) → [E2](../../models/black-shiba/e2/README.md) → [下巴](../../models/black-shiba/e2-chin/README.md) → [颈部](../../models/black-shiba/e2-neck/README.md) → [公园](../../simulator/README.md)。当时使用 Blender 5.3.1，部分脚本固定了工程路径、对象名和 macOS 字体。多条构建命令会覆盖同名输出，先在独立副本保留相对目录结构。只复核证据时，直接读[问题与验收](lessons.md)和对应检查文件即可。
