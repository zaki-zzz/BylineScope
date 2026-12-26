"""Select formula coordinates without disclosing table values to the selector."""
import json
import re

import recheck
import tabcheck


# Emit only constants. Never copy arbitrary matches, snippets or column widths.
_HINTS = (
    ("weighted", r"\bweighted\b|加权"),
    ("mean", r"\b(?:average|mean|avg)\b|均值|平均"),
    ("sum", r"\b(?:total|sum)\b|总计|合计|总和"),
    ("difference", r"\b(?:difference|diff|delta)\b|差值|差额|Δ"),
    ("baseline", r"\bbaseline\b|基线"),
    ("change", r"\b(?:change|increase|gain|relative)\b|变化|增幅|相对"),
    ("ratio", r"\b(?:ratio|proportion|share)\b|占比|比例"),
    ("percent", r"\b(?:percentage|percent)\b|百分比"),
)
_HINTS = tuple((hint, re.compile(pattern, re.I)) for hint, pattern in _HINTS)
_INSTRUCTIONS = """Select a formula for one reported cell using the supplied layout alone.
Do not use tools, files, network or any other sources. Return only a JSON object
with the supplied ticket and a checks array. Return an empty array when unsure.
A row lists its numeric cells in order. Cell numbering starts at one. The unit
'number' means no percent sign was attached. Hints are possible header terms.
For one well-supported formula return one check with op and points. Each point
contains only line and cell. List distinct inputs in order, followed by the
exact target as the last point. Only use listed numeric coordinates.
For a clear mean header and repeated rows whose last cell is the mean, use
all preceding cells in the target row. Do not infer weights or omit inputs.
mean is an equal-weight mean and sum is a total of at least two inputs.
With exactly two inputs A and B, difference means B minus A, percent_of means
100 times B divided by A, and percent_change means 100 times (B minus A) divided
by A. Do not supply numbers from the table, explanations or computed values.
"""


def _obj(**properties):
    return dict(type="object", additionalProperties=False,
                properties=properties, required=list(properties))


def _schema():
    point = _obj(line={"type": "integer"}, cell={"type": "integer"})
    check = _obj(op=dict(type="string", enum=sorted(tabcheck.OPS)),
                 points=dict(type="array", items=point))
    return _obj(ticket={"type": "string"}, checks=dict(type="array", items=check))


def _layout(lines, line, cell):
    """Describe up to 20 nearby rows, reserving space for header hints."""
    rows = []
    for n in range(max(1, line - 32), min(len(lines), line + 32) + 1):
        raw = lines[n - 1]
        # Same line bound as tabcheck.tokens. Do not truncate a longer row.
        if len(raw) > 1200:
            continue
        cells = tabcheck.tokens(raw)
        if len(cells) > 41:
            continue
        hints = [hint for hint, pattern in _HINTS if pattern.search(raw)]
        if cells or hints:
            rows.append(dict(line=n, hints=hints,
                             units=["%" if c["unit"] == "%" else "number" for c in cells]))
    if not any(r["line"] == line and cell <= len(r["units"]) for r in rows):
        raise ValueError("unknown target")
    nearest = sorted(rows, key=lambda r: (abs(r["line"] - line), r["line"]))
    headers = [r for r in nearest if r["hints"] and r["line"] < line][:4]
    keep = headers + [r for r in nearest if r not in headers][:20 - len(headers)]
    return dict(target=dict(line=line, cell=cell),
                rows=sorted(keep, key=lambda r: r["line"]))


def prepare(doc, page, line, cell):
    """Only prompt and schema are intended for the remote model."""
    target = [page, line, cell]
    if any(type(n) is not int or n < 1 for n in target):
        raise ValueError("use positive integer coordinates")
    if page > len(doc["pages"]) or page > recheck.PAGE_LIMIT:
        raise ValueError("unknown page")
    lines = doc["pages"][page - 1]
    if line > len(lines):
        raise ValueError("unknown target")
    layout = _layout(lines, line, cell)
    schema = _schema()
    # Bind the local source, extraction and prompt template before inserting
    # the derived ticket. The ticket alone is not proof of a model call.
    binding = recheck.digest(dict(version="blind-table/1", source=doc["sha"],
                                   page_text=recheck.digest(lines), target=target,
                                   instructions=_INSTRUCTIONS, layout=layout, schema=schema))
    ticket = recheck.digest(["blind-table/ticket/1", binding])
    payload = json.dumps(dict(ticket=ticket, layout=layout), separators=(",", ":"))
    return dict(prompt=_INSTRUCTIONS + payload, schema=schema, binding=binding,
                layout=layout, target=target, ticket=ticket)


def _keys(value, fields):
    if type(value) is not dict or value.keys() != fields:
        raise ValueError("unexpected proposal fields")


def evaluate(doc, task, proposal):
    """Validate an untrusted coordinate proposal and recompute on the host."""
    if (type(task) is not dict or type(task.get("target")) is not list
            or len(task["target"]) != 3):
        raise ValueError("invalid task")
    current = prepare(doc, *task["target"])
    if current != task:
        raise ValueError("task or document changed")
    _keys(proposal, {"ticket", "checks"})
    if proposal["ticket"] != current["ticket"]:
        raise ValueError("wrong ticket")
    checks = proposal["checks"]
    if type(checks) is not list or len(checks) > 1:
        raise ValueError("expected zero or one check")
    if not checks:
        return None
    check = checks[0]
    _keys(check, {"op", "points"})
    op, points = check["op"], check["points"]
    if type(op) is not str or op not in tabcheck.OPS:
        raise ValueError("unknown operation")
    if type(points) is not list or not 3 <= len(points) <= 41:
        raise ValueError("invalid point count")
    allowed = {r["line"]: len(r["units"]) for r in current["layout"]["rows"]}
    page = current["target"][0]
    positions = []
    for point in points:
        _keys(point, {"line", "cell"})
        line, cell = point["line"], point["cell"]
        if (type(line) is not int or type(cell) is not int
                or not 1 <= cell <= allowed.get(line, 0)):
            raise ValueError("coordinate outside layout")
        positions.append([page, line, cell])
    if positions[-1] != current["target"]:
        raise ValueError("wrong target")
    # The shared calculator enforces uniqueness, operation arity, unit
    # compatibility and denominator intervals before returning a result.
    return tabcheck.from_positions(doc["pages"], op, positions)
