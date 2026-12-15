# PICO CLI 环境配置记录与待办

> 记录时间：2026-12-11
> 环境：macOS（Apple Silicon）、Node v25.6.1、`@picoxr/pico-cli` 1.0.0

## 一、已完成

1. 执行了 `pico-cli setup --agent-tool claude-code --region cn --yes`
   - 区域：**CN**
   - 安装了 Claude Code 插件市场 `pico-xr`，以及插件 `pico-general-agentic-tools@pico-xr`（用户级）
   - 安装了 Unity CLI 1.3.0 和配套的 Unity 技能
   - uv 0.13.14 的程序已下载到 `~/.local/bin/uv`
2. **`~/.config` 权限已修复**：原来所有者是 `root`，已改为 `miaosong:staff`（已验证）。

## 二、之前未解决的问题（✅ 已于 2026-12-11 全部解决）

### 问题 1：从 GitHub 下载超时 —— ✅ 已解决

> **解决结果**：4 个托管 CLI 在重跑 setup 后安装成功（状态均为 ready）。Java 21 JDK 改用 curl 通过代理手动下载，解压到 `~/.pico/primer-cli/jdk/`。之后 PICO_HOME 配置完成，Agent Vault 6.3 也已下载。具体步骤见第五节。

setup 过程中，以下几个从 GitHub 下载的步骤都超时了：

| 组件 | 下载地址 | 超时 | 影响 |
| --- | --- | --- | --- |
| Java 21 JDK（PICO_HOME 和 Primer 运行时） | `github.com/adoptium/temurin21-binaries/.../OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13.1_2.tar.gz` | 60s | PICO_HOME 没就绪，Agent Vault（SDK 知识库数据）也没下载 |
| keytar 7.9.0 原生依赖 | `github.com/atom/node-keytar/releases/download/v7.9.0/keytar-v7.9.0-napi-v3-darwin-arm64.tar.gz` | 30s | 下面 4 个托管 CLI 安装失败 |

安装失败的托管 CLI：

- `pico-aps-cli-cn` 0.1.10：AI 生成服务积分查询
- `pico-auth-cli-cn` 0.1.26：PICO 账号登录授权
- `pico-release-cli-cn` 0.1.16：VibeLab 发布
- `pico-sgs-cli-cn` 0.1.15：AI 3D 模型生成

另外，本次会话中插件的 MCP 服务 `pico-dev-knowledge`（PICO 开发知识库）连接失败（CONNECTION_CLOSED），很可能是因为 PICO_HOME 没就绪。

**处理方法**：确认终端能访问 GitHub（如需代理，先设置好 `https_proxy` / `http_proxy`），然后执行：

```bash
pico-cli doctor --fix
# 如果托管 CLI 仍未就绪：
pico-cli tool update
# 或者重新跑一次完整的 setup：
pico-cli setup --agent-tool claude-code --region cn --yes
```

### 问题 2：uv 安装失败 —— ✅ 已解决

> **解决结果**：`pico-cli doctor --fix` 后 uv 0.13.14 和 Graphify 0.6.3 均已就绪。

- 原因：安装程序要在 `~/.config/uv` 写入安装记录，但 `~/.config` 当时归 root 所有，写不进去（Permission denied）。
- 现状：权限**已修复**；uv 程序已在 `~/.local/bin/uv`，并且 `~/.local/bin` 已经在 PATH 里。
- 影响：依赖 uv 的 Graphify（SDK 知识检索服务）没装上。
- **处理方法**：同样执行 `pico-cli doctor --fix`，让 pico-cli 重新安装 uv 并准备 Graphify。

## 三、修复后的验证清单（✅ 全部完成）

- [x] `pico-cli doctor` 中 PICO_HOME、Agent Vault、uv、Graphify、Managed CLIs 全部显示 ready（2026-12-11 已验证）
- [x] 重启 Claude Code 后，`pico-dev-knowledge` MCP 能正常连接（2026-12-11 已验证：graph_stats 返回 6110 节点）
- [x] `pico-auth-cli-cn` 可以正常使用（doctor 显示 pico-auth 0.1.26 ready；登录尚未进行）

## 四、其他备注

- Unity CLI 提示需要登录：`unity auth login`。只有走 Unity 赛道时才需要。
- `/usr/bin/pico` 是 macOS 自带的文本编辑器，跟 PICO 无关；PICO 的命令是 `pico-cli`。

## 五、修复记录（2026-12-11）

1. `pico-cli doctor --fix`：uv 和 Graphify 0.6.3 安装成功。
2. 重跑 `pico-cli setup --agent-tool claude-code --region cn --yes`：4 个托管 CLI（aps/auth/release/sgs）安装成功，`~/.pico/bin` 已加入 `~/.zshenv` 的 PATH。
3. pico-cli 自带的 Java 21 JDK 下载仍然超时（190MB 要在 60 秒内下完）。改用 curl 通过代理手动下载（约 30 秒），解压到 `~/.pico/primer-cli/jdk/jdk-21.0.13.1+2`（pico-cli 的便携 JDK 目录）。
4. 再次 `pico-cli doctor --fix`：Primer 配置了 Android SDK（`~/Library/Android/sdk`），并把 `PICO_HOME=~/Library/PICO/sdk` 和 `ANDROID_HOME` 写进 `~/.zshrc`。
5. `pico-cli knowledge pull` → 安装 agent-vault 6.3；`pico-cli knowledge use 6.3 --user`。
6. 最终 `pico-cli doctor`：所有检查都是 ok，只剩一个非阻塞 warn（性能诊断工具依赖，需要时再执行 `pico-cli perf doctor install --all`）。

## 六、本次需要确认的内容（⏳ 待办）

请**完全退出 Claude Code**，然后**新开一个终端**重新启动。新终端才会加载写进 `~/.zshrc` 的 `PICO_HOME` 和 `ANDROID_HOME`，以及写进 `~/.zshenv` 的 `~/.pico/bin` PATH。启动后逐项确认：

- [ ] 环境变量已生效：`echo $PICO_HOME` 输出 `/Users/miaosong/Library/PICO/sdk`，`echo $ANDROID_HOME` 输出 `/Users/miaosong/Library/Android/sdk`
- [ ] 托管 CLI 能直接按名字调用：`which pico-auth-cli-cn` 指向 `~/.pico/bin/pico-auth-cli-cn`
- [x] `pico-dev-knowledge` MCP 已连接，能查询 PICO 开发知识（2026-12-11 验证）
- [x] `pico-cli doctor` 显示 usable，没有 error（2026-12-11 验证）
- [x] `pico-cli knowledge doctor --format json`：Graphify MCP 服务就绪（2026-12-11 验证）
- [ ] （可选，以后需要时）登录 PICO 账号：用 `pico-auth-cli-cn` 授权
- [ ] （可选，做性能检测时）`pico-cli perf doctor install --all`
- [ ] （可选，走 Unity 赛道时）`unity auth login`

如果 `pico-dev-knowledge` 还是连不上：先确认上面的环境变量已生效（Claude Code 必须从新终端启动），再运行 `pico-cli doctor --agent-tool claude-code` 查看提示。

### 2026-12-11 验证备注

- MCP、doctor、knowledge doctor 都已通过。
- 但 Claude Code 进程里仍然**没有** `PICO_HOME` / `ANDROID_HOME`，`~/.pico/bin` 也不在 PATH 中（很可能不是从新终端启动的，或者是从桌面 App 启动的；GUI 应用不会读取 `~/.zshrc`）。目前不影响使用，因为 MCP 和 pico-cli 能自己找到配置。如果以后 Agent 调用托管 CLI 时报“找不到命令”，请从新终端运行 `claude` 启动。
- doctor 剩余的非阻塞警告：Unity CLI 不在当前 PATH 中（同样原因）；性能诊断依赖未安装（需要时执行 `pico-cli perf doctor install --all`）。
