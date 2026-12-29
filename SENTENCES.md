# Five sentences can reverse a pair. Five pairs take 35.

[Try the interactive study](https://zaki-zzz.github.io/BylineScope/#en) ·
[中文](#中文) · [Old counts](TYPED.md) · [Full revision](REVISIONS.md)

In the Dutch CoNLL-2002 test split the two archived versions disagree
on 39 sentences. Consider keeping each system's predictions fixed and
switching the labels of whole sentences to the other version. How few
switches could reverse a pair in [Table 1](https://aclanthology.org/W02-2024.pdf#page=4)?

**Five** for rows 4 and 5. Four sentences each remove one typed entity
and add one. A fifth removes two and adds one. The gold count therefore
falls from 3,939 to 3,938. Row 4 can lose six hits while row 5 gains five.
Their F1 scores can change from 5708/7865 > 5642/7802 to
5696/7864 < 5652/7801. The enumeration below rules out all cheaper switches.

The submitted predictions are unavailable. We quantify possibilities
consistent with the rounded scores under the [original assumptions](REVISIONS.md).
The same predictions apply before and after each switch within a witness.
They can differ between witnesses. The study does not recover historical
rank changes or estimate the probability of a flip.

## Replay

Run from a checkout with Python 3.10 or newer. The first command is the
short numerical replay. The second checks the pinned evidence across the
project. Both run offline. The optional third reads a separately obtained
[archive](TYPED.md#checking-the-archived-labels) in memory. It verifies the
grouped counts and the constructions in the full revision study.

~~~sh
python sentence_budget.py
python reproduce.py
python sentence_budget.py --archive path/to/ner.tgz
~~~

Open [docs/index.html](docs/index.html) locally to explore both budget
rules. With Node 20+ run `node --test sentence_checks.cjs` to compare
the browser's bottom-up ranking search with the frozen Python results.

## Thresholds

| Original rows | First possible strict reversal, in sentences |
|---|---:|
| 4 / 5 | 5 |
| 6 / 7 | 13 |
| 5 / 6 | 18 |
| 7 / 8 | 19 |
| 4 / 6 | 23 |
| 10 / 11 | 35 |
| 8 / 9 | 37 |
| 5 / 7 | 39 |

The other 37 assessed pairs keep their order for **every subset**.
Two of 12 panels have no compatible count vector, excluding another
21 pairs. Ten eligible panels each have one count vector.

A single ordering can reverse at most 0, 1, 2, 3, 4 or 5 pairs, first
reached at budgets 0, 5, 13, 23, 24 and 35. At 35 one example is
**1, 2, 6, 5, 4, 8, 7, 9, 11, 10**, using 27 removed and 33 added
spans across all rows. Three crossings occur within the 4–5–6 group.

Only rows 4 and 5 can tie, at **exactly 31 or 32** switched sentences.
Both scores can equal 46/63 with hits 2,875 and 2,852 and denominators
7,875 and 7,812. Switch all 39 and this equality disappears. An upper
limit of 39 still permits choosing 31. Strict orders exclude ties.

## How the calculation works

1. [Align](sentence_edits.py) by document and token sequence. Reject
   ambiguous changed duplicates. Compare typed spans including boundaries.
   The groups (removed, added) × sentence count are (0,1) × 10, (1,0) × 5,
   (1,1) × 22, (2,0) × 1 and (2,1) × 1.
2. Start from (0,0,0). For each group (r,a) with multiplicity m, extend
   every (k,R,A) by (i,ir,ia) for i from 0 to m. Keep one witness per
   triple. This exhausts 2^39 subsets in **2,242 distinct triples**.
   Only **534** different (R,A) values need scoring.
3. A row with t old hits and n predictions can reach every hit count
   in [t−R,t+A]. Necessity follows by counting disappearing and new matches.
   For a loss choose that many removed spans from the selected sentences.
   For a gain choose added spans instead. Fill the remaining old hits using
   globally shared spans and false positives using positions outside both
   versions. The [class slack check](revision_bounds.py) covers even the
   full differences by type, so it also suffices for each subset. These
   constructions can be chosen independently for all rows on one subset.
4. Each score is 2h/d with d = n + 3939 − R + A. Compare endpoints by
   cross multiplication. Ties require an integer multiple of the reduced
   denominator pair inside both hit intervals. Given the preceding ratio
   h/d, the next hit count at denominator e is at most floor((he−1)/d).
   Pick the largest allowed count because a smaller choice only restricts
   the suffix. Enumerate feasible strict orders and count inversions.
   The browser works from the bottom up, choosing the smallest allowed hit
   count instead. Different optimal witnesses are valid.

## What does sentence grouping add?

Across 45 pairs and 38 intermediate **upper limits**, count one unresolved
cell when the old strict order cannot be guaranteed. All controls use the
same attainable gold totals at each exact cost before taking the union over
costs up to the limit. For net change D = A−R, the aggregate control allows
R up to min(31,33−D). At zero cost R = A = 0. The stronger control also
caps R at 2k and A at k, using the observed single-sentence maxima.

| Information used | Unresolved cells out of 1,710 |
|---|---:|
| Full span totals and feasible gold sizes | 303 |
| Also cap changes per sentence | 154 |
| Require a realizable sentence grouping | 123 |

The extra 31 determinations compare the last two rows. These cells share
the same underlying tables. They are dependent logical checks, unsuitable
as a sample of independent accuracy measurements. The stronger control and
the exact-cost tie inspection were added during analysis.

## Related work checked 29 December 2026

[Alzhrani](https://www.mdpi.com/1999-4893/19/8/676) studies the fewest
cases to delete to change a comparison under additive metrics.
[Reiss et al.](https://aclanthology.org/2020.conll-1.16/) and
[CrossWeigh](https://github.com/ZihanWangKi/CrossWeigh) evaluate NER with
corrected annotations. [RECLAIM](https://github.com/fgiobergia/RECLAIM)
reconstructs counts from reported metrics. Here predictions are unknown,
the test cases stay in place, the pooled F1 denominator changes and all
rows in a ranking share the same sentence switches. This is a targeted
comparison with adjacent work.

## 中文

[在浏览器中试算](https://zaki-zzz.github.io/BylineScope/#zh)。
两份 CoNLL-2002 荷语测试集的标注有 39 句不同。只替换整句标注，
每个系统的预测在替换前后保持不变。按原表的舍入约束，12 行中有 10 行
能唯一确定计数。第 3、12 行在该假设下无解，涉及的 21 对不作判断。
原预测没有公开，因此计算的是可能达到的边界，无法据此判断历史排名是否真的变过。

**最少换 5 句**就能让第 4、5 行反转。选 4 句各移除和新增一个实体，
再加 1 句移除两个、新增一个。标注总数从 3,939 变为 3,938。
第 4 行可损失 6 个命中，第 5 行可增加 5 个。原来的
5708/7865 > 5642/7802 可变为 5696/7864 < 5652/7801。

45 对里有 37 对对任意换标组合都保持顺序。上表给出另 8 对的最少句数。
要让 1、2、3、4、5 对在同一份严格排名里同时反转，分别至少需要
5、13、23、24、35 句。第 4、5 行仅在恰好换 31 或 32 句时能精确打平，
此时 F1 均可为 46/63。换满 39 句则没有精确平局。

按文档和词序对齐后，只记录每句移除、新增的带类型实体数。按五类计数分组，
保留每种「句数、移除数、新增数」的一个方案，得到 2,242 组三元组，
只需给 534 种移除与新增组合计分。原命中 t 可取从 t−R 到 t+A 的每个整数。
选中的差异实体负责增加或减少命中，未变化的实体和两版都空白的位置补足其余计数。
四类计数余量沿用全量研究的验证。固定同一组句子，每行可独立构造假设预测。
Python 从首位向下取最大合法命中数，浏览器从末位向上取最小合法值，均用整数比较。

45 对与 38 个中间句数上限共 1,710 格。三组对照使用相同的可达标注总数。
只用全量差异上界时有 303 格无法保证原顺序，加入每句最多移除 2 个、
新增 1 个的约束后剩 154 格，要求确实能由整句组合实现后剩 123 格。
这些格子共享输入，只反映条件推理的范围。每句上界对照与精确平局分析属于追加分析。

用 Python 3.10 及以上运行 `python sentence_budget.py`，或用
`python reproduce.py` 核对完整证据。原始归档可在本机另行指定。
上方相邻研究已经讨论删例翻转、修正标注后复评和计数反推。本例研究原预测缺失、
保留所有样本、换标改变汇总分母时，同一组整句变更可达到哪些联合排名。
