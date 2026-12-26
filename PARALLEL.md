# 中英段落对照 / Chinese–English passage comparison

[English](#english) · [匹配方法 / Lexical method](PARALLEL-METHOD.md) · [可选模型 / Local encoder](SEMANTIC.md)

## 一分钟试用

在解压目录打开 `index.html`，点「中英对照 → 试用虚构论文」。可以断网运行。两侧各三段，英文次序有变化。

- A1 ↔ B3 同时提到 RiverLens-7、滑动窗口和延迟。28 毫秒与 0.028 秒可换算成同一时长。0.934 和 93.4% 可以表示同一比率。请读原句，核对分母和条件。
- A2 ↔ B1 提到 MistGraph 的召回率。两边的起点都是 86.2%，末值分别写成 91.4% 与 91.1%。琥珀色标记能定位到仅在一侧识别的数值。它们是否描述同一次实验，需要回看版本、表头和正文。
- 第三段是常见套话，基础匹配不会仅凭这些套话建立对应。若启用模型，本例的九种组合都会出现在结果中。原因是每个左段要保留三个语义近邻，而右侧正好只有三段。

![两段虚构实验描述并排显示，召回率末值在原句中标出。Two synthetic passages with differing values marked in context.](parallel-example.png)

## 换成你手头的材料

1. 点「清空两侧」。粘贴文本或选本机 UTF-8 TXT。直接打开 `index.html` 就能用随包的 PDF.js 离线读取 PDF 文字层。运行本机服务时也可选用 [Poppler](PDF-TOOLS.md)。单个文件最多 24 MiB，PDF 最多读取前 160 页。两种引擎的换行可能不同，重放语义结果建议沿用原引擎。扫描件请先另行提取文字，双栏和断词请对照原件检查。
2. 在来源栏填上论文、版本、章节或 DOI，标好已知关系。如果材料来自修订、公开译本或共享数据集，请保留声明与原始出处。
3. 默认按页和空行分段，逐行模式适合每行一个段落的材料。独占一行的参考文献标题会结束比较，可取消勾选。核对页面上的实际段数。每侧上限为 48 万个 UTF-16 代码单元和 240 段，长段在 2,000 个代码单元以内切分。脚注、图题、引用和单位可能因此被拆开。
4. 点「查找共同线索」，展开「前后段落」。查看行号和提取页码，核对原文主语、否定、范围、数值单位和引用。颜色只标出可在原句复位的一部分量值。相同数字可能属于不同指标。手工填写逐对笔记，保留能解释异同的证据。
5. 如需要查用词不同的段落，可按 [语义检索指南](SEMANTIC.md) 配置独立 Python 环境。也可导出 `paragraphs/1` 输入，离线运行脚本再导入 `semantic-pairs/1`。导入时会核对两侧每段文字的 SHA-256 和顺序。摘要相符无法验证外部得分的计算过程。分开查看词项匹配分和语义余弦。两个分数都只用于找段落。
6. 「全部 JSON」保存 `paragraph-review/1`，包括全部候选原句、位置、摘要、模型来源和人工笔记。也可点「加入证据包」保存一次快照。修改材料或分段规则、刷新、清空前请先导出。筛选不改变导出范围。

原件、分段输入、报告和[证据包](BUNDLE.md)由使用者在本机保管，均可能含有敏感内容。公开仓库只提供工具和虚构示例。请勿把待查材料、真实名单或个人核查结论发到公开议题。

## English

Open `index.html` and click **English navigation → Chinese ↔ English → Try examples**. The fictional RiverLens-7 pair expresses the same delay as 28 ms and 0.028 seconds. MistGraph ends at 91.4% in one text and 91.1% in the other. Amber highlights point to quantities found on only one side when their original position can be recovered. Check whether the two passages describe the same evaluation. Familiar boilerplate alone is skipped in the example.

- Paste text, choose UTF-8 TXT or open a PDF with selectable text. The bundled PDF.js reader works offline from `index.html`. The local app also supports [Poppler](PDF-TOOLS.md#english). Reuse the same reader when replaying model results because line breaks can change across engines. Files are limited to 24 MiB each and extraction to the first 160 PDF pages. The browser accepts 480,000 UTF-16 code units per document and 240 segments of up to 2,000 units. Page boundaries, blank lines, reference headings and long lines affect splitting.
- Record the source and relationship, compare passages and expand the surrounding text. Check negation, conditions, citations, attribution and version dates. Common methods, shared datasets and disclosed translations can all produce strong matches.
- Optional [local semantic retrieval](SEMANTIC.md) keeps three nearest neighbours per left passage when available. In the three-by-three example, this returns all nine pairs. The two scores have different scales. Neither measures the probability of duplicate publication. Imported JSON must match the segment digests in order. Recompute locally to verify the scores.
- Save all JSON or take a [bundle snapshot](BUNDLE.md#english) before editing the input or refreshing. Filters only change the view. Exports may carry original excerpts, identifiers and notes. Keep private files out of public issues.
