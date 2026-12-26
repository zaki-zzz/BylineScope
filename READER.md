# 在浏览器里读 PDF / Read a local PDF

[English](#english) · [署名证据](PROOF.md) · [表格复算](WALKTHROUGH.md) · [PDF.js 许可证](PDFJS-LICENSE.md)

解压完整下载包，双击 `index.html`。保留同目录的脚本。内置阅读器在第一次打开 PDF 时从本机加载。试读和本地材料处理可以断网完成。

## 先读一页虚构论文

1. 在「作者与论文」顶部点「试读虚构 PDF」。浏览器会实际打开虚构 PDF 字节。点 Ada Demo、Bo Example 和 Cy Fixture 所在的三行。点错了可再点一次或撤销末行。绿色框表示当前选中的文字行。
2. 检查名单里每行只有一个人，顺序与原文一致。点「查看署名证据」。前两位共享同等贡献声明，第三位有通讯声明。这个例子没有共同一作声明。
3. 选择一位作者的 PDF 标签，核对署名行、脚注、页码与标记。按需保存 PNG 和 JSON。若还要对照 LaTeX，先加入同一版本的声明再写笔记。改变材料会重置这一页的复核记录。

![点选三位虚构作者 / Selecting three fictional authors](byline-reader.png)

## 换成自己的论文

把一份文件拖到绿色阅读区，或点「打开 PDF」。本页显示文件首页。手动拆开一行里的多位作者，保留原文姓名的写法，核对上下标和机构编号。数字重合无法证明共享贡献。手动录入的同名作者会保留，身份仍需区分。

选入自己的文件后，阅读区会多出五个入口。确认后工具会替换目标页里的输入，目标页使用浏览器读取器。请先保存需要的结果。示例页只演示署名核对。也可以直接进入各个工具选择文件。

| 入口 | 处理范围 | 需要你核对的内容 |
| --- | --- | --- |
| [引文定位](CITE-MAP.md) | 正文编号和文末列表 | 在原件查看上下文和对应页 |
| [参考文献](REFERENCES.md) | 从文字层整理参考条目 | 查看作者、年份与 DOI。查询外部书目需启动服务并另行发起 |
| [图像 A](FIGURES.md) | 读取 A 组所选页，默认首页 | 在图像页选择 B 组，手动框选区域。记录引擎和像素摘要 |
| [中英对照 A](PARALLEL.md) | 将 PDF 置于 A 侧 | 可另选 B 侧材料。逐页核对段落和版本 |
| [简历对账](CV.md) | 提取简历中可读的文字 | 检查分栏和换行，再导入自己的书目进行比对 |

## 两种读取方式

- **双击网页**。选用完整文件夹里的 PDF.js、字符映射和标准字体。通过本机文件读取器处理 PDF。这些操作不需要账号、AI 或网络。删除阅读区原件只会清掉该区内容，其他工具和已加入证据包的快照仍保留各自的一份。关闭或刷新页面会丢失尚未保存的数据。
- **启动本机服务**。顶部阅读区仍用 PDF.js。支持选择引擎的工具默认用 Poppler，可在「本地 PDF」选择 PDF.js 后重新打开文件。选择只影响之后的读取。某种方式失败时，由你决定是否换引擎。读取公开论文、外部目录查询和主动选择的助手调用会联系相应服务。
- **论文表格复算**。需要本机服务与 [Poppler](PDF-TOOLS.md)，以便提取单元格位置并用相同流程重跑。两种引擎的文字分行和渲染像素可能不同。回放时请保留原件、引擎版本、导出报告及必要的截图。

## 限制

一次选择一个不超过 24 MiB 的 PDF。文字提取最多 160 页、合计 4 MiB。每页最多 4,096 行、524,288 个 UTF-16 单元。目标工具还有各自的输入限制。文字框估算自字体度量，读取顺序跟随 PDF 内容流，复杂分栏和旋转行可能需要手动纠正。过高的文字行可保留在文字中，截图可能无法定位。图像最长边为 1,800 像素。阅读器跳过交互批注。加密文件、特殊图像编码和缺失的字体可能导致失败或不完整显示。

没有文字层的扫描件仍可尝试查看原图，工具没有 OCR。请保留原件，截图和报告可能含姓名和邮箱。公开反馈请只用虚构材料。

## English

Extract the entire release and open `index.html` in a current desktop browser. Switch to **English navigation** and select **Try sample**. Click the names Ada Demo, Bo Example and Cy Fixture in printed order, then select **Check byline**. Each selected line adds one row. Select it again to undo it. Split shared lines manually and remove affiliation numbers before comparing. Inspect both the name and the original footnote. The first two fictional authors share a contribution note. Joint first authorship remains unknown.

**Open PDF** loads the first page of a local document. On your own files you can send the same file to citation mapping, reference extraction, the first image group, the first passage pane or CV matching. Confirming replaces the destination input using the browser reader. Save earlier work first. The built-in sample only demonstrates the byline path. The reader loads the bundled code, standard fonts and character maps locally. Lookup requests and calls to external assistants are separate operations.

**Engine choice.** The home reader uses PDF.js even when the loopback server is running. In the relevant tool tabs the server defaults to Poppler. Choose PDF.js in the PDF menu to change future local reads. There is no automatic retry using another engine. For arithmetic on PDF tables, start the local app and install [Poppler](PDF-TOOLS.md). Renderers can produce different pixels, line boundaries and coordinates. Retain the original file and use the same engine and release for replay.

**Coverage.** One file up to 24 MiB. Text extraction reads up to 160 pages and 4 MiB of text, with at most 4,096 lines and 524,288 UTF-16 code units per page. Individual tools may have smaller limits. Images use a maximum side of 1,800 pixels. Text positions follow the content stream and font metrics. Check complex columns, superscripts, rotation, clipped text and missing fonts against the original. Interactive annotations are skipped. Image-only scans have no selectable text. There is no OCR step. Password-protected or unusually encoded PDFs may be incomplete or fail. Removing a file in the reader leaves independent copies in other tools and saved snapshots. Refreshing clears unsaved work.

### Reproducing the browser tests

The reader reuses [Mozilla PDF.js](https://github.com/mozilla/pdf.js/releases/tag/v6.5.438) for decoding and rendering. [Upstream notices](PDFJS-LICENSE.md) cover the engine and related data. The additional code reconstructs line positions, maps selections to the local evidence tools and compares role annotations. It never compiles TeX.

- `python vendor_pdfjs.py --archive pdfjs-dist-6.5.438.tgz --check` verifies the pinned archive and compares both generated files. Omit `--archive` to download it. This maintainer step is optional.
- `python -B -m unittest test_browser_vendor` checks the bundled bytes, license text and fictional sample without contacting the registry.
- `node --test browser_line_checks.cjs pdf_role_checks.cjs proof_checks.cjs` covers the local coordinate and role rules.
- To run `node reader_smoke.cjs`, make `playwright-core@1.66.1` available to Node. The test uses an installed Edge on Windows or Chrome elsewhere. Set `BYLINE_BROWSER` to override the browser channel. For the browser engine on a running local server, pass the full loopback URL ending in a slash. The test disallows external requests and blocks POST requests. Only generated documents are used.
