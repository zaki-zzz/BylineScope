# Which tail explains the printed results?

[中文](#中文) · [Editable example](https://zaki-zzz.github.io/BylineScope/drop.html#en) · [Table 2](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=8) · [Table 5](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=17) · [Counts](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=18)

On 31 December 2026 we checked the public tables in Kübler et al., *When LLMs get significantly worse* (ICLR 2026). The [text on p. 7](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=7) counts simulated maxima **at most** the observation. [Algorithm 4](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=15) and the [authors' implementation](https://github.com/amazon-science/LLM-Accuracy-Stats/blob/ec2fa1d6ebc5c2690560ded97deef887f16836ec/aggregation_script.py#L144-L203) count maxima **at least** that large. Which direction explains the table?

| Same 16 rows with disagreement counts | At least | At most |
|---|---:|---:|
| Printed max-drop p compatible with a central 99% simulation interval at 250,000 draws | 16 | 0 |
| Decisions matching Table 2 at p < 0.05 | 16 | 7 |

All 48 decisions agree when using the algorithm for max drop, exact one-sided pooling and the Fisher reference below. **Three** max-drop probabilities are positive but below one simulation step (0.000004). The three printed zeros are plausible. This check conditions on the public default. We have no original seed, verified run budget or item predictions. These are per-row predictive intervals, with no joint coverage claim.

## Replay

Use Python 3.11+ with just the standard library in the repo root.

```sh
python -IB drop_study.py
python -IB exact_drop.py 1,2 162,166
python -B -m unittest test_exact_drop
```

The first command prints every row and both simulation intervals. The second reproduces the two active tasks of the 8B rerun. Its exact upper probability is approximately 0.804365616307 and its lower probability 0.217116721798. Their sum exceeds one by the tie probability. The CLI includes the integer numerators in hex and the shared exponent of two. Each input pair is baseline-only correct, then variant-only correct. Up to 64 tasks and 20,000 total disagreements.

For each task fix the number of flips `f = b+c`. Under the paper's simulation law, the independent baseline-only counts follow Binomial(f, 1/2). Skip zero-flip tasks as in the [implementation](https://github.com/amazon-science/LLM-Accuracy-Stats/blob/ec2fa1d6ebc5c2690560ded97deef887f16836ec/aggregation_script.py#L630-L648). Abstain when none remain. The statistic is the largest `(b−c)/√f`. A signed square preserves order and ties, so integer cross-products suffice. For each task find the first success count that reaches the observed maximum and the first that exceeds it. Sum binomial coefficients below each cutoff. Multiplication across tasks yields the counts of maxima strictly below and at most the observation. Complement the former for the inclusive upper tail. The denominator is two raised to the sum of all flips. This computes the target distribution directly, without a random seed.

The simulation sensitivity check uses the 0.005 and 0.995 quantiles of a binomial count at the calculated tail probability. We sum relative weights from the mode using Decimal, then test whether an integer in that interval could print as the reported value. A printed simulation zero requires zero events. The paired tails are based on integer counts. Fisher's chi-square reference and predictive intervals are numerical calculations. Fisher combines the active one-sided task probabilities via the survival function at minus twice their summed natural logs with two degrees of freedom per active task.

## What remains unresolved

* **Two Fisher values.** For Llama 3.1 8B Instruct A100 and FP8, the printed 0.981 and 0.549 compare with 0.983487694 and 0.551639473. Both differences exceed half the last printed unit. Neither crosses 0.05. The 70B w4a16 pooled and Fisher values are positive below binary64 range. The script keeps these printed zeros separate.
* **One missing breakdown.** Tables 6–9 provide enough counts for 16 of 17 variants. The first `transformers` row lacks a task contingency table. We preserve its malformed `7.144-01` token and omit all three tests for this row.
* **One aggregate discrepancy.** Assume the same items, equal item weights, binary scores and nearest rounding to two decimals. For a percentage in hundredths u, a count x out of n fits when `n(2u−1) ≤ 20000x < n(2u+1)`. Allowing equality on the right changes no conclusion. Twenty of 21 rows have overlapping count ranges. In the remaining `transformers` row the six task counts are 2,920, 340, 400, 2,259, 4,544 or 4,545, and 291. That gives 10,754–10,755. The pooled 42.51% requires 10,747–10,748 of 25,282. The closest totals differ by six. The interactive 42.54% is a hypothetical edit. Different weights or sample selection would require a new calculation.
* **Direction from Table 2 alone.** For N = 25,282, the printed 2.76% allows 697–699 flips. Of 2,097 possible ordered splits, only (339, 359) fits the printed pooled one-sided p of 0.787. Under the [baseline-minus-variant convention](https://github.com/amazon-science/LLM-Accuracy-Stats/blob/ec2fa1d6ebc5c2690560ded97deef887f16836ec/aggregation_script.py#L840-L851) this implies −0.0791 percentage points, opposite the printed positive sign. This is conditional inference. It cannot recover the task splits or establish the cause of any discrepancy.

[Input](evidence/drop.json) keeps Table 2 strings, Table 5 percentages, and per-task b, c and d counts where present. Table 7 omits MATH (20,282 items). The other three groups use 25,282 items. The 115 available task accuracy cells match the counts, including the four baselines. [Source verification](drop_source.py) pins the [conference PDF](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf), [arXiv v2](https://arxiv.org/pdf/2602.10144v2) and [Amazon Science PDF](https://cdn.amazon.science/a8/6f/8dada55e4ef0a91df72576c4d66b/3608-when-llms-get-significant.pdf). All three produced identical numerical inputs. To compare a local copy, install Poppler with `pdftotext` on PATH and run `python -IB drop_study.py --pdf paper.pdf`. The repository includes only the numerical transcription. We checked tables, without rerunning inference or assessing intent.

## 中文

[修改数字看结果](https://zaki-zzz.github.io/BylineScope/drop.html#zh) · [表 2](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=8) · [表 5](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=17) · [表 6–9](https://proceedings.iclr.cc/paper_files/paper/2026/file/70de9e3948645a1be2de657f14d85c6d-Paper-Conference.pdf#page=18)

2026 年 12 月 31 日复算 Kübler 等人在 ICLR 2026 发表的模型退化检验。正文第 7 页写的是模拟最大值小于等于观测值，算法 4 和公开实现用大于等于。固定同一组分歧计数，按公开实现默认的 25 万次模拟计算每行的 99% 预测区间。算法方向与 16 行印刷值全部相容，正文方向为 0 行。换用正文方向会改变 9 行在 5% 阈值下的判断。原实验的实际模拟次数和随机种子未知，区间仅用于逐行比较。

在仓库根目录运行 `python -IB drop_study.py`。每个任务的 b 表示仅基线答对的题数，c 表示仅变体答对的题数。给定 f = b + c，按论文的独立二项模拟模型，用带符号的平方比较各任务的标准化下降值，保留并列。先数所有任务都严格小于观测最大值的情况，再取补集，即得到大于等于的尾概率。再算一次非严格边界就能区分另一侧和并列的概率。运行 `python -IB exact_drop.py 1,2 162,166` 可查看 8B 重跑案例的两个方向、并列概率和精确分子。无分歧的任务跳过，全部无分歧时不出结果。

17 个变体中有 16 个提供了分任务分歧数。按算法方向复算最大下降、总体单侧检验及 Fisher 合并检验，48 项在 5% 阈值下的判断与表 2 一致。有 3 个最大下降概率低于一次模拟的最小非零步长，印成零可以解释。8B A100 和 FP8 的 Fisher 值分别为 0.983488 和 0.551639，超出原表 0.981 和 0.549 的末位舍入范围。Fisher 使用卡方参考分布。另有 70B w4a16 的两项极小正数低于双精度浮点表示范围。

表 2 与表 5 共 21 行。假设两表使用同一批题目，每题等权、二元计分、百分数四舍五入到小数点后两位，有 20 行的整数区间相交。首个 `transformers` 行的六项合计为 10,754–10,755 题，汇总值 42.51% 对应 10,747–10,748 题，至少差 6 题。即使两端都允许恰好卡在舍入边界，差距仍在。网页中的 42.54% 是用于尝试的模拟输入。样本筛选或权重不同需要重算。

这行缺分任务计数，原样保留格式异常的 `7.144-01`，没有代填。单独用 25,282 道题、表 2 的 2.76% 翻转率和单侧 p 值 0.787，可在 2,097 种分法中找到唯一相容组合，b = 339，c = 359。按基线减变体计算约为 −0.0791 个百分点，与表中符号相反。这是条件推算，无法还原逐题数据。

三个公开版本的数字转录一致。安装 Poppler 后可用 `python -IB drop_study.py --pdf paper.pdf` 核对本地原文。常规复算只需要 Python 3.11 及以上版本。这里没有重跑模型，表格差异的原因仍待核实。
