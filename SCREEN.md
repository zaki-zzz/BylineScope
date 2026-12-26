# BylineScope · 批量核对出版更新 / Batch publication updates

在包含 `screen.py`、`bibliography.py`、`records.py` 的目录中运行。只需 Python 3.11 或更新版本的标准库。
Run in the directory containing those three files with Python 3.11+ and the standard library.
Windows 可将 `python` 换成 `py -3.13`。

## 离线试用 / Offline demo

```sh
python -B -X utf8 screen.py --demo --out demo-run
python -B -X utf8 -m unittest test_screen -q
```

演示和测试只使用虚构记录，不联网。演示中三条 DOI 都有模拟响应，只有一条作品进入待核对队列。
The synthetic demo makes zero network requests. It simulates a corrected work, its correction notice and a record without links. Only the first enters the queue.

## 自备清单 / Bring your own CSV

使用 UTF-8 CSV，可带 BOM。最多 200 行数据。表头允许任意顺序的 `tag`、`pid`、`doi`，至少有 `pid` 或 `doi` 一列。
`tag` 是可选的本地批次代号，建议避免写入姓名或联系方式。以下示例是虚构占位符，联网前请替换为要核对的公开标识符。

Use a UTF-8 CSV with an optional BOM and up to 200 data rows. Include a `pid` or `doi` column, or both. Only these columns and optional `tag` are accepted. Use opaque local batch tags. Replace the fictional placeholders before any live run.

```csv
tag,pid,doi
batch-A,,10.0000/mock-work
batch-A,xx/mock,
batch-B,xx/mock,10.0000/mock-update
```

```sh
python -B -X utf8 screen.py input.csv --out doi-run
python -B -X utf8 screen.py input.csv --per-pid 10 --out profile-run
```

- 默认只查显式 DOI。仅有 PID 的行标注 `pid-disabled`。两者都填时只查 DOI，PID 作为本地备注，未验证署名关系。
- `--per-pid N` 允许 0 至 50，仅扩展没有 DOI 的 PID 行。按 DBLP 返回的作品顺序取前 N 条，缺 DOI 的作品保留原位。实际候选数、截取数和上游部分返回标记见 JSON 的 `profiles`。
- 填裸标识符，不填网址。输入先整体校验。输出目录需要是新目录，每次运行使用不同名称。
- Only explicit DOIs are queried by default. With both fields filled the PID remains local and the byline is unverified. PID-only rows are skipped unless enabled.
- `--per-pid N` (0–50) takes the first N eligible works in returned DBLP order for PID-only rows, retaining works without a DOI. Check `profiles` for eligible/selected counts and partial retrieval. This sample need not represent the full bibliography.
- Supply bare identifiers. The CLI validates the entire input first. Choose a fresh output directory for each run.

## 如何复核 / Reading the evidence

1. `report.json` 保存 UTC 时间、本地分组、来源、覆盖统计和作品队列。按 `review_queue` 中的 DOI 找到 `works` 里对应的全部输入行。分组仅供本地记录。
2. `works.csv` 的 `line` 对应原清单行号，一条 PID 可展开多篇作品。`priority` 从 1 开始，只按作品接收的不同更新链接数降序排列，同数保留输入顺序。
3. `events.csv` 用 `line` 和 `doi` 对照作品，逐条列明 `event_direction`、原始类型及中文释义、关联 DOI、日期、来源和缺失标记。先读关联通知，再查后续恢复或澄清。记录可能同时有两个方向。

The JSON preserves UTC timestamps, sources, local groups, coverage and a DOI review queue. Match CSV rows by input line and DOI. Priority 1 starts with the most distinct incoming links, ties in input order. Check all event dates and sources, including subsequent reinstatements. A single record can carry both directions.

| 方向 / Direction | 含义 / Meaning |
| --- | --- |
| `updated-by` | 当前作品收到更新，关联 DOI 指向通知。The linked record updates the queried work. |
| `update-to` | 当前记录更新其他作品，仅此方向不进入队列。The queried notice updates the linked work. Outgoing links alone never enter the queue. |

`incoming` 表示有入向更新，`notice` 仅有出向更新，`none` 表示本次查询未返回链接。
`missing` 表示没有可查 DOI 或候选，`failed` 表示索引、网络或响应异常，`skipped` 表示未启用或批次中止。具体原因见 `reason`。
Types include corrections, retractions, expressions of concern and reinstatements. Unknown types retain the source string. A `none` response means no returned links. Missing, failed and skipped records remain outside the checked denominator. Check `reason` for details.

统计口径 / Counting rules

- `slots` 计入展开的作品和未解析行。`units` 按 DOI 去重，无 DOI 的行各计一次。`checked` 仅含成功收到有效响应的不同 DOI。各本地分组独立去重，不宜相加。
- `updated_fraction = updated_works / checked`，`links_per_checked = incoming_links / checked`。分母为零时两项均为空。每个关联 DOI 在同一方向只计一次，缺关联 DOI 时按原始类型和日期合并。多来源证据仍分行保留。
- Coverage counts unique DOI responses (`checked`) over deduplicated units, retaining each unresolved slot. Each tag deduplicates independently. The two ratios above are null without successful responses. Distinct links use linked DOI per direction, falling back to type and date. Multiple sources remain visible.
- 这些数字描述作品核对工作量。更正、撤稿等更新本身不能认定个人存在学术不端。These are review workload measures. Publication updates alone cannot establish misconduct.

## 数据流 / Data flow

本机保留清单、标签和报告。仅向 DBLP 发送待展开的 PID，向 Crossref 发送待查的 DOI。报告含输入标识符，请保存在非公开目录。CSV 的潜在公式前会加单引号，原值见 JSON。
批次内复用结果，串行调用两次查询之间等待至少 1.1 秒。DBLP 的已有函数在 XML 服务不可用时可切换到公开 SPARQL。网络错误或无法获取目录会停止新的查询并保留已有结果。

Only required identifiers leave the machine, to DBLP (`api.dblp.org`, fallback `sparql.dblp.org`) and Crossref (`api.crossref.org`). Keep reports private. CSV escapes potential formulas and JSON retains values. Serial lookups are cached per run and spaced by 1.1 seconds between high-level calls. Network or profile failures stop new lookups. Exit 0 means no failed queries, 1 means a saved report with failures, 2 indicates an input or output error. Inspect skipped and missing rows even after exit 0.

[Crossref 更新方向及覆盖范围 / Update direction and coverage](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) · [Crossref 更新类型 / Registering updates](https://www.crossref.org/documentation/register-maintain-records/maintaining-your-metadata/registering-updates/)

相近工具 / Related tools — [RWCheck](https://github.com/khan-lab/rwcheck) · [Retraction Radar](https://github.com/HelenoPaiva/Retraction-Radar)
