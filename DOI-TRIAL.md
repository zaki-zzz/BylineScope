# When a DOI wraps after the slash · DOI 在斜杠后换行

[Download the offline comparison](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.0/BylineScope-DOI-0.14.0.zip) · [中文](#中文) · [Attachment rule](CITE-MAP.md) · [Change](https://github.com/zaki-zzz/BylineScope/pull/30)

Extract the comparison ZIP. Run `node replay.cjs` with Node.js 20 or newer.
No package install or network access is needed. The script runs both
versions of the citation mapper. The workbench itself opens in a browser.

For a small example, paste this text into the citation mapper. Keep the break between the slash and the suffix.

```text
Study [1].
References
[1] 10.18653/
v1/2024.conll-1.0
```

The complete identifier is [10.18653/v1/2024.conll-1.0](https://doi.org/10.18653/v1/2024.conll-1.0).
A comparison saved for another DOI must stay detached. To test it, the
script supplies synthetic reference snapshots and checks the exact DOI
on the attached row.

## Three new prefixes

On 2027-01-01 we fixed the source revisions and the input rules locally
before fetching 100 DOI and URL pairs per prefix from Crossref. We requested
2024 publication dates in ascending date order. The ZIP includes the exact
pairs because ties can be returned in a different order. The 300 identifiers
are distinct and disjoint from the 208 in the earlier check. None were excluded.

| Prefix | Distinct inputs | Exact positive matches v0.13.1 → v0.14.0 | Correct refusals in each version |
| --- | ---: | ---: | ---: |
| 10.18653 | 1,000 | 200 → 400 | 600 |
| 10.1145 | 1,000 | 200 → 400 | 600 |
| 10.1109 | 1,000 | 200 → 400 | 600 |

The versions agreed on all 600 plain DOI or URL cases. All 600 recovered
matches came from two layouts of the same 300 identifiers. We inserted
a line feed or a Windows line break with two spaces after the first
slash. A match required one entry, one attachment and the intended DOI
in both the parsed entry and the attached fields.

Both versions declined all six negative controls per identifier. These were
a shortened snapshot, an unrelated snapshot, a conflicting candidate,
a duplicated snapshot, a repeated bibliography entry and two identifiers
in one entry. No call attached the wrong identity or threw an exception.
Two separately written evaluators produced the same 3,000 decisions for
each version. They share inputs and both call the same application code.

## Earlier regression

The [previous change](https://github.com/zaki-zzz/BylineScope/pull/24)
handles cases including [legacy suffixes with punctuation](https://www.crossref.org/documentation/member-setup/constructing-your-dois/suffixes-containing-special-characters/).
On the earlier 208 identifiers, 2,096 generated cases yielded 1,994
distinct inputs after removing 102 repeats. This check grades the
number of attachments only. In the 738 positives, misses fell from
28 to 0. In the 1,256 negatives, false attachments fell from 13 to 0.

Both checks target controlled text and synthetic snapshots. The DOI
strings and resolver links are public. Neither check estimates how
often errors occur in papers or evaluates citation support. Multi-column
extraction, OCR, page boundaries and live database retrieval need
separate tests. For other line breaks, review the original page.

## 中文

下载上方离线对照包，解压后运行 `node replay.cjs`，需要 Node.js 20+。
不接入在线接口。程序直接调用两个版本的引文关联模块。

2027 年 1 月 1 日先在本地固定规则和代码，再按三个出版前缀各取 100 个
公开 DOI 和解析链接，限定 2024 年发表，按发表日期升序取前 100 条。
同日记录的返回顺序可能变化，包内保留当时的标识与链接。共 300 个不同
标识，和前一组的 208 个没有重合，零排除。

每个标识生成十种输入。原样 DOI 和链接两版均可关联。将第一个斜杠后面
分别改用 LF 换行、CRLF 换行再缩进两格，旧版漏掉 600 组，新版全部找回。
每项都要求原文条目和快照所挂的 DOI 完整一致。两版均正确拒绝 1,800 组
干扰输入，包括截短、无关、候选冲突、重复查询、重复文末记录和同一条目含
两个标识。两份独立编写的评测脚本逐行比对，结果一致。

前一组另有 1,994 个去重构造输入，只看带入的快照数量。误关联从 13 次
降至 0，漏关联从 28 次降至 0。两组的口径不同，分开报告。正文和快照均为
构造材料。多栏排版、跨页、OCR 和在线查询另行核对。不能据此判断引文是否
支持正文、推算真实论文错误率或评价作者。
