# Paired accuracy reports

[Try the example](https://zaki-zzz.github.io/BylineScope/paired.html#en) · [中文](#中文)

On the same 100 questions, model A got 80% correct and B got 90%. A paper might give only those two numbers and the p-value. Can a paired table explain all three?

| Both right | A only | B only | Both wrong | Exact two-sided p | Printed to three places |
|---:|---:|---:|---:|---:|---:|
| 79 | 1 | 11 | 9 | 0.00634765625 | 0.006 |
| 78 | 2 | 12 | 8 | 0.012939453125 | 0.013 |

The table entries are constructed examples. There is no table in between. With these margins the number both got right can be any integer from 70 through 80. The 11 tables give the following p values to three places.

```text
0.002  0.006  0.013  0.021  0.031  0.041  0.052  0.064  0.076  0.087  0.099
```

Reporting 0.010 requires a value in [0.0095, 0.0105). Reporting 0.01 allows [0.005, 0.015), which contains both examples. Precision is part of the input.

## Reproduce

Open [paired.html](docs/paired.html) as a local file in a modern browser. It includes the worker and has no network dependency. Or run Python 3.11+ from the repository. The arguments are N, two percentages and the printed p, in that order.

```sh
python -B paired_report.py 100 80 90 0.010
python -B paired_report.py 100 80 90 0.01
python -B -c "from proof_case import paired_control; print(paired_control())"
```

Save the browser's JSON in the repository and run `python -B paired_report.py --verify paired.json`. Verification recomputes the entire payload, including the counts and example tables. SHA-256 covers compact sorted-key ASCII JSON of the payload. Anyone can create a new report for a different input. Retain the source page separately.

The [synthetic control](evidence/paired.json) covers all 1,001 possible three-place p values for this one pair of accuracies. A baseline that accepts the inclusive range 0.002 through 0.099 accepts 98 values, including 87 unsupported ones. Direct binomial sums and the discrete check accept the same 11 values. Both methods miss zero attainable values. This measures the information lost by compressing the set into an interval. It does not measure errors in published work.

## Method

Assume binary correctness on the same N items, N from 1 through 5000. Use 0–4 decimal places for each percentage and 1–6 for p. Use a dot and preserve trailing zeros. For each printed percentage u in units of 10^(-r), a compatible count c satisfies

```text
(2u - 1) N <= 200 × 10^r × c < (2u + 1) N.
```

This is round half up. For each signed difference of compatible totals, let d be its magnitude and s the smaller total. If the smaller discordant cell has size k, the other has k+d. The remaining cells are s−k and N−d−k−s. Each allowed s in [k, N−d−k] therefore contributes exactly one table. We count that interval without enumerating question orderings. Equal totals need only one orientation.

The [statsmodels exact implementation](https://www.statsmodels.org/stable/_modules/statsmodels/stats/contingency_tables.html#mcnemar) doubles the smaller binomial tail and caps at one. Here m = 2k+d, S = Σ C(m,j) for j from 0 through k, and p = min(1, 2S/2^m). With no discordance we set p = 1. Advancing k by one adds two trials. Expanding Pascal's identity twice gives the next sum 4S + C(m,k+1) − C(m,k). Integer arithmetic avoids floating-point rounding at the endpoints. The [tests](test_paired_report.py) check the recurrence against literal four-cell enumeration.

The result concerns numerical compatibility under the stated test and rounding conventions. A matching table need not be the actual one. An empty result warrants checking the source, including the denominators and test variant. Averages over folds, inequalities, one-sided, mid-p, asymptotic or adjusted tests fall outside this model.

## 中文

[打开完全离线的核查页](https://zaki-zzz.github.io/BylineScope/paired.html#zh)。同一批 100 题，A 答对 80 题，B 答对 90 题。两者都答对的题数只能是 70 至 80 中的整数。逐一计算 11 张表，最接近 0.010 的两个可达值是 0.006 和 0.013。上表的四列计数依次是两者都对、仅 A 对、仅 B 对、两者都错。

保留三位小数时，0.010 对应区间 [0.0095, 0.0105)，两张表都不符合。少写一位，0.01 对应 [0.005, 0.015)，两张表都符合。对这组固定准确率，若只检查三位小数 p 值的上下界，会在 1,001 个候选值中误放 87 个。用整数递推得到的可达集合与逐表展开二项式的结果一致。合成对照只衡量把集合压成区间丢掉了多少信息。

先按输入精度分别四舍五入，求两项准确率对应的整数答对数。固定答对数之差的方向与绝对值 d，设较小答对数为 s，较小的分歧格为 k。另一个分歧格为 k+d，两者均对 s−k 题，均错 N−d−k−s 题。每个满足 k ≤ s ≤ N−d−k 的可行 s 都对应一张表。双侧精确值为 2k+d 次公平抛硬币时正面至多 k 次的概率乘二，最大取 1。无分歧时约定 p 为 1。

下载单个 HTML 即可在本机打开。命令行运行 `python -B paired_report.py 100 80 90 0.010`。把网页导出的文件放在仓库根目录，运行 `python -B paired_report.py --verify paired.json` 可重新计算全部表数、示例和摘要。摘要用于校验文件内容，原始出处需另存。

仅适用于同一批 1 至 5000 个二元结果、分别保留 0 至 4 位小数的百分比和保留 1 至 6 位小数的双侧精确 p 值。多折平均、不同分母、不等式、单侧、渐近、mid-p 及多重校正结果不适用。相容表示例只说明一种可能。无解时应先核对原文的样本、计算方法与舍入规则。
