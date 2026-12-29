# Can two tables agree on the number of entities? · 两张表的计数能对上吗？

A paper gives the number of gold entities in one table and the precision,
recall and F1 of each system in another. Can the same integer counts produce
all three numbers after rounding?

一张表给出测试集的实体总数，另一张表给出各系统的精确率、召回率和 F1。
在同一套计数口径下，每行能否找到整数命中数和预测数，让三项分数同时成立？

```sh
python linked_counts.py
```

Python 3.10+, offline. The default uses the [numeric transcription](evidence/conll03.json).
For the first English row, 5,001 matches in 5,620 predictions against
5,648 gold entities give the printed 88.99, 88.54 and 88.76 percent. Now
edit F1 alone to **88.77**. The continuous harmonic interval still overlaps,
but no integer pair works for that gold count. Try both rows.

只需 Python 3.10+。英文首行在 5,648 个标注实体中命中 5,001 个、预测 5,620 个，
可得到原表的三项分数。第二条命令把 F1 人工提高 0.01 个百分点。此时连续区间仍相交，
但没有整数计数能同时给出三项分数。

```sh
python linked_counts.py --pooled 5648 88.99 88.54 88.76
python linked_counts.py --pooled 5648 88.99 88.54 88.77
```

[What if the total could change?](SHARED.md) Check all tied minimum omissions with `python shared_counts.py`.

[标注总数可能有偏差时，哪些行需要复核？](SHARED.md) 运行 `python shared_counts.py` 查看并列解释。

## Evidence · 证据

Source checked 2026-12-27. Tjong Kim Sang & De Meulder (2003),
[Introduction to the CoNLL-2003 Shared Task](https://aclanthology.org/W03-0419/).
[PDF page 2](https://aclanthology.org/W03-0419.pdf#page=2) has token counts
(Table 1) and LOC, MISC, ORG and PER counts (Table 2). [Page 6](https://aclanthology.org/W03-0419.pdf#page=6)
gives all 17 rows per language including the baseline (Table 5). Use
the F1 point estimate before the ± sign. Keep each language in printed
order. The same row number need not refer to the same system.

Withhold the Table 2 total. Use the test token count as an upper bound on
gold entities under the nonempty, nonoverlapping span assumption. Intersect
the admissible totals after each row. Only then compare to Table 2.

| Test | Token cap | Candidates after row 1 | After 17 rows | Smallest | Table 2 sum |
|---|---:|---:|---:|---:|---:|
| English | 46,435 | 37,906 | 23,846 | 5,648 | 5,648 |
| German | 51,943 | 43,938 | 28,696 | 3,673 | 3,673 |

Both minima match. Many other totals work, including every multiple of
the stated total up to the cap. Scaling all three counts preserves the ratios.
We bound gold counts only. We do not check whether predicted spans could be
placed in the actual sentences. This test cannot recover the original data.

暂时遮住表 2，先看表 1 的词数上限，再从表 5 首行开始逐行求交。
英文、德文的最小可行总数恰好等于表 2 四项之和。两者都还有数万个解。
同比例放大命中数、预测数和标注数也会保留分数。这里只约束标注总数的上限，
不验证预测片段能否在原句中排布。无法凭此唯一还原数据。

## Sensitivity · 末位变动

For each compatible source row, change just one printed score by ±0.01
percentage points. Keep all six variants. A separate loop enumerates the
integer count pairs for each edit. It labels four edits feasible, all in
precision (English rows 11, 14 and 16 and German row 17).

| Check | Original rows flagged / 34 | Feasible edits flagged / 4 | Infeasible edits missed / 200 |
|---|---:|---:|---:|
| Continuous harmonic interval | 0 | 0 | 151 |
| Integer check with Table 2 total | 0 | 0 | 0 |

The second method has an extra fact, the gold total. These 204 paired edits
on one paper test sensitivity to transcription changes under that assumption.
The comparison gives neither a population error rate nor a product ranking.
An empty set warrants checking units, averaging, split, annotation version
and rounding policy. It says nothing about intent.

原表 34 行都可行。204 次人工变动中仍有 4 次能成立，另外 200 次不可行。
仅查调和平均区间会漏掉其中 151 次。整数检查多用了表 2 的标注总数。
这些变动来自同一篇论文，不能当作独立论文样本或真实错误率。
遇到空集时先复核单位、平均方式、数据划分、标注版本和舍入规则。

## Recheck the original · 用原件复核

Download the [original PDF](https://aclanthology.org/W03-0419.pdf) yourself.
With Poppler's `pdftotext` on PATH, give the local path. The adapter accepts
only SHA-256 `2090e80f6285b8e29fc7c999255bedecd940379d6f5f889d71395bd185285e7b`.
It checks the layout and all numbers against the transcription before computing.
The JSON contains every candidate total, source row, witness and edit, with
a separate flag for actual PDF verification. It omits author and system names.

```sh
python linked_counts.py --pdf W03-0419.pdf
python linked_counts.py --pdf W03-0419.pdf --json > counts.json
```

常规复算只读仓内数值。安装 Poppler 后，给出本地原件路径复核页码、列位置、
两个词数、八个实体数和 102 个分数。仅支持上述文件及其版面。JSON 中的
`verified_pdf` 区分原件与数值摘录。也可在 GitHub 手动运行 BylineScope checks，
勾选 `original_pdf`，让三个系统按固定网址和摘要复核。

## Method · 方法

For G gold, t correct and n predicted, use 100t/n, 100t/G and 200t/(G+n).
Intersect each displayed percentage's closed ±0.005 interval with [0,100].
For each G, recall bounds t. Each t gives two intervals for n using precision
and F1. Intersect them with n ≥ t and return the smallest feasible t then n.
The [inverse check](count_inverse.py) instead loops over t and derives
ranges for G, n and G+n. Compare the entire set for every row before intersecting.
The console summary includes only counts. Use `--json` for the complete sets.

三个指标共用同一个命中数。固定标注总数后，先由召回率限定命中数，再由精确率
与 F1 分别限定预测数并取交。逆向程序从命中数出发，把约束投影回标注总数。
每行比对两个完整集合才继续。半末位按闭区间处理，临界点允许两种舍入方向。

For a different paper use the [installed skill](skills/bylinescope/SKILL.md)
or [MCP](AGENT-TOOLS.md) tool `byline_counts`. Keep both source locations.
Use only a single pooled count, positive percentages with two decimal places
and a gold total in 1..1,000,000. Set `pooled` to false for macro averages,
averages over runs or unclear aggregation. The tool then abstains.
A receipt verifies the arithmetic given the transcription.

对其他论文可用本地技能或 MCP 工具，分别注明分数和总数的位置。仅支持正百分数、
两位小数及 1 到 1,000,000 的标注总数。宏平均、跨轮平均或口径不明时
将 `pooled` 设为 false，工具会弃答。回执无法证明转录无误。

## Related work · 相关工作

[RECLAIM](https://github.com/fgiobergia/RECLAIM) reconstructs classification
metrics. [mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck)
already tests consistency under specified experiment designs. Our example
links a published entity-count table to a multi-system score table and
exposes the ambiguity left after intersecting all rows. The comparison is
against continuous rounding intervals. We did not benchmark those libraries.

已有工具可以推算分类指标、检查实验设定下的数值一致性。本例展示跨表比对、
多行分母求交及剩余歧义，未做同类软件排名。
