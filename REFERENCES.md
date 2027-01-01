# 核对参考文献 / Reference checks

[核对 PDF 链接目标](DESTINATIONS.md#中文) · [Compare printed text with the embedded DOI](DESTINATIONS.md)

[从待核行打开 PDF 原页](PRINTED.md#中文) · [Inspect a held reference on its original page](PRINTED.md)

检查每一行引用和 Crossref 返回的记录在哪些字段上相符、不同或缺少信息。结果保留原始行号、规范化后的输入、实际比对字段及来源链接。题名检索只列候选。作者匹配只比较署名文本，不确认人的身份。

## 从 PDF 离线提取

直接打开 `index.html`，进入「参考文献」，选择带文字层的 PDF。随包的 PDF.js 可离线读取不超过 24 MiB 文件的前 160 页。运行本机服务时也可使用 [Poppler](PDF-TOOLS.md)。先检查文末列表是否完整、编号是否准确。无法识别编号时会暂取含 DOI 的行，其他条目需要手工补充。

提取和编辑条目不会发出外部请求。若要联网核对，请用本机启动器打开工具，载入文献并检查本批将发送的字段，点「核对本批文献」。每批最多 12 条。

## 试用与命令行

从项目目录运行。Windows 上可将 `python3` 换为 `py -3`。演示和单元测试使用虚构条目，不联网。

```sh
python3 -B -X utf8 reference_check.py --demo
python3 -B -X utf8 -m unittest test_reference_check
```

虚构示例中，前两行共用一个 DOI，第二行的题名、作者和年份不同。第三行模拟 DOI 未收录，第四行有两条题名候选，第五行只有一条。每行保留自己的对照结果，重复查询只取一次元数据。

准备 UTF-8 CSV，首行列名可用 `doi,title,author,year`，至少要有 doi 或 title 列。每行一篇，author 只填一位作者的姓氏或署名。下例均为占位数据，联网前请换成你要查的公开条目。

```csv
doi,title,author,year
10.0000/fold,Folding a clock,Example,2020
,一座纸桥的两个影子,,2021
```

以下命令适用于支持输入重定向的 shell。PowerShell 可使用下方的 `cmd.exe` 命令。为避免覆盖已有报告，请选择新的输出文件名。命令行最多 120 行、512 KiB，浏览器接口每批最多 12 行。

```sh
python3 -B -X utf8 reference_check.py --stdin < refs.csv > report.json
python3 -B -X utf8 reference_check.py --stdin --search-titles < refs.csv > report-with-candidates.json
```

```powershell
cmd.exe /c "py -3 -B -X utf8 reference_check.py --stdin < refs.csv > report.json"
```

- 默认仅向 Crossref 发送 DOI。仅在明确开启题名搜索时，才将无 DOI 行的题名发送到 `query.bibliographic`，取前 3 条。带有格式错误的 DOI 的行不会转成题名查询。请先检查要发出的内容，去掉私人信息、访问参数和未公开题名。作者、年份留在本机。
- 单行字段长度上限为 DOI 512、题名 1000、署名 240 和四位年份。可用裸 DOI、`doi:` 标签或无查询参数的 doi.org 链接。部分旧式 DOI 含特殊符号，本工具会要求手工检查格式。
- 每批串行查询，间隔至少 1.1 秒，单次网络读取设置 12 秒超时、响应体上限 2 MiB。网页批次运行约 45 秒、命令行约 10 分钟后不再启动新查询。网络失败、限流或响应异常时停止发出新请求，已有缓存仍可用于本批其余行。缓存仅保留在本次调用的内存中。
- 报告含输入和检索链接，链接可能包含题名。请自行保存在非公开目录。打开来源链接将重新访问外部服务。

## 如何读结果

| 状态 | 含义 |
| --- | --- |
| matched | DOI 取回成功，提供的可核对字段相符 |
| different | 至少一个所填字段与该 DOI 记录不同，需核对版本、姓名写法和日期 |
| partial | 只提供了 DOI，或有待核字段缺少来源信息 |
| not_indexed | Crossref 的这次单 DOI 请求返回 404，可能由其他机构注册 |
| candidate / ambiguous | 在返回窗口中有一条或多条题名候选 |
| no_candidate | 本次题名查询没有候选 |
| invalid / skipped | 输入格式需调整，或缺少可发送标识、未开启题名搜索、批次提前结束 |
| unavailable | 查询中断、被限流、来源出错或返回了其他 DOI |

题名比较第一个非空标题，统一字符宽度、大小写、空白及末尾句号，保留内部标点。署名比较姓氏和两种姓名顺序，可识别部分中文姓名。不按缩写、重音或拼音猜测同一人。最多比较前 80 名作者，名单截断或缺失时，未匹配到的作者标为未知。年份取 published-print、published-online、published、issued，任一相符即为匹配。录入日期不作为出版年份。

## English

Open `index.html` and choose **References → Open PDF, TXT, TSV**. The bundled PDF.js reader extracts selectable text offline from the first 160 pages of a PDF up to 24 MiB. The local app also supports [Poppler](PDF-TOOLS.md#english). If the parser cannot find numbered entries, it keeps lines containing a DOI. Check for missing entries, especially after the page limit. Extraction and editing stay local. To query Crossref, start the local app, load the references, inspect the outgoing fields and click **核对本批文献**.

Run the offline demo and tests above, then supply a UTF-8 CSV on standard input with `--stdin`. Use one paper per row. The four available columns are `doi`, `title`, `author` (one family name or byline string) and `year`. Include at least the DOI or title column. The CLI accepts up to 120 rows and 512 KiB. The web API accepts 12 rows per call.

By default, only DOIs go to Crossref. Enabling `--search-titles` sends the title of each DOI-free row to the bibliographic search endpoint. Check for private names, notes and unpublished titles first. Author and year fields stay local. An invalid DOI is never silently replaced by a title query. A single search hit remains a candidate. Up to three hits are shown. No match, a 404, or a metadata difference cannot establish that a work is fictitious.

The JSON report uses schema `references/1`. Each row contains its line number, normalized input, source URL, state, explanatory text and candidate metadata. For DOI lookups, `checks` compares the first nonempty registered title, name text among the first 80 authors and available publication years. The values are `match`, `different`, `unknown` and `omitted`. For title searches inspect the separate `checks` on each candidate. Results reflect the current response and its coverage. Incomplete author lists can support a positive text match but leave missing names unknown. A different online year and print year can both be valid.

Requests are sequential and identical lookup keys are reused within one run. Rate limits, broken responses and outages stop new lookups. Reports contain input fields and potentially sensitive source links. Keep them private.

## 资料与已有工具 / Sources and prior work

[Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [Crossref rate limits](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) · [Crossref query examples](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/)

已有项目包括 [Bib-Hallucination-Checker](https://github.com/TUM-AVS/Bib-Hallucination-Checker) 和 [citation-audit](https://github.com/mmobarakhossen/citation-audit)。本模块侧重将 DOI 对照、可选择的题名检索和本机字段比较分开记录。

## Why does a DOI stay blank?

Open `index.html#references`, paste these fictional lines, and select **提取条目** (extract entries).

```text
References
[1] https://doi.org/10.1234/j.
2024
[2] https://doi.org/10.1234/next
```

The first line might end with sentence punctuation followed by a page number. It might also continue a DOI. Keep the first row for review. Only the second identifier should appear in the preview. Check the printed source before filling the first DOI. Enabling title search for the batch leaves the held row out of the query. A manual title edit can make it eligible. Turn off title search when you only want DOI queries.

### Browser test, 2027-01-01

[Offline receipts and optional rerun](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-Preview-0.14.2.zip) · [Fix and CI](https://github.com/zaki-zzz/BylineScope/pull/34) · [Earlier fragment test](PAPER-LINKS.md)

[PDFx](https://github.com/metachris/pdfx) extracts links and [GROBID](https://github.com/grobidOrg/grobid) parses scholarly references. This test follows a printed resolver link into the editable field and query preview. In v0.14.1 a rejected token could reappear as a shorter identifier when the form used its printed prefix as a fallback.

We fixed the form and test harness before retrieving papers 221–280 in the [previous ordering](PAPER-LINKS.md). All 60 [JOSS PDFs](https://github.com/openjournals/joss-papers/tree/5321f6481ffc95e0a8165565d08119100ca77108) loaded locally in Windows Edge 159 with PDF.js 6.5.438. PyMuPDF identified 1,054 groups by document, page and resolver URI. We excluded 261 links back to the host paper, 156 with missing or different printed resolver strings and 3 unsupported targets. The remaining 634 positions in 43 papers represent 604 distinct identifiers.

For each position we searched the imported source rows of that document for the complete printed URL, ignoring case and whitespace but checking token boundaries. We required one occurrence, an unshared row and no repeated target. The app does not expose a page coordinate in the draft.

| Outcome at a labelled position | v0.14.1 | v0.14.2 |
| --- | ---: | ---: |
| Complete DOI proposed | 452 | 452 |
| Strict prefix proposed | 41 | 0 |
| Complete field blocked by validation | 1 | 0 |
| Empty field held for review | 0 | 42 |
| Full URL absent from a source row | 81 | 81 |
| Ambiguous row assignment | 59 | 59 |

All 41 short previews in 25 papers became review rows. One older identifier containing angle brackets lost its prefilled text. Its query was already blocked. In a separate check, 79 correctly proposed host identifiers followed by a period and a page number now need manual review too. Results measure draft lookups in these files. Crossref received no queries, and positions with missing source URLs may still have a DOI elsewhere.

## 为什么 DOI 一栏留空

在「参考文献」中粘贴上面的虚构示例，点「提取条目」。第一条末尾的句点和下一行的 2024 既可能属于 DOI，也可能是句号和页码。预览中应只列第二条。先看原文再补全第一条。仅勾选题名查询不会发出待核行的推测题名，手动编辑题名后可以重新选择查询。

2027 年 1 月 1 日固定修复代码和测试方法后，另取 60 份 JOSS 论文，在 Edge 中通过文件选择器逐篇离线导入。43 份提供 634 个符合条件的印刷链接位置。两个版本均有 452 个完整编号进入预览。25 份文档中的 41 个截短编号全部改为人工核对。另有一个旧式完整编号不再预填，旧版也阻止了它的查询。81 处在原文行中找不到完整网址，59 处无法唯一定位。

另测本篇 DOI 后接句点和独立页码的行，79 个原本正确的查询也被暂缓。以上数字描述预览，未向 Crossref 发出查询。下载上方对照包，解压后运行 `python -IBS Verify.py`，可用 Python 3.10 以上版本复算记录。
