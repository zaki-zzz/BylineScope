"""Verify a table calculation against a local PDF. No network or model required."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
import tabcheck

MAX_FILE=24*1024*1024
PAGE_LIMIT=160


class Problem(ValueError):
    pass


def _portable_pdf(python):
    # Resolve only from the embedded runtime, never from an incoming receipt.
    runtime=Path(python).resolve().parent
    if runtime.name.lower()!="runtime" or not (runtime/"ORIGIN.txt").is_file():
        return None
    binary=runtime.parent/"pdf-tools"/"Library"/"bin"/"pdftotext.exe"
    return str(binary) if binary.is_file() else None


def text_pages(raw,limit=PAGE_LIMIT):
    if not raw.startswith(b"%PDF-"):
        raise Problem("not_pdf")
    if len(raw)>MAX_FILE:
        raise Problem("size")
    exe=_portable_pdf(sys.executable) if sys.platform=="win32" and sys.flags.isolated else None
    exe=exe or shutil.which("pdftotext")
    if not exe:
        raise Problem("need_poppler")
    try:
        run=subprocess.run([exe,"-layout","-enc","UTF-8","-l",str(limit+1),"-","-"],
             input=raw,capture_output=True,timeout=30,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired as exc:
        raise Problem("timeout") from exc
    if run.returncode or len(run.stdout)>4*1024*1024:
        raise Problem("unreadable")
    pages=run.stdout.decode("utf-8").removesuffix("\f").split("\f")
    if not any(x.strip() for x in pages):
        raise Problem("no_text")
    return [p.splitlines() for p in pages[:limit]],len(pages)>limit


def digest(payload):
    data=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(data).hexdigest()


def verify(record,raw):
    body=record["calculation"]
    if record["checksum"]!=digest(body) or body["schema"]!="table/1":
        raise Problem("record or schema changed")
    if hashlib.sha256(raw).hexdigest()!=body["pdf_sha256"]:
        raise Problem("different PDF bytes")
    pages,_=text_pages(raw)
    check=body["result"]
    measured=tabcheck.from_positions(pages,check["op"],check["positions"])
    target=body["target"]
    if (not isinstance(target,list) or len(target)!=3 or any(type(n)!=int or n<1 for n in target)
            or digest(check)!=digest(measured) or check["positions"][-1]!=target):
        raise Problem("coordinates, extraction or arithmetic changed")
    if "trace" in body or str(body.get("selection","")).startswith("blind-"):
        # Reconstruct the exact task and reapply the saved coordinates offline.
        # This cannot authenticate the CLI's identity or justify the formula.
        import blind_table
        trace=body.get("trace")
        if (not isinstance(trace,dict) or trace.get("schema")!="blind-selection/1"
                or trace.get("provider") not in ("codex","claude","antigravity","import")
                or body.get("selection")!="blind-"+trace["provider"]):
            raise Problem("selection trace changed")
        doc={"sha":body["pdf_sha256"],"pages":pages}
        task=blind_table.prepare(doc,*target)
        handoff={"prompt":task["prompt"],"schema":task["schema"]}
        if (trace.get("binding")!=task["binding"] or trace.get("ticket")!=task["ticket"]
                or digest(trace.get("handoff"))!=digest(handoff)
                or digest(blind_table.evaluate(doc,task,trace.get("proposal")))!=digest(measured)):
            raise Problem("selection or prompt changed")
    return measured


if __name__=="__main__":
    if len(sys.argv) not in (2,3):
        sys.exit("Usage: python recheck.py paper.pdf [receipt.json]")
    try:
        receipt=Path(sys.argv[2]) if len(sys.argv)==3 else Path(__file__).with_name("receipt.json")
        if receipt.stat().st_size>65536:
            raise Problem("receipt too large")
        with Path(sys.argv[1]).open("rb") as f:
            verified=verify(json.loads(receipt.read_bytes()),f.read(MAX_FILE+1))
    except (KeyError,TypeError,ValueError,OSError,IndexError,RecursionError) as exc:
        sys.exit("UNVERIFIED: "+str(exc))
    print("REPLAY MATCH (table arithmetic only)")
    print(json.dumps(verified,ensure_ascii=False,indent=2))
