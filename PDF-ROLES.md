# PDF 首页的署名和脚注 / Byline markers on page one

[English](#english)

## 如何查一条标注

准备同一版本的 PDF 和按原顺序排列的完整署名名单。用 PDF 上的实际姓名写法，保留中间名、缩写和标点。检查高亮时同时看署名栏和脚注，确认符号属于哪个人、是否有多个解释、是否注明了共同第一作者。行号从 1 开始，指本次提取的文字行，与印刷页上的行号可能不同。

内置虚构例子中，Ada Demo 和 Bo Example 名字后都有星号。星号脚注逐一列名，并说明同等贡献。Cy Fixture 在另一条通讯声明中被点名。提取器保留两条同等贡献和一条通讯作者线索。这个例子没有明确的共同一作声明。用其他版本的 Poppler 时，文字分行及序号可能变化。

| 原文形式 | 处理方式 |
| --- | --- |
| `Corresponding author: Cy Fixture` | 按名单中的完整姓名关联。只出现一次明确声明时，姓名和声明可能位于同一行。 |
| `Ada Demo* and Bo Example*` 加 `* These authors contributed equally.` | 用同一个符号关联两位作者，角色为同等贡献。 |
| `示例甲、示例乙为共同第一作者。` | 两人均在名单中且可以逐一对应时，保留共同一作声明。 |
| 同一个星号同时解释单位和角色、同名、否定语句或多条声明粘在一行 | 保留原句节选与待核原因，回看 PDF。 |
| 只有邮箱、单位、数字上标或作者顺序 | 不补全角色。 |

### 范围

- 浏览器在本机处理已提取的文字。每行单独识别，支持常见中英文表述，以及 `*`、`†`、`‡`、`§`、`¶`、`#`、`✉` 等后置符号。直接声明需要完整对应姓名。纯符号关联要求前方有可解析的独立署名行，脚注以同一符号开头。
- 不跨行拼接角色声明。多栏、图像扫描、被拆开的符号、仅在其他页出现的声明、姓名变体和部分中英文表达都可能漏识别。看不到标注时请检查原件。
- 输出节选可能包含联系方式。节选、名单和原件请在自己的设备上保管。反馈软件问题时可用虚构的三人示例替代。
- 省略名单时，只给出可识别的未绑定声明。输入上限为 4,096 行、合计 524,288 个 UTF-16 代码单元和 512 个姓名。单行超过 4,096 个代码单元或内嵌换行时跳过该行，暂停符号关联。每行最多保留六个声明候选，整页至多处理 512 个候选、返回 512 个已绑定项。

## English

Use the complete byline in the spelling and order of the same PDF version. Inspect both the author row and the footnote. Line numbers identify the extracted first-page lines, starting at one. Poppler versions can segment the same text differently.

The synthetic example names Ada Demo and Bo Example in an equal-contribution note. Both names carry an asterisk. The separate correspondence note explicitly names Cy Fixture. The equal-contribution note alone does not establish shared first authorship.

The browser links directly named statements or a leading footnote symbol shared with an earlier byline. Typical Chinese and English expressions for correspondence, equal contribution, co-first, co-last and co-corresponding authorship are supported. Numeric affiliation superscripts, emails and author positions alone never supply a role. Duplicate names, conflicting symbols, mixed roles and qualified wording can leave a statement unbound. With no roster, all detected statements stay unbound.

Multi-column reading order, scan-only PDFs, separated symbols, initials, page breaks and unsupported wording can obscure evidence. The parser never joins statements across rows. Inspect the original before interpreting any result. Excerpts can contain contact information. Keep them private and use fictional inputs in bug reports.

### Offline API and tests

```js
const PdfRoles = require("./pdf_roles.js");
const names = ["Ada Demo", "Bo Example", "Cy Fixture"];
const report = PdfRoles.scan(PdfRoles.demo, names);
console.table(report.items);
```

- `scan(lines, names)` takes one string per first-page bbox line and an array of author names. It returns `items`, `unbound` and `notes`. Each linked item retains a name, role kind, source excerpt, marker and one-based line references. When the name is only found inside the statement, `authorLine` equals `line`. Each declaration stays within a single input row, so `end` equals `line`.
- Limits are 4,096 rows, 524,288 UTF-16 units total and 512 names. Rows over 4,096 units or containing newlines are skipped and symbol links are suspended. At most six candidates per line, 512 per page and 512 linked items are retained. Check `notes` for omissions.
- Run `node --test pdf_role_checks.cjs`. The PDF test uses Python and Poppler to extract the actual first-page layout from `demo_paper.build()`. Set `BYLINE_PYTHON` to the interpreter path if needed. Remaining tests use invented line arrays and a browser-compatible JavaScript environment.
