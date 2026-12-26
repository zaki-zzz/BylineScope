"""Check a local installation with the built-in PDF. No requests or updates."""
import argparse
import shutil
import sys
import os
from pathlib import Path


def enable_local_pdf():
    """Use an optional project-local installation for this process only."""
    if sys.platform != "win32":
        return
    folder=Path(__file__).resolve().parent/"pdf-tools"/"Library"/"bin"
    if all((folder/name).is_file() for name in ("pdftotext.exe","pdftoppm.exe")):
        parts=os.environ.get("PATH","").split(os.pathsep)
        if not parts or Path(parts[0]) != folder:
            os.environ["PATH"]=os.pathsep.join([str(folder),*filter(None,parts)])


def probe(require_pdf=False):
    enable_local_pdf()
    if sys.version_info < (3,11):
        print("需要 Python 3.11+ / Please install Python 3.11 or later.")
        return 1
    import demo_paper
    import frontpage
    import recheck
    print("Python",sys.version.split()[0],"OK")
    raw=demo_paper.build()
    ok=True
    for tool in ("pdftotext","pdftoppm"):
        path=shutil.which(tool)
        print(tool,path or "未找到 / missing")
        if not path:
            ok=False
            continue
        try:
            if tool=="pdftotext":
                pages,_=recheck.text_pages(raw)
                if not any("Glider" in row and "4.8" in row for row in pages[0]):
                    raise RuntimeError("missing demo text")
            else:
                page=frontpage.inspect(raw,["Ada Demo"])
                if not page["image"] or not page["boxes"]:
                    raise RuntimeError("missing demo page or text coordinates")
            print("  OK")
        except (RuntimeError,ValueError,OSError) as exc:
            print("  试读失败 / sample failed:",exc)
            ok=False
    if not ok:
        print("PDF 组件未就绪。请检查 PATH 中的 Poppler。其他检索和导出仍可用。")
        print("Check Poppler and PATH. Metadata and exports can still run.")
    return int(require_pdf and not ok)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-pdf",action="store_true")
    sys.exit(probe(parser.parse_args().require_pdf))
