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

## Optional metadata access and local notices · 数据源与离线通告

The first screen accepts an optional OpenAlex key and Crossref contact email through the loopback service. Keep them only in process memory for the current session. For reuse across sessions users can configure BYLINESCOPE_OPENALEX_KEY and BYLINESCOPE_CROSSREF_MAILTO outside the repository. Reject duplicate fields, nonlocal submission and invalid values. Never expose values through status, URLs, logs or export. Attach an unredirected Authorization bearer header only for https://api.openalex.org and a contact User-Agent only for https://api.crossref.org. Basic unconfigured access remains available.

首页提供可选的 OpenAlex 密钥和 Crossref 联系邮箱。会话配置只保存在本机服务内存。跨会话使用由用户在仓库外设置专用环境变量。拒绝重复字段、非本机提交和非法值。状态、链接、日志和导出不包含凭据。只给指定 HTTPS 主机加不随重定向转发的请求头。保留无密钥基础查询。

Parse a user-selected Crossref Retraction Watch CSV locally in the browser. Identify original and notice DOI fields separately. Keep only record ID, date, nature and notice DOI by original DOI. Preserve corrections, expressions of concern, retractions and reinstatements separately. Never use a title or name as fallback. Report unknown DOI explicitly. Preserve prior index on malformed input, cancelled updates or loss of more than 5% of previously indexed original DOIs. Count absent identifiers separately from malformed ones. Show the input SHA-256, coverage and per-event evidence. Never upload the CSV. The index lasts until cleared or the page closes.

浏览器在本地解析所选 CSV，按原文 DOI 索引记录号、日期、类型、通知 DOI。更正、关注声明、撤稿和恢复分列。不得改用姓名或标题匹配。未知 DOI 显式标注。文件格式错误、操作取消或丢失超过 5% 已索引的原文 DOI 时保留旧版本。分列缺失和格式错误，展示输入摘要、覆盖统计和逐条证据。关闭页面或清除后不留存索引。

A five-row synthetic example uses the identical CSV parser. Label it clearly and never overwrite a loaded index with the sample. Its four notices share a fictional DOI. The fifth lacks an original DOI and must not match by notice DOI.

五行虚构示例走相同解析路径。显式标识示例并禁止用它覆盖已有索引。四条通知归于同一虚构 DOI，第五条缺失原文 DOI，不允许用通知 DOI 反查为原文。
