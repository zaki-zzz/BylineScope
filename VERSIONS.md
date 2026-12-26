# 署名版本对照 / Byline comparison

在解压目录运行。仅访问 arXiv 摘要页和可选的 Crossref 单篇元数据，不下载全文。无版本号时，程序用摘要页的 og:url 确认本次的版本号。有后缀 vN 时，只比对 v1 和指定版本。即使指定 v1，也不会替换为最新版本。

```powershell
py -3.13 -B -X utf8 version_diff.py 2104.08821
py -3.13 -B -X utf8 version_diff.py 2104.08821v4 --doi 10.18653/v1/2021.emnlp-main.552
py -3.13 -B -X utf8 version_diff.py 2104.08821v4 --json > byline-report.json
py -3.13 -B -X utf8 -m unittest test_version_diff
```

macOS 和 Linux 将命令开头的 py -3.13 换成 python3。最后一条为合成离线测试。只有第二条主动查询 Crossref。命令默认显示可读摘要，--json 将完整报告写到标准输出。报告同时保留请求地址 source_url、核实后的链接 url 和本次响应字节的 SHA-256。网页可变，保存摘要不能复原页面。

## 读报告

- first、target 是 arXiv 两个版本的页面记录。publication 是可选的出版 DOI 候选。diff 只比较两个 arXiv 页面，publication_diff 单独比较目标页面和 Crossref。来源无法确认时，相应对照为空。state 取 ok、partial 或 error，原因见 notes 和对应记录的 reason。
- added 与 removed 表示右侧或左侧独有的署名文本，单位为一条署名。按 Unicode 兼容归一化、大小写折叠、空白及单个逗号的姓在前写法处理。reordered 只看两边均唯一、共有的署名相对名次。新增一人把其他人整体后移，不计作重排。原始位置从 1 起算。
- duplicates 保留同名的位置。variants 提示可能的重音、缩写或姓名次序差异。此类候选不自动合并。模糊规则可能漏掉更名、音译或不同书写系统。姓名不能独立证明身份或责任。
- doi_metadata 只看两个 arXiv 页面出现的非预印本 DOI。页面标注可能在发布后同步修改，不能据此确定历史 PDF 当时的内容。未提供作者标识时不推测个人 ORCID。doi_relation 为 same_title_unverified 时，题名相同仅支持并排查看。若列出的 DOI 冲突、歧义或无依据且题名不同，跳过跨源比较。

[SimCSE v1](https://arxiv.org/abs/2104.08821v1) 和 [v4](https://arxiv.org/abs/2104.08821v4) 的演示中，三个署名相对次序一致。[ACL 出版记录](https://aclanthology.org/2021.emnlp-main.552/) 可单独浏览。这是一篇演示，不代表系统覆盖率。

## English

Run from the extracted directory. A bare ID compares v1 against the numbered version resolved from the arXiv abstract page. A version suffix pins the right side. The optional DOI queries Crossref separately. Use --json for a machine-readable report. Missing metadata never implies an empty byline. Unique shared name strings determine order. Duplicates and spelling candidates require inspection. Compare source links before attributing changes to people. This tool makes no identity or misconduct determination.

## 已有工具与依据 / Prior work

[comparxiv](https://github.com/temken/comparxiv) 提供论文版本对比。[arxiv-helper](https://github.com/PKUCSS/arxiv-helper) 用于论文检索阅读。此命令聚焦署名和来源，不替代正文差异比较。另见 [arXiv 版本说明](https://info.arxiv.org/help/versions.html) 与 [Crossref 接口](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)。
