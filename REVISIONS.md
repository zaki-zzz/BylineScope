# Eight comparisons can reverse. How many can reverse together?

[中文说明](#中文说明) · [Scores and source locations](evidence/typed02.json) ·
[Archive comparison](TYPED.md#checking-the-archived-labels) ·
[Algorithm](revision_bounds.py) · [Span construction](revision_spans.py)

**At most five.** In the Dutch CoNLL-2002 test, 31 typed spans disappeared
and 33 appeared when the labels were revised. We asked what can be proved
about the order of the reported systems if each keeps exactly the same
predictions across both versions. We use the fifteen printed score cells per
panel and the two sets of labels. We do not have the submitted predictions.

Run with Python 3.10+ from a checkout. The first two commands use numerical
summaries offline. The third additionally reads a separately obtained
[research archive](TYPED.md#checking-the-archived-labels) with the pinned
digest and constructs each hypothetical prediction set in memory. It prints
no tokens or predictions.

~~~sh
python revision_bounds.py
python revision_bounds.py --json
python revision_bounds.py --archive path/to/ner.tgz
~~~

## Which comparisons are determined?

For each class, enumerate integer hits and predicted counts at the fixed old
gold count. Require consistency with precision, recall and F1, rounded to two
decimal percentage points using closed half-unit intervals. The four classes
must add to the pooled totals. Ten of twelve panels have one solution each.
Panels 3 and 12 have none under these assumptions. This leaves 45 comparisons
and 21 abstentions. The row numbers follow the organizer's [test table](https://aclanthology.org/W02-2024/).
The baseline and other test configurations are outside the comparison.

| Evidence used to bound changes to old hits | Hit change bound | Comparisons left uncertain |
|---|---:|---:|
| 52 changed token labels, up to two affected spans per side | −102 to +104 | 23 / 45 |
| The same edits, at most three affected spans across both sides | −77 to +79 | 18 / 45 |
| Exact old-only and revised-only typed spans | −31 to +33 | 8 / 45 |

All three methods use the same old counts and revised gold total of 3,941.
The first two relaxations allow changes that the archive rules out.
Under the last bound, all eight uncertain comparisons admit either strict
order. None of the 45 admits an exact tie. These statements use unrounded
ratios. The closest guaranteed separation is between rows 6 and 8, at least
2,150 / 84,639 ≈ 0.02540 percentage points. Rows 1 and 2 retain their
positions **among the ten eligible rows**, separated by at least 0.04515 points.

For valid IOB2, each changed position belongs to at most one old and one
revised span. Each affected span either contains an edit or is extended by an
edit at its exclusive end. Charging a second affected old span to one edit
requires a B to I transition. Charging a second revised span requires I to B.
They cannot coincide. So 52 edits can affect at most 156 spans in total.
The revised-only count exceeds the old-only count by two. Solving these
inequalities gives 77 and 79. The looser first row allows 104 on each side
before applying the net difference.

## Why all 65 hit totals are possible

Fix a flat, typed prediction set per panel. The change in hits is exactly
the predicted revised-only spans minus the predicted old-only spans.
If the original hits and predicted count are t and n, revised pooled F1 is
`200 × (t + change) / (3941 + n)` percent. The following counts refer to
aligned sentences. Repeated token sequences are matched within a document
using unchanged label multisets.

| Typed spans | LOC | MISC | ORG | PER |
|---|---:|---:|---:|---:|
| Shared | 768 | 1,173 | 870 | 1,097 |
| Old only | 3 | 14 | 7 | 7 |
| Revised only | 6 | 14 | 12 | 1 |

To lose k hits, choose k old-only spans and take the remaining hits of each
type from shared spans. To gain k, take all old hits from shared spans and
assign k old false positives to revised-only spans. Use distinct one-token
predictions on positions outside both label sets to fill all remaining false
positives. Choosing only one side of the difference avoids conflicts between
overlapping edits. Shared spans coexist with either side. The code checks class
capacity in every panel. At most 1,940 fillers are needed and 63,109 positions
are available. This realizes all 65 integer changes for each of ten panels.
The archive run checked all 650 constructions for nonoverlap and both hit counts.

## A short proof of the simultaneous limit

The eight pairs are (4,5), (4,6), (5,6), (5,7), (6,7), (7,8), (8,9)
and (10,11). Write 4 > 7 when row 4 has higher exact revised F1 than row 7.

| Proposed reversals | Implication | Guaranteed order |
|---|---|---|
| (4,5) and (5,7) | 7 > 5 > 4 | 4 > 7 |
| (4,6) and (6,7) | 7 > 6 > 4 | 4 > 7 |
| (7,8) and (8,9) | 9 > 8 > 7 | 7 > 9 |

Each line rules out at least one reversal. No pair is used twice. At most
8 − 3 = 5 reversals can occur together. The following example attains five.

| Panel in decreasing revised F1 | 1 | 2 | 4 | 7 | 6 | 5 | 9 | 8 | 11 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hypothetical revised hits | 3038 | 2941 | 2887 | 2746 | 2720 | 2790 | 2613 | 2699 | 2524 | 2534 |
| Predictions | 3861 | 3779 | 3926 | 3739 | 3667 | 3863 | 3640 | 3891 | 4431 | 4467 |

For any proposed order, assign each row the highest attainable score strictly
below the preceding one. Choosing a smaller score cannot make the remaining
suffix easier. The search extends each feasible prefix once and uses discrete
fractions throughout. Pairwise overlap alone need not imply joint feasibility.
All 60 strict orders are counted once, regardless of how many realizations
each has. Counts are not probabilities.

| Simultaneous reversals | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Strict orders | 1 | 6 | 15 | 20 | 14 | 4 |

## Comparison and scope

Reviewed 29 December 2026. [Reiss et al.](https://aclanthology.org/2020.conll-1.16/)
rescored available CoNLL-2003 predictions after correcting labels.
[CleanCoNLL](https://aclanthology.org/2023.emnlp-main.533/) and
[CoNLL#](https://aclanthology.org/2024.lrec-main.330/) examine changes to
English NER evaluations. [RECLAIM](https://github.com/fgiobergia/RECLAIM)
uses integer constraints on rounded metrics. Here the original predictions
are unobserved. We combine count constraints, attainable span assignments
and discrete ordering on the Dutch archive. This exploratory result cannot
tell us whether any submitted system actually moved, identify scoring
settings or establish an error by a participant. No new model was trained.

## 中文说明

荷语测试集只净增两个实体，但旧版独有 31 个实体，新版独有 33 个。
假设同一系统在新旧两版使用同一套不重叠的预测，各系统的预测可不同。
旧版 12 张表里，有 10 张表在按类型相加、合并计分、末位半单位闭区间的
假设下各有一组整数解。第 3 和 12 行没有解，涉及它们的 21 组比较均弃答。

在可分析的 45 组比较中，仅按标签改动数计算会留下 23 组无法保证顺序。
考虑 IOB2 起止规则后剩 18 组。用两版实际实体差集计算，37 组必定保持顺序，
8 组分别允许反转，没有精确并列。最接近的固定顺序是第 6 和 8 行，
最小差距约为 0.02540 个百分点。

每张表都能构造命中数变化从 −31 到 +33 的全部 65 个整数例子。少命中时选
旧版独有实体，多命中时选新版独有实体，其余命中从共有实体中选，缺少的误报
用两版均无实体的不同位置补齐。默认命令只读数值，给出匹配摘要的本地归档
才会在内存中逐个核验这 650 个假设预测。

八组比较不能同时反转。例如若第 5 行超过第 4 行、第 7 行又超过第 5 行，
就和第 4 行必定高于第 7 行冲突。上面的三组冲突互不重复，故同时反转最多五组。
整数例子达到五组。对可取分数逐个检验，共有 60 种严格排序。原始预测未知，
不能判断实际名次是否变化，也不能把排序数解释成概率。
