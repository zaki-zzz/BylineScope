# BylineScope · 学者与论文观察台

**Who signed a paper, what changed across versions, and can a reader recompute a reported number?**

从一篇 PDF 出发，点选姓名查看原文脚注。也可以检索学者、机构、版本和出版公告。选中一个数字，导出别人能在自己电脑上重跑的复核包。

[Windows x64 便携版 / Portable ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.10.0/BylineScope-v0.10.0-windows-x64.zip) · [通用版与校验文件 / Other downloads](https://github.com/zaki-zzz/BylineScope/releases/tag/v0.10.0) · [English guide](#english) · [核查标准](INTEGRITY.md) · [批量输入](SCREEN.md) · [版本比较](VERSIONS.md) · [匿名背景核对](CONTEXT.md)

**[0.10 收到一份证据包，自己复核](REVIEW.md)**　完整解压通用版，双击 `index.html`。选「证据包 → 打开并独立复核 → 试用虚构示例」。2 和 6 为什么能算出 4.8？看完原表再点附录。独立写依据，和原意见或另一份回执逐项对照。

**[Review an evidence ZIP offline](REVIEW.md#english)**　Open `index.html` and choose **English navigation → Bundle → Open a received bundle → Try example**. Check the table against the appendix. Save your own decisions, compare with a second reader and download a report. No server or model is required.

![按原始权重复核虚构结果 / Check the original weights before comparing decisions](byline-receive.png)

**[全球机构与实验室](ATLAS.md)**　解压后双击 `index.html`，点「全球机构与实验室」。检索 149,903 家机构，点名称查看上下级和中英文别名，选中多家导出 CSV 或 JSON。中国可按 34 个地区筛选，香港、澳门、台湾各有独立入口。机构目录覆盖各学科，查关联署名需单独启动本机服务。

**[Global institutions](ATLAS.md#english)**　Open `index.html` and choose **English navigation → Global institutions**. Find a lab, follow a parent link and export your shortlist. Search and export work offline. The registry covers all disciplines.

![离线浏览机构与上下级关系 / Browse an institution and follow a parent link offline.](byline-atlas.png)

![在浏览器中点选虚构论文首页的三位作者 / Select a byline directly on the first page.](byline-reader.png)

**[直接打开 PDF](READER.md)**　解压整个文件夹，双击 `index.html`，点「试读虚构 PDF」。按顺序点选首页的三位作者，再点「查看署名证据」。无需联网或安装额外组件。换成自己的文件可继续提取引文、整理参考文献、对照图片和段落、读取简历。

**[Open a PDF offline](READER.md#english)**　Extract the full ZIP. Open `index.html`, switch to **English navigation** and select **Try sample**. Click all three names in order, then **Check byline**. The browser reads the actual sample file locally.

| 你要做什么 / Task | 从哪里开始 / Start here | 联网情况 / Network |
| --- | --- | --- |
| 先试用 / Try the examples | 解压后双击 `index.html`，点「试读虚构 PDF」。Select **English navigation → Try sample**. | 可离线 / Offline |
| 收到证据包 / Received ZIP | 打开 `index.html#receive`。Check files, take notes, compare sheets. | 可离线 / Offline |
| 机构目录 / Institutions | 点「全球机构与实验室」或直接打开 `index.html#institutions`。Choose **Global institutions**. | 可离线 / Offline |
| 本地 PDF / Local PDF | 点「打开 PDF」或拖到绿色区域。Choose **Open PDF** or drop a file onto the green area. | 可离线 / Offline |
| 论文表格复算 / PDF arithmetic | 启动本机服务，装好 [Poppler](PDF-TOOLS.md)。Start the local app with Poppler installed. | 安装后可离线 / Offline after setup |
| 查公开记录 / Look up records | 运行 `start.cmd` 或 `sh start.sh`，按需查作者或文献。Start the local app and choose a lookup. | 会向数据源发送查询 / Queries reach external services |
| 复查结果 / Review findings | 展开原文，保存笔记和[本机证据包](BUNDLE.md)。Inspect the source and save notes and a local bundle. | 可离线 / Offline |

**自己选材料，自己复核，自己保管。** 项目维护者接收[软件问题和功能建议](https://github.com/zaki-zzz/BylineScope/issues/new/choose)。请用虚构输入复现问题。Keep case materials and judgments on your own device. Use fictional inputs for public bug reports.

![虚构论文中，排第二的示例甲同时有共同一作标注。Synthetic second author with an explicit co-first note.](byline-example.png)

## 0.7 点开署名，看到对应的脚注

打开「[署名证据](PROOF.md) → 试用虚构论文」。点第二位作者的 PDF 标签，查看姓名和两人共用的星号脚注。切到 LaTeX，查看这条声明在哪一行被复用。两份材料都写了同等贡献，是否共同一作仍需另找明确说明。

![从署名到声明，两块裁自同一虚构 PDF 首页的高亮选区。Two highlighted crops from a fictional PDF.](byline-proof.png)

- **核对来源**。从论文列表带入已经查到的 JATS 或 OpenAlex 记录，也可以直接打开自己的文件。重名、未匹配的脚注和不同的通讯名单会分别提示。
- **带走证据**。选中一条依据，保存截图、复核意见和 JSON。在相同材料上重跑后可载入笔记。示例和 TeX 解析可离线运行。打开本地 PDF 可选浏览器引擎。

## 0.6 隐藏数值，让助手先选公式

**第一次运行可以完全离线。** 启动本机服务，装好 [Poppler](PDF-TOOLS.md)，选「论文复算 → 运行离线自测」。解压得到的 ZIP，打开 `index.html`，查看虚构原件、复算记录、舍入范围图和替换文件后的结果。也可运行 [命令行自测](WALKTHROUGH.md)。

- **[预览盲选任务](BLIND.md)**。点「试算虚构论文 → 预览任务」。上方保留本机原文，绿色区域只显示助手将看到的结构。点「试用预设回复」即可离线走完整个流程。
- **[用自己的助手](CLI-SETUP.md)**。预览后可选择一个已登录的命令行工具。只有点击「发送结构并复算」才调用所选服务。无 CLI 时，点「文件交接」导出任务，手动导入回复。Codex 已在虚构表格上实测，Claude Code 和 Antigravity CLI 目前用模拟进程测试。
- **[核对原件](BLIND-METHOD.md)**。模型只提议坐标与操作，具体计算由本机完成。下载复核包后可对同一份 PDF 重新检查提案与结果。等权和加权可能给出不同结论，需核对原表条件。

![隐藏数值后的表头与坐标，及本机计算结果。Masked rows above an independently calculated result.](blind-example.png)

## 从一句话回到原始材料

**下载后自己跑。** 直接打开 `index.html`，点「中英对照 → 试用虚构论文」。这组材料展示了两个需要分开处理的问题。28 毫秒和 0.028 秒可以直接换算。同一段实验描述里的 91.4% 与 91.1% 则值得对照原表。可在标记旁展开前后段落，写笔记并导出。

- [中英对照](PARALLEL.md)支持粘贴、TXT 和本机 PDF 文字层。按中英术语、单位、标识符和专名找候选，按页和行定位。另可[自选本机语义模型](SEMANTIC.md)，在本机 CPU 比对或导入离线计算结果。
- [引文定位](CITE-MAP.md)将正文中的 `[1, 3–5]` 展开，回到文末条目。可回看双方原句、查看重复和未定位编号，附上之前导出的参考文献查询结果。
- **材料由使用者保管。** 两个工具都能断网试用。请勿在 GitHub 上传待查论文、个人简历、名单或未公开的核查笔记。报告和证据包含原文，分享前自行检查。

![中英虚构段落与数值定位。Synthetic passages and reported values.](parallel-example.png)

## 更多虚构案例

打开 `index.html`，下列案例直接在浏览器运行。无需上传文件或登录模型服务。

- **[跨论文图像对照](FIGURES.md)**　点「图像对照 → 试用虚构图表」。B1 翻转并缩小原图，B2 沿用坐标轴并替换数据。在两对结果间切换，试试差值放大。一次最多比较 8 × 8 对，可按单对 JSON 找回原件上的选区和计算结果。
- **[指标核对](METRICS.md)**　同一正类的 P、R、F1 能否同时成立？每批最多 120 行，保留原表精度，可补 TP、FP、FN 对照。仅有宏平均或多次实验均值时，查看为什么应跳过换算。
- **[基线对照](BASELINES.md)**　在「指标核对」页展开「基线对照」。填写两张表的数据版本、评测条件和引用关系，区分直接转引、重新运行和无法比较。三项结果都可以加入证据包。

![同一虚构图表的水平翻转和缩小版本。A synthetic chart and a mirrored, resized copy.](figure-example.png)

## 开始使用

- **[Windows x64 便携版](WINDOWS.md)**　解压到新的英文路径，双击 `start.cmd`。内置 Python，无需安装或管理员权限。需要 PDF 表格复算时可以双击 [install-pdf.cmd](PDF-TOOLS.md) 选装 Poppler，装好后重启工具。
- **[本机证据包](BUNDLE.md)**　直接打开 `index.html`，试用「证据包 → 加入虚构示例」。在其他页面点「加入证据包」收集结果。写明依据后将 ZIP 和 SHA-256 分开保存。全程可断网操作。摘要用来核对文件是否一致。
- **独立核验**　使用项目内的 `verify_bundle.py` 检查归档和逐项清单。便携版可在解压目录运行 `.\runtime\python.exe -B verify_bundle.py "记录.zip"`。复核材料由使用者自行保存和分享。

## 更多工具

- **[简历对账](CV.md)**　把本机 PDF、TXT 或粘贴的论文条目，与当前档案或以前导出的 `works/1` 清单逐行对照。导出时保留定位依据、字段差异、出版通知及人工笔记。
- **[参考文献](REFERENCES.md)**　从文末或表格提取草稿，逐行校正后再查 Crossref。网页每批 12 条，命令行最多 120 条。默认只提交 DOI，只有明确勾选时才查缺少 DOI 的题名。姓名与年份在本机对照。
- **[论文仓库](ARTIFACTS.md)**　填写单个 GitHub 或 Hugging Face 仓库首页和可选录用日，查看公开状态与时间线。不会下载源码或执行脚本。

三处均有虚构示例。没有安装 Python 时，直接打开 index.html 可试用简历匹配和仓库示例，参考文献页显示精简示例。

## 三分钟试用

1. 解压 ZIP。直接打开 **index.html**，点击 **试用虚构示例**，筛选「排第二」。看一位作者怎样同时排在第二位、具有共同一作标注，再试试导出 JSON。版本比对和批量核对页也有离线示例。
2. **通用版**完整功能需要 Python 3.11+，无需 pip。Windows x64 便携版已内置解释器。Windows 双击 **start.cmd**，macOS 或 Linux 在解压目录运行 `sh start.sh`。也可用 `python3 -B -X utf8 serve.py`。程序在本机随机端口打开浏览器，按 Ctrl+C 退出。空闲约一小时后服务自动关闭。
3. 如需 PDF 表格复算或在线首页提取，安装 [Poppler](https://poppler.freedesktop.org/) 并确认命令行能运行 `pdftotext -v` 和 `pdftoppm -v`，然后重启工具。论文复算需要文字层。扫描件可以试用「仅看 PDF 首页」，不做 OCR。
4. 打开 **论文复算 → 试算虚构论文 → 本机复算**。Glider 行的两个数是 2.0 和 6.0，等权均值为 4.0，表中故意填了 4.8。对照取数坐标、算式和舍入区间。再试第 1 页的 4.0，观察另一行的结果。
5. 下载 **示例 PDF** 和 **离线复核包**。在复核包解压目录执行下方命令。Windows 可用 `py -3` 代替 `python3`。输出 `REPLAY MATCH` 表示同一份 PDF、取数位置与计算结果重现成功。表中报告值仍可与复算值不同。

```sh
python3 -B recheck.py /path/to/synthetic-flight.pdf
```

## 从哪里开始

| 入口 | 可以做什么 | 读结果时注意 |
| --- | --- | --- |
| 作者与论文 | 中文名、英文署名、DBLP PID 或 ORCID 检索。对照公开履历、照片来源、同名候选和代表作 | 机构标签可能来自过去的署名。按被引次数或年均被引定位论文，受来源覆盖限制 |
| 按地区浏览 | 按机构所在国家筛选，中国细分省级地区并提供中国香港、中国澳门、中国台湾快捷入口 | 地点仅表示机构位置。全球目录来自固定版本，未包含全球所有研究者 |
| 研究院与企业实验室 | 用 ROR 搜索教育、研究、企业等单位，按 DBLP 的机构标识找关联署名 | FAIR 从 Meta 母机构查起。母机构记录无法证明具体团队归属 |
| 署名与角色 | 第一、第二、第三及后续作者，独著、同等贡献、共一、通讯等。可按页补齐或按选中范围分批查 | 仅在身份和位置足够明确时突出本人标注。末位不默认通讯，等贡献不默认共一。STOC、FOCS、SODA、CRYPTO 显示字母序提醒 |
| 版本比对 | arXiv v1 对指定版本或最新版，另填出版 DOI 可与 Crossref 单独对照 | 变体、重名、顺序和增减分开显示。Main、Findings、Workshop、Demo 基于显式名称或部分 DOI 规则，缺失时保持未知 |
| 批量核对 | 输入 PID 或 DOI 清单，查看作品收到的更新、公告指向的作品和来源。导出 JSON、作品 CSV、更新 CSV | 网页每次最多 8 个作品位置。命令行最多 200 行输入。PubPeer 提供逐篇搜索入口，未抓取评论 |
| 复算与标注 | 对照原文、记录问题与后续状态，导出 CSV、JSON、BibTeX、RIS 或复现任务 | BibTeX/RIS 每批最多 8 篇。标注保留在当前页面，刷新前导出 JSON。恢复时需打开同一档案 |
| 匿名背景核对 | 命令行使用自备的域名清单和指定观察期的匿名合作记录 | 只显示给定范围内的背景事实。缺失覆盖单列，不能由此推断动机 |

### 署名证据怎样读

- **原文**。有可访问 PDF 时点署名位次查看首页。点「对照署名证据」可进一步追踪显式声明和同版源码。出版版本、脚注符号和共同贡献含义由读者核实。公开全文 JATS 注释经 Europe PMC 按 DOI 查找，覆盖有限。
- **目录和聚合记录**。DBLP 提供作者次序，OpenAlex 提供明确的通讯标志。来源缺失、记录不完整和位置冲突分开处理。两个来源都有通讯标注却列出不同位置时，保留双方信息，暂停归入本人筛选。
- **未查到**。指本次查询没有取得相应记录。导出前按需补查所选范围，逐篇查看来源与覆盖。更正、撤稿、复算差异与正式调查结论分别处理。工具不生成个人诚信排名。

### 数据留在哪里

浏览器和 Python 服务只在 127.0.0.1 通信。打开示例无需第三方请求。联网查询会按功能向对应数据源发送查询词、公开标识或作品链接，相关服务可以记录这些请求。浏览器可能从 Wikimedia 读取照片。使用者在自己的设备上选择材料、核对原文和保存结果。项目不接收报告、不发送投诉、不运行论文仓库代码。

- 目录首次查询会将 [CSRankings 原始文件](https://github.com/emeryberger/CSrankings/tree/4fae02d68b6920c62626173bb98c5dbf226749b5) 校验后缓存到 `.faculty-source/`。来源为 Emery Berger 等，适用 [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)。仓库不分发该名录。其他元数据和原文各有其使用条件。
- 本地文件可直接在浏览器读取，也可以交给本机服务和 Poppler，单文件最多 24 MiB，表格读取前 160 页。点「关闭并清除」释放当前文档。报告、个人标注、下载内容及第三方资料请保存在私有目录。
- 旧版公开 PDF 的 Codex 按钮会向模型发送有限的候选数字、表头词和坐标。盲选入口仅在点击发送后提供结构、固定提示、坐标和可关联的任务编号。两种路径都可能消耗额度。使用者也可单独导出 Codex、Claude Code 或 Antigravity 任务文件，手动检查后自行使用。
- 保存的 SHA-256 用于匹配文件字节，无法证明首次出现的时间或数据真实性。复跑时建议用相同版本的 Poppler。切勿直接执行来历未知的复核脚本。

## English

BylineScope is a locally run tool for exploring computer science publications. The interface uses Chinese with English navigation and selected bilingual workflows. The sample authors, correction links and example PDF are fictional. No research account, paid API or AI model is required for the walkthrough.

**[Independent review](REVIEW.md#english).** Check a received bundle without Python. Write your own notes and compare two reviews bound to the original ZIP. For optional assistance, choose a passage and export a numbered excerpt. Import your own assistant’s response to locate its exact quotes. The application sends no requests in this workflow.

**[Institution explorer](ATLAS.md#english).** Search the 149,903 active organizations in the bundled ROR snapshot. Try **MSR Asia** or **Inria** and follow a relationship. Compare up to 50 entries and export with identifiers and attribution. Wikidata supplies additional Chinese search labels. For author links, start the local service and select **Find bylines**.

**Byline evidence.** Try **Byline evidence → Demo** offline. Click an author's PDF label to inspect the highlighted byline and footnote together. Switch to LaTeX to follow a shared note, compare explicit labels with available JATS or OpenAlex metadata, then save a PNG or export your notes. The [bilingual walkthrough](PROOF.md#english) explains how to reopen the same materials and restore the review.

**PDF arithmetic.** With the local server running and Poppler installed, choose **PDF arithmetic → Download test ZIP**. Extract it and open `index.html` to inspect the synthetic experiment, rounding intervals and rejection of a changed PDF. [CLI walkthrough](WALKTHROUGH.md#english).

For an interactive test choose **试算虚构论文 → Preview → No AI call**. [Inspect the masked layout](BLIND.md#english) before asking a single assistant for a formula and coordinates. Recompute on the original and export a replay ZIP. The Codex CLI has been exercised with synthetic inputs. Claude Code and Antigravity CLI adapters have subprocess simulations only. [CLI setup](CLI-SETUP.md#english).

**Passages and citations.** Open `index.html` and choose **English navigation → Chinese ↔ English → Try examples**. [Compare two passages](PARALLEL.md#english) by terms, identifiers and quantities. Read highlighted values in context, then record observations. [Follow numbered citations](CITE-MAP.md#walkthrough) from text to bibliography and back. Both tools work offline with synthetic examples. Optional [on-device semantic retrieval](SEMANTIC.md) needs a separate Python environment and a pinned encoder. The app provides English navigation, guidance and a bilingual passage comparison. Some other forms remain in Chinese. Keep source material and findings on your machine.

**Other local tools.** [Compare two sets of images or PDF pages](FIGURES.md#english), align selected panels and replay one pair against the original files. [Check precision, recall and F1](METRICS.md#english) using exact fractions and reported precision, or [compare a quoted baseline](BASELINES.md#english) after recording experimental conditions. All three include offline examples. Figure thresholds have only been tested on synthetic data.

**Windows x64.** [Download the portable ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.10.0/BylineScope-v0.10.0-windows-x64.zip), extract to a new directory and open `start.cmd`. Python is included. Use [install-pdf.cmd](PDF-TOOLS.md) to optionally download the pinned Windows Poppler build, then restart. [Portable setup](WINDOWS.md).

**Local evidence bundles.** Open **证据包 → 加入虚构示例**, or use **加入证据包** on a result page. Review the selected snapshots and save a report ZIP and its SHA-256 separately. No account or server is needed for packaging. Use the [offline verifier](BUNDLE.md#english) from a trusted distribution to check individual files and the archive digest.

**More tools.** Match a CV to a local publications export, compare reference fields against Crossref and inspect public repository dates. Each workflow includes a synthetic walkthrough. See [CV Diff](CV.md#english), [reference checks](REFERENCES.md) and [artifact links](ARTIFACTS.md#english). Only checked identifiers and opt-in title searches leave the local reference workflow. CV text stays on the user's machine.

**Try it.** Extract the ZIP and open `index.html`. Select **试用虚构示例** (sample profile) and filter by **排第二** (second author). The example shows an explicit co-first note alongside author order. For live lookup and PDF tools in the generic package, install Python 3.11 or newer and double-click `start.cmd` on Windows or run `sh start.sh` on macOS/Linux. Stop the loopback server with Ctrl+C.

**Reproduce one number.** Put Poppler's `pdftotext` and `pdftoppm` on PATH. Select **论文复算 → 试算虚构论文 → 本机复算**. The Glider row deliberately reports 4.8 for two values averaging 4.0. Download the sample PDF and the replay ZIP. Extract the ZIP and run `python3 -B recheck.py /path/to/synthetic-flight.pdf`. The receipt binds the calculation to the PDF bytes and cell positions. A successful replay confirms the calculation only.

**Explore sources.** Search for people, institutions, tracks or works. DBLP provides author order. OpenAlex correspondence flags and explicit JATS annotations remain distinguishable. Equal contribution and co-first authorship are separate. Look up a version pair against arXiv, optionally supplying a Crossref DOI. Check the direction of correction links before reading a notice. PubPeer links open a manual search. See [versions](VERSIONS.md), [batch mode](SCREEN.md) and [anonymous context notes](CONTEXT.md).

**Data handling.** Live services receive relevant search terms and identifiers. The optional region directory caches pinned CSRankings source files locally. Local PDFs stay on the user's machine. The original public-PDF Codex actions can include candidate values. Blind selection shares a derived ticket and the masked layout only on explicit send. Your selected CLI can contact its provider and consume quota. A task file can be handed off manually. Keep your lists, PDFs and reports private. The software makes no finding about individual intent or responsibility.

## 本机测试 / Local checks

Windows 可以用 `py -3 -B -X utf8 check_setup.py` 查看实际使用的 PDF 工具路径并试读虚构论文。若能找到命令却无法试读，检查 PATH 是否优先选中了其他同名工具。macOS 和 Linux 请用下方命令。运行 `check_setup.py --require-pdf` 可在 PDF 部件不完整时返回非零退出码。

Check which PDF utilities are actually on PATH and test them against the sample before opening a research document. Add `--require-pdf` to fail if PDF support is incomplete.

```sh
python3 -B -X utf8 check_setup.py
python3 -B -X utf8 -m unittest discover
python3 -B -X utf8 screen.py --demo --out demo-run
python3 -B -X utf8 context_notes.py --demo
python3 -B -X utf8 reference_check.py --demo
python3 -B -X utf8 walkthrough.py --out sample-results
```

For developers with Node.js 20+, run `node --test role_checks.cjs cv_checks.cjs bundle_checks.cjs figure_checks.cjs figure_input_checks.cjs metric_checks.cjs baseline_checks.cjs parallel_checks.cjs parallel_docs_checks.cjs cite_map_checks.cjs tex_role_checks.cjs pdf_role_checks.cjs role_clip_checks.cjs proof_checks.cjs browser_line_checks.cjs atlas_query_checks.cjs atlas_list_checks.cjs atlas_snapshot_checks.cjs received_bag_checks.cjs second_review_checks.cjs reader_task_checks.cjs` to test the offline modules and interoperability with the Python verifier. Set `BYLINE_PYTHON` if Python is not on PATH. Use a new output directory for each batch. Tests use synthetic records, mocked upstream responses and a loopback server. Without Poppler, rendering and extraction tests that require it are skipped. Network availability, rate limits and missing metadata can affect real queries.

## 数据源和相关项目 / Sources and prior work

[Institution sources, licenses and checksums / 机构数据来源、许可和校验](ATLAS.md)

[DBLP](https://dblp.org/) · [ROR](https://ror.org/) · [ORCID](https://orcid.org/) · [Wikidata](https://www.wikidata.org/) · [OpenAlex](https://openalex.org/) · [Crossref updates](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) · [Europe PMC](https://europepmc.org/) · [arXiv](https://arxiv.org/) · [CSRankings](https://github.com/emeryberger/CSrankings)

[comparxiv](https://github.com/temken/comparxiv) compares manuscript versions. [RWCheck](https://github.com/khan-lab/rwcheck) and [Retraction Radar](https://github.com/HelenoPaiva/Retraction-Radar) address retraction checks. BylineScope connects author order, contribution notes, update direction and a portable arithmetic replay in one local workflow.

[paper-fact-check](https://github.com/Biajin-PKU/paper-fact-check) provides automated paper checks. BylineScope offers an additional workflow that withholds table values while the assistant selects cells. Users can replay the proposal offline against the original PDF.
