# When three pairs flip at once · 同时反转的三对

[中文](#中文) · [Paired study](FIXED.md) · [Numerical inputs](evidence/outputs03.json) · [Protocol](SPEC.md)

How many two-sentence revisions change the ordering of twelve fixed prediction files? Adding up the 66 pairwise counts gives 3,674 reversal events. **3,388 distinct revisions** produce those events. One revision can change several comparisons.

The [earlier ten-file release](https://github.com/zaki-zzz/BylineScope/releases/tag/fixed-outputs-v1) already counted one- and two-sentence changes from the original labels on flat outputs. All four corresponding histograms and pair counts match that supplement. This extension includes all twelve files, both directions and three-sentence changes.

Take the [12 English test outputs](https://github.com/neulab/SpanNER/tree/dc9af161f54a9f866fddbba3f24bd54b3808b99a/combination/results/conll03) in source order and keep each prediction fixed. Starting with the original labels, substitute the revised labels on exactly two of the 186 differing sentences. Apply that choice to every file. Compare exact micro F1 by entity type and span. The first ten files have flat predictions. Including 11 and 12 also admits overlapping predictions. [Input checks and caveats](FIXED.md) apply to both panels.

|Strictly reversed pairs per choice|0|1|2|3|Any change|Pair events|
|---|---:|---:|---:|---:|---:|---:|
|All twelve files|13,817|3,103|284|1|3,388|3,674|
|First ten files|15,680|1,486|39|0|1,525|1,564|

The first row sums to 17,205 choices across columns 0–3. Its event count is 3,103 + 2 × 284 + 3 × 1. Treating this sum as a count of distinct choices would overcount by 286. These are two different questions about exactly the same set.

## Check the only three-pair reversal

The shared reference contains 5,648 entities before and after this choice. For each row, compute twice the hits divided by the sum of predictions and reference entities. Use the integers below without rounding.

|File|Predictions|Hits before|Hits after|
|---|---:|---:|---:|
|01|5,659|5,202|5,201|
|07|5,638|5,191|5,192|
|02|5,669|5,232|5,230|
|09|5,703|5,245|5,246|
|06|5,663|5,209|5,210|
|12|5,635|5,195|5,198|

In each pair the first file led and the second overtook it. For example, 06 gained a hit, yet 12 gained three. File 08 retained first place. Restricting to unchanged reference size leaves 6,024 choices. Of those, 1,547 change some comparison across the twelve files. The earlier 02 versus 09 example contributes 63 of those choices.

## A check from the other end

Starting instead at the revised version and reverting two sentences changes the order on 3,059 choices for twelve files and 250 for ten. With three reversions, 22 choices flip four pairs at once among the twelve files. For both starting versions, neither the ten-file nor the twelve-file panel ever loses its leader under up to three changes. No exact tie occurred in this range. Nothing here models how annotators select changes. These counts describe hypothetical mixtures of two existing references.

## Reproduce

Run from the repository root with Python 3.10+ and its standard library. No downloads or weights are needed.

    python rank_changes.py
    python rank_changes.py --json
    python -B -m unittest test_rank_changes

The algorithm groups sentences by their joint change in gold count and twelve hit counts. Selecting j of m identical effects contributes exactly C(m, j) choices. It accumulates equal vectors separately by budget. For each vector, compare every pair by cross multiplication and count the choice once if any pair reverses. Counts at every budget sum to C(186, k) before filtering by gold size.

The tests expand all 17,205 choices directly with rational arithmetic. An optional independent C++17 check expands all combinations through three changes, in both directions, and compares the histograms, ties and counts for every pair in all 32 conditions. To rerun it with g++ on PATH use the command below.

    python -IB checks/rank_changes/verify.py

## 中文

[早先的十文件复算包](https://github.com/zaki-zzz/BylineScope/releases/tag/fixed-outputs-v1)已统计前十份预测从旧版换一到两句的结果，这四组分布与逐对计数都对上了。本次扩至十二份文件、两个方向和三句改动。

12 份预测保持原样。选两句，把这两句的参考标注换成新版，所有文件共用同一份改动。共有 17,205 种选法。逐对加总得到 3,674 次反转，按改法去重后有 **3,388 种**使排名变化。同一次改动可能影响多对。只看前十份无重叠预测的文件，两个数字分别为 1,564 和 1,525。

上表列出唯一一次同时翻转三对的例子。参考实体数保持 5,648。每份文件的微平均 F1 等于命中数的两倍除以预测数与参考数之和。按行两两比较，01 被 07 超过，02 被 09 超过，06 虽多命中一次，仍被多命中三次的 12 超过。

只保留实体数不变的 6,024 种选择，仍有 1,547 种影响至少一对。先前单独展示的 02 和 09 在其中反转了 63 次。若从完整新版往回换两句，12 份中有 3,059 种改法改变排序。两种起点下，改动至多三句时，文件 08 一直排第一，所有比较均无精确平局。中间版本是假设，组合数无法推断实际改标概率。

    python rank_changes.py --zh

输出包括两个方向、两种文件范围，以及是否固定参考实体数。加 --json 可查看完整分布和逐对计数。默认复算只读取仓内数值。测试另外逐项检查全部双句组合。可用上方 C++17 命令独立枚举所有零到三句的选择。
