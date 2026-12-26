# 署名和声明的原图对照 / Byline and statement crops

[English](#english)

## 读图

上方绿色高亮对应首页的署名行，下方琥珀色高亮对应声明行。P1 表示文件首页，L5 表示文字层提取结果中自 1 起算的第 5 行。同一视觉行可能被拆成几段，提取行号会随排版和 Poppler 版本而变化。

先看姓名旁的符号，再看脚注是否使用相同符号，最后读完整声明。例如，虚构示例中 Ada Demo 旁有星号，脚注说 Ada Demo 和 Bo Example 贡献相同。单独这句话没有说明共同第一作者身份。若声明和姓名来自同一行，上下两幅会重复这行，只有一处来源。

## 图像来自哪里

- 浏览器截取已经渲染的 PDF 首页像素，用行框定位，分别缩放两块图，再叠加半透明效果的高亮和双语行号。正文、符号和署名来自原图。脚本不重排文字，不请求远程服务。
- 上下两块保持各自的比例，缩放倍率可以不同。每行单独高亮。裁剪保留邻近空白和少量上下文，遇到相邻的独立文字框被截断时会尽量收窄边缘。读者仍需回看整页、其他列和后续脚注。
- 图中可能包含同一行的其他姓名、邮箱或相邻文字。导出 PNG 前先检查内容和分享权限。截图包含缩放及标注，无法替代原件或证明署名身份。建议另存原件版本与 SHA-256，避免在公开问题中附真实论文或作者资料。
- 输入首页每边最多 4,096 像素，最多 4,096 行。声明最多连续 12 行。缺少坐标、选区越界、跨度过大、明显跨列或图片不可读取时应回到原件查看。画布最大为 1,664 × 1,472 像素。扫描件缺少文字层时无法自动定位。

## English

The green panel shows the first-page byline. Amber marks the statement, one line at a time. P1 means the first PDF page. L5 refers to the fifth extracted line, counting from one. One printed line may produce several text boxes, and extraction order can vary across Poppler versions. Two panels showing the same line count as one source.

Compare the symbol next to the name with the footnote and read the entire statement. In the fictional example, a star links Ada Demo to an equal-contribution statement with Bo Example. It does not establish shared first authorship on its own.

The browser crops pixels from the rendered page and applies highlights and labels locally. The two panels can use different magnifications. Margins preserve a little context and shrink to avoid partial neighbouring words where possible. Crops may contain other names, email addresses or unrelated text. Check the full document and sharing permissions before saving or distributing a PNG. Keep the version and original file digest separately.

Source images are limited to 4,096 pixels per side and 4,096 text lines. A note may cover at most 12 consecutive lines. Unreadable images, missing or invalid boxes, widely separated lines and some cross-column layouts require direct inspection. The maximum canvas is 1,664 × 1,472 pixels. Scans without a text layer cannot be located automatically.

## 接口 / API

`RoleClips.plan(width, height, lines, item)` computes pixel geometry. Each line supplies `x`, `y`, `w` and `h` in the source image. `item.authorLine`, `item.line` and `item.end` are one-based, inclusive indices. `await RoleClips.render(img, lines, item)` accepts a decoded local image and returns a canvas. The caller can use `canvas.toBlob(callback, "image/png")` after the reader requests an export.

`node --test role_clip_checks.cjs` runs offline geometry and error-handling checks without a browser.
