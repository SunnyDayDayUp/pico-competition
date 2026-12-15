# AGENTS.md：手势相机（Gesture Camera）

本文件写给在本目录下工作的 AI Agent（Claude Code 等）。请在开始任何工作前读完。

## 项目是什么

PICO Space Program 2026 参赛作品，赛道是 Spatial 空间应用创作（Kotlin + PICO Spatial SDK）。用户戴着 PICO，用手势比出边框或摆放取景卡片，拍下边框内的现实画面。

- 需求、范围和分期：`项目构想.md`（一期、二期、三期的范围以它为准）
- 否决和废弃记录：`docs/否决与废弃记录.md`
- 参考素材：`references/`（比如 `references/heart-gesture.png` 是爱心手势的参考图）

## Subagent 的模型和预算规则

派发 subagent 时，按任务类型选择模型：

| 任务类型 | 模型 | 推理强度 |
| --- | --- | --- |
| 在代码工程里写代码、改代码、调试、写测试 | Opus 5.5（`opus`） | `high` |
| 设计、建模类任务（界面和视觉设计、交互设计、3D 建模、素材制作等） | Fable 5.2（`fable`） | 默认 |

预算规则：
- **全自动模式**：用户说"开启全自动模式"后，直接按上表派发，不需要再询问。
- **非全自动模式**（默认）：
  - 写代码的 subagent 可以直接用 Opus 5.5 high 派发。
  - **要派发 Fable 5.2 的 subagent，必须先询问用户**，因为这会影响预算。用户不同意时，改用 Opus 5.5 high，或者自己完成。
- 一个任务既有代码又有设计时，先拆分；拆不开的按主要部分归类，拿不准就问用户。

## 否决与废弃记录（必须维护）

文件：`docs/否决与废弃记录.md`

**为什么要记**：最终采用的方案可以直接从代码里看出来，不需要另外记录；但"为什么**没有**采用某个方案"在代码里看不到。为了避免以后的人或 AI 重复提出已经否决的方案，或者重新引入已经废弃的设计，要把这些决定记下来。

**什么时候记**：
- 用户或讨论中否决了某个方案、功能或设计
- 一个功能被推迟到后续期次（写明推迟到哪一期）
- 已经实现的功能或设计被废弃或替换
- 某个方案经验证在技术上做不到（写明依据，比如文档、API 或实测结果）

**怎么记**：按文件里的格式追加一条，写明日期、内容、决定、原因（没有就写"未说明"）、可以重新考虑的条件。**不要删除旧记录**；决定被推翻时，在原条目下补充说明，并新增一条记录。

**动手前先查**：提出新方案、或者要改动已有设计之前，先在这份记录里查一下有没有被否决过。

## 开发约定

- **算法先在桌面模拟器上开发**：手势、边框和拍照逻辑先用 `desktop-sim/`（电脑摄像头 + MediaPipe）开发和验证，见下方"桌面手势模拟器"一节。PICO 模拟器的手部数据不可靠（见 `docs/否决与废弃记录.md` R-302）。头显到手后，再决定怎么接入真机数据。
- **先模拟器，后真机**：其余部分先在模拟器上开发（头显即将到手）。只能在真机上运行的能力（SpatialML 相机取图等）要放在接口后面，模拟器上用替代实现，比如测试图片，或者把虚拟场景渲染到纹理。
- **不要超出当前期次**：只实现 `项目构想.md` 里当前期次的范围；二期、三期的功能不要提前做，除非用户要求。
- **用户界面会迭代**：一期的界面方案由 Claude 拟定，之后按真实用户的反馈调整。界面改动不需要追求一次定稿。
- **PICO 开发资料**：优先查本机知识库 `/Users/miaosong/Library/PICO/sdk/6.3/agent-vault/spatial/`（也可以通过 pico-dev-knowledge MCP 查询），不要凭记忆写 PICO API。
- **语言**：文档和与用户的沟通用中文；代码、标识符和代码注释用英文。

## 工程现状（Spatial onboarding，2026-12-12）

- **工程**：用 `pico-cli project create --template stage` 生成。Spatial SDK BOM 6.3.4，minSdk 和 targetSdk 都是 35，只支持 arm64-v8a。
- **为什么用 stage 模板**：手部追踪（以后还有相机）只能在 Full Space 下使用，所以应用启动时直接进入 Stage。`AndroidManifest.xml` 里 `pico.spatial.stage.style=1`（Mixed），保留透视画面。
- **包名**：`com.example.gesturecamera.p9b56714c` 是 Agent 生成的**临时**包名。正式发布前要换成正式包名；包名一换，就会被当成另一个应用，本地数据不会延续。
- **模块**：
  - `frame-recognition/`：**边框识别算法模块**（用户要求单独成模块，方便拿到真机后在 PICO 上调优）。所有"手部关节 → 标准边框形状"的算法都放在这里，每种手势一个子包，都实现 `FrameRecognizer` 接口：`rect/`（双手 L → 矩形）、`oneL/`（单手 L → 矩形）、`ok/`（OK → 圆）、`cshape/`（单手 C → 圆）、`twoC/`（双手 C → 大圆）、`triangle/`（三角形和菱形）、`wide/`（双掌 → 16:9 宽幅）、`heart/`（爱心，加分项，可以用配置关掉）。`FrameRecognizers.default()` 决定优先级：双手手势先于单手手势，有接触的手势最先，原因见 KDoc。形状轮廓统一在 `ShapeOutlines`。测试用的完整 21 关节合成手在 `src/test/.../TestHands.kt`。**每个识别器的可调参数都集中在它的 `Config` 里**（比如 `RectRecognizerConfig`：阈值、比例、手部避让、倾斜策略），调参时只改 Config，不动算法。在"眼睛看到的画面"里定义边框的公共工具是 `ViewBasis`。测试：`./gradlew :frame-recognition:test`。
    - **边框在手的里面**（R-339，2026-12-14）：`hand/HandClearance.kt` 把手建成模型（手指是半径约 9–10 mm 的胶囊，手掌是加厚多边形，前臂是粗胶囊，参数在 `HandClearanceConfig`），每个识别器都取"手围出来的区域里最大的标准形状"：双手 L = 四条手指线内侧最大的定比例矩形（不强求居中：在开口里滑动到能放下最大的位置，有余量时保持居中，`HandClearance.bestPlacement`；`RectRecognizer.opening()` 给出开口和理论最大矩形）；单手 L = 拇指和食指内侧、边长等于手指实际够到的长度；双掌 = 两手内侧之间；OK、C、双手 C = 手圈里最大的内切圆；爱心、三角形 = 在拇指食指围成的圈里滑动找最大的。圈类手势（OK、C、双手 C、爱心、三角形）**不把中指、无名指、小指当障碍**（`HandClearanceConfig.LOOP`）：它们蜷在圈后面，被挡住的关节在真机上每帧跳几厘米，会让边框一直稳不住。
    - **取景视点是相机**（2026-12-15）：手势模式下 `HeadPose.eye`（= 头显位置 + `eyeOffset`）设为左 VST 相机的光心（`CameraPose.framingHead`，约等于左眼），所有识别器在"相机看到的画面"里找手内部的区域。这样边框在手里面 = 照片里没有手，不再因为眼睛和相机之间约 150 px 的视差把照片缩到 0.5–0.8。卡片模式不变（视点仍是头显位置）。
    - **L 手势固定比例**（R-338）：`FrameRecognizers.default(allowTilt, rectAspect)`，比例来自设置 `AppState.rectAspect`（3:2 / 4:3 / 16:9 / 1:1），横竖由手决定（有滞回）。设置一改，`HomeStage` 就重建识别器（日志 `SETTINGS recognizers ...`）。
  - `gesture-core/`：手势流程，包括平滑和状态机 `FrameTracker`、自动快门 `GestureShutter`（整个边框稳住约 0.8 秒、对准进度走满才锁定，见 `Steadiness.kt`；然后倒计时、冷却、松手后才能再拍；参数在 `FrameTrackerConfig` / `SteadinessConfig` / `ShutterConfig`）。依赖 `frame-recognition`。测试：`./gradlew :gesture-core:test`。
  - 以上两个模块都是纯 Kotlin/JVM，不依赖 Android 或 PICO，**PICO 应用和桌面模拟器共用同一份代码**。
  - `app/`：PICO 应用。把 SDK 的手部关节转换成 `gesture-core` 的类型，再把结果渲染出来。
  - `desktop-sim/`：桌面手势模拟器，见下方。
- **关键文件**：
  - `app/src/main/java/.../platform/SpatialApplication.kt`：`launch(::mainApp)` 入口
  - `app/src/main/java/.../Main.kt`：`mainApp`：默认容器 `DefaultStage`（启动即进入 Full Space），另声明控制、相册、设置、说明四个 Planar `WindowContainer`（`AppPlanarWindow`）
  - `app/src/main/java/.../content/HomeStage.kt`：申请手部追踪权限，每帧读取手和头显的位姿，交给 `FrameTracker` 处理；调用 `DockLayer()` 显示缩略栏
  - `app/src/main/java/.../AppState.kt`：Stage 和窗口是不同的 Compose 根，共享状态（状态文字、模式、设置、`openWindows` 打开中的窗口）放在这个单例里；窗口 id/tag 也在这里
  - `app/src/main/java/.../content/ControlPanel.kt`：控制窗口（状态、照片数、手势/卡片切换）；`album/`：相册窗口（缩略图在后台线程解码并缓存）；`settings/`：设置窗口和 `SettingsStore`（SharedPreferences，启动时在 `SpatialApplication` 里读入 `AppState`，`SettingsAutoSave` 在 Stage 里监听改动并保存；模式不保存，每次都从手势模式启动）；`help/`：说明窗口
  - `app/src/main/java/.../dock/`：缩略栏（`Dock.kt`）、窗口清单和摆放规则（`AppWindows.kt`）、跟随逻辑（`DockFollower.kt`，纯逻辑，有单元测试，含用户拖动后的偏移）和每帧驱动它的 ECS System（`DockFollowSystem.kt`）、面板抓取小圆点（`GrabDisc.kt`）、"正在拖动界面"标志（`UiDrag.kt`）
  - `app/src/main/java/.../content/CaptureHook.kt`：`onCapture(frame, head, kind, hands)`，每次自动拍照调用一次，交给 `camera/PhotoCapturer`（SpatialML 取 VST 左相机画面，裁剪、透视校正、加形状遮罩后保存）。`hands` 是锁定时冻结的手加快门时的手，裁剪要避开它们
  - 拍照几何（相机位姿、内参、裁剪、相机视角的手部避让）是纯 Kotlin，在 `gesture-core/.../core/capture/CaptureGeometry.kt`（app 里的 `camera/CaptureGeometry.kt` 只是 typealias），桌面工具和真机用同一份
  - `app/src/main/java/.../photos/PhotoStore.kt`：照片存储（`files/photos/`），`SpatialApplication` 启动时 `init`
  - `app/src/main/java/.../record/SessionRecorder.kt`：真机关节录制（后台线程写文件），见下方"真机调试"
  - `app/src/main/java/.../content/FrameOutline.kt`：沿 `ShapeOutlines` 轮廓用细长方块拼出线框（预备时白色，锁定后琥珀色），沿线显示对准进度和倒计时进度
- **已用到的 SDK 能力**：Stage 容器、Planar WindowContainer（控制、相册、设置、说明）、Stage 里的 AttachmentPanel（缩略栏）、自定义 ECS System、手部追踪（`HandTrackingProvider`）、头显追踪（`HMDTrackingProvider`）、实体手势 `detectSpatialDragGesture` + `InteractableComponent` / `CollisionComponent` / `HoverEffectComponent`（面板下方的抓取小圆点）。应用日志统一用 `GestureCam` 标签。
- **UI 规则（必须遵守）**：所有 2D UI 都用 SpatialUI（`com.pico.spatial.ui.design.*`），根部用 `PicoTheme` 包住；颜色和字体走 `PicoTheme.colorScheme` 和 `PicoTheme.typography`；**禁止使用 Material 或 Material3**。`com.pico.spatial.ui.foundation.material.*` 是 PICO 自己的材质 API，不受这条限制。

### 构建、安装、运行

```bash
# 这台电脑没有系统 JDK，用 PICO 自带的 JDK 21
export JAVA_HOME=/Users/miaosong/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home
./gradlew assembleDebug
pico-cli app install app/build/outputs/apk/debug/app-debug.apk --device emulator-5554
pico-cli app launch com.example.gesturecamera.p9b56714c --device emulator-5554
```

### 真机调试（头显 PB3210MGL9140174B，PICO OS 6.3.1）

- **窗口和缩略栏**（2026-12-14 按真机反馈改）：
  - **缩略栏**（`dock/`）：Stage 里一直存在、不能关闭的毛玻璃横条（SpatialView 的 AttachmentPanel），按钮依次是 控制 / 相册 / 设置 / 说明，再加 手势/卡片 切换。窗口打开时对应按钮亮起；点按钮打开窗口，已打开的就拿到前面（tag 复用模式）。用户用 X 关掉窗口后，随时从缩略栏再打开。
  - **位置和跟随**：默认放在**视野下方**，眼睛水平线以下 30°、0.85 m 远，宽约 0.42 m（按 `LocalPhysicalLengthConverter` 换算后缩放）。放下方是因为取景在眼睛高度、而且多是横幅，下方不挡取景；低头就能看到。只跟头的朝向（yaw），不跟俯仰；头转开超过 35°（或走开 0.5 m、高度变 0.25 m）并保持 1 秒以上，才平滑跟过来（`DockFollowConfig`）。每帧由 `DockFollowSystem` 读取 `HMDTrackingProvider.latestData` 驱动。
  - **移动面板（抓取小圆点，2026-12-14 真机反馈）**：缩略栏、卡片的焦段标签和卡片设置面板下方各有一个浅色小圆点（`dock/GrabDisc.kt`），用官方实体手势实现：圆点实体带 `CollisionComponent` + `InteractableComponent` + `HoverEffectComponent`（系统悬停高亮），所在 SpatialView 用 `detectSpatialDragGesture(context, TargetEntity.hit(disc))` 接收拖动（直接捏、眼手、射线都行），`dragAmount`（像素）按 app-reference 的方法用 `convertPosition` 换成米。拖动中圆点变亮变大，面板转向用户。SDK 没有给 Stage 附件用的系统横条/抓手，系统横条只属于 WindowContainer。
    - 缩略栏：松手后把位置存成"相对身体朝向"的偏移（左右偏角、俯角、距离，有上下限），懒跟随保留这个偏移（转身后回到同样的相对位置）；看向放在侧面的缩略栏不算"转开"。设置窗口里"缩略栏回到默认位置"恢复默认。不保存到磁盘。
    - 卡片的两个面板：拖过以后"脱离"默认布局，固定在相对卡片的位置（不是世界位置：跟头走的卡片会带着它，不会被甩在后面），大小固定、转向用户；面板里的"复位"让它们回到卡片旁边。
    - **`UiDrag`**（`dock/UiDrag.kt`）：拖动中和松手后 300 ms 内 `UiDrag.blocking()` 为 true。拖动的捏合我们自己的手部追踪也看得到：卡片场景据此不抓卡片、不拍照（`CardController.update(..., uiBusy, uiZones)`，圆点附近开始的捏合也忽略）；手势模式的边框识别也应在此期间忽略手。日志 `UIDRAG begin/end <id>`、`DOCK user placement ...`、`CARD panel moved ...`。
  - **窗口**：都是 Planar `WindowContainer`，用系统横条（Caption Bar）移动和关闭。窗口内容在组合期间用 `TrackWindowOpen` 记入 `AppState.openWindows`，关窗时（内容销毁）移除，缩略栏据此显示状态。Stage 第一次 `ON_RESUME` 时打开控制窗口，之后不再自动打开；Stage 销毁时关闭所有窗口。
  - **窗口摆放**：SDK 只能相对另一个已打开的窗口指定位置，不能相对 Stage 或头部（所以没有"面板归位"）。规则在 `placementFor`：排成一行 `[设置/说明…] [控制] [相册]`，左侧窗口接在最近打开的左侧窗口左边，否则在控制窗口左边；相册在控制窗口右边；第一个打开的窗口用系统默认位置（视线正前方约 1.75 m）。
  - 日志：`STAGE lifecycle ...`、`WINDOW open/place/composed/disposed`、`DOCK HMD start / width / placed #n`、`SETTINGS ...`、`ALBUM delete`。
- **关节录制**：应用每次启动都把全部手部关节和头部位姿录到 `/sdcard/Android/data/com.example.gesturecamera.p9b56714c/files/recordings/session-<时间>.txt`（约 110 行/秒、每分钟约 7 MB，只保留最近 20 个）。格式和桌面模拟器的录制相同，另加 `;H=头位置,前方向,上方向`（9 个数）；旧文件里的 `;G=1`（已删除的面板拖动）桌面模拟器仍能解析；`t` 是会话毫秒数，和日志里的 `t=` 一致。日志 `Frame phase=... kind=... by=<识别器> t=<毫秒>` 和 `CAPTURE #n kind=... by=... t=...` 记录了每次锁定和拍照是哪个识别器匹配的（`CAPTURE` 行由 `HomeStage` 打印，格式不随 `onCapture` 的实现变化）。
- **拍照时避开手**（R-339，2026-12-15 修改）：相机在头显位置左边约 3.4 cm。原来从头显位置取景，近处的手在相机画面里相对远景会右偏约 150 px，裁剪区每次都缩到 0.5–0.8（用户反馈"边框比手围出的范围小很多"）。现在从相机光心取景（见上面"取景视点是相机"），锁定时的手在相机里本来就在边框外面。`CaptureGeometry.plan(..., hands)` 只避开**快门时**的手（照片就是这一刻的相机画面；某只手快门时没跟踪到才用锁定时的，`CaptureGeometry.handsToClear`），把手模型投到相机画面里，手伸进裁剪区超过短边的 3%（`CaptureClearanceConfig.intrusionTolerance`）才缩小（朝中心、边中点或角收缩，取保留最多的；不会超出原边框）；小于 `minScale`（0.5）时按 0.5 拍并记日志。倒计时期间 Stage 画的线框就是锁定时算出的裁剪区（现在基本等于边框）。日志：`PHOTO clearance <文件> kind=... hands=.. scale=.. raw=.. clamped=.. pivot=.. gapBefore=..px gapAfter=..px eyeGap=..mm`（`PHOTO saved=` 行格式不变）。
- **相机外参**（`CameraExtrinsics` 默认值）：2026-12-14 用 8 张调试帧上手标的 26 个指尖，对录制的手部关节做最小二乘拟合得出（偏移约 (-3.4, -0.8, -0.1) cm、偏航 -0.3°、俯仰 0.7°、横滚 -2.6°，重投影误差 245 px → 88 px RMS）。原先猜的 8 cm 前移是错的。换硬件或系统后要用调试帧上的青色手模型复查。外参的偏移同时决定取景视点（`framingHead`），偏移错了边框和照片会一起偏。
- **离线检查拍照**：`desktop-sim captures <录制> [watch.log] [capture-debug 目录] [输出目录] [比例]` 用当前规则（new）和 2026-12-15 以前的规则（old：头显位置取景、矩形居中、锁定和快门时的手都避开、不容忍）各回放一遍，列出每次拍照的边框尺寸、eye/max（边框占理论最大矩形的面积比）、相机视角的缩放和间隙、photo/max（照片占相机看到的理论最大的面积比），并把相机视角画成 `cam-<t>-<识别器>.png`（手模型青、手指边界框细黄、理论最大虚线黄、新边框白虚线、新照片绿、旧照片琥珀）。有 `PHOTO` 日志和调试帧时，再把手模型（青）、新边框（白虚线）、新裁剪（绿）、旧裁剪（琥珀）画到调试帧上（`overlay-*.png`）。回放真机录制时桌面工具也从相机光心取景，环境变量 `GC_FRAMING=head` 可退回头显位置。`recog <录制> <t,...>` 打印那几个时刻每个识别器的结果（进入/保持阈值）。
- **拉取和回放**：`tools/device_watch.sh --pull` 拉到 `device-out/recordings/`，然后 `cd desktop-sim && ./build/install/desktop-sim/bin/desktop-sim replay ../device-out/recordings/<文件>`（或 `probe <文件> <t,...>` 重算某几个时刻的边框）。有 `H=` 时用真机头部位姿，没有时仍按摄像头原点处理。
- **监视脚本** `tools/device_watch.sh`（输出都在 `device-out/`，不纳入 git）：不带参数时跟踪 `adb logcat -s GestureCam:I` 写入 `watch.log`，每次 `phase=COUNTDOWN`（刚锁定）就在后台截一张头显画面（透视 + 虚拟线框，2560x1440）到 `screens/<时间>-<形状>-<识别器>.jpeg`；截图约 1.5 s，上一张没截完时跳过。`--shot [名字]` 立即截一张，`--serial` 换设备。截图比锁定晚 0.3–1.5 秒，手可能已经动了，判断线框准不准要结合录制回放。

### 启动模拟器（注意：pico-cli 有 bug）

虚拟设备名：`PicoGestureCam`。`pico-cli emulator start` 目前会报错"No installed version matches '6.3.0'"，因为模拟器包里的 `source.properties` 写的是 6.3.0，`package.xml` 写的是 6.3.1。在 PICO 修复之前，直接启动模拟器的二进制文件，**并且一定要带上 `-sysdir`**：

```bash
B=/Users/miaosong/Library/PICO/sdk/6.3/emulator
ANDROID_AVD_HOME=/Users/miaosong/.pico/avd "$B/emulator" -avd PicoGestureCam \
  -sysdir "$B/system-images/system-images" -no-snapshot-save
```

不带 `-sysdir`（或者 SDK 根目录设错）时，macOS 会弹出"内核文件缺失"的窗口。这个弹窗**只有用户看得到，Agent 看不到**，而且 qemu 进程不会退出。所以等待模拟器启动时，必须设置"一直没有进展"的超时，不能只检查进程在不在。详见 `../人机交互方式观察记录.md` I-003 到 I-005。

### 桌面手势模拟器（desktop-sim）

用途：在没有头显、PICO 模拟器手部数据也不可靠的情况下，开发和验证手势 → 边框 → 拍照的算法。

```bash
export JAVA_HOME=/Users/miaosong/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home
./gradlew :desktop-sim:installDist
cd desktop-sim && ./build/install/desktop-sim/bin/desktop-sim serve 8765   # 然后浏览器打开 http://localhost:8765
./build/install/desktop-sim/bin/desktop-sim replay out/recordings/<文件>.txt  # 回放录下的关节数据
./build/install/desktop-sim/bin/desktop-sim probe out/recordings/<文件>.txt <毫秒时间戳,...>  # 用当前算法重算那几个时刻的边框
```

- **结构**：浏览器（`web/`）用 MediaPipe HandLandmarker 识别电脑摄像头里的双手（每只手 21 个关节点），换算成 `gesture-core` 需要的 6 个关节，坐标约定和 PICO 应用一致；Kotlin 服务器（`src/`）用**同一份 `gesture-core`** 算出状态和边框，网页负责画出来。拍照是从摄像头画面里裁出边框区域，代替真机上的 SpatialML 相机。
- **MediaPipe 文件已经下载到本地**（`web/vendor/`、`web/models/`），不需要联网。
- **Agent 能直接读到的输出**（`out/`，不纳入 git）：`sim.log`（状态变化）、`photos/`（拍下的照片）、`snapshots/`（锁定那一刻的整个画面，带手部骨架和线框，用来判断线框位置准不准）、`recordings/`（每次会话自动全程录制的关节数据 `session-*.txt`，可以用 `replay` 复现，不需要用户再比划一次）。
- **两种模式**：页面顶部的 `手势` / `卡片` 切换（`/api/mode?m=gesture|card`），卡片模式下不运行手势识别器。
- **卡片模式**（逻辑在 `gesture-core` 的 `gesturecamera.core.card`，`CardController`，所有阈值在 `CardConfig`，PICO 应用可以直接复用）：
  - 面板里选形状（8 种）、焦段（24/35/50/70）、卡片类型 (a) 跟着头走 / (b) 摆在世界里；接口 `/api/card?shape=HEART&focal=35&anchor=HEAD|WORLD&shutter=1&reset=1`。
  - 捏合（拇指尖碰食指尖）卡片或右上角把手 → 拖动；一只手捏住后另一只手在卡片边上也捏合 → 双手拉伸缩放，焦段限制在 24–70mm。
  - 快门线（2026-12-14 按真机反馈改成"老式快门线"，规则在 `CableRelease.kt` / `CableShutterConfig`）：**捏住**挂着的按钮（捏合起点在按钮 4.5 cm 内，或在按钮前方 18 cm 内、视线上对齐）就拿起按钮，按钮留在这只手的食指中节旁边；拿着时**拇指按向食指侧面**（拇指尖到食指近节/中节的距离 ≤ 1.6 cm 保持 80 ms）拍一张，抬到 ≥ 2.3 cm 才能再拍；**张开手**（食指、中指伸直 ≥ 150°，拇指离食指尖 ≥ 5 cm）0.2 秒或手丢失 0.7 秒，按钮回到卡片下方。不拿起来时，**没在捏合**的那只手拇指尖按住挂着的按钮约 0.12 秒也能拍（拇指要在按钮前 5 cm 到后 3 cm 之间；这只手刚松开捏合的 0.4 秒内不算）。拖动、缩放时和松手后 0.4 秒内按钮不起作用。阈值依据见 `ThumbPressConfig` 的 KDoc（真机录制 session-20261215-000704 回放）。卡片旁的面板"拍照"、空格键也可以拍照。PICO 应用里前几次（`CardSettings.CABLE_HINT_SHOTS`）按钮旁有提示"捏住按钮，拇指按下拍照"，按下有系统快门声。
  - 默认 `CableShutterConfig` 按真机深度调的；桌面模拟器的深度是估算的，戳按钮的深度范围（`pokeDepthFront` / `pokeDepthBehind`）应放宽。
  - `sim.log` 里以 `CARD` 开头的行记录抓取、松开、缩放、焦段变化、按下、拍照；拍照时在 `snapshots/` 存一张 `card-*.png`。卡片模式下录制的每一行末尾带 `;M=card`，`replay` 会用卡片逻辑回放（按默认卡片设置，页面上改的形状和焦段不在录制里）。
- **已知的近似处理**：手的远近是根据掌宽估算的；摄像头被当成用户的眼睛（视场角可以在页面上调）；左右手按画面位置区分。真机上这些都由 PICO 的手部追踪直接提供。

### 下一步
在桌面模拟器上验证双手 L 形 → 矩形 → 倒计时拍照，然后调整阈值；头显到手后，再决定怎么把真机数据接到 `gesture-core`。
