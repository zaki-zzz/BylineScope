# Windows x64 便携版 / Windows x64 portable app

## 下载与运行

只想看本地 PDF 时，解压后打开 [浏览器阅读器](READER.md) 即可。For local files, you can open `index.html` directly. [Browser reader](READER.md#english).

1. 在[发布页](https://github.com/zaki-zzz/BylineScope/releases)下载 **Windows x64** 便携 ZIP 和同名 `.sha256`。在 PowerShell 用 `Get-FileHash -Algorithm SHA256 .\下载的文件.zip` 比对摘要。普通源码 ZIP 需要另装 Python。
2. **全部解压**到一个新的本机文件夹，打开 `BylineScope`，双击 **start.cmd**。内置 Python 无需安装或管理员权限。等待浏览器打开。如果没有自动跳转，复制窗口中的 `http://127.0.0.1:端口/` 到浏览器。保持窗口打开，按 Ctrl+C 停止。
3. 点击「试用虚构示例」即可离线体验。查询外部书目和论文需要联网。更新时把新版本解压到新目录，分别保存自己的报告和资料。

### 可选 PDF 组件

如已有可用的 Poppler，程序可以直接从 PATH 找到。否则可双击 **install-pdf.cmd**，检查下载来源和安装目录，选择是否从 [GitHub 的 Windows 构建](https://github.com/oschwartz10612/poppler-windows/releases)下载。安装后重启应用。也可以自行把完整的 Poppler `Library` 文件夹放入 `BylineScope\pdf-tools\`。请保留依赖文件。便携启动器优先使用同一目录下的 `pdf-tools\Library\bin\pdftotext.exe` 和 `pdftoppm.exe`，只修改本次进程的 PATH。

在解压后的 `BylineScope` 文件夹打开 PowerShell，可执行以下离线检查。第一项允许缺少 PDF 工具，第二项要求两项工具都能读取虚构 PDF。

```powershell
.\start.cmd --check
.\start.cmd --check-pdf
```

## English

Download the **Windows x64** portable ZIP from [Releases](https://github.com/zaki-zzz/BylineScope/releases) and compare its SHA-256 with the matching checksum file. Extract all files into a fresh local directory. Open `BylineScope` and double-click **start.cmd**. The app runs its private Python interpreter. No admin access, Python installation or network connection is needed to launch the synthetic examples. Public catalog lookups require a network connection.

If the browser stays closed, open the printed loopback URL. Keep the console open and press Ctrl+C to stop. To update, extract to another new folder. Keep your reports separately.

**Optional PDF support.** The app can use Poppler on PATH. Double-click **install-pdf.cmd** for a separate, opt-in download from the [Windows build project](https://github.com/oschwartz10612/poppler-windows/releases). Restart after setup. For offline setup, copy a trusted Poppler `Library` folder with its dependencies into `BylineScope\pdf-tools\`. The launcher prepends this copy to the child process PATH if both executables are present in `pdf-tools\Library\bin`. From PowerShell, `.\start.cmd --check` checks the interpreter and reports PDF support. Use `.\start.cmd --check-pdf` to require working PDF tools.

## 从源码复现 / Rebuild from a trusted checkout

以下命令需要 Git 和 Python 3.11+。签出待构建的发行标签，使用新的输出文件名。构建器只读取指定的源码 ZIP，不扫描工作区。想离线构建可提前下载下方官方嵌入版，并在构建命令后加上 `--runtime python-3.14.11-embed-amd64.zip`。两种方式都核对同一个 SHA-256。

Check out the release tag, then use Git and Python 3.11+ with fresh output filenames. The builder reads a trusted Git archive and writes the Windows ZIP and its checksum. For offline builds, append `--runtime python-3.14.11-embed-amd64.zip` using the official archive below. Both download and local modes verify the same SHA-256.

```sh
git archive --format=zip --prefix=BylineScope/ -o source.zip HEAD
python windows_portable.py source.zip BylineScope-win-x64.zip
python -B -m unittest test_windows_portable
```

- 上游运行时 / Runtime — [CPython 3.14.11 Windows embeddable package (64-bit)](https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip) · [官方校验表 / Official checksums](https://www.python.org/downloads/release/python-31411/) · [Python 嵌入版说明 / Embedding guide](https://docs.python.org/3.14/using/windows.html#the-embeddable-package)
- Python ZIP SHA-256 — `52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964`
- 构建器保留 `runtime/LICENSE.txt`，记录来源到 `runtime/ORIGIN.txt`，在 `runtime/python314._pth` 末尾添加应用目录 `..`，并替换源码包中的 `start.cmd`。便携包内不含 Poppler。
- The builder retains `runtime/LICENSE.txt`, writes `runtime/ORIGIN.txt`, appends the app directory `..` to `runtime/python314._pth` and replaces the source launcher. It includes no Poppler binaries. The ZIP stores files in sorted order using fixed metadata and preserves the source commit ID in the archive comment.
