# Which page did this DOI come from?

[Compare a DOI link with its printed label](DESTINATIONS.md) · [核对链接与印刷文字](DESTINATIONS.md#中文)

[中文](#中文) · [Two-page example](evidence/printed-pages.pdf) · [Recorded observations](evidence/printed-location.json)

A line ends in a period. The next one reads `2024`. The digits could finish an identifier or start a separate field. The reference form leaves the DOI blank. You can now inspect both lines on the original PDF before deciding what belongs in the query.

1. Extract the [source ZIP](https://github.com/zaki-zzz/BylineScope/archive/refs/heads/main.zip). Open `index.html#references` in a desktop browser, or open `index.html` and choose References.
2. Import `evidence/printed-pages.pdf` from the same folder. It has two copies of the same synthetic citation. Choose the second row first, then **Full page**. Look for **PAGE 02** and two bars. Close it with Escape and repeat on the first row. It has one bar.
3. Compare the query preview before and after. Both DOI fields should stay blank. The exercise works offline.

The browser carries physical page and line positions through reference grouping. It renders the selected page on demand and checks the file digest. When line text differs, inspect the unmarked page. A file mismatch stops display. The outline covers a source line and can include adjacent text. A cross-page draft can offer two buttons. Pasted text has no PDF behind it.

## What changed on 99 articles?

On 2027-01-01 we froze a comparison of the two released forms before retrieving the [JOSE archive](https://github.com/openjournals/jose-papers/tree/0d16f2defb70092a1b5146d764a00016260b9d12). All 99 article PDFs matched their Git blobs, covering 450 pages. Five figure PDFs were outside the article path. JOSE shares publishing infrastructure with JOSS, the source of the [earlier trial](REFERENCES.md#browser-test-2027-01-01).

Of 1,296 groups by paper, physical page and resolver URL, we excluded 450 article-self links, 208 with absent or mismatched printed labels and 3 unsupported groups. A second extractor (Poppler) matched all 635 retained labels and their line breaks, including 230 wrapped links. The input form read text with PDF.js. The link destinations served only as reference labels.

| Printed non-host URL on a page | v0.14.1 | v0.14.2 | With page viewer |
|---|---:|---:|---:|
| Full identifier in preview | 442 | 442 | 442 |
| Shorter prefix in preview | 46 | 0 | 0 |
| Withheld for inspection | 0 | 46 | 46 |
| Full URL absent from source row | 76 | 76 | 76 |
| Multiple candidate positions | 71 | 71 | 71 |

The 46 transitions span 29 papers. Of the 76 absent full URLs, 75 still had an exact identifier field. The second test counts **form rows**, separately. In 35 papers, 57 previously complete article-self previews became blank when a period preceded a line break and page digits. Poppler located 49 footers on the first pass and eight more after allowing split resolver text. All 57 page numbers agreed. This is a cost of withholding uncertain queries.

## Does the new control find the source?

We added the viewer **after** the release comparison. We imported the same PDFs in Edge 159.0.4402.78 with PDF.js 6.5.438, opening all 123 batches. Across the 907 rows, v0.14.2 offered no row-level page buttons. The new version opened a page with two marked lines for all 118 held rows across 56 papers. No HTTP requests were observed. The form snapshots matched between versions, and each preview and set of input fields stayed unchanged across the clicks.

| Held rows | Rows | Unique physical page supported by Poppler |
|---|---:|---:|
| Shortened links from the first test | 46 | 46 |
| Article footers from the second test | 57 | 57 |
| Other rows, exploratory check blind to the viewer page | 15 | 12 |

For the 115 supported rows the page agreed and each recorded text rectangle intersected a drawn outline region. Three repeated footers had two or four plausible pages and remain unresolved. Box intersection is a coarse localization check. It does not establish exact token boundaries, DOI registration, investigator time saved or a paper's quality. The counts describe this archive. Links within a paper are related.

[PDFx](https://github.com/metachris/pdfx) extracts links and [GROBID](https://github.com/grobidOrg/grobid) parses references. [Metacheck #411](https://github.com/scienceverse/metacheck/issues/411) documents the split-link problem. Here the comparison concerns how a person can inspect a withheld row before a lookup.

## Replay

Run `python printed_location.py` with Python 3.10+ in the source folder. It checks the recorded observations against a pinned digest and recomputes the counts offline. For a live synthetic browser test, run `node reader_smoke.cjs` with Playwright Core and Edge on Windows or Chrome elsewhere. Neither command fetches the archive. The records omit paper text and screenshots.

The JSON keeps each paper's SHA-256, page, row and batch counts and two form digests. Link entries give paper, page, DOI, break type, both release observations, affected row and optional Poppler box. Each observation is a field and preview pair or an unresolved category. Footers keep the printed digits, both previews, page, first-pass flag and two text boxes. Other rows keep the match method, candidate count, optional page and box. Views store paper, row, earlier button count, opened page, raster size and drawn rectangles. Page and row numbers start at one. Text boxes use A4 points (left, top, right, bottom). Marks use raster pixels (left, top, width, height).

## 中文

打开[源码压缩包](https://github.com/zaki-zzz/BylineScope/archive/refs/heads/main.zip)里的 `index.html`，进入「参考文献」，导入 `evidence/printed-pages.pdf`。先点第二条的「查看第 2 页」，切到「整页」。页眉应为 02，右侧有两条竖线。按 Esc，再点第一条，页眉为 01，右侧只有一条竖线。两条引用的文字完全相同，DOI 栏和待发送内容应保持原样。全程可以断网。

程序在分组时保留物理页和行号。查看时用本机原文件重新渲染并核对 SHA-256。行文字对不上就展示无框整页，摘要不符就停止显示。跨页内容可逐页看，粘贴的纯文本没有原页入口。

**先比较旧版查询。** 99 篇 JOSE 论文共 450 页。635 处有印刷文字和链接目标双重依据的非本篇 DOI 中，442 处完整预览保持不变，29 篇里的 46 处截短编号从 v0.14.1 到 v0.14.2 改为留空。其余 76 处在表单原文中未找到完整网址，71 处有多个候选位置。另按表单行统计，35 篇论文页脚的 57 个本篇 DOI 原先完整，也被留空了。这是减少截短查询的代价。两组分母不同。

**再测新增入口。** 这一步属于事后验证。907 行中，旧版没有逐行打开原页的按钮。新版可从 56 篇的全部 118 条待核行打开原页。独立提取支持其中 115 条的页码，相关文字区域与实绘标框有交集。另 3 条因页脚重复，无法独立区分页码。打开前后查询预览和输入框保持一致。区域相交只检验粗定位，无法证明 DOI 正确，也没有测量用户实际节省的时间。JOSE 与此前使用的 JOSS 共享出版基础设施。

在源码目录执行 `python printed_location.py` 可离线复算保存的记录。若要现场演示，请用上面的双页 PDF。复算命令不会重新下载论文或打开浏览器。
