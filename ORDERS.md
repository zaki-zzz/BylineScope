# Thirteen pairs can reverse. How many can reverse together?

[中文](#中文) · [Numerical input](evidence/outputs03.json) · [Certificates](evidence/orders03.json) · [Protocol and prior work](SPEC.md#shared-orders-under-any-number-of-revisions--任意句数下可共同达到的排名)

Keep 12 published English named entity prediction files fixed. In each of the 186 sentences where the two label versions differ, pick one version and apply it to every file. Starting from the original labels, **ten pairs can reverse at once. This takes at least 26 sentences.** Keeping the original number of reference entities raises that minimum to 29.

From a checkout, use Python 3.10+ and its standard library. The command checks every candidate order and every bound offline.

~~~sh
python -B rank_orders.py
~~~

[The pair study](FIXED.md) found 13 comparisons that can each reverse. Keep the other 53 comparisons fixed and respect transitivity. That leaves 246 orders. Only **228** occur with shared labels. With the reference size fixed, the same 13 comparisons can each reverse, but just **219** orders occur. In the ten-file control, every candidate order occurs.

## A short contradiction

Suppose we want 11 to overtake 06 and 01 to overtake 12. Each can happen separately. The order below even respects all 53 fixed comparisons.

~~~text
08 02 09 01 12 07 11 06 04 03 05 10
~~~

- File 11 starts 38 hits behind 06. To win it can trail by at most five. Its relative hit count must improve by at least 33.
- File 01 starts seven hits ahead of 12. With more predicted entities, it needs a lead of at least eleven hits to win. Its relative count must improve by at least four.
- Together these require 37. For each sentence, add the two changes in relative hits. Take every positive sum and discard the rest. Even this upper bound is only **30**. The two reversals cannot coexist.

## How much editing is enough?

Each list gives the minimum number of edits for **at least** 1, 2, … strict pair reversals. A repeated entry means the same edit budget reaches several targets. Ties keep the starting order. Each row counts distinct orders, not the number of ways to obtain them.

|Start|Files|Keep gold count|Reachable / candidate|Minimum edits|
|---|---:|---|---:|---|
|Original|12|No|228 / 246|1 1 2 5 7 8 12 23 25 26|
|Original|12|Yes|219 / 246|1 1 2 5 8 9 13 25 27 29|
|Revised|12|No|228 / 246|1 1 2 3 8 9 18 24 27|
|Revised|12|Yes|228 / 246|1 2 2 3 8 9 19 28 37|
|Original|10|No|14 / 14|1 2 5 8|
|Original|10|Yes|14 / 14|1 2 5 8|
|Revised|10|No|14 / 14|1 3 12 15|
|Revised|10|Yes|14 / 14|2 3 12 22|

These eight settings reuse the same files. Files 11 and 12 include overlapping predictions. The first ten contain flat spans. All results concern exact matches of entity boundaries and type on the archived projection. A partial revision is hypothetical. The counts say nothing about how likely any revision is, the quality of an annotator or whether a published claim is wrong.

## Check the boundary at 26

~~~text
Original     08 02 09 06 12 01 07 11 04 03 05 10
26 changes   08 12 09 02 11 07 01 06 04 03 05 10
~~~

The second line is the only order with ten reversals among the 246 candidates. Take three copies of effect 10, two of 11, three of 69 and four of 70. Take one each of effects 15, 19, 21, 23, 24, 34, 36, 38, 43, 47, 49, 60, 62 and 78. Indices here start at one in `projection.effects`. The reference has 5,656 entities. Hits for files 01 through 12 are 5200, 5230, 5096, 5138, 4562, 5201, 5191, 5267, 5246, 4135, 5197, 5216.

Why can't 25 edits work? Four required changes in hit differences for 09 over 02, 11 over 07, 07 over 01 and 01 over 06 have lower bounds 3, 26, 2 and 6. Multiply these inequalities by 1, 4, 5 and 3. Their sum must reach 135. Give each edit four units and add every positive excess over four available across the whole pool. The excess totals 34. At 25 edits that gives at most 134. The test in [test_order_proof.py](test_order_proof.py) checks the arithmetic.

## What the verifier checks

1. A file with H hits, p predictions and g reference entities scores 2H/(p+g). For j to precede i, Hⱼ − Hᵢ must exceed (pⱼ − pᵢ)Hᵢ/(pᵢ+g) if this reverses their starting order. Otherwise equality suffices. Exact extrema of Hᵢ/(pᵢ+g) follow by taking positive or negative changes in Hᵢ − q(pᵢ+g) until the extremal residual is zero. Denominators are positive. The resulting integer threshold has lower endpoint L and upper endpoint U.
2. Lock a pair if its best possible hit difference falls below the lowest threshold for reversal. Enumerate every permutation respecting those locks. Check that each unlocked pair reverses in at least one verified order, even under the fixed-size restriction.
3. The eight entries in `orders03.json` specify start (0 original, 1 revised), files, fixed and rows. Each row has an order, a witness vector of 94 effect counts or null, and a proof. Check all counts against multiplicities, recompute the common reference and exact order, and verify the minimum cost or impossibility.
4. Write necessary inequalities as Ax ≥ b over integer counts x in a box. For a fixed total include both signs of the zero reference change. Scan adjacent unlocked comparisons in the requested order and require Hⱼ − Hᵢ ≥ L. A `pair` node splits into ≥ L+1 or a check that L itself meets the threshold by cross multiplication. A `box` node splits a variable at an integer. Positions in the nodes start at zero. Both children must pass.
5. A `dual` leaf gives nonnegative integers d and weights w. Then d times the number of edits is at least w·b − max((wA − d)·x), maximizing over the current box by taking one endpoint per variable. For d = 0 a positive bound proves impossibility. For d > 0 the bound must exceed d times the witness cost minus d. This excludes every smaller integer cost.

[Discovery](checks/rank_orders/generate.py) used NumPy 2.4.6 and highspy 1.16.1. To regenerate, create an empty directory, copy `evidence/outputs03.json` into it and use the commands below with that directory named `trial`. Alternative optimal witnesses are allowed. Only the independent [integer verifier](order_proof.py) determines acceptance.

~~~sh
python checks/rank_orders/generate.py trial/orders03.json
python rank_orders.py --directory trial
python -B -m unittest test_order_proof test_rank_changes
~~~

Development and verification used AI assistance.

## 中文

[逐对计算](FIXED.md#中文)表明，12 份公开英文实体识别预测有 13 对可以分别反转。**所有文件共用一份标注时，从原版出发最多同时反转 10 对，至少要改 26 句。** 若参考实体总数必须维持 5,648，则至少改 29 句。

~~~sh
python -B -X utf8 rank_orders.py --zh
~~~

每句可在两版标注之间二选一。保留 53 对不会反转的先后关系，再要求排名有传递性，留下 246 种候选顺序。其中 228 种可达。固定实体总数后，仍然是同样的 13 对能分别反转，可达顺序却只剩 219 种。只看前十份没有重叠预测的文件，14 种候选顺序全部可达。

**手算一个反例。** 要让 11 号超过 06 号，二者的命中数之差至少要改善 33。要让 01 号超过 12 号，至少改善 4。两项合计需要 37。把每句在这两项上的变化先相加，再挑出所有正值求和，最多只有 30。因此这两次反转无法同时发生。

**为什么至少 26 句？** 唯一能反转 10 对的候选顺序要求四组命中数差至少改善 3、26、2、6。分别乘以 1、4、5、3 后相加，至少需要 135。每句先计 4 分，再加上所有句子超过 4 分的部分，后者合计 34。换 25 句最多得到 134。上文给出 26 句可行改法及其命中数，程序用整数核验每种顺序的下界与实例。

上表从左至右给出起点、文件数、是否固定参考实体数、可达与候选顺序数，以及至少反转 1 对、2 对直到上限分别需要改几句。平局保留起点顺序。最后两份文件有重叠预测。只比较存档中类型与边界都吻合的实体。中间改法均为假设，不能据此估算真实改标概率或评价研究人员。开发与核验有 AI 辅助。
