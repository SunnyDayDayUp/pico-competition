# 《山月记》第一跨页 · 勒马听声与随从部件

从 `diorama-book` 目录运行。已用本机 Blender 5.3 和内置 Python 构建。构建会覆盖同一版本的输出，保留手改的 Blender 文件前请另存版本。注册前保存本书的修改。工作台自动读取已注册的新样板。

```bash
blender -b --factory-startup --python-exit-code 1 -P pipeline/motion.py
blender -b --factory-startup --python-exit-code 1 -P pipeline/farewell.py
blender -b --factory-startup --python-exit-code 1 -P pipeline/preview-farewell.py
python3 pipeline/register.py
python3 -m unittest discover -s studio
cd studio
npm run build
node desktop/test-glb.mjs
node desktop/test-live.cjs
```

- `stories/sangetsuki-demo/scenes/reunion.json` 记录版本、随机种子、相机和人马预留位置。建模坐标用厘米，Blender 文件用米，GLB 使用 Y 轴朝上。展开的书约 50 × 32 厘米。
- `paper.py` 生成纸面纤维和带顶点色的网格，`reunion.py` 构建山林。调整形状和密度后重新导出。桌面工作台中按物件名前两位显示中文部件名。
- `build.py` 在添加预览专用桌面、灯光和相机之前导出 GLB，再将可编辑场景存入故事的 `build` 目录，将正面、人马近景、斜侧和俯视渲染放入 `previews`。桌面实时预览单独打光，阴影和明暗会有差异。
- `register.py` 检查 GLB、内嵌纹理与顶点色，按内容哈希保存样板并更新前两页的 `prototype`，保留原有的确认记录。每个版本的文件和确认状态记录在 `prototypeHistory`。正式模型优先显示。旧版批注留在对应哈希下，样板不会进入正式资源包。
- `desktop/test-glb.mjs` 经本地接口读取 GLB，检查 Three.js 网格、五种预设视角和射线选点。Node 测试只读取 PNG 头，未验证 GPU 贴图和实际窗口。

## 样板记录

- V0.1 环境已确认。保留原来的 19 个网格、112,774 个三角面。部分枝叶采用双面薄片。
- V0.2 已确认。第一跨页共 28 个网格、120,002 个三角面。`figures.py` 在原地形上放置人马与灯具，灯纸用自发光材质，GLB 另带一盏点光源。第二页的 `farewell-scribe.glb` 是随从和矮案的独立部件，含 5 个网格、3,500 个三角面。纸上墨迹只用于表现笔触。两页样板均为静态。
- V0.3 样板已确认，开场虎影保留为独立待办。由 `motion.py` 读取已确认的 V0.2 场景，导出 38 秒单次播放的静音动作样板。30 个网格、120,200 个三角面、19 条轨道。叶子落到书外，头显端独立锚定仍待实现。头显端还要验证双眼视差、细线闪烁、面数和帧耗。全景沿用构图，单独设计写实材质。

重做前十秒的审阅视频时，依次用 Blender 后台模式运行 `pipeline/preview-motion.py` 和 `pipeline/encode-preview.py`。前者输出 240 帧至临时目录，后者合成 24 fps 的 H.264 视频。视频不进入正式资源包。


## 第二幕《临别嘱托》

由第一幕已确认的静态书页搭建。第二幕 V0.3 样板已确认，含 41 个网格、132,190 个三角面，长度 52 秒。以秒为单位，随从在 3.3 秒前收笔。19 至 29 秒，人物与风一起停住。约 32 秒袁傪点头。39 秒起近景依次折下，随后出现沿山路行进的人马。51 秒停在纸边余景。当前为无声预演，尚未配音对时。越界的芒草、薄雾和落叶是独立物体，头显端的房间锚定留给播放器。

```bash
blender -b --factory-startup --python-exit-code 1 -P pipeline/preview-farewell.py -- movie
blender -b --factory-startup --python-exit-code 1 -P pipeline/encode-preview.py -- farewell
```

审阅短片为 12 fps，按原速节选 1–5 秒、30–33 秒和 39–51 秒。完整版请在桌面工作台查看。

## 十二页长版 V0.6

先读 [连续性基准](../山月记-连续性与精修.md)。共享站位、比例和时长由 `continuity.py` 定义。构建和注册共用 `long_versions.py`。已确认的模型需要使用新版本号。手工编辑过的 Blender 源文件另存后再构建同版。用 `RUJUAN_OUT` 指向临时目录可隔离试渲。构建本身不会改动工作台书稿。

```bash
blender -b --factory-startup --python-exit-code 1 -P pipeline/long_build.py -- 1 2 3 4 5 6 7 8 9 10 11 12
python3 -B pipeline/register_long.py
blender -b --factory-startup --python-exit-code 1 -P pipeline/collection.py
python3 -B pipeline/register_collection.py
cd studio
npm run build
python3 -B -m unittest discover -s .
node desktop/test-long.mjs
node desktop/test-live.cjs
```

- `figures.py` 统一角色脸型、不同年龄与发式、衣褶及马具。`reunion.py` 和 `paper.py` 生成山路、远山、松针、芒草、书页与纸纹。`finishing.py` 负责跨页落叶和静帧布光，木桌不导出。
- `road_motion.py` 和 `valley_stage.py` 处理单路、跨页姿态、笔卷和红眼。第 9–11 页从 macOS 的 STHeiti 字体生成尾联，播放无需安装字体。`memories.py`、`memory_detail.py` 和 `blocking05.py` 处理第 4–8 页。
- 资产导出以 Blender 在指定时刻计算的实际网格为准。保留米制比例，将定格形状居中、落地并调整朝向。第 2 页的骑马组合连同骑者和缰绳导出。单独白马取第 3 页。一个条目可列出同一角色或道具在多页的相关时刻。独立 GLB 没有骨骼和动画轨道。
- `register_collection.py` 校验书稿引用、GLB、缩略图及来源哈希，沿用相同模型的审阅状态。资产登记在 `book.collection`，页面模型在 `book.assets`，批注按文件哈希存放。切勿把资产快照注册为整页正式模型。
- `desktop/test-long.mjs` 通过桌面接口和 Three.js 验证动画、共享几何、站位和全部资产。PNG 仅验证头信息。带窗口的 macOS 上可另运行 `node_modules/.bin/electron desktop/test-collection-ui.cjs` 检查真实 WebGL 交互。
- 选段用 `blender -b --factory-startup --python-exit-code 1 -P pipeline/review06.py -- all encode` 渲染。12 帧每秒，44 秒，静音。全景须在独立的沉浸场景中验证，第 12 页 GLB 只含空山。

## 十二页长版 V0.8 · 动作与接触检查

沿用上面的构建、登记、资产提取和桌面测试顺序。当前长版默认打开第 4 页。V0.8 的场景时间、正文、美术图和旧版批注仍由书稿管理。成片选段与检查命令都从绘本目录运行。

```bash
CURRENT=1 STEP=1 blender -b --factory-startup --python-exit-code 1 -P pipeline/contacts.py -- 1 2 3 4 5 6 7 8 9 10 11 12
(cd studio && node desktop/test-steps.mjs --build)
(cd studio && node desktop/test-steps.mjs)
blender -b --factory-startup --python-exit-code 1 -P pipeline/compare08.py
blender -b --factory-startup --python-exit-code 1 -P pipeline/review08.py -- all encode
```

- `footwork.py` 根据身体的行进、转弯和比例计算落点，向路面投射射线，在书本坐标系中固定支撑点。第 6 页按实际台阶落脚。第 7 页在过溪前和伏地后分别计算手脚的支撑相位。
- `contacts.py` 以 Blender 求值后的三角网格检查指定人物与外部物件。默认每 12 帧采样一次，STEP=1 覆盖每一帧，DETAIL=1 打印首个接触区域。不检查同一角色内部、背景之间或所有地表接触。第 6 页的手与卷轴、衣摆与官靴属于预期接触，需要结合画面判断。
- `test-steps.mjs` 默认从工作台读取导出的 GLB，增加 `--build` 可在登记前测试构建目录。逐对比较指定行走区间内相邻帧的足底中心，至少一处位移应小于 0.01 毫米，并要求每只脚都有实际行程。此检查不衡量脚尖转动、动作自然度或离地高度。跃溪和扬蹄不套用行走阶段的判定。
- `compare08.py` 对比第 4 页新旧模型的四个同机位定格。`review08.py` 生成 24 帧每秒的 22 秒无声短片。第 6 至 18 秒是第 4 页的离家、过桥、归家下坡与递帽选段。
