# BylineScope · Can a line break change the attached record?

[Download the offline comparison](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.1/BylineScope-Links-0.14.1.zip) · [中文](#中文)

Extract the entire ZIP and run `node replay.cjs` with Node.js 20+. No install or network. Both citation mappers are pinned and included. The harness reads text fragments and creates reference snapshots locally.

On 2027-01-01 we compared v0.14.0 with the fix in [PR 32](https://github.com/zaki-zzz/BylineScope/pull/32) on 60 further papers in [the JOSS archive](https://github.com/openjournals/joss-papers/tree/5321f6481ffc95e0a8165565d08119100ca77108). JOSS authors retain copyright in their papers. See [the journal](https://joss.theoj.org/about). Only identifiers, source metadata and link breaks are included.

1. Sort the 3,841 directory names by SHA-256 of ASCII `links01/` followed by the name, breaking ties by name. Earlier selections of 40, 60 and 60 papers informed development. For this comparison we fixed the code before requesting positions 161–220. All 60 PDFs were within the 6 MiB limit. The 60 URL and hash pairs are in pdfs.json.
2. Group resolver hyperlinks by file, page and exact URI. From 938 groups exclude 251 pointing to the host paper, 2 unsupported targets and 174 whose visible text did not match the URI as a resolver link. Use PyMuPDF 2.3 character centers inside link rectangles, removing spaces and keeping line breaks. A separate Poppler 25.07.0 pass confirmed the placement of all 511 selected fragments on their given pages. This replay starts at the saved strings.
3. Supply each fragment once in a numbered reference entry and require an exact attachment to a matching synthetic snapshot. When the first line includes a nonempty DOI suffix, also test a snapshot of that first line stripped of sentence punctuation. A truncated string can be an invalid identifier. The negative test asks if the software attaches it anyway.

| Outcome | v0.14.0 | v0.14.1 |
|---|---:|---:|
| Exact complete lookups | 451/511 | 477/511 |
| Complete lookups missed | 60 | 34 |
| Shortened lookup attached | 32/41 | 0/41 |

The 511 links come from 39 papers and cover 477 distinct DOI targets. Some recur across papers or earlier selections. No previously correct attachment disappeared in this set. There were 25 recoveries after a split at `10.` and one at the slash before a parenthesized suffix. Of 34 misses, 32 involved a period break and two older identifiers had encoded angle brackets. The short-lookup refusals include three first lines ending in another slash.

A real trade-off appears in the last synthetic control. If `2024` is a page number after a complete DOI and a sentence period, withholding the shorter match loses a valid link. Check the source before repairing the text. This is a component test on cropped resolver strings with invented numbered wrappers and lookup rows. It does not estimate full-paper parsing accuracy or real-world misattachment rates.

## 中文

[下载离线对照包](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.1/BylineScope-Links-0.14.1.zip)

完整解压后执行 `node replay.cjs`，需要 Node.js 20 或更高版本。无需联网安装。两个版本都读取同一批 PDF 链接片段。编号、正文引用标记和快照为测试构造。原论文链接和哈希见 pdfs.json，页面和断行见 links.json。没有打包论文。

前三批 40、60、60 篇用于开发与查错。最后 60 篇在规则固定后提取。从 938 组链接排除原论文本身的 251 组、目标格式不支持的 2 组以及锚文本不匹配的 174 组。余下 39 篇中的 511 组链接对应 477 个不同 DOI。独立按页核对了所有入选换行位置。

完整关联从 451 增至 477，涉及 17 篇。41 个截短对照里的误关联从 32 降至 0，涉及 20 篇。仍漏掉 34 个完整关联，包括 32 个句点歧义和 2 个旧式编号。句点后的 2024 也可能确实是页码，此时保守判断会错过有效关联。以上只测提取后链接片段的证据归属，不能换算成整篇 PDF 或真实用户的错误率。
