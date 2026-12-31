# What can one changed digit hide?

[中文](#中文) · [Check three comparisons](https://zaki-zzz.github.io/BylineScope/joint.html#en) · [Method](JOINT.md) · [Follow-up with item IDs / 含题目编号的后续对照](MATRICES.md)

On 1,029 items, consider three classifiers with 978, 998 and 982 correct answers. We calculated two-sided exact McNemar p values from row positions in public test files, then changed **one digit ourselves**.

| Report | AB | AC | BC | Result |
|---|---:|---:|---:|---|
| Constructed from the files | 0.001 | 0.652 | 0.002 | At least one joint table fits |
| Deliberately edited | 0.031 | 0.652 | 0.002 | Each pair works separately, but no joint table exists |

This is the first additional rejection in the specified order at three places. The edited AB needs 78 disagreements. AC requires 44 and BC allows 24 or 26. Even 44 + 26 falls short of 78. The table constructed from the files is [22, 3, 5, 21, 5, 1, 15, 957] in ABC order from 000 to 111. Rounding can admit multiple tables. The checker returns one feasible table, which may differ from the table constructed from the files. The example uses 1NN-DTW, Arsenal and STC on ItalyPowerDemand.

## Replay

Run these commands in the checkout with Python 3.10+ and the standard library. All run offline.

```sh
python -IB joint_report.py 1029 95.04 96.99 95.43 0.001 0.652 0.002
python -IB joint_report.py 1029 95.04 96.99 95.43 0.031 0.652 0.002
python -IB joint_digits.py
```

The first two calls show one comparison before and after editing. The third repeats the complete experiment, including exact arithmetic, first examples, per-dataset counts and event digests. To verify the derived [correctness bits](evidence/digits/binary.json) separately, extract the [pinned tsml-eval source ZIP](https://github.com/time-series-machine-learning/tsml-eval/archive/c3eeddb10224710d30cf511c24b3863881f39e7a.zip) and run `python -IB joint_digits.py --source PATH_TO_EXTRACTED_ROOT`. The check reads CSV fields and verifies [file hashes](evidence/digits/inputs.json) with LF endings. No upstream packages are required.

## Three-place results

Each row counts **edit events**. The same printed strings can arise from several triples. The last three columns partition the in-range edits.

| Dataset | Triples | Outside [0,1] | In range | Rejected by a pair | Additional joint rejections | Still possible |
|---|---:|---:|---:|---:|---:|---:|
| ArrowHead | 4 | 0 | 324 | 292 | 0 | 32 |
| Chinatown | 1 | 54 | 27 | 27 | 0 | 0 |
| ItalyPowerDemand | 35 | 540 | 2,295 | 1,815 | 51 | 429 |
| Trace | 1 | 81 | 0 | 0 | 0 | 0 |
| Total | 41 | 675 | 2,646 | 2,134 | 51 | 461 |

**All 51 extra rejections came from one dataset**, which contributed 35 of the 41 triples. All 41 originals passed. All three p values for Trace were 1.000, so changing a fractional digit always exceeded one. A valid table can still exist after a transcription change. This test cannot recover the actual digits.

| Decimal places | In range | Rejected by a pair | Additional joint rejections | Still possible |
|---|---:|---:|---:|---:|
| 2 | 1,764 | 1,102 | 81 | 581 |
| 3 (primary) | 2,646 | 2,134 | 51 | 461 |
| 4 | 3,528 | 3,292 | 15 | 221 |

Each precision defines a different set of edits. These repeated events cannot estimate the frequency of errors in publications.

## Reconstructing the experiment

We used [tsml-eval classification test fixtures](https://github.com/time-series-machine-learning/tsml-eval/tree/c3eeddb10224710d30cf511c24b3863881f39e7a/tsml_eval/testing/_test_results_files/classification) and the [classification file format](https://tsml-eval.readthedocs.io/en/stable/examples/results_format.html). [Upstream license](evidence/digits/LICENSE). The selection includes every testResample0.csv under estimator/Predictions/dataset for datasets with at least three estimators. There are 17 files. Pair by row number after checking headers, lengths, stored accuracy and the sequence of true labels. Repeated class labels cannot prove that rows have the same item identity. Pairing by position defines this experiment. We constructed every report here, including the unedited ones.

Within each dataset sort the classifier names, take all triples and round each accuracy to two decimal places in percent. Use direct binomial sums for the [raw, exact conditional test](JOINT.md) and round half up. Change each fractional digit of AB, AC and BC in turn to each other digit. A report contributes 27 edits per decimal place before excluding values above one. Preserve the sequence in the event hash, using dataset, model names, pair, position from left, edited p strings and result category.

The [earlier synthetic comparison](https://github.com/zaki-zzz/BylineScope/blob/9e5779b2db732ecf1b36cd5cff8ff34f11eb3d7c/JOINT.md) starts with every pair already feasible. This check also includes edits detectable by a single pair. For an independent reference, enumerate the overlaps of A with B and C that give the required printed values. Split the sample by whether A was correct. In each stratum of size m, if B and C have u and v correct, they can share any integer count between max(0,u+v−m) and min(u,v). Add the two intervals and check the possible BC overlaps from the third p. All decisions matched this reference. The replay checks returned witness tables against the same direct sums.

## 中文

这是由本项目构造的数字替换实验。上游提供的是分类预测文件。将同一数据集的预测按行配对，检查真实标签顺序，无法仅凭重复标签确认样本身份。保留满足条件的 17 份文件，遍历四个数据集中的 41 组三模型组合。准确率保留两位小数，主对照的原始 p 值保留三位。逐个小数位替换为其余九个数字，每次只动一处。

41 组未改动的报告都相容。去掉 675 次越界改动，2,646 次有效改动中有 2,134 次能由逐对核查排除。联合核查额外排除 51 次，全部来自贡献了 35 组比较的 ItalyPowerDemand。还有 461 次改动后依然存在相容的正误表。Trace 的三个 p 值均为 1.000，没有有效改动。两位和四位小数下额外排除数分别为 81 和 15。

打印值经过舍入，可能有多种相容的正误表。工具给出的一个可行解可能与源文件构造的表不同。首个例子中，我们把 AB 的 0.001 改成 0.031，需要 78 道分歧，AC 和 BC 最多合计 70 道。原始值和改动值可用上面的前两条命令核对，第三条命令重建全部对照。每次替换各计一次，多个组合会共享模型与样本。不能用这些数字推断论文错误率。
