# 跨论文图像对照 / Compare figures across papers

## 两分钟体验

解压后打开 `index.html`，进入「图像对照」，点「试用虚构图表」。A 是原图，B1 是翻转后缩小的版本，B2 沿用相同的坐标轴，换了一组数据。依次点两条逐对结果。移动滑杆查看柱高、折线和坐标轴，再点「看绝对差值」。比较结果只描述选区外观，不能判定一图多用是否具有合理出处。

![原图与缩小翻转后的虚构图表，面板中可框选局部。Synthetic chart and mirrored example.](figure-example.png)

## 用自己的材料

直接双击 `index.html`，浏览器使用随包附带的 PDF.js 在本地读取 PDF。运行本机服务时也可以选择浏览器读取，或使用已安装的 Poppler。每次载入一份 PDF 时会固定本批次的引擎。读取失败不会自动改用另一个引擎。切换后请重新选择文件。

1. A、B 两侧各选一组。可选 1 至 8 张静态 PNG 或 JPEG，也可选择一份 PDF。PDF 请先填页码再选文件。例子 `2,4-6` 读取物理页 2、4、5、6。页码从文件第一页开始，可能与页脚印刷页码不同。若要改页码，重新选择文件。每侧最多 8 页，支持第 1 至 160 页。替换失败或取消会保留先前材料。
2. 若页面有多张子图，分别在两侧拖动框选对应区域。也可用像素坐标输入左上角 X、Y、宽、高，点「应用范围」。坐标基于浏览器展示所用的图像像素，原点在左上角。点「整图」恢复。给每张图填写版本、图号与来源，切换下拉菜单可设置另一张。
3. 点「比对当前两图」或「逐对比对」。后者跨 A、B 两组生成最多 64 对，在候选、未达到阈值和细节不足三类中分别排序。整页的相似可能来自同一版式，整页的差异也可能掩盖局部相同之处。程序不会自动分割所有子图。请在原来的清晰区域再次框选。
4. 对齐预览会去除部分外边缘，尝试 B 的水平翻转与四种直角旋转，缩放到与 A 相同的尺寸。滑杆控制 B 在叠图中的比例。灰度差异图用 RGB 三通道绝对差中的最大值，乘以 1、4 或 16 后截断到 255。黑色表示当前渲染下像素一致，白色表示达到显示上限。倍率仅影响可视化，缩放、压缩、字体和抗锯齿都会影响亮边。PNG 保存的是当前视图。
5. 可保存「本对 JSON」、整批 JSON 或加入[证据包](BUNDLE.md)。报告记录源文件 SHA-256、PDF 页码和渲染引擎、选区、分析像素摘要、方向、数值与阈值。**不会自动附带图片或 PDF**。如需他人查看原始资料，先核对授权及隐私，再自行提供文件或公开链接。批次号与文件摘要用于区分对象，请勿在定位栏填写私密路径。

## 交给另一位读者复现

另一位读者用同一版本的工具，将相同原件载入 A、B 两侧。PDF 需包含原记录的指定页。点「从本对 JSON 复现」，选择导出的单对 JSON。也可以从证据包的 `data/items/` 中取出对应的单对记录。批次 JSON 不能直接回放。

PDF.js 与 Poppler 渲染同一页时可能得到不同的像素。请查看两侧预览下的引擎名称，分别与 JSON 中的 `left.engine`、`right.engine` 核对。早期 PDF 记录没有此字段，按 Poppler 处理。引擎标签不匹配时，先切回原引擎再载入文件。即使标签相同，字体、浏览器或 Poppler 版本变化仍可能改变像素。

程序先比对原件摘要、材料类型、页码、引擎和渲染尺寸，确认框选范围有效，再按原坐标重新计算。结果区分原件不匹配、分析像素变化、匹配结果变化与复现成功。成功复现只表示关键计算字段一致，不校验原始图注、意见、定位文字、授权或历史。复核整份文件是否和先前副本一致，另用独立保存的 ZIP 摘要。

## 保存范围与限制

图片只在浏览器内解码。单图最多 12 MiB、2400 万像素，边长不超过 12000，单组图片合计不超过 48 MiB。渲染长边上限 1800，分析选区长边上限 480。PDF 单份最多 24 MiB。浏览器模式直接在本页处理文件。选择 Poppler 时，浏览器会为每个选中页将文件传给同一台电脑上的服务临时读取。页面不向第三方传输图片或 PDF。清空材料后，另存的证据包快照仍留在本次会话中。关闭标签页后，已下载文件仍会保留。详情见[算法、误差与合成测试](FIGURE-METHOD.md)。

## English

Open **图像对照 → 试用虚构图表** in the extracted app. Compare the mirrored, resized B1 and the same-axis, different-data B2. Use **看绝对差值** to inspect a grayscale map of the largest absolute channel difference. The 1×, 4× and 16× display gains do not change the scores.

Open `index.html` directly to work offline with the bundled PDF.js reader. When running the local app, choose browser rendering or the installed Poppler tools. Browser mode keeps the PDF in the browser. Poppler mode sends the PDF to the loopback service once per selected page. Each import uses one renderer throughout. Failures never trigger a switch to the other renderer.

Choose up to eight PNG or JPEG files per side or one PDF of up to 24 MiB per side. For a PDF, enter page numbers such as `2,4-6` before choosing the file. Use physical pages 1–160 and up to eight per side. Drag over corresponding panels or enter pixel coordinates. Use **比对当前两图** for the selected pair or **逐对比对** for up to 64 pairs. Inspect the source, captions, references and any reuse permissions.

PDF.js and Poppler can produce different pixels. For replay, match each preview's engine to `left.engine` and `right.engine` in the saved record. Legacy PDF records use Poppler. If the labels differ, switch to the original renderer and reload the files. Fonts, browser versions and Poppler versions may still affect the pixels.

**本对 JSON** exports one comparison, without embedding the originals. With the same inputs loaded on the same sides, select **从本对 JSON 复现** and load this single-pair record to replay the crop and comparison. The replay checks source bytes, page, dimensions, crop bounds, sampled pixels and match fields. It does not certify human annotations or publication history. Scores are heuristic rankings. The [method note](FIGURE-METHOD.md#english) describes synthetic tests and failure modes.
