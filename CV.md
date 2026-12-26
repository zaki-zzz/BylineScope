# 简历对账 / CV Diff

对照简历中的论文条目与一份指定的 BylineScope 书目。读者选择书目、查看证据并记录判断。工具不识别简历所有者身份，不能把未匹配当成论文不存在。

## 试用与实际操作

1. 打开「简历对账」，点「试用虚构简历」。示例甲在第二篇论文排第二，同时有明确共同一作说明。第三篇的简历写主会，虚构书目记录为 Workshop，还有一条收到的更正。两种情况分别提示背景与字段差异。
2. 用真实资料时，先在「作者与论文」核实档案，选择需要的范围，补齐署名、出版更新和可取得的原文注释。转到「简历对账」点「读取当前档案」，或选择以前导出的 **论文清单 JSON**。后者可离线使用。履历 JSON 与论文清单格式不同。书目是点击时的快照，补查后请重新读取。
3. 选 PDF 或 UTF-8 TXT，也可粘贴论文清单。直接打开 `index.html` 时，随包的 PDF.js 在浏览器中离线提取文字。运行本机服务时也可使用 [Poppler](PDF-TOOLS.md)。PDF 最多 24 MiB，读取前 160 页。程序不对图片做 OCR。逐行预览，删除非论文材料、修正换行、双栏和断裂的 DOI，确认一条记录只写一篇论文。最多 300 条，每条 2500 字符，全文最多 20 万字符。
4. 每条最好写明题名、DOI、自己的署名顺序、共一或通讯标注和明确的会议类别。例如「可折叠图书馆的最短路径，SODA，共同一作」。没有明示的字段可留空。只描述当事人自己的角色，避免把其他作者的角色抄在同行。
5. 在「书目证据与覆盖」查看来源和通知。可为每行写下具体差异、存疑或排除依据。退出、编辑或换书目前导出 JSON 或 CSV。JSON 保留候选和证据，CSV 按字段分行。导出包含所有参与对照的条目、预览行号和人工笔记。建议事先移除姓名之外的无关个人信息，在私有目录保存下载文件。

## 对照规则

- 匹配 DOI 时保留后缀中的括号，忽略大小写和引用末尾的常见标点。DOI 指向不同记录、同 DOI 多条、同题多个版本或关键字仅有部分重合时，列出最多 5 个候选供辨认。不同版本的 DOI 不自动合并。
- 没有 DOI 时，在指定清单内对照规范化的完整题名。短题名、翻译和 OCR 错字可能无法定位。可选题名的前缀只用于列出候选。遇到未识别的标题或格式，请手动调整。
- 支持常见中英文作者顺序和明确写出的 Main、Findings、Workshop、Demo、预印本标记。会议名本身不足以判定主会。未指定贡献角色时不比较该项。仅使用对照档案本人有明确来源的完整角色标注，排第二且共同一作与第一署名分别记录。
- 「已定位」表示定位到书目条目且无可比较陈述。「所查字段相符」仅指成功识别并参与对照的字段。「待核」包括覆盖不足和歧义。「字段有差异」仍需确认版本、时间和原文。收到的更新单列，勘误通知本身不会被当作收到更正的作品。
- 识别常见 Publications、发表论文等章节标题，也识别部分编号续行。无可识别章节时会逐行读取全部输入。页码来自预览中的 PDF 标记。PDF 哈希对应原始字节，手动编辑预览后会另标 edited。无需也不会将简历、笔记或上传的书目转发给外部服务。

## English

Open **简历对账 → 试用虚构简历** for six synthetic cases. Choose the currently open profile with **读取当前档案** or import a BylineScope publications JSON file (schema `works/1`). A profile export is a different format. Add a PDF, UTF-8 text or pasted publication lines. Open `index.html` directly to read searchable PDFs offline with the bundled PDF.js reader. The local app also supports [Poppler](PDF-TOOLS.md#english). PDFs are limited to 24 MiB and the first 160 pages. Leave one work per line and include the DOI or full title, the selected author's explicit position, contribution annotations and conference track if known.

Remove nonpublication text before comparing. Without a recognized heading every line can be processed. Confirm the profile and publication versions yourself. Ambiguous matches and missing evidence stay separate from field differences. A second author can be an explicit co-first author. A venue label without a track does not imply a main conference. The display of incoming notices depends on earlier checks in the catalog.

The comparison runs in the browser. Only the Poppler reader sends your PDF to the local service for extraction. No external matching, OCR or AI service receives the CV. Export CSV or JSON before editing the input or leaving the page. Reports include all comparison rows and manual notes. The PDF hash describes the original document even after preview edits. Keep reports private.
