# source_facts: numbers the paper takes from the public Endpoints repositories

## What it is for

Sections IV and VI print rule and client numbers that do not come from `data/raw`: run durations (600 s at
concurrency 1 to 32, 2,400 s above 32), the Ultra Low ceiling (C_min at most 32), the 32-point cap, the v0.7 P95
TTFT percentile, the six-week model-list lead time, the 64-bit per-query tag, the four SWE-bench runs, the review
calendar (60-day embargo, 21-day objection window, day 42), the 10% and 5% reproducibility margins, and the
reference client's documented behavior (20 to 100 microseconds of TTFT bias, about 300k queries/s at 14 workers
with 1,000-character queries, about 47 microseconds per request, about 90.6k and 133k streaming queries/s, two-socket
test servers, 613 dataset conversations, a drain tail of up to an hour). Before these passed
`artifact/verify/prose_numbers.py` only because unrelated `results.json` values happened to match. This unit makes
each one a results key with its file, line, and quote.

## Inputs

- `artifact/sources/ENDPOINTS_REPOS_MANIFEST.json`: repository, commit, and sha256 of every file read.
- `artifact/sources/repo_cache/<POL|EP>/<path>`: the five repository files the facts come from, cached at the
  recorded commits so the default run needs no network. `POL` is github.com/mlcommons/endpoints_policies @
  `44ae37718c90`, `EP` is github.com/mlcommons/endpoints @ `2282c2807b6f`.
- `artifact/sources/mlcommons_endpoints_page_2026-11-24.txt`: the archived benchmark page (7 to 32 points).

## Method

For each fact the script (1) checks the cached file's sha256 against the manifest (with `--fetch`, a missing or
mismatched file is re-fetched with `git fetch --depth 1 origin <commit>` and checked again); (2) reads the recorded
line and asserts the quote is on it; (3) parses every number written in the quote and asserts that each number the
paper uses is among them; (4) writes the key with `value` (the parsed numbers the paper uses), `unit`, `source`
(repo, commit, file, line, quote), and `paper` (the wording the paper uses and where). Facts the source states in
words (three publication modes, two cohort dates, every two cohorts and adoptable for four) carry an empty value
list and the quote. No outcome number is typed in the script.

## Limits

The facts are the sources' own statements at the recorded commits. The duration rows are marked "Example values,
subject to ratification" in the rules (key `duration_example_values_flag`), and the 10% and 5% margins await a
working-group decision (`repro_margin_pending_decision`); the paper says both. Client capacities were measured by
the client's developers against a no-compute test server; the paper reports them as documented, not as measured
by us.

## Run

