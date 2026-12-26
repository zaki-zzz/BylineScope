# P、R、F1 指标核对 / Precision, recall and F1

## 快速试用

解压后打开 `index.html`，进入「指标核对」，点「试用虚构示例」。六行示例均为合成数据。

- Glider 行的 P 为 0.80，R 为 0.60。两者的调和平均数恰好是 24/35。保留原显示精度并考虑就近舍入后，F1 的计算范围仍无法与报告的 0.75 相交。
- Pulse 行的 80.0%、60.0% 和 68.6% 可以由舍入解释。Dawn 行的两个区间仅在端点接触，还需查看原始值及进位规则。
- Mica 行给出了 TP、FP、FN 三项计数。Cloud 行的 TP、FP 都是零，需要确认精确率在分母为零时如何处理。

点每张卡下方的「查看输入、算式与精确区间」核对原始行及精确分数。试完请点「清空」再处理自己的材料。编辑示例会保留示例标记。切换口径、单位或修改内容都会清除旧结果。

## 输入自己的数据

先确认 P、R、F1 来自同一类别、同一批样本、同一阈值和同一组计数。默认「口径待确认」只解析行。选择「同一正类、同一批样本」或「先合并计数的微平均」才进行比较。宏平均、类别加权、逐样本平均、先计算各折或各次运行再平均时，请尽量取得各类别、各折或各次运行的原始行，分别复核。精确率指 Precision，准确率 Accuracy 不能填在这里。

```text
模型 P R F1 TP FP FN
Sail 0.80 0.80 0.80
Pulse 80.0% 60.0% 68.6%
Mica 0.75 0.60 0.67 3 1 2
```

- 每行输入 P、R、F1，前面可放一个含文字的标签。末尾可添加完整的 TP、FP、FN 三个非负整数，每个最多 18 位。可省略表头。第一行可用 `P R F1` 或 `Precision Recall F1`，按需添加标签列和三列计数。
- 空格或制表符可分列。标签含空格时，用逗号或分号分列。小数点使用英文句点，每项最多 9 位小数。请保留原表末尾的零。整行三个指标都写百分号时，程序使用百分数。全都省略时，按页面单位设置解析。裸整数 0 和 1 在小数模式下只有个位精度，舍入区间很宽。
- 每批最多 120 个非空数据行，最多 32,768 个输入字符。输入错误行会单列。遇到跨行或合并单元格、均值加减标准差、置信区间、非整数样本权重等情形，请先核实原始口径，工具没有自动拆分这些表达。
- 标签出现 Macro、Weighted、Mean 等常见汇总词时，会保守地跳过这行。此检测无法识别所有语言、字段或混合口径。由读者确认口径。

## 计算与解释

原表每个数值向两边放宽末位单位的一半，区间两端保留，再截到 [0, 1]。例如 0.80 和 80% 对应相同区间 [0.795, 0.805]，而 80.0% 对应 [0.7995, 0.8005]。内部计算采用整数分数，不使用显示的近似小数做判定。

没有计数时，使用 `H(P,R) = 2PR/(P+R)`。对非负 P、R，H 在两项上分别单调不减，故计算下界用两个下限，上界用两个上限。P 或 R 显示为零且没有计数时，暂不判定，先区分极小值、真零和空分母约定。区间重叠只说明这个连续值检验没有排除一致性，尚未检验离散样本数、实验设置和其他约束。

有计数时，独立计算 `P = TP/(TP+FP)`、`R = TP/(TP+FN)`、`F1 = 2TP/(2TP+FP+FN)` 并分别对照原表区间。分母为零的指标单列，其他指标仍核对。行状态优先显示已定义项的范围不相交，其次是空分母、仅边界相交、舍入可解释和显示值吻合。输入的计数本身需回到原件确认。

这套检验假设按最近值舍入。截断、分阶段舍入或不同的评测实现可能改变结果。范围不相交时应先核对原文、单位、公式、平均方式与数据划分。程序没有判断动机或学术责任。

## 保存结果

「导出 JSON」和「加入证据包」保存全部输入行、各行状态、精确分数、口径、选填定位和生成时间。筛选器只影响屏幕显示。输入和生成过程均留在浏览器本地。报告包含原始行，请在分享前检查内容。证据包的导出和独立核验见 [BUNDLE.md](BUNDLE.md)。

## English

Open **指标核对** in the extracted app, then select **试用虚构示例** for six fictional rows. **清空** resets the sample flag. Select **同一正类、同一批样本** for a single positive class, or **先合并计数的微平均** for a common set of pooled counts. Other modes skip the calculation. Paste one row per line and press **核对指标**. Use precision, recall and F1 in that order, optionally preceded by a text label and optionally followed by TP, FP and FN. Space, tab, comma and semicolon delimiters work. Preserve trailing zeros. Choose a ratio or percent scale for bare numbers. An explicit percent sign on all three scores overrides the chosen scale. Batches are limited to 120 data rows and 32,768 characters.

With no counts, the check compares the closed nearest-rounding interval of F1 to the range of the harmonic mean over the precision and recall intervals. It uses exact rational arithmetic. A boundary-only intersection calls for checking the original rounding rule. Displayed zero precision or recall without counts leaves the denominator policy unresolved. Supplied integer counts allow direct, separate checks of all three scores. A zero denominator leaves that score undefined while the remaining scores can be compared. Macro, weighted, per-sample and cross-run averages generally cannot be checked by taking the harmonic mean of averaged precision and recall.

The JSON schema is `metric-check/1`. **导出 JSON** and **加入证据包** include all rows regardless of filters. Values and bounds are fractions normalized to the unit interval. This offline comparison tests the stated arithmetic assumptions only. It does not establish an underlying confusion matrix, dataset identity or responsibility for a discrepancy.

### Related methods

- [scikit-learn F1](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html) documents the count-based formula, averaging conventions and zero-denominator handling.
- [mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck) covers broader classification consistency problems, including feasibility checks involving test-set sizes and study designs. BylineScope focuses on browser-only checks of displayed P/R/F1 triples and optional user-supplied counts, with exportable per-row intervals. Its continuous overlap check does not reconstruct or enumerate confusion matrices.

Run `node --test metric_checks.cjs` with Node.js 20 or newer for offline regression cases.
