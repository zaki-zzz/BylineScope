# Table review · 离线表格复核

Open `index.html` in this folder. If you have a ZIP, extract the whole folder first. This six-table exercise works locally with JavaScript enabled. In a checkout, open `reviewer/index.html` directly. The main app server is unnecessary. The six tables use fictional methods and are separate from Audit 100 and any volunteer assignments.

完整解压后，双击本目录的 `index.html`。源码用户可直接打开 `reviewer/index.html`。练习只需启用 JavaScript 的现代浏览器。这里的六张表均为合成样例，独立于百例基准与志愿者试测。

## First minute · 第一分钟

1. Find the method in the heading. Select its **Result** cell. Column order changes between tasks. Two cells can display the same value.
2. Choose **C** for compatible intervals, **D** for disjoint intervals or **U** if the data are insufficient. These letters also work as keyboard shortcuts. For a printed integer x use the closed interval [x − 0.5, x + 0.5]. Compute the arithmetic mean of the two input intervals and compare with the reported interval. A shared endpoint counts as compatible.
3. Use **Next** or the numbered strip to move between tables. A check mark records your selection without assessing correctness. U removes the cell. Clear the item to skip it. Pending half-answers must be finished or cleared.
4. Use **Save CSV** before closing. Reopen the page and select **Open CSV** to resume. Existing answers are replaced only after the whole file passes validation and you confirm the replacement. Avoid opening untrusted CSVs in spreadsheet software.

1. 找到标题指定的方法，点击它的 **Result** 单元格。注意每题列顺序不同，别的行也可能出现相同数字。
2. 选 **C** 相容、**D** 有差异，或 **U** 证据不足。也可按这三个字母键。把每个整数 x 视为闭区间 [x − 0.5, x + 0.5]。先求两个输入区间的算术平均，再与结果区间比较。端点相接算相容。
3. 用下一题或题号切换。勾号只表示已选。选择 U 会清除坐标，清空整题可以跳过。只答了一半的题须补全或清空后才能保存。
4. 关闭前保存 CSV。下次打开同一份题包时载入答卷。整份校验通过后才能确认替换已有选择。请勿用表格软件打开不可信的 CSV。

## Self-check · 自测

Optional, with Python 3.10+ in the extracted folder. Replace the final argument with your actual download path. 可选自测，在解压目录用 Python 3.10 以上版本执行，末尾换成答卷实际路径。

```sh
python -I -B check.py DEMO.csv
```

Compare the printed SHA-256 with the digest shown when saving. The report gives the expected and observed decisions, original line and column, and whether both agree. Only the public demo is supported. For example, T01 has two cells displaying 28. Choosing the right value on the wrong row fails the location check. The script computes an independent integer reference from the tables.

对照导出页显示的 SHA-256，查看预期判断、实际判断、原行号与列号。以 T01 为例，两行都出现了 28，数值一样但点错行仍无法通过定位核对。脚本用整数运算独立重算，仅适用于公开练习。

## Scope and privacy · 范围与隐私

The page has no telemetry or automatic submission. The CSV includes only packet ID, case ID, decision and two coordinates. No name, clock, free text or user agent. The browser may keep downloads in its usual history. A checksum identifies bytes, not authorship. Do not reuse a packet identifier for different questions. Do not send personal papers or private review data to an issue tracker.

网页不自动上传，也不记录姓名、时间或设备信息。CSV 只有包编号、题号、判断、行号和列号。浏览器可能保留下载记录。摘要只能核对字节。不同题组不得重用同一编号，个人文稿和私有答卷请勿放入公开工单。

## Reproduce the controls · 对照复算

From the full source root, `python reproduce.py` checks the tool readings, the practice data and the following simulated control. There are four decidable and two unresolved tables. Hold the four decisions constant and shift each to another data row, keeping the column unchanged. A label-only check accepts all four displaced answers. Checking decision **and** position accepts zero. The aligned control accepts all six answers. Forcing definite answers on the two unresolved items is counted separately. These deterministic cases measure the scorer. They cannot establish a human accuracy improvement.

在完整源码根目录运行 `python reproduce.py`。四题可判，两题资料不足。把四个正确判断的坐标各挪到另一行，保持列号不动。只看标签会放过四次错位，同时要求位置正确则放过零次。原位对照六题均通过，另对两题资料不足时的强行判断单列统计。这些是评分器的合成对照，无法推断参与者表现。

## Related tools · 相关工作（2026-12-27）

[jsPsych](https://www.jspsych.org/v8/overview/running-experiments/) supports running browser studies offline. [PaperDelta Studio](https://github.com/Fanglei-Liu/paperdelta/blob/main/docs/zh-CN/studio.md) aligns manuscript numbers with experiment exports. This exercise records which source cell a reviewer chose under a specified rounding rule. The comparison uses two scoring rules on identical simulated responses. It makes no performance claim against those tools.

已有工具支持浏览器离线实验、论文与实验数据对齐。这里记录复核者实际选择的原表坐标，用同一份模拟答卷比较两种评分口径，未进行跨产品性能评测。
