# 基线对照 / Comparing a quoted baseline

## 两分钟试用

直接打开 `index.html`，在「指标核对」页末尾展开「基线对照」。点「试用虚构对照」。两份虚构记录中的方法、数据与评测条件一致，第二张表明确表示直接转引原表。原表写 80.1%，引用表写 0.810。换算成比例后，两个显示值分别对应 [0.8005, 0.8015] 和 [0.8095, 0.8105]。区间的最小距离为 0.008，即 0.8 个百分点。

接着试三种情形。每次改动后按「对照基线」。

1. 把引用表改为 0.801。两边的显示值换算后相等。
2. 把评测划分改成 test B。程序保留两边的输入，指出条件差异，暂停数值对照。
3. 重新加载示例，把取值方式改成「引用论文自行重跑」。重跑是另一次实验，不能按转引原数值检查。

开始新的记录前请点「清空对照」。编辑示例后，结果仍带有示例标记。

## 如何使用

每次对照一项明确转引的比例指标。两侧分别记录论文来源、所用版本和表格定位，例如 DOI、页码、表号、方法行和脚注。原论文与引用论文的来源标识应能区分。逐项核准以下条件。

| 字段 | 核准内容 |
| --- | --- |
| 方法与配置 | 模型规模、预训练方式、检查点、输入或提示设置 |
| 数据集 | 数据集全名及所选子集 |
| 数据版本 | 发布版本或有依据的快照标识 |
| 评测划分 | 使用哪一组训练集、验证集或测试集 |
| 指标及口径 | 如 Macro F1、Top-1 Accuracy。确认正类、平均方式、阈值和计量单位 |
| 实验条件 | 评测代码与版本、预处理、种子、重复次数和聚合规则等 |

只有明确直接转引、来源与定位完整、六项条件均有记录且文字一致，才会对照分数。首尾空白会去除，内部连续空白会合并，大小写和其余字符保留。遇到重跑、改动、二手转引、未明来源、条件差异或缺项，程序会说明原因，比较字段为 `null`。各自数值若能解析，保留其独立区间。未知处请留空。程序能识别一部分「未说明」之类的占位词，实际实验条件与术语含义需由读者确认。若同一条件有两种表述，请先核对原件，在定位字段注明统一依据。

### 精度和单位

- 每侧独立选择小数 0–1 或百分数 0–100。百分数模式下 80.1 与 80.1% 等价。带百分号的数值必须选择百分数。以英文句点为小数点，最多 9 位小数。保留原表末尾的零。
- 每个值按显示末位向两侧放宽半个单位，换算后截取到 [0, 1]，两端都保留。比较使用精确有理数。仅端点接触时应检查进位规则。显示位数过少会产生较宽的区间。
- 本工具适用于比例指标。原始计数、带正负号的差值、不限范围的损失、截断显示、折间方差等需要另行处理。若作者已转换指标、替换了划分或做了重跑，请选相应的取值来源。
- 范围不相交只描述指定口径与就近舍入假设下的算术现象。请回查原表、脚注、勘误和不同版本，排除抄录或单位问题。程序不判定动机或责任。

### 保存与复核

「导出对照 JSON」和「加入证据包」保留两侧原始输入、条件对照、区间、核对状态、原因和生成时间。材料由当前浏览器处理，无需网络或模型账号。分享前检查输入内容，刷新前导出。归档详情见 [BUNDLE.md](BUNDLE.md)。同一组计数的精确率、召回率与 F1 可按 [METRICS.md](METRICS.md) 另行核算。

## English

Open **指标核对 → 基线对照**. Select **试用虚构对照** for a fictional example, then **对照基线** to compare edited entries. **清空对照** resets this independent panel and its example flag.

Transcribe one ratio or percentage from each paper. Record both paper versions and table locations separately. Compare only an explicit direct quotation from the original table. Record the method configuration, dataset, release, evaluation split, metric definition and protocol for both entries. The tool compares these six strings after trimming and collapsing whitespace. It preserves case. Reviewers must confirm equivalence and the origin of the quoted figure. A rerun, adaptation, unknown source or missing or different condition suppresses the numerical comparison.

Choose the unit independently on each side and preserve trailing zeros. Percent mode accepts values with or without a percent sign. Keep at most nine decimal places. Scores are normalized to [0, 1]. The calculation uses exact rational endpoints with a closed half-step on each side of the displayed value, assuming nearest rounding. An endpoint-only intersection requires checking the tie-breaking rule. A gap between the intervals is conditional on the entered facts and precision model. Inspect the source tables, notes and corrections before drawing conclusions.

**导出对照 JSON** saves a `baseline-check/1` report. **加入证据包** captures it in the local evidence bundle. The report contains both source records, per-field checks, normalized intervals and a reason. When comparison is permitted, `comparison.intersection` records the common interval, or `null` for disjoint ranges. `comparison.gap` is the minimum separation in proportion units. When comparison is skipped, `comparison` is `null`. No external requests are made by this panel.

This workflow compares transcribed values between two papers. For broader feasibility checks of classification metrics against experimental designs, see [mlscorecheck](https://github.com/FalseNegativeLab/mlscorecheck). Run `node --test metric_checks.cjs baseline_checks.cjs` using Node.js 20 or newer to exercise the local arithmetic and provenance checks.
