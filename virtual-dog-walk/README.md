# Virtual Dog Walk · 小柴到家

接手真实环境迁移，请从 [RoomStage.kt](app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/RoomStage.kt) 和 [房间版说明](docs/room/README.md) 开始。已有单层地面扫描、避障、黑柴自主行为、捡球、拍地卧下和摸头。最新的手部交互只通过模拟输入和离线构建验证，真机复测暂停。

## 拉取项目

在新的工作目录中执行。以下命令只检出 `virtual-dog-walk/`，跳过建模大文件。运行模型、网页和测试已在普通 Git 文件中，日常 PICO 迁移不需要 Blender。

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone --single-branch --depth 1 --no-checkout --branch project/virtual-dog-walk https://github.com/SunnyDayDayUp/pico-competition.git pico-dog
cd pico-dog
GIT_LFS_SKIP_SMUDGE=1 git sparse-checkout set --no-cone '/virtual-dog-walk/'
GIT_LFS_SKIP_SMUDGE=1 git checkout project/virtual-dog-walk
cd virtual-dog-walk
```

只有编辑建模源文件时才需要 Git LFS。在仓库根目录执行 `git lfs pull --include="virtual-dog-walk/models/black-shiba/e2-neck/**"` 可取回颈部精修工程及配套预览。拉取全部建模资产可用 `git lfs pull`。原始参考录屏、构建目录、签名密钥和本机 SDK 配置不随仓库分发。

## 先选运行入口

| 目标 | 从 `virtual-dog-walk/` 执行 | 验证点 |
| --- | --- | --- |
| PICO 真实房间 | `./gradlew -ProomMR=true :app:assembleDebug` | 应用「小柴到家」，包名以 `.room` 结尾 |
| PICO 虚拟公园 | `./gradlew -PparkSim=true :app:assembleDebug` | 应用「小柴公园」，包名以 `.park` 结尾 |
| 早期原地演示 | `./gradlew :app:assembleDebug` | 仅用于排查加载和原始动画问题 |
| 网页完整模拟器 | 浏览器打开 [simulator/shiba-park.html](simulator/shiba-park.html) | J 上下台、双击空地卧下、空格回看、L 慢放 |
| 网页分享版 | 浏览器打开 [demo.html](demo.html) | 直接互动，省去录制和调试面板 |

所有 Android 模式都写入 `app/build/outputs/apk/debug/app-debug.apk`，后一次编译会更新这个文件。构建时只选一种模式。真实房间版包名为 `com.example.virtualdogwalk.p4e7a91c2.room`。安装、授权与日志步骤见[真机复测清单](docs/room/README.md)，得到设备使用者确认后再实测。

## 编译和自检

下面以 macOS / Bash 为例。准备 JDK 21、Android SDK Platform 35、Build Tools 35.0.0 和 PICO 开发环境，保持仓库的 Spatial BOM 6.3.4、Kotlin 2.1.20 和 Gradle Wrapper 8.13。使用已有的 `JAVA_HOME` 和 `ANDROID_HOME`，或按实际安装位置配置它们。首次构建需要访问依赖仓库。

```bash
export JAVA_HOME="$(/usr/libexec/java_home -v 21)"
export ANDROID_HOME="$HOME/Library/Android/sdk"
./gradlew -ProomMR=true :app:assembleDebug
```

如果使用 PICO CLI 自带 JDK，直接把 `JAVA_HOME` 指向相应 JDK 的 `Contents/Home`，例如 `$HOME/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home`。Android SDK 也可使用本地的 `local.properties` 指定 `sdk.dir`。

重建网页需要 Node.js、npm、Python 3、curl 和 shasum。先完成上面的 Android 构建，为脚本准备 Kotlin 编译器缓存。在本目录执行

```bash
npm --prefix tools/park install --no-package-lock
npm --prefix tools/park test
npm --prefix tools/park run build
node tools/park/check-autonomy.mjs
node tools/park/check-gait.mjs
node tools/park/check-skin.mjs
npm --prefix tools/park run preview
```

浏览器访问 [本机模拟器](http://127.0.0.1:8773/)。重建分享版另用 `npm --prefix tools/park run demo`。网页重建会刷新生成的 HTML，提交前检查差异。

## 推荐接手顺序

1. 阅读 [项目约定](AGENTS.md)、[房间版说明](docs/room/README.md) 和 [上下台与拍地](docs/park/jump-and-pat.md)。[项目构想](项目构想.md)记录早期规划。
2. 按 [Main.kt](app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/Main.kt) 对照三种启动入口。`room/RoomScan.kt` 接收地面与网格，`RoomFloor.kt` 处理可通行区域，`RoomSession.kt` 连接动作与房间，`PatDetector.kt` 识别单手两拍。
3. 复用 [共享 Kotlin 行为与骨骼](app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/park/) 和 `app/src/park/assets/park/shiba.glb`。当前房间版只支持已扫描的单层地面。公园的固定跳台、台面朝向和边缘坐标不能直接套到家具上。
4. 按 [RoomChecks.kt](tools/park/RoomChecks.kt) 复测空扫描、障碍、重扫、手势与恢复。待允许真机测试后优先验证坐标、地板高度、手部追踪和落脚位置，再考虑真实家具、遮挡与性能。
