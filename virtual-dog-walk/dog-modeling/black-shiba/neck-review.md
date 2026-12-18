# 评审实例 · 黑柴前颈 · 2026-12-15

[空白评审单](../templates/review.md)　·　[版本清单](assets.json)　·　[三角度对照](../../models/black-shiba/e2-neck/reference.jpg)

这是根据反馈、脚本和已有验收文件补记的案例。日期取自本机工程和检查文件。

| 基本信息 | 这一轮的记录 |
| --- | --- |
| 个体与版本 | black-shiba · 下巴精修 chin → 颈部精修 neck |
| 对比文件 | [父版 GLB](../../models/black-shiba/e2-chin/shiba-chin.glb) 的 SHA-256 前 12 位为 `4bf8caa35eec`， [候选 GLB](../../models/black-shiba/e2-neck/shiba-neck.glb)为 `fa6b2e747a52`。完整摘要见版本清单 |
| 用户反馈 | 下巴变好后，脖子正前方仍有像喉结的凸起。希望参考原视频缩小一点 |
| 最小改动 | 收回下颌以下、胸部以上的突出部分，随表面调整毛根、毛向和蒙皮 |
| 明确保留 | 上一轮下巴、嘴角、口内、眼部、胡须、胸斑和区外毛发 |
| 判断依据 | 单看正脸，白毛边界容易被误认成几何突起。先匹配侧面，再看另外两帧白毛的范围 |

## 评审时看的三组证据

| 视角／动作 | 参考 | 固定条件和检查重点 |
| --- | --- | --- |
| 侧面 | [原片 4.41 秒](../../models/black-shiba/e2-neck/frames/4.41.png) · [前后局部放大](../../models/black-shiba/e2-neck/comparison.jpg) | 两版共用相机灯光与姿势，观察喉部最突出点到胸口的切线。录屏的头部俯仰略有差异 |
| 斜前、正面 | [14.20 秒](../../models/black-shiba/e2-neck/frames/14.20.png) · [15.45 秒](../../models/black-shiba/e2-neck/frames/15.45.png) · [三列对照](../../models/black-shiba/e2-neck/reference.jpg) | 白喉毛的宽度、两侧下颌、黑颈巾和胸纹有无连带改变 |
| 抬头张嘴、低头、转头 | [两版试摆](../../models/black-shiba/e2-neck/motion.jpg) | 低头时前颈会不会折进胸口，抬头时毛根会不会脱离皮肤。原片没有完全相同的姿势 |

## 制作与复测

- [修形](../../tools/black-shiba/neck_build.py)先抬起向下翻的局部表面，再沿前后方向平滑收回，最大约 15.2 毫米。更新 4,798 根毛。未重新提交生成任务。
- [镜头与姿势](../../tools/black-shiba/neck_views.py)和[制图](../../tools/black-shiba/neck_sheets.py)保留了复查参数。历史脚本修订号未单独记录。
- [保护范围](../../models/black-shiba/e2-neck/preservation.json)按 GLB 米制坐标核对。主体检查框为 X ±0.040、Y 0.340 至 0.403、Z 0.241 至 0.293。该框用于比较修改范围，实际修形使用更细的渐变区域。三张内嵌贴图一致，口腔等细节和框外主体坐标保留。
- [局部互穿](../../models/black-shiba/e2-neck/neck-poses.json)检查了中立、抬头、低头、左转、右转，五项各 0 对。[工程检查](../../models/black-shiba/e2-neck/checks.json)与[回读试摆](../../models/black-shiba/e2-neck/deformation-check.txt)记录了 IK、眼口与毛发随动。

## 结论

**人工结论为 `accept`，范围限于当前外观。** 用户认可该版本，后续公园从此版制作运行副本。局部保护和五姿势测试通过。侧面下颌仍略厚，白毛分界比原片清楚。未测物理头显性能，未验证所有极限动作。

若只改胸斑颜色，从 neck 另存并重查相邻针毛取色。若再动下颌轮廓，还要重跑口内开合、牙舌随动、前颈姿势和叼球接触。
