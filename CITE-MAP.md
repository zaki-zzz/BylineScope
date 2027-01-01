# 引文定位 · Citation map

[English](#walkthrough)

想核对一句话旁边的 `[1, 3–5]`？打开「引文定位」，点击「虚构示例」。第一行会展开为 1、3、4、5 四条记录。点击位置按钮，正文和文末两端都能回看上下文。试着切换到「重复编号」，同号的两条文献会并排保留在同一张卡片里。

## 在自己的电脑上复查

如果 `https://doi.org/10.` 在行末，紧接的下一行是 `1234/example.5`，
引文定位会尝试按完整 DOI 核对。若看到 `10.1234/example.` 后面单独一行
`2024`，年份、页码和编号后缀都可能写成这样。引文定位和简历对账会保留
原文，暂停自动匹配。句点后独占一行的英文单词也可能是后缀。即使前一行
的 DOI 实际完整，程序也可能暂不匹配。请先对照原 PDF，再修改输入。

1. 粘贴带文末参考文献的全文，点「定位引文」。也可选择 UTF-8 TXT 或带文字层的 PDF。直接打开 `index.html` 时，随包的 PDF.js 在浏览器内离线提取文字。运行本机服务时也可使用 [Poppler](PDF-TOOLS.md)。两种引擎的行列编号可能不同，可在来源栏填写所用引擎、稿件版本和原书页码。
2. 让 `References`、`Bibliography` 或「参考文献」单独占一行。文末每个条目应从新一行起，以 `[1]`、`【1】`、`(1)` 或 `1.` 加空格等编号开头。必要时先整理分栏和换行。
3. 按状态筛选。唯一对应表示定位到了一个同号条目。编号有重复时，所有候选均保留。正文找不到文末编号或文末没有清晰的正文位置时，先核对排版和版本。图号、年份、区间、可能的公式和不支持的数字组合单列待辨。缺标题、无可用编号、出现部分解析或仅有模糊提及时，不能确认的缺口会标为待核。
4. 可选用「参考文献」页已导出的 `references/1` JSON。只在条目含一个明确 DOI、该 DOI 在文末及快照输入各出现一条、唯一返回候选 DOI 相同且比对字段状态一致时展示原查询的字段。重复查询、纯题名检索或未收录都会分别处理。示例只能配示例快照。此处不会重新访问 Crossref。导入比对的是快照内输入值，不能据此判断被引论文是否支持正文观点。
5. 核对原始材料后，逐条标记「已回看原文」「需补材料」或「非引文或提取有误」，写下依据，导出 JSON 或加入本地资料包。修改正文、切换稿件或清空前先保存。导出包括命中节选、识别的文末条目、来源说明、快照字段和人工笔记，分享前请检查权限及敏感内容。

**先核对完整 DOI。** [Crossref 的旧式 SICI 示例](https://www.crossref.org/documentation/member-setup/constructing-your-dois/suffixes-containing-special-characters/)在 `216:1` 后还有 `<135::AID-PSSB135>3.0.CO;2-#`。如果 PDF 恰好在 `<` 前换行，核对时会拼接这段可辨认的后缀。只命中前半段的快照不会带入字段。简历对账也只把同题名、不同 DOI 的记录列为候选。其他断行请对照原文确认。

## Walkthrough

A resolver URL ending in `https://doi.org/10.` can continue on the next
line with `1234/example.5`. A different break can be ambiguous. After
`10.1234/example.`, a line containing only `2024` could be a year, a page
or part of the identifier. The citation map and CV comparison keep the
text for review and withhold the match. A single word on its own line can
also be a suffix. This can leave a complete identifier unmatched. Check the
source PDF before editing that line break.

Open **引文定位 / Citation map → Demo**. The fictional paper contains a range, one missing key, two entries numbered 2, an unused entry and two ambiguous numeric spans. Select a card’s body or bibliography position to inspect the marked passage. Review the surrounding claims and the cited source yourself.

Paste the paper with a standalone **References**, **Bibliography** or **参考文献** heading. You can also choose UTF-8 TXT or a PDF with selectable text. Opening `index.html` directly uses the bundled PDF.js reader offline. The local app also supports [Poppler](PDF-TOOLS.md#english). Use the optional source field to record the edition and reader, since line and column numbers can differ across engines. Each entry starts on a separate line with a numeric label such as `[1]`, `(1)` or `1. `. The page makes no external queries.

You can attach a previously exported `references/1` report. A single distinct DOI in the entry must identify one bibliography item, one DOI input and one matching candidate with consistent check flags. Expand **Imported fields** to inspect the earlier input and response. Title-only searches and duplicate DOI rows stay unresolved. Demo and user materials are kept separate. The imported data describes an earlier query. Evaluating support for a claim requires reading the cited passage in context.

**Check the whole DOI.** In [Crossref’s legacy SICI example](https://www.crossref.org/documentation/member-setup/constructing-your-dois/suffixes-containing-special-characters/), `216:1` is followed by `<135::AID-PSSB135>3.0.CO;2-#`. The comparison rejoins a recognizable suffix split just before `<` in PDF text. A snapshot matching only the prefix supplies no fields. In CV Diff, a matching title with a different DOI remains a candidate. Check other line breaks against the source.

Review states record personal follow-up. Export JSON or save to the local bundle before editing, replacing or clearing a paper. Exports contain excerpts, parsed references, supplied source labels, imported fields and notes. Check these before sharing.

## 数据结构与边界 · Format and limits

- `cite-map/1` includes `generated` (UTC), `demo`, `source`, `summary`, `rows` and `entries`. In the UI, `source.sha256` identifies the unedited file when provided. `textSha256` identifies the text in the editor with normalized line endings. `source.references` records the attached snapshot hash and original check time if present.
- `summary.spans` counts numeric-looking bracket groups. `mentions` counts expanded body keys. `total` also includes uncertain groups and bibliography rows without clear mentions. `entryIds` and `mentions` refer to zero-based IDs. The same key within one bracket group counts once. `review` stores a decision and note independently of the machine state.
- `page`, `line` and `column` start at 1. PDF pages follow physical file order. TXT and pasted text use form feeds as page boundaries. Columns count UTF-16 code units in extracted text. Context preserves the marker and up to 120 units per side on the same line. Locations refer to text, not image coordinates.
- The map recognizes bracketed numeric keys on one line. Author–year citations, superscripts, OCR, split markers and complex layouts need manual reading. An unrecognized bracket may be skipped. Ambiguous numbers can still produce false links. Only text before the first recognized heading is scanned for mentions. The result describes the supplied text and does not establish misconduct.
- 每批上限 / Limits per run — PDF 24 MiB, TXT or JSON 4 MiB, 160 pages, 1.5 million UTF-16 units, 60,000 lines, 1,000 entries of up to 4,096 units, 50 distinct keys per group, 4,000 result rows, 24 entries per key, 12,000 candidate associations and 120 snapshot rows. PDF extraction may apply lower limits.
- 本地测试 / Local tests — `node --test cite_map_checks.cjs`. The examples use invented text and DOI strings.

相关项目 / Related projects — [PaperTrace](https://github.com/defraction0/PaperTrace) explores claim-to-source evidence. [RefChecker](https://github.com/markrussinovich/refchecker) checks references. This module focuses on local navigation from numeric markers to bibliography entries and reusing user-supplied metadata.
