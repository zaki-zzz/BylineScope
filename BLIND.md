# 盲选公式 / Review table structure without the values

[English](#english) · [算法与格式](BLIND-METHOD.md) · [助手设置](CLI-SETUP.md) · [离线自测](WALKTHROUGH.md)

## 先用虚构表格试一次

解压下载包，启动本机服务，确认 [Poppler](PDF-TOOLS.md) 已就绪。选「论文复算 → 试算虚构论文」，在「盲选公式」区域点「预览任务」。本机原文显示 Glider 行的 2.0、6.0、4.8。下面绿色区域展示助手会看到的内容。

- 表头有一个 `mean` 提示，下面两行各有三格。目标是第二个数据行的最后一格。
- 点击「试用预设回复」即可全程离线练习。预设回复建议将前两格求等权平均，与第三格对照。程序用原文算得 4.0。给每个显示值两侧各放宽 0.05 后，均值范围是 [3.95, 4.05]，报告范围是 [4.75, 4.85]。
- **为什么还要看原表？** 如果两组分别有 3 个和 7 个样本，用组大小加权就会得到 (2.0 × 3 + 6.0 × 7) ÷ 10 = 4.8。这里的样本量是人为构造的反例。选择哪种公式需要查看方法和原始条件。

![本机原文、隐藏数值后的表格结构和本机算术。Local values, masked layout and replayable arithmetic.](blind-example.png)

## 换成自己的论文

1. 在「论文复算」打开有文字层的本机 PDF，或选择可用的公开版本。切换到所需页，展开「盲选公式」。可用数值、同行文字或行号筛选，菜单每次最多显示 300 格。序号按提取到的数字计算，未必等于印刷列号。
2. 选择一个报告值后点「预览任务」。本机展示原文和摘要信息。发送给助手的任务只含固定指令、JSON 格式、任务编号及最多 20 行的行号、单位类别、表头提示和坐标。可展开查看完整内容。任务编号从原文摘要和当前任务派生，相同任务之间可能被关联。
3. 选择以下一种方式。预览、保存任务、导入回复和重放均不会调用助手。
   - **已安装命令行工具**。从检测到的 Codex、Claude Code、Antigravity CLI 中选择一个，再点「发送结构并复算」。仅尝试一次。模型服务可能收费并保留请求。命令行程序可用并不代表已登录。见[配置和权限](CLI-SETUP.md)。
   - **文件交接**。点「文件交接 → 保存任务 JSON」，在自己的助手中打开该任务。请它仅根据 `prompt` 按 `schema` 返回一个 JSON 对象。将对象粘贴或选为文件，点「按回复复算」。不要粘贴 Markdown 围栏、解释或命令。回复上限 32 KiB。来源会标成「导入」。
4. 点击「定位原文」查看实际选格。注意当前页右侧另有传统的「Codex 找可复算项」路径，它仅用于公开原文，**会提供候选数值**。需要隐藏数值时使用本页说明的盲选入口。
5. 没有充分依据时助手可返回空提案。程序会保存这种情况，不会编造输入或输出计算结果。文本抽取、双栏、跨页、加权和不清楚的分母都可能造成误差。可自行回到原表手选。

## 保留记录

- 「保存记录」或「加入证据包」保留本机计算值、坐标、提案、完整任务和文件摘要。换页、换目标、换文或清除前先保存。证据包未加密，文件请留在自己的设备上。
- 有有效公式时可下载「离线复核包」。解压到新目录，确认脚本来源和内容后，在该目录运行 `python -B -X utf8 recheck.py "paper.pdf"`。请另备同一份原件和 `pdftotext`。脚本重新提取数字、还原任务并检查原始提案，不会调用模型。
- 复现成功只说明这组算术可以重做。它无法证明实际调用者是谁、公式适用、研究可复现或论文存在不当行为。

**Windows 便携版。** 在安装了 PDF 组件的 BylineScope 解压目录中运行下列命令。可用应用自带的脚本，仅从复核包读取 JSON。请替换实际文件路径。

```powershell
.\runtime\python.exe -B -X utf8 recheck.py "C:\example\paper.pdf" "C:\example\receipt.json"
```

## English

On portable Windows, run the PowerShell command above from the trusted app folder with optional PDF tools installed. Pass the original PDF and extracted receipt. No scripts from the received ZIP need to run.

Start the local server with Poppler installed. In **PDF arithmetic**, click **试算虚构论文**. In **Hide values from the assistant**, choose **Preview → No AI call**. The synthetic row reads 2.0, 6.0 and 4.8. An equal-weight mean gives 4.0, and its rounding interval misses the reported interval. Yet weights of 3 and 7 would give 4.8. Those weights are a counterexample. Read the actual methods before deciding how to combine columns.

1. Open a text-layer PDF and choose a page. Filter by row or number, then select the reported cell. Indices count extracted numeric tokens. The menu shows the first 300 matching cells.
2. Preview the layout and expand the exact prompt and schema. At most 20 rows of positions, unit classes and fixed header hints are included. The derived ticket can link repeated tasks. The source row above the preview stays local. The older public-paper Codex buttons elsewhere on the page can send candidate values.
3. Choose a [configured CLI](CLI-SETUP.md#english) and click **Send layout** once, or save the task under **Use a different app**. Ask your own assistant to follow the prompt and return just the schema-conforming object. Paste it or load UTF-8 JSON up to 32 KiB and click **Apply**. A CLI may use a remote service and your quota. Imports are labelled separately.
4. Inspect the source with **Locate**. An empty proposal records an abstention. Where a formula was supplied, check the units, column ordering, baseline and weights before relying on the result.
5. Save before changing selections. Keep exports private. Extract a trusted replay ZIP into a new folder and inspect the scripts before running `python -B -X utf8 recheck.py "paper.pdf"` with the original PDF and Poppler. This re-extracts the numbers and verifies the saved task, proposal and arithmetic without contacting the model. A successful replay cannot authenticate a provider or prove a research claim.
