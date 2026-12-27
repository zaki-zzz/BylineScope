"""Score Audit 100 v1 locally. Full execution needs Node 20+ and pdftotext."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import argparse
import csv
import io
import json
from pathlib import Path
import re
import subprocess
import sys

import audit_table
import recheck
import reference_check
from skills.bylinescope.scripts import align
import version_diff

DATA = Path(__file__).resolve().parent / "audit100"
PIN = "6f3d83903df3758642c65e79f9bd655b571d5ac9973a1a8329973a78b7e8ee14"
CORE = {"tex", "config", "reference", "byline"}
ALL = CORE | {"pdf", "notice", "metric"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_lines(raw):
    return [json.loads(line,object_pairs_hook=align.unique,parse_constant=align.invalid)
            for line in raw.decode("utf-8").splitlines()]


def index(rows):
    result = {}
    for row in rows:
        require(isinstance(row,dict) and isinstance(row.get("id"),str)
                and row["id"] not in result, "missing or duplicate ID")
        result[row["id"]] = row
    return result


def dataset():
    manifest = (DATA/"sha256.txt").read_bytes()
    require(sha256(manifest).hexdigest() == PIN, "unexpected benchmark revision")
    sources = {}
    for line in manifest.decode("ascii").splitlines():
        expected, name = line.split("  ")
        raw = (DATA/name).read_bytes()
        require(name not in sources and sha256(raw).hexdigest()==expected, "asset mismatch "+name)
        sources[name] = raw
    cases = index(load_lines(sources["cases.jsonl"]))
    counts = Counter(c["task"] for c in cases.values())
    require(counts=={k:10 if k=="notice" else 15 for k in ALL}, "incomplete strata")
    return cases, sources


def answer_key(cases, sources):
    key = index(load_lines(sources["key.jsonl"]))
    require(cases.keys()==key.keys(), "unpaired case and key")
    return key


def predict_one(task, x, sources):
    if task in ("pdf","tex"):
        raw = sources["tables/"+x["file"]]
        data = audit_table.check(raw,task,x["row"],x["columns"],x["op"])
        return dict(decision=data["state"], coordinate=data["coordinate"],
                    reason=data.get("reason") or data["calculation"]["status"], trace=data)
    if task == "config":
        mapping = dict(locator="Synthetic settings", checks=[x["selection"]])
        receipt = align.align(x["csv"].encode(),align.canonical(x["config"]),align.canonical(mapping))
        row = receipt["checks"][0]
        coordinate = [row[k] for k in ("row","column","pointer")]
        state = "compatible" if row["status"]=="match" else row["status"]
        return dict(decision=state,reason=row["reason"] or row["status"],
                    coordinate=coordinate if state!="unverified" else None,trace=receipt)
    if task == "byline":
        def record(side):
            return dict(authors=x[side],title="Synthetic paper",id=side)
        delta = version_diff._delta(record("left"),record("right"))
        if delta["duplicates"] or delta["variants"] or delta["limited"]:
            return dict(decision="unverified",reason="ambiguous_spelling")
        differences = [k for k in ("added","removed","reordered") if delta[k]]
        return dict(decision="difference" if differences else "compatible",
                    reason=",".join(differences) or "same_ordered_spellings")
    if task == "reference":
        # Use the actual metadata comparison functions without invoking the HTTP client.
        ref = reference_check
        raw = x["claim"]
        ref._validate([raw],1)
        row = {k:ref._text(raw.get(k)) for k in ref.LIMITS}
        item = ref._index(x["work"],False)
        require(ref._doi(row["doi"])==ref._doi(x["work"]["DOI"]), "unpaired DOI")
        candidate = ref._candidate(item,row)
        checks = candidate["checks"]
        state,_ = ref._describe("doi",[candidate],checks)
        return dict(decision={"different":"difference","matched":"compatible"}.get(state,"unverified"),
                    reason=state,trace=checks)
    raise ValueError("unsupported task")


def predict(cases, sources, full=True):
    sources = {k:v for k,v in sources.items() if k.startswith("tables/")}
    results = [dict(id=ident,**predict_one(c["task"],c["input"],sources))
               for ident,c in cases.items() if c["task"] in CORE or (full and c["task"]=="pdf")]
    if full:
        data = [c for c in cases.values() if c["task"] in {"metric","notice"}]
        proc = subprocess.run(["node",str(DATA/"node_runner.cjs")],input=json.dumps(data).encode(),
                              stdout=subprocess.PIPE,timeout=40,check=True)
        results.extend(json.loads(proc.stdout))
    return sorted(results,key=lambda r:r["id"])


def fraction(count, total):
    return dict(count=count,denominator=total,rate=round(count/total,6) if total else None)


def measures(pairs):
    changes = [x for x in pairs if x[0]["expected"]=="difference"]
    negatives = [x for x in pairs if x[0]["expected"]=="compatible"]
    unknown = [x for x in pairs if x[0]["expected"]=="unverified"]
    traps = [x for x in pairs if x[0]["trap"]]
    bound = [x for x in pairs if x[0]["coordinate"] is not None and x[1]["decision"]!="unverified"]
    def exact(g,r):
        return (g["expected"]==r["decision"] and
                (g["coordinate"] is None or g["coordinate"]==r.get("coordinate")))
    strict_tp = sum(exact(g,r) for g,r in changes)
    strict_ok = sum(exact(g,r) for g,r in pairs)
    decided = [x for x in pairs if x[1]["decision"]!="unverified"]
    bad = sum(not exact(g,r) for g,r in decided)
    wrong = sum(g["coordinate"]!=r.get("coordinate") for g,r in bound)
    def count(rows,decision):
        return sum(r["decision"]==decision for _,r in rows)
    tp = count(changes,"difference")
    fp = count(negatives,"difference")
    return dict(n=len(pairs), tp=tp, fp=fp, positives=len(changes), negatives=len(negatives),
                decision_and_location=fraction(strict_ok,len(pairs)),
                grounded_precision=fraction(strict_tp,count(pairs,"difference")),
                grounded_recall=fraction(strict_tp,len(changes)),
                error_when_decided=fraction(bad,len(decided)),
                precision=fraction(tp,tp+fp), recall=fraction(tp,len(changes)),
                false_positive=fraction(fp,len(negatives)),
                abstention=fraction(count(pairs,"unverified"),len(pairs)),
                unresolved_decided=fraction(len(unknown)-count(unknown,"unverified"),len(unknown)),
                wrong_coordinate=fraction(wrong,len(bound)),
                decoys_accepted=fraction(count(traps,"compatible"),len(traps)))


def grade(cases,key,predictions):
    observed = index(predictions)
    require(cases.keys()==observed.keys(),"predictions must cover every case exactly once")
    buckets = {}
    errors = []
    for ident,c in cases.items():
        item = observed[ident]
        g = key[ident]
        task = c["task"]
        decision = item.get("decision")
        options = ("linked","unverified") if task=="notice" else ("difference","compatible","unverified")
        require(decision in options,"invalid decision "+ident)
        coordinate = item.get("coordinate")
        if task in ("pdf","tex","config","notice") and decision!="unverified":
            require(type(coordinate) is list and len(coordinate)==
                    {"pdf":4,"tex":4,"config":3,"notice":2}[task]
                    and all(type(k) is str and k.strip() for k in coordinate),
                    "missing coordinate "+ident)
        if (decision != g["expected"] or
                (decision!="unverified" and g["coordinate"] is not None and coordinate!=g["coordinate"])):
            errors.append(ident)
        buckets.setdefault(task,[]).append((g,item))
    notices = buckets.pop("notice",[])
    return dict(total=len(observed), failures=sorted(errors),
                synthetic=measures([p for group in buckets.values() for p in group]),
                strata={t:measures(buckets[t]) for t in sorted(buckets)},
                correction_links=fraction(sum(r["decision"]=="linked" and
                                              r["coordinate"]==g["coordinate"] for g,r in notices),
                                          len(notices)))


def decoy_control(cases,key,predictions,sources):
    """Hold the selected inputs fixed and relax ONLY the scope of the answer search."""
    observed = index(predictions)
    loose = strict = n = 0
    for ident,c in cases.items():
        if not key[ident]["trap"]:
            continue
        pred = observed[ident]
        x = c["input"]
        if c["task"]=="config":
            row = next(csv.DictReader(io.StringIO(x["csv"])))
            field = x["selection"]["column"]
            expected = Fraction(row[field])
            pool = [Fraction(str(run[field])) for run in x["config"].values()]
        else:
            # Same calculation in both arms. The loose arm checks the output
            # column anywhere, including the deliberately inserted distractor.
            expected = Fraction(pred["trace"]["calculation"]["fraction"])
            rows = audit_table._rows(sources["tables/"+x["file"]],c["task"],"Method",1)
            head = next(fields for _,fields in rows if fields[0]=="Method")
            pool = [Fraction(fields[head.index("Result")]) for _,fields in rows
                    if len(fields)==len(head) and fields[0] in (x["row"],"Control")]
        n += 1
        loose += int(expected in pool)
        strict += int(pred["decision"]=="compatible")
    return dict(cases=n,any_row_accepted=loose,selected_accepted=strict)


def run(core=False, external=None):
    cases,sources = dataset()
    if external is not None:
        require(not core, "external results require the full set")
        predictions = load_lines(external)
    else:
        predictions = predict(cases,sources,not core)
    key = answer_key(cases,sources)
    if core:
        cases = {k:v for k,v in cases.items() if v["task"] in CORE}
    report = grade(cases,key,predictions)
    if external is None:
        report["decoy_control"] = decoy_control(cases,key,predictions,sources)
    report["manifest_sha256"] = PIN
    report["mode"] = "external" if external is not None else "core" if core else "full"
    return report,predictions


def replay():
    report,_ = run(core=True)
    return dict(executed=report["total"],failed=report["failures"],
                abstentions=report["synthetic"]["abstention"]["count"],
                control=report["decoy_control"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--core",action="store_true",help="60 standard-library cases only")
    option.add_argument("--score",type=Path,help="score external JSONL for all 100 cases")
    parser.add_argument("--out",type=Path,help="new folder for JSON report and case predictions")
    args = parser.parse_args()
    try:
        external = None
        if args.score:
            with args.score.open("rb") as stream:
                external = stream.read(4_194_305)
            require(len(external)<=4_194_304,"prediction file over 4 MiB")
        report,predictions = run(args.core,external)
        result = json.dumps(report,indent=2,sort_keys=True)
        if args.out:
            args.out.mkdir(exist_ok=False)
            (args.out/"report.json").write_bytes((result+"\n").encode())
            (args.out/"predictions.jsonl").write_bytes(b"".join(
                align.canonical(item)+b"\n" for item in predictions))
        print(result)
        return 0
    except (ValueError,OSError,subprocess.SubprocessError,recheck.Problem,RecursionError) as exc:
        print("Cannot complete benchmark",str(exc),file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
