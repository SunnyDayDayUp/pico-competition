# 小柴的自主行为

[日常动作清单和实拍时间点](../../../../../../../../../../docs/park/daily-behavior-checklist.md) · [动作概率和种子复现](../../../../../../../../../../docs/park/autonomous-behavior.md)

`BehaviorProfile` 的 `catchUpRange` 控制主人走远时提前追赶的最小距离，8 米范围仍由 `ownerRange` 控制。`burstExcitement` 和 `burstFatigueLimit` 决定何时尝试在快跑途中折返，`inviteAfter` 决定多久没互动时开始提高邀玩的权重。四项初值仍可直接在网页上试调。

这个 Kotlin 包由网页和 Android 公园共用。网页默认播放原来的演示。按「自主」可激活决策，或在配置了环境的 Kotlin 宿主里调用 `ParkSession(seed, profile).enableAutonomy()`。默认 PICO 示例的入口和操作保持原样。网页版的参数和读数在 tools/park/web/mind.js，接线在 Bridge.kt。

## 三个调整入口

| 文件 | 修改内容 | 当前约定 |
| --- | --- | --- |
| [BehaviorProfile.kt](BehaviorProfile.kt) | 初值、变化速率、感知距离、动作权重和冷却时间 | 内部数值 0 到 1，网页显示 0 到 100，距离为米，时间为模拟秒 |
| [Perception.kt](Perception.kt) | 可探索点、冲刺直线、气味目标和新鲜度 | 采样 16 个方向。按地面净空、主人距离和最近去过的位置筛选。树、矮篱、花坛、水碗、狗屋及长椅附近可以调查 |
| [AutonomousBehavior.kt](AutonomousBehavior.kt) | 行为优先级、可选条件、分数、退路 | 在动作边界按分数抽取一次，同一意图连续出现会降权。输出当前意图、原因、目标和决策次数 |

例如，想让一只小狗更爱停下来闻，先增加嗅闻权重，保持种子和其他参数不变。若改变后仍然很少嗅闻，检查附近有没有可以安全走近的目标，以及冷却期是否结束。

```kotlin
val profile = BehaviorProfile(
    weights = BehaviorProfile.Weights(sniff = 2.3),
    cooldowns = BehaviorProfile.Cooldowns(sniff = 4.0)
)
val session = ParkSession(seed = 7319, profile = profile)
session.enableAutonomy()
```

## 一次决策

[ParkSession](../DogSimulation.kt) 每 1/90 秒完成一轮移动、姿势和球的更新，再调用 `mind.tick`。演示和手动模式只更新读数。自主模式下，同一组读数还影响行为选择、摇尾速度和呼吸节奏。

- 兴奋度随快跑、追球、邀玩和抚摸上升，休息时回落。兴奋且有空地时更可能快跑。
- 疲劳度按移动距离、速度和上下台事件累积。高疲劳抑制剧烈动作。在可停下的决策点达到 78 时进入恢复，降到 33 后重新选择。已在空中、叼持或执行玩家命令时先安全完成。
- 好奇心随时间、移动增长，嗅闻消耗好奇心。记忆默认保留最近 26 秒内最多 12 个去过的点，减少反复调查同一处。
- 亲密度随陪伴、摸头和在主人附近放回球而上升。亲密度较高时更可能靠近主人或邀请玩耍。远离时缓慢趋向个体初值。本版不做跨场次存档。

先尊重用户指令和运动状态。距离主人超过 8 米时，在可打断的决策点优先靠近。其余情况评估探索、调查后嗅闻、原地嗅闻、快跑、跳台、靠近主人、邀玩、拾回静止的小球和休息。无法执行时短暂等候后再评估。实际移动和拾球交给现有 [DogSimulation](../DogSimulation.kt) 和 [导航](../Navigation.kt)，决策层不直接改坐标。

自主模式从入口启动时会在草地上放一颗球。球仍在飞、滚动、被叼住或已经送到主人身边时不再主动取回。捡球使用当前球的位置，不替玩家反复扔球。邀玩使用短暂的低肩、抬头和摇尾动作。现场感知来自模拟器提供的地面、物体、主人与玩具状态，尚未接入真实房间识别。

## 复现与验证

每个实例用独立的 Xorshift32 序列，仅在决策时取随机数。记录种子、初值、版本、环境和外部操作的模拟时刻。拖动回看读取历史帧，不消耗随机数。改变渲染帧率不会单独触发新决策。尽量按相同模拟时间对照，慢放和页面切到后台会改变墙钟时间。

从 virtual-dog-walk 目录执行，依赖和构建环境见 [模拟器说明](../../../../../../../../../../simulator/README.md)。

```bash
npm --prefix tools/park test
npm --prefix tools/park run build
node tools/park/check-autonomy.mjs
node tools/park/check-skin.mjs
node tools/park/check-gait.mjs
```

JVM 测试覆盖同种子、不同种子、远离主人、疲劳恢复、手动指令、台上停留、排队切换和狭小房间。网页测试检查 13 个种子各 120 秒、相同模拟时刻的帧率一致性、参数校验和历史状态。换了行为权重后可以保留这些约束，具体的行为顺序允许改变。
