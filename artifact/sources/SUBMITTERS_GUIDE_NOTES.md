# MLPerf Endpoints v1.0 First-Time Submitter's Guide: what the paper takes from it

Source: "MLPerf Endpoints v1.0 - First-Time Submitters Guide.pdf", MLCommons shared drive,
Drive file id 1YSvhG4w4wcO_oyWhPwb7r4FKOlvNHb6Z (linked as "Submitters Guide" from
https://mlcommons.org/benchmarks/endpoints/), created 2026-10-12, modified 2026-11-12, read 2026-11-24. The public direct-download URL returns an HTML interstitial, so no PDF
copy is archived; quotes below are verbatim from its text extraction.
Cite as an MLCommons document (bib key `mlcommons2026endpointsguide`). Contact names and
email addresses in the guide are not to be reproduced.

## Scope of v1.0 and how results are computed

1. **v1.0 opens one cell by design.** "Note: Serviced and RDI will not be supported in v1.0" and
   "Note: Client over Network will not be supported in v1.0." Checklist: "Decide your division
   (Standardized), availability (Available and Preview) and scenario (Client on Prem)."
   The paper must not say v1.0 "did not exercise" a network path the rules permit; Client over
   Network is not offered in v1.0. The first results fill the only cell v1.0 opens.
2. **Steady state is the official basis, with a fallback.** "Your official result is computed over
   the detected steady-state window of your run ... If your run doesn't produce a qualifying
   steady-state window, the benchmark may fall back to whole-run (total) metrics." Our data: 0 of 137
   v1.0 points carry a steady-state block and 119 disable detection, so the published v1.0 numbers
   are whole-run totals. State it that way.
3. **Accuracy is two mechanisms.** Accuracy validation runs at the mandatory concurrency points
   (four for agentic, five for non-agentic) plus inline accuracy on every agentic point (rules lines
   1333 to 1378, 1973 to 1978, 2483, 2537). The paper's "every multi-turn point must clear a
   threshold" stays; add the validation runs.

## Design facts to use

| Quote (verbatim) | Use |
|---|---|
| Table "Endpoints vs. Inference, in Brief": Schedule "Fixed rounds, advance registration" vs "Rolling — submit any day, no fixed deadline"; Results "Single operating-point score" vs "Full Pareto curve (minimum 7–8 points)"; Divisions "Closed / Open" vs "Standardized / Serviced / RDI"; KV cache reuse "Prohibited" vs "Permitted (with per-query salt)"; TTFT "Used as a QoS requirement" vs reported "P90" | Sec. IV: a compact Inference vs Endpoints table or paragraph (never write the word "salt" in the paper; say per-query seeded tags) |
| "Results publish on a bi-weekly cadence: 1st and 3rd Wednesday of each month" | Rolling cohorts / publication cadence |
| "There is no eight-week advance registration requirement for Endpoints" | Rolling submission |
| Minimum points: non-agentic 8 = "1 (Ultra Low Concurrency) + 3 (one per region) + 3 (submitter's choice) + 1 (Offline)"; agentic 7; "Maximum point cap: 32"; Ultra Low Concurrency "fixed at concurrency 1–32"; Low, Medium, High boundaries "scale with your C_min/C_max" | IV load sweeps: the four concurrency regions |
| "Metrics captured per point: system_tps ..., tps_per_user (derived from P90 TPOT), ttft_p90_ms ..., and for agentic benchmarks, e2e_avg_interactivity." | Metrics paragraph; Model view caption |
| "What gets published: ... the Pareto curve as a step function, and key metrics (system_tps, tps_per_user, ttft_p90_ms) at each submitted point." | Model view uses the published step function |
| Power: "System Power = Major_components + Other_components + Scale_out_switch_power"; "overhead_fraction = 0.30 liquid-cooled systems = 0.50 air-cooled systems"; missing values trigger an "MLC Estimated Power" tag; "system_tps_per_kw = system_tps / provisioned_power_kw — a single, fixed-per-system denominator applied uniformly across your whole Pareto curve"; the fallback "is deliberately conservative and will not favor you" | IV power: matches the paper's rated-power reading; explains the "MLC Estimated Power" label |
| Review timeline: Automated Compliance "Week 0 (≤1 week ...)"; Peer Review "Weeks 1–3 ... objections filed via GitHub issues. No new objections accepted after end of Week 3"; Objection Resolution "Weeks 4–6"; Dispute Resolution "From end of Week 6, ~5 weeks" | IV / Discussion: the peer-review process, concretely (closes the gap left by the absent endpoints_submission_rules.md) |
| Non-response penalties: 3 business days, delayed one cohort; 6, two cohorts; 10, "Submission withdrawn" | Same |
| Objection types: Compliance Failure, Methodology, Reproducibility ("must exceed the allowed variability margin (10% general, 5% same-system) to be actionable; does not apply to latency metrics alone"), Validity of Results, Division Rules, Availability, Suspect/Incomprehensible, Cosmetic | Discussion: what review can catch; the 10% / 5% margins frame our 1.17 to 1.31x same-hardware spread |
| Publication modes: "Confidential review", "Confidential, embargoed", "Provisional publication ... tagged 'peer review pending'"; choice "irrevocable" | Explains Official vs Provisional on the results site |
| "results themselves cannot be changed once submitted. If a point turns out wrong, you withdraw that point" | Integrity of published curves |
| "The official count always comes from the client-side reference tokenizer applied once to your reconstructed assistant response through the model's official chat template ... so every submitter is scored identically" | Comparability: one token count for all |
| Standardized disallowed list (weight replacement, retraining, unapproved drafters, verbatim response caching, benchmark detection, client-side dispatch manipulation, hard-coded query counts); "this is a disallowed-only ('blacklist') list — anything not on it ... is permitted" | IV comparability principle; why per-point reconfiguration is allowed |
| Drafters "must have been approved at least two cohorts before your submission's target cohort" | Cohorts also gate optimizations |
| Supported models published "at least 6 weeks before the round opens"; each model's spec holds "canonical weights, dataset, chat template, server parameters, accuracy target" | Model renewal |
| Serviced: "The endpoint you benchmark must be the same endpoint your paying customers hit ... your terms of service must actually permit third-party benchmarking." | Serviced division description |
| RDI cooling-off: "two cohorts, or 221 days after first RDI publication, whichever is longer"; Preview: Available "within 180 days" | Publication status |
| CoN: endpoint reachable "at least 90 days post-publication for reproducibility checks" | Client scenarios |
| Warmup: "Warmup requests must not draw from your performance dataset, and warmup logs must be retained for reviewer inspection." | Load points record |

## Cautions

- The guide is a submitter aid; the rules file is the source of truth. Where both state a rule,
  cite the rules file line and use the guide for plain-language framing.
- The guide says v1.0 rules were "draft/tentative until the submission round opens on October 12,
  2026"; some sections remain marked TENTATIVE.
