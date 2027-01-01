# BylineScope

**Check author footnotes and table arithmetic in a paper, right on your computer.** Trace a finding to the source line and see whether rounding could explain the difference.

**[The page says 2025. Where does the link point?](https://zaki-zzz.github.io/BylineScope/doi.html#en/2)** Toggle the PDF link boxes in five fictional citations. No installation or upload. [Read the comparison on published papers](DESTINATIONS.md).

**[Which page did this DOI come from?](PRINTED.md)** Open two identical citations on different pages. Try the offline PDF in the source checkout and replay the results from 99 papers.

**[Why does one DOI stay blank?](REFERENCES.md#why-does-a-doi-stay-blank)** Try a two-line example. On 60 additional PDFs, shortened lookup previews fell from 41 to zero. [See which complete identifiers also need review.](REFERENCES.md#browser-test-2027-01-01)

**[When does a line break point to the wrong paper?](PAPER-LINKS.md)** Replay 511 link fragments from published software papers. Correct attachments rose from 451 to 477. See why a period followed by a year can still require a manual check. [Earlier synthetic test](DOI-TRIAL.md).

**[Can six scores agree with the total?](https://zaki-zzz.github.io/BylineScope/drop.html#en)** Try the reported percentages, then change one. [Recompute 48 tests from the published counts](DROP.md) and see which direction explains the table.

**[Three tests pass in pairs. Can they all be true?](https://zaki-zzz.github.io/BylineScope/joint.html#en)** A and B disagree on four questions. B and C disagree on four. Can A and C disagree on twenty? [Check one joint table](JOINT.md).

[What if two p values trade places?](https://zaki-zzz.github.io/BylineScope/matrices.html#en) Switch between six tasks and two missing-score rules. [Replay both checks](MATRICES.md).

**[Can 80% vs 90% give p = 0.010?](https://zaki-zzz.github.io/BylineScope/paired.html#en)** On 100 paired questions, all 11 possible tables miss that printed value under the two-sided exact McNemar test. Type `0.01` and two tables fit. [Check the calculation and verify a saved report](PAIRED.md).

**[Can two sentences change the winner?](https://zaki-zzz.github.io/BylineScope/fixed.html#en)** · On two published English outputs the same file leads under both complete references. Of 17,205 two-sentence substitutions, 105 flip the order. [Recheck all 66 comparisons](FIXED.md) or [count the 3,388 revisions that change the table](RANK-CHANGES.md).

[How many pairs can reverse at once?](ORDERS.md) Of 13 pairs that can each reverse, at most 10 reverse together. A common revision needs at least 26 sentences to do it. Run `python rank_orders.py` to check all 246 candidate orders for the 12 files.

[Can all 924 six-file rankings agree and still be wrong together?](SUBRANKINGS.md) Four revisions pass every local check, yet no single revision can give the target order at a fixed reference size. Run `python subrankings.py --example`. [Open the interactive ranking](https://zaki-zzz.github.io/BylineScope/panels.html#en)

**[Dutch ranking study](https://zaki-zzz.github.io/BylineScope/#en)** · Five sentence changes can reverse a pair. Five simultaneous reversals take 35. [Check the assumptions and replay](SENTENCES.md).

**[Download current source](https://github.com/zaki-zzz/BylineScope/archive/refs/heads/main.zip)** · [Download Windows x64 Portable ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2-windows-x64.zip) · [Read a sample PDF](READER.md#english) · [简体中文](README.zh-CN.md)

Extract the source ZIP. Open `index.html`, switch to **English** and go to **Bundle → Open received bundle → Try evidence map**. Choose **Discrepancies** and follow the link to the source row. A mismatch is a reason to review the calculation.

[![Synthetic evidence map linking a table discrepancy to the original row and attachment](map-en.png)](REVIEW.md#english)

[Generic ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2.zip) · [SHA-256 checksums](https://github.com/zaki-zzz/BylineScope/releases/tag/v0.14.2) · [Review Criteria](INTEGRITY.md)

[Eleven tables agree row by row. Why does none add up?](TYPED.md) Check a proposed count vector against 12 CoNLL-2002 papers with `python typed_counts.py`.

[Why two extra Dutch entities change the comparison](TYPED.md#checking-the-archived-labels) · Compare both archived versions with the same 12 tables using `python archive_counts.py`.

[Eight comparisons can reverse. How many can reverse together?](REVISIONS.md) Run `python revision_bounds.py` to check 60 possible orders from the same Dutch score tables.

[Every pair of rows agrees. Why do the three disagree?](SHARED.md) Run `python shared_counts.py` in the current source checkout to see all three explanations.

[Replay the comparison](SPEC.md) · Python 3.10+ · `python reproduce.py`

<a id="english"></a>

<details>
<summary>More checks, datasets and command-line tools</summary>

[Can two tables agree on the number of entities?](COUNTS.md) · Replay 34 published rows and 204 edits offline with `python linked_counts.py`.

[Trace a discrepancy to the original row offline](REVIEW.md) · Open `index.html#receive` and select **Try evidence map**. Compare two identical rows under different averaging rules. [Synthetic evidence ZIP](evidence/map-example.zip)

[Try six tables offline](reviewer/README.md) · Select an evidence cell, save a CSV and check your decisions. [Practice ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/reviewer-v1/BylineScope-reviewer-v1.zip)

[Try the local CLI, agent skill and MCP server](AGENT-TOOLS.md) with a synthetic table in one command.

[Check publication updates offline or configure metadata access](SOURCES.md)

[Compare a transcribed settings table to an exact JSON path](ALIGNMENT.md)

[Run Audit 100 locally](audit100/README.md) · 90 synthetic checks and 10 public correction links.

For a quick local check run `python reproduce.py`. The full 100-case evaluation uses `python benchmark.py` with Node.js 20+ and Poppler on PATH. In the Windows portable folder you can replace `python` with `.\runtime\python.exe`. The ZIP includes Python, while Node and Poppler are separate.

</details>

## Why BylineScope

- **Zero-account, offline-capable verification**: Extract the archive and open `index.html` directly in a browser. Inspect local PDFs, search **149,903 active ROR institutions** offline, compare passages, map numbered citations, and audit received evidence bundles with zero network calls.
- **Source-bound evidence instead of vague summaries**: Trace co-first and correspondence labels directly to PDF line crops and TeX source lines ([PROOF.md](PROOF.md)). Recompute table cells with exact rational rounding bounds ([WALKTHROUGH.md](WALKTHROUGH.md)) or withhold cell values while an assistant proposes formulas from table layout alone ([BLIND.md](BLIND.md)).
- **Cryptographically verifiable handoffs**: Collect snapshots and source attachments into an unencrypted local ZIP with item digests (`verify_bundle.py`), then perform blind second-reader comparisons before revealing original notes ([REVIEW.md](REVIEW.md#english)).

---

## 30-Second Quickstart

### 1. Instant Browser Mode (No Python or Installation Required)

1. Download and extract the [Generic ZIP](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2.zip) (or clone this repository).
2. Double-click **`index.html`** and click **`English`** in the top-right corner.
3. Try any offline synthetic walkthrough immediately:
   - **Local PDF bylines**: Click **Try sample** under *Read local PDF first page*, click the three author names in order, then click **Check byline →** ([READER.md](READER.md#english)).
   - **Global institution directory**: Click **Global institutions** to search 149,903 ROR organizations, inspect parent/child hierarchies, and export CSV/JSON shortlists ([ATLAS.md](ATLAS.md#english)).
   - **Independent bundle review**: Open **Bundle → Open received bundle → Try example** to record independent decisions and compare against original notes ([REVIEW.md](REVIEW.md#english)).

### 2. Full Local Server Mode (Live Metadata & Poppler Table Arithmetic)

- **Windows x64 Portable**: Extract [BylineScope-v0.14.2-windows-x64.zip](https://github.com/zaki-zzz/BylineScope/releases/download/v0.14.2/BylineScope-v0.14.2-windows-x64.zip) into a new local folder and run **`start.cmd`** (CPython runtime included; run [`install-pdf.cmd`](PDF-TOOLS.md) to optionally add pinned Poppler tools; details in [WINDOWS.md](WINDOWS.md)).
- **macOS / Linux / Source**: Requires Python 3.11+ (standard library only, no `pip` dependencies) and optional [Poppler](https://poppler.freedesktop.org/) (`pdftotext`, `pdftoppm`) for server-side PDF arithmetic:

```sh
sh start.sh
# or directly:
python3 -B -X utf8 serve.py
```

To verify a standalone table-arithmetic replay receipt offline against a PDF:

```sh
python3 -B recheck.py /path/to/synthetic-flight.pdf
```

---

## Workbench Modules

| Category | Module | What It Verifies | Network Mode | Guide |
|---|---|---|---|---|
| **Authorship & Catalogs** | **Authors** (`#people`) | DBLP / ORCID / Wikidata lookup, byline position filtering, Crossref update checks, CSV/JSON/BibTeX/RIS export | Offline local PDF + opt-in live lookup | [README](README.zh-CN.md) · [CONTEXT.md](CONTEXT.md) |
| | **Byline evidence** (`#proof`) | Side-by-side comparison of PDF first-page crops, LaTeX author macros, JATS and OpenAlex roles (keeping equal contribution distinct from co-first) | Offline (PDF/TeX) + opt-in live fetch | [PROOF.md](PROOF.md#english) · [PDF-ROLES.md](PDF-ROLES.md) · [TEX-ROLES.md](TEX-ROLES.md) |
| | **Versions** (`#versions`) | Author additions, removals, reordering and name variants across arXiv versions and published Crossref DOIs | Live lookup + offline sample | [VERSIONS.md](VERSIONS.md) |
| | **Batch lookup** (`#batch`) | Batch screening of DOIs and DBLP PIDs for retractions, corrections and expressions of concern | Live lookup + offline sample | [SCREEN.md](SCREEN.md) |
| | **Global institutions** (`#institutions`) | Offline search across 149,903 ROR v2.17 institutions, 34 Chinese regional divisions, Wikidata Chinese aliases, and hierarchy trees | 100% offline (opt-in DBLP link in live mode) | [ATLAS.md](ATLAS.md#english) |
| **Numbers, Figures & Text** | **Table check** (`#paper`) | Cell-level mean/sum/difference/percentage recomputation with half-ULP rounding intervals and blind assistant formula proposals | Local server + Poppler | [WALKTHROUGH.md](WALKTHROUGH.md#english) · [BLIND.md](BLIND.md#english) · [BLIND-METHOD.md](BLIND-METHOD.md) |
| | **Metrics & Baselines** (`#metrics`) | Exact-rational P/R/F1 consistency with TP/FP/FN counts, plus cross-paper quoted baseline condition checks | 100% offline | [METRICS.md](METRICS.md#english) · [BASELINES.md](BASELINES.md#english) |
| | **Figures** (`#figures`) | Up to 8×8 panel crops across images or PDFs, orientation matching, alpha overlay, and amplified RGB difference maps | 100% offline | [FIGURES.md](FIGURES.md#english) · [FIGURE-METHOD.md](FIGURE-METHOD.md) |
| | **Parallel text** (`#parallel`) | Side-by-side Chinese ↔ English passage matching with asymmetric quantity highlights and optional local CPU semantic encoder | 100% offline (opt-in local encoder) | [PARALLEL.md](PARALLEL.md#english) · [SEMANTIC.md](SEMANTIC.md) |
| **Bibliography & Audit Trail** | **CV check** (`#cv`) | Line-by-line reconciliation between a local CV (PDF/TXT) and an exported author bibliography | 100% offline | [CV.md](CV.md#english) |
| | **References** (`#references`) | Local reference parsing and editing before opt-in Crossref DOI/title verification | Offline parse + opt-in Crossref | [REFERENCES.md](REFERENCES.md) |
| | **Citation map** (`#cite-map`) | Link numbered in-text citations (`[1, 3–5]`) to bibliography entries and imported Crossref snapshots | 100% offline | [CITE-MAP.md](CITE-MAP.md#walkthrough) |
| | **Repositories** (`#artifact`) | Public GitHub and Hugging Face creation/push timestamps compared against paper acceptance dates | Live lookup + offline sample | [ARTIFACTS.md](ARTIFACTS.md#english) |
| | **Evidence bundle** (`#bundle` / `#receive`) | Package up to 24 snapshots/files (64 MiB) with SHA-256 manifests; conduct blind independent review and quote line-matching | 100% offline | [BUNDLE.md](BUNDLE.md#english) · [REVIEW.md](REVIEW.md#english) |

![Offline ROR institution hierarchy explorer](byline-atlas.png)

![Independent evidence bundle review and quote verification](byline-receive.png)

---

## Privacy, Scope & Methodological Boundaries

- **Local-first data custody**: Browser and Python server communicate strictly over `127.0.0.1` without persistent query logs. Local PDFs, CVs, and evidence bundles never leave your device unless you explicitly share exported files. Keep case materials private; use synthetic inputs when filing [software bug reports](https://github.com/zaki-zzz/BylineScope/issues/new/choose).
- **Technical checks vs. formal findings**: Rounding discrepancies, version edits, repository dates, or retraction links are technical observations — none of them alone establish research misconduct or individual responsibility. Review [INTEGRITY.md](INTEGRITY.md) for strict evidentiary separation between technical checks, publisher notices, and formal institutional findings.
- **Explicit AI boundaries**: All built-in examples use synthetic fixtures. Optional CLI handoffs ([CLI-SETUP.md](CLI-SETUP.md#english)) never execute automatically; in blind table mode, cell values stay on your machine while the assistant sees only structural coordinates and unit types.

---

## Local Verification & Test Suite

Verify your Python + Poppler setup and run the offline Python and JavaScript test suites:

```sh
python3 -B -X utf8 check_setup.py --require-pdf
python3 -B -X utf8 -m unittest discover
python3 -B -X utf8 walkthrough.py --out sample-results
python3 -B -X utf8 screen.py --demo --out demo-run
python3 -B -X utf8 context_notes.py --demo
python3 -B -X utf8 reference_check.py --demo
```

With Node.js 20+, run the 190 offline module checks:

```sh
node --test role_checks.cjs cv_checks.cjs bundle_checks.cjs figure_checks.cjs figure_input_checks.cjs metric_checks.cjs baseline_checks.cjs parallel_checks.cjs parallel_docs_checks.cjs cite_map_checks.cjs tex_role_checks.cjs pdf_role_checks.cjs role_clip_checks.cjs proof_checks.cjs browser_line_checks.cjs atlas_query_checks.cjs atlas_list_checks.cjs atlas_snapshot_checks.cjs received_bag_checks.cjs second_review_checks.cjs reader_task_checks.cjs
```

## Data Sources & Related Work

Data sources and licenses: [DBLP](https://dblp.org/) · [ROR](https://ror.org/) ([attribution & checksums](ATLAS.md)) · [ORCID](https://orcid.org/) · [Wikidata](https://www.wikidata.org/) · [OpenAlex](https://openalex.org/) · [Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) · [Europe PMC](https://europepmc.org/) · [arXiv](https://arxiv.org/) · [CSRankings](https://github.com/emeryberger/CSrankings) (CC BY-NC-ND 4.0, cached locally on demand and never redistributed).

Related open-source tools: [comparxiv](https://github.com/temken/comparxiv) (arXiv text diffs), [RWCheck](https://github.com/khan-lab/rwcheck) and [Retraction Radar](https://github.com/HelenoPaiva/Retraction-Radar) (retraction screening), and [paper-fact-check](https://github.com/Biajin-PKU/paper-fact-check). BylineScope unifies local byline-footnote tracing, blind table arithmetic replay, figure/text comparison, and manifest-checked evidence bundles in one offline-capable workbench.
