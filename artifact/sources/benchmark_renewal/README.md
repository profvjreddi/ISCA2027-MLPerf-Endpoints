# Benchmark renewal: TPC and SPEC family-wide workload dates

Curated input for the TPC and SPEC family lines of Fig. 2c (model half-life). These suites publish no dated
membership lists, so each benchmark's entry (approval or release) month and exit (obsolete or retired) month
was read from the TPC and SPEC websites on 2026-11-27 and recorded with the exact sentence that states it.
This is constructed input, not results rows.

- `tpc_workloads.json`, `spec_workloads.json`: one object per benchmark, `{name, entry, exit, status,
  entry_source: {file, url, quote}, exit_source, notes}`. `file` names a saved page in `pages/`.
- `pages/`: the saved pages that the quotes come from, unchanged (file name = URL with `/` replaced by `_`).
- `SOURCES_fetch_log.md`: every page fetched while building the lists, with URL, fetch date, and HTTP status,
  plus what was tried for each date that could not be found.

Scope. TPC: every TPC benchmark, current and obsolete, except TPC-Pricing and TPC-Energy (add-on
specifications). SPEC family: SPEC benchmark products other than SPEC CPU (shown on its own in Fig. 2c), the
embedded (EEMBC-derived) and graphics/workstation groups, and measurement tools. Each version of a versioned
product (SPECjbb2000/2005/2013/2015, TPCx-HS v1/v2) counts as its own workload, as SPEC CPU suites do.

Use. `artifact/analyses/halflife/analysis.py` (section "TPC and SPEC family-wide") builds monthly snapshots
from these months and applies the same estimator as for MLPerf. Benchmarks without a sourced entry month, or
retired without a sourced exit month, are left out and listed in `results.json` (`<suite>_summary.value.
workloads_left_out`). An independent check compared every quote with its saved page.

Date rules (after the independent check). Entry = the earliest TPC or SPEC public statement that the
benchmark is approved or available (press release where one exists, else an approval statement, else the
specification's initial release). Exit = the month TPC or SPEC declared the benchmark obsolete or retired, or
stopped accepting new results, whichever its page states. A benchmark counts once across specification versions
unless TPC or SPEC lists the versions as separate benchmarks in its own benchmark menu or product list
(TPCx-HS V1/V2, TPCx-AI Version 1/2, SPECjbb2000 to 2015); TPC-DS and TPC-H appear once and count once. The check disputed 7 of 91 dates: TPCx-V and TPCx-HCI entries moved to
their announcements, SFS97's exit to its June 2001 suspension, TPC-DI's entry is unresolved, and TPCx-HS v1 is
marked superseded_unconfirmed; the last two were already left out. Its scripts are recorded in the
commit message.
