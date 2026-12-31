# Can a swap pass every pair but fail the table?

[Interactive results](https://zaki-zzz.github.io/BylineScope/matrices.html#en) · [中文](#中文) · [Offline page](docs/matrices.html) · [Joint test](JOINT.md) · [Source and license](evidence/matrices/NOTICE.md)

In one BoolQ example three models scored 84.75%, 86.68% and 87.11% on the same 931 items. Switch two printed p values. Each pair still admits a table of correct and incorrect predictions. The three tables can no longer describe one sample.

| Pair | Constructed p | After our swap | Required disagreements after swap |
|---|---:|---:|---:|
| AB | 0.173 | 0.101 | 108 |
| AC | 0.101 | 0.173 | 238 |
| BC | 0.779 | 0.779 | 114 |

Whenever A and C differ in correctness, B differs from one of them. **AC needs 238 disagreements. AB and BC together allow only 222.** Run the example with Python 3.10+.

```sh
python -IB joint_report.py 931 84.75 86.68 87.11 0.173 0.101 0.779
python -IB joint_report.py 931 84.75 86.68 87.11 0.101 0.173 0.779
```

## What the check added

We constructed the reports and edits from [Desai et al.'s score matrices](https://huggingface.co/datasets/madesai/what-ai-benchmarks-actually-measure). **All six tasks failed our initial complete-matrix rule.** After inspecting missingness, we fixed two supplementary analyses before computing edit outcomes. We kept every task in both. No missing score counted as an incorrect answer. The two analyses overlap and must be read separately.

| Kept | Edit | Valid edits | Rejected by pairs | Passed pairs | Extra joint rejections | Still compatible | Extra / passed pairs | Extra / valid |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| All 53 models | Swap | 171,542 | 169,072 | 2,470 | 478 | 1,992 | 19.35% | 0.28% |
| All 53 models | Digit | 8,921,583 | 8,535,819 | 385,764 | 7,069 | 378,695 | 1.83% | 0.08% |
| All items | Swap | 44,956 | 42,494 | 2,462 | 513 | 1,949 | 20.84% | 1.14% |
| All items | Digit | 2,914,245 | 2,641,406 | 272,839 | 6,989 | 265,850 | 2.56% | 0.24% |

In the first analysis, 472 of 140,556 triples had at least one swap rejected only by the joint check. In the second, 505 of 36,615 did. Every unedited construction was compatible. The conditional percentages depend strongly on the task and the edit mechanism.

| Task | Missing cells | Complete items / all | Complete models / 53 | Swap, all models | Digit, all models | Swap, all items | Digit, all items |
|---|---:|---:|---:|---:|---:|---:|---:|
| BoolQ | 87 | 931 / 1000 | 30 / 53 | 194 / 603 | 2,356 / 86,802 | 199 / 647 | 2,930 / 55,384 |
| GSM8K | 88 | 912 / 1000 | 52 / 53 | 93 / 764 | 436 / 131,019 | 88 / 670 | 415 / 124,150 |
| HellaSwag | 139 | 873 / 1000 | 26 / 53 | 27 / 145 | 146 / 48,042 | 21 / 143 | 118 / 21,288 |
| IMDb | 196 | 855 / 1000 | 30 / 53 | 77 / 637 | 3,136 / 35,037 | 137 / 729 | 2,670 / 35,728 |
| OpenBookQA | 206 | 828 / 1000 | 24 / 53 | 3 / 81 | 17 / 34,374 | 11 / 95 | 33 / 16,654 |
| TruthfulQA | 329 | 565 / 817 | 23 / 53 | 84 / 240 | 978 / 50,490 | 57 / 178 | 823 / 19,635 |

The last four columns show **extra rejections / edits that passed every pair**. Multiple edits share model predictions, questions and even printed strings. These are exhaustive counts on the selected matrices. They cannot establish an error rate in papers, rank models, or determine anyone's intent.

## How to reproduce

Run `python -B reproduce.py` from the repository root for the full offline comparison. To inspect this experiment alone, `python -IB matrix_study.py` prints the counts, examples and decision digests. `python -IB matrix_reference.py` independently reconstructs the digests from common-success counts using only the standard library.

1. We chose six tasks spanning reading, arithmetic, sentence completion, sentiment and question answering. Within each task, align scores by the published item key. In `rows` keep the 53 models and remove items with any missing score. In `cols` start again with every item and remove any model with missing scores. Both selection rules can change the mix of easy and hard cases.
2. Sort model identifiers by Unicode code point and take every unordered triple. Use the [raw exact two-sided conditional McNemar test](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html), twice the inclusive smaller binomial tail capped at 1, with p = 1 for no disagreements. Round half up, percentages to two places and p to three. A printed 0.000 can represent a small positive value.
3. Change each fractional digit to its nine alternatives, in order AB, AC, BC, left to right, then increasing replacement digit. Exclude values above one. Separately swap AB/AC, AB/BC and AC/BC. Exclude identical swaps. Keep each edit event, including repeated printed strings across triples.
4. For each triple hash 84 decision bytes in that order. Byte 0 means excluded, 1 a pair failed, 2 only the joint check failed, 3 compatible. Each task and analysis gets its own SHA-256. The main path uses disagreement ranges. The reference splits the sample on one model's successes, projects feasible overlaps and checks the third pair. It also compares that projection with exhaustive tables on one to six items. All 12 digests agree.

The [source manifest](evidence/matrices/sources.json) pins both the Parquet and the derived files. For an optional source check, place the six named files from [this revision](https://huggingface.co/datasets/madesai/what-ai-benchmarks-actually-measure/tree/312b2fc765628cadbdc6117afee77f76803f2ba1/scores) together. In a Python environment with DuckDB (tested with 2.0.1), run `python matrix_study.py --source PATH_TO_SCORES`. The reader verifies each digest before parsing and compares every key and score. The standard replay requires no downloads.

## 中文

[打开交互图页](https://zaki-zzz.github.io/BylineScope/matrices.html#zh) · [逐对与联合检查原理](JOINT.md#中文)

在 BoolQ 的 931 道题上，将我们计算的 AB 和 AC 两个 p 值互换。逐对看，每一对都能找到相容的正误表。合起来，AC 需要 238 道分歧，AB 和 BC 却只有 108 + 114 = 222 道。只要 A 和 C 的正误不同，B 一定与其中一个不同，因此这份改动后的报告无法成立。开头两条命令可分别复算原例和改动例。

六张原表都有缺失，按最初规则没有可纳入的表。看过缺失状况后，我们在计算检出结果前固定了两套补充分析。第一套保留 53 个模型，删去有任何缺分的题。第二套从原表重新开始，保留全部题，去掉有任何缺分的模型。按任务内的题目键对齐，不用零填补。遍历所有三模型组合，准确率保留两位，双侧精确 McNemar 原始 p 值保留三位，按四舍五入处理。每次只改一个小数位，或只交换一对 p 值。排除越界或交换后未改变的情况。

保留全部模型时，171,542 次有效交换中有 2,470 次通过逐对核查，联合核查额外排除 478 次。这个增量占逐对通过的 19.35%，占全部有效交换的 0.28%。保留全部题时，相应结果为 513 / 2,462 和 513 / 44,956。按任务分表的后四列均为额外排除数除以逐对通过数。两套数据重叠，不能相加。改动由本项目生成，不能推断真实论文中的错误率。

运行 `python -B reproduce.py` 可离线复算。两套程序分别从分歧数与共同答对数出发，按同一顺序编码每次改动的判定。六个任务、两种缺失处理的 12 份判定摘要全部一致。
