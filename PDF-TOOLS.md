# Windows 可选 PDF 支持 / Optional PDF tools on Windows

查书目、使用虚构示例和导出清单都可以跳过这一步。[浏览器阅读器](READER.md)可以直接读取本地 PDF。服务端读取、在线首页和复算 PDF 表格需要 Poppler 的 `pdftotext` 和 `pdftoppm`。如果已经装好两个工具且应用能识别它们，直接使用即可。

1. 在 Windows x64 电脑上把 BylineScope 完整解压到自己能写入的短路径，例如 `D:\Apps\BylineScope`。建议路径仅含英文、数字和常用英文符号。某些 Windows 环境下，Poppler 从含中文的路径加载部分字符映射时会出错。
2. 在解压目录双击 **install-pdf.cmd**。脚本优先使用便携包的 Python，也可使用系统 Python 3.11 及以上版本。查看下载地址、大小、校验值和目标路径，输入 `y` 并回车才会联网。直接回车即可取消。
3. 待显示安装成功，退出并重新运行 **start.cmd**。在「论文复算」打开虚构示例，试读表格和 PDF 首页。

下载内容为 [oschwartz10612 的 Poppler Windows 构建 v26.09.0-0](https://github.com/oschwartz10612/poppler-windows/releases/tag/v26.09.0-0)，与本项目 Windows 测试使用的版本一致。GitHub 接收下载请求，脚本不会上传论文。ZIP 共 43,709,956 字节，建议预留 200 MB 空间。脚本校验下方 SHA-256 并保留发行包中的全部文件。仅安装至当前项目的 `pdf-tools` 文件夹，无需管理员权限，不更改系统 PATH。

```text
7a6f256a0ddf7536182246a5733331bf4677cbcc34f4663774947ad34556c8d0
```

若下载或校验失败，请检查网络和可用空间后重试。已有 `pdf-tools` 会使安装停止。需要替换时，先退出程序，把原目录移到其他位置备份。卸载本地组件时同样只需移走该目录。请只打开可信的 PDF。

## English

Metadata searches, synthetic previews and list exports work without this step. The [browser reader](READER.md#english) opens local PDFs directly. Server extraction, public PDF retrieval and table checks use Poppler. Skip setup if the app already finds both tools.

1. Extract the whole release into a writable folder on Windows x64. Prefer a short ASCII-only path such as `D:\Apps\BylineScope`. Some Windows configurations cannot load all Poppler character maps from paths containing non-ASCII characters.
2. Run **install-pdf.cmd**. It uses the portable Python runtime if present or system Python 3.11+. Check the displayed source, size, digest and destination. Enter `y` to connect to GitHub. Press Enter to cancel.
3. After installation, restart **start.cmd**. Try the synthetic paper in **论文复算** and check the rendered first page and table.

The linked third-party Windows build matches the project’s Windows CI pin. GitHub receives a download request. No paper is sent. Allow 200 MB for setup. The script verifies the 43,709,956-byte ZIP against the SHA-256 above and keeps the entire distribution under `pdf-tools`. It requires no administrator rights or system PATH changes. The executables are in `pdf-tools/Library/bin/`.

If a transfer or checksum fails, check connectivity and free space before retrying. Setup leaves any existing `pdf-tools` untouched. To remove or replace it, close the app and move that folder to a backup location. Use trusted PDF files.
