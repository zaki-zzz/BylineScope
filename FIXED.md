# Both test versions favor 02. Changing two sentences can favor 09.

[Try it in the browser](https://zaki-zzz.github.io/BylineScope/fixed.html#en) ·
[中文](#中文) · [Whole table / 整张排名](RANK-CHANGES.md) · [Inputs and file list](evidence/outputs03.json) ·
[Design](SPEC.md#fixed-output-files-under-partial-relabelling--固定公开输出与部分重标)

Take two published English named entity prediction files. Keep their
predictions fixed and score exact matches of entity type and boundaries.
With either complete set of reference labels, file 02 beats file 09.
There are 186 sentences where the references differ. Replace the original
labels for just two of them on both sides. **105 of the 17,205 choices
reverse the order.** No single sentence suffices.

Even if the number of reference entities must stay at 5,648, there are
63 reversals among 6,024 eligible choices. Here is one you can check by hand.

| Reference | File 02 · 5,669 predictions | File 09 · 5,703 predictions | Higher F1 |
|---|---:|---:|---|
| Original | 10,464 / 11,317 | 10,490 / 11,351 | 02 |
| Change two sentences, keep the entity count | 10,460 / 11,317 | 10,494 / 11,351 | 09 |
| Change all 186 | 10,630 / 11,371 | 10,656 / 11,405 | 02 |

Micro F1 is twice the hits divided by the total number of predicted and
reference entities. Four sentences each cost 02 one hit, give 09 one hit
and leave the gold count unchanged. Choose any two of those four to get
the middle row. The middle row is hypothetical. Individual files are
identified by their position in the [source list](evidence/outputs03.json).

## All comparisons

| Prediction files | Pairs | Reverse on full update | Can reverse on a shared subset | Could reverse if each chose its own subset | Can tie on a shared subset |
|---|---:|---:|---:|---:|---:|
| 01–10, flat predictions | 45 | 0 | 5 | 25 | 0 |
| 01–12, including overlapping spans | 66 | 2 | 13 | 41 | 3 |

Allowing different updates per system leaves 20 extra pairs in doubt in
the first row. A fair comparison uses the same reference for both files.
Looking only at the two endpoints misses all five reversals possible
among the first ten files. The following list includes every pair that can
reverse. Different rows can require different subsets.

| Pair | Fewest sentences for reversal | Fewest for tie | Reversed at full update |
|---|---:|---:|---|
| 01 / 06 | 2 | — | No |
| 01 / 07 | 1 | — | No |
| 02 / 06 | 16 | — | No |
| 02 / 09 | 2 | — | No |
| 06 / 07 | 4 | — | No |
| 01 / 11 | 19 | — | No |
| 01 / 12 | 3 | 34 | No |
| 02 / 12 | 12 | — | No |
| 06 / 11 | 20 | — | No |
| 06 / 12 | 1 | 33 | Yes |
| 07 / 11 | 15 | 34 | No |
| 07 / 12 | 3 | — | No |
| 09 / 12 | 9 | — | Yes |

## Reproduce

Use Python 3.10 or newer from this checkout. The first two commands
use only the standard library and the archived numerical projection.
The JSON includes exact subset counts and a smallest witness for each
possible reversal and tie. Each witness row gives the changes in reference
size, left hits and right hits, followed by the multiplicity. Use integer
arithmetic when reading the counts. JavaScript Number loses precision.
The last command additionally checks the browser if Node.js is installed.

~~~sh
python fixed_outputs.py
python fixed_outputs.py --json
python -B -m unittest test_fixed_outputs
~~~

For the optional input check, place these 14 text files in one directory
under their original basenames. Use raw bytes with the original line
endings. File paths, commit IDs and SHA-256 digests are in the
[manifest](evidence/outputs03.json).

1. All 12 text files in the [SpanNER combination folder](https://github.com/neulab/SpanNER/tree/dc9af161f54a9f866fddbba3f24bd54b3808b99a/combination/results/conll03), sorted by filename. No model or pickle files.
2. [Original English test labels](https://github.com/neulab/SpanNER/blob/dc9af161f54a9f866fddbba3f24bd54b3808b99a/data/conll03_bio/test.txt) from the same repository.
3. [CoNLL++ test labels](https://github.com/ZihanWangKi/CrossWeigh/blob/77d0c2dbf1a039211426f0fecb11daabba8e7bd1/data/conllpp_test.txt) from CrossWeigh.

~~~sh
python fixed_outputs.py --files path/to/text-files
~~~

The [reader](fixed_inputs.py) checks file digests, drops standalone
document markers, and matches all 3,453 sentences and 46,435 tokens in
order. File numbers identify outputs, not independent training runs.
Token BIO records start a span on a discontinuous I tag. This happens
20 times in the predictions across files 01–10 and never in 02 or 09.
Files 11 and 12 use explicit half-open intervals. They contain overlapping
predicted spans on 33 and 38 sentences respectively. Their embedded
reference spans differ from the common original on 26 sentences each.
We retain these files for a separate inclusive analysis using one common
reference. Counts need not match scores in filenames.

## Counting shared subsets

Write p and q for the fixed prediction counts and G, A, B for the
reference count and the two hit counts after the selected changes.
All denominators are positive. The sign of the F1 difference is the sign of

~~~text
A(q + G) − B(p + G) = d(q + G) + (q − p)B,   d = A − B.
~~~

Group the 186 edits by their changes in G and all 12 hit counts. There are
94 different effect vectors. For each pair, first count ways to reach
each hit difference d. Once d is fixed the comparison is linear in the
remaining changes. Adding all negative contributions gives a lower bound,
and adding all positive ones gives an upper bound. These bounds can include
subsets with a different d. When both bounds have the same strict sign,
every subset at this d has that sign. Otherwise refine by tracking both d
and the linear sum, retaining only the target difference at the end.
Across all pairs, four of 4,005 reachable differences need that second pass.

For m identical edits and j selected, multiply the number of ways by
the binomial coefficient m choose j. When states coincide add the counts
and keep one least-cost witness. Subsequent choices only depend on the
state, so discarding longer witnesses cannot increase the final minimum.
The counts across the three outcomes sum to 2^186 per pair. The
[tests](test_fixed_outputs.py) use literal subsets for small inputs,
including ties and repeated effects. The browser enumerates one and two
edits directly and replays minimum witnesses from the full calculation.

## Scope and prior work

[SpanNER](https://aclanthology.org/2021.acl-long.558/) studies recognition
and combination. [CrossWeigh](https://aclanthology.org/D19-1519/),
[Reiss et al.](https://aclanthology.org/2020.conll-1.16/) and
[CoNLL#](https://aclanthology.org/2024.lrec-main.330/) examine corrected
references. [Alzhrani](https://doi.org/10.3390/a19080676) studies deletion
under additive metrics. Here each sentence stays in the test set. Its
reference can switch versions, affecting both the numerator and the
denominator of micro F1. Unlike the [Dutch case](SENTENCES.md), actual
prediction sets are available. No claim of historical ranking changes,
misconduct, independent samples or probabilities follows from this study.
The file selection rule was written locally before comparative scoring.
The 02 / 09 illustration and fixed-count filter were chosen afterwards.

## 中文

[打开中文演示](https://zaki-zzz.github.io/BylineScope/fixed.html#zh) ·
[数值与来源清单](evidence/outputs03.json) · [计算代码](fixed_outputs.py)

保留同一批英语命名实体预测，改用另一版参考标注。文件 02 在两版完整标注上都赢过
09。逐一替换有变化的 186 句，没有一句能单独反转。换两句时，17,205 种组合里
有 105 种反转。若要求参考实体总数仍为 5,648，6,024 种组合里仍有 63 种反转。

手算上方第一张表时，找出四句效果相同的改动。每句让 02 少一次命中、09 多一次
命中，参考实体数不变。任选两句，02 得分为 10460/11317，09 为 10494/11351。
两个端点都来自完整标注，中间是特意挑选的假设情形。组合数不能解释为发生概率。

前 10 份预测不含重叠实体，共 45 对。比较完整新旧标注，反转为零。若双方分别选择
对自己有利或不利的标注子集，有 25 对看似可能交换名次。要求双方共享同一份标注，
只剩 5 对，最少分别需要 2、1、16、2、4 句。不能把不同系统对的例子拼成同一排名。

11 和 12 的重叠预测分别涉及 33 和 38 句，各有 26 句自带标注和公共旧版不同。保留
它们，统一按公共参考标注和精确实体集合计分。全部 66 对中，完整替换反转 2 对，
某个共同子集可反转 13 对，可打平 3 对。文件号按来源文件名排序，不能据此判断
原论文是否有误。02 和 09 都没有断开的 I 标签，该例和固定实体数筛选是事后分析。

运行 `python fixed_outputs.py --zh` 离线复算。加 `--json` 查看精确组合数及最小
反例。每行按顺序给出参考实体数、左侧命中数、右侧命中数的变化和选用次数。
若有上列 14 份文本文件，运行 `python fixed_outputs.py --files 目录 --zh` 逐个验
摘要，再按顺序核对全部句子和词元。仓库只保存匿名数值汇总和来源，不附语料原文。
