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

CLI check, the installable skill and MCP tool byline_check use identical arithmetic. Output {schema, locator, calculation, sha256}. Hash the first three fields in UTF-8 JSON, sorted keys, no ASCII escaping or whitespace. Replay requires complete structural and numerical agreement. A digest cannot establish authorship or that a value came from the stated cell. The server provides stdio only, accepts read-only tool calls and returns no file or network capability. Include the 64-case parity check in the evidence replay.

命令行、技能和 MCP 工具统一输出版本、位置、计算过程和摘要。前三项按键排序后紧凑编码为 UTF-8 JSON 计算 SHA-256。回放同时核对结构与复算值。摘要不能证明作者身份或单元格来源。服务只接收标准输入输出的只读工具调用，不提供文件或网络访问。证据门禁比较 64 个样本的结果。

## Optional metadata access and local notices · 数据源与离线通告

The first screen accepts an optional OpenAlex key and Crossref contact email through the loopback service. Keep them only in process memory for the current session. For reuse across sessions users can configure BYLINESCOPE_OPENALEX_KEY and BYLINESCOPE_CROSSREF_MAILTO outside the repository. Reject duplicate fields, nonlocal submission and invalid values. Never expose values through status, URLs, logs or export. Attach an unredirected Authorization bearer header only for https://api.openalex.org and a contact User-Agent only for https://api.crossref.org. Basic unconfigured access remains available.

首页提供可选的 OpenAlex 密钥和 Crossref 联系邮箱。会话配置只保存在本机服务内存。跨会话使用由用户在仓库外设置专用环境变量。拒绝重复字段、非本机提交和非法值。状态、链接、日志和导出不包含凭据。只给指定 HTTPS 主机加不随重定向转发的请求头。保留无密钥基础查询。

Parse a user-selected Crossref Retraction Watch CSV locally in the browser. Identify original and notice DOI fields separately. Keep only record ID, date, nature and notice DOI by original DOI. Preserve corrections, expressions of concern, retractions and reinstatements separately. Never use a title or name as fallback. Report unknown DOI explicitly. Preserve prior index on malformed input, cancelled updates or loss of more than 5% of previously indexed original DOIs. Count absent identifiers separately from malformed ones. Show the input SHA-256, coverage and per-event evidence. Never upload the CSV. The index lasts until cleared or the page closes.

浏览器在本地解析所选 CSV，按原文 DOI 索引记录号、日期、类型、通知 DOI。更正、关注声明、撤稿和恢复分列。不得改用姓名或标题匹配。未知 DOI 显式标注。文件格式错误、操作取消或丢失超过 5% 已索引的原文 DOI 时保留旧版本。分列缺失和格式错误，展示输入摘要、覆盖统计和逐条证据。关闭页面或清除后不留存索引。

A five-row synthetic example uses the identical CSV parser. Label it clearly and never overwrite a loaded index with the sample. Its four notices share a fictional DOI. The fifth lacks an original DOI and must not match by notice DOI.

五行虚构示例走相同解析路径。显式标识示例并禁止用它覆盖已有索引。四条通知归于同一虚构 DOI，第五条缺失原文 DOI，不允许用通知 DOI 反查为原文。

## Declared parameter alignment v1 · 指定参数静态核对

Read only three explicitly chosen local UTF-8 files. Map one unique row label and column of a transcribed CSV table to one exact JSON Pointer in an exported configuration. Require a table locator and a shared unit per mapping. Compare numeric settings as exact decimal literals, including scientific notation. This tool is for settings with exact values. For rounded measurements use the interval tool. Unknown paths, strings, expressions and missing values abstain. Ambiguous rows or headers, duplicate object keys and malformed mappings invalidate the input. Never search for a convenient value in another field, resolve imports, execute a repository or infer which configuration ran.

只读用户明确提供的三份本地 UTF-8 文件。用转录表的唯一行标签和列名锁定论文单元格，按 JSON Pointer 定位导出配置。每条映射注明原表和统一单位。精确比较十进制参数，允许科学计数法。舍入后的观测值另用区间工具。路径缺失、字符串、表达式和空值弃答。重复行、表头、对象键或不合法映射拒绝处理。不跨列找同数，不解析引用或执行仓库，不推断实际运行配置。

The read-only reproduce_spec.json binds the three original byte digests, selected coordinates, numeric lexemes and match, difference or unverified outcomes. Replay regenerates it from all sources and compares the complete canonical bytes. Measure wrong-field acceptance on a frozen synthetic control against a numeric presence check. Count abstentions separately. The mapping is a reviewer's assertion.

只读复现规格绑定三份原始输入字节摘要、位置、数值原文和三态结论。复核时重新读取三份输入并比对完整规范字节。用冻结的合成对照测量跨字段同数误放和弃答。映射语义由复核者负责。

## Audit 100 v1 · 百例复核

2026-12-27. [Barua](https://cspaper.org/openprint/20261130.0001v1) checks claim-to-cell
links. This regression tests one specific ambiguity after PDF text extraction.
Select cells only inside the contiguous numeric rows just below the header.
Check uniqueness across all nonempty lines below that header on the selected
page. A second line starting with the requested label can veto a binding even
after a section break. It can never supply cells. This also abstains on prose
that starts with the same token. Compare both row orders across three kinds
of break, plus two clean controls. Count these separately from Audit 100.

同页表头后，若多行以目标标签开头，即使分组标题隔开也不判定。只有表头下连续的
数值行能提供证据。后文首词恰好与行名相同也会弃答。跨页只核对选定页。
六例歧义与两例单行对照单独复算，不改变原百例基准。

Use 90 synthetic discrepancies, hard negatives and deliberately unresolved cases across six strata, 15 cases apiece. Compare PDF rows, literal LaTeX tabular rows, P/R/F1, versioned bylines, bibliographic fields and exact configuration paths. A separate stratum holds ten public bibliographic correction links. Publish only their identifiers, dates and event type, no personal data or allegations. Test the original-to-notice direction and the reverse control as one case. Never count a correction as an arithmetic error or a judgment about a person.

六类各 15 例合成对照，覆盖 PDF 表格、简单 LaTeX 表格、P/R/F1、署名版本、参考文献字段和配置路径。另列 10 对公开勘误书目链接，只保留标识、日期和事件。正向检索和反向对照合算一例。勘误不计入算术差异，不涉及个人定性。

Bind one row label and ordered, distinct header names in one unambiguous table to an explicit operation. Resolve only literal cell values. Unsupported structure, duplicate labels, unavailable inputs, uncertain aggregation and ambiguous bylines abstain. Treat PDF and TeX as data and never run TeX. Keep the frozen cases and separate answer key independent of predictions. Match by unique IDs, reject duplicate or missing predictions, and require an explicit coordinate trace for an accepted table or setting. Hash the source files and report per-case decisions.

单表核对按唯一行标签和互异的列名定位，运算由调用者指明。结构不支持、标签歧义、缺少依据、平均口径不明或同名待分辨时弃答。只解析文件，不执行 TeX。冻结输入和答案分开保存。用唯一编号对账，拒绝漏项和重复预测。表格或配置的相符结论必须附坐标。保存来源摘要和逐例结果。

Report discrepancies as positive. Use TP/(TP+FP), TP/all known positives including abstentions, FP/all known negatives, and abstentions/all synthetic cases. Report unresolved cases decided, wrong-coordinate acceptances and correction link retrieval separately. Undefined rates are null. Evaluate the full set with Node and Poppler in the cross-platform workflow. The standard-library evidence replay measures the Python-only subset and verifies frozen asset digests. Never present subset replay as a full run.

以差异为正类。精确率分母为全部判差异，召回率分母为全部已知正例，误报率分母为全部已知负例，弃答率按全部合成例计算。另列未知例强判、错位误放和勘误链接召回。未定义比率记为空。全量测试需要 Node 和 Poppler，标准库复算单列可执行子集及所有输入完整性。


Report decision-and-location agreement per synthetic case first. A matching decision on the wrong cell fails. Grounded precision divides correctly located true positives by all positive calls, including forced answers on unknowns. Grounded recall divides them by all known positives. Count errors among decided cases separately. For tasks without coordinate annotations only the decision is graded. Keep label-only metrics available.

主报告按案例计算标签和指定坐标同时正确的比例。标对差异但位置错误不能计作带证据的命中。带证据的精确率以所有判差异为分母，包含对未知案例的强判。召回率以所有正例为分母。另报非弃答错误率。无坐标标注的任务只评判标签，同时保留仅看标签的指标。

## Offline table review v1 · 离线表格复核

A participant opens `reviewer/index.html` locally. Render an ordered set of anonymous tasks from the non-executable JSON element `packet-data` in that file. The root is exactly {packet,tasks}. The public example uses DEMO. Other IDs use P01 through P99. Each task is exactly {id,target,headers,rows,hint}, with sequential IDs T01 through T99. Each table has four headers (Method followed by a permutation of Left, Right and Result) and three rows of four strings. Line 2 is the header, 3–5 are data. Column 1 is Method. Cells contain method tokens or signed decimal integers or NA. Method tokens match [A-Za-z][A-Za-z0-9_-]{0,31}. A hint is an optional reading represented by a string, empty when absent. Display supplied data as text. Do not execute input or compute a verdict for the participant.

Render the same choices and locations for assisted and unassisted cases. Permit selection of ANY of the nine numeric positions, including missing cells. Select C for compatible closed intervals, D for disjoint intervals and U for missing or ambiguous evidence. Blank means skipped. For C or D require a line in 3–5 and a column in 2–4, with Method counted as column 1. For U and skip require both positions to be blank. Never preselect a response or silently infer the correct location. A correct label on a different cell fails grounded assessment.

The optional Python checker only accepts DEMO responses. Recompute the displayed mean using integer quarter-units with closed endpoints. Never provide the self-checker in an assigned packet.

Return only a UTF-8 CSV with header packet,case,decision,row_line,result_column, preserving every ID exactly once. Allow an optional UTF-8 BOM, LF or CRLF and at most one trailing line terminator. Use bare cells only. Validate a full file before restoring it. A malformed, repeated, incomplete or mixed packet must not replace the current answers. Expose a SHA-256 over the exact downloaded bytes. A checksum does not prove authorship or that a particular packet was used. Organizers must keep packet IDs unique. No account, persistent browser storage, telemetry or automatic submission.

Use only synthetic public fixtures and simulated responses for CI. Compare label-only agreement with location-aware agreement on deliberately displaced answers to the same items. Report source bytes and accepted or rejected records. Test a downloaded workbook offline with a real browser. Do not include private assignments, answers or reviewer data in the repository or public artifacts.

离线打开 reviewer/index.html，按原顺序显示匿名任务。表头在第 2 行，正文第 3 至 5 行，Method 为第 1 列。所有 9 个数值位置均可选，包含缺失格。判断 C 相容或 D 差异时须同时选定原表坐标，U 证据不足与跳题时清空坐标。界面不预填答案或自动定位。判对结论但定位错误不能算证据命中。

仅导出固定五列 UTF-8 CSV，提供下载字节的 SHA-256。恢复时整份校验后再替换。包编号不可跨任务重用，摘要不证明身份或题目来源。无账号、自动提交、跟踪或浏览器持久存储。仅以公开合成样例做模拟错位对照，私有题组、答案和真实反馈不得发布。

## Evidence map v1 · 本地证据关系图

Use the existing received bundle page. Start only from ReceivedBag.open's verified,
private byte snapshot. Keep independent review entries, notes, labels, decisions
and summary out of the graph. Never publish a rating or identify people by name.
The graph is a local index of statements, not a new source or a verdict. No
external requests, link traversal, code execution or persistent storage. A search
or language switch must not change the review. Keep original ZIP format and
blind review behavior. Export a JSON receipt with the original ZIP digest,
source item digests and locations plus SHA-256 over the exact download bytes.

Each edge has one layer (fact, difference, lead), two node IDs, a relation,
an optional detail, an item index (zero-based) and a pointer inside that item.
Display metadata separately from deterministic discrepancies and review leads,
with bilingual text plus non-color cues, counts, filters and a path back to the
source. A correction links from original to notice, never a personal allegation.
When two documents share DOI or explicit content hash they can share that node.
Do not infer DOI from titles or free text. Keep missing identifiers local. Keep
sample and non-sample namespaces separate. Show conflicts and omitted records.

For works/1 use a DBLP PID or checksum-valid ORCID in the profile. Within each
namespace join equal strong identifiers only if the entire connected component
contains at most one distinct value of each kind. Keep conflicting components
split and flagged. Never use a name alone. Compare pair decisions to spelling
alone on the same synthetic corpus. Count both false joins and missed intended
joins. Verify the actual JS resolver and independent Python calculation against
frozen expected pairs. No general identity accuracy estimate.

Browser inputs include works/1, authorship/1, publication update rows, metric
receipts and candidate figure comparisons. Bound JSON using the existing strict
parser, skip opaque attachments explicitly, surface truncation and retain access
to every original item. Provide a standalone synthetic ZIP, test in an offline
browser, and keep all assigned or personal material out of source control.

Review on 2026-12-27: [RO-Crate](https://www.researchobject.org/ro-crate/specification/1.3/introduction.html)
and [NovaCrate](https://github.com/kit-data-manager/NovaCrate) already link
research entities. [DBLP](https://blog.dblp.org/2020/08/18/new-dblp-url-scheme-and-api-changes/)
provides persistent profile IDs. Our comparison covers duplicate names and
contradictory identifiers inside a checked BylineScope bag.

在收到的证据包页生成本地关系图。仅索引已通过清单校验的材料，不带入原复核者或第二人的
结论、理由和小结，不对人打分。书目记录、确定性差异、待核线索分别显示和筛选，每条边
保留附件编号、摘要和定位。通知方向统一为原文指向通告。相同标题、姓名、自由文本不能
用于合并。档案只按明确 PID 或通过校验的 ORCID 关联。共享标识形成的整组内同类标识
只要发生冲突，即分开并提示。合成和普通材料相互独立。搜索、切换语言与跳转不改变复核。
原包格式不变，导出 JSON 时核对准确下载字节的摘要。对照使用同一组合成档案，分别计算
误合并和漏合并，浏览器与独立程序都必须和冻结的配对结果一致。

## Cross-table entity counts v1 · 跨表计数复核

Reviewed 2026-12-27. [RECLAIM](https://github.com/fgiobergia/RECLAIM) and
[mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck) already
reason from rounded scores to count constraints. Test a specific evidence
link in [CoNLL-2003](https://aclanthology.org/W03-0419.pdf). Bind both test
rows of Table 2 (sum the four mutually exclusive entity types) to all 17
rows per corresponding language in Table 5, including baselines, in source
order. Keep language, page, table, ordinal, point scores and PDF digest.
Exclude the bootstrap spread. No names, PDF copies or person evaluations.
Use a checked numeric projection for offline replay. Verify against the
explicit local original using Poppler separately. Refuse changed sources.

For positive precision, recall and F1 percentages printed with two decimal
places, take closed half-unit rounding intervals clipped to [0,100].
Require a single pooled entity count interpretation, gold G in [1,1000000],
true positives t in [1,G] and integer predictions n >= t. Require all three
ratios 100t/n, 100t/G, 200t/(G+n) simultaneously. Return a witness (smallest
t then n) or an empty set under these assumptions. Unsupported aggregation
abstains. A real-valued harmonic interval check uses the same three cells.
Keep original outcomes separate from synthetic perturbations and negative
controls. Do not infer a wrong publication from an empty conditional set.
Report every tested row, including source conflicts and unresolved cases.

以论文表 2 测试集四类实体之和为标注总数，按语言和行序核对表 5 两组共 34 行。
只检查合并计数假设下的精确率、召回率及 F1 点估计，末位半单位闭区间。
保留实际可行的整数见证，平均口径不明时弃答。原表、人工扰动和正常对照分别统计。
本地原件核对与随库数值摘录复算分开，不涉及个人评价。

**Denominator recovery.** Withhold Table 2 and bound G by the number of test
tokens in Table 1 (46,435 and 51,943), assuming disjoint nonempty entities.
For each language intersect feasible G sets in Table 5 order. Report counts
after each row, the entire final set and inclusion of the Table 2 total.
Report exact multiples as well as other solutions. A smaller feasible
total need not be the true one. Compare the first row to all rows and
rerun independently by traversing possible true positives instead of G.

**Controls.** Shift each of the three printed scores separately by +0.01
and -0.01 percentage points for rows with a witness at the stated total.
Keep all six edits including those still feasible. Establish control labels
by independent enumeration of count pairs. Report misses on infeasible
edits and flags on feasible edits separately for harmonic and integer
checks. These are paired sensitivity tests, never independent papers.
Do not change Audit 100, infer misconduct or reconstruct individual samples.

暂时隐藏表 2，在表 1 测试集词数上限内求使同一语言各行成立的全部标注总数。
逐行取交集，报告原总数是否在内、倍数歧义及独立复算。仅对有见证的行逐一把三个
显示值分别上下移动 0.01 个百分点，保留仍可行的扰动，按真实可行性分开计数。

**Tool interface.** Keep `byline_check` unchanged. Add read-only MCP
`byline_counts` and isolated `byline.py counts` with exactly two printable
locators (locator and gold_locator), gold as an integer, precision, recall
and f1 as positive two-place percentage strings and a required boolean
pooled. False gives unverified. A `bylinescope.counts.v1` receipt contains
request, calculation and sha256 over the same canonical encoding as v1
table receipts. Replay recomputes all fields. Do not open either locator.
Compare both entry points to the offline count engine on every source
row and control. Local CLI `linked_counts.py` offers projection replay,
optional `--pdf PATH`, `--json` for the full candidate sets and an explicit
`--pooled G P R F1` mode for a quick single-row check without a receipt.

新增两处定位的只读计数复核接口，分别绑定成绩和标注总数。必须明确回答是否
汇总计数。否时弃答。回执绑定请求和运算结果，复算时重新计算全部字段。

Only the optional original_pdf input of a manual Checks run retrieves the
pinned paper from ACL for each OS. Verify bytes before extraction. No PDF
is saved in the repository or published as an artifact. Default checks
remain independent of the publisher's network availability.

手动勾选原件检查时，三系统分别临时下载原文，先核对摘要再提取。常规复算离线。

## Shared counts v1 · 多行共用标注总数

Reviewed 2026-12-29. [RECLAIM](https://github.com/fgiobergia/RECLAIM),
[mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck) and
[correction subsets](https://ijcai.org/proceedings/2013/98) precede this work.
The existing [CoNLL-2003 replay](COUNTS.md) intersects unedited rows. Here
test bounded uncertainty in a shared total. Explain an empty intersection
even when every row individually has a witness. Report all tied smallest
sets of rows to set aside, without claiming the rows are wrong.

A local UTF-8 object has exactly locator (printable nonblank text up to
200 characters), pooled (boolean confirming shared pooled counts),
gold (inclusive pair of integers in 1..1000000 spanning at most 4096
values), rows (1..32 objects with distinct positive row numbers up to
1000000 and precision, recall, f1 using the v1 counts bins). Reject
duplicate keys, malformed values, extra fields and requests over 64 KiB.
Never open locators. False pooled abstains. Keep existing count CLI,
skill, MCP, receipts, PDF and Audit 100 semantics unchanged.

For each G collect every row without a witness. Minimize the size of
that set and group all optimal G values by the exact omitted row tuple.
Include integer witnesses for all retained rows at the smallest G in
each group. Return all rows feasible in isolation, every optimal group,
and, if infeasible, one inclusion-minimal conflicting subset. Removing
any one member of this subset must leave a feasible subset. This subset
need not be shortest or unique. Empty retained sets are allowed. Bind
the request and computed result to schema bylinescope.shared-counts.v1
by SHA-256 of sorted compact UTF-8 JSON. Recompute the complete receipt
for replay. A matching digest establishes no source or authorship.

**Exploratory controls.** Reuse the fixed 34 rows and all 204 one-cell
edits. Keep languages separate. Compare allowing each row its own total
to requiring one for all 17, with identical inclusive radii 0, 1, 10,
100 and 1000 around Table 2. Radius 1 was previously inspected. Count
edits infeasible at the stated total that become compatible under each
rule, retaining the four originally feasible edits. For inconsistent
tables report unique versus tied one-row omissions, the number of edits
where the changed row is absent from the explanations, and results for
both unmodified tables. Recheck narrow windows independently and include
wide-window counterexamples. These are sensitivity counts, not estimates
of a paper error rate or independent samples.

给多行同口径汇总分数指定标注总数的整数范围。列出所有最少暂时移开的行集合、
对应总数和保留行的整数见证。无解时另列一个删除任意一行便可行的冲突子集。
两种集合含义不同，均不判定哪个值有误。口径未确认则弃答。沿用同一表格的
204 次单格变动，比较逐行任选总数与全表共用总数。分别报告可解释、唯一与
并列情形，保留扩大范围时失去区分能力的案例。半径 1 已经看过，属于探索性复核。

**Post hoc extension.** After inspecting the five bounded windows, scan
the full 1..Table 1 token cap separately for each language. For each edit
return the minimum absolute distance from Table 2 to a compatible total,
including every tied closest total, once for the changed row alone and once
for the table. The other unchanged rows all work at their original total.
Use null and an empty list for no solution. Cross-check forward and inverse
sets for every source row and every edit. Do not extrapolate beyond the cap.
The study's fixed-paper sweep is separate from the interactive window limit.

五个窗口算完后追加探索。对每次改动求最近的可行总数，保留并列与无解，
上限为表 1 的测试词数。每个可行集合均通过正向和逆向两套算法核对。
仅限测试实体互不重叠、每个实体至少占一个词的假设。

**Post hoc localization boundary.** The English row 9 precision control
revealed tied omissions before the entire table became compatible. For
each of the 200 edits incompatible at the stated total, determine the
first radius at which the changed row ceases to be the unique minimum
omission. At every radius before joint compatibility the changed row is
an optimal singleton, since the original total is still in range. A tie
starts when some other singleton suffices. Count an alternative only
strictly before full compatibility. If the events coincide, compatibility
takes priority. Report the earliest tied (omission, G) witnesses, cases
that become compatible directly, and edits that stay uniquely localized
through the cap. The four feasible edits are outside this partition.

英文第 9 行的人工改动出现了先失去唯一定位、再恢复全表相容的情况。追加检验：
在原本不相容的 200 例中，逐例求首次出现并列单行解释的半径和总数。仅记录先于
全表恢复相容的并列，区分直接恢复相容、始终唯一和先出现并列三种情形。
这是对构造对照的事后分析，不推广至真实错误或其他语料。

## Typed entity counts v1 · 分项计数与汇总相加

Exploratory CoNLL-2002 numerical replay. Match 12 test panels per language
by exact overall triple against the organizer's Table 1. Do not use the
baseline as a participant. Keep the other five test panels separate.
One observation is a panel, not an independent corpus. Only display scores,
paper identifiers and table locators. Keep PDF and corpus text out of Git.

For each of LOC, MISC, ORG and PER, enumerate gold G, true positives t and
predictions n, all positive integers with t ≤ min(G,n). Check 100t/n, 100t/G
and 200t/(G+n) against closed rounding bins of ±0.005 percentage points.
Require the same four gold counts across supporting panels. Allow t,n to
vary by panel. Both methods require a feasible overall row at the sum of G.
The separate check permits its own overall t,n. The additive check also
requires those to equal the sums of the four class values for some witnesses.

At sum G ≤ 10,000, count (language, ordered four-count vector) pairs supported
by at least 10 of 12 panels under each rule. Retain all alternatives and
supporting row numbers for thresholds 9 through 12, also at 5,000. These
bounds and thresholds were chosen after exploratory inspection. Separately
enumerate every full panel solution up to 5,000 and compare the number of
distinct feasible totals per panel against using only overall scores.
Report empty sets and ties. Hash the canonical output. Never infer historical
truth, prevalence or intent. Optional local source checks verify file identity
only. No changes to the table skill, MCP, scoring of individuals or Audit 100.

使用同一组分项和汇总成绩。两种检查都要求四类标注数之和等于总数。
分别可行允许汇总行独立选命中数和预测数。联合检查要求存在一组整数见证，
使各类命中数和预测数分别相加也恰好等于汇总值。两种语言独立计数。
保留每个候选及支持它的行号，单列五组额外方法和所有无解情况。
这些上限和门槛是探索后的选择。复算只能证明给定模型下的相容性。

## CoNLL-2002 archive check · 历史语料版本核验

Follow-up to the frozen numerical analysis at 7119913984ec38e2fc9cef67696f45142aee3d4b.
Do not change its score cells, search bounds or thresholds. Re-evaluate its
12 participant panels per language at four specific count vectors. Compare
Dutch OldFiles vs revised and Spanish orphan-I recovery vs explicit B only.
For each, list the panel ordinals admitting an additive witness and compare
the entire class vector with the at-least-ten candidate set. Keep all exceptions.

Default replay uses fixed count summaries. With an explicit local --archive
path, validate the pinned SHA-256 first. Read only named members in memory,
count IOB2 starts and ends independently, reset on sentence boundaries, and
keep counts by type. With --nltk also check the pinned mirror, comparing Dutch
after Latin-1 to UTF-8 conversion and Spanish token and final-tag sequences
after excluding the extra POS field and final blank line. Do not export
text, execute archive scripts, fetch data, assume matching sentence order
between Dutch versions, or infer the actual submission of any participant.

固定前次成绩摘录与搜索规则，另检验比赛归档中的版本和西语边界处理。
主实验保留 12 张表各自的相容性，参赛者原始预测和评分环境仍未知。
常规复算只用计数摘要。传入原件时先核对摘要，仅在内存读取指定成员。

For Dutch, remove leading O document markers and match sentence token
multisets within each document ordinal. Reject any mismatch or a changed
label multiset on a repeated key. Count changed labels on unique keys.
Compare spans by key, start, exclusive end and type. Count a change of
type on the same boundaries once on each side of the span difference.
The number of label differences, changed sentences and span differences
have different units. These are post hoc alignment diagnostics.
按文档内的句子词序列对齐。重复句的标签多重集发生变化时停止比较。
分别报告变化的词标记数、句数和实体跨度数，跨度相同但类型改变时两侧各计一次。

## Fixed predictions under revised labels · 固定预测的重评分边界

Exploratory follow-up, 2026-12-29. [CoNLL#](https://aclanthology.org/2024.lrec-main.330/)
and [CleanCoNLL](https://aclanthology.org/2023.emnlp-main.533/) already study
NER label changes. For the [2002 Dutch test](https://aclanthology.org/W02-2024/)
ask which exact pooled F1 comparisons could change **without access to
submitted predictions**. Use the same archived panel ordinals, scores,
alignment and closed rounding assumptions as [the typed study](TYPED.md).
Keep all additive old-count witnesses. Abstain on empty panels and count
their pairs separately. Do not infer actual changes, rankings of people,
test validity or causes.

Fix a flat nonoverlapping typed prediction set for each panel across the two
aligned versions, independently across panels. Unit of overlap is a typed
span with identical boundaries. First bound the possible change of hits
using only the number E of changed token tags (each can affect at most
two old and two revised spans for valid IOB2), and the old and new totals.
Apply the net change of span count to both sides of this bound. Compare
this relaxation to using actual removed and added span counts. Count pairs
whose original strict order is no longer guaranteed by each bound, using
exact ratios and the same old scoring inputs. Treat a tie separately from
a reversal. Report all achievable new hit counts or justify endpoints,
explicitly verifying sufficient class counts, disjointness and available
outside tokens. Stop on a failed construction. Keep any reconstructed
predictions hypothetical and in memory only.

For feasible panels, compute jointly achievable strict orders, rank ranges
and maximum simultaneous inversions relative to their old ordering. Report
whether any exact ties are possible. Use independent tests including
noncontiguous score sets, overlapping but disjoint discrete values, and
pairs whose potential reversals cannot all occur together. The default
offline replay reads only published numerical summaries. With an optional
local pinned archive verify the summaries and prediction constructions
directly. Do not run archived programs, distribute text or predictions,
edit earlier measurements, or change the public table tool and MCP.

固定原有四类和汇总行的计分约束，枚举荷语旧版标注下的全部整数解。
同一张表的假设预测在两版中保持不变，每个系统可以有不同预测。
先按标签改动数给出保守界，再用实体跨度差集收紧。无解表、无法保证顺序、
严格可反转和精确并列分开报告。列出联合可达的严格排序数、各行名次范围及
同时可反转的最多对数。只在内存中构造假设例。默认读取数值摘要，另可指定
本地原始归档复核。结论限定为这些表格和评分假设下的可能性。

Additional sensitivity control after inspecting span counts, before the
production ranking replay. Retain the planned 2E-per-side control. Also
use removed + added ≤ 3E for aligned valid IOB2, with a separate proof and
small exhaustive checks. Apply the net difference to this bound too.
Neither token-only relaxation asserts attainability on this corpus.

追加对照保留原来的单侧 2E 界，并用合计 3E 界检验结论。
两种标签数界都只是放宽条件，未声称能在这份语料上达到。

## Whole-sentence sensitivity · 整句标注替换

Frozen before computing the intermediate budgets, 2026-12-29. Keep the
Dutch archive, old panel constraints, abstentions and fixed hypothetical
predictions of the revision study. Allow any subset of the changed
sentences to use revised annotations. Count one unit per whole sentence.
Report the least budget admitting each strict reversal, ties separately,
and the maximum jointly attainable inversions of a strict order at each
budget. Use exact integers. All rows face the same subset in a joint
witness. Predictions can differ between hypothetical witnesses.

Compare an unconstrained use of the full removed/added counts with
sentence-aware bounds for the same intermediate budgets. Check both
endpoints against revision_bounds.py. Export only anonymous numerical
summaries and a bilingual local page under docs/. Recompute from the
pinned archive optionally. No text, identities, submissions, per-sentence
identifiers, probability or historical rank claims.

延用荷语研究的旧版计分约束和弃答范围。每次整句替换标注，计算每对严格
反转的最低句数、精确平局和同一组替换下严格排名最多同时反转几对。
不同反例可选择不同假设预测。与忽略句数限制的全量变更界比较。
仅发布匿名数值。网页本地计算，原始归档由读者选择在本地复核。

Exploratory additions after the first threshold calculation. Retain
exact costs separately to detect disappearing ties. Give both controls
the attainable gold totals at each cost and add a stronger control
using per-sentence maxima. Count unresolved pair-budget cells at upper
limits 1 through 38. The browser searches from the lowest rank up.
Compare its 40 exact and 40 cumulative outputs with the Python replay.

首次计算后追加精确句数的平局检查与单句上界对照。各对照共享可达的标注总数，
按 1 到 38 句上限累计未决格。浏览器从末位逆推，和 Python 逐档交叉核对。

## Fixed output files under partial relabelling · 固定公开输出与部分重标

Local design dated 2026-12-31 before comparative scoring. Source filenames
and formats, including score-like suffixes, were visible. This is an
exploratory analysis. [CrossWeigh](https://aclanthology.org/D19-1519/) and
[Reiss et al.](https://aclanthology.org/2020.conll-1.16/) rescore systems on
revised data. [CoNLL#](https://aclanthology.org/2024.lrec-main.330/) also
studies annotation corrections. The preceding Dutch experiment asks which
orders could be compatible with score tables when predictions are missing.
Here the predictions are observed. Do the two endpoints decide the order
for **every** intermediate subset of revised sentences?

Use every plain text output in the
[SpanNER combination directory](https://github.com/neulab/SpanNER/tree/dc9af161f54a9f866fddbba3f24bd54b3808b99a/combination/results/conll03)
in filename order. No pickles or programs. Use the same repository's
data/conll03_bio/test.txt as the common reference and
[CoNLL++ test](https://github.com/ZihanWangKi/CrossWeigh/blob/77d0c2dbf1a039211426f0fecb11daabba8e7bd1/data/conllpp_test.txt)
for revisions. Require exact tokens and sentence boundaries after dropping
standalone document markers. Record discrepancies with embedded gold.
Parse typed half-open spans. I after a gap or a different class starts
a new span. Use each supplied prediction column unchanged. Evaluate exact
span sets, report nonflat or inconsistent data separately and abstain on
ambiguous alignment. No estimate of the probability of any revision.

For each pair use exact micro F1, one shared choice per changed sentence.
Report strict endpoint crossings, intermediate strict reversals relative
to the old order, ties separately, and the minimum sentence cost of each.
Compare with checking both endpoints and with independently choosing the
most favorable sentences for each system. Count all reversing subsets
exactly, including multiplicity of identical sentence effects. Use small
exhaustive examples and an independent implementation to test minimum
costs and all counts. Keep non-reversals. No joint order claim. Publish
only grouped numbers, checksums, source pointers, code and tests. Keep
tokens, raw labels, prediction sequences and sentence identifiers local.

对齐全部 12 份公开输出。对每一对系统使用同一批标注替换，保留原始预测，
用整数交叉相乘计算微平均 F1 的严格反转、平局和最少改动句数。两份完整
标注是观测到的端点，部分替换是反事实。只输出匿名汇总，不能将子集数
解释成实际概率，也不能把不同系统对各自的见证拼成一个真实排名。

Follow-up after the paired run. Use files 02 and 09 as an illustration
because both have flat predictions, no discontinuous I tags and matching
embedded references. Check every one- and two-sentence update directly.
Also filter by unchanged total gold count. This follow-up and selection
of the example are exploratory. The viewer enumerates all such small
subsets from the pooled effects. Test its counts on all 66 pairs against
the independent integer score calculation. Show the strongest example
against the old winner and both full endpoints. Keep ties out of strict
reversals. Export no row-level text.

完整计算后选取 02、09 作为演示，补充逐项核对全部单句和双句组合。浏览器
同时给出实体数不变的子集。可分别检查所有 66 对。端点取自完整标注；中间
情形在各自的限制下选出最不利于原赢家的一组，不能代表平均结果。

## One revision for the entire table · 同一批改动下的整张排名

2026-12-31 local, written after studying BylineScope #18 and its post-hoc example 02/09. Before computing the joint distribution here. No external registration. AI-assisted internal extension.

Closest comparisons checked 2026-12-31. [CoNLL#](https://aclanthology.org/2024.lrec-main.330/) analyzes corrected test data. [CrossWeigh](https://aclanthology.org/D19-1519/) provides CoNLL++ revisions. [BylineScope #18](https://github.com/zaki-zzz/BylineScope/pull/18) measures pairs of observed output files separately. Earlier Dutch analyses studied hypothetical predictions. The [earlier ten-file release](https://github.com/zaki-zzz/BylineScope/releases/tag/fixed-outputs-v1) already counted one- and two-sentence changes from the original labels on flat outputs. All four corresponding histograms and pair counts match that supplement. This extension includes all twelve files, both directions and three-sentence changes.

This control asks how many pair reversals co-occur when one and the same set of sentences is changed for the entire table of fixed English predictions. No priority claim.

Input evidence/outputs03.json from BylineScope ff75fb5, SHA-256 6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130. Sole data source, no text or identifying data needed. 186 changed sentences compressed as (gold delta, 12 hit deltas in file order, multiplicity). Each distinct choice of sentence indices has weight one.

Fix two panels before analysis, 01–10 and 01–12 in source list order. For each, use the original baseline and after that the revised baseline separately. For each baseline enumerate changing exactly k = 0, 1, 2, 3 sentences toward the other version. Filter separately for unchanged number of gold entities. For each eligible subset compute micro-F1 on each prediction with a common gold count. Count strict inversions of all file pairs relative to that baseline, ties separately. Use exact integer comparisons. Report the full histogram and number changing any pair, number affecting a top-scoring file, distinct pairs individually reversible, total pair events, maximum simultaneous count, and the original endpoint 02/09 counts for comparison. Compare the sum of pair counts to the union. Do not assume independence. Counts describe a finite space, not a label noise model. This is a structured sensitivity check and no significance testing or re-selection of systems.

Acceptance. Validate both endpoints and all set sizes, test repeated identical effects and ties, and confirm in a separate implementation by enumeration of the individual sentences. One-command clean replay under 180 s. Publish only the numerical replay and tests after matching both methods.

在原版和新版两个起点，分别枚举恰好换零到三句的全部选择。同时比较前十份和全部十二份文件，并单列参考实体数不变的结果。所有文件始终共享同一批改动。分别统计反转事件的次数、至少造成一对反转的改法数、第一名被超过的次数及精确平局。先用整数计算每一种共同变化的组合数，再用展开的句子独立枚举，逐项对比分布与各对计数。

## Shared orders under any number of revisions · 任意句数下可共同达到的排名

2026-12-31 UTC+8. The optimization plan preceded the new measurements. The full order extension followed preliminary examples. This exploratory analysis has no external registration.

[Reiss et al.](https://aclanthology.org/2020.conll-1.16/) compare scores before and after correction. [Alzhrani](https://www.mdpi.com/1999-4893/19/8/676) studies case removal for additive metrics. [The pair study](https://github.com/zaki-zzz/BylineScope/blob/ff75fb532401d09571cc3e47751b29b6a65ee9c5/FIXED.md) allows arbitrary subsets for a single comparison. [The joint study](https://github.com/zaki-zzz/BylineScope/blob/c6ab7b3370d5ca0a8d06ffa7e7a6ad6c6827f4bc/RANK-CHANGES.md) counts choices up to size three. Here each choice applies to all files, any number of sentences may change, and we ask which full rankings are possible.

Keep evidence/outputs03.json at SHA-256 6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130. Use the typed exact-match micro F1 projection. Cases use 10 flat or all 12 prediction files, the original or revised labels as start, and unrestricted or unchanged reference size. A tie retains the starting order. Count strict pair reversals. For each required number r, minimize edits causing at least r reversals. Report unreachable orders still admitted by all pairwise constraints and transitivity, on the same files and choices. All effect counts are integers, each in [0,multiplicity]. The eight cases overlap. No sampling or inference about annotation quality.

Validate evidence/orders03.json with exact arithmetic. Verify a witness and a lower bound for each reachable order, a contradiction for each remaining candidate, and full enumeration of all orders allowed by locked comparisons. Verify that every unlocked pair can actually reverse in that case. Reject omitted candidates and invalid certificates. See ORDERS.md for the inequalities and data format. The standard-library replay must finish within the existing 180-second gate. Numerical optimization is optional and separate.

每句从两个版本中选一个，所有预测共用同一份参考标注。平局保留起点顺序，只计严格反转。起点、文件范围和参考实体总数限制共八种设置。逐种核对哪些排名可以出现、每种最少改几句、哪些组合虽满足逐对约束却不可能同时出现。以同一输入比较两种方法仍未排除的不可达顺序数。仅处理公开数值，不评价个人。

## How many files must be checked together? · 一次需核对多少份预测

2026-12-31 UTC+8. Exploratory follow-up to the [published order certificates](https://github.com/zaki-zzz/BylineScope/blob/bd6ead1b506c393122ef593b218ca2a3bf4cfe02/ORDERS.md). The candidate orders, costs and a four-file conflict are already known. [Gottlob](https://www.cs.ox.ac.uk/files/4439/GottlobMinimalCP11.pdf) studies representation by projections in constraint networks. Here the coordinates are pair orientations, the permitted subsets are induced by files, and each projection carries the minimum shared sentence cost. This experiment measures how much information those projections retain. It assumes the full certificates as input and makes no claim about speeding up their construction.

Use the eight settings of evidence/orders03.json at SHA-256 4aac3f7c316803d3693829fb73a6ba11f85188678ac8f99b2168a58151408a2c. Check all proofs first. For every candidate q and each k from 2 through n, take every k-file subset. Find the minimum edit cost over all attainable orders agreeing with q on those files, infinity for no such order. Maximize over subsets. Different subsets may use different witnesses. Keep the established tie rule. At k=n the bound must equal the exact cost. For smaller k record attainable orders underpriced, impossible orders admitted, largest finite shortfall, and the smallest k resolving all budgets. Projected budgets are upper limits on the number of edits. Each candidate counts once per k. Report controls and settings separately. Output JSON represents infinity as null.

Check against literal ordered subsequences, include small constructed instances, test all integer budget cuts with the full data and replay offline with the existing gate. No probabilities or claims about the quality of annotations.

同一份候选排名，每次只取其中 k 份文件，保留相对顺序。算出实现各个局部顺序所需的最少改句数，再取最大值。允许不同小组采用不同改法。比较这个下界与全表共用同一改法的实际最低成本，分开列出代价低估与不可达排名漏检。起点、是否固定参考实体数、文件范围按原研究分列。使用已核验的全表证书，测量局部信息损失。

## Six-file replay page · 六份文件的局部排名演示

2026-12-31 UTC+8. Extend the [numerical study](https://github.com/zaki-zzz/BylineScope/blob/cb51d777fb7f7d8bea09c462490683e4e38668fc/SUBRANKINGS.md) with an offline view of the target order 08 02 09 06 12 11 01 07 04 03 05 10. Use the existing cost definition. No new dataset or performance claim. Include the same twelve files and all four reference modes. For a selection of at least two files, report the cheapest attainable extension agreeing on that selection, with a witness row within the chosen setting or an explicit impossible state. Break equal costs by lexicographic order of the file identifiers as integers. For smaller selections prompt for another file. Group curves show the maximum of these local minima over all groups of a given size, including impossible outcomes. The default six (09 06 12 11 01 07) cost 49 under the original fixed total. Adding 02 makes that target impossible.

The page needs only local resources. Test the array against the verified input, and compare the browser lookup for all 4 × 4,096 file selections to direct subsequence matching. Include the 52 empty or singleton cases in the internal solver test, with no ranking verdict for these in the UI. Test both languages and desktop and mobile viewport widths.

只演示指定的一个目标顺序。每次选择至少两份文件，返回保持所选相对顺序的最小改动量与完整实例。图表显示同规模所有小组中所需改动的最大值。页面查询存档记录，Python 程序核验原始证明。

### Language links · 语言链接

2026-12-31 UTC+8. On the [previous page](https://github.com/zaki-zzz/BylineScope/blob/e1a5c64ee5eb908e1a8ceec4e6e4d8f4396e0f1b/docs/panels_view.js), only initial load read the fragment. Follow `#zh` and `#en` in the same tab and through history. Other fragments default to English. The language button replaces the current fragment. Switching languages keeps the selected files, label setting and computed result. The link specifies only the language.

同一页打开中英文链接或前进后退时，保留当前文件、参考标注与计算结果。按钮更新当前链接的语言。链接只指定语言，新开页面仍从默认六份文件开始。

## Paired accuracy reports · 配对准确率核查

2026-12-31 UTC+8. [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) computes McNemar's test from counts. [statcheck](https://github.com/MicheleNuijten/statcheck) checks reported statistics. Here the table is missing. Given N (1–5000), two accuracies in percent (0–4 decimal places) and a printed two-sided exact conditional p (1–6 decimal places), invert the three rounded values on the same N binary outcomes. Round half up at each input's own precision. Use plain ASCII decimals without signs, exponents or leading integer zeros. Preserve trailing precision. Reject unsupported input. Set p=1 for zero discordance by convention. No adjusted, asymptotic, one-sided or mid-p tests, aggregates across folds or different denominators.

Both paired_report.py and docs/paired.html produce bylinescope.paired.v1. Store input as four strings [N,A,B,p]. For all tables compatible with the percentages, return tables, matched, bins (sorted pairs of integer p units and table counts), status (no-margins, incompatible or compatible), and lower, hit, higher for the nearest strictly lower, identical and nearest strictly higher printed p. Each available entry gives p as printed, count and the lexicographically least cells [both correct,A only,B only,neither]. Use null for missing entries. The JSON envelope includes a SHA-256 of the compact, sorted-key ASCII payload. Recompute everything on verification. The language fragment controls language only. Edits invalidate stale results. All arithmetic runs locally.

Compare a continuous inclusive range of printed p against discrete support on the same 1,001 possible three-place reports for N=100, A=80%, B=90%. Compare both to direct binomial sums on the integer tables. Count false accepts and false rejects separately. Include 0.010 and 0.013 and independent small-N tests. This synthetic comparison measures lost information from a range, with no inference about people, real-world error rates or the validity of the test design.

给定同一批 1 至 5000 个二元结果、两项百分比和印出的双侧精确 McNemar 检验 p 值，分别按原小数位四舍五入，反查是否存在相容的整数配对表。精确列出各个可达印刷值的表数及相邻示例。无分歧约定 p=1。排除多折平均、异分母及其他检验口径。浏览器与命令行复算同一份带摘要的 JSON。用 100 题、80% 和 90% 的全部三位小数 p 值检验只看上下界会多放过多少个值。合成对照只检验数字能否同时成立。

## Three reports on one sample · 三组比较能否共用一批样本

2026-12-31 UTC+8. [Paired v1](https://github.com/zaki-zzz/BylineScope/blob/604b369ff7595b67705065604defa49211ae3d37/PAIRED.md) inverts one exact [McNemar test](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html). The binary triangle constraints are established [marginal consistency inequalities](https://www.cs.columbia.edu/~blei/fogm/2023F/readings/WainwrightJordan2008.pdf#page=233). Here we combine three rounded inverse tests with one finite sample of binary outcomes. Use synthetic inputs, without interpreting the result as evidence of intent.

`joint_report.py` and the standalone offline `docs/joint.html` use the same round-half-up conventions and bounds as paired v1. Input is seven ASCII strings [N, A%, B%, C%, pAB, pAC, pBC], without percent signs. Each comparison uses the same ordered items, binary correctness, raw two-sided exact conditional p with p=1 for no discordance. Only plain decimals as above. Do not accept inequalities, different samples, adjusted p values, other tests or cross-fold means. The calculation checks the stated assumptions, not whether a source meets them.

Canonical payload `bylinescope.joint.v1` has exactly schema, input, status, pair_counts, shared, feasible, excluded, witness, conflict. In AB, AC, BC order, pair_counts gives the numbers of distinct pairs of integer correct totals permitting each comparison independently. shared counts integer triples of correct totals passing all three separate checks. feasible counts those triples admitting a joint eight-cell table. Count each totals triple once regardless of how many tables realize it. excluded counts the other shared triples by cause in order [perimeter, AB, AC, BC]. A status of no-margins means some percentage gives no integer count. Else use pair-impossible if any pair count is zero, totals-conflict if none share totals, joint-conflict if none admit a table, compatible otherwise. Always compute all pair counts.

witness is null or {totals, distances, cells} for the lexicographically first feasible totals. For each pair, the permitted numbers of disagreements form a step-two interval. Start distances at their minima. If one exceeds the sum of the others, increase the other distances within their intervals in AB, AC, BC order until equality. Require sum at most 2N. Choose the smallest possible all-correct cell for those distances. Output the eight counts in binary ABC order 000 through 111, 1 indicating correct. conflict is null or {totals, ranges, reason} for the first shared but excluded triple in lexicographic order. ranges contains three [min,max] distance pairs. reason is "perimeter" if the minima sum to more than 2N or the first label "AB", "AC", "BC" whose minimum exceeds the sum of the other maxima. Include both examples if both exist. As in paired v1, return {payload,sha256} over compact sorted-key ASCII payload JSON. Recompute everything on CLI verification. No network reads. Browser edits invalidate results.

Frozen control. N=20, correct totals 6, 10, 14, p values printed to three decimal places. Form the Cartesian product of all individually attainable printed p values. Compare paired v1 and the joint check on every member against direct enumeration of all nonnegative eight-cell tables with those margins and direct binomial sums. Report false accepts and false rejects. Require valid witnesses, a strict improvement in false accepts and zero new false rejects. Replay this fixture in `python reproduce.py`. Check both languages, keyboard operation, narrow screens, input rejection and exported receipts.

同一批题给出 A、B、C 三项准确率及 AB、AC、BC 的三个原始双侧精确 McNemar 检验值。先检查每一对，再判断是否有共同的三个答对总数，最后找一张八格联合表。统计单位是不同的答对总数组合。给出可行示例或分歧数范围与冲突原因。例表仅供复核，出现不相容时先检查分母、检验方法、舍入及原始记录。

### Two-model command replay · 两模型命令行复算

The paired v1 CLI accepts the four original strings as positional arguments. Replay both PAIRED.md examples in an isolated Python process and compare the serialized results with the function interface. With N=100 and 80%, 90%, require zero matches for 0.010 and two for 0.01. Verify the saved files from another working directory. The payload schema stays unchanged.

四个位置参数按字符串保留精度。用文档中的两个命令实测表数，再从临时目录校验导出的 JSON。

## Printed digit stress test · 单位数字替换对照

2026-12-31 UTC+8. The [joint report check](https://github.com/zaki-zzz/BylineScope/blob/9e5779b2db732ecf1b36cd5cff8ff34f11eb3d7c/JOINT.md) includes a 20-item synthetic control. Extend the evaluation to constructed reports from [tsml-eval classification fixtures](https://github.com/time-series-machine-learning/tsml-eval/tree/c3eeddb10224710d30cf511c24b3863881f39e7a/tsml_eval/testing/_test_results_files/classification), following the [result format](https://tsml-eval.readthedocs.io/en/stable/examples/results_format.html). This extension was measured locally before being added to the repository. It does not change the solver or either report schema.

Use testResample0.csv for every estimator under classification/{estimator}/Predictions/{dataset} on datasets with at least three such files. The source snapshot has 17 qualifying files across four datasets, giving 41 sorted triples. Exclude neither exact ties nor perfect predictions. Define item pairing by row offset conditional on equal test headers, row counts and ordered true labels. No item identity claim. Preserve correctness bits and input digests. Offline verification uses those bits. Optional verification against a local upstream checkout must recheck membership, digests, headers, labels and the derived bits. Never execute upstream code.

Build percentages with two places and calculate raw p values directly. Primary precision three, also report two and four separately. Replace exactly one fractional p digit at a time with each of the other nine digits. Count out-of-range values separately. Compare individual and joint checks on every valid edit against independent overlap enumeration conditional on the first model. Validate every unedited report and every returned witness. Count each edit per dataset, model triple, edge, position and replacement. Repeated strings across triples are distinct events. Report additional rejections, still possible edits, disagreements, per-dataset counts and an ordered event digest. Require zero discrepancies with the reference and at least one extra rejection at primary precision. Suppress no zero-gain strata.

此前的合成对照检验算术边界。本轮用公开测试文件构造同批正误记录，逐位替换一个小数位，统计逐对检查漏掉的联合矛盾。逐行对齐是实验定义。改动由本项目生成，不归于上游。按数据集与精度分开报告，结果不能估计实际论文中的错误率。

## Item-keyed score matrices · 逐题编号的得分矩阵

2026-12-31. [Desai et al.](https://huggingface.co/datasets/madesai/what-ai-benchmarks-actually-measure/tree/312b2fc765628cadbdc6117afee77f76803f2ba1/scores) supply item-keyed scores. The [previous control](https://github.com/zaki-zzz/BylineScope/blob/edc3701a8142bdb4ce9f390a2e4c5da941268e1b/DIGITS.md) stipulates row pairing and edits a digit. Here we use source item keys and add a transposition control. Keep only keys, model identifiers, binary scores and explicit missingness. Verify the six pinned file digests before optional offline Parquet conversion. Reject duplicate or blank keys, invalid scores and unequal widths. Scope keys by task.

The initial complete-matrix rule admitted no tasks. After inspecting missingness, freeze two supplementary analyses before calculating test results. For BoolQ, GSM8K, HellaSwag, IMDb, OpenBookQA and TruthfulQA separately remove every incomplete row (rows) or independently remove every incomplete model column (cols). Never impute, iterate, pool, or conceal a zero-gain task.

Cover every unordered triple of retained model IDs sorted by code point. Use the same raw exact McNemar and rounding conventions as the digit control with two decimal places for percentages and three for p. Check originals. Replace each fractional p digit with each alternative, and separately swap each pair of printed p values once. Exclude out-of-range replacements and unchanged swaps respectively. For each task and control publish all denominators, pair rejections, additional joint rejections, still compatible events and triple counts with any extra rejection. Compare ordered decisions against independent integer-overlap enumeration. Recheck examples with the CLI. Treat the reports and edits as our own constructions.

六个原表均有空值，最初规则未纳入任何任务。看过缺失情况后，分别保留完整题目或完整模型，两种补充分析分开计数。检验值由本项目构造。每种组合都做单数字替换及两列互换，保留无增益结果。不能据此估计论文错误率或评价模型优劣。

The self-contained bilingual report at `docs/matrices.html#en` or `#zh` must display counts from the replay, expose both denominators and show a checkable conflict when available. Serve no telemetry. Keep the two filters and the edit types separate.

双语图页须与离线结果相同，分别显示占逐对通过和全部有效改动的比例，切换处理方式或改动类型时同步刷新示例。

## Published accuracy drops · 已发表准确率对照

2026-12-31. [Kübler et al., ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf), Tables 2 and 5–9. [Aggregation implementation](https://github.com/amazon-science/LLM-Accuracy-Stats/blob/ec2fa1d6ebc5c2690560ded97deef887f16836ec/aggregation_script.py#L144-L203). Compute the inclusive tail of the maximum of independent standardized binomial counts via strict lower tails and integer comparisons. Report both tails and tie mass. Skip tasks without flips and abstain on all zeros.

`exact_drop.py` takes up to 64 pairs of nonnegative integers (baseline only, variant only) and 20,000 total flips. Preserve exact event counts and the power-of-two denominator. Compare against exhaustive small cases and the resolution of the upstream default simulation. A simulated zero is not a contradiction.

`drop_study.py` checks all 21 pooled accuracy ranges against the summed task ranges assuming the same micro-averaged items. Use nearest rounding half up and also closed endpoints. Preserve missing and malformed tokens. Recompute pooled, Fisher and max-drop values only from available disagreement counts. Check aggregate-only implications separately. The editable `docs/drop.html` case must distinguish printed inputs from edits.

按同批样本、按题数汇总的前提核对 21 行。由分歧数复算单侧统计量，比较正文和算法所述方向，保留缺项。没有重跑模型，改数只作试算。

## Workbench distribution · 工作台发行

2027-01-01. Check the two README download paths together. On a workbench
version tag the generic ZIP, portable ZIP and checksum links must match
that tag. Study releases use their own tags. Test the extracted Windows
archive with its own Python interpreter and the optional PDF tools
available on PATH. Keep browser-only and portable instructions separate.

For the v0.14.0 citation attachment comparison, use the v0.13.1 module
and the module from 7c80fdc on the same generated cases. Verify both
release modules by SHA-256. Keep the earlier regression and the new
prefix sample separate. The unit is a distinct constructed input.
Require the selected DOI and attached snapshot DOI to agree on each
new positive. See [DOI-TRIAL.md](DOI-TRIAL.md) for controls and limits.
The default offline comparison remains the sentence-budget replay.

工作台版本标签须对应中英文入口中的通用包、便携包及校验链接。另发的实验使用
独立标签。Windows 上实际解压，再用内置解释器实测。引文关联的两套构造输入
分开报告，保留原有逐句改标复算。

### Printed DOI boundaries / DOI 换行边界

Use the same boundary rule for the citation map and CV comparison.
Keep the printed citation text and locations. A resolver URL ending at
`doi.org/10.` may continue on the next line on the same page if that entire
line supplies a registrant and suffix. A bare `10.` cannot anchor that join.
A standalone suffix after a slash can contain a balanced parenthesized number.
Preserve the next numbered entry and any independent DOI.

A period or underscore before a standalone numeric fragment can belong to
either the identifier or another field. Also check for an item number with
an encoded angle bracket after a year. Keep these fragments for review and
withhold both the shortened and guessed match. Page labels with delimiters
and ordinary prose stay separate. Keep the schemas and release comparison.

引文定位与简历对账共用边界规则，保留原文和行号。
解析网址末尾的 `doi.org/10.` 可以和同页紧邻下一行的
完整注册号及后缀拼接。孤立的 `10.` 不够。斜杠后的独立后缀允许带括号的
数字。句点或下划线后的独立数字片段，以及年份括号后带编码尖括号的编号，
需要结合原文核对。保留片段，暂不向截短或猜测的标识关联快照。新编号条目、
独立 DOI 和带分隔符的页码保持独立。

For a break immediately after `(SICI)`, only rejoin a complete legacy
identifier under the existing syntax check. A structured tail after a
parenthesis or a single token after a period can be ambiguous even
when the latter contains no digits. Keep uncertain entries for manual review.

在 `(SICI)` 后断行的旧式编号仅在通过现有完整语法检查后合并。右括号后
的编号或句点后的单个字母串也可能存在歧义。此时保留原文供核对。

The reference form must not promote an unresolved fragment to a query by
validating its shorter first line again. Keep the printed source visible
for correction. Do not infer a DOI across a blank line or PDF page break.
Only explicit edits can supply a lookup key for a held row. Preserve valid
neighbouring entries, complete four-column input and the existing snapshot format.

参考文献查询框保留待核片段的原文，不将截短的首行重新当作查询编号。
空行与 PDF 换页隔开的片段不自动拼接。待核行由使用者补充查询字段后再查。
相邻完整条目、四列输入和快照格式保持不变。

### Inspect a held PDF reference / 查看待核行所在的原页

2027-01-01. [PDFx](https://github.com/metachris/pdfx) collects PDF links,
[GROBID](https://github.com/grobidOrg/grobid) parses citations and
[Metacheck](https://github.com/scienceverse/metacheck/issues/411) describes
links split during extraction. Here a held DOI draft must lead back to
the corresponding printed lines before a query. Preserve all extraction
and consent decisions. Carry physical page and line numbers through
grouping, including repeated text and uncertain page breaks. Render on
request from the local file. Require the same SHA-256 before displaying
the image. Mark lines only when the browser rendering and extracted
text agree at those positions. Drop stale renders on close, edit,
removal, reimport, clear or batch change. Keep file and coordinates
out of queries and reports.

Compare the two released preview forms on 99 JOSE papers. Count
non-host links and host footers separately. Check the new control
on the same inputs as a post hoc follow-up.

将待核 DOI 与原 PDF 物理页、行号一起保存。相同文字在两页出现时必须分别定位。
页边界两侧均可查看。按需本地打开，文件摘要不符时不展示，原行不符时不标记。
查看不会改变查询或导出数据。关闭、改动或切批后取消过期渲染。

## Embedded DOI evidence · 2027-01-01

When the reader can mark a held source on its verified page, show the
single DOI destination attached to those lines, separately from the printed
text. Use local PDF annotations only. Show how many marked lines carry that
destination. Abstain on multiple DOI targets, invalid coordinates, unreadable
annotations or unverified text. Keep the value inert. Never fetch it,
autofill it or change the lookup, preview, report or original citation.

Compare source views with and without this evidence on all held rows of
the next 96 JOSS candidates. Count missing evidence and independent
agreements, disagreements and abstentions. Preserve a misleading target
in the synthetic control. A link can differ from what was printed.

待核原页只读显示同一 DOI 链接目标及其覆盖的标记行数。显示前核对文件和原行。
不打开链接，不改输入或查询。多目标、无可读目标、几何信息无效时保留原页供人工核对。
链接与印刷文字可能不同。按待核行计数，单列另一提取器的支持、冲突与无法核对。

Keep the first 96-candidate comparison. Thin continuation rectangles can
occupy less than half a line. Require each vertical midpoint to fall in
the other interval, and half the narrower width to overlap. Recheck those
cases separately from a fresh 60-candidate comparison. Keep all abstentions.

保留首次测量。短链接框按纵向中心互含、横向至少覆盖较窄一方的一半来判断。
复测首批时标明为事后修正，另取随后 60 篇独立报告。

### Wrapped link regression · 2027-01-01

A single rectangle may tightly enclose both marked lines with its centre
in the gap. Accept both only when the rectangle spans both centres,
fits the outer edges of the two lines and passes the width test for each.
Leave gaps and page-sized boxes out. Preserve the midpoint test for
individual links. Exercise synthetic PDFs separately from the archived
measurements. The display, evidence format and comparison units stay fixed.

单个紧贴两行的链接框可同时覆盖两行，即使中心落在行间。只覆盖行间或
远超文字范围的框不计。保留原有单行中心判断。合成回归用例与历史记录分开。

For the vertical control, the lines occupy [100, 110] and [120, 130].
The four columns are top, bottom, original covered count, revised count.
The link and lines share the same horizontal extent. Python checks these
intervals independently. The Node test compares the actual reader to the
same three rows. These synthetic cases do not estimate population rates.

## Five references in the browser · 2027-01-01

Open `docs/doi.html#en/2` or `#zh/2` to examine the printed 2025 and
embedded 2026 together. Keep the original five synthetic rows in PDF order.
Allow direct selection, keyboard navigation, browser history, a language
switch, a link overlay and inspection of the whole page. Present both
conflicting targets as text and leave the no-link example unresolved.
Do not visit DOI URLs, accept uploads or request anything beyond local
page assets. No machine judgement of author intent or human study claims.

Use the same BrowserLines matcher as the offline reader. Package the
recorded PDF.js rendering, line boxes and annotations of the bundled
sample. Bind them to the source PDF digest. Compare all five outcomes
against the original file in a real browser. Count rows missing a single
target in a print-only view and the annotated view. Count a row with
two different targets as unresolved. Do not pool synthetic examples
with the previous observations on published articles.

中英文演示复用离线工具的判定程序。仅用五条合成样例，切换语言、标注和
整页时保留当前条目。链接只作文本显示。对照原始 PDF 核对坐标和结果，
仅统计示例中无法唯一识别链接目标的行数。实际论文核查仍在下载版完成。

After a language change the URL can change before the browser handles
the hash event. Check the rendered language and the selected row together
before reading the translated controls. The counts are language independent.

切换语言后同时核对页面语言和选中行，确认译文已显示。两种语言的读数应一致。

## Explicit link areas · 2027-01-01

When PDF.js provides explicit rectangular Link quadrilaterals, test each
area separately against the marked lines. Ignore the space between areas.
Count a line once, even for repeated areas. Preserve competing destinations.
A broad enclosing rectangle cannot fill a gap. Keep the two-line shortcut
for links without quadrilaterals. Reject malformed coordinate groups instead
of guessing a target. The unit remains a line with a visible destination.

PDF.js 给出分开的矩形链接区域时，逐块核对标记行。区域之间的空隙不算链接。
同一行重复覆盖只计一次。保留不同目标之间的冲突。仅当链接没有分块时才应用
紧贴两行的规则。分块坐标异常时保留待核状态。仍按行计数。

A point-sized link outside all selected lines may be ignored only when
its exact URL also has a nonempty rectangular link on that page. The point
never contributes coverage. Keep a point on a selected line, an isolated
point or a zero-width or zero-height segment unresolved.

面积为零的点不计作链接覆盖。只有该点位于所有标记行之外且同页另有完全
相同网址的普通有效矩形时才忽略它。压线点、孤立点、零宽或零高的线段仍待核对。

Check every recognized DOI area before reporting a conflict. A malformed
area takes precedence over conflicting targets in either annotation order.
先检查所有可识别的 DOI 区域。遇到异常坐标时优先报告无法读取，与链接顺序无关。
