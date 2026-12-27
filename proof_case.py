"""Recheck synthetic displayed means against independently rounded hidden numbers."""
from decimal import Decimal, ROUND_HALF_EVEN
import json
from pathlib import Path
from tabcheck import measure
from skills.bylinescope.scripts import byline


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
                injected=injected, missed_injections=misses, skill_replays=count)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
