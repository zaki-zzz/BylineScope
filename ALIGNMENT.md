# Which run contains the number? · 这个数属于哪次实验？

The synthetic paper reports a batch size of 32 for training. An unrelated run also contains 32. The selected training configuration says 16. Compare both coordinates and preserve the answer for a second reader.

合成论文将训练批量写成 32。另一组配置恰好也有 32，训练配置却是 16。用行列和配置路径锁定这两个位置，再让第二人独立复核。

## Try it · 试用

From the source root, use Python 3.10+ and the standard library. Choose a new output path. The tool refuses to replace an existing file.

在源码根目录用 Python 3.10 以上版本运行，无第三方依赖。请选择全新输出文件名，程序拒绝覆盖已有文件。

```sh
python -I -B skills/bylinescope/scripts/align.py evidence/settings.csv evidence/settings.json evidence/mapping.json --out reproduce_spec.json
python -I -B skills/bylinescope/scripts/align.py evidence/settings.csv evidence/settings.json evidence/mapping.json --verify reproduce_spec.json
```

Omit both switches for JSON on stdout. Verification rebuilds every field from all three inputs, including SHA-256 digests of their original bytes. A changed newline also changes the receipt. Exit 0 means the comparison ran or the replay matched. A receipt can match on replay and contain differences. Exit 1 means a replay mismatch. Exit 2 indicates input or file errors.

不带选项时向标准输出写 JSON。复核重新读取原始三份文件，重建包括原始字节 SHA-256 在内的所有字段，换行变化也会改变回执。退出码 0 表示成功生成或复核一致，回执内仍可包含参数差异。1 表示复核不符，2 表示输入或文件错误。

## Prepare the inputs · 准备输入

1. [Transcribe one table](evidence/settings.csv) to UTF-8 CSV. Put unique run labels in the first column and unique setting names in the header. Use exact numeric settings in a common unit, with no thousands separators. Preserve decimal notation. 转录一张表，首列为唯一实验标签，首行为唯一表头。使用单位一致的精确参数，保留数值原文。
2. [Select one exported JSON configuration](evidence/settings.json) without secrets. Only bare numbers count. Lists support zero-based indexes. Missing paths, quoted values and formulas stay unverified. 选择不含密钥的导出配置。数组从零编号，缺路径、数字字符串和动态表达式均弃答。
3. [Map explicit coordinates](evidence/mapping.json). Each check identifies the row, column, unit and JSON Pointer. For example, pair the train row and batch column with `/train/batch`. Escape a literal slash with `~1` and a tilde with `~0`. Manually confirm the table locator, units, selected run and overrides. 明确行、列、单位与配置路径，复核原文、同一实验、单位与覆盖配置。

Each file is limited to 1 MiB. Use up to 4,096 rows, 128 columns and 128 checks. Numeric tokens follow JSON syntax with up to 80 characters and four exponent digits. Keep the full set local. Share only reviewed, redistributable inputs and receipts. The tool neither installs dependencies nor loads code from these files. A matching digest cannot establish which configuration actually ran or authenticate the original paper.

每份输入不超过 1 MiB。最多 4,096 行、128 列和 128 个核对项。数值采用 JSON 数字格式，最长 80 个字符，指数最多四位。默认本地保存，分享前检查权限和隐私。程序不会安装论文依赖或运行仓库代码。摘要相符不能证明原论文真实性或实际运行配置。

## Evidence and prior work · 实验和已有工作

On 2026-12-27 we compared scope with [paperdiff](https://github.com/majiayu000/paperdiff), [ReproRepo](https://github.com/razor-ai/reprorepo/blob/main/docs/pipeline.md) and [SciCoQA](https://aclanthology.org/2026.acl-long.1795/). Static paper and code review already exists. This check isolates a narrower failure in manually mapped exact settings. It does not extract a paper or decide whether the mapping is meaningful.

`python reproduce.py` includes 12 synthetic comparisons. A baseline that accepts a value anywhere in the configuration misses all four planted wrong-run discrepancies. Coordinate checks miss zero, confirm four correct values and abstain on the four missing or nonnumeric fields. These are deliberately selected controls. They do not estimate accuracy on real papers or compare performance with another product.

已有工具能做静态纸码审查。这里单测人工映射后的同数错位问题。12 条合成对照中，只要配置里出现同数就接受会漏掉 4 项错位。按位置核对漏掉 0 项，另有 4 项相符、4 项弃答。样本经过刻意设计，不能用于推算真实论文准确率或宣称超过其他产品。
