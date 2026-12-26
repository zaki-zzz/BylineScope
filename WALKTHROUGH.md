# 离线自测 / Offline walkthrough

[English](#english)

先用一张虚构的纸飞机计时表，检查电脑能否读取 PDF、定位数字、复算、生成复核包并识别被替换的文件。无需登录、联网或运行 AI。演练只读取内置虚构样例。

## 运行一次

也可以启动本机服务，到「论文复算」点「运行离线自测」。解压下载的 ZIP，打开里面的 `index.html`。每次点击只处理内置样本，生成的文件与命令行版本相同。

解压下载包，在含 `walkthrough.py` 的目录打开终端。以下命令只需选一条。输出目录由程序创建。如果 `flight-demo` 已存在，请换用新名字。

**Windows 便携版 / Windows portable**

```powershell
.\runtime\python.exe -B -X utf8 walkthrough.py --out flight-demo
```

**Windows 通用版 / Windows with Python 3.11+**

```powershell
py -3 -B -X utf8 walkthrough.py --out flight-demo
```

**macOS / Linux**

```sh
python3 -B -X utf8 walkthrough.py --out flight-demo
```

看到 `PASS` 后，用浏览器打开 `flight-demo/index.html`。保留五个文件在同一目录，网页就能用相对路径链接到所有材料。可以复制整个目录到其他电脑。演练不启动网页服务。

## 怎么看结果

1. 点开 `paper.pdf`，查看第 1 页表 1 的 Glider 行。左右两次时长为 2.0 和 6.0 秒。假设两次权重相等，均值为 4.0 秒，表中故意写成了 4.8 秒。导读会显示本机实际提取的行号和数字位置，均从 1 开始。
2. 查看导读里的两个区间。假设按最近的 0.1 秒舍入，包括端点，均值的可能范围是 3.95–4.05 秒，报告值的范围是 4.75–4.85 秒。两段范围没有重叠。
3. 程序从 `replay.zip` 中只读取 `receipt.json`，调用本机安装包中的校验器重新提取 PDF 并复算。原件复算通过，表示同一组输入能重现这个差异。
4. 点开 `changed.pdf`，其中 4.8 已改成 4.0。原凭据在复算前就拒绝这份替换件，因为它的文件摘要已经不同。这个反例可以区分「文件相同」和「算术相符」。

摘要只能核对字节是否一致。正式核对还应确认原件、版本、公式、条件和舍入方法。本机演练没有测试在线数据库、AI 服务或图片渲染。

## 缺少 PDF 组件时

演练只需 Poppler 的 `pdftotext`。Windows 可参考 [PDF 组件说明](PDF-TOOLS.md)，运行 `install-pdf.cmd`。macOS 可用 `brew install poppler`，Debian / Ubuntu 可用 `sudo apt install poppler-utils`。**安装组件时可能需要联网**。安装后重开终端，以同一 Python 运行 `check_setup.py` 检查。不同提取工具或版本可能影响换行，请保留工具版本信息。

## English

In the local app, click **PDF arithmetic → Download test ZIP**. Extract the archive and open `index.html`. The server runs a separate local process on the fixed example and ignores any open documents. Alternatively, use the CLI below.

Use one of the commands above in the extracted app directory. The walkthrough needs Python 3.11+ or the Windows portable runtime and Poppler's `pdftotext`. It reads only the included fictional paper. No web server, remote lookup or AI account is used. If the PDF utility is missing, follow [Windows setup](PDF-TOOLS.md), use `brew install poppler` on macOS or `sudo apt install poppler-utils` on Debian / Ubuntu. Installing dependencies may require internet access.

Choose an unused output name under an existing directory. On `PASS`, open `flight-demo/index.html` locally. Keep its four linked files in the same folder.

- **paper.pdf** shows a synthetic Glider row on page 1. The equal-weight mean of 2.0 s and 6.0 s is 4.0 s. The reported 4.8 s is deliberately inconsistent. The page displays the actual extracted line and numeric token positions, starting at one.
- **replay.zip** contains the replay kit. The walkthrough reads its **receipt.json** as data, saves a copy next to the ZIP and calls the installed verifier. No code inside the archive is run. The verifier reads the PDF again and reproduces the discrepancy.
- **changed.pdf** replaces 4.8 with 4.0. The arithmetic now agrees, but the original receipt rejects the changed bytes. The exercise passes only if the original replays and this second check rejects the replacement for the expected reason.

The guide displays both rounding intervals and the SHA-256 digest for each linked file. Digests compare bytes. They cannot establish the validity of a formula or the provenance of a document. Review source versions, weights, units and rounding assumptions independently.
