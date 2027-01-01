"""Recheck frozen local comparisons, including rounded means and shared entity totals."""
from decimal import Decimal, ROUND_HALF_EVEN
import csv
import json
from collections import Counter
import benchmark
import printed_location
import doi_destinations
import doi_exercise
import link_areas
import fixed_outputs
import rank_changes
import rank_orders
import subrankings
import panel_page
from urllib.request import Request
import provider_settings
from pathlib import Path
from tabcheck import measure
from skills.bylinescope.scripts import byline


def identity_control():
    """Independent pair closure over labelled, synthetic profiles in separate namespaces."""
    from itertools import combinations
    import re
    from verify_bundle import verify

    def anchors(row):
        pid = row["pid"].strip()
        url = re.fullmatch(r"https?://(?:www\.)?dblp\.org/pid/([^/]+/[^/]+?)(?:\.html)?", pid)
        if url:
            pid = url[1]
        ids = set()
        if re.fullmatch(r"[a-zA-Z0-9-]{1,12}/[a-zA-Z0-9_-]{1,100}", pid):
            ids.add(("pid", pid))
        code = re.sub(r"^https?://orcid\.org/", "", row["orcid"].strip().upper(), flags=re.I)
        if re.fullmatch(r"(?:[0-9]{4}-){3}[0-9]{3}[0-9X]", code):
            digits = code.replace("-", "")
            check = sum(int(d) * 2**(15-i) for i, d in enumerate(digits[:-1]))
            if (check + "0123456789X".index(digits[-1])) % 11 == 1:
                ids.add(("orcid", code))
        return ids

    data = json.loads(Path("evidence/identities.json").read_bytes())
    rows = data["profiles"]
    truth = {tuple(pair) for pair in data["pairs"]}
    ids = [anchors(row) for row in rows]
    pairs = [(i, j) for i, j in combinations(range(len(rows)), 2)
             if rows[i]["sample"] == rows[j]["sample"]]
    literal = {(i, j) for i, j in pairs if rows[i]["name"] == rows[j]["name"]}
    closure = [{i} for i in range(len(rows))]
    for i, j in pairs:
        if ids[i] & ids[j]:
            closure[i].add(j)
            closure[j].add(i)
    for k in range(len(rows)):
        for reachable in closure:
            if k in reachable:
                reachable.update(closure[k])
    conflicts = set()
    for i, group in enumerate(closure):
        values = set().union(*(ids[j] for j in group))
        if len({kind for kind, _ in values}) < len(values):
            conflicts.add(i)
    actual = {(i, j) for i, j in pairs if j in closure[i] and i not in conflicts}
    _, items = verify(Path("evidence/map-example.zip"))
    if actual != truth or len(truth) != 7 or len(rows) != 24 or items != 6:
        raise ValueError("synthetic profile or map fixture changed")
    return dict(profiles=len(rows), intended=len(truth), name_false_joins=len(literal-truth),
                name_misses=len(truth-literal), false_joins=len(actual-truth), misses=len(truth-actual),
                conflicting_profiles=len(conflicts), unlinked=sum(not s for s in ids), sample_items=items)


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


def practice_control():
    """Compare decisions with exact locations on fixed artificial responses."""
    import audit_table
    from reviewer import check
    tasks = check.practice()
    controls = {k: [check.HEADER] for k in ("aligned", "displaced", "forced")}
    labels = {"compatible": "C", "difference": "D", "unverified": "U"}
    moved = set()
    for task in tasks:
        table = [task["headers"], *task["rows"]]
        raw = ("\\begin{tabular}{lrrr}\n" +
               "".join(" & ".join(row)+" \\\\\n" for row in table) + "\\end{tabular}\n")
        audit = audit_table.check(raw.encode(), "tex", task["target"],
                                  ["Left", "Right", "Result"], "mean", page=1, stub="Method")
        answer = labels[audit["state"]]
        if answer == "U":
            reading = "BylineScope   " + audit["reason"]
            line = col = ""
        else:
            line, col = str(audit["line"]), str(audit["positions"][-1])
            calc = audit["calculation"]
            reading = (f"BylineScope   line {line}   Result #{col}   "
                       f"mean {calc['range']}   reported {calc['reported_range']}")
        if task["hint"] and task["hint"] != reading:
            raise ValueError("unexpected practice hint")
        aligned = [answer, line, col]
        displaced = [answer, str(3 + (int(line)-2) % 3), col] if line else aligned
        if displaced != aligned:
            moved.add(task["id"])
        forced = aligned if line else ["D", "3", "2"]
        for key, values in (("aligned", aligned), ("displaced", displaced), ("forced", forced)):
            controls[key].append(",".join(["DEMO", task["id"], *values]))
    reports = {key: check.score(("\n".join(rows)+"\n").encode())
               for key, rows in controls.items()}
    if reports["aligned"]["counts"]["grounded"] != len(tasks):
        raise ValueError("table and reference differ")
    displaced = [item for item in reports["displaced"]["items"] if item["id"] in moved]
    return dict(simulated=True, tables=len(tasks), displaced=len(moved),
                label_only_misses=sum(x["expected"][0] == x["observed"][0] for x in displaced),
                grounded_misses=sum(x["grounded"] for x in displaced),
                forced_detected=reports["forced"]["counts"]["forced"])


def pdf_sections():
    """Compare first-block and page-wide binding on synthetic extracted lines."""
    from unittest.mock import patch
    import audit_table

    def decide(lines):
        with patch.object(audit_table.recheck, "text_pages", return_value=([lines], False)):
            return audit_table.check(b"synthetic", "pdf", "Falcon",
                                     ["A", "B", "Mean"], "mean")["state"]

    header = "Method A B Mean"
    pair = ["Falcon 1 3 2", "Falcon 1 3 6"]
    clean = [decide([header, row]) for row in pair]
    first_block = page_wide = 0
    for first, second in (pair, pair[::-1]):
        for gap in ("Group B", "Other - - -", "Other 1 3"):
            lines = [header, first, gap, second]
            first_block += decide(lines[:2]) != "unverified"
            page_wide += decide(lines) != "unverified"
    return dict(extracted_text=True, ambiguous=6, first_block_decisions=first_block,
                page_wide_decisions=page_wide, clean=clean)


def linked_counts_control():
    """Check the skill handler and MCP dispatch on every real row and edit."""
    import linked_counts

    source = linked_counts.load()
    gold = {g["language"]: sum(g["counts"]) for g in source["groups"]}
    report = linked_counts.replay(source, details=True)
    del report["assumption"]
    for group in report["languages"].values():
        del group["totals"]
    rows = report.pop("original_rows") + report.pop("edited_rows")
    for i, row in enumerate(rows):
        lang = row["language"]
        origin = f"CoNLL-2003 p6 Table 5 {lang} row {row['row']}"
        if "field" in row:
            origin += f" synthetic edit {row['field']} {row['step']:+d}"
        precision, recall, f1 = row["scores"]
        request = dict(locator=origin, gold_locator=f"CoNLL-2003 p2 Table 2 {lang} test",
                       gold=gold[lang], precision=precision, recall=recall, f1=f1, pooled=True)
        message = dict(jsonrpc="2.0", id=i, method="tools/call",
                       params=dict(name="byline_counts", arguments=request))
        actual = byline.rpc(message, {"phase": "ready"})["result"]["structuredContent"]
        if (byline.replay(actual) != byline.counts(request) or actual["calculation"] !=
                {k:row[k] for k in ("state", "continuous", "witness")}):
            raise ValueError("count replay or tool parity failure")
    report["tool_checks"] = len(rows)
    return report


def panel_control():
    """Check the same six and seven file selections used by the browser replay."""
    report = panel_page.replay()
    rows = next(panel_page.records())["rows"]
    def cheapest(files):
        return min((cost for cost, order, _ in rows
                    if [x for x in order if x in files] == files), default=None)
    six = [9, 6, 12, 11, 1, 7]
    if cheapest(six) != 49 or cheapest([2] + six) is not None:
        raise ValueError("unexpected costs for the panel navigation example")
    return report


def paired_control():
    """Enumerate possible overlaps and use direct sums, independent of the recurrence."""
    from math import comb
    from fractions import Fraction
    from collections import Counter
    import paired_report
    import subprocess
    import sys
    case = json.loads(Path("evidence/paired.json").read_bytes())
    if case != dict(size="100", a="80", b="90", digits=3):
        raise ValueError("expected the frozen paired control")
    n, a, b = (int(case[key]) for key in ("size", "a", "b"))
    for p, matches in (("0.010", 0), ("0.01", 2)):
        args = [case[key] for key in ("size", "a", "b")] + [p]
        raw = subprocess.check_output([sys.executable, "-IB", paired_report.__file__, *args])
        report = paired_report.verify(raw)["payload"]
        if report["input"] != args or report["matched"] != matches:
            raise ValueError("paired command drift")
    exact = Counter()
    scale = 10**case["digits"]
    for both in range(max(0, a + b - n), min(a, b) + 1):
        m, k = a + b - 2 * both, min(a, b) - both
        p = min(1, Fraction(2 * sum(comb(m, j) for j in range(k + 1)), 2**m))
        exact[int(p * scale + Fraction(1, 2))] += 1
    baseline = set(range(min(exact), max(exact) + 1))
    accepted = set()
    for unit in range(scale + 1):
        text = f"{unit // scale}.{unit % scale:03d}"
        result = paired_report.check(str(n), str(a), str(b), text)
        if dict(result["bins"]) != exact or result["matched"] != exact[unit]:
            raise ValueError("paired table counts disagree with direct sums")
        if result["matched"]:
            accepted.add(unit)
    return dict(tables=sum(exact.values()), printed=scale + 1, bins=sorted(exact),
                range_false_accepts=len(baseline - set(exact)),
                range_false_rejects=len(set(exact) - baseline),
                discrete_false_accepts=len(accepted - set(exact)),
                discrete_false_rejects=len(set(exact) - accepted))


def wrapped_line_control():
    """Vertical slice only. Both lines share the same width as each synthetic link."""
    lines = [(100, 110), (120, 130)]
    results = []
    for lo, hi in [(100, 130), (111, 119), (0, 210)]:
        individual = sum(lo * 2 <= a + b <= hi * 2 and a * 2 <= lo + hi <= b * 2
                         for a, b in lines)
        # The lines are ten pixels high with a ten-pixel gap.
        tight = abs(lo - 100) <= 5 and abs(hi - 130) <= 5
        revised = 2 if tight else individual if hi - lo <= 20 else 0
        results.append([lo, hi, individual, revised])
    return results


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
    import joint_control
    import joint_digits
    import matrix_study
    import matrix_reference
    import drop_study
    import linked_counts
    import shared_study
    import archive_counts
    import revision_bounds
    import sentence_budget
    import typed_counts
    from shared_counts import demo, receipt, replay as verify_receipt

    shared = shared_study.study(linked_counts.load())
    one = next(x for x in shared["overall"]["windows"] if x["radius"] == 1)
    triangle = verify_receipt(receipt(demo()))["calculation"]
    shared["triangle"] = dict(conflict=triangle["conflict"]["rows"],
                              omitted=[x["omitted"] for x in triangle["explanations"]])
    typed = typed_counts.study(typed_counts.load())["summary"]
    revisions = revision_bounds.replay()
    sentences = sentence_budget.replay(prior=revisions)
    matrices = matrix_study.replay()
    recorded = {mode: {task: values["decisions_sha256"] for task, values in tasks.items()}
                for mode, tasks in matrices.items()}
    if recorded != matrix_reference.replay(matrix_study.ROOT):
        raise ValueError("disagreement between the two matrix replays")
    baseline, observed = sentence_budget.comparison(sentences)
    exercise = doi_exercise.replay()
    if exercise["annotated_missing"] != exercise["conflicts"] + exercise["empty"]:
        raise ValueError("every unresolved exercise row needs a reason")
    return dict(baseline=baseline, observed=observed, revision_bounds=revisions,
                sentence_budget=sentences,
                typed_counts=typed, archive_counts=archive_counts.replay(),
                shared_window=[one["restored_individually"], one["restored_together"]],
                shared_counts=shared, mean_flags=dict(equality=flags, intervals=outside), clean=len(data),
                injected=injected, missed_injections=misses, skill_replays=count, sources=sources(),
                parameters=parameters(), audit100=benchmark.replay(),
                practice=practice_control(), identity=identity_control(), pdf_sections=pdf_sections(),
                linked_counts=linked_counts_control(), fixed_outputs=fixed_outputs.proof(),
                rank_changes=rank_changes.proof(), rank_orders=rank_orders.proof(),
                subrankings=subrankings.replay(), panel_page=panel_control(),
                paired_reports=paired_control(), joint_reports=joint_control.control(),
                digit_edits=joint_digits.replay(), matrices=matrices,
                published_drop=drop_study.replay(), printed_location=printed_location.replay(),
                wrapped_line_control=wrapped_line_control(), link_areas=link_areas.replay(),
                doi_destinations=doi_destinations.replay(),
                doi_exercise=exercise)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
