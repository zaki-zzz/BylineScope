# 表格坐标助手 / Table coordinate assistants

[English](#english)

## 先决定是否需要联网

手动选择单元格、在本机复算和重放已保存的算式均可离线完成。使用命令行助手需要启动本机服务。选择一家已登录的工具，先检查待发送内容，再按需发起一次请求。也可以用虚构示例先熟悉流程。

在隐藏表格数值的流程中，助手看到的是程序生成的固定指令、行列位置、数量及表头类别。它返回建议的坐标与算式。程序再从本机原文中取数。请回看表头、单位和权重。具体材料及判断由读者保管。

**本机启动的 CLI 可能会连接远程模型，消耗订阅额度或产生费用。** 登录方式、账号、管理员策略和模型权限都会影响计费与数据留存。特别是 Antigravity 会把这段隐藏数值后的请求放在进程参数里，机器上的诊断工具可能记录参数。不要在自定义模板里嵌入私人笔记、凭证或论文内容。

## 安装与登录

选用任意一种即可。按下表中的官方链接安装，打开新终端，运行对应命令完成登录。确认账号和可用模型后，退出该会话并重启 BylineScope 本机服务。

| 工具 / Provider | 在终端运行 / Sign in | 运行条件 / Required support |
| --- | --- | --- |
| [Codex CLI](https://developers.openai.com/codex/cli) | `codex` | [非交互执行](https://developers.openai.com/codex/cli/reference)，只读沙箱、临时会话、JSON Schema、高推理 |
| [Claude Code](https://code.claude.com/docs/en/setup) | `claude` | [受限模式与结构化输出](https://code.claude.com/docs/en/cli-reference)，当前模型需支持高推理 |
| [Antigravity CLI](https://antigravity.google/docs/getting-started/?tab=cli) | `agy` | [非交互模式](https://antigravity.google/docs/cli/headless/)与[会话级权限](https://antigravity.google/docs/cli/reference/)，`agy models` 中应有 `gemini-4-carbon-high` |

**找不到程序**　安装桌面应用和配置命令行是两项独立操作。请把真实程序所在目录加入启动本机服务的账号的 `PATH`，然后重开终端和服务。在 Windows 上，如果 `agy.exe` 装在用户目录下且不在搜索路径中，请加入包含该文件的文件夹。程序不会递归搜索个人目录。请勿把下载的工具放在解压目录。

- Windows PowerShell 可运行 `Get-Command codex.exe, claude.exe, agy.exe -ErrorAction SilentlyContinue`。适配器只启动指定名称的 EXE，无法直接启动 PowerShell 别名、CMD 和 PS1 包装脚本。Codex 还会检查一个已知的 Windows npm 原生安装位置。
- macOS / Linux 可分别运行 `command -v codex`、`command -v claude` 或 `command -v agy`，检查输出是否为可信的绝对路径。
- 在源码目录执行 `python -B -c "import review_cli; print(review_cli.available())"` 只会检测程序。Windows 便携包可将 `python` 换成 `.\runtime\python.exe`。结果中的 `True` 仅表示找到程序，无法确认登录、版本、权限或剩余额度。

## 调用失败时

| 错误 / Error | 处理方式 |
| --- | --- |
| `unavailable` | 检查程序名和搜索路径。 |
| `failed` | 检查账号、网络、版本、模型权限和额度。若依赖代理或自定义密钥，受限环境可能无法登录。可继续手工选择坐标。 |
| `timeout` | 单次调用限时约 155 秒。服务端可能已经收到请求，重试前查看额度。 |
| `invalid_output` | 没有取得可用的结构化对象。请核对 CLI 版本以及对 JSON Schema 的支持。 |

本程序不会自动换供应商或重试。启动工具时使用临时工作目录。请仅使用可信的 CLI，先检查本机账号与组织配置。工具自身可能记录会话，临时目录也无法约束远程服务的保留规则。报告问题时请只用虚构材料和简短错误代码。

## English

Pick **one** CLI from the installation table. Start it in a terminal and sign in. Confirm the account, subscription or billing terms, model access and retention policy before use. Restart the local BylineScope server after installation. Local arithmetic and replay work without a model.

For the blinded workflow, inspect the proposed request first. Only a fixed instruction and a representation of the table structure are needed to propose coordinates. The application reads the printed values locally. Check the proposed operation against the original headings, units and weights. The CLI can contact a remote service and incur charges. Antigravity receives the blinded prompt as an argument, which may appear in system diagnostics.

- **Codex** uses the existing high-effort, ephemeral, read-only execution path with a JSON schema.
- **Claude Code** uses high effort, restricted print mode, disabled built-in tools, MCP restrictions and no session persistence. Use a current CLI and an account that supports this mode.
- **Antigravity** requests `gemini-4-carbon-high` in default mode with strict tool approval and the terminal sandbox requested. Sandbox support depends on the operating system. Confirm that `agy models` lists this model. The CLI may keep conversation history.

The app checks fixed executable names on the server account's `PATH`. On Windows, add the folder containing the native EXE if it is missing, including when `agy.exe` lives under your home directory. Shell aliases, CMD and PS1 wrappers do not qualify. Keep CLI programs outside the application directory. For a discovery-only check, run `python -B -c "import review_cli; print(review_cli.available())"` in the application folder. A positive result only establishes discovery.

If a call fails, check the installed version, login, quota and model availability. Custom credentials or proxy variables may be absent from the restricted environment. Each call has a timeout of about 155 seconds. A timeout can still incur a charge. The adapter never automatically tries a different provider. Use manual coordinates when the CLI is unavailable. When reporting a bug, share a synthetic example and the short error code. Keep logs, account details and source documents private.

For developers, `python -B -m unittest test_review_cli` exercises the adapter with simulated CLI responses, without starting any assistant.
