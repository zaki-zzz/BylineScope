"""Local, in-memory page-one preview. Highlights are text matches only."""
import base64
import hashlib
import math
import re
import shutil
import struct
import subprocess
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET

_MAX_PDF = 24 << 20
_MAX_PNG = 12 << 20
_MAX_LAYOUT = 2 << 20
_SIDE = 1800
_MAX_BOXES = 96
_TIMEOUT = 10
_FIRST = ["-f", "1", "-l", "1", "-cropbox"]
_MARKERS = re.compile(
    r"\b(?:equal contributions?|contribute(?:d|s)? equally|"
    r"equally contributed|joint first authors?|co first authors?|"
    r"shared first authorship|corresponding authors?|correspondence(?: to| should be addressed to)?)\b"
    r"|共同第一作者|共同一作|共同首位作者|并列第一作者|並列第一作者|"
    r"同等贡献|同等貢獻|贡献相同|貢獻相同|贡献相等|貢獻相等|等同贡献|"
    r"通[讯訊信]作者|联系作者|聯絡作者"
)


def _run(tool, flags, raw, limit, deadline):
    """Bound both output and wall time while feeding stdin on a separate thread."""
    binary = shutil.which(tool)
    if not binary:
        raise RuntimeError("缺少 Poppler " + tool + "。")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise RuntimeError("PDF 处理超时。")
    try:
        with subprocess.Popen([binary, *flags], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
            def feed():
                try:
                    with proc.stdin:
                        proc.stdin.write(raw)
                except OSError:
                    pass  # Early parser exit, oversized output or timeout.

            sender = threading.Thread(target=feed, daemon=True)
            timer = threading.Timer(remaining, proc.kill)
            timer.start()
            try:
                sender.start()
                data = proc.stdout.read(limit + 1)
                if len(data) > limit:
                    raise RuntimeError("PDF 首页输出超出上限。")
                proc.wait()
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
                sender.join()
            if time.monotonic() > deadline:
                raise RuntimeError("PDF 处理超时。")
            if proc.returncode:
                raise RuntimeError("无法读取 PDF 首页，请检查文件格式或加密状态。")
            return data
    except OSError:
        raise RuntimeError("无法运行 Poppler " + tool + "。") from None


def _clean(text):
    # Ignore affiliation superscripts and spacing between individual Han glyphs.
    text = re.sub(r"[¹²³⁰-⁹]", " ", text)
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"[\W_]+", " ", text).strip()
    return re.sub(r"(?<=[\u3400-\u9fff]) +(?=[\u3400-\u9fff])", "", text)


def _patterns(terms):
    if not isinstance(terms, list) or len(terms) > 24:
        raise ValueError("最多提供 24 个姓名。")
    names = set()
    for term in terms:
        if not isinstance(term, str) or len(term) > 120 or not _clean(term):
            raise ValueError("请提供不超过 120 个字符的有效姓名。")
        names.add(_clean(term))
    if names:
        # A trailing affiliation number can be extracted on the same baseline.
        # Han glyphs commonly arrive individually, with no word boundary
        # between consecutive names. This is a literal locator, not a PID match.
        choices = []
        for name in sorted(names, key=lambda n: (-len(n), n)):
            literal = re.escape(name)
            if not re.fullmatch(r"[\u3400-\u9fff]+", name):
                literal = r"(?<!\w)" + literal + r"(?![^\W\d_])"
            choices.append(literal)
        yield "name", re.compile("|".join(choices))
    yield "footnote", _MARKERS


def _lines(block):
    """Join wrapped lines inside one text block and retain word-to-pixel anchors."""
    parts, owners = [], []
    for line_no, line in enumerate(block.findall("line")):
        for word in line.findall("word"):
            token = _clean(word.text or "")
            if not token:
                continue
            if parts and not ("\u3400" <= parts[-1][-1] <= "\u9fff" and
                              "\u3400" <= token[0] <= "\u9fff"):
                parts.append(" ")
                owners.append(None)
            parts.append(token)
            owners.extend([(line_no, word)] * len(token))
    return "".join(parts), owners


def _box(words, scale, width, height, kind):
    values = [(float(w.attrib["xMin"]), float(w.attrib["yMin"]),
               float(w.attrib["xMax"]), float(w.attrib["yMax"])) for w in words]
    if not all(all(math.isfinite(v) for v in row) and row[0] < row[2] and row[1] < row[3]
               for row in values):
        return None
    x = max(0, math.floor(min(r[0] for r in values) * scale))
    y = max(0, math.floor(min(r[1] for r in values) * scale))
    right = min(width, math.ceil(max(r[2] for r in values) * scale))
    bottom = min(height, math.ceil(max(r[3] for r in values) * scale))
    if x < right and y < bottom:
        return dict(x=x, y=y, w=right-x, h=bottom-y, kind=kind)


def _page(xml, width, height):
    # Discard the XHTML header and metadata. Do not resolve DTDs or entities.
    start = xml.index(b"<page ")
    page = ET.fromstring(xml[start:xml.index(b"</page>", start) + 7])
    pw, ph = float(page.attrib["width"]), float(page.attrib["height"])
    if not (0 < pw <= 14400 and 0 < ph <= 14400):
        raise ValueError
    # Poppler reports unrotated page dimensions even on a 90-degree rotation.
    # The actual word coordinates, however, are already rotated.
    scale = max(width, height) / max(pw, ph)
    if abs(min(width, height) - min(pw, ph) * scale) > 2:
        raise ValueError
    return page, scale


def _anchors(xml, width, height):
    """One row per Poppler line. Keep the printed symbols for source review."""
    page, scale = _page(xml, width, height)
    rows = []
    length = 0
    for line in page.iter("line"):
        words = [w for w in line.findall("word") if w.text and w.text.strip()]
        if not words:
            continue
        text = " ".join(w.text.strip() for w in words)
        length += len(text)
        if len(rows) >= 4096 or length > 524288:
            raise ValueError("page too large")
        box = _box(words, scale, width, height, "line")
        if not box:
            raise ValueError("line outside page")
        rows.append(dict(text=text, **box))
    return rows


def _layout(xml, width, height, patterns, notes):
    page, scale = _page(xml, width, height)
    boxes, found_text = [], False
    for block in page.iter("block"):
        text, owners = _lines(block)
        found_text |= bool(text)
        for kind, pattern in patterns:
            for match in pattern.finditer(text):
                lines = {}
                for anchor in owners[match.start():match.end()]:
                    if anchor:
                        lines.setdefault(anchor[0], set()).add(anchor[1])
                for words in lines.values():
                    box = _box(words, scale, width, height, kind)
                    if box and box not in boxes:
                        if len(boxes) >= _MAX_BOXES:
                            notes.append("仅显示前 96 个高亮区域。")
                            return boxes
                        boxes.append(box)
    if not found_text:
        notes.append("首页没有可提取的文字，未进行 OCR，请查看原图。")
    elif not boxes:
        notes.append("未匹配到指定姓名或脚注关键词，请查看原图。")
    return boxes


def inspect(raw: bytes, terms: list[str] | None = None, *, include_lines=False):
    """Render page one. Only explicit byline review requests receive anchored text."""
    if not isinstance(raw, bytes) or len(raw) > _MAX_PDF or not raw.startswith(b"%PDF-"):
        raise ValueError("请提供不超过 24 MiB 的 PDF 文件。")
    patterns = list(_patterns([] if terms is None else terms))
    deadline = time.monotonic() + _TIMEOUT
    png = _run("pdftoppm", [*_FIRST, "-singlefile", "-scale-to", str(_SIDE),
                            "-W", str(_SIDE), "-H", str(_SIDE), "-png", "-"],
               raw, _MAX_PNG, deadline)
    if (len(png) < 45 or png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            or not png.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82")):
        raise RuntimeError("PDF 首页渲染不完整。")
    width, height = struct.unpack(">II", png[16:24])
    if not (0 < width <= _SIDE and 0 < height <= _SIDE):
        raise RuntimeError("PDF 首页图片尺寸超限。")
    notes = ["高亮仅定位首页文字，请对照脚注符号和作者栏核实署名。"]
    lines = []
    try:
        xml = _run("pdftotext", [*_FIRST, "-bbox-layout", "-enc", "UTF-8", "-", "-"],
                   raw, _MAX_LAYOUT, deadline)
        boxes = _layout(xml, width, height, patterns, notes)
        if include_lines:
            lines = _anchors(xml, width, height)
    except (RuntimeError, ValueError, ET.ParseError, OverflowError, KeyError):
        boxes = []
        notes.append("文字坐标不可用，请查看首页原图。")
    result = dict(image=base64.b64encode(png).decode("ascii"), width=width, height=height,
                  boxes=boxes, sha256=hashlib.sha256(raw).hexdigest(), notes=notes)
    if include_lines:
        result["lines"] = lines
    return result
