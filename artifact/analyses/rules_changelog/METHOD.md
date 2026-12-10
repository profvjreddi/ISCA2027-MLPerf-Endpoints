# rules_changelog: MLPerf Endpoints v0.7 -> v1.0 rule changelog

> **Cohorts.** Counts written in this note describe the two November cohorts (2026-11-C0, 2026-11-C1:
> 137 points on 14 curves) unless a passage says otherwise. Since 2026-12-10 the unit also reads cohort
> 2026-12-C0 (190 points on 21 curves in all); `results.json` holds the current values, and the paper prints
> only those. Submitter labels follow the three-cohort order (Sub-B, Sub-C and Sub-D were Sub-D, Sub-B and
> Sub-C before; pre-registration files keep the labels of their date).

`analysis.py` reads only `data/raw` and writes `results.json` (key names in brackets below). The manifest block records script SHA-256, command, run time, library versions, and the SHA-256 of the six inputs. Nothing is sampled.

Kinds: **rule_text** = a sentence located in a rule or README file (file:line); **count** = a tally
of published files or declared fields; **derived** = a min/max or ratio of other values;
**metadata** = a label, date, or file list. No number in this unit is measured by a benchmark
client; the thresholds are **declared** constants copied by regex from the README, and the
artifact tallies are **counts** (constructed from published files).

## Inputs

- `endpoints/endpoints_policies_endpoints_rules.md` (SHA-256 `47aec0ea...`), the rules cited as [16]
  (`mlcommons2026endpointsrules`). Header: "Version 1.0 Draft — 2026-05-05" (line 3).
- `endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md`, the multi-turn README cited as
  [17] (`mlcommons2026endpointsmultiturn`). Source of the threshold values.
- `endpoints/endpoints_results_v0.7/README.md`, v0.7 and v1.0 public CSVs, and the v0.7 / v1.0
  results trees, for corroboration tallies only.

## Central caveat: there is no v0.7 rules document

Every file under `data/raw` whose name contains "rule" or "polic" was listed
[`rules_like_files_in_raw`]; exactly one is an Endpoints rules file, and it is the v1.0 draft
[`endpoints_rule_documents`, `v07_rules_document_present` = false]. The v0.7 side of the changelog
therefore comes only from sentences in which the v1.0 draft itself describes v0.7
[`v07_mentions_in_rules`, 6 lines: 83, 195, 1306, 1388, 2344, 2405]. Where the draft does not
describe the v0.7 rule, the v0.7 column says "not stated in source". A true side-by-side diff
needs the v0.7 rules text (the `endpoints_policies` repository at the v0.7 submission commit),
which is not in `data/raw`.

## Changelog [`changelog_rows`]

All locations are in `endpoints/endpoints_policies_endpoints_rules.md` unless noted.
"Stated change" = the v1.0 text itself says this differs from v0.7 or is new in v1.0.

| # | Change | v0.7 text | v1.0 text | Stated change | One-line description |
|---|---|---|---|---|---|
| 1 | TTFT percentile P95 -> P90 | :1306 (retrospective) | :1290, :1292, :1307 | yes | Primary TTFT and the publication plot move from P95 to P90; per-user speed = 1000 / TPOT P90. |
| 2 | Steady-state window | :1388, :1412 (retrospective) | :1386, :1391 (s4.4) | yes | Official metrics move from the whole post-TEST_STARTED run to a detected steady-state window; whole-run becomes supplementary/fallback. |
| 3 | Rated-power normalization, Tier 3 | not stated in source | :1461 (s4.5 "introduces ... for v1.0"), :1522, :1534 | yes | Throughput per provisioned kW, starting at Tier 3 (component sum + margin); Tier 2 target, Tier 1 undefined; section tentative. |
| 4 | Per-point node declaration | not stated in source | :1827, :1905, :2711 | no (part of new s4.5.3) | Optional `nodes_used` per point scales the power denominator by whole-node fraction; undeclared = full provisioned power. |
| 5 | Rolling dated cohorts | :83 ("v0.7 round (which closed on 2026-06-26)") | :81, :2746, :2800 | yes | v1.0 opens 2026-10-12 "after which rolling submission begins"; cohort number in the result ID; seed sets and drafter approvals tied to cohorts. |
| 6 | Offline point; minimum points | not stated in source | :2219, :1962, :1963 | yes (Offline "newly introduced for v1.0") | Single-turn minimum 8 points (1+3+3+1, Offline new); multi-turn minimum 7 (1+3+3). v0.7 minimum not stated. |
| 7 | SWE-bench accuracy runs + inline accuracy | not stated in source | :1334, :1347, :1372 | no | Multi-turn: one SWE-bench run per region (N = 4), mean-gated; inline score on every point, gated per point. |
| 8 | Salting requirements | :2405-2407 (v0.7 note: salting required when warmup uses performance data; client flag off by default) | :2399 (same warmup requirement), :926 (agentic salt MUST be enabled), :844 | no | Warmup salting rule is the same in both; v1.0 adds a mandatory agentic salt. "Off by default" is a client default, not a rule. v0.7 performance-run salting rule not stated in source. |
| 9 | Approved drafter list | not stated in source | :723 ("**v1.0 change.**") | yes | Speculative decoding governed by a curated per-benchmark drafter list; drafter configuration may vary per point. |

"Session tags" is not a changelog row: the rules contain the word "session" zero times
[`session_word_hits_in_rules` = 0], and no v0.7 text on a session header exists.

### Corroboration from published artifacts (counts, not rules)

- Row 1: v0.7 and v1.0 public CSVs both carry only p50/p95/p99 latency columns
  [`csv_v07_latency_columns`, `csv_v10_latency_columns`]; TTFT P90 is present in all 137 v1.0
  `result_summary.json` percentiles [`v10_points_with_ttft_p90_in_summary` = 137/137].
- Row 2: **0 of 137** v1.0 points carry a non-empty `steady_state` block in `result_summary.json`
  [`v10_points_with_steady_state_block`]. The rule exists in text; the published v1.0 points do not
  show a steady-state result. Do not write that v1.0 results are reported over a steady-state window.
- Row 3: `system_power.json` files: v0.7 0, v1.0 15 [`system_power_files`]; v0.7 CSV
  `power_boundary` = NONE on 100/100 rows [`csv_v07_power_boundary`].
- Row 4: `nodes_used` declared on 85 of 137 v1.0 points, 0 of 100 v0.7 point YAMLs
  [`nodes_used_declared`].
- Row 5: v1.0 tree has two cohort directories (2026-11-C0, 2026-11-C1); result-ID prefixes
  `1.0.0` x13 and `1.0.1` x1 [`cohort_dirs`, `result_id_prefixes_v10`].
- Row 6: published points per curve: v0.7 7-14 over 10 curves, v1.0 7-16 over 14 curves
  [`points_per_curve`] (practice, not the v0.7 rule).
- Row 7: `accuracy_results.json`: v0.7 0, v1.0 129 [`accuracy_results_files`]; v0.7 models are all
  single-turn [`v07_models`].
- Row 8: v0.7 configs with `warmup.salt: true` 44/100; v1.0 multi-turn configs with
  `enable_salt: true` 119/119 [`salt_declared`].

## (a) Which rules version governed v1.0 submissions

- The rules file names itself "Version 1.0 Draft — 2026-05-05" (:3) [`rules_header`]. Its body
  cites later dates, 2026-06-26 and 2026-10-12 [`rules_body_dates_after_header`], so the header
  date is not the revision date of this copy.
- It states the rules are tentative until the v1.0 round opens on 2026-10-12, after which rolling
  submission begins (:80-81) [`rules_stability_note`]; 12 lines carry a `[TENTATIVE ...]` marker
  [`rules_tentative_markers`], and s6 is marked work in progress with values "locked for the v0.7
  submission" (:2344).
- Result IDs encode the rules major.minor version (:2744-2745); all 14 v1.0 packages begin `1.0.`
  [`result_id_prefixes_v10`], so they were submitted under rules version 1.0.
- Stable link: the v0.7 results README points to `github.com/mlcommons/endpoints_policies`
  [`policies_repo_link`]; the multi-turn README links `endpoints_policies/blob/main/endpoints_rules.md`
  [`readme_rules_link`].
- Commit: **not stated in source** for this copy [`rules_doc_commit_sha`]; the raw manifest records
  a local source and SHA-256 only. One v1.0 submission's own docs cite `endpoints_policies` commit
  `fcfb1e34468cf50c9d8fe4c286bf77c2b86aab6a` as "the revision reviewed on 2026-11-03" and say its
  applicability to the bound ruleset "must be confirmed during review"
  [`submission_docs_policies_commits`]. That is a submitter reference, not a statement of which
  revision governs; whether it matches this copy is not established.

## (b) Configuration between points; reconfiguration time

- Drafter configuration may differ across points, including disabling speculation (:813-816)
  [`reconfig_drafter_config_varies`]. Parallelism is defined "at that point" (TP x PP x EP, :1836)
  [`reconfig_parallelism_per_point`], and `nodes_used` varies per point (row 4).
- Automated check "Configuration consistency": same model, endpoint configuration, software stack,
  and seed set across all points; action "Flag inconsistencies", not reject (:2801)
  [`reconfig_consistency_check`]. Accuracy and performance runs must use the same endpoint
  configuration (:1341-1342). The draft does not reconcile "same endpoint configuration" with the
  per-point parallelism and drafter allowances; the paper should say the rules permit per-point
  drafter and parallelism settings and flag (not reject) other configuration differences.
- Reconfiguration time: the rules and README never mention reconfiguration, redeploy, or restart
  [`reconfig_word_hits_in_rules` = 0, `reconfig_word_hits_in_readme` = 0]. Each point may have its
  own warmup of up to 24 hours, excluded from metrics (:2388-2392), with engine loading and similar
  initialization disclosed (:2427) [`reconfig_warmup_per_point`, `reconfig_warmup_disclosure`].
  So no clause charges reconfiguration time to the result; an explicit rule on it is not stated in
  source.

## (c) Accuracy thresholds [`accuracy_thresholds`]

The rules give no values; they defer to the reference implementation (:1375)
[`threshold_location_in_rules`, `rules_threshold_values_present`]. The README table (:420, header row):

| Metric | Model A | Model B | Model C |
|---|---|---|---|
| Inline accuracy | >= 58.32% (ref 58.9%) | >= 55.86% (ref 56.43%) | >= 52.36% (ref 53.16%) |
| SWE-bench (mean of N = 4) | >= 93.5% (ref 94.83%) | >= 69% (ref 71.7%) | >= 96.4% (ref 97.5%) |

Model names are in `results.json` for audit only. Ranges: inline 52.36-58.32%
[`inline_threshold_range_pct`], SWE-bench 69-96.4% [`swe_threshold_range_pct`]. Threshold /
reference ratios are 0.962-0.990 (computed, in `accuracy_thresholds`); the README does not state
a fixed ratio rule for these models. SWE-bench runs use 200 instances (README:401)
[`swe_num_instances`].

## (d) Rationale for the per-session / random tag

Two distinct mechanisms; the rules never use the word "session".
- **Session header** (`X-Session-ID: <conversation_id>`, README:5-6) carries the conversation id,
  not a random value; stated purpose: "so a router can keep a conversation on the same backend"
  [`session_header_readme`]. Not in the rules document.
- **Random salt** (rules s2.9.5, s2.9.5.1): stated rationale is that "the only prefix two queries
  can share is the system prompt itself" (:869), seeded so the sequence is reproducible (:889), and
  generated at request time because storing it in the dataset "would lose uniqueness across
  replays" (:897) [`salt_rationale_rules`]. Rules floor: 64 bits per query (:887). Multi-turn README:
  a four-hex-character salt per trajectory repeat and per conversation (16 bits
  [`agentic_salt_bits`]), which restricts KV reuse to: full within a trajectory, system prompt
  within one dataset iteration, none across iterations (README:139-145) [`agentic_salt_readme`].
  The rules note (:926) says agentic benchmarks use benchmark-specific salting; whether the 64-bit
  floor applies to it is not stated in source.

## Paper guidance

Allowed wording (no vendor, chip, or submitter names; model names avoided, use ranges):

**Compact table (5 rows)**, caption "Rule changes from Endpoints v0.7 to v1.0, as stated in the
v1.0 rules [16]":

| Rule | v0.7 | v1.0 |
|---|---|---|
| First-token latency percentile | P95 | P90 (TPOT also at P90; v0.7 TPOT basis not stated) |
| Reporting basis | whole run | detected steady-state window (whole run as fallback) |
| Normalization | not stated (section "introduced for v1.0") | throughput per provisioned kW at Tier 3 (component ratings), optionally scaled per point by nodes engaged; section marked tentative |
| Submission timing | one round (closed 2026-06-26) | rolling dated cohorts from 2026-10-12 |
| Points and accuracy | not stated in source | >=7 points per multi-turn curve; SWE-bench in each of 4 regions (mean-gated) plus inline accuracy at every point |

If the 5th row is used, its v0.7 cell must read "not stated" or be dropped; do not fill it from
v0.7 published practice.

**Two-sentence alternative:** "Release v1.0 changed four rules from v0.7, as the v1.0 rules state:
first-token latency is reported at P90 rather than P95, metrics come from a detected steady-state window
rather than the whole run, throughput is normalized by a Tier 3 provisioned-power rating, optionally scaled to
the nodes each point engages (a section the rules still mark tentative), and submission is rolling by dated cohort after the v1.0 opening on
2026-10-12~[16]. Multi-turn curves also add a SWE-bench run in each concurrency region and an
inline accuracy score at every point~[16,17]."

Required caveats if the steady-state row is printed: "although none of the 137 published v1.0
points carries a steady-state result, and 119 of 137 point configurations set the client's
steady-state detection to disabled" (counts, `v10_points_with_steady_state_block`,
`v10_config_steady_state_setting`; the other 18 configurations carry no setting). Do not say the
v0.7 rules contained or lacked any provision other than rows 1, 2, 5 (the only rule changes the v1.0
text describes; row 8 describes a v0.7 warmup note that matches v1.0); do not cite [16] for v0.7 rules (sec4 currently says v0.7 "published 10 curves
under draft rules [16]"; [16] is the v1.0 draft).

Thresholds (if printed): "per-model inline-accuracy thresholds of 52.4 to 58.3% and SWE-bench
thresholds of 69 to 96.4%, set in the benchmark README rather than the rules~[17]".

Reconfiguration: "The rules allow the speculative-decoding settings and parallelism to differ
between points and flag, rather than reject, other configuration differences; each point may warm
up for up to 24 hours outside the timed window, and no rule charges reconfiguration time~[16]."

Session header: "The client tags each request with its conversation id so a router can keep a
conversation on one backend; a separate seeded salt, which the rules require for submissions,
limits KV-cache reuse across conversations to the shared system prompt within one pass over the
dataset and removes it across passes~[16,17]." Do not call the session header random. The README
calls the multi-turn salt "deterministic" (README:139, seeded) while the rules call it "random"
(:926); "seeded" fits both. The across-pass restriction is README text (README:143-145), hence [17].

**Corrected citation for [16]:**

```bibtex
@misc{mlcommons2026endpointsrules,
  author       = {{MLCommons}},
  title        = {{MLPerf} Endpoints Rules},
  note         = {Version 1.0 draft, tentative until the v1.0 opening on 2026-10-12, rolling
                  submission thereafter; file \texttt{endpoints\_rules.md}},
  howpublished = {\url{https://github.com/mlcommons/endpoints_policies}},
  year         = {2026}
}
```

Drop the "2026-05-05" date from the note: it is the stale header date of a copy whose body
cites 2026-06-26 and 2026-10-12. Add a commit SHA only after fetching `endpoints_policies` at the
v1.0 opening; no governing commit is stated in `data/raw`.

## Part D: review, accuracy, client path, and power rationale

Metadata key `submission_rules_companion_present` is False.

Paper guidance. These are statements of the rules, not process history or working-group facts.
(1) The Endpoints review and objection process is defined in the companion `endpoints_submission_rules.md`,
which is not in data/raw; the paper may say results are peer reviewed by a review committee under the
MLPerf submission rules Endpoints inherits (:7), and that in Inference submitters take part in review by
nominating systems for audit (Inference :111). Do not describe the Endpoints objection procedure beyond the
cited lines. (2) Only multi-turn (agentic) points must meet the accuracy threshold on their timed
performance run (:2799); single-turn curves validate accuracy in separate runs (:2779, :2798).
(3) Client over Network is defined with an MLCommons-run client over the public Internet (:147 to :155);
v1.0 published no such point (artifact/analyses/endpoints endpoint_url_kinds_points; artifact/analyses/session_workload).
(4) The rules adopt provisioned power as a normalization, name total cost of ownership and the limited
uptake of the prior measured-power approach as reasons, and plan measured power as a later option
(:1479 to :1534). Rated power is never an energy measurement.
