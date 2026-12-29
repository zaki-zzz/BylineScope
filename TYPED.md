# When eleven tables agree row by row but none adds up
# 逐行看有 11 张表相容，加起来为什么一张都不行？

[中文说明](#中文说明) · [Input cells and locators](evidence/typed02.json) · [Method](typed_counts.py) · [Tests](test_typed_counts.py)

Run from the current source checkout with Python 3.10+ and the standard library.
The first command replays the example. The second exports every candidate
that passes the least restrictive cross-paper screen and the full bounded
integer solutions for each panel.

~~~sh
python typed_counts.py
python typed_counts.py --json > typed-results.json
~~~

## A deliberately wrong guess

Suppose a Dutch test file contains 771 locations, 5,935 miscellaneous
entities, 877 organizations and 2,208 people. This is a **hypothetical**
count vector. It does not come from a corpus. It fits each printed row
separately in 11 of 12 participant panels. Yet in every one of those
panels the counts behind the class rows cannot produce the overall scores.

Take the [first panel in the Dutch ranking](https://aclanthology.org/W02-2004.pdf#page=4),
Table 3. Given the guess, the printed percentages permit exactly one
integer pair per row. Check the additions down the last two columns.

| Class 类别 | Assumed gold 假设标注数 | Hits 命中数 | Predictions 预测数 |
|---|---:|---:|---:|
| LOC | 771 | 622 | 792 |
| MISC | 5,935 | 4,185 | 5,165 |
| ORG | 877 | 638 | 911 |
| PER | 2,208 | 1,816 | 2,250 |
| **Sum of classes 分项之和** | **9,791** | **7,261** | **9,118** |
| **Required by overall 汇总行要求** | **9,791** | **7,470** | **9,598** |

This rules out the guess under pooled scoring. A different vector,
[771, 1187, 877, 1104], fits this same panel including both sums.
The exercise tests proposed counts. It makes no finding about the authors.

## The paired comparison

We matched overall precision, recall and F1 to [the organizer's Table 1](https://aclanthology.org/W02-2024.pdf#page=4).
The 12 participants each contribute one Spanish and one Dutch test panel.
Each panel has four entity rows and one overall row. The baseline has no
participant panel. Five additional test panels from the same papers stay
separate. The projection includes 435 values from 29 panels, plus the
organizer's 26 triples for matching. The same papers and shared test splits
make these dependent observations.

Both checks use exactly the same cells, ranges and rounding rules.
The unit counted below is one ordered vector of four positive gold counts
for one language. A panel supports a vector once, however many witnesses it has.

- **Separate** checks each class at its proposed count and the overall row at their sum.
- **Additive** also requires a simultaneous choice of matches and predictions
  whose sums satisfy the overall row. Every feasible choice is eligible.

| Total cap 上限 | Minimum supporting panels 最少相容表数 | Spanish separate | Spanish additive | Dutch separate | Dutch additive |
|---:|---:|---:|---:|---:|---:|
| 5,000 | 9 | 1 | 1 | 1 | 1 |
| 5,000 | 10 | 1 | 1 | 1 | 1 |
| 5,000 | 11 or 12 | 0 | 0 | 0 | 0 |
| 10,000 | 9 | 177 | 2 | 49 | 2 |
| 10,000 | 10 | 55 | 2 | 11 | 2 |
| 10,000 | 11 | 0 | 0 | 1 | 0 |
| 10,000 | 12 | 0 | 0 | 0 | 0 |

At 10 of 12 and a cap of 10,000 the count falls from **66 to 4**.
At 5,000 it stays at two. We chose the bounds and thresholds after
exploring the data. The difference measures how much the extra constraint
narrows this search. It is not a detection rate.

The surviving vectors at the larger cap are the two listed below and
their doubles. Multiplying all three counts by two preserves every ratio.
Requiring all 12 panels to agree yields no solution within either cap.

| Split | LOC | MISC | ORG | PER | Sum | Also compatible |
|---|---:|---:|---:|---:|---:|---:|
| Spanish | 1,084 | 340 | 1,400 | 735 | 3,559 | 7,118 |
| Dutch | 771 | 1,187 | 877 | 1,104 | 3,939 | 7,878 |

## Why a corpus count still matters

The [corpus README](https://github.com/teropa/nlp/blob/master/resources/corpora/conll2002/README#L30-L33)
documents replacement of the Dutch files on 22 August 2002 and refers to
an OldFiles directory. The [NLTK copy](https://github.com/nltk/nltk_data/blob/gh-pages/packages/corpora/conll2002.zip)
we checked contains no such directory. Its Dutch test file has 3,941 spans
under an IOB2 scan. It provides no direct verification of the original
participant input. The difference of two in the totals hides changes in
several classes. A different version is one possible explanation.
No original submission or historical scorer is assumed available.

## The single-panel check

A second calculation treats each panel independently with total gold at
most 5,000. Count each distinct overall gold value once per panel. The
baseline here uses only the three overall scores. The second column of
results uses all five rows. This comparison adds information.

| Split | Overall alone | All five rows | No solution | One total | Several totals |
|---|---:|---:|---:|---:|---:|
| Spanish | 6,138 | 26 | 1 | 4 | 7 |
| Dutch | 5,294 | 23 | 1 | 7 | 4 |

Across all 29 panels including the five variants, the search keeps
60 full integer solutions and finds no solution for three panels.
A failure may reflect the cap, the aggregation or rounding rule, a different
data split or a transcription issue. The complete export identifies the
source and records an empty list in each such case.

## How to verify

For gold G, hits t and predictions n, check 100t/n, 100t/G and 200t/(G+n).
Require positive integers and t ≤ min(G,n). Treat each printed percentage
as a closed interval of radius 0.005 percentage points. This allows either
direction at a rounding tie. The model assumes disjoint classes and pooled
entity scoring. It does not test span placement, macro averaging or a
particular scorer implementation.

1. At each G, bound t by recall. Intersect the precision and F1 bounds on
   n. Keep every integer in the intersection. For one panel, join the sums
   of two class pairs to the overall triples. Retain all decompositions,
   including collisions at the same sum.
2. Across panels, record the supporting rows for each count in a bit mask.
   Intersect the masks while extending a vector. A partial vector supported
   by fewer than nine panels can never reach nine. Filter by the overall
   mask at the sum, then check possible additions separately for each panel.
3. In the export, `details.panels` uses the 5,000 cap. Each solution stores
   (gold, hits, predictions) for LOC, MISC, ORG, PER and overall in that order.
   `details.vectors` uses 10,000 and includes all 226 vectors reaching nine
   separate checks. Row numbers are local to each language in Table 1.

The input links [CoNLL-2002 papers](https://aclanthology.org/events/conll-2002/)
by ACL identifier, PDF page and table. The transcription was AI-assisted
and checked against page images. The optional command below checks SHA-256
of all 13 local PDFs named by ACL ID, for example `W02-2024.pdf`. It only
checks document identity. Reading the table cells is a separate task.

~~~sh
python typed_counts.py --pdf-dir path/to/local/pdfs
~~~

Related methods checked 2026-12-29 include [RECLAIM](https://github.com/fgiobergia/RECLAIM)
and [mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck).
They study reverse calculation and consistency of classification metrics.
This replay compares two constraints on shared typed span counts in the
same 24 panels. It makes no speed or accuracy comparison with those tools.

## 中文说明

在仓库根目录运行 `python typed_counts.py` 即可离线复算。第一张表的 9,791 是人为
提出的候选总数。单看每行，四类分数和总分都能找到整数解释。但四类合计只命中
7,261 个，汇总行要求 7,470 个，预测数也相差 480。这个候选因此被排除。
同一张表在另一组计数下可以相容。检验对象是计数假设。

我们把 12 篇参赛论文的测试成绩与主办方总表逐项匹配，每种语言取 12 张表，
其他 5 张方法对照另算。每个候选依次给出地点、其他、组织、人名四类的标注数。
两种方法都使用相同的 15 个数字。第一种允许每行独立找整数解释。第二种还要求
四类的命中数、预测数分别相加后，恰好能得到汇总行的成绩。

在上限 10,000 且至少 10 张表相容时，西语候选从 55 组缩到 2 组，荷语从 11 组
缩到 2 组。把上限降到 5,000，两种方法都只留下每种语言各一组。若要求 12 张表
全部相容，两种上限下都无解。上限与门槛在探索中选定，全部敏感性结果见上表。
每种语言都能找到翻倍解，因此不能据此唯一还原原始数据。

荷语现有语料的 3,941 个实体与较小候选 3,939 相差两个。语料说明记录了荷语文件
在 2002 年 8 月 22 日被替换。我们核对的 NLTK 包缺少旧版目录，仍不能据此确定
比赛实际使用的标注。不同汇总方式、舍入规则、版本和转录都可能影响结果。

`--json` 导出逐表的全部整数解和跨表候选的相容行号。两部分上限不同。
可选的 `--pdf-dir` 仅验证 13 份本地原件的摘要。摘录使用了 AI 辅助和页面目检。
论文原件和语料正文都不随仓库分发。
