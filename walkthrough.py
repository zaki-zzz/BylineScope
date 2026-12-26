"""Generate a synthetic paper, replay its table check and reject a changed PDF."""
import argparse
import base64
from decimal import Decimal
from hashlib import sha256
from html import escape
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
import zipfile

import check_setup
import demo_paper
import evidence_pdf
import recheck
import target_check


class SelfTestError(RuntimeError):
    pass


POPPLER = (
    "需要 Poppler 的 pdftotext。Windows 可运行 install-pdf.cmd，"
    "macOS 可用 brew install poppler，Debian / Ubuntu 可用 sudo apt install poppler-utils。"
    "\nInstall Poppler, then run check_setup.py with the same Python interpreter. "
    "See PDF-TOOLS.md for Windows setup."
)


def exercise():
    """Only the fixed demo paper is accepted. No input paths, URLs or model calls."""
    check_setup.enable_local_pdf()
    if not shutil.which("pdftotext"):
        raise SelfTestError(POPPLER)
    paper = demo_paper.build()
    handle = evidence_pdf.parse(paper)
    try:
        response = target_check.check({
            "key": handle["key"], "engine": "local", "op": "mean",
            "anchor": "Glider", "page": 1, "value": "4.8",
        })
    finally:
        evidence_pdf.forget(handle["key"])
    if (response["state"] != "computed" or response["model_called"]
            or response["engine"] != "local"):
        raise SelfTestError("未能在本机定位 Glider 行。 / Could not resolve the Glider row.")

    archive = base64.b64decode(response["archive"], validate=True)
    # Use only the JSON. Never extract, import or execute anything from the ZIP.
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.testzip() is not None or z.namelist().count("receipt.json") != 1:
            raise SelfTestError("复核包校验失败。 / Replay archive check failed.")
        record = z.read("receipt.json")
    receipt = json.loads(record)
    result = recheck.verify(receipt, paper)  # extract again, independent of the cached PDF
    if (result != response["result"] or receipt["checksum"] != response["checksum"]
            or result["op"] != "mean" or result["inputs"] != ["2.0", "6.0"]
            or result["expected"] != "4.8" or Decimal(result["value"]) != 4
            or result["status"] != "outside"
            or Decimal(result["range"][1]) >= Decimal(result["reported_range"][0])):
        raise SelfTestError("复算与虚构样例不符。 / Unexpected result for the synthetic row.")

    # The demo prints one literal 4.8. Equal-length replacement preserves PDF offsets.
    if paper.count(b"4.8") != 1:
        raise SelfTestError("样例格式已改变。 / Demo format changed.")
    changed = paper.replace(b"4.8", b"4.0")
    try:
        recheck.verify(receipt, changed)
    except recheck.Problem as exc:
        if str(exc) != "different PDF bytes":
            raise
    else:
        raise SelfTestError("换件测试失败。 / Changed PDF was accepted.")
    return {
        "paper.pdf": paper, "changed.pdf": changed,
        "receipt.json": record, "replay.zip": archive,
    }, result


STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f3f4ee;color:#182e2b;font:16px/1.6 system-ui,"Microsoft Yahei",sans-serif}
main{max-width:940px;margin:auto;padding:32px 24px}
header{background:#123e39;color:white;padding:30px 34px;border-radius:18px}
header small{letter-spacing:.12em;color:#cee58b;font-weight:700}
h1{font-size:clamp(24px,4.5vw,39px);line-height:1.25;letter-spacing:-.02em;margin:.48em 0 .3em}
h2{font-size:21px;margin:0 0 .75em}
p{margin:.7em 0}header p{margin:0}
article,.files{margin-top:16px;border:1px solid #d5ded4;background:white;border-radius:16px;padding:24px 30px}
[lang=en]{display:block;color:#44605b;font-size:.92rem}
header [lang=en]{color:#d5e4df}
a{color:#16594d;font-weight:700;text-underline-offset:4px}
.split{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:18px 0}
.reading{background:#e4f2eb;padding:14px 19px;border-radius:10px;color:#164d41}
.reading:last-child{background:#fff0d5;color:#734621}
.reading strong{font-size:32px;display:block;line-height:1.4;font-variant-numeric:tabular-nums}
.reading small{font-size:14px;display:block;font-weight:600}
.formula{font-size:1.18rem;color:#123e39;font-weight:600}
.track{position:relative;margin-top:9px;background:#f1f3f0;border-radius:5px;height:14px}
.band{position:absolute;display:block;height:14px;border-radius:5px;background:#1c7966}
.reported .band{background:#c8842d}
.interval{margin-top:14px;font-size:14px;font-weight:600}
code{display:block;overflow-wrap:anywhere;font:13px/1.6 ui-monospace,Consolas,monospace;color:#425650}
.files p{margin:1em 0 0}
footer{font-size:14px;color:#44605b;padding:16px 4px}
@media(max-width:620px){main{padding:12px}header,article,.files{padding:18px}.split{grid-template-columns:1fr}h2{font-size:18px}}
@media print{body{background:white}header{color:#123e39;background:white;padding:0}
header small,header [lang=en]{color:#123e39}.files,.split{break-inside:avoid}}
"""


def guide(files, result):
    page, line, cell = result["positions"][-1]
    low = Decimal(result["range"][0])
    high = Decimal(result["reported_range"][1])

    def interval(label, key):
        a, b = map(Decimal, result[key])
        left, width = (a-low)*100/(high-low), (b-a)*100/(high-low)
        kind = "reported" if key == "reported_range" else "computed"
        return (f'<div class="interval {kind}">{label}　{a} – {b} s'
                f'<div class="track"><span class="band" style="left:{left:.4f}%;'
                f'width:{width:.4f}%"></span></div></div>')

    labels = {"paper.pdf": "示例原件 / Original", "changed.pdf": "替换件 / Altered copy",
              "receipt.json": "复算凭据 / Receipt", "replay.zip": "复核包 / Replay kit"}
    links = "".join(f'<p><a href="{name}">{labels[name]} · {name}</a></p>'
                    f'<code>SHA-256　{sha256(data).hexdigest()}</code>'
                    for name, data in files.items())
    inputs = " + ".join(map(escape, result["inputs"]))
    mean = f'{Decimal(result["value"]):.1f}'
    stated = escape(result["expected"])
    difference = escape(result["error"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>离线演练 · Offline walkthrough | BylineScope</title>
<style>{STYLE}</style></head>
<body><main>
<header><small>BYLINESCOPE　/　LOCAL SELF-TEST　·　PASS</small>
<h1>这架纸飞机平均飞了多久？</h1>
<p>虚构样例　·　原件复算一致，替换件被拒绝。</p>
<p lang="en">How long did the paper plane fly on average? This fictional example passed both replay checks.</p>
</header>
<article>
<h2>01　找到表格中的原值 / Find the source</h2>
<a href="paper.pdf#page={page}">打开示例论文 / Open paper.pdf ↗</a>
<p>看第 {page} 页表 1 的 Glider 行。提取文本的第 {line} 行、第 {cell} 个数字是报告值。
按提取文本计行，包括空行。请核对列名、单位和权重。</p>
<p lang="en">Read Table 1 on page {page}. In the Glider row, token {cell} on extracted line {line}
is the reported mean. Blank lines count. Confirm the headings, units and weighting.</p>
<div class="split">
<div class="reading"><small>等权均值 / Equal-weight mean</small><strong>{mean} s</strong></div>
<div class="reading"><small>表中报告值 / Reported mean</small><strong>{stated} s</strong></div>
</div>
<div class="formula">({inputs}) ÷ {len(result["inputs"])} = {mean} s</div>
</article>
<article>
<h2>02　舍入能解释差异吗？ / Could rounding explain the gap?</h2>
<p>两次飞行时长都保留一位小数。假设按最近的 0.1 秒舍入，每个读数两侧各放宽 0.05 秒，保留端点。
复算均值与报告值相差 {difference} 秒。下图按同一时间尺度展示两个区间。</p>
<p lang="en">Allow ±0.05 s per displayed value, including endpoints, under nearest-tenth rounding.
The means differ by {difference} s. Both intervals use the same time scale.</p>
{interval("均值范围 / Computed", "range")}
{interval("报告范围 / Reported", "reported_range")}
<p>在上述假设下，两个区间没有交集。真实研究还需检查是否加权、是否漏列样本及所用版本。</p>
<p lang="en">The intervals do not overlap under those assumptions. In a real study, inspect weights, missing samples and versions.</p>
</article>
<article>
<h2>03　换一份 PDF 会怎样？ / Try a different file</h2>
<p>程序读取复核包中的凭据，从原件重新提取同一组数字，得到了相同的计算结果。
这说明复算步骤可以重现。原表的算术差异仍然存在。</p>
<p>再把报告值改成 {mean} 秒，生成<a href="changed.pdf">替换件</a>。即使新表的均值相符，原凭据也会因 PDF 摘要不同而拒绝它。</p>
<p lang="en">Replaying the receipt on the original file reproduced the discrepancy.
The altered copy reports {mean} s. That agrees with the arithmetic, yet the original receipt rejects the changed bytes before extracting any numbers.</p>
</article>
<section class="files"><h2>04　本机文件 / Local files</h2>{links}</section>
<footer>本次仅验证虚构表格的算术与文件一致性。文件摘要无法证明作者、时间或研究结论。
<span lang="en">Only synthetic table arithmetic and file consistency were tested. Digests establish neither authorship, dates nor scientific validity.</span></footer>
</main></body></html>""".encode("utf-8")


def run(out):
    folder = Path(out)
    if folder.exists() or folder.is_symlink():
        raise FileExistsError
    files, result = exercise()
    files["index.html"] = guide(files, result)
    folder.mkdir()
    for name, data in files.items():
        with (folder / name).open("xb") as stream:
            stream.write(data)
    return folder / "index.html"


def sample_archive():
    """Keep the synthetic test out of the server's three-document session cache."""
    if not shutil.which("pdftotext"):
        raise SelfTestError(POPPLER)
    with tempfile.TemporaryDirectory(prefix="table-example-") as scratch:
        folder = Path(scratch) / "example"
        cmd = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--out", str(folder)]
        try:
            subprocess.run(cmd, cwd=scratch, check=True, timeout=90,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (subprocess.SubprocessError, OSError):
            raise SelfTestError("Unable to complete the local walkthrough.") from None
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
            for name in ("index.html", "paper.pdf", "changed.pdf", "receipt.json", "replay.zip"):
                z.write(folder / name, name)
        return data.getvalue()


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path, help="new local folder under an existing directory")
    args = cli.parse_args(argv)
    try:
        report = run(args.out)
    except FileExistsError:
        cli.error("目标已存在，请换一个新目录。 / Choose a new folder. Existing files are never overwritten.")
    except SelfTestError as exc:
        cli.error(str(exc))
    except (recheck.Problem, OSError, ValueError, zipfile.BadZipFile) as exc:
        cli.error(f"演练未完成 / Walkthrough failed ({exc}). "
                  "Check the output folder's parent, permissions and Poppler. See WALKTHROUGH.md.")
    print("演练通过 / PASS   Original replay matched. Changed PDF rejected.")
    print("本机导读 / Open", report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
