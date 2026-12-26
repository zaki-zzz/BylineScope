# 匿名背景核对 / Anonymous context notes

用本地匿名 JSON 回答两个问题。通讯邮箱的域名是否在提供的机构清单中？在指定的观察期内，是否有这对匿名作者更早的共同署名记录？

Compare a supplied email domain with a supplied list of institution domains, and look for earlier coauthorship by anonymous pair. The tool uses the Python standard library, reads local JSON and prints JSON. It makes no network requests and saves no files.

## 使用 / Run

Python 3.10+。在本目录执行。Windows 可将 `python` 换为 `py -3`。Use the project directory and a local UTF-8 file.

```sh
python -B context_notes.py --demo
python -B context_notes.py --demo-input
python -B context_notes.py local.json
python -B context_notes.py --demo-input | python -B context_notes.py -
python -B -m unittest test_context_notes
```

`--demo` 输出虚构数据的结果。`--demo-input` 打印可编辑的输入模板。复制模板到本机的 `local.json`，或用 `-` 读取标准输入。错误退出码为 2。

`--demo` shows synthetic results. Copy the `--demo-input` template to a local file or pass it via standard input with `-`. Invalid input exits with code 2. Python callers can use `context_notes.analyze(data)` with a dictionary.

## 输入 / Input

| JSON | 中文 | English |
|---|---|---|
| `works` | 必填，1 至 100 篇。每篇有唯一的 `work_id`，如 `W3`。 | Supply 1–100 works with unique anonymous work IDs. |
| `date`, `field` | 选填。日期格式为 YYYY-MM-DD。领域代码如 `F2`，只作说明。 | Optional date and field code. A record from a different field still counts. |
| `email_domain`, `institution_domains` | 选填。只填域名，最多 32 个机构域名。国际化域名先转成 ASCII 形式。 | Optional bare host and list of up to 32 institution domains. Use ASCII or Punycode. |
| `pairs` | 选填，最多 100 对，如 `[["A1","A2"]]`。反向和重复对合并。 | Only explicitly requested unordered pairs are checked. |
| `history.start`, `history.end` | 可省略整段历史。日期首尾均计入。 | Optional history with inclusive start and end dates. |
| `history.covered_authors`, `history.complete` | 观察期内资料覆盖的匿名作者，最多 10,000 名。只有确认这批人在该时段内的资料完整时才填 `true`。 | List up to 10,000 covered IDs. Set the boolean only if the stated source covers those IDs throughout the interval. |
| `history.events` | 最多 10,000 条。每条必填 `work_id`、`date`、`pair`，选填 `field`。 | Up to 10,000 dated coauthorship events with a work ID, one pair and optional field. |

文件上限 2 MiB。W、A、F 后只填 1 至 9 位正整数，不含前导零。跨作品和历史须使用稳定的代号。去掉姓名、完整邮箱、真实书目标识及自由文本。机构域名、日期和领域组合仍可能暴露身份，请将输入、代号表和输出保留在本机。

The file limit is 2 MiB. Follow W, A or F with 1–9 digits, starting above zero. Use consistent local codes across works and events. Remove names, addresses, publication identifiers and free text. Keep files, lookup keys and results private. Rare combinations of domains, dates and fields may identify someone.

## 结果与解释 / Reading results

- `matches_list` 代表完全相同或点分隔的子域名。`outside_list` 代表给出的清单没有覆盖该域名。个人邮箱、别名、单位变动或多重任职都可产生这一结果。工具不查询域名所有权或公共后缀。Only exact hosts or dot-delimited subdomains match. Aliases, personal providers and multiple affiliations can explain differences. Supply specific institution domains.
- `seen` 附上最早匹配的匿名记录。排除同一作品、同日和之后的记录。`history_through` 为声明的截止日和作品日期前一天中的较早者。The returned evidence is the earliest supplied eligible joint work. The effective interval ends before the work date or at the stated end, whichever comes first.
- `not_seen_in_window` 仅在双方均有覆盖、已声明资料完整且明确给出事件数组时出现。显式空数组表示确认该范围没有事件。窗口之外的情况未知。This result is limited to the declared window and source. An empty events array is meaningful only with explicit completeness and coverage of both IDs.
- `unknown` 表示缺资料，具体见 `reason`。缺日期、覆盖期、事件数组、双方覆盖或完整性声明时都不能报告未见合作。若有带日期的既往证据，即使覆盖不完整也能显示该记录。Missing history stays unknown. Observed matches in a dated interval can still be reported under partial coverage. `no_pairs_supplied` means no pair comparison was requested.

示例中，W3 的 A1 与 A2 有记录，A1 与 A3 在给定窗口内未见，A4 的覆盖情况未知。三种结果都无法说明署名贡献、动机或行为。代码分配错误、漏收录以及跨领域合作都可能改变观察结果。

In the demo, W3 has a prior record for A1 and A2. No record appears for A1 and A3 in the supplied window. A4 lacks confirmed coverage. These observations cannot establish contribution, intent or conduct. Review identifier mapping, source coverage and interdisciplinary work before interpreting the data.
