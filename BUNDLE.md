# 本机证据包 / Local evidence bundle

**[收到 ZIP 的读者](REVIEW.md)**　点「打开并独立复核」即可在浏览器内核对包内清单、材料和报告，保留自己的回执，并对照第二份意见。原包不会被改写。

## 两分钟试用

1. 直接打开 `index.html`。进入「证据包」，点「加入虚构示例」，展开「查看材料内容」。这里记录的 Glider 行报告值是 4.8，2 和 6 的等权均值是 4.0。
2. 到「论文仓库」点「查看离线示例」和「加入证据包」。现在有两份材料。在第一份填上原文位置和人工意见。如果把状态改为「已确认该项事实」「存疑」或「已排除该项疑点」，请简述核对依据。
3. 点「导出证据包 ZIP」，再点「保存 SHA-256」。把 ZIP 和摘要分开保管。每次打包都会记录本机时间，同样的材料也可能得到不同的 ZIP 摘要。
4. 另开一页，打开「收到他人的 ZIP？」。选择 ZIP 并粘贴独立保存的 64 位摘要。改动任一位重新比对，结果应变为不一致。要检查包内文件，可选择「打开并独立复核」或运行下方命令。

### 能收进来什么

[署名证据](PROOF.md)的 JSON 包含姓名、来源、原文片段和当时的笔记。若需要截图或 PDF，另行选择已获准分享的文件。Byline evidence snapshots include names, source excerpts and notes. Attach permitted clips and PDFs separately.

- 论文清单、署名证据、版本比对、批量核对、简历对账、参考文献、论文仓库、定点表格复算、图像对照、指标核对、基线对照、引文定位和中英对照都有「加入证据包」。只保存按下按钮那一刻的结构化结果，包括当时的标注、来源和可用的计算依据。修改原记录后应移除旧快照再加入，或在两份材料上标明版本。加入的快照独立保留到从证据包移除、清空或刷新页面。
- 需要原始材料时，自己选择可分享的 PDF、局部截图、JSON、TXT、CSV、Markdown、BibTeX、RIS 或离线复算 ZIP。表格结果包含 PDF 摘要和取数位置。要重新计算，另附同一份可分享的 PDF 与「下载离线复核包」的 ZIP，或让复核人自行从来源取得 PDF。普通证据包不包含自动运行的脚本。
- 每包最多 24 项，合计最多 64 MiB。原始文件按字节保存，文件名改为数字序号，扩展名保留。**文件内文、元数据、截图、笔记和嵌套压缩包仍可能暴露个人信息**。请先脱敏。证据包没有加密。操作只发生在当前页面，工具不接收报告。
- 内置示例有标记。外部文件不一定可识别，请自行标记混入的示例。人工状态仅针对描述的具体记录。程序没有验证身份、首发日期、主观动机或学术责任。

### 可以独立核对什么

从可信的 BylineScope 发布包打开终端，使用随工具提供的核验器。将示例路径换成自己的文件，摘要参数替换为从独立可信渠道得到的 64 位 SHA-256。没有独立摘要时去掉整个 `--sha256` 参数及其值，只能检查包内一致性。

```powershell
.\runtime\python.exe -B -X utf8 verify_bundle.py "C:\reviews\byline-example.zip" --sha256 HEX
```

```sh
python3 -B -X utf8 verify_bundle.py ./byline-example.zip --sha256 HEX
```

`BUNDLE OK` 表示所做的文件比对通过。核验器只读取 ZIP，不解压、不联网、不运行附件。它会拒绝缺项、额外文件、重复路径、摘要错误或材料索引不符。只接受此工具生成的子集，重新压缩或改变顶层目录后请重新导出。即使所有摘要匹配，仍需查阅原件与来源。包和摘要一起被替换时，仅凭包内材料无法发现替换。

图像对照支持单对或逐对结果归档。另存单对 JSON 后，可按[图像回放说明](FIGURES.md)从同一份原件重新框选并计算。图片和 PDF 需要自行保存。指标与基线报告保留原始输入、单位和计算口径。

[引文定位](CITE-MAP.md)会附上被定位的原句与文末条目。[中英对照](PARALLEL.md)包括所有候选段落、位置、摘要和笔记。分享前检查引用权限和个人信息。

## English

**[Receiving a ZIP](REVIEW.md#english).** Choose **Open a received bundle**. Check the manifests and report in your browser, save an independent review and compare decisions. The ZIP stays unchanged.

[Citation maps](CITE-MAP.md) contain excerpts and reference entries. [Passage comparisons](PARALLEL.md) include candidate text, locations, digests and notes. Review each attachment before sharing.

Open **证据包** and try **加入虚构示例**. On a results page, **加入证据包** takes a snapshot. **从本机添加** attaches files, **移除** removes one item, **清空材料** clears the collection. Decisions need an explanation. **导出证据包 ZIP** saves the archive. Save the SHA-256 receipt separately. Refreshing the page clears this collection. No upload, account or Python installation is needed to create a bundle.

This is an unencrypted collection. Review the content and file metadata before adding anything. Original filenames are replaced with numbers, but private data inside files remains intact. Sample flags can be incomplete on imported files. No files are fetched automatically. For a numerical replay, separately attach the replay ZIP and arrange access to the same PDF. Inspect the source of any scripts before running them.

Use a trusted copy of `verify_bundle.py` as shown above. Supply the expected digest from an independent channel, or omit the entire option to check only internal consistency. Changes to the entire ZIP and its companion receipt cannot be detected without an independent reference. Passing checks establish byte agreement only. Timestamps come from the user's device.

### Format and dependencies

The ZIP contains a complete [BagIt 1.0](https://www.rfc-editor.org/rfc/rfc8493.html) directory at the root. `bagit.txt`, `bag-info.txt`, `manifest-sha256.txt` and `tagmanifest-sha256.txt` accompany `data/report.txt`, `data/review.json` and `data/items/NNN.ext`. The report uses schema `bylinescope-bag/1`. Each row links its path, SHA-256 and byte count to the capture time, provenance category, optional source locator, decision and note. The ZIP uses stored entries. For independent format checks on a trusted, extracted example, use [bagit-python](https://github.com/LibraryOfCongress/bagit-python). This checks BagIt structure and file fixity, without interpreting our review schema.

The browser uses Web Crypto and [fflate](https://github.com/101arrowz/fflate) 0.8.4 for ZIP output. The unmodified browser build is included locally as `fflate.min.js` with the [MIT notice](fflate-LICENSE.md). It comes from `package/umd/index.js` in the fflate 0.8.4 npm distribution. SHA-256 of that JavaScript file is `f1207c7b7730d0138d47f46498c8fcfbf55dcfd0a9c76aeafa3c9c1d8b0abc60`.
