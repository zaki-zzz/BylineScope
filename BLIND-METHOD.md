# 盲选表格坐标 / Formula selection without cell values

[English](#english) · [本机助手 / Assistant setup](CLI-SETUP.md)

## 虚构案例

虚构飞行表的列为设计、左侧时长、右侧时长和均值。选择 Glider 行的第三个数字格作为报告值。盲选时，助手能看到上方有均值提示，以及两行各有三个数字格。它可以提议用同一行前两个数字取等权均值，也可以弃答。

确认坐标后，程序在本机重新读取原文。这个例子的两个输入是 2.0 和 6.0，等权均值为 4.0，表内写的是 4.8。按每个末位放宽半个单位后，两区间仍然没有交集。下一步应查原始表头、缺失值、权重和计算口径。若使用了不同权重，这个算式可能根本不适用。

## 助手能看到什么

下表只描述盲选路径。使用其他复核模式前，请分别阅读其数据说明。

| 内容 | 去向 |
| --- | --- |
| 英文固定指令、JSON 格式、任务票据 | 交给所选助手或导出供手动复核 |
| 提取行号、该行从 1 起算的数字格序号、目标位置 | 同上。页码留在本机 |
| 每格的 `number` 或 `%` 标记 | 同上。`number` 仅表示未识别到紧跟数字的百分号 |
| 可能的表头提示 | 只输出 `weighted`、`mean`、`sum`、`difference`、`baseline`、`change`、`ratio`、`percent` 中匹配的固定标签 |
| PDF、链接、文件摘要、原文、原始数值、复算值、页码和本机绑定值 | 保留在本机。导出的报告和复核包可能含原始数值及来源，请自行保管 |

每次只在目标页内选取目标行上下各 32 行范围中的最多 20 行，优先保留目标前最近的四个带提示的行。每行最多 41 个数字格。长度超过 1,200 个字符或超过格数上限的整行被略过。表格数字格沿用本机取数规则。图题、页眉、行号、学术标识符的一部分也可能被识别成数字格。请对照 PDF 版面确认坐标。

票据是通过本机绑定值派生的确定性摘要。绑定值涵盖 PDF 摘要、本页提取文字、目标位置、指令、表格结构和格式。更换文件、提取结果或目标后，旧票据将失效。同一任务会产生相同票据，持有候选文件的人有可能比对确认任务。结构与票据有可关联性，不能保证匿名。使用外部助手时还需考虑所选客户端及服务的数据处理方式。

## 本机验证

回传必须包含同一票据，`checks` 接受空数组或一个算式。空数组表示弃答。有算式时，按顺序列出输入坐标，最后一个坐标必须是目标报告值。程序拒绝额外字段、重复格、未展示的坐标和不合法的输入数量。均值、求和至少需要两个输入，其余公式恰好需要两个输入。单位标记不合或分母区间包含零时会停止计算。程序按原始文本重新取数，使用 [tabcheck.py](tabcheck.py) 计算分数和舍入区间。票据只能对应到同一任务，无法证明由哪个助手作答或公式合理。

## English

Select the reported numeric cell on a PDF page. The blind selector receives a fixed instruction, a response schema, a deterministic ticket and a small layout. It sees extracted line numbers, one-based numeric cell indices, percent markers and a fixed vocabulary of possible headers. No measurement strings, page text, PDF bytes, source links, PDF digest or local binding are included in the handoff. Other modes have their own data disclosures. Reports and replay archives can contain measurements and source details.

The layout includes at most 20 rows within 32 lines of the target on the same page. It reserves space for up to four preceding rows with possible header hints. Lines over 1,200 characters or containing more than 41 numeric cells are omitted. A `number` marker indicates that no attached percent sign was recognized. Numeric tokens can also come from identifiers, prose and captions. Check the original layout and units.

The local binding covers the PDF digest, extracted page, target, instructions, layout and schema. A derived ticket links the reply to that request. The ticket is deterministic and can be compared across runs by someone with a candidate document. It does not authenticate the respondent. Inspect the proposed coordinates and keep sensitive material private.

Return an empty `checks` array to abstain or one formula with distinct input coordinates followed by the exact target. The host validates membership, units and arity, then re-reads the selected cells. The arithmetic uses fractions and rounding intervals. For inputs A and B, `difference` computes B − A, `percent_of` computes 100B/A and `percent_change` computes 100(B − A)/A. A denominator interval containing zero is rejected. `mean` and `sum` accept two to forty inputs.

### Offline example / 本机示例

Run this Python snippet in the extracted directory with [Poppler](PDF-TOOLS.md) installed. The reply is constructed locally and no assistant is contacted. 本例在解压目录运行，需安装 Poppler，模拟坐标回传，全程无需调用模型。

```python
import blind_table, demo_paper, evidence_pdf

key = evidence_pdf.parse(demo_paper.build())["key"]
try:
    doc = evidence_pdf.document(key)
    row = next(r for r in evidence_pdf.page_read(doc, 1)
               if "Glider" in r["text"] and len(r["cells"]) == 3)
    line = row["number"]
    task = blind_table.prepare(doc, 1, line, 3)
    print(task["layout"])
    points = [{"line": line, "cell": j} for j in (1, 2, 3)]
    reply = {"ticket": task["ticket"], "checks": [{"op": "mean", "points": points}]}
    result = blind_table.evaluate(doc, task, reply)
    print(result["value"], result["expected"], result["status"])
finally:
    evidence_pdf.forget(key)
```

Expected output ends with `4 4.8 outside`. The fictional Glider row contains 2.0 and 6.0. Its equal-weight mean is 4.0 while the printed result is 4.8. Check weights and the original measurement protocol before interpreting this difference.

Run `python -B -X utf8 -m unittest test_blind_table` for offline checks.
