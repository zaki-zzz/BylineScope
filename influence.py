"""Article-level citation candidates for a selected DBLP PID. No person score."""

from datetime import datetime, timezone
from fractions import Fraction
import http.client
import json
import re
import threading
import time
import urllib.parse

import records

# See https://help.openalex.org/api/filtering/ and
# https://help.openalex.org/api/authentication/
_LIMIT = 200
_BATCH = 40
_ENDPOINT = "https://api.openalex.org/works?"
_WORK = re.compile(r"https://openalex\.org/W[1-9][0-9]*")
_GATE = threading.Lock()
_next_call = 0.0


def _query(dois,fields="id,doi,cited_by_count"):
    # A comma between unquoted values starts a new filter.
    def literal(doi):
        value = "https://doi.org/" + doi
        return '"' + value + '"' if "," in value else value

    return _ENDPOINT + urllib.parse.urlencode({
        "filter": "doi:" + "|".join(map(literal, dois)),
        "select": fields,
        "per_page": 100,
    })


def _batches(dois):
    batch = []
    for doi in dois:
        # Keep unsupported filter syntax in the denominator, never send it.
        if any(c in doi for c in '|"'):
            continue
        if batch and (len(batch) == _BATCH or len(_query(batch + [doi])) > 7000):
            yield batch
            batch = []
        batch.append(doi)
    if batch:
        yield batch


def _request(batch,fields="id,doi,cited_by_count",size=1<<20):
    # Space requests even across concurrent local lookups. Do not retry
    # throttled requests or switch credentials.
    global _next_call
    with _GATE:
        delay = _next_call - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        _next_call = time.monotonic() + 0.3
    payload = json.loads(records._read(_query(batch,fields),size))
    rows = payload["results"]
    if not isinstance(rows, list) or payload.get("meta", {}).get("count", len(rows)) != len(rows):
        raise ValueError("Incomplete OpenAlex result page")
    return rows


def _matches(batch, rows):
    # Reject conflicting IDs/counts for one DOI instead of taking the higher one.
    seen = {}
    conflicts = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw = row.get("doi")
        if not isinstance(raw, str):
            continue
        doi = records._doi(raw.lower().removeprefix("https://doi.org/"))
        if doi not in batch:
            continue
        count, source = row.get("cited_by_count"), row.get("id")
        if (type(count) is not int or count < 0 or not isinstance(source, str)
                or not _WORK.fullmatch(source)):
            continue
        pair = (count, source)
        if seen.setdefault(doi, pair) != pair:
            conflicts.add(doi)
    return {doi: pair for doi, pair in seen.items() if doi not in conflicts}


def _annual_candidates(items, as_of, conflicting_years):
    """Rank all dated matches by citations per inclusive calendar year."""
    dated = []
    for item in items:
        year = str(item["year"])
        if (item["doi"] in conflicting_years or not re.fullmatch(r"[1-9][0-9]{3}", year)
                or int(year) > as_of):
            continue
        dated.append(dict(item, years=as_of - int(year) + 1))
    dated.sort(key=lambda w: (-Fraction(w["citations"], w["years"]), w["doi"]))
    return len(dated), dated[:8]


def influence(pid):
    """Return up to eight candidates per ranking using one set of exact DOI matches."""
    result = dict(provider="OpenAlex", checked=datetime.now(timezone.utc).date().isoformat(),
                  state="error", total=0, attempted=0, matched=0, truncated=False, items=[],
                  eligible=0, annual=[])
    try:
        import bibliography
        works = bibliography.profile(pid)["works"]
    except (OSError, RuntimeError, http.client.HTTPException, KeyError, ValueError):
        return result

    by_doi, conflicting_years = {}, set()
    for work in works:
        doi = records._doi(work.get("doi"))
        if doi:
            first = by_doi.setdefault(doi, work)
            if str(first.get("year", "")) != str(work.get("year", "")):
                conflicting_years.add(doi)
    result["total"] = len(by_doi)
    if not by_doi:
        return dict(result, state="empty")

    selected = list(by_doi)
    if len(selected) > _LIMIT:
        # Sample across the full DBLP list rather than only its newest end.
        selected = [selected[i * (len(selected) - 1) // (_LIMIT - 1)] for i in range(_LIMIT)]
        result["truncated"] = True

    items = []
    responded = False
    for number, batch in enumerate(_batches(selected)):
        if number >= 8:  # Bound work even for unusually long identifiers.
            result["truncated"] = True
            break
        result["attempted"] += len(batch)
        try:
            matches = _matches(batch, _request(batch))
        except (OSError, http.client.HTTPException, RuntimeError, ValueError,
                TypeError, KeyError, AttributeError):
            break
        responded = True
        for doi, (citations, source) in matches.items():
            work = by_doi[doi]
            items.append(dict(doi=doi, title=work["title"], year=work.get("year", ""),
                              venue=work.get("venue", ""), citations=citations, source=source))
    result["matched"] = len(items)
    result["items"] = sorted(items, key=lambda x: (-x["citations"], x["doi"]))[:8]
    result["eligible"], result["annual"] = _annual_candidates(
        items, int(result["checked"][:4]), conflicting_years)
    if len(items) == len(by_doi):
        result["state"] = "ok"
    elif responded or result["attempted"] == 0:
        result["state"] = "partial"
    return result
