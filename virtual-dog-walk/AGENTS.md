# 虚拟遛狗（Virtual Dog Walk）· 项目说明

PICO Spatial SDK（Kotlin）应用。产品设想、玩法决定和小狗模型的做法见 `项目构想.md`，先读它。

## 现在做到哪了

当前主线是 PICO 真实房间版「小柴到家」，通过 `./gradlew -ProomMR=true :app:assembleDebug` 构建。`-PparkSim=true` 单独构建 PICO 虚拟公园。默认构建保留早期原地走路演示，下文的 `HomeStage`、模型和安装示例仅对应早期演示。接手迁移先读 [README](README.md)、[房间版说明](docs/room/README.md) 与 [动作清单](docs/park/daily-behavior-checklist.md)。

房间版与公园版通过 `Main.kt` 分别进入 `RoomStage.kt`、`ParkStage.kt`，共享 `park/` 中的寻路、自主行为和骨骼控制，使用 `app/src/park/assets/park/shiba.glb`。`room/` 处理空间扫描、可行走地面和拍地检测。保持原始高模不变。最新手势版尚未在真机复测。

## 为什么是这个结构

- 用 `pico-cli project create --template stage` 生成。选 stage 是因为后续要用空间网格、物理和手部追踪，这些只在 Full Space 可用。
- 3D 内容用 `SpatialView` + ECS（不是 `SpatialModelView`），因为小狗之后要有行为、碰撞和程序化控制。
- 小狗模型用 GLB，不用 USD：一个文件里要放多段骨骼动画（Walk、Idle，以后还有跑、坐等），运行时按名字切换。

## 关键文件

| 路径 | 作用 |
| --- | --- |
| `app/src/main/java/.../Main.kt` | 应用入口，声明 `DefaultStage`，外层包 `PicoTheme` |
| `app/src/main/java/.../content/HomeStage.kt` | Stage 内容：加载小狗、放到地板上、按名字播放动画片段。日志标签 `DogWalk` |
| `app/src/main/AndroidManifest.xml` | Stage 启动样式（`pico.spatial.stage.style` = 1，Mixed） |
| `app/src/main/assets/models/shiba-e2-claude.glb` | 应用实际加载的小狗模型，是 `models/black-shiba-e2-claude/shiba-e2-claude.glb` 的副本 |
| `models/black-shiba-e2-claude/` | 黑柴E2-claude：E2 原版的头显运行版（减面 + 动画），当前采用。细节见该目录 README |
| `models/black-shiba/` | Codex 做的黑柴原版和 E2 系列（E2、下巴精修、颈部精修），高模，不要改动 |
| `tools/black-shiba-e2-claude/build_runtime.py` | 从 E2 副本生成 E2-claude：减面、削减针毛、缩贴图、做 Walk / Idle / Pant |
| `models/dog-a/` | 路线 A 的小狗（AI 生成外形 + 脚本绑定），备用，`assets` 里仍留着 `shiba-a.glb` |
| `models/dog-b/` | 路线 B 的小狗（全代码建模），备用 |
| `tools/dog-a/rig_dog_a.py` | 清理静态模型、加骨骼、蒙皮、做 Walk 和 Idle、导出 GLB |
| `tools/dog-a/inspect_glb.py` | 统计 GLB 并渲染预览图 |
| `references/` | 参考视频和抽帧，不提交 git |

## 小狗模型的约定

- glTF 坐标：+Y 向上，面朝 +Z，脚底在 y = 0，原点在四脚之间的地面上，身高约 0.53 m。
- 动画片段名（E2-claude）：`Walk`（0.6 秒，原地走，对应前进速度 0.457 m/s）、`Idle`（3 秒）、`Pant`（2 秒，张嘴喘气摇尾巴）。代码里按名字取，不要按下标。
- 模型里有三个蒙皮网格（身体、眼口胡须、针毛），播放动画要对每个都调用一次，`HomeStage.kt` 已经这样做。
- 重新生成模型后，要把 `models/black-shiba-e2-claude/shiba-e2-claude.glb` 再复制到 `app/src/main/assets/models/`。
- Stage 坐标：原点在头显正下方的地面，+Y 向上，+Z 朝向用户，单位米。

## 规则

- 所有 2D 界面只用 SpatialUI（`com.pico.spatial.ui.design.*`），根节点包 `PicoTheme`，颜色和字体走主题角色。不用 Material / Material3。
- SDK 版本以 `gradle/libs.versions.toml` 里声明的为准，不要擅自升级。
- 包名 `com.example.virtualdogwalk.p4e7a91c2` 是临时的演示用包名，正式参赛或上架前要换；换了之后就是另一个应用。

## 构建和运行

本机没有系统级的 Java，构建要用 pico-cli 自带的 JDK 21：

```bash
export JAVA_HOME=~/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home
./gradlew assembleDebug
# 产物：app/build/outputs/apk/debug/app-debug.apk
```

安装和启动（2026-12-15 在模拟器 `Pico_Emulator_6_3` 上验证过）：

```bash
pico-cli emulator start --avd Pico_Emulator_6_3        # 设备 id 是 emulator-5554
pico-cli app install app/build/outputs/apk/debug/app-debug.apk --replace --device emulator-5554
pico-cli app launch com.example.virtualdogwalk.p4e7a91c2 --device emulator-5554
pico-cli app logcat --device emulator-5554 -t DogWalk -n 20
pico-cli emulator stop --avd Pico_Emulator_6_3         # 用完关掉，模拟器很占 CPU/GPU
```

正常启动时日志里依次出现 `Dog loaded and placed at ...`、`Clips: [Walk, Idle]`、`Playing 'Walk' valid=true`。

模拟器上的几个坑：

- 第一次用命令启动应用时，系统的应用列表浮层可能还盖在前面（带"返回主界面"按钮）。发一次返回键就能关掉：`pico-cli shell input keyevent 4 --device emulator-5554`。先截图确认浮层真的在；没有浮层时发返回键会把应用退到后台，狗就看不到了，需要重新 launch。
- 想凑近看小狗：`pico-cli camera move --device emulator-5554 --text "move forward 1.15 meters, move down 0.95 meters, look down 20 degrees" --screenshot <路径>.png`。
- 平视时看不到脚边的东西。要看小狗，把相机往下转：`pico-cli camera move --device emulator-5554 --text "look down 30 degrees" --screenshot <路径>.png`，看完 `pico-cli camera reset --device emulator-5554`。
- 模拟器包 `~/Library/PICO/sdk/6.3/emulator/source.properties` 里的 `Pkg.Revision` 原本写的是 6.3.0，和安装记录的 6.3.1 对不上，导致创建实例失败。已手动改成 6.3.1，原文件备份为同目录下的 `source.properties.bak-6.3.0`。重装模拟器后如果又报 `No installed version matches '6.3.0'`，就是这个问题。

首次运行的截图在 `docs/evidence/`。

## 早期里程碑（已实现，保留作历史记录）

1. 让小狗真的走起来：按走路速度移动根节点，切换 Walk 和 Idle。
2. 搭 `项目构想.md` 第 10 节的小公园场景和环境接口（可行走区域、碰撞体、语义表面）。
3. 视野右侧的悬浮操作面板（飞盘、小球、喂食、牵绳）。
