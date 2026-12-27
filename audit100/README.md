# Audit 100 · 百例复核

A number can appear in a paper and belong to the wrong experiment. Open [the Falcon table](tables/7f373eac8e08.tex). Both rows use 30 and 70. The control reports 50. Falcon reports 55. Looking for 50 anywhere in the result column would silently accept Falcon.

[示例表](tables/7f373eac8e08.tex)的两行都用了 30 和 70。对照行写了 50，Falcon 行写了 55。只在结果列里搜索 50 会放过这条差异。按行名与列名取值后，输入允许的均值范围是 49.5 至 50.5，报告值范围是 54.5 至 55.5。

## Reproduce · 复算

Run from the source root. Python 3.10+ alone runs the example and the 60-case core. For all 100 cases also install Node.js 20+ and Poppler with `pdftotext` on PATH. The runner works offline. Keep `audit-run` as a new directory.

在源码根目录运行。示例和 60 例子集仅用 Python 3.10 以上版本。全量需要 Node.js 20 以上和可直接执行的 Poppler `pdftotext`。计算过程离线。导出请选择不存在的目录。

```sh
python audit_table.py audit100/tables/7f373eac8e08.tex --row Falcon --columns Left Right Result --op mean
python benchmark.py
python benchmark.py --core
python benchmark.py --out audit-run
python benchmark.py --score audit-run/predictions.jsonl
```

The first command reads columns 4, 3 and 2 in that order. For local PDF input choose a page with `--page 1` and name its first column with `--stub Method`. Give single-token labels, then input columns and the output column. Operations are sum, mean and difference (second minus first). This reader expects a single flat rectangular table with a unique header and short row names. It uses Poppler's layout text for PDF and literal, one-line rows for a standalone LaTeX tabular environment. No TeX compiler runs. Check the original layout, units, weights and row identity by eye. Scans, nested headers, macros and general paper extraction are outside the test.

第一条命令依次读第 4、3、2 列。也可对本机 PDF 用 `--page 1` 指定页，`--stub Method` 指定首列标题。先写输入列，再写结果列。支持求和、均值、差值（第二项减第一项）。只处理单个扁平矩形表，表头唯一、行列标签无空格。PDF 用版面文本，LaTeX 只读独立 tabular 的单行字面量，不调用编译器。仍须核对原始版面、单位、权重与所选行。未覆盖扫描件、复杂表头和通用论文抽取。

## Frozen v1 · 固定对照

| Task / 任务 | Cases | Difference / 差异 | Compatible / 相容 | Unverified / 弃答 |
|---|---:|---:|---:|---:|
| PDF arithmetic / PDF 表格 | 15 | 6 | 6 | 3 |
| Literal LaTeX / LaTeX 表格 | 15 | 6 | 6 | 3 |
| Precision, recall and F1 / 指标 | 15 | 6 | 6 | 3 |
| Ordered bylines / 署名版本 | 15 | 6 | 6 | 3 |
| Reference metadata / 书目字段 | 15 | 6 | 6 | 3 |
| Exact configuration paths / 实验配置 | 15 | 6 | 6 | 3 |
| Public correction links / 公开更正关系 | 10 | — | — | — |

[Inputs](cases.jsonl) · [Key and reasons](key.jsonl) · [Correction pairs](corrections.csv) · [SHA-256](sha256.txt) · [Runner](../benchmark.py) · [Evaluator tests](../test_benchmark.py)

These are developer-authored regression cases. The PDF and LaTeX strata share arithmetic scenarios after a scale and layout change. They are paired views, not independent papers. The key is public. Keep it out of prediction generation. No human subjects, private files or model calls enter the benchmark. A spelling or order difference describes the byline strings only. No identity or intent is inferred.

这套开放回归集由开发者编写。PDF 和 LaTeX 复用相同算术情景，变换尺度与列顺序，不能计成 30 篇独立论文。答案公开，生成预测时须隔离。使用虚构署名，版本差异只描述书目字符串。未对人员作判断。

### Reference run · 基线

The bundled pipeline finds 36/36 injected differences, flags 0/36 compatible cases, abstains on 18/90 and forces 0/18 unresolved cases. All 36 decisions with annotated coordinates use the expected cell or path. The 18 wrong-location traps compare two searches with the same inputs. Looking for the expected result anywhere in the output column or the same key across runs accepts 18/18. The bound check accepts 0/18. The correction lookup returns the requested directed link on 10/10, with no reversed pair. These controls were deliberately designed to isolate specific failures. They do not estimate accuracy or prevalence on an external population.

内置流程检出 36/36 个注入差异，对 36 个正常例误报 0 个，90 例中弃答 18 例，18 个未知例均未强判。36 个有坐标的可判例均定位正确。在 18 个错位对照中，只要结果列或其他实验的同字段存在预期值就接受，会误放 18 个。限定位置后误放 0 个。另有 10 对更正链接全部正向命中且未反向误连。样本经过专门构造，不可据此宣称真实论文准确率或发生率。

## Independent predictions · 独立预测

Supply exactly one JSON object per line, 100 unique IDs, maximum 4 MiB. Use `decision` equal to `difference`, `compatible` or `unverified`. For notices use `linked` or `unverified`. For any decided PDF or TeX case provide `coordinate` as row and three column names in calculation order. Configuration decisions use row, column and JSON pointer. A linked notice requires original DOI then correction DOI. File and task are bound by case ID. Additional trace fields are ignored by the scorer. It verifies declared coordinates, not the provenance of someone else's predictions.

每行一个 JSON 对象，共 100 个唯一 ID，最大 4 MiB。三态分别为差异、相容、弃答。通告只允许已连接或弃答。表格给出行名、两个输入列和结果列，配置给出行、列和路径，更正给出原文和通知 DOI。文件和任务由案例 ID 绑定。评分器比对声明的坐标，无法认证第三方预测如何生成。

```json
{"id":"1a3e6246be","decision":"difference","coordinate":["Falcon","Left","Right","Result"]}
```

Each case has one vote. Read `decision_and_location` and `failures` first. For the 90 synthetic cases a label must match and any annotated coordinates must match exactly. Grounded precision counts such true positives divided by all positive calls including forced calls on unresolved cases. Grounded recall uses all known positives. Label-only precision and recall describe the 72 decidable labels. Other denominators are printed next to their numerators. Zero denominators produce null. Unknown calls, abstentions, wrong locations, traps and correction links are separate. The scorer reports errors without dropping difficult cases. Invalid or incomplete input exits 2.

每例只计一次。先读判定与坐标共同正确的比例和失败编号。带证据精确率的分母包含对未知案例的强判，带证据召回率按全部正例计算。纯标签精确率、召回率只看 72 个可判定标签。各指标均附分子与分母，分母为零时显示空值。另列未知强判、弃答、错位、诱饵和更正关系。预测缺漏或格式错误返回退出码 2。

## Source selection and prior work · 来源与查重

On 2026-12-27 we checked the [Crossref Retraction Watch CSV](https://gitlab.com/crossref/retraction-watch-data) with SHA-256 `5c84931f842b092594bd87b3125cc96f8df8bb2be53ce82d02340b53cc62bdd5`. We selected records marked Correction with both DOIs and a subject containing “computer” or “artificial intell”, in source order. The first ten with matching publisher and Retraction Watch correction relations were retained. Both DOI records resolved. Inspect each notice at `https://api.crossref.org/works/{notice DOI}` under `message.update-to`. The [Crossref metadata guide](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) describes coverage. The offline test checks link direction in this projection. An index entry cannot establish the paper's current status or the reason for a correction.

按原始 CSV 顺序，筛选含计算机或人工智能主题、原文与通知 DOI 齐全的更正。取前十条出版社与 Retraction Watch 的更正关系相符且两条 DOI 记录均可访问的条目。同一对关系只计一次。离线测的是投影表中的方向，不能由此推断更正原因或论文现状。

[Barua](https://cspaper.org/openprint/20261130.0001v1) studies deterministic claim checks and wrong cells. [SciCoQA](https://aclanthology.org/2026.acl-long.1795/) evaluates paper-code discrepancies. [TAB-AUDIT](https://arxiv.org/abs/2603.19712) studies fabricated tables. [Citation misrepresentation](https://arxiv.org/abs/2611.38957) covers claim support beyond metadata. Here the comparison isolates wrong locations and abstention across local parsers. No head-to-head superiority claim is made.

已有工作分别覆盖声明核对、纸码差异、表格生成和引用支持。本组对照聚焦本地不同解析器的定位与弃答，未做产品间排名。
