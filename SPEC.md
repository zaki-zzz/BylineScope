# Rounded table values · 表格舍入

Input consists of displayed decimal strings with their original precision, a named operation and a reported result. A finding requires disjoint closed intervals under rounding to the nearest last displayed digit. Preserve exact, rounded, tie, possible and outside states. Abstain when the operation or provenance cannot be established.

输入保留小数原有精度、运算名称和报告值。按末位四舍五入的闭区间复核，仅区间不相交时标为算术差异。保留精确、舍入、边界、可能相容、区间外各状态。无法确定来源或口径时弃答。

Compare against exact equality on printed decimals using synthetic means with independent hidden values and deliberately displaced results. Report false flags and missed injections together. This fixture tests arithmetic only. Public metadata, deterministic discrepancies and unverified leads stay separate. Never grade a person, merge on spelling alone or install or run third-party paper code.

用有独立原值的合成均值和故意移位的结果，对照直接比较印刷数字的等值判断。同时报告误报和漏检，仅验证算术。书目事实、确定性差异和待查线索分开，不给人打分，不靠同名合并，不安装或执行论文仓库代码。

## Release check · 发布检查

[Review rules / 评审规则](AGENTS.md) · [Evidence / 证据](evidence/claim.json)

Run `python reproduce.py` from the repository root with Python 3.10+ and the standard library. This replays a bounded comparison offline. Source review and a fresh run of `python reproduce.py --promote` are required for every public claim.

Python 3.10+ 标准库即可在仓库根目录离线复算。每次公开宣传前须复核原始来源并在对应提交重新执行推广检查。

## Local table tool v1 · 本地表格工具

One input object contains exactly locator (a short page, table, row and column reference), op, inputs and expected. Use decimal strings in the same units. Require a specific locator and explicit operation. Group inputs in source order. Reject duplicate JSON keys, numbers supplied as JSON numbers, invalid arity, unidentified provenance and zero-crossing denominators. Reject frames over 64 KiB. Do not open a resource named in a locator.

每次输入严格限定为位置、操作、输入值、报告值四个字段。位置应指出页、表、行列。按来源顺序使用同单位小数字符串。拒绝重复键、缺少位置、运算参数个数错误、跨零分母和超长报文。位置按文本保存，不读取对应资源。

CLI check, the installable skill and MCP tool byline_check use identical arithmetic. Output {schema, locator, calculation, sha256}. Hash the first three fields in UTF-8 JSON, sorted keys, no ASCII escaping or whitespace. Replay requires complete structural and numerical agreement. A digest cannot establish authorship or that a value came from the stated cell. The server provides stdio only, accepts a single read-only tool and returns no file or network capability. Include the 64-case parity check in the evidence replay.

命令行、技能和 MCP 工具统一输出版本、位置、计算过程和摘要。前三项按键排序后紧凑编码为 UTF-8 JSON 计算 SHA-256。回放同时核对结构与复算值。摘要不能证明作者身份或单元格来源。服务只接收标准输入输出的一项只读工具调用，不提供文件或网络访问。证据门禁比较 64 个样本的结果。
