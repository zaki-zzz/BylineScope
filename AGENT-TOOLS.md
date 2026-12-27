# Recalculate a table row · 在助手中复核一行表格

From the current repository root with Python 3.10+, try the entire synthetic check offline in one command. The script also works without the desktop app. Older ZIP releases may predate it.

在最新源码根目录用 Python 3.10+ 执行以下命令即可。旧版压缩包可能没有这个入口。

```sh
python -I -B byline.py demo
```

For 0.10 and 0.11 the exact mean is 21/200. A printed mean of 0.11 lands on a rounding boundary (`tie`). One possible underlying pair is 0.1025 and 0.1125. Their mean is 0.1075. Inspect the source row before interpreting the calculation.

0.10 与 0.11 的均值为 0.105，正好落在报告值 0.11 的舍入边界。原始值若为 0.1025 与 0.1125，均值为 0.1075，可以解释这个结果。

## Agent skill · 安装技能

```sh
npx skills add zaki-zzz/BylineScope --skill bylinescope
```

Installation retrieves the [skill](skills/bylinescope/SKILL.md) and its Python scripts. The skill includes its own arithmetic engine. CI compares it with [tabcheck.py](tabcheck.py). Try `python -I -B scripts/byline.py demo` from the installed directory. Each request stays in the process. A connected assistant may send tool arguments and responses to its provider. For sensitive rows use the CLI directly.

安装需联网，计算本身离线。技能自带 Python 脚本，测试要求算术内核与主程序相同。接入云端助手时对话和工具输入输出可能送往其服务商，敏感表格请直接使用本地 CLI。

### Verify an exact setting · 核实精确参数

From the installed skill directory, use the paths of three files you selected. See the [mapping and sample](ALIGNMENT.md) for the CSV, JSON configuration and comparison plan. Choose an unused output name. The repository examples live in the source archive, outside the installed skill.

在安装后的技能目录中运行以下命令，使用自己选定的三个文件路径，输出文件名须尚未被占用。[格式与示例](ALIGNMENT.md)中的示例数据随仓库源码分发，单独安装技能时需自行提供。

```sh
python -I -B scripts/align.py table.csv config.json mapping.json --out reproduce_spec.json
python -I -B scripts/align.py table.csv config.json mapping.json --verify reproduce_spec.json
```

A replay match confirms that the same inputs produce the same result, including any reported differences. The MCP tool below only recalculates arithmetic and cannot open local configuration files.

复核通过说明输入与结果可重复，已标出的参数差异仍然保留。下面的 MCP 工具只做算术复核，无法打开本地配置文件。

## MCP stdio · 标准输入输出

Use an absolute path to the source checkout or installed skill script. On Windows, forward slashes are accepted in these JSON paths. On Unix, the executable `./byline-mcp` is another entry point.

在客户端填入实际的解释器与源码绝对路径，也可指向技能目录内的 scripts/byline.py。配置示意如下。

```json
{"mcpServers":{"bylinescope":{"command":"python","args":["-I","-B","/absolute/path/to/BylineScope/byline.py","mcp"]}}}
```

The [stdio server](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) offers two [read-only tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools), `byline_check` and [`byline_counts`](COUNTS.md). The former accepts the same object as `python -I -B byline.py check` over stdin. Save this example in UTF-8 as row.json.

服务提供表格算术和[跨表计数](COUNTS.md)两项只读工具。下面演示表格算术。将下列 JSON 保存为 UTF-8 编码的 row.json，或直接作为工具的参数。

```json
{"locator":"p. 3, Table 2, row X, columns A/B vs average","op":"mean","inputs":["1.25","1.27"],"expected":"1.26"}
```

In a POSIX shell or Windows cmd.exe, check and replay the receipt. Both commands emit identical JSON. The receipt binds the locator, input precision and calculation using SHA-256. A changed result fails replay even after recomputing its digest.

以下命令适用于 POSIX shell 或 Windows cmd.exe。两次应输出相同回执。复算会独立重算，单改结果再更新摘要仍会失败。

```sh
python -I -B byline.py check < row.json > receipt.json
python -I -B byline.py replay < receipt.json
```

See [the schema and limitations](SPEC.md) and [all supported operations](skills/bylinescope/SKILL.md). One row at a time, no retrieval, PDF reading, AI judgement or third-party code execution. The locator remains a human assertion. The check cannot tell whether a user copied a number from the wrong column.

每次只复核一行。工具不抓取网页、不读 PDF、不执行论文仓库，也不对人下结论。仍要人工核对原文位置、单位和运算口径。

## Comparison · 对照

Reviewed 2026-12-27. [paper-fact-check](https://github.com/Biajin-PKU/paper-fact-check) already distributes agent tools. [NoFake](https://github.com/LagouSage/NoFake) combines agents and local checks. Our comparison uses direct printed equality on 32 known synthetic means with 32 injected controls. `python reproduce.py` also checks that all 64 cases match the main engine after export and replay. This is a compatibility test. It does not compare detection rates with those projects.

现有工具也支持助手接入或本地核查。这里用 32 个合成原例和 32 个注入差异对照，检查回执与主程序是否一致，不推断相对其他产品的检出率。
