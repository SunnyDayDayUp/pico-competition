# 小柴到家 · PICO 混合现实版

本版用现实透视和空间扫描替换公园场景，应用包为 `com.example.virtualdogwalk.p4e7a91c2.room`。它与网页、公园调试版和原有的站立演示分别运行。APK 只带黑柴与球两个 GLB。

## 在头显中体验

1. 戴上头显，打开「小柴到家」。首次启动时，系统请求「空间数据」权限，允许后应用才能接收平面和网格。若没有弹窗，点面板上的「允许空间识别」，或在系统应用权限中开启。
2. 在原地慢慢看向前方地面，再转头观察墙角和家具边缘。优先选一片能容纳小柴的连续空地。没有足够地面时，界面会继续显示扫描提示。
3. 小柴出现后会自主探索。面板提示它相对你的方位和距离。点小柴可以摸头，面板提供召回、摸摸、扔球、快跑、闻闻、等候和自主。等候后点「自主」恢复探索。
4. 扔球沿当前头显朝向选择落点，空间受阻会缩短距离或取消。快跑需要至少一段约 2 米长的畅通直道。

## 拍地与卧下

手势调试包为 `build/room/shiba-room-pat.apk`。这一轮只做了离线编译、签名检查与模拟输入，未安装到头显。此前的 `shiba-room.apk` 保持原样。

1. 点「开启拍地」，在系统提示中按需允许手部追踪。未开启时仍能用面板。关闭拍地会停止订阅。
2. 一只手掌心向下，在已扫描的同一块空地上方连续轻拍两次。低点可离地约 8–20 厘米，拍与拍之间抬起约 10–15 厘米，无需碰到地板。小柴会绕开障碍，抵达后面向你卧下。
3. 点小柴、点「摸摸」，或在手部追踪开启时把张开的手掌轻放到虚拟头顶附近。小柴保持卧姿，手掌接近触发一段抚摸动作。换地点再拍两次可重新定位，点「自主」继续探索。

[拍地检测和模拟验证](../park/jump-and-pat.md)记录了当前手势阈值和未验证项。系统手部追踪能力见 [PICO 开发文档](https://developer.picoxr.com/document/spatial-sdk/hand-tracking/)。

## 实现与限制

- [RoomStage](../../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/RoomStage.kt) 在 Full Space 的 Mixed 模式中监听头显位姿，并把空间坐标转换成实体根节点坐标。通过骨骼名称驱动三个蒙皮。
- [RoomScan](../../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/room/RoomScan.kt) 在系统授予 `com.picovr.permission.SPATIAL_DATA` 后订阅 `PlaneTrackingManager` 和 `MeshTrackingManager`，读取已有锚点并处理后续增删。应用不保存房间网格或上传现场画面。
- [RoomFloor](../../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/room/RoomFloor.kt) 按地面三角形投影面积估计一个主地面高度。每格 8 厘米，地板及很接近地面的水平扫描面可通行，墙、物体及未扫描区阻挡路径。仅用于虚拟狗的寻路，不能替代头显安全边界。
- [RoomSession](../../app/src/main/java/com/example/virtualdogwalk/p4e7a91c2/room/RoomSession.kt) 沿用公园的动作、A* 和行为模块，缩短室内探索的距离。空间更新时重新检查路径。当前位置失效时隐藏小柴，重新寻找可用落点。
- 当前只走单层地面。未启用跳上真实家具、楼梯、完整的现实遮挡、连续手部抚摸或按真实手速投球。地面高度和障碍物的可靠性取决于扫描质量，细腿、玻璃或移动物体有可能漏检。界面显示的是离头显的水平距离。

## 构建与复测

在 `virtual-dog-walk` 根目录执行，先用 `pico-cli device list` 核对设备，设置 `DEVICE` 为目标真机的设备号。保留接收者亲自同意空间权限的步骤。

```bash
export JAVA_HOME="$HOME/.pico/primer-cli/jdk/jdk-21.0.13.1+2/Contents/Home"
./gradlew -ProomMR=true :app:assembleDebug
pico-cli app install app/build/outputs/apk/debug/app-debug.apk --replace --device "$DEVICE"
pico-cli app launch com.example.virtualdogwalk.p4e7a91c2.room --device "$DEVICE"
pico-cli app logcat --device "$DEVICE" -t ShibaRoom -n 30
npm --prefix tools/park test
```

2026-12-17 首轮验证

- [x] 真机 B3110，系统 6.3.1，安装并启动。日志确认 `ready skins=3 menu=true`，系统已弹出空间权限请求。
- [x] PICO 6.3.1 模拟卧室返回 105 个锚点，`skeleton applied=3/3`，自主活动及点击快跑均有位移。[模拟器画面](emulator-room.png) · [节选日志](emulator-log.txt)
- [x] [合成房间测试](../../tools/park/RoomChecks.kt)覆盖空扫描、桌面、竖墙、绕行、更新后取消受阻路线、捡球、等候和恢复。90 秒内移动约 50 米。
- [ ] 真机戴上头显后检查授权、地面和避障。需依次确认 `permission=true`、`floorCells` 大于零、`spawn`、`skeleton applied=3/3` 和运动中持续增长的 `distance`，再在真实视野中检查落脚和绕行。
