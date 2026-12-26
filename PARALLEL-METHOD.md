# 中英文段落候选怎样产生 / How local passage matching works

## 从两个虚构例子开始

在对照页使用虚构示例。左侧第 1 段与右侧第 3 段都写到 RiverLens-7、滑动窗口和缓存命中率。28 毫秒与 0.028 秒量值相同，93.4% 和 0.934 也可以表示同一比例。共享的 DOI 是虚构标识，工具不会联网解析它。

左侧第 2 段和右侧第 1 段讨论 MistGraph 的消融实验。两侧都有 86.2%，各自还出现 91.4% 和 91.1%。核对这两个数字前，请回看表头、基线、版本和实验条件。两段中只在一侧出现的数，可能本来就描述不同对象。第三个模板句没有形成候选。

### 怎样读候选

- 先看原文与定位，确认两段在谈同一个实验、材料或论点。核查两篇文章的版本关系、双方引用、翻译说明、数据来源和出版许可。基准测试、通用实验设置和经过许可的译文都可能高度相似。
- 分数只为这批输入中的候选排序。它不是查重百分比、翻译置信度或不端概率。没有候选也不能排除复用。跨主题改写、没有共享数字的译文、分词错误和扫描稿都可能漏检。
- 输入上限为每侧 240 段、每段 2,000 个 JavaScript UTF-16 码元。若需拆批，留出上下文重叠并记录批次边界。不同批次里的常用词权重不同，分数不一定可比。

### 规则与限制

1. 本地规则模块 `parallel-match/1` 采用 NFKC 规范化，统一常见连接号和空格。它跳过某些明显的书目、资助和利益声明模板，提取四类线索。标识包括 DOI、数字型 arXiv 编号及部分公开仓库路径。词表把中英文 CS 术语和常见缩写映射到同一概念。共享词包括模型名和中文连续四字片段。数字保留正负号，并识别部分科学计数、单位和比例写法。每个线索在同一段里只计一次。
2. 秒、毫秒、微秒和纳秒按十进制位移换算为毫秒。无单位且绝对值在 0 和 1 之间的小数，可与对应的百分数关联。这种写法只提示可能的比例对应，不能自行确定量纲。无单位的一位非负整数、1900 至 2099 的年份和常见方括号编号会被忽略。部分单位仅保留原单位，不做跨单位换算。
3. 倒排索引记录线索所在段落。在一侧有至少 4 段输入时，重复线索按逆文档频率降权。长度为 4 至 11 段时超过 55% 的重复线索不计分，长度至少 12 段时该上限为 40%。两侧取更低权重。这会漏掉在同一篇文章反复出现的线索。建议另取一对段落单独核对。
4. 共享数字、引用编号或孤立方法名不足以触发候选。候选需要多项技术线索，或有足够覆盖的共同措辞。排名由共享特征的加权总量、加权 Dice 覆盖率与线索类别广度构成，权重依次为 50%、36%、14%。每个左段最多保留 3 个候选，每类解释最多列出 12 条。排序及阈值只在合成示例上检查过。
5. `ParallelMatch.compare(left,right)` 接受两个非空字符串数组，返回的 `pairs` 使用从零开始的 `a` 和 `b` 索引。共享线索在 `concepts`、`numbers`、`terms`、`identifiers` 中。 `onlyLeftNumbers` 和 `onlyRightNumbers` 列出在另一段中未找到规范化对应的数字。输出顺序不代表数字之间的配对关系。

## English

The local `parallel-match/1` engine ranks passages for human reading. The RiverLens-7 example pairs the first Chinese passage with the third English one. The MistGraph pair deliberately shares 86.2% but contains 91.4% on one side and 91.1% on the other. Check what each number measures, the versions of the sources, credits, permits and experimental conditions. Common benchmark settings or an authorised translation may explain an overlap.

The engine needs no model, external database, network or persistent index. A small bilingual computing glossary, shared names and Chinese four-character sequences, numeric anchors and publication identifiers supply four kinds of evidence. Some citation and disclosure templates are suppressed. Durations in seconds, milliseconds, microseconds and nanoseconds map to milliseconds. A unitless fraction may match percentage notation. Different measurement contexts may invalidate that correspondence.

Each feature counts at most once per passage. For a side with at least four passages, repeated features are discounted by inverse document frequency. Features in more than 55% of that side's passages are ignored, or more than 40% for sets of 12 or more. The lower weight across sides applies. Multiple specific anchors or sufficient shared wording must pass a minimum support gate. The ranking combines capped shared evidence mass (50%), weighted Dice coverage (36%) and evidence diversity (14%). Thresholds were exercised on synthetic fixtures only. Scores are batch-dependent and should not be translated into a probability or percentage of copied content.

The classic JavaScript entry point `ParallelMatch.compare(left,right)` accepts two arrays of 1–240 nonblank strings, each up to 2,000 UTF-16 code units. It returns at most three matches per left passage. Indices `a` and `b` are zero-based. Explanations are limited to 12 entries per feature group. Unmatched numbers are separate lists, with no claim that their positions correspond. A failed match can reflect sparse anchors or a missing translation in the glossary.

For prior work, [CL-OSA](https://github.com/gipplab/cl-osa) uses a Wikidata-based approach to cross-language comparison. This module uses a compact local glossary and explicit numeric and lexical features. For implementation details see [parallel_match.js](parallel_match.js).

```sh
node --test parallel_checks.cjs
```
