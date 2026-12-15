# PICO Space Program 2026 · Pathfinder 参考仓库介绍

> 来源页面：https://spaceprogram-cn.picoxr.com/#pathfinder
> 整理时间：2026-12-11。仓库描述来自各仓库的 GitHub 简介、README 和项目文件。

Pathfinder 板块按三个参赛方向给出了参考仓库，正好对应大赛的三个赛道：

| 方向（页面 Tab） | 对应赛道 | 技术栈 | 仓库数 |
| --- | --- | --- | --- |
| Android Kotlin Compose | Spatial 空间应用创作（最佳 PICO Spatial 空间应用） | Android Studio + Kotlin + Jetpack Compose + PICO Spatial SDK | 9 |
| PICO Unity SDK Spatial | Unity 空间应用创作（最佳 Unity 空间应用） | Unity 6 + PICO Unity SDK（SpatialAdapter） | 1 |
| Unity / Unreal OpenXR SDK | 沉浸内容创作（最佳沉浸内容创作） | Unity / Unreal + PICO OpenXR 插件 | 2 |

---

## 一、Android Kotlin Compose（PICO Spatial SDK Samples）

页面说明：不用从零学 3D 引擎，用 Android Studio、Kotlin Compose 和 Spatial SDK 就能做空间窗口应用。

这些示例都运行在 **PICO OS 6** 上，每个都是完整的 Android Studio 工程，可以在 **PICO 模拟器**里运行。只有 Spatial Mesh 和 Spatial ML 必须用真机。大多数示例采用 MVVM 和 ECS（实体组件系统）架构。场景资源由 PICO Spatial Editor 打包成 `editor-asset.bundle`，运行时加载。

### 1. Sample Pages：[PICO-Spatial-SDK-Samples](https://github.com/Pico-Developer/PICO-Spatial-SDK-Samples)
**示例总目录 / 导航页**，本身不包含代码。它列出下面 8 个示例，附有快速上手步骤、学习资源和技术支持渠道。建议第一个看。

### 2. Welcome Space：[PICO-Spatial-SDK-Sample-WelcomeSpace](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-WelcomeSpace)
**综合入门示例（最推荐从它开始）**。这是一个"家具浏览与布置"应用：
- 在平面窗口（Planar WindowContainer）中浏览家具目录
- 打开体积窗口（Volumetric WindowContainer）近距离查看 3D 模型，支持拖拽旋转、捏合缩放、自动旋转和灯光开关
- 进入沉浸式 Stage（Full Space）房间场景，把家具放到预设锚点上，放置时有菲涅尔高亮反馈
- 涉及的知识点：WindowContainer 与 Stage 的生命周期、跨容器传参（bundle）、IBL 环境光、ECS 自定义系统、协程异步加载

一个示例就覆盖了 Spatial SDK 最核心的几块：**窗口容器、Stage、ECS、Spatial Editor 资源管线**。

### 3. Animation：[PICO-Spatial-SDK-Sample-Animation](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-Animation)
**动画示例**。演示内容：
- 加载 GLB / USDZ 模型
- **骨骼动画**（多个动画状态切换）
- **补间动画**（Tween，对 Transform 和材质属性做插值）
- 播放控制：播放、暂停、调速、状态管理
- 动画资源随 Android 生命周期正确加载和释放

### 4. Physics：[PICO-Spatial-SDK-Sample-Physics](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-Physics)
**物理示例**，用"推多米诺骨牌"来演示：
- 刚体动力学：重力、动量、摩擦
- 碰撞检测与响应
- 碰撞回调：骨牌被撞后动态更换材质
- 多米诺连锁反应

### 5. Spatial Video：[PICO-Spatial-SDK-Sample-SpatialVideo](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-SpatialVideo)
**空间视频播放示例**：
- SBS（左右格式）立体 3D 视频，支持 4K / 8K
- 两种模式：平面视频面板，以及 360° 球面沉浸模式
- 播放控制：播放/暂停、进度拖动、音量、切换沉浸模式
- 用 Shader Graph 做材质特效，用 PICO 设计规范做 3D UI

适合做视频、影音类空间应用时参考。

### 6. Spatial Audio：[PICO-Spatial-SDK-Sample-SpatialAudio](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-SpatialAudio)
**空间音频示例**。场景是一片丛林，有一只鸟在飞：
- **环境音**（丛林氛围声）加 **对象音源**（声音挂在鸟这个实体上，随它在空间中移动）
- 鸟的飞行轨迹由 ECS 系统驱动（圆周飞行加上下浮动）
- 平面控制面板可以分别开关环境音和鸟鸣
- 音频资源由 ViewModel 统一管理加载、缓存和释放

### 7. Spatial Mesh：[PICO-Spatial-SDK-Sample-SpatialMesh](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-SpatialMesh)
**空间网格 / MR 示例（需要真机）**：
- 实时扫描真实环境的表面网格，用半透明线框渲染
- 扫描到的网格同时用作静态碰撞体
- 用头显朝向瞄准、发射物理弹丸，弹丸会和真实墙面、家具发生碰撞
- 根据碰撞事件计分并播放空间音效；用对象池减少 GC 卡顿
- 涉及网格追踪的生命周期，以及锚点的增量更新（新增、更新、移除）

适合做"虚实交互"类 MR 应用。

### 8. Spatial ML：[PICO-Spatial-SDK-Sample-SpatialML](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-SpatialML)
**端侧机器学习示例（需要真机）**。一个仓库里有 9 个独立 App，基于 SpatialML 和 SecureMR 隐私沙箱，读取透视摄像头画面，在本地做推理：

| App | 演示内容 |
| --- | --- |
| SpatialMLHelloApp | 入门：检查服务连接，显示摄像头画面（不用模型） |
| SuperResolutionApp / SuperResolutionPipelineApp | Real-ESRGAN 超分辨率放大，可选接入 LLM 视觉问答（VQA） |
| StylizedApp / StylizedPipelineApp | 画面风格迁移 |
| FaceMediaPipePipelineApp | MediaPipe 人脸检测 |
| FaceLandmarkerApp | 478 个人脸关键点、头部姿态和表情，配合人脸网格和 8 种特效 |
| PosePipelineApp | 人体姿态估计，用关节和骨骼线显示 |
| MnistWildPipelineApp | 摄像头中的手写数字识别 |

推理图有两种构建方式：用 Kotlin API 构建，或加载声明式 Pipeline 包。需要 JDK 21、Android SDK 35 和 Git LFS（模型文件用 LFS 存储）。

### 9. Spatial UI：[PICO-Spatial-SDK-Sample-SpatialUI](https://github.com/Pico-Developer/PICO-Spatial-SDK-Sample-SpatialUI)
**空间 UI 组件示例**，基于 Jetpack Compose 的声明式多窗口界面：
- 应用框架：`launch(::mainApp)`、`SpatialAppScope`、`DefaultWindowContainer`
- 窗口系统：子窗口（Subwindow）、窗口边缘工具栏（Toolbar）、空间弹窗（SpatialPopup）、标题栏（TitleBar）
- 空间导航：左侧 TabBar、**视线跟随**（`followViewpoints`）、侧边导航
- 引导与反馈：Coachmark、Snackbar、进度条
- 基础组件：按钮、开关、滑块、输入框、Chip、菜单等
- 设计系统：PicoTheme 和 **Vibrant 毛玻璃材质**

评分标准写明"多窗口是基本要求"，所以这个仓库对所有 Spatial 应用都很有参考价值。

---

## 二、PICO Unity SDK Spatial（PICO Unity Spatial Samples）

页面说明：用 PICO Unity SDK 的 Spatial 能力，开发和现实环境共存的轻量空间应用。

### [Unity-Spatial-Samples-ForProjectSwan](https://github.com/Pico-Developer/Unity-Spatial-Samples-ForProjectSwan)
**Unity 版空间应用示例合集**（仓库名里的 "Project Swan" 推测是 PICO 新设备或系统的项目代号）。**仓库没有 README**，以下内容根据项目文件整理：

- **引擎版本**：Unity 6（6000.3.25f1），URP 渲染管线
- **核心依赖**：
  - `com.bytedance.pico.spatialadapter`：PICO Unity SDK 的 **SpatialAdapter**，作用是把 Unity 内容适配成空间应用
  - `com.bytedance.pico.xr`：PICO Unity XR SDK
  - PICO 维护的 glTF 导出器和 USD SDK（用于导出空间资源）
  - `Unity-MCP-Extensions`：PICO 的 Unity MCP 扩展，可以配合 AI 助手使用
- **场景结构**：
  - `Entry`：大厅入口，用环形场景选择器进入各个子场景
  - `Rooms/BirdandBlocks`：小鸟与积木
  - `Rooms/PlaneCommander`：指挥飞机的小游戏
  - `Rooms/RobotRunner`：机器人跑酷，可以用捏合拖动锚点、引导机器人
  - `Rooms/SpatialUI`：空间 UI 控件示例（按钮、下拉框、滑块等）
  - `Model`：模型展示
- **交互方式**：通过 `SpatialInputSupport` 读取空间输入，支持直接捏合（Pinch）和间接捏合（IndirectPinch，即视线加手势），并用统一的 `ISpatialPointer` 接口分发给可交互物体

适合熟悉 Unity、又想做"轻量空间应用"（不是全沉浸 VR）的团队。

---

## 三、Unity / Unreal OpenXR SDK（PICO Unreal / Unity OpenXR SDK Samples）

页面说明：基于 OpenXR 标准，用 Unity 或 Unreal 深入使用 MR 能力，做全沉浸式体验。

### 1. PICO XR Support：[picoxr/support](https://github.com/picoxr/support)
**PICO 开发者支持官方仓库，是一个 Demo 索引页**，汇总了大量 Unity 和 Unreal 示例项目的链接：

- **Unity Integration SDK Demos**：
  - MicroWar：全功能综合 Demo，覆盖 PICO Unity SDK 的核心特性
  - Body Tracking（腿部动捕）、Face Tracking（面部追踪驱动 Avatar）、Eye Tracking、Hand Tracking
  - Overlay（合成层）、VideoPlayer、Launcher、Advanced Guardian
  - 多人与平台服务：RTC 实时语音、Photon 状态同步、PlayFab 和 PICO 平台的成就与排行榜
  - VRTK 教程：VR 保龄球、农场场景
- **Unreal Integration SDK Demos**：
  - UE5 手柄交互、手势追踪、全身动捕
  - 平台服务：身份、好友、RTC 语音，成就与排行榜（已更新到 UE 5.6）
  - Haptic 触觉反馈、渲染技术示例

想找某个具体功能的 Unity/UE 实现时，可以先在这里查。

### 2. PICO UE5 OpenXR Sample：[picoxr/PICO_UE5_OpenXRSample](https://github.com/picoxr/PICO_UE5_OpenXRSample)
**Unreal Engine 5 + PICO OpenXR 插件的完整 VR 示例工程**：
- 版本：UE 5.4.4，PICO Unreal OpenXR Plugin 1.5.0
- **Main Hub**：VR 主菜单，用手柄射线选择关卡
- **手柄交互场景**：摇杆转视角、传送、呼出菜单、抓取和远程抓取、生成物理方块、粒子特效、射击、震动反馈
- **手势追踪场景**：不用手柄，用手势发射粒子、抓取物体、切换场景、改变手部颜色
- **全身追踪场景**：实时捕捉玩家全身动作，同步到虚拟 Avatar

适合用 UE 做全沉浸 VR 内容的团队作为起点。

---

## 选型建议

| 你的背景 / 想做的东西 | 建议起点 |
| --- | --- |
| 会 Android / Kotlin，想做原生空间应用（奖金最高的赛道） | WelcomeSpace → SpatialUI → 按需要看 Animation / Physics / Video / Audio / Mesh / ML |
| 熟悉 Unity，想做与现实共存的轻量空间应用 | Unity-Spatial-Samples-ForProjectSwan |
| 想做全沉浸 VR / MR 内容（Unreal） | PICO_UE5_OpenXRSample |
| 想做全沉浸 VR / MR 内容（Unity） | picoxr/support 中的 MicroWar 及各功能 Demo |

补充：
- 没有 PICO 设备也能参赛，Spatial SDK 示例大多可以在 PICO 模拟器中运行。Spatial Mesh 和 Spatial ML 需要真机，可以预约北京、上海、广州三地的线下真机调试（12/4–12/18 的周五至周日）。
- 评分中"完成度"一项写明：**开源、可被其他开发者二次开发会有额外加分**。作品需要提交 GitHub 仓库地址。
