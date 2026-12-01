# MLPerf Endpoints: sourced facts from the public MLCommons repositories

Research notes for the ISCA 2027 Industry Track paper (Sec. IV and Discussion). Every fact below
was read from a public source in this check; every quote is copied from the file at the cited
lines. Nothing here was computed; numbers are the sources' own, with the conditions the source
gives. Manifest: `ENDPOINTS_REPOS_MANIFEST.json` (same folder).

## Sources and how they were obtained

Accessed 2026-11-24 (clones at 20:24 UTC). All repositories returned HTTP 200 to an
unauthenticated `api.github.com/repos/mlcommons/<repo>` request, so all are public. Clones are
`git clone --depth 1` into a temporary directory.

| Short name | Repository | Commit (HEAD of `main`) | Commit date |
|---|---|---|---|
| `EP` | github.com/mlcommons/endpoints (reference client) | `2282c2807b6f8bff53305eae2c47cf5c1817312d` | 2026-11-20 |
| `POL` | github.com/mlcommons/endpoints_policies (rules) | `44ae37718c90284000bd596e74b5d6f6a373f2ca` | 2026-11-20 |
| `CLI` | github.com/mlcommons/endpoints-submission-cli | `5679dae8a6c91879f6fee178317b894f07ac9198` | 2026-11-18 |
| `RES` | github.com/mlcommons/endpoints_results | `139adf3483d827b5c396524bcfc91d0b2fc5d971` | 2026-09-08 |
| `DOCS` | github.com/mlcommons/endpoints-submission-docs (source of docs.mlcommons.org/endpoints-submission-docs/) | `0f20b34a5c3074806b8abdf3c53047d496074011` | 2026-10-30 |
| `PAGE` | https://mlcommons.org/benchmarks/endpoints/ (already archived: `mlcommons_endpoints_page_2026-11-24.txt`) | n/a | accessed 2026-11-24 |

Citation form below: `POL:endpoints_rules.md:L87-90` means repo `POL` at the commit above, that
file, those lines.

Notes on the sources themselves:

- `RES` has no README (GitHub `/readme` returns 404); it holds only `LICENSE.md`,
  `CONTRIBUTING.md`, and workflow files at this commit. Nothing to cite from it.
- `DOCS` is a submitter guide over the other repos and says the policy repo wins on conflict
  (`DOCS:docs/index.md:L85-86`). Its pages say "Last verified against" older policy commits
  (`4ba8224`, 2026-10-30; `6b0b1ef`, 2026-09-24), so it can lag `POL@44ae377`.
- `POL` `README.md:L3-8` calls `main` "a locked branch that tracks the current rules as applicable
  for v1.0", while both rule files still carry the header "Version 1.0 Draft — 2026-05-05"
  (`POL:endpoints_rules.md:L3`, `POL:endpoints_submission_rules.md:L3`).
- `endpoints_submission_rules.md` now exists in `POL` (1,779 lines). `SUBMITTERS_GUIDE_NOTES.md`
  in this folder records it as missing; the paper can cite it directly for cohorts, review, and
  seed rotation instead of the Drive-hosted guide.
- `PAGE` still says the rules need sign-up ("you will need to sign up here first to see the
  rules"), but the policy repo is public at this commit.

Labels used: **(a)** fact stated by the source; **(b)** rationale the source states explicitly;
**(c)** open question, no source gives a reason (for the Endpoints team).

---

## Topic 1. Why Endpoints moves from single operating points to Pareto (load-curve) benchmarking

### (a) Stated facts

1.1 A result characterizes the whole envelope as a Pareto curve over concurrency, unlike
Inference's single operating point.
> "Unlike traditional MLPerf Inference benchmarks — which measure latency or throughput at a single
> operating point — MLPerf Endpoints characterizes the full performance *envelope* of a serving
> system as a Pareto curve across a range of concurrency levels."

`POL:endpoints_rules.md:L87-90`

1.2 Single-turn primary chart is `system_tps` (y) against `tps_per_user` (x); agentic primary
chart is `system_tps` against `e2e_avg_interactivity`.
> "Represents the fundamental tradeoff between aggregate system capacity and per-user experience."

`POL:endpoints_rules.md:L1336-1337`

1.3 The official curve is a step function, with no interpolation, fitting, or smoothing.
> "No interpolation, curve fitting, or smoothing is applied to the official curve."

`POL:endpoints_rules.md:L1961-1964`

1.4 Point count: 8 minimum (1+3+3+1) for non-agentic, 7 for agentic, at most 32 including the
Offline point.
`POL:endpoints_rules.md:L1977-1986, L2223-2229`

1.5 Every point shares model, endpoint, and software stack, but the system configuration may
change per point.
> "Each point may be using a different configuration of the system, e.g., shifting resources from
> pre-fill to decode."

`PAGE` (archived txt, "How a result is built"); also `POL:endpoints_rules.md:L2833` (configuration
consistency check: "Same model, endpoint configuration, software stack, and seed set across all
measurement points"), and drafter configuration may vary per point including disabling
speculation (`POL:endpoints_rules.md:L824-828`).

1.6 Audience is buyers and providers.
> "Made for Buyers – Endpoints provides real world insights into actual production performance and
> costs for buyers as it tests AI performance exactly how it is actually consumed: via live API
> endpoints."

`PAGE` (archived txt)

1.7 Normalization by provisioned power is the comparability device across scale.
> "without it a larger system trivially out-performs a smaller one, and a buyer cannot tell which
> delivers more for a given deployment budget."

`POL:endpoints_rules.md:L1480-1483`

1.8 The Offline point (non-agentic only) gives the throughput ceiling and is labeled separately
from the fixed-concurrency steps.
`POL:endpoints_rules.md:L1970-1971, L2237-2241`

### (b) Rationale stated by the sources

1.9 Design goals of the curve format: fair, inclusive, relevant, extensible.
> "**Relevant** — covering operating points valued by real users: single-user interactive latency
> through high-throughput batch serving."

> "**Inclusive** — minimum 7 measurement points with flexible placement to accommodate systems of all
> scales."

`POL:endpoints_rules.md:L92-99`

1.10 Serving systems have no single operating point; the operator chooses where to sit.
> "Real serving systems don't have one operating point — they have a tradeoff between total
> throughput and per-user speed, and you choose where to sit on it."

`DOCS:docs/understand/what-is-mlperf-endpoints.md:L9-12`

1.11 Why a step function, not a smooth line.
> "A smooth line would suggest operating points you never measured, and the gaps between points are
> where problems like memory pressure and latency spikes tend to show up."

`DOCS:docs/understand/what-is-mlperf-endpoints.md:L34-37`

1.12 Why a mandatory low-concurrency region.
> "Low-concurrency operation is critical for interactive applications (chatbots, coding assistants,
> real-time translation)."

`POL:endpoints_rules.md:L2039-2042`

1.13 Why log-spaced regions.
> "the difference between concurrency 1 and 10 is far more significant than between 1000 and 1010."

`POL:endpoints_rules.md:L2100-2103`

1.14 Why no spacing requirement.
> "This freedom enables submitters to cluster points around inflection points, highlight sweet-spot
> operating points, or demonstrate consistent performance across a region."

`POL:endpoints_rules.md:L1998-2001`

1.15 Why the 32-point cap.
> "The 32-point cap balances comprehensive characterization against review burden and result
> presentation clarity."

`POL:endpoints_rules.md:L2226-2227`

1.16 Why `C_max` is not policed.
> "Submitters are incentivized to choose well: $C_{max}$ defines the extent of their published pareto
> curve, while $C_{min}$ determines how its concurrency regions are divided."

`POL:endpoints_rules.md:L2067-2069`

1.17 Why provisioned power is the buyer/operator denominator (eight listed reasons, including
TCO proxy, power-delivery capital cost, operators "capacity limited by provisioned power rather
than by floor space", and CSP/neocloud feedback that provisioned power is "more useful than power
consumption").
`POL:endpoints_rules.md:L1499-1517`

### (c) Open questions for the Endpoints team

1.18 Which concrete operator or buyer decisions is the curve meant to inform (capacity sizing at a
required per-user rate, choosing a concurrency operating point, comparing systems at a latency
target)? The sources say "you choose where to sit on it" (1.10) and name buyers (1.6) but list no
decisions.

1.19 Was a single-point metric at a latency bound (Inference's Server scenario) considered and
rejected for Endpoints, and why? No source states the alternative.

1.20 Why the agentic chart uses whole-turn rate (`e2e_avg_interactivity`) rather than
`tps_per_user` on the x-axis. §4.2 is marked tentative (`POL:endpoints_rules.md:L1328-1329`) and
gives no reason.

---

## Topic 2. Agentic benchmark design and methodology

### (a) Stated facts

**Recording and replay**

2.1 Each conversation is a fixed turn sequence pre-built from the dataset; the model's replies gate
the timing of the next turn but do not change its prompt.
> "turn prompts are pre-built from the dataset history, not synthesized from the model's replies),
> and turn _N+1_ is issued only after turn _N_'s response arrives — the response gates the _timing_
> of the next turn, it does not alter its prompt."

`EP:docs/load_generator/DESIGN.md:L526-530`

2.2 Dataset is flat JSONL, one row per message, with optional `system`, `tools`, `tool_calls`,
`tool_results`, `reasoning_content`, `delay_seconds`; official dataset has a published SHA-256 and
must be used unchanged.
> "The dataset SHA-256 is `1beb24c882122df96571cf11b390acbea388944038bc55c78b891475459014ae`.
> Submitters must use this dataset unchanged for official submissions."

`EP:examples/10_Agentic_Inference/README.md:L10-28`

2.3 Dataset size: 613 trajectories; issued count must be a positive multiple.
> "The official dataset contains 613 trajectories, so valid values are `613`, `1226`, `1839`, and
> so on."

`EP:examples/10_Agentic_Inference/README.md:L379-381`

2.4 Construction: the converter takes "agentic snapshot datasets" and keeps only each
conversation's final snapshot, expanding its messages to rows; conversation ids look like
`sim_000001`.
`EP:scripts/convert_agentic_snapshot.py:L17-24`. The inline scorer separates "workflow" and
"coding" conversations (`EP:src/inference_endpoint/evaluation/scoring.py:L739-755`). No source
describes where the sessions came from or how they were recorded.

**Tool-call delays**

2.5 Tool delays come from the dataset's per-turn `delay_seconds` and are injected by the client
between turns; official runs must enable them.
> "Pause for a predefined duration between turns. Duration is defined in dataset."

`EP:src/inference_endpoint/config/schema.py:L397-403`; required on: `EP:examples/10_Agentic_Inference/README.md:L383-386`;
implementation `EP:src/inference_endpoint/load_generator/agentic_inference_strategy.py:L351-364`.

**Load: closed loop, fixed concurrency**

2.6 All non-Offline points use the fixed-concurrency pattern; Poisson is invalid.
> "Other load patterns (`Poisson` and similar) are not valid for fixed-concurrency pareto submission
> points."

`POL:endpoints_rules.md:L2364-2367`

2.7 Agentic concurrency counts active conversations, one in-flight turn each; a finished
conversation is replaced to hold concurrency.
> "Concurrency is measured in **active conversations** (`_target_concurrency`), not in-flight
> requests."

`EP:docs/load_generator/DESIGN.md:L530-545`; also `EP:examples/10_Agentic_Inference/README.md:L4-6`
("sends one in-flight turn per active conversation").

2.8 Conversation start order is a seeded permutation (`WithoutReplacementSampleOrder`, seeded from
`dataloader_random_seed`); turn order within a conversation is fixed.
`EP:docs/load_generator/DESIGN.md:L533-538`

**Session routing and KV reuse**

2.9 Every agentic request carries `X-Session-ID: <conversation_id>` so a router can keep the
conversation on one backend; the header list is configurable.
`EP:examples/10_Agentic_Inference/README.md:L5-6`; `EP:src/inference_endpoint/config/schema.py:L404-410`
(default `("X-Session-ID",)`).

2.10 Cross-query KV reuse is permitted in Endpoints (a deliberate divergence from Inference); the
per-query tag mechanism bounds what can be shared.
> "This section **intentionally diverges from MLPerf Inference §KV-Cache**, which prohibits
> cross-query KV reuse."

`POL:endpoints_rules.md:L854-860, L875-881`

2.11 Agentic tag mechanism and resulting reuse policy (the rules call it "salt"; the paper must
not use that word). Two short markers are placed around the system prompt: one before it, keyed
to the trajectory repeat (pass), one after it, keyed to the conversation.
> "Each salt is four hex characters. This restricts kv-cache reuse to: 1. Fully allowed within a
> trajectory. 2. System prompt allowed within same iteration of the dataset. 3. Disallowed across
> multiple iterations of dataset."

`EP:examples/10_Agentic_Inference/README.md:L136-145`

2.12 The agentic markers are hashes of the repeat index and conversation id, two bytes each, not
draws from a seeded RNG.
> `str(repeat_id).encode("utf-8"), digest_size=2`

(argument of the `hashlib.blake2b` call that forms the repeat marker; the conversation marker is
the same call on `conversation_id`)

`EP:src/inference_endpoint/load_generator/agentic_inference_strategy.py:L469-477`; the config field
describes them as "deterministic salt markers" (`EP:src/inference_endpoint/config/schema.py:L390-396`).
The general rule's per-query tag must carry "at least 64 bits of entropy" and be "generated from a
seeded pseudo-random sequence" (`POL:endpoints_rules.md:L895-901`); agentic benchmarks are
carved out as "benchmark-specific random salting" (`POL:endpoints_rules.md:L936-938`). See
conflict K1.

**Accuracy on the timed run**

2.13 Inline accuracy scores the performance run itself from `events.jsonl`, matching completed
turns to the dataset's expected assistant turns, with no separate phase.
`EP:examples/10_Agentic_Inference/README.md:L147-156`. Mechanism: workflow turns score on an intent
code in the model text, coding turns on normalized bash executables; issued turns with no output
score 0 (`EP:src/inference_endpoint/evaluation/scoring.py:L739-755`).

2.14 Every agentic point must report an inline score that individually passes; SWE-bench runs are
separate, exactly one per mandatory region (N = 4), gated on their mean; inline scores are excluded
from that mean.
`POL:endpoints_rules.md:L1387-1392, L1359-1362`. Thresholds (inline, OSL band, SWE-bench) per
model: `EP:examples/10_Agentic_Inference/README.md:L420-424`; SWE-bench `num_instances` 200 (L401).

2.15 Sampling parameters and thinking flags are fixed per model and may not be changed or added.
`EP:examples/10_Agentic_Inference/README.md:L334-366`

**Timed window, warmup, steady state, durations**

2.16 Performance tracking stops when the first user finishes its last assigned trajectory; turns
issued before that count even if they finish later; official runs keep issuing to finish started
trajectories for accuracy.
`EP:examples/10_Agentic_Inference/README.md:L166-176, L388-393`; code: tracking stops when a
conversation finishes and no conversation instance remains to start
(`EP:src/inference_endpoint/load_generator/agentic_inference_strategy.py:L520-536`).

2.17 Warmup is optional, at most 24 h, must not use performance-dataset samples, must be documented
(duration, requests, data source, concurrency, init steps), and its logs retained.
`POL:endpoints_rules.md:L2403-2449`

2.18 Steady-state window is the official basis from v1.0 where it holds (window of at least 4
super-passes, gating metrics on a plateau, window span at least the §6.2 minimum); otherwise
fall back to whole-run `total`.
`POL:endpoints_rules.md:L1403-1412, L1431-1447`

2.19 Scope of steady-state detection excludes agentic runs in both rules and tool.
> "Only `ConcurrencyScheduler` points ([§6.1](#61-load-pattern)) are in scope;
> `MaxThroughput`/`Poisson` and single-pass agentic workloads are handled only by the ad-hoc
> diagnostic tool."

`POL:endpoints_rules.md:L1462-1464`;
> "**Scope: single-turn, non-agentic only.** ... It is **not ready for multi-turn agentic**
> workloads"

`EP:docs/steady-state-detection.md:L11-16`; live detector table marks `agentic` "not supported"
(`EP:docs/steady_state_diagnostics.md:L32-40`).

2.20 Minimum run durations (marked "Example values — subject to ratification"): agentic 600 s at
concurrency 1–32 and 2,400 s above 32; non-agentic 600 s and 1,200 s.
`POL:endpoints_rules.md:L2373-2397`; all of §6 is "WORK IN PROGRESS" (L2356-2360).

2.21 Minimum completed queries: one pass over the dataset (approved subset allowed at 1–32); total
issued must be a positive multiple of dataset size.
`POL:endpoints_rules.md:L2459-2469`

2.22 Concurrency regions: Ultra Low is 1 to `C_min` with `C_min` at most 32 (default: lowest
submitted point; may be declared by `c_min_override`); Low/Medium/High split
`(C_min, C_max]` into three equal log2 intervals.
`POL:endpoints_rules.md:L2019-2035, L2077-2094`

**Percentiles**

2.23 TTFT is reported at P90; v0.7 used P95.
> "The historical v0.7 rules used **P95** for the publication plot and as the primary TTFT metric.
> These v1.0 rules use **P90**; only `ttft_p90_ms` is required to be reported per measurement
> point."

`POL:endpoints_rules.md:L1320-1324`

2.24 `tps_per_user = 1000 / tpot_p90_ms`; TTFT stops at the first non-empty fragment
(`len(s) > 0`) in any category; padding the first fragment to stop the clock is not allowed.
`POL:endpoints_rules.md:L1305-1313`

2.25 `e2e_avg_interactivity` is defined over server-side turn time excluding tool-call time.
> "`e2e_turn_time_seconds` is the server-side time from receipt of the request through completion
> of the response for each turn and excludes tool-call execution time."

`POL:endpoints_rules.md:L1306`. The client computes it from client-side sample latency (see K3).

### (b) Rationale stated by the sources

2.26 Why permit cross-query KV reuse.
> "Endpoints targets agentic-style workloads where a shared system prompt across queries is the
> norm; prohibiting cross-query reuse would force submitters to artificially cripple
> production-style serving stacks."

`POL:endpoints_rules.md:L855-860`

2.27 Why tags are generated at request time, not stored in the dataset.
> "so that repeated runs of the same dataset always produce a per-query-unique salt sequence
> regardless of how many times the dataset is replayed."

`POL:endpoints_rules.md:L906-910`

2.28 Why the tag sits between the system prompt and user context.
> "so the system prompt remains a shared prefix across queries (and is therefore cacheable as the
> legitimate optimization this section permits) while the user-context portion becomes
> per-query-unique."

`POL:endpoints_rules.md:L902-905`

2.29 Why conversation order must be a permutation per pass (code comment).
> "a conversation recurring within a block collides on `(source_id, repeat_id)`, which duplicates
> the anti-cache salt (server prefix-cache hits corrupt throughput)"

`EP:src/inference_endpoint/load_generator/agentic_inference_strategy.py:L270-275`

2.30 Why stop timing at the first finished user (tail management).
> "In large runs this tail can last up to an hour after steady-state work has already ended, so the
> benchmark separates the performance window from the remaining accuracy/logging drain."

`EP:examples/10_Agentic_Inference/README.md:L160-164`

2.31 Why a fixed accuracy-run count N and mean-of-N for multi-turn.
> "If the number of accuracy validation runs were at the submitter's discretion, that mean could be
> shifted by adding runs at favourable operating points"

`POL:endpoints_rules.md:L1370-1375`; and "Accuracy concurrency may differ because multi-turn
accuracy runs are time- and resource-intensive" (L1384-1385).

2.32 Why the OSL accuracy check uses the full-run mean, not the timed window.
> "the windowed `output_sequence_lengths.avg` ... is concurrency-dependent and must **not** be used
> for the OSL accuracy requirement."

`EP:examples/10_Agentic_Inference/README.md:L178-183`

2.33 Why a steady-state window: ramp inflates the TTFT tail, drain deflates throughput.
`POL:endpoints_rules.md:L1403-1408`; measured effect described qualitatively: "the reported p99
TTFT was dominated by the ramp spike and fell substantially once the ramp was excluded, while
per-token latency (TPOT) was essentially unchanged" (`EP:docs/steady-state-detection.md:L51-57`).

2.34 Alternatives considered for steady state: live in-aggregator crop (rejected: hot-path cost,
lagging snapshot, couples heuristic to measured numbers); fixed time crop (rejected: ramp length
depends on load); ramp-only crop (rejected: drain re-deflates throughput); single CoV detector
(rejected: converges on drifting series).
`EP:docs/steady-state-detection.md:L90-107`. Staggered issuance recorded as complementary, out of
scope (L586-601).

2.35 Duration table rationale (as written).
> "Reduced duration accounts for slower query completion at low concurrency." / "Standard duration
> for statistical confidence at scale."

`POL:endpoints_rules.md:L2396-2397`

2.36 Why warmup is disclosed rather than fixed.
> "Because warmup state materially affects the measurement (KV cache population, JIT compilation,
> scheduler calibration), the full warmup procedure must be documented in sufficient detail for an
> independent team to reproduce it."

`POL:endpoints_rules.md:L2431-2434`

2.37 Why Offline is excluded for agentic workloads: "all queries at once" and the reported
concurrency are undefined for multi-turn trajectories with dependent turns.
`POL:endpoints_rules.md:L2243-2248, L2993-2997`

### (c) Open questions for the Endpoints team

2.38 Why fixed-concurrency closed-loop load rather than open (Poisson) session arrivals? The rules
state the requirement (2.6) but no reason. The paper's argument about closed loops matching
per-user waiting and throttling under overload is the paper's own, not the sources'.

2.39 Why P90 instead of P95 (or P99) for TTFT and TPOT in v1.0? Only the version change is
recorded (2.23).

2.40 Why the agentic tag is a deterministic 16-bit hash per pass and per conversation rather than
the seeded, 64-bit per-query tag of §2.9.5.1, and is it intended that the tag sequence is
identical for every submitter and every run?

2.41 Where the 613 sessions came from (recorded production traces, simulated agents, a specific
harness and model?), how the `delay_seconds` values were obtained, and why 613. The paper's "mean
of 33 model turns per session" has no source in these repos; it needs a receipt from the dataset.

2.42 Why replay recorded history (prompts fixed regardless of what the model generated) rather than
closing the loop on the model's own replies and real tool execution? What is lost and gained?

2.43 What is the official reporting basis for agentic points, given that §4.4 makes steady state
official but its scope and the detector both exclude agentic runs (2.19)? Is the timed window of
2.16 the intended agentic basis?

2.44 Why 600 / 2,400 s, why 4 super-passes, and are these ratified? All of §6 is marked pending
(`POL:endpoints_rules.md:L2906-2916`).

2.45 How was the inline-accuracy metric (intent-code and executable-name match) chosen, and why are
per-point inline thresholds a few tenths of a point below the reference means
(`EP:examples/10_Agentic_Inference/README.md:L420-424`)?

---

## Topic 3. Rules and cadence that keep benchmarking fair

### (a) Stated facts

**Rolling cohorts and publication cadence**

3.1 Rolling submission, any day, no fixed deadline; replaces the batch schedule.
`POL:endpoints_submission_rules.md:L309-316`

3.2 Publication on the 1st and 3rd Wednesday of each month at 08:00 PT; cohort ids `YYYY-MM-C0` and
`YYYY-MM-C1`.
`POL:endpoints_submission_rules.md:L320-328`

3.3 Milestones: v0.7 deadline 2026-06-26; v1.0 opens 2026-10-12 with rolling submission.
`POL:endpoints_submission_rules.md:L296-300`

3.4 Supported model list published at least 6 weeks before a round opens.
`POL:endpoints_rules.md:L1258-1261`

3.5 Three publication modes, irrevocable: confidential review (default), confidential with
embargoed publication (up to 60 days after review), provisional publication tagged "peer review
pending" (review starts at provisional publication).
`POL:endpoints_submission_rules.md:L619-684, L335-342`

**Review process and objection types**

3.6 Automated compliance in Week 0 (fail means rejected, resubmit as new); peer review 21 days;
objection resolution through day 42; automatic escalation to dispute resolution after that.
`POL:endpoints_submission_rules.md:L591-617, L686-698, L755-794`

3.7 Response deadlines and non-response penalties: submitter 3 business days; objector 2; penalties
+1 cohort at 3 business days, +2 at 6, withdrawal at 10; penalties are not additive across
objections.
`POL:endpoints_submission_rules.md:L700-738`

3.8 Objection types: Compliance Failure, Methodology, Reproducibility, Validity of Results, Division
Rules, Availability, Suspect or Incomprehensible Results, Cosmetic.
`POL:endpoints_submission_rules.md:L967-982`

3.9 Reproducibility margins (proposals, "WG Decision Required"): up to 10% on rerun by an
independent party, within 5% on the same system; they do not apply to latency metrics.
`POL:endpoints_submission_rules.md:L895-923, L925-927`

3.10 Late objections after Week 6 only on availability, validity, model equivalence, or division
rules; reproducibility goes to audit nomination.
`POL:endpoints_submission_rules.md:L806-823`

3.11 Results may not be changed during review; a faulty point is withdrawn; after finalization
corrections to results are not permitted.
`POL:endpoints_submission_rules.md:L1415-1425`

3.12 Audits: 8 a year, 2 per quarter (1 random, 1 voted).
`POL:endpoints_submission_rules.md:L1584-1590`

3.13 Review is asynchronous on GitHub issues; meetings only on escalation or request.
`POL:endpoints_submission_rules.md:L984-993`

**Disallowed-only list**

3.14 Standardized uses a single disallowed list; anything not listed and consistent with model
equivalence is permitted. Listed items include verbatim response caching, coalescing identical
queries, benchmark detection, build-time input-based optimization, client-side dispatch
manipulation, stream modification outside the reference API, hard-coded query counts.
`POL:endpoints_rules.md:L197-257`

3.15 Deliberate divergences from Inference: tuning on the benchmark set narrowed (disallowed);
cross-query KV reuse widened; speculative decoding replaced by an approved-drafter list; dynamic
approximate sparsity widened under the accuracy gate.
`POL:endpoints_rules.md:L267-279`

**Reference tokenizer**

3.16 Official output-token count: the client reconstructs the full assistant message (visible text,
reasoning, tool calls), renders it once through the model's official chat template, tokenizes once
with the reference tokenizer, and subtracts empty-assistant framing; not the sum of streamed chunk
counts.
`POL:endpoints_rules.md:L468-478, L520-526`

3.17 Duplicating or padding content to raise token counts invalidates the point.
`POL:endpoints_rules.md:L504-508`

3.18 Client implementation: `token_count_source` defaults to `client` (tokenizer); a `server`
basis (endpoint `usage`) exists and the other basis is reported beside it.
`EP:src/inference_endpoint/config/schema.py:L1019-1036`; `EP:docs/metrics/report_design.md:L178-182`

**Unmodified reference client and seeded RNG check**

3.19 CoP must use the reference client without source modification, configured only through YAML;
the client logs its commit SHA; review "may additionally use a seeded RNG check (analogous to
LoadGen's RNG-output check in MLPerf Inference)"; the request-issue/sample-order RNG and the
per-query tag must be seeded from the bound seed set.
`POL:endpoints_rules.md:L129-140`

3.20 Seed sets: MLCommons publishes a set every two cohorts, adoptable for four; a submission binds
to one set at first submission and keeps it for its life; comparisons across sets assume a
negligible seed effect. This mirrors Inference's LoadGen seed rotation.
`POL:endpoints_submission_rules.md:L436-481`; published sets in `POL:seedset.yaml:L1-27` (fields
`scheduler_rng_seed`, `sample_index_rng_seed`, `model_seed`).

3.21 Client side: a pinned ruleset sets `scheduler_random_seed` and `dataloader_random_seed` from
the set and reseeds warmup; the third seed (`model_seed`) is not recorded by any client artifact.
`EP:src/inference_endpoint/config/schema.py:L1409-1445`; `EP:src/inference_endpoint/config/cohorts/2026-10-C1.md:L100-103`.

3.22 Checker side: `seed-set-consistency`, `seed-set-membership`, `seed-runtime-match` ("The RNG
seeds equal the bound set's values"), `seed-set-adoption`.
`CLI:README.md:L504-513`. The client records a short git SHA (`EP:src/inference_endpoint/utils/version.py:L41-87`);
no dirty-tree flag is recorded there.

**Per-query tags against verbatim caching (mechanism only; avoid the word in the paper)**

3.23 Single-turn mechanism in the rules: a per-query pseudorandom tag of at least 64 bits from a
seeded RNG, inserted between system prompt and user context, generated at request time; the SUT
must see it in its token stream (pre-tokenizing clients must re-tokenize or emit a marker token).
`POL:endpoints_rules.md:L895-927`

3.24 Accuracy runs use the un-tagged dataset so outputs match the reference; this split is what
allows blanket KV reuse without weakening the accuracy gate.
`POL:endpoints_rules.md:L929-934`

3.25 Client implementation for single-turn: `Dataset.with_salt` prepends 8 random bytes (hex) to
`prompt`; at this commit its only call site wraps the warmup dataset; the performance phase uses
the untagged dataloader.
`EP:src/inference_endpoint/dataset_manager/dataset.py:L527-529`;
`EP:src/inference_endpoint/commands/benchmark/execute.py:L701-741`. See conflict K2.

**Drafter approval lead time**

3.26 Approved-drafter list per benchmark; a newly approved drafter may be used only where the
review eligibility date is at least two cohort dates after approval; exact verification required
(token-identical under greedy, distribution-identical under sampling); one drafter per curve,
configuration may vary per point.
`POL:endpoints_rules.md:L721-741, L789-828`; checker rule `drafter-approval-lead-time`:
"Approved at least two cohorts before `target_cohort`" (`CLI:README.md:L520`). All six initial
approvals recorded against `2026-09-C1` (`CLI:README.md:L535-542`).

**Power Tier 3 and roadmap**

3.27 Tier 3 (in force for v1.0): sum of rated power of key components plus assumed margin; Tier 2
(target): PSU nameplate with validated capping; Tier 1 (future): anticipated measured power.
`POL:endpoints_rules.md:L1530-1537`. Overheads 30% liquid, 50% air (L2981). Normalized metric
`system_tps_per_kw` per point, denominator scaled by nodes engaged (L2982). Scope: mandatory for
Standardized CoP and CoN, optional RDI, deferred Serviced (L1485-1490).

**Division and availability rules**

3.28 Divisions: Standardized (whitebox, Closed analog), Serviced (greybox, commercial GA APIs, CoN
only, new), RDI (blackbox, Open analog); publication status (Available/Preview/RDI) is orthogonal.
`POL:endpoints_rules.md:L105-116, L394-404`

3.29 Available requires a four-point test (pricing, shipment to a third party, public evidence of
shipping "not merely announced", reasonably available); Preview commits to Available within 180
days; RDI cooling-off "until the cohort after next, or **221 days**", whichever is longer.
`POL:endpoints_submission_rules.md:L1041-1063`

3.30 Client scenarios: CoP (submitter runs client and server, network latency included, topology and
baseline latency documented) and CoN (MLCommons runs the client over the public Internet). CoN
logistics are not yet published.
`POL:endpoints_rules.md:L123-162`; `DOCS:docs/understand/divisions-and-scenarios.md:L91-94`.

### (b) Rationale stated by the sources

3.31 Why disallowed-only.
> "Submitters frequently ask "is X allowed?" for techniques that don't exist yet (new quantization
> formats, novel kernels, alternative attention impls). A closed whitelist forces a rule change
> every time."

`POL:endpoints_rules.md:L259-265`

3.32 Why tuning on the benchmark set is narrowed.
> "The accuracy gate only means something if the threshold was not fitted to it."

`POL:endpoints_rules.md:L281-291`

3.33 Why tokenize once with the reference tokenizer: fairness and representativeness.
> "*Fairness:* every submitter is scored against the same tokenizer applied the same way,
> independent of how their system batches, chunks, or streams during generation."

`POL:endpoints_rules.md:L479-483`

3.34 Why rolling review: publish quickly, align to embargo dates, scale to curves with tens of
points without proportional reviewer burden, avoid meetings, label early results.
`POL:endpoints_submission_rules.md:L106-118`

3.35 Why bind seed sets for the life of a submission.
> "seed rotation never forces an in-flight run to be re-executed, an embargo of up to 60 days ...
> never invalidates a submission"

`POL:endpoints_submission_rules.md:L467-476`

3.36 Why latency is excluded from fixed reproducibility margins (four reasons: percentile noise,
heavy tails, orders-of-magnitude range across the curve, Internet latency for CoN).
`POL:endpoints_submission_rules.md:L903-915`

3.37 Why some objection grounds extend past Week 6: artifacts are visible only to the committee and
submitters until finalization.
`POL:endpoints_submission_rules.md:L825-830`

3.38 Why Offline reordering stops at a dataset-pass boundary: sorting across passes would batch
repeated instances, "an artifact of replaying a finite dataset, not a property of the serving
system".
`POL:endpoints_rules.md:L2273-2280`

3.39 Why provisioned power and why Tier 3 first.
> "it works well for comprehensive testing — where the claimed or rated power of the
> performance-determining devices (CPU, GPU, ASIC) is the information most readily found. It
> accommodates systems that are partially filled or racks that are not fully used, and it puts
> every submitter on the same methodology."

`POL:endpoints_rules.md:L1549-1553`; measured-power uptake: "saw very limited uptake, because it
required additional power meters and extra test time" (L1512-1513).

3.40 Why checkpoint components need not be resident: forcing residency would reserve HBM for a
module the rules let submitters disable.
`POL:endpoints_rules.md:L2951-2955`

### (c) Open questions for the Endpoints team

3.41 Which components does the team consider most critical to fairness, in its own ranking (for
example the reference client and tokenizer, the per-query tags, seed binding, the disallowed list,
review)? No source ranks them.

3.42 Is a seeded RNG-output check implemented anywhere? The checker compares configured seeds to the
published set (3.22); no output-based check was found. How is an unmodified client verified beyond
the logged short SHA (no dirty flag)?

3.43 What is `model_seed` in the published seed sets for? The client cohort notes say "its purpose
is undocumented in the policies" (`EP:src/inference_endpoint/config/cohorts/2026-10-C1.md:L100-103`).

3.44 Why a two-cohort drafter lead time, and does it count from the review eligibility date (§2.9.4)
or the target cohort (§9.1)? See K9.

3.45 Why seed refresh every two cohorts with a four-cohort adoption window?

3.46 Why is CoN not offered in v1.0 (stated only in the Drive-hosted guide, not in these repos)?

---

## Topic 4. Client-side engineering for very high token rates

### (a) Stated facts

**Architecture**

4.1 Main process: a LoadGen/session thread and a uvloop event-loop thread; N worker processes, each
with its own uvloop loop and HTTP connection pool; round-robin dispatch over ZMQ IPC.
`EP:docs/ENDPOINT_CLIENT.md:L152-171`; `EP:README.md:L114-120` ("Multi-process workers with ZMQ IPC
(not threads)", "`uvloop` + `eager_task_factory`", "`msgspec` for zero-copy serialization",
"Custom HTTP connection pooling with `httptools` parser", "CPU affinity support").

4.2 Constraints that shape the design: pure Python 3.12+, GIL bypassed by processes (`spawn`),
async I/O with uvloop.
`EP:docs/ENDPOINT_CLIENT.md:L127-136`

4.3 IPC: ZMQ over `ipc://` Unix domain sockets; one PUSH socket per worker for fan-out, one shared
PULL for fan-in; `msgspec.msgpack` typed encoders; pre-allocated `recv_into` buffer; 4 ZMQ I/O
threads; direct `add_reader`/`add_writer` on the ZMQ fd rather than pyzmq async.
`EP:docs/ENDPOINT_CLIENT.md:L670-718, L830-841`

4.4 HTTP stack: custom `asyncio.Protocol` with `httptools` (llhttp), pre-built request templates,
per-worker connection pool (LIFO idle stack, FIFO waiters, `max_connections` cap from ephemeral
port budget, paced warmup of 50% / 25%, 4 s idle discard), `TCP_NODELAY` + `TCP_QUICKACK`, 128 KB
buffers, kernel keepalive off; HTTP/1.1 only.
`EP:docs/ENDPOINT_CLIENT.md:L875-888, L989-996, L1060-1100, L138-145`

4.5 Worker hot path: a recv, prepare, acquire, write, `create_task` loop that never blocks on a
response; buffer-drain pattern amortizes one await over N buffered chunks; GC thresholds relaxed
(gen0=70000); connection released before the final IPC send.
`EP:docs/ENDPOINT_CLIENT.md:L447-466, L569-575`; `EP:docs/PERF_ARCHITECTURE.md:L134-149`

4.6 CPU placement: NUMA-aware; default 5 physical cores reserved for the main process, one physical
core (both SMT siblings) per worker; Linux only.
`EP:docs/PERF_ARCHITECTURE.md:L292-306, L378-381`; `EP:docs/CLIENT_PERFORMANCE_TUNING.md:L39-52`

4.7 Tokenization placement: off the main process, in the metrics-aggregator subprocess (a batched
tokenizer: in-process threads live, process-sharded end-of-run drain); reporting reads the
aggregator's snapshot.
`EP:docs/async_utils/services/DESIGN.md:L447-464`; `EP:docs/metrics/DESIGN.md:L202-204`

**Timing**

4.8 All performance timestamps are client-side `time.monotonic_ns()` reads in the main process:
ISSUED immediately before the issue call; RECV_FIRST / RECV_NON_FIRST when the session handles the
response; COMPLETE on deserialization in the main process. No server clock is used.
`EP:docs/load_generator/DESIGN.md:L349-372, L955-974`

4.9 Stated TTFT bias from IPC.
> "**TTFT**: `RECV_FIRST - ISSUED` includes full round-trip ZMQ overhead (outbound to worker +
> return to main). This adds 20-100μs of systematic bias."

`EP:docs/load_generator/DESIGN.md:L967-969`; TPOT uses deltas within one process to avoid
cross-process skew (L371-372).

4.10 Buffer-drain batching adds TTFT latency in principle; the first chunk wakes the task
immediately and later chunks batch.
`EP:docs/PERF_ARCHITECTURE.md:L181-195`

4.11 `e2e_avg_interactivity` is computed from summed end-to-end client sample latency.
> "For failure-free runs, `e2e_avg_interactivity` is total output tokens (on the primary basis)
> divided by summed end-to-end sample latency in seconds."

`EP:docs/metrics/DESIGN.md:L163-168`

**Measured client capacity (with the source's conditions; all against a no-compute stub server)**

Condition common to 4.12–4.14: server is `MaxThroughputServer`, which "returns pre-built
responses with no compute, so all measured overhead is purely client-side"
(`EP:docs/ENDPOINT_CLIENT.md:L1353-1357`); harness `benchmark_httpclient.py`; machines x86 = 2x
Intel Xeon Platinum 8570 (112 cores / 224 threads), ARM = 2x NVIDIA Grace (144 cores)
(`EP:docs/ENDPOINT_CLIENT.md:L122-125`).

4.12 Offline (non-streaming) roofline: ~300k QPS at 14 workers on both machines; "1 query =
1000 characters/tokens, `max_concurrency=100000`".
`EP:docs/ENDPOINT_CLIENT.md:L117, L1353-1362`

4.13 Streaming worst case, `stream_interval=1` (1 character per SSE event, ~1000 events per
response), 4–128 workers, 10 s duration: x86 send ~90.6k QPS at ~96 workers, recv ~79.4k resp/s,
~79.7M SSE packets/s; ARM send ~133k QPS at ~132 workers, recv ~121.3k resp/s, ~121M SSE
packets/s; streaming is "recv-limited (main process fan-in bottleneck)".
`EP:docs/ENDPOINT_CLIENT.md:L118, L1376-1389`

4.14 Per-request client overhead: "300k QPS / 14 workers ≈ 21.4k req/s/worker; ~47µs pure client
overhead". IPC is ~25% of worker CPU after optimizations (from ~56%); a WIP shared-memory
transport reached ~400k QPS.
`EP:docs/ENDPOINT_CLIENT.md:L119, L1330-1333, L1813-1815`; changelog: baseline ~175k QPS to ~300k
after PRs #131 and #74 (L2017-2022).

4.15 Component microbenchmarks: custom ZMQ transport 5.5–9.5x pyzmq async msg/s for 52 B–4 KB
messages (single-process round-trip); pool acquire with idle hit 665 ns median, new TCP connection
92 µs median (localhost); vs aiohttp end-to-end on vLLM (Qwen2.5-0.5B, offline, 60k queries)
721.62 vs 563.80 QPS and 0 vs 20,956 errors.
`EP:docs/ENDPOINT_CLIENT.md:L852-866, L1043-1058, L1115-1122`

4.16 Load-generator strategy measurements (MaxThroughputServer + real client): concurrency mode
with semaphore 80,631 QPS at 0.73 ms mean latency; max-throughput with `loop.call_at` 104,039 QPS.
`EP:docs/load_generator/DESIGN.md:L847-876`

4.17 Stated design target: "targeting 50k+ QPS" (`EP:README.md:L10-11`); requirement table
targets 100k offline and 70k streaming QPS (`EP:docs/ENDPOINT_CLIENT.md:L115-118`).

4.18 Not a client-capacity number: the steady-state detector was calibrated on a synthetic sweep
"spanning ~1k to ~3.3M output tok/s" and "validated up to 1.6M tok/s". These are synthetic
(planted plateaus), not client measurements.
`EP:docs/steady-state-detection.md:L502-508`

### (b) Rationale stated by the sources

4.19 Processes, not threads: "CPython's GIL prevents true thread parallelism. To saturate
high-throughput endpoints we need many concurrent HTTP connections".
`EP:docs/ENDPOINT_CLIENT.md:L135`

4.20 Round-robin dispatch: "Predictable and zero-overhead at dispatch time. Load-aware routing adds
per-request decision cost."
`EP:docs/ENDPOINT_CLIENT.md:L439`

4.21 Bounded connection pool: "Prevents ephemeral port exhaustion — a real production failure mode
at high concurrency"; fewer connections (1024) beat 22k "due to reduced connection churn".
`EP:docs/ENDPOINT_CLIENT.md:L1091, L1133-1139`

4.22 The main process is the bottleneck: "**LoadGen is the bottleneck**, not workers."
`EP:docs/PERF_ARCHITECTURE.md:L298-306`

4.23 Client is a transparent pipe: "LoadGen controls request pacing; client is a transparent pipe"
(non-goal: client-side rate limiting).
`EP:docs/ENDPOINT_CLIENT.md:L142`

4.24 Rejected alternatives in the load generator (unified strategy, executor timing, direct
busy-wait, poll-spin receiver), each with a measured reason.
`EP:docs/load_generator/DESIGN.md:L1226-1238`

4.25 Steady-state work is kept off the measured path: "Add no cost to the measured run: all work is
off the hot path."
`EP:docs/steady-state-detection.md:L28`

### (c) Open questions for the Endpoints team

4.26 What output token rate (tokens/s, counted by the reference tokenizer) has the client sustained
end-to-end, on what machine, and with what stub or real server? The sources give QPS and SSE
packets/s against a character-emitting stub; they do not state a tokens/s capacity. A claim that the client measures systems at
hundreds of thousands to millions of tokens/s (the range this research was asked about; it is not
in `sections/` at present) has no direct source here.

4.27 Has client overhead been measured on the agentic path (per-turn tagging, routing header,
delay timers, full-history request bodies), and at the concurrencies of the v1.0 submissions?

4.28 How large is the TTFT bias at high load, beyond the 20–100 µs ZMQ round-trip stated for the
IPC path, given that streaming is recv-limited at the main process?

4.29 Is it intended that every timestamp is client-side, including the per-turn time that the
rules define at the server (K3)?

---

## Conflicts

### K. Between sources

K1. **Agentic per-query tag vs the general rule.** `POL:endpoints_rules.md:L895-901` requires at
least 64 bits of entropy from a seeded RNG, inserted between system prompt and user context, and
§2.1.1 (L136-140) says the per-query tag "MUST" be seeded from the bound seed set. The agentic
implementation uses two 2-byte blake2b hashes of the repeat index and conversation id around the
system prompt, described as "deterministic" (`EP:...agentic_inference_strategy.py:L469-477`,
`EP:...schema.py:L390-396`). §2.9.5 carves out "benchmark-specific random salting" for agentic
benchmarks (L936-938), but the implementation is neither random nor seeded.

K2. **Single-turn performance tagging.** Rules make the per-query tag part of the performance
workload (`POL:endpoints_rules.md:L878-881, L895-896`). At `EP@2282c28` the only call to
`with_salt` wraps the warmup dataset; the performance phase uses the untagged dataloader
(`EP:src/inference_endpoint/commands/benchmark/execute.py:L701-741`). The cohort notes add that
"salting only helps when server-side KV reuse is disabled"
(`EP:src/inference_endpoint/config/cohorts/2026-10-C1.md:L104-107`).

K3. **Whole-turn rate, server vs client time.** Rules define `e2e_turn_time_seconds` as
server-side time excluding tool-call execution (`POL:endpoints_rules.md:L1306`); the client
computes the metric from client-side end-to-end sample latency (`EP:docs/metrics/DESIGN.md:L163-164`;
timestamps all client-side, `EP:docs/load_generator/DESIGN.md:L955-974`).

K4. **Steady-state gating metric.** §4.4's definitions table: "TPOT at P50 and P90"
(`POL:endpoints_rules.md:L1421`); the next paragraph: "TTFT and TPOT at P50/P90" (L1433). `DOCS`
item B8 records the same (`DOCS:docs/help/open-questions.md:L88`).

K5. **Steady state is "official" but not available for agentic points.** §4.4 says the official
v1.0 result is the steady-state window (L1405-1407), while its scope paragraph and the detector
exclude agentic runs (2.19).

K6. **Ultra Low region.** Rules: 1 to `C_min`, `C_min` at most 32, default the lowest submitted
point (`POL:endpoints_rules.md:L2024-2035`). The guide notes (this folder,
`SUBMITTERS_GUIDE_NOTES.md`) quote "fixed at concurrency 1–32".

K7. **Dangling "Pareto updates" section.** `POL:endpoints_rules.md:L2110-2112` justifies the 10%
High Concurrency margin by a post-submission update window in "Submission Rules §8.1 Pareto
Updates"; §8.1 is "Corrections" and no such window exists
(`POL:endpoints_submission_rules.md:L1397`; `DOCS:docs/help/open-questions.md:L84`). The seed
rules still refer to a "Pareto-update window" (L467-476).

K8. **Objector silence window**: 2 business days in §6.4 text vs 3 in the resolved-conditions list
and §6.5 table (`POL:endpoints_submission_rules.md:L767-771, L785, L802`).

K9. **Drafter lead time anchor**: §2.9.4 counts from the review eligibility date ("at least two
cohorts dates after") (`POL:endpoints_rules.md:L737-739`); §9.1 and the checker count "two cohorts
before the submission's `target_cohort`" (L2835; `CLI:README.md:L520`).

K10. **Seed adoption window example**: "adoptable ... until 4 cohort dates have passed", but the
example ends a `2026-10-C0` set at `2026-11-C1` and names the next set as `2026-11-C0`, while
`seedset.yaml` has set A for `2026-10-C1`
(`POL:endpoints_submission_rules.md:L448-457`; `POL:seedset.yaml:L13-26`; `DOCS` C14).

K11. **Roofline unit**: "1 query ≈ 1000 tokens" (`EP:docs/ENDPOINT_CLIENT.md:L117`) vs "1 query =
1000 characters/tokens" (L1353); the stub's lengths are in characters
(`EP:docs/CLIENT_PERFORMANCE_TUNING.md:L172-177`).

K12. **CoN availability**: rules list CoN as a Standardized scenario
(`POL:endpoints_rules.md:L188`); only the Drive guide says CoN is not supported in v1.0; the
public docs say logistics are unpublished (`DOCS:docs/understand/divisions-and-scenarios.md:L91-94`).

K13. **Run-duration status**: `DOCS` and `PAGE` present 600 / 1,200 / 2,400 s as requirements;
the rules label them "Example values — subject to ratification" (`POL:endpoints_rules.md:L2375`).
