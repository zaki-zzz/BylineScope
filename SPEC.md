# Rounded table values · 表格舍入

Input consists of displayed decimal strings with their original precision, a named operation and a reported result. A finding requires disjoint closed intervals under rounding to the nearest last displayed digit. Preserve exact, rounded, tie, possible and outside states. Abstain when the operation or provenance cannot be established.

输入保留小数原有精度、运算名称和报告值。按末位四舍五入的闭区间复核，仅区间不相交时标为算术差异。保留精确、舍入、边界、可能相容、区间外各状态。无法确定来源或口径时弃答。

Compare against exact equality on printed decimals using synthetic means with independent hidden values and deliberately displaced results. Report false flags and missed injections together. This fixture tests arithmetic only. Public metadata, deterministic discrepancies and unverified leads stay separate. Never grade a person, merge on spelling alone or install or run third-party paper code.

用有独立原值的合成均值和故意移位的结果，对照直接比较印刷数字的等值判断。同时报告误报和漏检，仅验证算术。书目事实、确定性差异和待查线索分开，不给人打分，不靠同名合并，不安装或执行论文仓库代码。

## Release check · 发布检查

[Review rules / 评审规则](AGENTS.md) · [Evidence / 证据](evidence/claim.json)

Run `python reproduce.py` from the repository root with Python 3.10+ and the standard library. This replays a bounded comparison offline. Source review and a fresh run of `python reproduce.py --promote` are required for every public claim.

Python 3.10+ 标准库即可在仓库根目录离线复算。每次公开宣传前须复核原始来源并在对应提交重新执行推广检查。
