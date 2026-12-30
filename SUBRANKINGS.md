# Every six-file ranking passes. The full ranking is impossible.

[中文](#中文) · [Full ranking certificates](ORDERS.md) · [What counts as a label edit](FIXED.md)

Start with twelve public CoNLL-2003 English named entity prediction files. Only the
reference labels can change. For each of 186 disputed sentences choose the original
or revised version. Keep the original total of 5,648 reference entities. Score exact
matches of span and type by micro F1. Break ties in the starting order.

Consider a hypothetical ranking of the files, best first.

~~~text
08 02 09 06 12 11 01 07 04 03 05 10
~~~

Choose **any six** files and keep their relative order. A revision of at most 49
sentences realizes that order. Now require all twelve to agree on one revision.
Even allowing all 186 sentences to change cannot realize this ranking.

Run from a source checkout with Python 3.10+ and the standard library. The first
command checks the underlying certificates, then shows the four witnesses and
the contradiction. The others print the full study and per-order lower bounds.

~~~sh
python -B subrankings.py --example
python -B subrankings.py
python -B subrankings.py --json
python -B -m unittest test_subrankings
~~~

## Four revisions cover all 924 six-file subsets

Only seven files participate in comparisons that can change. File 08 always
comes first. The last four files keep their places. Here are the seven in the
middle, for the target and for four **different** attainable revisions.

| Order in the middle | Edits | Omit any one of these files to match the target | Row |
|---|---:|---|---:|
| 02 09 06 12 11 01 07 | impossible | | 5 |
| 09 02 06 12 11 01 07 | 49 | 02 or 09 | 89 |
| 02 09 12 06 11 01 07 | 25 | 06 or 12 | 17 |
| 02 09 06 12 01 11 07 | 36 | 11 or 01 | 2 |
| 02 09 06 12 07 11 01 | 26 | 07 | 4 |

Row numbers start at one within the original, twelve-file, fixed-size case in
[orders03.json](evidence/orders03.json). In the last row **07 moves past two
files**. Deleting it restores the entire remaining order.

Every six-file subset omits at least one of the seven. Pick a witness from
the row for that omission. Four witnesses are also necessary. Among the seven
subsets obtained by dropping one of the seven middle files, a wrong pair can
disappear only if one of its two endpoints is omitted. Every attainable order
has a wrong pair, so each witness covers at most two of these seven subsets.
Three witnesses could cover at most six.

## Why the full ranking fails by one unit

For each possible edit let ΔH be the vector of changes in typed hits and ΔG
the change in reference size. Write D(a,b) for the sum of ΔH[a] − ΔH[b] over
the edits we take. The adjacent comparisons below impose necessary bounds.
The [threshold derivation](ORDERS.md#what-the-verifier-checks) uses exact score
ratios. The two other adjacent comparisons in the middle already hold by the
fixed comparisons.

| Quantity | Minimum | Weight |
|---|---:|---:|
| −sum ΔG | 0 | 12 |
| D(02,09) | −3 | 2 |
| D(06,12) | −1 | 18 |
| D(11,01) | 28 | 19 |
| D(01,07) | −1 | 12 |

The weighted sum must be at least **496**. Compute that linear combination for
each single edit in [outputs03.json](evidence/outputs03.json) and add every
positive contribution, including its multiplicity. Even without enforcing any
other restrictions this gives at most **495**. The zero minimum in the first
row uses the fixed reference size. Dropping that constraint makes the same
order attainable in 37 edits.

## What smaller rankings retain

For a candidate order q, let C(q) be its minimum number of shared sentence
edits, or infinity if impossible. For a set S of files take the lowest C among
all full orders whose restriction to S matches q. Let L(k,q) be the largest of
these minima over sets of k files. At budget b every such test passes exactly
when L(k,q) ≤ b. The full ranking requires C(q) ≤ b.

Adding files cannot lower the bound. Once a subset includes both endpoints
of every variable comparison, its order determines the entire candidate.
The code represents pair directions by bits and looks up the cheapest match
for each induced mask. This uses the complete cost table to measure information
loss. It gives no shortcut for computing the table.

Each cell below gives the number of **attainable orders priced too low /
impossible orders still admitted**. Count a candidate once per column. The
eight settings overlap. There are 14 candidates with ten files and 246 with
twelve. Keeping the reference size means keeping the starting total for that row.

| Start | Files | Fixed size | k=2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Original | 10 | No | 6/0 | 5/0 | 1/0 | 0/0 | 0/0 | 0/0 |
| Original | 10 | Yes | 5/0 | 4/0 | 1/0 | 0/0 | 0/0 | 0/0 |
| Original | 12 | No | 187/18 | 150/18 | 95/2 | 43/2 | 10/0 | 0/0 |
| Original | 12 | Yes | 189/27 | 160/27 | 95/11 | 57/2 | 11/1 | 0/0 |
| Revised | 10 | No | 6/0 | 4/0 | 2/0 | 0/0 | 0/0 | 0/0 |
| Revised | 10 | Yes | 5/0 | 3/0 | 2/0 | 0/0 | 0/0 | 0/0 |
| Revised | 12 | No | 196/18 | 163/18 | 107/2 | 61/2 | 15/0 | 0/0 |
| Revised | 12 | Yes | 199/18 | 166/18 | 103/2 | 62/2 | 16/0 | 0/0 |

For the displayed target, the original fixed-size bounds at k=2 through 7 are
19, 25, 36, 49, 49, infinity. Starting instead from the revised labels and
keeping their total, the bounds are 10, 10, 21, 25, 25, 39. The six-file
checks underestimate the cost by **14 sentences** in that setting.

## Even flat predictions can require every file

For any m ≥ 2 use 2m prediction files in m consecutive pairs. The target
puts left before right within each pair. Set r=m−1. Use r variable one-token
sentences with reference type A or B and r(2r+1) fixed one-token sentences
of type A. Every sentence is a separate entity. Every file predicts exactly
one entity at the same position per sentence. Fill unused positions with
type C, which never matches. Micro F1 is then the hit count divided by the
common sentence count.

For i=1,…,r, both files in pair i get the first (m−i)(2r+1) fixed sentences
right. On variable sentence i the left predicts B and the right A. In the last
pair the left predicts A on all variable sentences and gets the first r−1 fixed
sentences right. The right predicts B on all variable sentences.

If s variable sentences have type B, the last left-minus-right hit margin is
2r−1−2s. Earlier margins are +1 for B and −1 for A. No tie is possible and
the gaps between pairs keep their order fixed. To win all early pairs needs
s=r. The last pair then loses. Omit one file of early pair i and choose A
only at i. Omit either file of the last pair and choose all B. These m choices
are distinct and forced by the remaining pairs. Every proper subset is
therefore feasible, even though the full order is impossible. The [test](test_subrankings.py)
enumerates every labeling for m=2 through 9.

## Scope

[Gottlob](https://www.cs.ox.ac.uk/files/4439/GottlobMinimalCP11.pdf) studies
when projections suffice to represent a relation. Here file subsets select
groups of pair coordinates and we track the minimum edit cost. The application
uses [SpanNER outputs](https://aclanthology.org/2021.acl-long.558/) and
[CrossWeigh revisions](https://aclanthology.org/D19-1519/). The last two
outputs include overlapping predictions. The example was selected after
seeing the results. A count of possible orders gives no probability of a
revision and no assessment of annotation quality. Analysis, implementation
and checking were AI-assisted.

## 中文

把 12 份英文实体识别预测固定下来。186 个新旧标注不同的句子，每句任选一版，
参考实体总数保持 5,648。按类型和边界完全匹配的微平均 F1 排名，平局保留起点顺序。
运行 `python -X utf8 subrankings.py --example --zh` 可核对上面的反例。

目标顺序是 **08 02 09 06 12 11 01 07 04 03 05 10**。任选六份文件，
924 组中的每一组都能在改动不超过 49 句时实现自己的目标顺序。允许各组使用不同改法。
如果要求全表共用同一份改法，即使允许换掉全部 186 句也做不到。

第一张表给出四份真实可行的假设改法。只有中间七份文件的相对顺序可能变化。
每组六份至少漏掉其中一份，按漏掉的文件选表中对应的行即可。最后一行中 07 越过了
两份文件，删掉 07 就能恢复其余文件的目标顺序。四份改法已经最少，因为从中间七份
每次删去一份有七种情况。任何可达排名至少错一对，只有删掉这对中的一个才能消掉
该差异，所以一种改法最多覆盖其中两种情况。

第二张表给出整表不可达的证明。D(a,b) 表示改动带来的命中数之差的变化。
将各项必要下界乘以对应权重后相加，至少需要 496。对每句按同样权重计算贡献，
把所有正贡献按出现次数加起来，最多只有 495。去掉实体总数限制，同一顺序改 37 句就能实现。

第三张表每格依次是低估改句数的可达排名数、仍未排除的不可达排名数。
从新版起算并固定新版实体数时，同一目标顺序的六文件下界只有 25 句，全表需要 39 句。
十份文件的四种设置都要一起检查五份才能准确恢复所有预算，十二份的四种设置都要七份。
这是把已经核验过的整表投影到小组，测量局部检查丢失的信息。八种设置共用数据。

上面的构造把 2m 份文件按顺序分成 m 对。前 m−1 对各自要求对应句子选 B，
最后一对获胜却要求至少一句选 A。这些要求不能同时满足。删掉前面任一对中的一份，
就在该句选 A，其余选 B。删掉末对中的一份就全选 B。各句都是互相独立的单词实体，
每份文件在相同位置预测一个类型，预测没有重叠，也没有平局。测试穷举了 m 从 2 到 9
时的全部改法。例子来自探索性分析，无法推断改标概率或标注质量。开发与审查有 AI 辅助。
