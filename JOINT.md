# Three paired comparisons on one sample

[Try it offline or online](https://zaki-zzz.github.io/BylineScope/joint.html#en) · [中文](#中文) · [Single HTML file](docs/joint.html)

Three models answer the same 20 questions. A gets 6 right, B gets 10 and C gets 14. Each of the following two-sided exact McNemar results works on its own.

| Models | Printed p | Items on which one was correct and the other was wrong |
|---|---:|---:|
| A and B | 0.125 | 4 |
| A and C | 0.115 | 20 |
| B and C | 0.125 | 4 |

**These three results cannot describe one set of answers.** Whenever A and C disagree in correctness, B must disagree with one of them. The other two pairs allow at most 4 + 4 such questions. The middle row needs 20.

Select **Possible · 0.008**. Only the middle p changes. One answer pattern now fits all three comparisons. On six questions nobody is correct, on four only C is correct, on four B and C are correct and on six all three are correct. Its disagreement counts are 4, 8 and 4.

## Run and verify

Use Python 3.10+ with the standard library in a source checkout. Pass N, three percentages and three raw p values in AB, AC, BC order. Keep trailing zeros. Select **Save JSON** in the browser to try the third command.

```sh
python -IB joint_report.py 20 30 50 70 0.125 0.115 0.125
python -IB joint_report.py 20 30 50 70 0.125 0.008 0.125
python -IB joint_report.py --verify joint.json
python -B -c "from joint_control import control; print(control())"
```

[The two-model tool](PAIRED.md) asks whether one printed p is possible. The new check also asks whether the three pairs can share the same numbers correct and, if so, one eight-cell table. Counts of feasible totals refer to distinct triples of numbers correct. Several tables can have those same totals. A witness gives one possibility in ABC order from 000 through 111. When only some triples of totals work, the report includes both a witness and an excluded example.

**Scope.** N is 1–5,000. Correctness is binary on the same items. Percentages have 0–4 decimal places and p values 1–6. Round half up at the precision of each input. Use unadjusted two-sided exact conditional McNemar tests, taking p = 1 for zero disagreements. Other test variants, adjusted values, inequalities, means across folds or different sets of items need a separate analysis. Check these assumptions against the original report before interpreting a conflict. The digest supports replay of the entered numbers. Keep the source separately.

## Why the check is exact

Fix one choice of integer correct totals a, b, c. For each pair the smaller discordant count k runs from zero to the smallest of the two correct and two incorrect totals. The larger discordant count is k+d, with d the absolute difference of correct totals. The disagreement distance is 2k+d. Use the [paired recurrence](paired_report.py) with integer arithmetic. For d at most one the capped p is one. Otherwise the increase from k to k+1 has the sign of C(2k+d,k+1) − C(2k+d,k), which is positive. Rounding preserves monotonicity. All distances that match the printed p form one step-two interval per pair.

The three distances must obey the triangle inequalities and sum to at most 2N. Start at their minima. If their sum exceeds 2N, or one minimum exceeds the other two maxima combined, this choice fails. Otherwise at most one triangle inequality fails at the minima. Raise the two shorter distances until they sum to the longest. The excess is even because the sum of the distances has the parity of 2(a+b+c). The endpoints leave enough room, and the new sum is twice the longest distance, at most 2N.

For distances AB, AC, BC let x, y, z be the three pairwise counts of shared correct answers, for example x = (a+b−AB)/2. The possible all-correct count t satisfies

```text
max(0, x+y−a, x+z−b, y+z−c) ≤ t ≤ min(x, y, z, N−a−b−c+x+y+z).
```

Comparing the lower bounds to the upper bounds gives exactly the pair bounds, triangle inequalities and perimeter bound above. Choose the smallest t and recover the remaining seven cells by subtraction. All cells are nonnegative integers, so this argument also constructs a witness.

## Comparison and prior work

On 31 December 2026 the comparison used [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) for the forward-test definition and [Wainwright and Jordan, section 8.5](https://www.cs.columbia.edu/~blei/fogm/2023F/readings/WainwrightJordan2008.pdf#page=233) for the established marginal inequalities. [Statcheck](https://github.com/MicheleNuijten/statcheck) checks reported statistics. Our comparison baseline is [the previous BylineScope check](https://github.com/zaki-zzz/BylineScope/blob/604b369ff7595b67705065604defa49211ae3d37/paired_report.py) on each pair separately. The added task here is inverting three separately rounded tests together and furnishing a finite integer example or conflict.

For the synthetic totals above, each pair permits seven distinct three-place p values. [Direct enumeration](joint_control.py) splits all possible AB tables by C and evaluates the binomial sums independently. The 328 eight-cell tables produce 223 distinct reports among the 343 combinations. Separate checks accept all 343, including 120 impossible reports. The joint check accepts exactly 223 with no false accepts or false rejects in this control. The control deliberately includes only reports that pass all three separate checks. These counts say nothing about error rates in papers.

[What happens when one printed digit changes?](DIGITS.md) Replay 41 constructed comparisons from 17 classification files.

## 中文

[本地核查三组比较](https://zaki-zzz.github.io/BylineScope/joint.html#zh) · [两模型核查](PAIRED.md#中文) · [用 17 份公开测试文件复算单位数字替换实验](DIGITS.md#中文)

三个模型在同一批 20 道题上分别答对 6、10、14 题。AB、AC、BC 的双侧精确 McNemar 检验分别报告 0.125、0.115、0.125。单独核查时，每一对都成立。它们要求的分歧题数依次为 4、20、4。只要 A 与 C 一对一错，B 必然与其中一个不同。于是 AC 最多只能有 8 道分歧，和报告要求的 20 道冲突。

点“可行 · 0.008”，只改 AC 一项。此时一组可能的分配是三者都错 6 题，只有 C 答对 4 题，只有 B 和 C 答对 4 题，三者都对 6 题。正误分歧数变为 4、8、4。表中 101 表示 A 和 C 答对，B 答错。页面会同时列出共用答对数的组合数和联合可行的组合数，每组三个总数只计一次。

核查须使用相同的二元正误记录和同一批题。题量 1 至 5,000，百分比保留 0 至 4 位小数，原始 p 值保留 1 至 6 位小数，包括末尾的零。逐项按印刷精度四舍五入。采用未经多重校正的双侧精确条件检验，无分歧时约定 p 为 1。遇到冲突，先核实样本范围、分母、折间平均、单侧检验、校正方法及原始记录。归档示例只说明数字相容的可能性。

在这组合成数据上，每对都有 7 种可能的三位小数 p 值。将它们自由组合得到 343 份逐对都通过的报告。独立枚举 328 张八格表得到其中 223 份。逐对核查误放 120 份，联合核查误放和误拒均为零。该比例只适用于这个特意构造的对照。保存网页导出的 JSON 后，在源码目录用上方第三条命令可从输入重新计算全部字段，原文出处须另存。
