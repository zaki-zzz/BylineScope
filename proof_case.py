"""Recheck synthetic displayed means against independently rounded hidden numbers."""
from decimal import Decimal, ROUND_HALF_EVEN
import csv
import json
from collections import Counter
import benchmark
from urllib.request import Request
import provider_settings
from pathlib import Path
from tabcheck import measure
from skills.bylinescope.scripts import byline


def sources():
    # Reference counts from a second CSV implementation. Node checks the actual importer.
    with Path("evidence/updates.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream,strict=True))
    events = [r for r in rows if r["OriginalPaperDOI"].casefold()=="10.1234/example"]
    if len(events)!=4 or len(rows)!=5 or any(r["OriginalPaperDOI"]=="10.1234/notice" for r in rows):
        raise ValueError("unexpected synthetic updates")
    previous = provider_settings._current
    key,mail = "test_only_123", "lab@example.invalid"
    try:
        provider_settings.settings(dict(action="apply",openalex=key,crossref=mail))
        for host in ("api.openalex.org","api.crossref.org","api.dblp.org"):
            req = provider_settings.prepare(Request("https://"+host+"/works"))
            headers = repr(req.header_items())
            if ((key in headers)!=(host=="api.openalex.org") or
                    (mail in headers)!=(host=="api.crossref.org") or
                    any(v in req.full_url for v in (key,mail))):
                raise ValueError("provider mismatch")
    finally:
        provider_settings._current = previous
    return dict(host_checks=3,unmatched_rows=len(rows)-len(events),
                events=dict(Counter(r["RetractionNature"] for r in events)))


def parameters():
    from skills.bylinescope.scripts import align
    paper, config, mapping = [Path("evidence", x).read_bytes()
                              for x in ("settings.csv","settings.json","mapping.json")]
    checks = align.align(paper, config, mapping)["checks"]
    # Independent numeric-presence baseline. Ignore textual numbers and booleans.
    parsed = json.loads(config, parse_int=Decimal, parse_float=Decimal)
    numbers = {v for group in parsed.values() for v in group.values()
               if type(v) is Decimal}
    with Path("evidence/settings.csv").open(encoding="utf8",newline="") as f:
        rows = {row["run"]:row for row in csv.DictReader(f)}
    outcomes = {"train":"difference", "tune":"match", "holdout":"unverified"}
    coordinates = {(r,c) for r in outcomes for c in ("batch","rate","seed","epochs")}
    if len(checks) != len(coordinates) or {(x["row"],x["column"]) for x in checks} != coordinates:
        raise ValueError("missing parameter control")
    baseline = observed = 0
    for item in checks:
        row, col = item["row"], item["column"]
        expected = outcomes[row]
        if (item["pointer"] != f"/{row}/{col}" or item["reported"] != rows[row][col]
                or item["status"] != expected):
            raise ValueError("misaligned control")
        if expected == "difference":
            baseline += int(Decimal(rows[row][col]) in numbers)
            observed += int(item["status"] == "match")
    return dict(presence_misses=baseline, mapped_misses=observed,
                decisions=dict(Counter(x["status"] for x in checks)))


def replay():
    data = json.loads(Path("evidence/means.json").read_bytes())
    flags = outside = misses = injected = 0
    count = 0
    for index,item in enumerate(data,1):
        raw = [Decimal(x) for x in item["hidden"]]
        # All numbers are finite, positive and short. Hidden means terminate.
        mean = sum(raw)/len(raw)
        unit = Decimal("0.01")
        shown = [str(x.quantize(unit, rounding=ROUND_HALF_EVEN)) for x in raw]
        target = mean.quantize(unit, rounding=ROUND_HALF_EVEN)
        for shift in (0, 3):
            expected = target + shift*unit
            result = measure("mean", shown, str(expected))
            request = dict(locator=f"Synthetic row {index} offset {shift}", op="mean",
                           inputs=shown, expected=str(expected))
            receipt = byline.check(request)
            if (receipt["calculation"] != result or
                    byline.replay(byline.parse(byline.encode(receipt))) != receipt):
                raise ValueError("skill receipt mismatch")
            count += 1
            naive = sum(map(Decimal, shown)) != len(raw)*expected
            flag = result["status"] == "outside"
            if shift:
                injected += 1
                misses += int(not flag)
            else:
                flags += int(naive)
                outside += int(flag)
    if misses or injected == 0 or len({tuple(i["hidden"]) for i in data}) != len(data):
        raise ValueError("missed injection or invalid cohort")
    return dict(baseline=flags, observed=outside, clean=len(data),
                injected=injected, missed_injections=misses, skill_replays=count, sources=sources(),
                parameters=parameters(), audit100=benchmark.replay())


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
