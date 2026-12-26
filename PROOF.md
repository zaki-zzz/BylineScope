# 署名证据 / Byline evidence

[English](#english) · [PDF](PDF-ROLES.md) · [LaTeX](TEX-ROLES.md) · [截图 / Crops](ROLE-CLIPS.md)

## 两分钟读懂一条脚注

解压后打开 `index.html`，点「署名证据 → 试用虚构论文」。这个示例已包含首页图和对应的文字行，可以断网运行。

1. 示例有三人、六条角色依据。点第二位 Bo Example 的 PDF 标签。绿色区域是姓名旁的星号，下面是共用星号的同等贡献声明。展开「查看完整首页」可核对上下文。行号从 1 起算，取决于文字提取顺序。
2. 切到同一人的 LaTeX 标签。第 3 行声明姓名，第 4 行的标记复用第 2 行的说明。三行都可以在选区里看到。第三位 Cy Fixture 另有通讯声明。两个来源都提到同等贡献，共同一作仍然未知。
3. 为一条依据选择「文字支持」「仍有疑问」或「关联有误」，补一条理由并导出 JSON。选择「清空」，重开示例，点「核对报告并载入笔记」导入刚才的文件。把任意姓名改掉再对照，旧报告就不能直接载入。

![虚构的署名和声明原图 / Synthetic byline and statement](byline-proof.png)

## 在自己的电脑上使用

- **从论文列表开始**。在「作者与论文」里取得完整署名和需要的公开注释后，点该文「对照署名证据」。只带入此刻已经查到的资料。公开目录和读取公开首页会向相应服务发送请求。更换论文前先导出笔记。
- **从文件开始**。填写题名、版本或 DOI。按 PDF 的原始顺序每行写一个完整姓名，保留缩写和标点。可用[浏览器阅读器](READER.md)或本机服务加 [Poppler](PDF-TOOLS.md) 打开本地 PDF，最大 24 MiB。没有可用文字层时请查看整页，工具没有 OCR。
- **从源文件开始**。粘贴同版本的署名声明或选 UTF-8 的 TeX 文件。留空名单可使用成功解析的源码顺序。文件最多 2 MiB，解析最多 524,288 个 UTF-16 单元。直接打开网页即可运行，脚本不编译、不展开自定义宏、不读取其他文件。
- **点击对照署名**。切换彩色标签或下拉列表。先检查「来源与提取范围」。标明「待关联」的声明仍可查看。查到姓名但缺少独立署名行时两块图会重复同一行，并明确标出。PDF 页面的行与 TeX 源文件的行分别编号。

## 读懂对照结果

| 位置 | 规则 |
| --- | --- |
| 署名顺序 | 只代表名单中的位置。可能按字母排序时保留列表提示。遇到重名、位置不符和不完整来源时分开检查。 |
| 证据来源 | PDF 和作者提交的 LaTeX 属于原始材料，缺少出版版本信息时需确认两者是否同版。JATS 提供全文注释，OpenAlex 提供聚合元数据。保留各自的声明，不能按层级覆盖。 |
| 名单差异 | 比较同一种角色里可用且非空的不同来源。共同通讯也纳入通讯位置集合。共同一作与同等贡献分别处理。没有记录或仍有未关联的同类脚注时，该来源不参加对应集合的异同判断。计数单位是有差异的角色类别。 |
| 人工记录 | 逐条记录对原文的理解。输入改动会清掉当前结果和笔记。先导出，或在更新材料前加入[本机证据包](BUNDLE.md)。 |

JSON 格式为 `authorship/1`。保留署名、角色、原文片段、可用的行号和来源、输入摘要及人工笔记。复核时需要重新载入相同材料并运行对照，再按结构比对事实与记录编号。更换文件、来源方式、题名、版本、文字行布局或识别结果均可能使旧报告不再匹配。摘要不能验证原作者身份或证明笔记未被修改。需要保留原件或 PNG 时另行保存。截图、原文和笔记可能含姓名、邮箱等信息。请自行保管，不要上传真实材料到公开问题区。

## English

Open `index.html` and select **English navigation → Byline evidence → Demo**. All three fictional names have evidence from both a PDF and LaTeX. Six entries describe three people. Choose Bo Example's PDF label to see the shared asterisk and its note. Switch to LaTeX to see the declaration and the referenced note. The two authors share an equal-contribution statement. Joint first authorship remains unspecified. Cy Fixture has a separate correspondence note.

**Bring your own sources.** Start with a work in Authors and choose 对照署名证据, or enter names in printed order, one per line. Compare the same edition throughout. Pasted or uploaded UTF-8 TeX can supply the roster if left blank. Parsing stays in the browser without compiling or following includes. Read local PDFs up to 24 MiB in the [browser reader](READER.md#english) or start the local server with [Poppler](PDF-TOOLS.md). A scanned page may need manual inspection. Public lookups and public PDF retrieval contact the source services. The bundled demo works offline.

**Inspect coverage first.** The page presents first-page crops, static source declarations, JATS annotations and OpenAlex flags separately. Matching uses unique normalized names and checks catalog positions and TeX order. Compare only usable, nonempty lists for the same role. A missing list or an unresolved note cannot establish disagreement. Joint corresponding authors participate in the correspondence comparison. Author position alone says nothing about contribution. A difference counts one role category and calls for checking the source version.

**Save before editing.** Record your reading per entry, then save JSON or add a snapshot to the local bundle. Reopen the same inputs, compare, then choose Restore to recover notes after the facts and entry numbers match. A different parser layout, title, input method or annotation can prevent a match. Digests cannot authenticate a person or the review notes. Save permitted PNGs and originals separately. Excerpts and screenshots may include other names or addresses. Keep actual cases local.

## 方法与已有工作 / Design references

- [GROBID PDF coordinates](https://github.com/grobidOrg/grobid/blob/master/doc/Coordinates-in-PDF.md) 提供通用的版面定位思路。本工具使用相同引擎生成文字框和渲染图，用户可以从角色标签同时回看署名行和声明行。GROBID is a reference for document coordinates. BylineScope uses PDF.js or Poppler for both coordinates and rendering.
- [JATS equal-contrib](https://jats.nlm.nih.gov/publishing/tag-library/1.3d2/attribute/equal-contrib.html) 与 [acmart author notes](https://mirrors.ibiblio.org/CTAN/macros/latex/contrib/acmart/acmart.pdf#page=13) 提供贡献字段和脚注语法的参考。The comparison keeps literal contribution labels separate from byline order.
