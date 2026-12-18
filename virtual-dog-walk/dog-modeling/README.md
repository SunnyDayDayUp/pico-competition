# 犬种建模手册

**第一份案例 · 黑柴**　｜　记录至 2026-12-16　｜　外观基线已选定，动作持续迭代

这只黑柴最值得复用的做法，是把“认得出这只狗”和“它动起来仍像这只狗”分开检查。我们先用同机位的几组图选形，再把满意的部位固定下来。下巴和前颈各改一轮，每轮都能指出改了哪里、哪些地方保持原样。最后在公园里用叼球、快跑和上台检查骨架与蒙皮。

| 想解决的问题 | 从这里读 |
| --- | --- |
| 原录屏里该看哪几帧？E2 如何从静态外形变成可编辑角色？ | [黑柴制作过程](black-shiba/process.md) |
| 眼睛太圆、卷尾方向不对、喉部鼓包、脚不着地，先排查哪里？ | [问题复盘与验收方法](black-shiba/lessons.md) |
| 哪个文件是当时看的版本？脚掌和口腔实际测到了什么？ | [资产快照](black-shiba/assets.json) · [公园复测原始输出](black-shiba/park-checks.txt) |
| 下一轮反馈怎样记，才能让别人复查？ | [黑柴个体档案](black-shiba/breed.json) · [前颈返工评审实例](black-shiba/neck-review.md) |
| 换犬种后哪些步骤可以自动化，哪些留给人判断？ | [工作流草案](workflow-draft.md) · [犬种档案模板](templates/breed.json) · [单轮评审模板](templates/review.md) |

## 先选对文件

继续精修外观，从 [颈部精修 Blender 工程](../models/black-shiba/e2-neck/shiba-neck.blend) 另存新版本。检查导出效果用[同版蒙皮 GLB](../models/black-shiba/e2-neck/shiba-neck.glb)。看实际动作则打开[离线小柴公园](../simulator/shiba-park.html)。后者使用减面后的独立副本，网页还驱动了眼睑。

```text
自主建模、绑定与眼口细节 ─────────────┐
站姿渲染 + 录屏两帧 → 参考图 → 静态网格 ─┴→ E2 融合版
                                            ├→ 下巴精修 → 颈部精修 → 公园运行版
                                            └→ E2 副本 → 默认应用运行版
```

| 资产 | 三角面 | 独立针毛 | 用途 |
| --- | ---: | ---: | --- |
| [自建原版](../models/black-shiba/README.md) | 260,050 | 104,942 | 提供骨架、眼球、口腔细节和可控站姿 |
| [E2 融合版](../models/black-shiba/e2/README.md) | 401,763 | 139,951 | 保存用户要求保留的第一版融合结果 |
| [下巴精修](../models/black-shiba/e2-chin/README.md) | 428,079 | 145,367 | 重新制作唇缘和下颌 |
| [颈部精修](../models/black-shiba/e2-neck/README.md) | 428,079 | 145,367 | 当前外观基线，局部收回喉部 |
| [公园运行版](../app/src/park/assets/park/shiba.glb) | 93,787 | 23,500 | 网页和独立公园使用，实时驱动 37 个关节 |
| [默认应用运行版](../models/black-shiba-e2-claude/README.md) | 62,203 | 14,000 | 从较早的 E2 分出，含 Walk、Idle、Pant |

数字按本次磁盘上的 GLB 统计。每根独立针毛对应一个三角面，已计入总面数。眼周短毛和胡须另算。**下巴版和颈部版的面数、针毛数甚至文件字节数都相同**，可以通过快照中的 SHA-256 区分。

## 三张图看懂关键决策

1. [全身三视角](../models/black-shiba/e2/comparison.jpg)看胸前黑白分区、背线和卷尾。图中的「原版 · A」指本案例的自建原版。
2. [头部三列对照](../models/black-shiba/e2/heads.jpg)看直接生成结果的偏头，以及融合后重新装配的眼口。
3. [前颈侧面对照](../models/black-shiba/e2-neck/comparison.jpg)看下巴修好后，为什么还要单独修前颈。

## 后续怎样续写

- 黑柴再修改一次，复制[单轮评审模板](templates/review.md)，按日期和部位保存到 `black-shiba/`。附参考帧、父版本、改动和对照图。保留未采用的尝试及理由。
- 新犬种另建同级目录，从[犬种档案](templates/breed.json)开始。先填目标个体、比例和未知项，避免把黑柴的脸型、立耳、卷尾和动作参数带过去。
- 这里的相对链接指向同一项目内的原始材料，不重复存放模型和媒体。`references/` 是本机素材，其他检出环境可能缺失。没有原片时，先读案例里的时间点和现存对照图，把无法核对的项目标为待核对。

本目录保存制作记录与工作流设计。已跑通的脚本仍在 [tools/black-shiba](../tools/black-shiba/) 和 [tools/park](../tools/park/)，跨犬种的自动生产尚待验证。
