# 独立复核与回执 · Independent review

[English](#english) · [制作证据包 / Build a bundle](BUNDLE.md) · [返回主页 / Home](README.md)

完整解压程序，打开 `index.html`，点「证据包 → 收到证据包？打开并独立复核」。地址末尾也可以加上 `#receive`。收件人使用自己取得的程序打开原始证据包，无须安装 Python，无须把材料传给项目维护者。

## 从差异走到原文 · Evidence map

打开本机 `index.html#receive`，点「试用证据关系图」。选择「确定性差异」，点「材料 #4」再展开「图中定位」。在 `/rows/0` 看到 Orbit 的 P、R、F1 分别为 0.80、0.60、0.75。二分类同一组计数下，前两项按两位小数计算的 F1 约为 0.69。即使计入显示舍入区间，仍无法与 0.75 相容。切到材料 #6，输入相同，平均口径未知，只能列为待核线索。

用自己的 ZIP 时，先核对独立取得的 SHA-256，再点「展开证据关系图」。原包和个人回执保持分离。关系图 JSON 含档案名、标识、标题、指标输入片段和来源摘要，分享前请核对内容。页面显示的 SHA-256 对应实际导出的字节。图中编号从 1 开始，JSON 的 `item` 从 0 开始。每个 `pointer` 指向附件中的原始字段。超出 2 MiB 的 JSON 不索引，每份材料最多索引 256 行、256 条关系，超过限制或格式无法识别时仍可查看原件。

Open the local `index.html#receive` and select **Try evidence map**. Pick **Discrepancies → Item #4 → Map location**. In row `/rows/0`, precision 0.80 and recall 0.60 give about 0.69 under the stated binary convention. The rounding interval cannot accommodate 0.75. Item #6 has the same numbers with unspecified averaging. It remains a review lead. Both are synthetic.

For a received ZIP use an independently obtained digest if available. Select **Show evidence map** when ready to see replay results. The JSON includes names, identifiers, titles, input snippets and source hashes. Check these before sharing. Reviewer notes and decisions stay separate. Compare the displayed SHA-256 to the exact download. Each edge points to a zero-based `item` and a `pointer` within the source JSON. Labels in the interface start at 1. The index skips JSON over 2 MiB and caps each item at 256 rows and 256 edges. The original files remain available.

[Download synthetic ZIP / 虚构示例包](evidence/map-example.zip) · [Rules / 规则](SPEC.md) · [Synthetic profiles / 合成档案](evidence/identities.json)

On 24 synthetic profiles, exact spelling produced 9 false links and missed 6 of 7 intended links. Using consistent DBLP PID or checksum-valid ORCID found all 7 with no extra links. All profiles in a conflicting component stay separate. No live identity validation is implied. Run `python reproduce.py` for the independent calculation and `node --test evidence_identity_checks.cjs evidence_map_checks.cjs` for the actual browser logic.

24 条合成档案中，按姓名相等关联会误合并 9 对、漏掉 6 对。按 DBLP PID 或通过校验的 ORCID 关联，遇冲突整组拆开，找回预期的 7 对，误合并 0 对。仅验证这组样例，无法推断真实人群准确率。

## 先看原表，再查附录

1. 点「试用虚构示例」。第一项里两次试验分别是 2 和 6，报告值是 4.8。按等权均值计算只能得到 4.0。先留在待复核。
2. 点第二项 Appendix A。附录给出了 0.30 和 0.70 的权重。按这个口径计算，`2 × 0.30 + 6 × 0.70 = 4.8`。在「我的依据」记录计算过程，再决定如何处理第一项。
3. 展开第二项的「请自己的 AI 按行核对原句」，点「试用预设回复」。两个引句都能回到原文。将一处引句中的 `0.30` 改成 `0.95`，重新点「核对原句」，界面会指出无法匹配。整个演练使用预设数据。
4. 选择「保存我的回执 JSON」。点「对照原包意见」，查看双方依据和未决项。确认需要保留的内容后，下载对照报告 TXT。体验中途可以保存示例 ZIP，以后用同一 ZIP 恢复回执。

![第二份材料中的权重可以解释第一份材料的数值 / Appendix weights account for the result](byline-receive.png)

## 接收别人的材料

- **校验并打开**　选择 BylineScope 生成的证据 ZIP。若另有独立取得的 SHA-256，可粘贴 64 位摘要或摘要文件的整行。未填写时只核对包内一致性。若收到的 ZIP 和摘要同时被替换，单靠这两个文件无法辨别来源。
- **独立写依据**　每项从待复核开始。原包状态和意见暂时收起。标题、定位、附件本身可能透露原意见。请检查原始材料。选择其余三种状态需填写依据。意见针对一项具体事实。
- **继续上次记录**　打开原 ZIP，选择「恢复我的回执」。回执记录整包摘要、各项路径与摘要、时间、状态、依据和小结。它不复制附件或原复核意见。笔记里自行引用的内容会保留。刷新页面前请保存。
- **两位读者对照**　两位读者各自打开同一 ZIP，分别填写并保存回执。任一方恢复自己的回执，选择「对照另一份回执」。两份记录的顺序、路径、材料摘要和整包摘要必须匹配。任一方待复核都单独计入待复核。判断一致仍须检查双方依据。回执不证明复核者身份。
- **归档**　保留原 ZIP、独立摘要、两份回执及 TXT 报告。报告包括来源定位、原包观察、可识别的表格快照中记录的计算方式、双方意见和分歧。若要重新运行数值计算，请另用[复算流程](BLIND.md)和原件。所有导出文件均为明文。

## 只把选中的内容交给助手

选中文字后点「填入选中文字」，或自行粘贴摘录。填写问题，点「生成任务预览」，确认完整内容后保存任务 JSON。只在允许分享该摘录的情况下，用自己的 Codex、Claude Code、Antigravity 或 Gemini 打开任务。可以要求它“请按文件里的 prompt 输出一个纯 JSON 对象，不要附加解释”。使用者自行选择助手和模型，外部服务可能保存输入或消耗额度。

- 任务限 8,000 个 UTF-16 单元、150 行，问题限 400 个单元。它包含固定提示、编号、问题和逐行原文。相同输入可产生相同编号。原包和复核记录不会自动进入任务。
- 将回复粘贴或导入。每条引句须是指定行内的连续原文，标点与空格也要匹配。核对只确认引句位置。解释、推断及其与材料的关系须由读者判断。零条引句表示没有返回观察。
- 「引用到我的笔记」由使用者主动选择。它会记录任务编号前缀、引句、行号和说明，不改变所选状态。另存任务与原始回复，重新打开时请核对摘录与材料的关系。编号只关联问题、提示和摘录。

## English

Extract the application ZIP, open `index.html`, choose **English → Bundle → Open received bundle**, or append `#receive` to the local URL. Use a trusted copy of the application. The incoming ZIP is data. The reader never runs enclosed scripts or opens nested archives.

**Try example.** Table 2 has two inputs, 2 and 6, and reports 4.8. Their arithmetic mean is 4.0. Open Appendix A before deciding. It shows the 30% and 70% weights that give `2 × 0.30 + 6 × 0.70 = 4.8`. Record the calculation and revisit the table. Expand **Ask your own AI to cite lines → Try sample** for a simulated response. Replace `0.30` in a quote with `0.95` and match again. The modified quote fails locally.

1. Select an original BylineScope evidence ZIP. Enter an independently obtained SHA-256 or the full receipt line if available. Without one, checks establish internal consistency only. A match cannot establish origin, date or factual accuracy.
2. Review each item. Every decision starts pending. Original decisions are withheld until requested, but attachments and labels may already contain notes. Any other decision needs a reason. Save your sheet before leaving. Keep the exact original ZIP.
3. Choose **Compare with original** for a side-by-side view. For two readers, each saves a sheet from the same ZIP independently. Reopen the ZIP, use **Restore my sheet**, then **Compare another sheet**. Separate pending items from differences. Agreement describes the selected state only. The sheets cannot establish reviewer identity.
4. Download the TXT comparison. It includes sources, original observations, recognizable calculation records, notes and differing decisions. Computations are quoted from stored snapshots. For a numerical rerun use [the replay workflow](BLIND.md#english) with the original document. Files are unencrypted. Inspect your notes and the report before sharing.

**Optional assistant.** Select a passage and choose **Use selection** or paste the excerpt yourself. Enter a question, prepare the task and inspect its full contents. Only share permitted material with your own assistant. In Codex, Claude Code, Antigravity or Gemini, ask it to follow the file's prompt and return only JSON. External services may retain data and charge for use. This workflow makes no assistant requests.

Paste or import the reply. The tool matches each line number and exact, contiguous quote, including punctuation and spacing. Independently evaluate the interpretation. An empty reply list supplies no observations. **Cite in my notes** copies the quote, comment and task reference into your notes without changing a decision. Keep task and reply files separately. Reopening a task checks the task contents, not its association with your current attachment.

## 文件格式与复验 / Formats and tests

| 文件 / File | 约束 / Contract |
| --- | --- |
| `bylinescope-bag/1` | Original stored ZIP32, up to 67 MiB. 1–24 attachments totaling up to 64 MiB. Text preview shows up to 192 KiB. Save a binary attachment separately after checking its source. |
| `bylinescope-second/1` | UTF-8 JSON, up to 512 KiB. Uses the exact ZIP SHA-256, UTC time, summary, ordered item paths and hashes, statuses and reasons. Notes and summary are each limited to 2,000 UTF-16 units. |
| `bylinescope-question/1` | Up to 8,000 UTF-16 units, 150 numbered lines and a 400-unit question. The ticket binds line content, prompt and question. Identical inputs can be linked. |
| Reply JSON | Up to 64 KiB. Exactly `ticket` and `observations`. Each of up to 12 observations has `line`, `quote` (500 units) and `comment` (800 units). A matching quote does not validate the comment. |

The browser checks the original [bundle format](BUNDLE.md), stored file layout, CRCs, both manifests, the review index, decision fields and the text report rebuilt from that index. The [Python verifier](verify_bundle.py) independently checks archive structure, manifests and item references. It does not reconstruct the human-readable report. A repacked archive may fail browser checks. No extraction is needed.

For comparison, [evidence-verify](https://github.com/FiniumAI/evidence-verify) checks a different evidence pack format. [BagIt](https://www.rfc-editor.org/rfc/rfc8493.html) defines the underlying packaging convention. BylineScope retains its own local ZIP profile and attaches second reviews by exact ZIP digest without modifying the original.

```sh
node --test received_bag_checks.cjs second_review_checks.cjs reader_task_checks.cjs
python3 -B -X utf8 -m unittest test_verify_bundle
# Optional browser run with playwright-core and Chrome (Edge on Windows)
node received_smoke.cjs
```
