# The page says 2025. Where does the link point?

[中文](#中文) · [Five cases in one PDF](evidence/doi-destinations.pdf) · [Observation ledger](evidence/doi-destinations.json)

### [Try all five in your browser](https://zaki-zzz.github.io/BylineScope/doi.html#en/2)

Use the arrows to change rows. Switch off **Link boxes** to read the print alone. Row 3 displays both destinations in this exercise. The full reader reports the conflict without choosing either one. Open `docs/doi.html` in a source checkout to try it offline.

On 2027-01-01 we compared this exercise with [a PDF.js annotation example](https://github.com/highkite/pdfAnnotate/blob/master/examples/pdfjsExample.html). Both show annotations over a rendered page. Here the question is which embedded destinations intersect each flagged reference. The exercise uses one recorded PDF.js page, seven rectangles and the reader’s live matching code. The explanations are written for this sheet.

Run `python doi_exercise.py` to check the original PDF, image and code. Hiding the annotation data leaves five rows without a unique **embedded** destination. Including it leaves two, one conflict and one absent link. The Python check locates the centres of these seven single-line boxes independently. This is a synthetic control. It measures neither DOI validity nor reading time. With the browser dependencies from the checks workflow, `node doi_smoke.cjs` compares the exercise with the full reader. Maintainers can regenerate the assets with `node capture_doi.cjs` and review changes in rendering before updating any digests.

### Inspect your own copy

Open `index.html` in a desktop browser, choose **References** and load the sample PDF from the extracted folder. Open the page for the **second** held citation. Its printed DOI ends in **2025**. The embedded destination ends in **2026**. The sheet displays both without visiting the link. The empty DOI field gives you the final decision.

| Row | What appears on the page | What the reader shows |
| --- | --- | --- |
| 1 | Identifier split at a period | A single destination on both lines |
| 2 | Print and destination differ | The PDF target next to the original image |
| 3 | Conflicting links | Multiple targets, no choice made |
| 4 | Plain text | No readable DOI link |
| 5 | Page number after the period | Only the first line carries the link |

## What the evidence means

For a verified file, page and matching line text, the reader projects PDF.js link rectangles into the same viewport as the page image. Each vertical interval must contain the other's midpoint. Horizontally, at least half of the narrower interval must overlap. Coverage counts marked lines intersecting the same destination. The reader accepts a limited set of HTTP(S) doi.org and dx.doi.org paths. It preserves URL escaping in the displayed path. A link covering another phrase on the same line can still qualify. The count concerns lines, never exact character spans.

The destination is inert text. There is no automatic correction, resolution or upload. Close with Escape. The query preview and saved report stay as they were.

**Two lines in one rectangle.** In a follow-up regression check on January 1, 2027, a link around two lines placed its centre in the gap. The rule above missed it. The reader now accepts a tight two-line rectangle without separate quadrilaterals when it overlaps at least half of each marked line horizontally. Its top and bottom must each be within half a line height of the corresponding outer edge. With the taller line as the unit, the gap may be at most 1.5 units and horizontal overhang at most 2. Individual matches reject rectangles taller than twice the line height. [PDF.js issue 6811](https://github.com/mozilla/pdf.js/issues/6811) discusses explicit quadrilaterals. This fix concerns a single rectangle. Run `node reader_smoke.cjs` for three generated pages with a tight link, an empty gap and a full-page link. The archived comparison below predates this fix.

## A measured failure and a separate check

On 2027-01-01 we used [a fixed archive of JOSS papers](https://github.com/openjournals/joss-papers/tree/5321f6481ffc95e0a8165565d08119100ca77108). Sort the 3,841 root names matching `joss.[0-9]{5}` by the SHA-256 of ASCII `links01/` plus the name, breaking ties by name. Take ranks 281-376, then 377-436, counting from 1. One file in each group exceeded the 6 MiB trial limit. Neither was replaced. All other PDFs opened.

The [earlier viewer](https://github.com/zaki-zzz/BylineScope/tree/46a859ce575118c4ef10a1bf5e00101529ffc07a) showed the printed page with no embedded destinations. We ran both forms in Edge 159.0.4402.78 with PDF.js 6.5.438. Every held row had one page control. The original values, preview and report matched across versions and before and after opening all views. We observed no HTTP requests from the audit page.

| Panel | PDFs | Form rows | Held rows without a visible destination, old to new | Same target in two readers | Line counts differ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial rule | 95 | 1,174 | 170 to 1 | 169 | 26 |
| Adjusted rule, same papers | 95 | 1,174 | 170 to 1 | 169 | 0 |
| Fresh papers, adjusted rule | 59 | 847 | 139 to 4 | 135 | 0 |

The initial rule required a link to cover half the line height. A continuation link only 15 pixels tall inside a 32-pixel line exposed a miss. We replaced this condition with the midpoint test before processing the next group. In the fresh group, 68 destinations appeared on one line and 67 on two. Two views had multiple targets and two had invalid rectangles. In the first group a doubled resolver prefix stayed unresolved.

A separate PyMuPDF pass received the paper, page and printed lines without the browser targets. It located text spans and checked character centres inside link rectangles. Comparison removes the resolver, decodes URL escapes once and folds case. Both readers share the source page and the PDF's own annotations. This comparison checks agreement on the embedded destination. It cannot establish the intended citation, registration, time saved or correctness of a paper. Rows within a paper are related. Both groups share publishing infrastructure.

Run `python doi_destinations.py` to recount saved observations, or `python reproduce.py` for the broader repository checks. Recounting needs neither the papers nor a browser. Each document record lists PDF digest, row and batch totals, before and after form digests and held row numbers. Each view lists document, row, page, marked lines, old and new destination digests, line count, second-reader digest, line count and status. The initial pass stores its differing fields in the same order. Raw text and source PDFs stay local. Run `node reader_smoke.cjs` with Playwright Core and a supported browser to exercise the five synthetic cases.

[PDFx](https://github.com/metachris/pdfx) extracts links, [GROBID](https://github.com/grobidOrg/grobid/blob/master/doc/Coordinates-in-PDF.md) exposes PDF coordinates and [Metacheck issue 411](https://github.com/scienceverse/metacheck/issues/411) describes split identifiers. This comparison measures visibility of inert link evidence on held rows against the previous BylineScope viewer.

## Explicit link areas

A citation can sit between two clickable strips without touching either one.
An enclosing rectangle includes the gap. As of 2027-01-01 the reader checks
each rectangular area returned by PDF.js for a Link with QuadPoints. It counts
a line once and preserves conflicting destinations. The two-line shortcut
still applies to plain rectangles. The [PDF Association](https://pdfa.org/introducing-non-rectangular-links-to-pdf/)
explains how the areas differ from their envelope. [PDF.js issue 6811](https://github.com/mozilla/pdf.js/issues/6811)
tracks renderer support. We check which marked lines the returned areas
cover. The reader has no access to shapes that PDF.js has already normalized.

### Reproduce the 128 generated cases

From a source checkout with Python 3.10 or newer run `python link_areas.py`.
It rebuilds the PDF and labels in memory and scores [archived observations](evidence/link-areas.json).
Add `--export sample-links` to inspect the PDF and labels in a new folder.
With Node, Playwright Core and Edge on Windows or Chrome elsewhere, run
`python link_areas.py --browser` to reopen each case in the offline reader
and check the observed destination and line count against the archive.
The standard `python reproduce.py` check includes the numerical comparison.

| Generated reference cases | [8af165c](https://github.com/zaki-zzz/BylineScope/tree/8af165c506f205bae9acf06e85f9060eb9c2000c) | With link areas |
| --- | ---: | ---: |
| Exact result, including coverage or unresolved state | 56/128 | 128/128 |
| Single target missed | 40/72 | 0/72 |
| Wrong target returned for a unique link | 8/72 | 0/72 |
| Conflicting destinations recognized | 8/24 | 24/24 |
| Discrepancies detected when print and target differ | 16/32 | 32/32 |
| Differences flagged when print and target agree | 8/40 | 0/40 |

The last two rows compare known print with a returned single DOI, ignoring
case. This diagnostic does not change the form or automatically judge the
paper. Categories overlap. All 32 plain controls passed in both versions.
Each of 16 synthetic designs uses eight layouts. Labels were fixed before
running the reader. An independent check used pypdf annotations and
pdfplumber character centres. Two runs per revision in Edge 159.0.4402.78
with PDF.js 6.5.438 returned identical observations. The browser enters with
the marked line texts supplied. These checks omit reference discovery and
DOI registration.

### A separate defect on the original 154 PDFs

None of the 5,180 and 3,537 Link annotations in the two series used QuadPoints.
Both unavailable results in the second series involved an unrelated
point-sized link in the margin. Its exact URL also appeared on two ordinary
rectangles on the page. The reader now ignores such a point only outside
all marked lines and only if the same URL has a nonempty rectangular link
on that page. A point on a marked line or an isolated point remains unresolved.

Replaying all 2,021 form rows changed two of 309 held views. Both now show
the single target on one line found by the independent glyph check.
The second series went from 135 to 137 unique targets among 139 held rows.
Both conflicts remain. No form values changed. These same papers informed
the repair. This is a regression check, with no estimate of field accuracy.

## 中文

[在线切换五例](https://zaki-zzz.github.io/BylineScope/doi.html#zh/2)，或从源码目录离线打开 `docs/doi.html`。方向键切换条目，关闭“链接框”可单看原文。第三例列出两个不同目标。完整阅读器只提示冲突，不选定其中一个。

2027 年 1 月 1 日对照了 [PDF.js 标注示例](https://github.com/highkite/pdfAnnotate/blob/master/examples/pdfjsExample.html)。两者都在页面上叠加标注。这里还用离线阅读器的匹配程序核对每条引用所覆盖的链接。样例页和七个链接框来自 PDF.js，解释文字按例编写。

运行 `python doi_exercise.py` 核对原 PDF、页面图和程序。仅保留印刷文字时，五条都无法确定唯一的内嵌目标。加入链接框后，余下两条，一条冲突，一条没有链接。Python 用七个单行框的中心独立核对。这组对照仅用于检验合成样例，与下文的真实论文分开统计。按工作流准备浏览器环境后，运行 `node doi_smoke.cjs` 可与完整阅读器逐条比对。

2027 年 1 月 1 日补测。单个链接框紧贴两行时，中心可能落在行间。针对没有分段四边形的两行框，现单独检查每行横向覆盖、外边界和行距。单行匹配排除高度超过行高两倍的框。运行 `node reader_smoke.cjs` 可生成紧框、行间框和整页框三页样例。下方的实测记录保留修复前的版本。

在电脑上解压后打开 `index.html`，进入「参考文献」，导入 `evidence/doi-destinations.pdf`，点击第二条的原页按钮。印刷编号以 **2025** 结尾，PDF 里的链接却以 **2026** 结尾。看看第五条，数字 1 是页码，链接只覆盖上一行。第一条是正常跨行，第三条有冲突，第四条没有链接。按 Esc 退出，输入框、查询预览和报告都保持原样。

原页需要匹配文件摘要、页码和文字。工具按页面坐标找出与标记行相交的链接，只显示唯一可读的 DOI 路径。覆盖行数按行框计算，同一行的其他短语也可能带链接。工具不访问链接，不自动补全，也不据此判定论文有问题。

首批 96 篇候选有 1 篇超限。95 篇产生 1,174 行，其中 68 篇有 170 条待核行。169 条能看到目标，1 条重复写了两次解析网址前缀。第一次测量有 26 条与另一工具的覆盖行数不一致。检查发现，有的链接框完整落在文字框内，却不到文字框高度的一半。将规则改成纵向中心互含，重测原样本后不再有这类分歧。

另取 60 篇候选，同样有 1 篇超限。59 篇产生 847 行，其中 46 篇有 139 条待核行。旧版显示 0 条链接目标，新版显示 135 条。68 条覆盖一行，67 条覆盖两行。另 2 条链接冲突、2 条坐标无效，保留人工核查。两批都没有替换超限论文。

独立的 PyMuPDF 程序拿到页码和原文，重新定位字符，再查链接矩形。两套程序在新样本的 135 条上读到相同目标，覆盖行数也相同。两者共用同一份 PDF 的链接，不能据此证明引用正确。没有测量真人操作时间。运行 `python doi_destinations.py` 可以离线复算三组观察数据。

### 分块链接与页边的点

2027 年 1 月 1 日，按 PDF.js 返回的每一块矩形区域分别定位，不再用外接框填满中间的空隙。
`python link_areas.py` 从头生成 PDF 和标签，按存档复算。加入 `--browser` 后在本机
浏览器逐条重测，需要 Node、Playwright Core 和浏览器。`--export sample-links` 可把
合成文件写入新目录。每种情形有八种布局，共 16 种情形。精确结果要求链接与覆盖行数
都对应，或正确保留无目标和冲突状态。旧版通过 56/128，新版通过 128/128。32 条印刷值
与目标不同的记录中，识别数从 16 增至 32。40 条相同记录中误报从 8 降至 0。比对时提供
已标记的行，不测试引用发现、DOI 注册或作者意图。

原来的两批论文里没有分块链接。另一个问题来自页边的零面积点。点在标记行外，且同页另有
完全相同网址的有效普通链接框时才跳过它。两批共 2,021 行表单内容保持不变。309 条待核
记录中仅两条显示结果改变，字符中心独立定位确认两者均为一行。第二批 139 条中有唯一
目标的从 135 增至 137，两条冲突仍保留。原样本参与了修复，这次复测只用于回归检查。
