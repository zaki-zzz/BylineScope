# BylineScope

**在本机核对论文署名脚注，复算表格里的数字。** 点开一处差异，回到原文，看看舍入能否解释它。

**[纸面印着 2025，链接却指向哪里？](https://zaki-zzz.github.io/BylineScope/doi.html#zh/2)** 直接切换五条例子里的 PDF 链接框，无需安装或上传。[查看已发表论文的对照记录](DESTINATIONS.md#中文)。

**[这条 DOI 来自哪一页？](PRINTED.md#中文)** 用源码包里的双页 PDF 试试两条完全相同的引用，再离线复算 99 篇论文的定位记录。

**[为什么 DOI 一栏留空？](REFERENCES.md#为什么-doi-一栏留空)** 试试两行示例。另取 60 份 PDF 离线导入，查询预览中的截短编号从 41 降至 0。完整编号也可能需要人工核对。

**[断行后，证据会挂到另一篇论文吗？](PAPER-LINKS.md#中文)** 用已发表软件论文的 511 个链接片段复算。正确关联从 451 增至 477。看一个句点后的年份为什么还需要人工核对。[早期构造测试](DOI-TRIAL.md#中文)。

**[六项准确率和汇总值相符吗？](https://zaki-zzz.github.io/BylineScope/drop.html#zh)** 修改一个数字，看看舍入能否解释六题的差距。[用公开计数复算 48 项检验](DROP.md#中文)，比较两种计算方向。

**[三对检验各自都成立，合起来呢？](https://zaki-zzz.github.io/BylineScope/joint.html#zh)** A 与 B、B 与 C 各有 4 道题的正误不同，A 和 C 可能有 20 道不同吗？[核对三者共用的正误表](JOINT.md#中文)。

[把两列 p 值放反会怎样？](https://zaki-zzz.github.io/BylineScope/matrices.html#zh) 切换六个任务和两种缺失处理方法，查看哪一步发现了矛盾。[复算对照](MATRICES.md#中文)。

**[80% 和 90% 能得到 p = 0.010 吗？](https://zaki-zzz.github.io/BylineScope/paired.html#zh)** 同一批 100 题，按双侧精确 McNemar 检验，11 张可能的配对表都得不到这个印刷值。改成 `0.01` 就有两张表符合。[核对公式与导出结果](PAIRED.md#中文)。

**[只换两句标注，排名会反转吗？](https://zaki-zzz.github.io/BylineScope/fixed.html#zh)** · 两份公开英语预测在两版完整标注上先后顺序相同。替换两句时，17,205 种组合中有 105 种使排名反转。运行 `python fixed_outputs.py --zh` [核对全部 66 对](FIXED.md#中文)。[同样改两句，整张表有 3,388 种改法改变排名](RANK-CHANGES.md#中文)。

[13 对排名都能分别反转，一起最多反转几对？](ORDERS.md#中文) 从原版标注出发，所有文件共用一份改法时最多反转 10 对，至少改 26 句。运行 `python -X utf8 rank_orders.py --zh` 核对 12 份预测的 246 种候选顺序。

[把 12 份预测每次拿出 6 份，924 组全通过，整张排名就可行吗？](SUBRANKINGS.md#中文) 固定参考实体数后，四份改法能覆盖所有小组，却没有一份能实现整张目标排名。运行 `python -X utf8 subrankings.py --example --zh` 复算。 [打开交互排名演示](https://zaki-zzz.github.io/BylineScope/panels.html#zh)

**[荷语排名研究](https://zaki-zzz.github.io/BylineScope/#zh)** · 在荷语算例中，换 5 句标注就可能反转一对排名，同时反转 5 对至少要换 35 句。[查看条件与复算方法](SENTENCES.md#中文)。

**[下载当前源码](https://github.com/zaki-zzz/BylineScope/archive/refs/heads/main.zip)** · [下载 Windows x64 便携版](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2-windows-x64.zip) · [试读示例 PDF](READER.md) · [English](README.md)

解压当前源码，打开 `index.html`，依次点「证据包 → 打开收到的证据包 → 试用证据关系图」。从虚构示例的差异项跳回原表，检查计算口径。单凭差异不能判断学术不端。

[![虚构证据关系图，从表格差异追溯到原始行和附件](map-zh.png)](REVIEW.md)

[通用版 ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2.zip) · [SHA-256 校验文件](https://github.com/zaki-zzz/BylineScope/releases/tag/v0.14.2) · [学术诚信核查标准](INTEGRITY.md)

[逐行看有 11 张表相容，加起来为什么一张都不行？](TYPED.md#中文说明) 在当前源码目录运行 `python typed_counts.py`，用 12 篇参赛论文核对候选计数。

[荷语新版只多两个实体，为何结果相差这么大？](TYPED.md#归档核验) 运行 `python archive_counts.py`，用同一批 12 张表核对两个版本的计数。

[八组比较可能反转，最多几组能同时反转？](REVISIONS.md#中文说明) 运行 `python revision_bounds.py`，复核荷语成绩表的 60 种可行排序。

[三行数据，两两相容，为什么合起来无解？](SHARED.md) 在当前源码目录执行 `python shared_counts.py`，查看三种并列解释。

[一键复算对照结果](SPEC.md) · Python 3.10+ · `python reproduce.py`

<details>
<summary>更多复核案例、数据与命令行工具</summary>

[两张表的实体总数能对上吗？](COUNTS.md) · 运行 `python linked_counts.py`，离线复算 34 行公开数据和 204 次人工改动。

[从数值差异跳回原文](REVIEW.md) · 本机打开 `index.html#receive`，点「试用证据关系图」，比较两组相同数字在不同平均口径下的判定。[虚构证据包](evidence/map-example.zip)

[离线试做六张表](reviewer/README.md) · 点选原表证据、保存答卷并自测。[下载练习 ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/reviewer-v1/BylineScope-reviewer-v1.zip)

[用一条命令复核表格，或接入 Skills 与 MCP](AGENT-TOOLS.md)

[离线核对出版通告与配置数据源](SOURCES.md)

[按行列和配置路径核对论文参数](ALIGNMENT.md)

[运行百例复核](audit100/README.md) · 90 项合成检查与 10 对公开勘误链接。

用 `python reproduce.py` 快速复算。全量百例用 `python benchmark.py`，需要能直接执行 Node.js 20 以上版本和 Poppler 的 pdftotext。Windows 便携版可把 `python` 换成 `.\runtime\python.exe`，包内自带 Python，Node 和 Poppler 需另外安装。

</details>

## 核心特点

- **免账号、断网即用**：完整解压后直接双击 `index.html`，无需安装环境或登录任何服务，即可在浏览器内读取本机 PDF 首页、离线检索 **149,903 家 ROR 全球机构**、对照中英段落、定位正文引文、打包与独立复核证据 ZIP。
- **每项结论回溯原始坐标与字节摘要**：区分「同等贡献」与「共同一作」，将角色标签定位到 PDF 首页截图区域和 LaTeX 行号（[PROOF.md](PROOF.md)）；表内复算显式给出半个末位单位舍入区间（[WALKTHROUGH.md](WALKTHROUGH.md)），并支持对 AI 助手隐藏具体数值、仅按表结构盲选公式坐标（[BLIND.md](BLIND.md)）。
- **可独立复验的证据交接**：各模块结果可一键加入本机证据包，生成带逐项清单的未加密 ZIP（可用 `verify_bundle.py` 独立核验）；第二位复核者可先盲填独立判断，再与原包意见或另一份回执逐项比对（[REVIEW.md](REVIEW.md)）。

---

## 30 秒快速体验

### 1. 浏览器直接打开（无需安装 Python）

1. 下载并完整解压[通用版 ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2.zip)（或克隆本仓库）。
2. 双击打开 **`index.html`**，直接体验内置虚构案例（全程 0 外部请求）：
   - **本机 PDF 署名追查**：在首页「读取本机 PDF 首页核对署名」点 **试读虚构 PDF**，按顺序点选三位作者姓名，再点 **查看署名证据 →**（[READER.md](READER.md)）。
   - **离线全球机构目录**：点击 **全球机构与实验室**，断网检索 149,903 家机构（含中国 34 个省级与港澳台快捷筛选及 Wikidata 中文检索名），查看上下级关系并导出 CSV/JSON（[ATLAS.md](ATLAS.md)）。
   - **独立复核证据包**：打开 **证据包 → 打开收到的证据包 → 试用虚构示例**，先独立填写判断依据，再点 **对照原包意见** 查看表中 `2` 和 `6` 为何按附录权重算得 `4.8`（[REVIEW.md](REVIEW.md)）。

### 2. 启动本机服务（联网查公开书目 + Poppler 表格复算）

- **Windows x64 便携版**：解压 [BylineScope-v0.14.2-windows-x64.zip](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2-windows-x64.zip) 到新的本机目录，双击 **`start.cmd`**（已内置 CPython 运行时；需要 PDF 表格复算时双击 [`install-pdf.cmd`](PDF-TOOLS.md) 选装固定校验的便携 Poppler，详见 [WINDOWS.md](WINDOWS.md)）。
- **macOS / Linux / 通用源码版**：需要 Python 3.11+（仅用标准库，无需 `pip`）；表格复算需安装 [Poppler](https://poppler.freedesktop.org/)（确保命令行可运行 `pdftotext` 与 `pdftoppm`）：

```sh
sh start.sh
# 或直接运行：
python3 -B -X utf8 serve.py
```

对导出的表格复算包与原始 PDF 执行独立命令行复验（输出 `REPLAY MATCH` 表示文件字节、取数坐标与计算结果一致）：

```sh
python3 -B recheck.py /path/to/synthetic-flight.pdf
```

---

## 功能模块一览

| 分类 | 模块 | 核查内容 | 联网需求 | 详细说明 |
|---|---|---|---|---|
| **署名与公开目录** | **作者与论文** (`#people`) | 中文名、英文署名、DBLP PID 或 ORCID 检索；按作者序位筛选；核对本页 Crossref 更正/撤稿公告；导出 CSV/JSON/BibTeX/RIS | 本机 PDF 离线；查新作者需启动本机服务 | [CONTEXT.md](CONTEXT.md) · [ROLE-CLIPS.md](ROLE-CLIPS.md) |
| | **署名证据** (`#proof`) | 并排对照 PDF 首页截图、LaTeX 源码声明与 JATS / OpenAlex 记录，重名与冲突名单单独提示 | PDF/TeX 离线；拉取公开首页需服务 | [PROOF.md](PROOF.md) · [PDF-ROLES.md](PDF-ROLES.md) · [TEX-ROLES.md](TEX-ROLES.md) |
| | **版本比对** (`#versions`) | 比较 arXiv 首版与目标版署名增删、换序与缩写变体，选填出版 DOI 对照 Crossref | 离线示例 + 本机服务查询 | [VERSIONS.md](VERSIONS.md) |
| | **批量核对** (`#batch`) | 批量导入 DOI 或 DBLP 编号 CSV，集中检查撤稿、更正、勘误与关注声明方向 | 离线示例 + 本机服务查询 | [SCREEN.md](SCREEN.md) |
| | **全球机构与实验室** (`#institutions`) | 断网检索 ROR v2.17 全学科 149,903 家机构、上下级拓扑与多机构对比清单 | 检索与导出完全离线；查关联署名需服务 | [ATLAS.md](ATLAS.md) |
| **算术、图表与文本** | **论文表格复算** (`#paper`) | 选取 PDF 表内数字复算均值/求和/差值/增幅/占比，展示舍入区间；支持盲选公式任务交接 | 需本机服务与 Poppler | [WALKTHROUGH.md](WALKTHROUGH.md) · [BLIND.md](BLIND.md) · [BLIND-METHOD.md](BLIND-METHOD.md) |
| | **指标与基线核对** (`#metrics`) | 按原表显示精度用精确分数核对 P、R、F1 与 TP/FP/FN；展开「基线对照」逐项核对转引条件 | 完全离线 | [METRICS.md](METRICS.md) · [BASELINES.md](BASELINES.md) |
| | **图像对照** (`#figures`) | 两侧各选最多 8 幅图片或 PDF 页面（最多 64 对），框选子图自动对齐旋转/翻转，对比叠图与放大灰度差值 | 完全离线 | [FIGURES.md](FIGURES.md) · [FIGURE-METHOD.md](FIGURE-METHOD.md) |
| | **中英段落对照** (`#parallel`) | 按共有术语、数值和标识符匹配中英候选段落，高亮单侧出现的数量差异；可选接入本机 CPU 语义模型 | 完全离线（可选本机语义模型） | [PARALLEL.md](PARALLEL.md) · [PARALLEL-METHOD.md](PARALLEL-METHOD.md) · [SEMANTIC.md](SEMANTIC.md) |
| **书目与证据归档** | **简历对账** (`#cv`) | 将本机简历（PDF/TXT）中的论文清单与作者书目 JSON 逐条对照并记录人工笔记 | 完全离线 | [CV.md](CV.md) |
| | **参考文献** (`#references`) | 在本机提取并校对文末参考文献草稿，确认后再按 DOI（及显式勾选的题名）查询 Crossref | 提取编辑离线；查询需服务 | [REFERENCES.md](REFERENCES.md) |
| | **引文定位** (`#cite-map`) | 将正文 `[1, 3–5]` 等数字引文关联到文末条目及已导入的参考文献核对 JSON，排查漏引与重号 | 完全离线 | [CITE-MAP.md](CITE-MAP.md) |
| | **论文仓库** (`#artifact`) | 查询 GitHub 或 Hugging Face 仓库公开创建与最近更新时间，对照论文录用日期（不下载或执行仓库代码） | 离线示例 + 本机服务查询 | [ARTIFACTS.md](ARTIFACTS.md) |
| | **证据包** (`#bundle` / `#receive`) | 汇总最多 24 项（64 MiB）快照与原件生成 SHA-256 清单 ZIP；支持盲评复核与助手引句逐行校验 | 完全离线 | [BUNDLE.md](BUNDLE.md) · [REVIEW.md](REVIEW.md) |

![离线浏览全球机构与上下级关系](byline-atlas.png)

![独立复核收到的证据包并核对原始依据](byline-receive.png)

---

## 数据边界与核查原则

- **数据留在本机**：浏览器与 Python 服务仅在 `127.0.0.1` 通信，不写持久化查询日志。所有内置示例均为虚构数据；本机打开的 PDF、简历、笔记和证据包完全由使用者自行保管。公开提交[软件问题](https://github.com/zaki-zzz/BylineScope/issues/new/choose)时请使用虚构输入，切勿上传待查论文、个人简历或未公开笔记。
- **区分技术结果与责任认定**：表内舍入超界、版本署名变动、仓库创建日期或撤稿关联均属技术层面的可核查记录，**不能单独证明学术造假或个人主观责任**。请按 [INTEGRITY.md](INTEGRITY.md) 将技术复算、出版公告与有权机构的正式结论分开记录。
- **显式可控的 AI 协作**：所有 AI 任务（[CLI-SETUP.md](CLI-SETUP.md)）均不会在后台自动触发。盲选公式模式仅在用户点击发送后向所选工具提供脱敏行列结构与单位类别，原始数字始终留在本机读取与复算。

---

## 本机自检与回归测试

检查本机 Python 与 Poppler 环境，并运行离线单元测试与演示脚本：

```sh
python3 -B -X utf8 check_setup.py --require-pdf
python3 -B -X utf8 -m unittest discover
python3 -B -X utf8 walkthrough.py --out sample-results
python3 -B -X utf8 screen.py --demo --out demo-run
python3 -B -X utf8 context_notes.py --demo
python3 -B -X utf8 reference_check.py --demo
```

安装 Node.js 20+ 后，可运行全部 190 项前端离线模块与跨语言互验测试：

```sh
node --test role_checks.cjs cv_checks.cjs bundle_checks.cjs figure_checks.cjs figure_input_checks.cjs metric_checks.cjs baseline_checks.cjs parallel_checks.cjs parallel_docs_checks.cjs cite_map_checks.cjs tex_role_checks.cjs pdf_role_checks.cjs role_clip_checks.cjs proof_checks.cjs browser_line_checks.cjs atlas_query_checks.cjs atlas_list_checks.cjs atlas_snapshot_checks.cjs received_bag_checks.cjs second_review_checks.cjs reader_task_checks.cjs
```

## 数据源与相关工作

数据源与许可说明：[DBLP](https://dblp.org/) · [ROR](https://ror.org/)（[来源、许可与校验值](ATLAS.md)） · [ORCID](https://orcid.org/) · [Wikidata](https://www.wikidata.org/) · [OpenAlex](https://openalex.org/) · [Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) · [Europe PMC](https://europepmc.org/) · [arXiv](https://arxiv.org/) · [CSRankings](https://github.com/emeryberger/CSrankings)（Emery Berger 等，CC BY-NC-ND 4.0，仅在首次按地区检索时由本机校验缓存，仓库不分发该名录）。

相关开源项目：[comparxiv](https://github.com/temken/comparxiv)（arXiv 版本比较）、[RWCheck](https://github.com/khan-lab/rwcheck) 与 [Retraction Radar](https://github.com/HelenoPaiva/Retraction-Radar)（撤稿筛查）、[paper-fact-check](https://github.com/Biajin-PKU/paper-fact-check)。BylineScope 将署名脚注溯源、盲选表格复算、跨论文图表/段落对照与可验证证据包整合在同一套本地工作流中。
