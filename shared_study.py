"""Recheck the two CoNLL-2003 tables under uncertainty in their shared total."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from count_inverse import possible
import linked_counts
from shared_counts import FIELDS, optimal
from skills.bylinescope.scripts.count_bound import possible_totals

RADII = (0, 1, 10, 100, 1000)


def _checked(scores, cap):
    direct = possible_totals(scores, cap)
    if direct != possible(scores, cap):
        raise ValueError("forward and inverse total sets differ")
    return direct


def nearest(values, gold):
    if not values:
        return None, []
    distance = min(abs(x - gold) for x in values)
    return distance, sorted({gold - distance, gold + distance} & values)


def first_tie(candidates, changed, gold, joint_distance):
    """Another row may suffice before the table becomes feasible without omissions."""
    best = None
    alternatives = []
    for g, omitted in candidates:
        if g not in changed:
            continue
        distance = abs(g - gold)
        if joint_distance is not None and distance >= joint_distance:
            continue
        if best is None or distance < best:
            best = distance
            alternatives.clear()
        if distance == best:
            alternatives.append([omitted, g])
    return best, sorted(alternatives)


def _table(group):
    gold = sum(group["counts"])
    cap = group["tokens"]
    source = {i: _checked(scores, cap) for i, scores in enumerate(group["scores"], 1)}
    if not all(gold in totals for totals in source.values()):
        raise ValueError("expected all unchanged rows to share the printed total")
    if not 1 <= gold - max(RADII) <= gold + max(RADII) <= cap:
        raise ValueError("sensitivity window out of range")

    # Only the edited row can change support. Retain totals with at most
    # two original failures, since at most one can remain for an alternative.
    failures = {}
    for g in range(1, cap + 1):
        failed = {i for i, totals in source.items() if g not in totals}
        if 1 <= len(failed) <= 2:
            failures[g] = failed
    near, trials, ties = [], [], []
    for i, original in enumerate(group["scores"], 1):
        others = set.intersection(*(totals for k, totals in source.items() if k != i))
        candidates = [(g, next(iter(rest))) for g, failed in failures.items()
                      if len(rest := failed - {i}) == 1]
        for field, step, edited in linked_counts.edits(original):
            key = dict(language=group["language"], row=i, field=field, step=step)
            changed = _checked(edited, cap)
            dr, row_totals = nearest(changed, gold)
            dt, table_totals = nearest(changed & others, gold)
            near.append(dict(**key, individual_radius=dr, individual_totals=row_totals,
                             shared_radius=dt, shared_totals=table_totals))
            if dr != 0:
                radius, alternatives = first_tie(candidates, changed, gold, dt)
                ties.append(dict(**key, tie_radius=radius, alternatives=alternatives))
            for r in RADII:
                domain = range(gold - r, gold + r + 1)
                minimum, groups = optimal(domain, {**source, i: changed})
                single = any(g in changed for g in domain)
                if (minimum > 1 or (minimum and (i,) not in groups)
                        or single != (dr is not None and dr <= r)
                        or (minimum == 0) != (dt is not None and dt <= r)):
                    raise ValueError("window and nearest-total analyses disagree")
                trials.append(dict(**key, radius=r, individual=single, shared=minimum == 0,
                                   omissions=[list(group_ids) for group_ids in groups]))
    return near, trials, ties


def _summary(near, trials, ties):
    at_gold = sum(x["individual_radius"] == 0 for x in near)
    windows = []
    for r in RADII:
        rows = [x for x in trials if x["radius"] == r]
        conflicts = [x for x in rows if not x["shared"]]
        windows.append(dict(
            radius=r, compatible_at_stated=at_gold,
            restored_individually=sum(x["individual"] for x in rows) - at_gold,
            restored_together=sum(x["shared"] for x in rows) - at_gold,
            unique=sum(len(x["omissions"]) == 1 for x in conflicts),
            tied=sum(len(x["omissions"]) > 1 for x in conflicts),
            changed_row_absent=sum([x["row"]] not in x["omissions"] for x in conflicts)))
    summary = dict(edits=len(near), incompatible_at_stated=len(near)-at_gold, windows=windows)
    for rule in ("individual", "shared"):
        distances = [x[rule+"_radius"] for x in near]
        unlocked = [r for r in distances if r is not None and r > 0]
        summary[rule+"_to_cap"] = dict(restored=len(unlocked), never=distances.count(None),
                                       first=min(unlocked, default=None))
    outside = [x for x in near if x["individual_radius"] != 0]
    counts = {"tied_first": 0, "compatible_first": 0, "always_unique": 0}
    for tie, item in zip(ties, outside, strict=True):
        if tie["tie_radius"] is not None:
            counts["tied_first"] += 1
        elif item["shared_radius"] is not None:
            counts["compatible_first"] += 1
        else:
            counts["always_unique"] += 1
    summary["localization"] = counts
    return summary


def study(source, *, details=False):
    nearest_rows, windows, all_ties = [], [], []
    languages = {}
    for group in source["groups"]:
        near, trials, ties = _table(group)
        languages[group["language"]] = dict(rows=len(group["scores"]), original_shared=True,
                                            gold=sum(group["counts"]), cap=group["tokens"],
                                            **_summary(near, trials, ties))
        nearest_rows.extend(near)
        windows.extend(trials)
        all_ties.extend(ties)
    result = dict(languages=languages, overall=_summary(nearest_rows, windows, all_ties))
    # Commit to individual row coordinates, all tied omissions and nearest totals.
    all_rows = dict(nearest=nearest_rows, cases=windows, ties=all_ties)
    blob = json.dumps(all_rows, sort_keys=True, separators=(",", ":")).encode("ascii")
    result["detail_sha256"] = sha256(blob).hexdigest()
    return dict(**result, **all_rows) if details else result


def example(source, language, row, field, step, low, high):
    group = next(g for g in source["groups"] if g["language"] == language)
    if not 1 <= row <= len(group["scores"]) or not 1 <= low <= high <= group["tokens"] or high-low >= 4096:
        raise ValueError("expected an existing row and a window of 1..4096 totals within the token cap")
    rows = []
    for i, scores in enumerate(group["scores"], 1):
        if i == row:
            scores = next(c for f, s, c in linked_counts.edits(scores) if (f, s) == (field, step))
        rows.append(dict(row=i, **dict(zip(FIELDS, scores, strict=True))))
    return dict(locator=f"CoNLL-2003 Table 5 {language}, synthetic row {row} {field} {step:+d} unit",
                gold=[low, high], rows=rows, pooled=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="include window, nearest-total and first-tie results")
    mode.add_argument("--example", nargs=6, metavar=("LANG", "ROW", "FIELD", "STEP", "LO", "HI"),
                      help="emit a single edited request for shared_counts.py --input -")
    parser.add_argument("--pdf", type=Path, help="also verify the local ACL source with Poppler")
    args = parser.parse_args()
    source = linked_counts.load(args.pdf)
    if args.example:
        lang, row, field, step, low, high = args.example
        if lang not in ("English", "German") or field not in FIELDS or step not in ("-1", "1", "+1"):
            parser.error("use English/German, precision/recall/f1 and -1/+1")
        try:
            request = example(source, lang, int(row), field, int(step), int(low), int(high))
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(request))
        return
    results = study(source, details=args.json)
    if args.json:
        print(json.dumps(dict(**results, projection_sha256=linked_counts.PIN,
                              original_pdf_sha256=source["sha256"], verified_pdf=args.pdf is not None),
                         sort_keys=True))
        return
    print("CoNLL-2003 |", "local PDF verified" if args.pdf else "numeric transcription only")
    for lang, result in results["languages"].items():
        print(f"{lang}: {result['rows']} original rows share G={result['gold']}.")
    total = results["overall"]
    print(f"{total['incompatible_at_stated']}/{total['edits']} synthetic edits incompatible at stated G")
    print("radius | restored separately | restored jointly | unique omission | tied omissions")
    for case in total["windows"]:
        print("{radius:6d} | {restored_individually:19d} | {restored_together:16d} | "
              "{unique:15d} | {tied:14d}".format(**case))
    print("Extending G to the full token cap, joint compatibility returns for",
          total["shared_to_cap"]["restored"], "edits. See SHARED.md for limits.")
    print("First change from a unique omission:", total["localization"])


if __name__ == "__main__":
    main()
