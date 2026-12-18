# 小柴公园

分享给朋友时只需发送项目根目录的 [demo.html](../demo.html)。黑柴、球、公园、纹理和运行代码都在这一个文件里，建议把文件保存到电脑后用支持 WebGL 2 的浏览器打开。初次进入为自主模式，可切换演示或手动。漫步视角可用摇杆或 WASD 移动。分享版不包含录制、回看、视频对照或参数面板。

在下方构建环境准备好后，从 `virtual-dog-walk` 运行 `npm --prefix tools/park run demo` 重新生成分享版。预览服务启动后访问 `/demo.html`。完整版仍按原来的 `build` 命令生成。

双击 [shiba-park.html](shiba-park.html) 即可离线运行。需要支持 WebGL 2 的桌面浏览器。电脑预览和独立的 PICO 调试版都采用颈部精修黑柴的运行模型，并共用同一套 Kotlin 行为代码。最新步态见[四脚落地复测](../docs/park/footfalls.md)。观看[上轮 PICO 模拟器实录](../docs/park/pico-gait.mp4)，或查阅[实拍与动捕调研、逐项修改和量化对照](../docs/park/motion-study.md)。上一轮[录像](../docs/park/pico-motion.mp4)与[分解图](../docs/park/motion-poses.jpg)保留作历史参考。

## 自主行为与状态面板

[日常动作清单、实拍来源与验收结果](../docs/park/daily-behavior-checklist.md) · [自主决策与权重](../docs/park/autonomous-behavior.md)

想单看转向，打开[种子 1](shiba-park.html?seed=1)，让主人保持不动，在 13.48 到 16.82 模拟秒观察「兴奋折返」。自主时换到「漫步」沿步道走远，小柴会看距离变化追上来。手动快跑保持直线。

入园默认保留「演示」。左上角可切换行为模式，箭头可以收起状态卡。想直接试一段可重复的自主行为，打开[种子 7319 的自主公园](shiba-park.html?seed=7319)。在默认初值下不发指令，可以看到小柴去水碗旁闻闻、拾球回来、邀请玩耍，再去跳台。

| 模式 | 行为和接管 |
| --- | --- |
| 演示 | 沿原来的固定顺序跳台、追球和召回。点击行为指令后切入手动。切回演示会从入口重新开始 |
| 自主 | 从演示切入时从入口开始。小柴根据附近物体、主人位置、四项状态和种子做选择。召回、摸摸、指路、扔球等单次命令优先，结束后继续自主 |
| 手动 | 点击「等候」「自由跑」「上台」、拍地选点或点「手动」会保留玩家控制。再点「自主」从当前位置继续，必要时会先安全下台或放球 |

面板实时显示兴奋度、疲劳度、好奇心、亲密度（0–100）、主人距离和当前行为原因。小地图的白圈表示本次选择的目标，虚线显示实际路线。暂停后拖动到哪一帧，面板就显示那一帧的数据。自主模式保存或复制的静帧也会附带种子与当帧状态。

点击「种子」输入 1 到 999999 的整数，拖动四项初值后点「从头跑」。点「换种子」使用新的随机种子和当前滑块值开始。恢复默认值后还需点「从头跑」应用。自主模式下右上角重置沿用本次的种子与初值，其他模式重置回演示。从入口重跑会清空最近 10 秒的回看。同一版本、种子、初值和相同模拟时刻的操作可复现。刷新页面会丢失手动调节的初值。

程序与调参见[自主行为模块](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/autonomy/README.md)及[参数表](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/autonomy/BehaviorProfile.kt)。当前面板在网页模拟器中可用，PICO 端仍保留原来的演示入口。

## 暂停回看与反馈

在网页公园点右上角暂停或按空格，底部会显示最近 10 秒的画面。刚打开或重置后不满 10 秒时只显示已播放的部分。慢动作按观看时长记录。暂停和切换到后台的时间不计入。

1. 拖动缩略图时间轴，用左右键或前后帧按钮微调。中间的播放键只回放这段历史。画面停住时，仍可拖动旋转和滚轮放大。
2. 想指出具体位置，点「标注」，再点画面。切换帧时会清除标记。点「复制此帧」后在对话里粘贴图片，写下希望修改的地方。也可以点「存图」保存 PNG 后作为附件发送。图片保留当前视角和标记，底部附动作、帧号、片段时间、离暂停点的时间和模拟时间。
3. 想保留上下文，点「导出视频」，在预览中点「保存视频」。视频使用原来的镜头，保留模型、球和场景内的动作提示，隐藏操作面板和选帧标记。浏览器支持 H.264 编码时生成 30 帧/秒的无声 MP4，10 秒共 300 帧。其他浏览器可尝试系统录制格式，帧率和可用格式会随设备变化。
4. 右上角「继续模拟」或空格从原暂停时刻继续，不会退回所选历史帧。选到最后一帧后按英文句号，模拟再推进 1/30 秒。重置或刷新会清空回放。

回放在当前网页内存里保存关节、球、相机和时间信息，选帧或导出时按记录重新绘制。不会录制桌面或麦克风，不会自动上传或向对话发送内容。对照页仍使用独立的预录片段。

## 动作对照

点击公园右上角倍速左侧的分屏图标，或直接打开[动作对照](shiba-park.html#compare)。空格暂停，拖动时间轴或按左右键逐帧。拖动模型可以转动视角，滚轮缩放。

最前面的两个片段是实拍对照，宽屏左边或竖屏上方为原片，另一边为可旋转的黑柴。原片时间和当前阶段标在实拍上，时间轴从截取片段的第一帧计时。1× 沿用原片速度，模拟动作按关键姿势分段对齐。原片已裁切并离线收录连续画面，不含音频。绿灯取自黑柴脚掌的蒙皮，不能推断实拍犬的受力。详见[来源与取帧范围](../tools/park/web/real/README.md)。

- [快速跑步](shiba-park.html#compare-sprint)使用 [Brixiv 的侧跑慢镜](https://www.pexels.com/video/side-view-of-dog-running-in-slow-motion-9898378/)，覆盖两次完整的收腿和蹬伸。示例黑柴右前领跑，顺序是右后、左后、左前、右前。换领跑脚时左右互换。
- [跳上台面](shiba-park.html#compare-mount)使用 [Yaroslav Shuraev 的长椅片段](https://www.pexels.com/video/a-dog-jumping-on-the-bench-8499342/)。起跳后脚在画外，前脚也有遮挡。模型用后肢蹬地，前后脚错开约 0.16 秒落到 45 厘米的木台上，接着侧身回望。两个参考的犬种、比例和场地都与模拟不同。

后面 13 段保留新旧动作对照。「摸摸」使用本轮修改前的 before-pet.bin 和当前眼睑曲线进行头部近景对比，[上台](shiba-park.html#compare-up)、台上转身和[跳下](shiba-park.html#compare-down)使用 12 月 18 日调整前记录的 before-platform.bin，其余上一版姿势保存在 tools/park/web/previous.bin，当前动作在打包时通过 tools/park/record-review.mjs 生成。两边各 1,453 帧，按每秒 45 帧记录，默认四分之一速度回放，「摸摸」默认原速。返回公园会按入口链接重新开始。

「小跑」「疾跑」「叼回」的对照取自此次步态修改前后。绿色脚标表示该脚掌的最低点离地不足 2 毫米，左右以小柴自身为准。宽屏左旧右新，竖屏上旧下新。其他片段沿用原先各项动作的对照版本。

## 怎么玩

默认演示会先跳台，再叼球回来。按 L 或点右上角 1× 切换四分之一倍速。空格暂停和继续，暂停时可拖动时间轴回看。

| 电脑操作 | 效果 |
| --- | --- |
| 点草地、步道或小地图 | 小柴绕开障碍，跑到指定位置。小地图蓝点是主人，深色点是小柴 |
| 双击地面或小地图，也可点「拍地」或按 P 后选点 | 小柴走到空地，转向主人，停顿后伸前爪卧下。点小柴或「摸摸」能在原地抚摸。点另一处让它起身，点「自主」恢复探索。Esc 取消选点 |
| 快跑或 F 键 | 在前方和周围找一条无障碍直线，加速到最高 3.9 米每秒，再减速停下。空地过短时速度会降低 |
| 上台或 U 键 | 靠近木台短跳上去，侧身停在台上。点「下来」或再按 U 返回地面。台上发出其他指令会先下台 |
| J 键或点平台顶面 | 从南边靠近木台，跃上、转身，再跳下。跳跃期间的新命令等落地再执行 |
| 扔球，再点草地或小地图 | 选择投球目标，黑柴追球、低头、叼回、放球。叼球时下新指令会先放下球。Esc 取消瞄准 |
| 跟拍、全景、漫步 | 跟拍模式可旋转缩放。全景可指定远处目标。漫步用 WASD 走动，拖动改变视线 |
| 自由跑、等候、召回 | 环绕场地跑动、停下或返回当前主人身边。R 键也能召回 |
| 摸摸或点击黑柴 | 小柴抬头侧靠、双耳向两边摊开，随两次抬鼻眯眼，先睁眼再收耳。看[摸头近景对照](shiba-park.html#compare-pet)，神态参考 [PECO 柴犬实拍](https://www.youtube.com/shorts/g0wzS67PEvI)。网页通过眼睑形变呈现眯眼，实拍中的柴犬趴着，公园保留站姿和摇尾 |
| 闻闻或 N 键 | 低头左右闻，空间足够时迈两小步。自由跑途中也会短暂停下嗅闻 |
| 抽打或 H 键 | 小柴先缩肩、眯眼，朝远离主人的方向偏头停住，回正时慢慢闭眼再窄眼回看，约 3.65 秒后恢复。可以用摸摸或等候中断。跳台、拾球或叼球时会先收耳，落地或放好球后再停住 |

## 公园与算法

- 场地 20 × 10 米。原点是中心，X 向东、Y 向上、Z 向南。主人从南门进入，初始位置为 (−6.25, 3.54)。入口步道沿南侧延展，中央留出跑动空间。
- [场景生成器](../tools/park/park_scene.py) 同时生成公园 GLB 和 [设施数据](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/PocketPark.kt)。木台 2.30 × 1.60 米、高 0.45 米，南侧是起跳点。另有长椅、开放桌底的野餐桌、圆花坛、狗屋、食盆、路灯、木栅栏和绿植。围栏外的树和山只作远景。
- [寻路与环境](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/Navigation.kt) 将地面、障碍、跳台抽象为 WalkSpace。先检查能否直达，否则在 80 × 40 个栅格上用 A*，平滑后逐段检查与扩张过的障碍物是否相交。不可走点会尝试最近可走格。黑柴能从野餐桌下走过，主人和投球避开桌面。
- [行为模拟](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/DogSimulation.kt) 每秒固定推进 90 步，使用连续的步态和重心控制。[上下台轨迹](../docs/park/jump-and-pat.md)分别计算前后肢支撑、胸髋俯仰和高度变化。小球按指定目标抛出，限制在 8 米内，前方受阻时缩短距离，落地弹跳一次。拾取和放下使用实时口部锚点。球只处理预定的抛掷、弹跳、咬合与短程滚动，尚无通用刚体碰撞。
- [PICO 接入](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/ParkStage.kt) 使用 Full Space、SpatialView、头显位姿、场景更新事件和空间点击。模拟器自动演示，也可看向木台或球再点按。黑柴和狗屋分别绑定摇尾、召回。眼手模式下小目标重叠会误命中，点按前请将目标移到视野中心。没有接入真实手部投掷、扫描网格、现实遮挡或动态避人。
- 迁移到真实房间时，应先把扫描面转为带边界和净空的地面、障碍、可跳表面，再实现 WalkSpace。空间更新时需要重建 Navigator 或替换模拟实例并重新规划。当前 SurfaceMap 使用水平地面、轴对齐矩形、圆形与一块固定朝向的木台。房间适配器还需校验进出方向、上方净空和真实尺度。硬编码的观光路线仅用于公园，不应原样带入真实房间。

## 动作参考与实现

下表保留第一轮的六段实拍参考。新增 YouTube、论文附带录像及动捕分析见[本轮调研](../docs/park/motion-study.md)。播放时间为原片时间，慢镜头的播放时长未直接用作黑柴步频。动作参数按这只黑柴的尺寸调整，媒体文件没有打入应用。

| 片段 | 重点观察 | 在公园中的处理 |
| --- | --- | --- |
| [Brixiv 叼球慢镜头](https://www.pexels.com/video/dog-with-a-ball-in-mouth-7093547/) | 开头 2 秒的低头起身及 15 至 19 秒的正面咬合 | 先张嘴再合颌，带球时收舌，球随头骨平移与旋转 |
| [Noah Lenzi 花园捡球](https://www.pexels.com/video/a-dog-fetching-a-ball-in-a-garden-12130315/) | 7.7 至 11 秒的正面跑回 | 头颈随步态起伏，球的位置保持在上下颌之间 |
| [Marc K 草地追球](https://www.pexels.com/video/dog-lying-down-in-garden-and-running-away-11990520/) | 18 至 20.5 秒的启动和变向 | 转向前先看目标，肩髋错开，先降速再加速 |
| [Yaroslav Shuraev 跳上长椅](https://www.pexels.com/video/a-dog-jumping-on-the-bench-8499342/) | 0.5 至 3.6 秒的前后脚上台和小步调头 | 前爪先承重，后腿跟进，在台上换脚走到边缘 |
| [Blue Bird 敏捷训练](https://www.pexels.com/video/woman-training-her-dog-7189538/) | 1.5 至 2.4 秒的跨越及侧向落地、片尾互动 | 收腿、前伸、落地缓冲，摸摸时抬头侧倾 |
| [草地叼球疾跑](https://www.pexels.com/video/video-of-dog-running-while-carrying-a-ball-4651947/) | 7 至 10 秒的快速靠近与转弯 | 快跑时前后脚错开，按速度改变步幅和躯干起伏 |

[ShibaMotion](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/ShibaMotion.kt) 在每个模拟步生成姿势。[Footwork](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/Footwork.kt) 记录支撑脚在场地中的位置，抬脚时估计下一次触地的位置。[Kinematics](../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/Kinematics.kt) 解算前后肢关节、头骨和口部位置。急转时横向步幅和腿长受限，局部仍可能出现小幅滑步。跳台动作按这座水平木台调试，真实环境需根据台面深度、朝向、净空和落地面重新确定起跳点。

[rig.py](../tools/park/rig.py) 在导出公园模型后处理前脚和短毛的胸部权重，提取绑定姿势生成 ShibaBind.kt。更换模型或重排骨骼时需复查关节顺序、口部锚点与接触测试。球直径 58 毫米，表面色带与球壳共用几何。球的尺寸和下颌开角是为当前模型校准的，不能直接套用其他尺寸玩具。

## 素材和版本

参考 [PICO 模拟器介绍](https://developer.picoxr.com/document/spatial-toolkit/learn-about-pico-emulator/) 中的模拟机制，公园场景、语义与碰撞范围由应用自己提供，不修改模拟器的背景设置。调研过 [Kenney Nature Kit](https://kenney.nl/assets/nature-kit)。本场景的设施与植被由项目代码生成，地面和台身使用 Poly Haven 的 [Leafy Grass](https://polyhaven.com/a/leafy_grass)、[Gravelly Sand](https://polyhaven.com/a/gravelly_sand)、[Wood Table 001](https://polyhaven.com/a/wood_table_001) 三张 [CC0 贴图](https://polyhaven.com/license)。贴图存放在 tools/park/textures，运行时没有外部网络请求。

黑柴来自 models/black-shiba/e2-neck/shiba-neck.blend。运行版约 9.38 万三角面、37 关节，保留 23,500 根独立毛发。GLB 保留原有预制片段，公园播放时实时写入全部关节。只把 GLB 拖到普通查看器里无法复现公园的行为。原始精修工程不变。公园约 9.22 万三角面。Three.js 和 mp4-muxer 使用 MIT 许可，声明随网页打包。Kotlin 标准库采用 Apache 2.0 许可。

## 构建与测试

从 virtual-dog-walk 目录执行。模拟器参考版本为 6.3.1，Spatial SDK 版本沿用项目 6.3.4。独立调试包名 com.example.virtualdogwalk.p4e7a91c2.park，默认不加参数的构建仍启动原版混合现实示例。

```bash
export JAVA_HOME="$HOME/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home"
./gradlew -PparkSim=true assembleDebug
pico-cli emulator start --avd Pico_Emulator_6_3
pico-cli app install app/build/outputs/apk/debug/app-debug.apk --replace --device emulator-5554
pico-cli app launch com.example.virtualdogwalk.p4e7a91c2.park --device emulator-5554
pico-cli camera move --device emulator-5554 --text "move down 0.47 meters, turn right 10 degrees, look down 25 degrees"
pico-cli app logcat --device emulator-5554 -t DogPark -n 20
```

使用实际的虚拟设备编号。测试结束可执行相机复位和关闭模拟器。

```bash
pico-cli camera reset --device emulator-5554
pico-cli emulator stop --avd Pico_Emulator_6_3
```

桌面端基于同一份 Kotlin 源码。首次构建先按上方命令编译 Android 项目，以准备 Gradle 本地的 Kotlin 编译器缓存。首次生成 JS 会下载并校验 2.1.20 的标准库。可直接使用仓库中的 GLB，只有改动公园、模型或动作时才需重新生成资产。

```bash
# 可选，重新生成场地和动画。环境为 Python 3 + NumPy 和 Blender 5.3
python3 tools/park/park_scene.py
blender -b models/black-shiba/e2-neck/shiba-neck.blend --python-exit-code 1 -P tools/park/runtime.py

# 运行无界面测试，重建网页，启动本机服务
npm --prefix tools/park install
npm --prefix tools/park test
npm --prefix tools/park run build
node tools/park/check-autonomy.mjs
node tools/park/check-gait.mjs
node tools/park/check-skin.mjs
npm --prefix tools/park run preview
```

[本轮行为、步态、网格测试与模拟器日志](../docs/park/gait-tests.txt) 保存了实测结果。尚未在物理头显测量帧率。

网格回放检查使用网页构建产物，把 38 秒自动演示分为 3,420 步。逐步计算脚部顶点到草地与平台的高度、口鼻附近的蒙皮三角形到球心的距离，涵盖两轮叼球。记录中的负脚掌间隙约为 0.02 毫米。检查范围限于这段回放，不能覆盖所有交互组合。
