# Every pair agrees. Can all three rows be true together?
# 任意两行都相容，三行能共用一个总数吗？

Run from the current source checkout with Python 3.10+ and the standard library.
Windows with multiple versions can use `py -3.13` in place of `python`.
使用当前源码和 Python 3.10 以上版本即可离线复算，不需要模型或网络。

```sh
python shared_counts.py
```

## A three-row counterexample · 三行反例

Each synthetic row reports pooled precision, recall and F1 in percent.
Assume the same number G of gold entities in all three rows, somewhere
between 4,999 and 5,001. The last column lists every possible total.

| Row 行 | P | R | F1 | Possible G 可行总数 |
|---:|---:|---:|---:|---|
| 1 | 79.98 | 80.00 | 79.99 | 4,999 or 5,000 |
| 2 | 79.96 | 80.00 | 79.98 | 4,999 or 5,001 |
| 3 | 79.94 | 80.00 | 79.97 | 5,000 or 5,001 |

Rows 1 and 2 can use 4,999. Rows 1 and 3 can use 5,000. Rows 2 and 3
can use 5,001. No total works for all three. Each single-row omission
restores feasibility, so the numbers alone cannot identify which row
changed. The underlying control used G = 5,000, 4,000 matches in each row
and 5,001, 5,002 and 5,004 predictions. Only row 2 precision changed,
from 79.97 to 79.96. With the printed values above the first joint
solution at or above 4,999 appears at 5,779.

这个合成例子只改了第 2 行的精确率，原值为 79.97。三行中任取两行都能找到
共用总数，三行一起却不行。暂时去掉任何一行都能使其余两行相容，因此保留三种
并列解释。把搜索上限扩大到 5,779 后，三行第一次同时相容。总数集合可能有空洞，
例如第 2 行不能用 5,000，不能只比较上下界。

## Replay the sensitivity study · 一条命令复算扰动实验

```sh
python shared_study.py
python shared_study.py --json > shared-report.json
```

The [CoNLL-2003 paper](https://aclanthology.org/W03-0419/) reports
[entity counts](https://aclanthology.org/W03-0419.pdf#page=2) and
[17 systems per language including a baseline](https://aclanthology.org/W03-0419.pdf#page=6).
All 34 printed rows fit the reported test totals, 5,648 in English and
3,673 in German. The checks below use **artificial one-cell changes** of
±0.01 percentage points to P, R or F1, six per row. Four changes still
fit the stated totals. The following counts concern the other **200**.
Language tables remain separate. The uncertainty ranges are experimental
what-ifs. Table 2 gives actual numbers.

For each radius r, allow totals within r of the stated count. The first
rule lets each of 17 rows choose its own G. The second requires one G
for all 17. “Unique” means the edited row was the only row whose omission
made the rest compatible. These deterministic comparisons reuse the same
two tables. A row-level discrepancy calls for a review of assumptions
and transcription.

| Radius 总数浮动 | Feasible again, separate 逐行恢复相容 | Feasible again, shared 全表恢复相容 | Unique 单行解释唯一 | Tied 并列 |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 200 | 0 |
| 1 | 39 | 0 | 200 | 0 |
| 10 | 107 | 0 | 200 | 0 |
| 100 | 140 | 0 | 200 | 0 |
| 1,000 | 149 | 0 | 200 | 0 |

原文的 34 行全部相容。204 次人工变动中，4 次仍与原总数相容。其余 200 次在
半径 1,000 内都能唯一定位到被改动的那一行。逐行各选总数时，有 149 次恢复相容。
这里刻意放宽了论文明确给出的总数，用于测试假设变化。同一批分数反复使用，不能
把五个窗口当成独立样本。没有对论文作者作评价。

### When does the shortcut stop working? · 何时失去唯一定位？

After the five windows, we extended each search to all gold totals up to
the test word count, 46,435 and 51,943 respectively. This assumes nonempty,
nonoverlapping entities. We do not constrain predicted span placement.
The two rules now each accept 151 of the 200 edits. Requiring a common
total pushes the first compatible count farther from the published total
for all 151. A table can lose a unique explanation earlier.

| First event while widening the range 首次变化 | English | German | Both |
|---|---:|---:|---:|
| Another single-row omission ties first 先出现并列 | 63 | 56 | 119 |
| All rows become compatible first 直接恢复相容 | 11 | 21 | 32 |
| Only the edited row ever suffices 始终唯一 | 25 | 24 | 49 |

The 119 tied cases here eventually become compatible too. If full
compatibility and an alternative would start at the same radius,
compatibility wins. A zero-omission explanation is better than any singleton.

**English row 9, precision +0.01.** Keep the lower bound at 5,648.
At an upper bound of 8,553, only omitting row 9 works. At 8,554, omitting
row 1 works too. At 8,935 row 5 joins them. At 9,055 all rows work together.
Re-run with any of the four upper bounds.

```sh
python shared_study.py --example English 9 precision 1 5648 8554 | python shared_counts.py --input -
```

扩大到表 1 的词数上限后，逐行和共用总数都能重新解释 151 次改动。其中 119 次先有
并列解释，32 次直接恢复相容。例子里把英文第 9 行精确率人为加 0.01 个百分点。
上限依次取 8,553、8,554、8,935、9,055，最小移行方案依次为仅第 9 行、第 1 或 9 行、
第 1 或 5 或 9 行、无需移行。扩大范围后重新相容，只说明存在另一组整数解。

## Check another table · 检查自己的表格

Save a UTF-8 JSON request such as the one below. Use one group of systems
with the same test set and pooled counts. Set `pooled` to false to abstain
if the aggregation rule is unclear or uses a macro average. Each row
number identifies a unique source position. Locators are text only.

```json
{
  "locator": "Synthetic Table A, rows 1 and 2, pooled entity scores",
  "pooled": true,
  "gold": [4999, 5001],
  "rows": [
    {"row": 1, "precision": "79.98", "recall": "80.00", "f1": "79.99"},
    {"row": 2, "precision": "79.96", "recall": "80.00", "f1": "79.98"}
  ]
}
```

```sh
python shared_counts.py --input table.json
python shared_counts.py --input table.json | python shared_counts.py --replay -
```

- `gold` has inclusive endpoints between 1 and 1,000,000 and at most 4,096
  candidates. Use identical endpoints for a known total. Each request
  has 1–32 rows, maximum 64 KiB, with positive two-place percentages.
- `explanations` lists every minimum-size omission set, all totals for
  each, and integer witnesses for the retained rows at its first total.
  If none of the rows is feasible, no retained row has a witness.
- `conflict` describes one irreducible conflicting subset. Its deletion
  checks apply only to that subset. A conflict can contain several rows
  even when omitting just one from the full table suffices.
- `--replay` checks the entire result by recomputation and verifies the
  SHA-256 in the receipt. It verifies the calculation given the input.
  It cannot authenticate the source or the transcription.

每个请求只处理一个共享测试集。标注数已知时将上下限设为同一个值。若未确认
是合并计数，或采用宏平均、跨次平均，请把 `pooled` 设为 false。输入文件用
UTF-8 编码，范围和大小限制见 [SPEC.md](SPEC.md)。`explanations` 是整张表
最少暂时移开的行集合。`conflict` 是一个不可再删行的冲突子集，附逐行移除后
其余子集的可行总数。二者回答不同问题。回执只能核对给定输入的运算。

## Method and independent checks · 算法及独立复核

Use the [closed rounding intervals and pooled count equations](COUNTS.md#method--方法).
For fixed G, each row has its own integer matches and predictions. Let F(G)
be the rows with no feasible pair. Every omission at this G must contain
F(G), and removing exactly F(G) is sufficient. Scan G once, keep the
smallest size and group all ties. This avoids enumerating subsets of rows.
Separately, shrink an infeasible set in descending row order, discarding
a row only if the remaining set is still infeasible. Any necessary row
stays necessary as other rows are removed. The result is inclusion-minimal.

With one synthetic edit, omitting that row always suffices at the original
total. A different singleton can tie only where the edited row works and
exactly one of the unchanged rows fails. Hence only totals that originally
failed on one or two rows can produce the first tie. The fixed study
cross-checks each row's entire feasible set with [inverse count
enumeration](count_inverse.py). The unit tests also compare all 512
three-row support patterns on a three-total domain to direct subset search.

给定 G 后，各行的整数命中数与预测数互相独立，无解的行必须移开，其他行可以全部
保留。枚举 G，按无解行集合分组，保留行数最少的全部移行方案。另从整表逆序尝试
删行，只要删后仍冲突就丢弃该行，最终得到一个按包含关系极小的冲突子集。
固定实验逐行逐改动比对两种完整可行集合，并对三行三总数的全部 512 种支持模式
穷举核验。半径 1 的结果已先行查看，扩大范围和首次并列分析均为事后探索。

Use `python shared_study.py --pdf W03-0419.pdf` with Poppler to verify
the pinned local PDF separately. The default uses only the
[numeric projection](evidence/conll03.json). The JSON report binds
`cases`, `nearest` and `ties` with a digest. The full evidence replay
checks this digest, the window counts and a three-way tie against
[the expected result](evidence/claim.json).

Related work checked 2026-12-29. [RECLAIM](https://github.com/fgiobergia/RECLAIM)
recovers metrics under constraints. [mlscorecheck](https://arxiv.org/abs/2311.07541)
tests score consistency. [Marques-Silva et al.](https://ijcai.org/proceedings/2013/98)
study minimal correction subsets in general. This exercise tests changes in
the shared entity count and the boundary between unique and tied explanations
on two specific language tables. These tools were not run against one another.
