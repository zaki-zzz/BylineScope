# 两幅论文插图怎样比对 / Comparing two figure regions

## 如何阅读结果

先在两侧框出对应的图或子图。尽量保留完整的数据区域，避开旁边的标题、图注、分页线与周围其他图。程序只处理传入的两块像素。在批量模式下，每一对都使用相同规则。

| 页面结果 | 复核建议 |
| --- | --- |
| 外观相似，需看原图 | 移动对齐滑杆，检查独特的点、曲线、误差条和细节。回看图注、版本、引用、许可和数据来源。 |
| 未达到相似阈值 | 复查对应子图是否框齐，尤其是长宽比差异较大时。局部重叠、遮挡和大幅裁切都可能漏检。 |
| 细节不足 | 换用更清晰或更完整的区域。空白、极小图、孤立直线或只有坐标框的区域可能缺乏可供比对的特征。 |

**同图可以有合理出处。** 例如，两篇文章都引用同一基准图，或预印本和正式版沿用同一插图。相似度描述选区的视觉对应程度。它没有估计造假概率，也没有识别作者、数据归属或动机。即使输入像素完全相同，纯色图仍会显示细节不足。

## 处理方法

1. `FigureMatch.compare(a,b)` 接收两个宽高各为 1–480 像素的 RGBA 选区，数据类型为 `Uint8ClampedArray`。将透明色叠在白底上，检查周边是否接近纯色，按行列去掉近乎空白的边缘。浅色边缘允许更多杂点，深色边缘要求更均一，以免把坐标轴当成外边距。去边后任一边少于 24 像素时停止计分。
2. 以覆盖面积为权重重采样到 64 × 64。识别亮底或暗底图，按通道估算重复的行列背景并扣除，减弱共用坐标轴与网格的影响。对结果轻度平滑，仅使用中间 56 × 56 区域计分。照片等连续色调区域按各通道均值居中。对比度低、强边缘分布过窄或覆盖区域过少时返回细节不足。
3. 对 B 搜索八种朝向。分别尝试不翻转和水平翻转，每种再尝试顺时针 0°、90°、180°、270°。先按长宽比偏差排除不适合的方向，再取综合相似度最高者。所有方向都超限时，保留得分最高的预览，并标明比例差异。对称图可能有多种同分方向，程序仅展示其中一种。
4. 结构相似度为截幅 RGB 特征向量的余弦相似度，负值按零计。前景重合使用局部边缘强度图，按对应位置取较小值，求和乘二，再除以两幅图边缘总强度之和。空白背景不会凭面积抬高重合值。两项指标均在 0 到 1 之间。长宽比偏差为 1 减去变换后两幅图中较小宽高比与较大宽高比的比值。

`figure-match/1` 的候选条件须全部满足。结构相似度至少 0.78，前景重合至少 0.72，综合相似度（结构 60% 加前景 40%）至少 0.83，长宽比偏差至多 0.12。判断使用未舍入值，报告保留五位小数。**阈值源自合成测试中的工程取舍，未用真实论文总体校准。**

### 报告与坐标

- `a` 和 `b` 是各自传入小图中的整数像素矩形，左上角为原点，包含 `x, y, width, height`。坐标不直接对应原 PDF 点位。先分别裁剪，再按 `mirror` 左右翻转 B、按 `rotation` 顺时针旋转 B，最后缩放到共同的显示尺寸。
- `exact` 只比较传入选区的尺寸与原始 RGBA 字节。压缩方式、整份文件的字节和来源需要另行核对。细节不足时 `score`、`structure`、`overlap`、`aspectDelta` 为 `null`，朝向字段为默认值。
- 相同模板、背景、标注或常见纹理仍可能误报。该方法不搜索任意角度、透视变换或一张大图中的任意子区域。建议保留两份原件、框选位置、原始图注与复核笔记，单独解释数据是否相同。

## English

Select corresponding regions, ideally one panel per side. Avoid surrounding titles and unrelated panels. The comparison runs on two local pixel arrays. A **candidate** calls for checking distinctive points, error bars and curves against the original figures, captions, references and data. **Different** means the current regions missed a threshold. **Insufficient** means the visible detail did not support a score. Shared sources, legitimate reuse and preprint versions can explain a match. Scores are visual similarities with no statistical calibration for misconduct.

`FigureMatch.compare(a,b)` accepts two objects with integer `width` and `height` from 1 to 480 and a row-major RGBA `Uint8ClampedArray` in `data`. It uses no DOM, external libraries, storage or network. The method composites alpha on white and trims near-solid margins. It area-averages to 64 × 64, estimates a repeating grid from row and column percentiles on flat backgrounds, smooths the result and scores the central 56 × 56 samples. Very small, low-contrast, sparse and nearly linear inputs can abstain.

The output rectangles `a` and `b` use integer pixels in the supplied regions, before rotation. Crop both, horizontally reflect cropped B if `mirror` is true, then rotate it clockwise by `rotation` degrees and scale both to the same display dimensions. The search considers eight orientations, including both reflections and quarter turns. Orientation ties can occur for symmetric panels. `exact` describes equality of the submitted RGBA bytes and dimensions, including hidden transparent RGB. A pair of blank regions can be exact and still lack evidence to score.

| Output | Measure | Candidate rule |
| --- | --- | --- |
| `structure` | Nonnegative part of cosine similarity on clipped RGB features | ≥ 0.78 |
| `overlap` | Twice the sum of per-pixel minimum edge strengths, divided by total edge mass in both regions | ≥ 0.72 |
| `score` | 0.60 × structure + 0.40 × overlap | ≥ 0.83 |
| `aspectDelta` | One minus the smaller aligned aspect ratio divided by the larger | ≤ 0.12 |

The best scoring orientation within the aspect limit is used. If none passes, the highest scoring preview is retained with reason `aspect`. All thresholds must pass before rounding. Scores are reported to five decimal places. An abstention has null metrics and a default orientation. These engineering thresholds were chosen with synthetic fixtures. Common layouts can cause false matches. Occlusion, severe cropping, arbitrary rotations, perspective and partial reuse can be missed. Compare the original sources independently.

## 离线测试 / Offline tests

```sh
node --test figure_checks.cjs
```

测试使用程序生成的图表与纹理，涵盖八种朝向、亮度、缩放、透明边、同轴不同曲线、纯网格以及 40 组固定种子的散点图与对应反例。测试无需下载论文。各组共用同一绘图程序，不能据此估计真实场景准确率。

The tests use generated charts and textures, including 40 seeded transformed pairs and 40 controls drawn on the same scatter-plot grid. This checks regression behaviour within one synthetic generator. It does not measure performance on a real publication corpus. For related work on scientific image verification, see [sciint](https://github.com/danielmoreira/sciint).
