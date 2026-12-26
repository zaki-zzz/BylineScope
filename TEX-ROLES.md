# 核对 LaTeX 署名声明 / Reading LaTeX byline notes

[English](#english)

## 先试用一份虚构署名

把下面的 UTF-8 源码交给署名核对工具即可。浏览器在本机读取文本。此步骤无需编译器、网络或模型。

```tex
\author{Ada Demo}
\authornote{These authors contributed equally.}
\author{Bo Example}
\authornotemark[1]
\author{Cy Fixture}
\authornote{Corresponding author.}
```

第 2 行明确声明同等贡献，第 4 行把相同脚注关联到第二位。第 6 行单独标注第三位为通讯作者。示例中没有共同第一作者的声明。更换源文件后请核实作者栏、符号、正文是否同时属于同一版本。

## 哪些声明可以读

- 独立的 `\author{姓名}`、通过 `\and` 分开的姓名和姓名后的 `\thanks{声明}`。共享编号只处理简单的 `\authornote` 与 `\authornotemark[n]`。出现标题脚注、其他计数命令、已读通讯标记或不确定的编号时，程序跳过可能受影响的关联。[ACM 类文档第 13–14 页](https://mirrors.ibiblio.org/CTAN/macros/latex/contrib/acmart/acmart.pdf#page=13)解释了为什么同一编号在不同模板设置下可能指向不同脚注。
- 在姓名后使用 `\fnref{标签}` 或 `\corref{标签}`，并通过 `\fntext[标签]{声明}` 或 `\cortext[标签]{声明}` 给出正文。只接受唯一对应的标签和可识别的角色原句。重复标签、星号、邮箱与作者次序都不能单独建立角色。
- 仅识别有限的中英文短句。共同一作、共同末位、通讯、共同通讯和同等贡献分别记录。否定、带问号的声明、复杂命令或多个姓名挤在同一段时可能无法识别。规范化后重名的作者保留在列表中，对应角色暂不绑定。

源码中的姓名和注释是可检查的位置线索。遇到自定义模板、跨文件声明、上标符号、条件分支或复杂标点时，请直接核对同版本 PDF。提取器可能漏掉姓名，不能根据一份局部名册推断全部位次。发给他人之前请检查导出内容中是否包含个人资料。

## English

The six-line example above uses fictional names. Lines 1 and 3 refer to the same equal-contribution note on line 2. The final author has an explicit correspondence note on line 6. Equal contribution alone leaves co-first authorship unresolved.

This browser-only reader recognizes simple `\author`, `\and`, `\thanks` and ACM-style author notes. For explicit labels, pair an inline `\fnref{label}` with `\fntext[label]{...}`, or `\corref{label}` with `\cortext[label]{...}`. Confirm numbered references against the same rendered edition. The [ACM class manual](https://mirrors.ibiblio.org/CTAN/macros/latex/contrib/acmart/acmart.pdf#page=13) describes numbering adjustments.

The reader uses a small vocabulary of explicit English and Chinese statements. It skips unresolved links and leaves duplicate names unassigned. It never expands macros, compiles LaTeX or opens referenced files. Custom styles, nested commands, footnote counters, spelling variants and conditional content can lead to missing or ambiguous results. Always inspect the original byline and notes. Treat the extracted roster as potentially incomplete.

### Interface

`TexRoles.scan(text)` accepts a decoded UTF-8 source string of at most 524,288 UTF-16 code units. The reader stops after the header when it sees a supported body boundary. Limits also apply to structural tokens (80,000), nesting depth (40), recognized authors (512), declarations plus references (1,024), and output items (2,048). Complex or malformed input can return empty arrays and a diagnostic. Oversized or non-string inputs throw.

- `names` contains readable byline names in declaration order. `notes` lists coverage limitations.
- Each entry in `items` carries `name`, `kind`, `authorLine`, `line`, `end`, `basis` and `marker`. Lines start at one. The inclusive `line` to `end` range points to the declaration. `authorLine` points to the name. `basis` is a short matching phrase with normalized spacing. The marker records the linking form or label. `markerLine` locates the command that attaches the note to this author. For a direct note it is the declaration line.
- Role codes are `equal`, `cofirst`, `colast`, `corresponding` and `cocorresponding`. No inference is made from a missing declaration.

Run `node --test tex_role_checks.cjs` to exercise the synthetic examples.
