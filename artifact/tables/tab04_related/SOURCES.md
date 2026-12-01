# Sources for tab:related-compare (table_related.tex)

Built 2026-11-23. One line per cell. Paper line numbers refer to the section files as read on
2026-11-23 (another process is editing them, so the quoted phrase is the stable anchor).
Web pages were read on 2026-11-23. InferenceX repo facts are pinned to commit
`1f8cf90a7ba3b44e5586d542e8820187914b7bae` of github.com/SemiAnalysisAI/InferenceX.
`analysis/related_round5/` did not exist when this was built, so no keys or facts were reused from it;
reconcile the four new keys in `refs.bib` if that process lands different ones.

Column meanings. **Timed at**: where the latency clock sits (SUT = on the system under test, in
process; client = at a load client outside the service). **Load**: 1 pt = one reported operating
point; 11 lvl = graduated levels; sweep = a curve over concurrency; user = load chosen by the user of
the tool; search = capacity search. **Multi-turn**: replays sessions whose turns depend on earlier
responses. **Output check**: results must pass a fixed accuracy or correctness requirement.
**Power**: M metered (required), O optionally metered, C chip/host telemetry, R provisioned rating.
**Per-point config**: configuration may change from load point to load point and is declared at
each point. **Peer review**: results submitted by competing organizations and reviewed before
publication.

## SPEC CPU (henning2000speccpu2000)
- Timed at = SUT: SPEC CPU is a single-system compute benchmark run by runcpu on the SUT; SPECspeed runs one copy, SPECrate several copies. https://www.spec.org/cpu2017/Docs/overview.html (Q15)
- Load = 1 pt: "SPECspeed is a time-based metric; SPECrate is a throughput metric", one reported ratio per metric. https://www.spec.org/cpu2017/Docs/overview.html (Q15)
- Multi-turn = no: not applicable to CPU workloads; same page, no session concept.
- Output check = yes: "Answers should be validated, within some sort of tolerance"; image outputs validated by SSIM. https://www.spec.org/cpu2017/Docs/overview.html (Q3, Q19.d)
- Power = O: "Power measurement and reporting for CPU 2017 is optional." https://www.spec.org/cpu2017/Docs/overview.html (Q19.b)
- Per-point config = no: one operating point per result. https://www.spec.org/cpu2017/Docs/overview.html (Q15)
- Peer review = yes: publishing on spec.org "ensures a peer review process and uniform presentation of all results." https://www.spec.org/cpu2017/Docs/overview.html (Q21)

## SPECpower (lange2009specpower)
- Timed at = SUT: ssj transactions are generated in the SUT JVM on "in-memory data structures"; batches are scheduled internally. https://www.spec.org/power/docs/SPECpower_ssj2008-Design_ssj.pdf (sec. 2, pdftotext lines 140-150, 207)
- Load = 11 lvl: 100%, 90%, ... 10% of calibrated throughput plus active idle. https://www.spec.org/power_ssj2008/docs/SPECpower_ssj2008-Run_Reporting_Rules.html (sec. 2.3.2)
- Multi-turn = no: transactions are independent server-side Java operations. Design_ssj.pdf (sec. 2, line 207)
- Output check = no: validity checks cover parameters, intervals, temperature, power and throughput, not outputs. Run_Reporting_Rules.html (sec. 2.5.2); Design_ssj.pdf sec. 4 calls them "not intended to be comprehensive".
- Power = M: "The power analyzer must be located between the AC Line Voltage Source and the SUT." Run_Reporting_Rules.html (sec. 2.13.1)
- Per-point config = no: "Manual intervention to change the configuration state of components after the benchmark run has begun is not allowed." Run_Reporting_Rules.html (sec. 2.11.2)
- Peer review = yes: raw results are submitted for acceptance by SPEC in its review cycle. Run_Reporting_Rules.html (sec. 4); https://www.spec.org/power_ssj2008/ ("submission review cycle")

## TPC-C (gray1993benchmarkhandbook)
- Timed at = client: "The RTE is also used to measure the response time of each transaction." https://www.tpc.org/tpcc/detail5.asp
- Load = 1 pt: one reported throughput, "the number of New-Order transactions executed per minute", with each response time "below a required threshold". https://www.tpc.org/tpcc/detail5.asp
- Multi-turn = no: transactions, no conversational state replay. https://www.tpc.org/tpcc/detail5.asp
- Output check = yes: "the database must provide ... the ACID properties". https://www.tpc.org/tpcc/detail5.asp
- Power = O: "The reporting of energy metrics are optional to not restrict TPC benchmark publications"; TPC-Energy "is an add-on to other TPC benchmarks" and TPC-C results list a "By Watts/Perf." view. https://www.tpc.org/tpc_energy/default5.asp
- Per-point config = no: one operating point per result. https://www.tpc.org/tpcc/detail5.asp
- Peer review = yes: full disclosure reports "pass through the TPC's own internal review process." https://www.tpc.org/tpcc/detail5.asp

## MLPerf Inference (reddi2020mlperfinference)
- Timed at = SUT: LoadGen is "a library linked into the system under test". sections/sec2_corpus.tex:124. (Network division v2.1 to v4.0 is the exception, 48 results; sections/sec4_endpoints.tex:115.)
- Load = 1 pt: "summarizes a system at one operating point"; Offline/Server/Interactive. sections/sec2_corpus.tex:126; data/raw/inference/inference_policies_inference_rules.adoc:140-142
- Multi-turn = no: "which Inference's single queries do not test". sections/sec4_endpoints.tex:99
- Output check = yes: "the Closed division fixes the reference model, dataset, accuracy target". sections/sec2_corpus.tex:124
- Power = O: "Power is an optional addition"; "Metered power appears on 610" of 9,086 results. sections/sec2_corpus.tex:128
- Per-point config = no: "an Inference result describes one system at one operating point". sections/sec4_endpoints.tex:113
- Peer review = yes: "reference models, accuracy targets, full disclosure, and peer review". sections/sec4_endpoints.tex:82; review committee in data/raw/inference/inference_policies_inference_rules.adoc:107

## InferenceMAX, now InferenceX (chen2025inferencemax)
- Timed at = client: an HTTP client (`--url`) drives a running server; "Concurrency is the number of live session trees, not the number of in-flight HTTP requests." https://inferencex.semianalysis.com/about (quickstart uses 127.0.0.1, so production runs may also be loopback; not verified either way)
- Load = sweep: sweeps tensor-parallel size and concurrency per model and hardware into a throughput vs latency curve. https://newsletter.semianalysis.com/p/inferencemax-open-source-inference ; README.md:60 (performance curve) at commit 1f8cf90
- Multi-turn = partial: AgentX, "long, multi-turn sessions with shared prefixes", live since 2026/08. https://inferencex.semianalysis.com/about ; README.md:41 at commit 1f8cf90
- Output check = yes: GSM8K floors per model (default 0.90, e.g. 0.91, 0.94) checked by validate_scores.py; evals "run separately from throughput". inferencex-e2e/infx/evals/thresholds.yaml:3 ; inferencex-e2e/infx/evals/EVALS.md:3-5 ; validate_scores.py:1 at commit 1f8cf90
- Power = R, C: tokens per "provisioned utility MW" from all-in ratings (https://inferencex.semianalysis.com/glossary/tokens-per-megawatt), plus "measured power is now collected by default on multi-node runs" from GPU and CPU package telemetry (README.md:34, 2026/11) and "chip power telemetry" on run pages (about page).
- Per-point config = yes: "Every combination of hardware, framework, model, and precision is a shell script committed to the public repo"; recipe includes "parallelism, sequence length, concurrency". https://inferencex.semianalysis.com/about
- Peer review = no: one operator benchmarks on its own machines; "Only SemiAnalysisAI/InferenceX repo contains the Official InferenceX result" and contributions go through a maintainer PR review flow, not review by competing submitters. README.md:57, README.md:101 at commit 1f8cf90
- Name: "InferenceX (formerly InferenceMAX) v1 launch", 2025/10. README.md:50 at commit 1f8cf90

## GenAI-Perf (nvidia2026genaiperf)
- Timed at = client: command-line tool pointed at a running server by `--url`; "The inference server must already be running." https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_analyzer/genai-perf/README.html
- Load = user: `--concurrency` or `--request-rate`, with an Analyze subcommand to sweep user-chosen values. same URL
- Multi-turn = yes: `--num-sessions`, `--session-concurrency`, `--session-turns-mean`, `--session-turn-delay-mean`; next turn waits for the response plus delay. https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_analyzer/genai-perf/docs/multi_turn.html
- Output check = no: metrics are throughput, latency, sequence lengths and GPU telemetry; no accuracy. README.html
- Power = C: `gpu_power_usage`, `energy_consumption` from a DCGM Exporter on the server machine. README.html
- Per-point config = no: a tool, no disclosure requirement. README.html
- Peer review = no: a tool, no result publication. README.html
- Note: the page says "GenAI-Perf is being phased out" in favor of AIPerf.

## LLMPerf (rayproject2023llmperf)
- Timed at = client: "spawns a number of concurrent requests to the LLM API" (OpenAI-compatible, hosted APIs, LiteLLM). https://github.com/ray-project/llmperf
- Load = user: `--num-concurrent-requests`. same URL
- Multi-turn = no: no session support described. same URL
- Output check = partial: a correctness test asks the model to convert a number in words to digits and checks the reply, with no fixed pass target. same URL
- Power = no: not mentioned. same URL
- Per-point config = no: a tool. same URL
- Peer review = no: a tool; repo "archived by the owner on Dec 17, 2025". same URL; gh api created_at 2023-10-10

## Metron, later Etalon (agrawal2024metron)
- Timed at = client: "black-box evaluation by hitting the server with a set of requests"; evaluates hosted model-as-a-service APIs. https://arxiv.org/html/2407.07000v2
- Load = search: "evaluates a system with different request loads to identify the maximum capacity" meeting a fluidity SLO. same URL
- Multi-turn = no: single requests from Arxiv-Summarization. same URL
- Output check = no: timing metrics only. same URL
- Power = no: not mentioned. same URL
- Per-point config = no: a framework, no disclosure rules. same URL
- Peer review = no: arXiv preprint, no venue listed; no submitted results. https://arxiv.org/abs/2407.07000
- Name: v1 (2024-07-09) titled Metron, v2 (2024-08-30) titled Etalon; repo project-metron/metron redirects to project-etalon/etalon. https://dblp.org/rec/journals/corr/abs-2407-07000 ; gh api repos/project-metron/metron

## MLPerf Endpoints v1.0 (row; cite mlcommons2026endpointsrules in text)
every Endpoints cell is sourced to the rules (data/raw/endpoints/endpoints_policies_endpoints_rules.md,
"rules.md" below) or to an audited count from the published results (artifact/analyses/<unit>/results.json),
not to the paper's own text. Line numbers checked 2026-11-27.
- Client-timed = yes, with dagger: rules.md:129 "The client must use the MLPerf Endpoints reference client"; the
  reference client times every request (Sec. IV-D cites its documentation). Dagger: clients on premises, often on
  the server host = endpoints endpoint_url_kinds_points (loopback 62 of the v1.0 points).
- Load sweep = yes: rules.md:1960-1964 "Each submission for a non-agentic benchmark must include a minimum of
  8 measurement points ... Agentic benchmarks require 7 points".
- Multi-turn = yes: session_workload n_multiturn_curves (12 multi-turn v1.0 curves) and n_multiturn_points (119).
- Output check = yes: rules.md:1334-1335 "Inline accuracy is scored on the performance run itself. It is a separate
  per-point requirement"; endpoints agentic_points_inline_meets_threshold (119 of 119 agentic points).
- Power = partial (rated): rules.md:1520 Tier 1 "Not yet defined"; endpoints measured_power_curves (0).
- Per-point config = partial: rules.md:816 "The configuration values used at each point MUST be declared in the
  submission YAML"; endpoints accelerator_points_disaggregated_field_stated (130); but endpoints
  point_memory_use_fields finds no memory-use field in any point file (key_paths_matching empty), and
  point_yaml_precision_unstated_points (9) name no weight precision. InferenceX = yes because it publishes a
  full per-configuration recipe (row above).
- Peer review = yes: rules.md:2057 "Override declarations are fixed once peer review starts"; rules.md:862
  "subject to Methodology objections during peer review".

## Unverified cells
None left in the table. Facts checked but not used as cells: whether InferenceX production runs
time over a physical network (quickstart shows 127.0.0.1; unverified), and the TPC-Energy spec clause text
(the "O" cell rests on the TPC-Energy page stating energy reporting is optional).

## Recheck (2026-11-24)

Reviewer dispute: does InferenceMAX/InferenceX replay multi-turn sessions in its main load sweeps?

- Checked: raw README at the pinned commit,
  https://raw.githubusercontent.com/SemiAnalysisAI/InferenceX/1f8cf90a7ba3b44e5586d542e8820187914b7bae/README.md
  (fetched 2026-11-24 with curl). Multi-turn work appears only under AgentX:
  - README.md:41 "**[2026/08]** AgentX: World's First Fully Open Source Apache 2.0 Realistic 1Mil+ Long Context, Multi Turn Benchmark Live" (own dashboard path /agentx)
  - README.md:35, :36, :39, :40 "added AgentX benchmarks" (2026/08 to 2026/10)
  - README.md:105 "Run AgentX-Harness Standalone" (separate harness, `agentx profile`)
  The "continuous benchmarks" news lines (README.md:33, :43 to :46) do not say the main sweeps
  replay sessions. README.md:42 says "continuous agentic benchmarks live too" for one model, without
  saying whether that is the AgentX track.
- Checked: https://inferencex.semianalysis.com/about (fetched 2026-11-24). It says the benchmark
  "measures both fixed-sequence serving and AgentX, our long-context, multi-turn agentic coding
  workload", i.e. two workloads. The fetched HTML also carried an "Unofficial Deployment" banner
  string, so this page is corroboration only; the README at the pinned commit is the cited source.
- Finding: multi-turn replay is a separate AgentX track added 2026/08; the main fixed-sequence sweeps
  are single-turn. The about page does not state that multi-turn runs are part of the default sweeps.
- Cell change: tab:related-compare InferenceMAX Multi-turn `\cmY` -> `\cmP` with a section-sign
  footnote naming the AgentX track, 2026/08, and commit 1f8cf90. Related Work prose (sec7_related.tex)
  rewritten to match. references.bib chen2025inferencemax gains
  `note = {InferenceX, formerly InferenceMAX; repository commit 1f8cf90, accessed 2026-11-24}`.
- Key mismatch fixed: the InferenceMAX heading above said `semianalysis2025inferencemax`; the bib and
  table use `chen2025inferencemax`. Heading corrected. (The LLMPerf heading's `rayproject2023llmperf`
  is likewise `anyscale2023llmperf` in references.bib; that row is not in the table.)

## Novelty paragraph sources (sec7_related.tex paragraph 3)

No table cell changed. Each prose fact in the new InferenceMAX/InferenceX paragraph rests on a line above
or on the submitter's guide notes (artifact/sources/SUBMITTERS_GUIDE_NOTES.md):

- HTTP client timing: line 57. Concurrency sweep into a throughput vs latency curve: line 58.
  Committed recipe per configuration: line 62. Chip power telemetry on multi-node runs: line 61.
  Separate multi-turn (AgentX) track since 2026/08: line 59 and the recheck.
- One operator, only official result in its repository: line 63.
- Accuracy evaluations run separately from throughput: line 60.
- Endpoints review timeline (automated compliance, three weeks of objections, three weeks of
  resolution, then dispute resolution) and objection types: SUBMITTERS_GUIDE_NOTES.md:39, :41.
- One client-side reference tokenizer for all submitters: SUBMITTERS_GUIDE_NOTES.md:44.
- Disallowed-only Standardized rule list: SUBMITTERS_GUIDE_NOTES.md:45.
- Serviced division on the endpoint paying customers use: SUBMITTERS_GUIDE_NOTES.md:48.
- No cadence ("nightly", "daily") is stated for InferenceX: no dated source line supports one.

## Table simplification (2026-11-24)

The paper table now has five rows and six yes/partial/no columns. Cells are mapped from the cells above;
no new source was read and no cell value changed meaning.

- Rows kept: SPECpower, MLPerf Inference, InferenceMAX (printed as InferenceX, its current name), GenAI-Perf,
  Endpoints v1.0. Rows dropped from the table (kept in Related Work prose): SPEC CPU, TPC-C.
- Client-timed: yes when "Timed at" is client (InferenceX, GenAI-Perf, Endpoints), no when SUT.
- Several loads: yes for a sweep (InferenceX, Endpoints) or graduated levels (SPECpower, 11 levels); partial
  when the tool's user chooses the load and may sweep it (GenAI-Perf); no for one point (MLPerf Inference).
- Multi-turn, Output check, Per-point config, Peer review: unchanged.
- Power column dropped (its codes were not yes/partial/no); power is discussed in the text.

## Power column added and 'Several loads' renamed 'Load sweep'
Power: M = yes; O, C, R = partial; none = no (SPECpower M; MLPerf Inference O; InferenceX R and C; GenAI-Perf C; Endpoints v1.0 R). Load sweep: sweep or 11 levels = yes; user-chosen = partial; one point per scenario = no. Column definitions printed under the table (reader test).

## Recheck (2026-11-28)
- GenAI-Perf Multi-turn stays yes. Its sessions send each turn only after the previous response plus a delay, so
  turn timing depends on earlier responses. Endpoints meets the column the same way: its replay builds each prompt
  from the dataset history (sec5b_findings.tex, Scope and Limits), and the dependence is in timing and cached context,
  not in the text of the model's own replies. Holding GenAI-Perf to reply-text dependence would also demote Endpoints.
- InferenceX row unchanged; prose now says one operator publishes every official result while vendor engineers tune
  their own configurations (CODEOWNERS), and that the multi-turn track launched publicly in August 2026.

## Recheck (2026-11-29)
- MLPerf Inference, Multi-turn: no -> partial. Inference v6.1 added the Qwen3.6-27B edge agentic workload, whose
  performance phase replays recorded multi-turn agentic-coding trajectories single-stream (data/raw/inference/inference_README.md
  row qwen3.6-27b; data/raw/endpoints/agentic_specs/endpoints_11_Edge_Agentic_Example_README.md, Step 5). Only its accuracy gate
  (BFCL v4) is single-turn.
- Column definitions added to the table notes (multi-turn, peer review). Peer review means review by competing submitters
  before a result is final; Endpoints permits provisional publication during review (endpoints_submission_rules.md).
- Endpoints memory: no result_summary.json carries a structured memory field; some pinned server logs record KV-cache memory
  (e.g. endpoints_results blob 68c2f18c817840b1f6bb8fd8c478e11520b625b3, "Available KV cache memory: 61.42 GiB"). Prose narrowed.

## One rule for the multi-turn column
- Rule: yes = the benchmark defines a timed multi-turn workload with a fixed dataset; partial = an optional mode the user
  configures, or one single-stream replay.
- InferenceX: partial -> yes (AgentX multi-turn track defines a timed multi-turn workload; separate track does not lower the grade,
  since Endpoints also separates single-turn and multi-turn workloads).
- GenAI-Perf: yes -> partial (multi-turn session mode is optional and user-configured; no defined workload).
- MLPerf Inference: partial (v6.1 edge agentic, single-stream replay). Endpoints v1.0: yes.
- Per-point config column defined as parallelism, batching, and precision recorded at each load point (memory not graded).

## Additional sources (2026-11-29)
- These dated sections supersede earlier per-row lines where they disagree (e.g. InferenceX multi-turn "partial" above is now yes).
- Endpoints per-point config stays partial on the column's definition: some v1.0 points name no weight precision. Memory is not
  graded; the prose notes separately that no result summary has a structured memory field, and that one checked server log
  records KV-cache memory (it does not claim a full scan of server logs).
- InferenceX per-point config: yes -> partial. Its recipe-snapshot tool states "A row that cannot be bound keeps its values,
  commit and run URL, with the reason in `unbound`" (SemiAnalysisAI/InferenceX@1f8cf90a7ba3b44e5586d542e8820187914b7bae,
  inferencex-e2e/docs/agentx-standalone.md, section "Snapshot a published curve's recipes"); client concurrency does not
  establish backend batching at every point.

## InferenceX recheck
- InferenceX per-point config stays partial, now on the column definition alone: client concurrency in a recipe does not by
  itself record backend batching at each point (line 215 above). The "some published rows cannot be bound" wording is dropped:
  the cited tool documents a fallback for unbound rows, and no unbound official row was identified.
- Power note now names the partial kinds per row: optional metering (MLPerf Inference), chip telemetry (InferenceX, GenAI-Perf),
  provisioned rating alone (Endpoints v1.0). InferenceX also reports tokens per provisioned MW (line 61). Cells unchanged.
- Peer review defined in the note as formal review of each result by competing submitters (line 63). Cells unchanged.
- Prose: AgentX track publishing since 2026/08 (line 59, lines 128 and 135, "agentic coding"); accuracy evals run separately from
  throughput (line 60); vendor engineers contribute and tune configurations, one operator runs and publishes official results
  (line 63, CODEOWNERS note at line 186). Intro and Sec. IV-A/IV-C now credit InferenceX's client-timed load curves and its
  earlier multi-turn track; Endpoints v1.0 opened 2026-10-12 (Sec. IV-B).
