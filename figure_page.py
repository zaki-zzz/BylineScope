"""Render one selected PDF page for local figure comparisons, entirely in memory."""
import base64
import hashlib
import struct
import time

import frontpage


MAX_PAGE = 160


def render(raw: bytes, page: int) -> dict:
    """Return the selected page as a PNG data URL and the original PDF digest."""
    if type(page) is not int or not 1 <= page <= MAX_PAGE:
        raise ValueError("请输入 1 至 160 之间的整数页码。")
    if not isinstance(raw, bytes) or len(raw) > frontpage._MAX_PDF or not raw.startswith(b"%PDF-"):
        raise ValueError("请提供不超过 24 MiB 的 PDF 文件。")

    number, side = str(page), str(frontpage._SIDE)
    # Matching first and last page prevents fallback to another page.
    flags = ["-f", number, "-l", number, "-cropbox", "-singlefile",
             "-scale-to", side, "-W", side, "-H", side, "-png", "-"]
    try:
        png = frontpage._run("pdftoppm", flags, raw, frontpage._MAX_PNG,
                             time.monotonic() + frontpage._TIMEOUT)
    except RuntimeError as exc:
        # Keep setup and timeout messages, but avoid the helper's page-one wording.
        if "Poppler" in str(exc) or "超时" in str(exc):
            raise
        raise ValueError(f"无法渲染第 {page} 页，请检查实际页数、PDF 格式和加密状态。") from None

    if (not 45 <= len(png) <= frontpage._MAX_PNG
            or png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            or not png.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82")):
        raise ValueError("PDF 页面图片不完整或超出大小限制。")
    width, height = struct.unpack(">II", png[16:24])
    if not (0 < width <= frontpage._SIDE and 0 < height <= frontpage._SIDE):
        raise ValueError("PDF 页面图片尺寸超限。")
    return {
        "page": page, "sha256": hashlib.sha256(raw).hexdigest(),
        "width": width, "height": height,
        "image": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
    }
