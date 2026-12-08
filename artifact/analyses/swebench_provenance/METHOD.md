# SWE-bench provenance (Fig. 10c, sec5b line ~57): method

## Pre-registration (written 2026-11-23T19:00Z, before analysis.py was run)

Question: where does "On the first 200 pinned SWE-bench Verified tasks, the submitters report a median score of 0.975 for the 552B model against 0.70 for the 35B" come from, and what can the public record support?

Inputs (read-only): the four E3 curves fixed in `artifact/analyses/findings-work/analysis.py` (`E3_CURVES`), their per-point `accuracy_results.json` and `point.yaml`, any `docs/swe_bench/*.json` files in those submission packages, the submitters' `docs/README.md` and `src/**/README.md`, the agentic benchmark README `data/raw/endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md`, the example YAML `dsv4_agentic_benchmark.yaml`, and the rules `data/raw/endpoints/endpoints_policies_endpoints_rules.md`. `data/raw/client` is scanned for SWE-bench material.

Tests, fixed before running:

1. **Median reproduction.** Pool every `swe_bench` entry on both submitters' curves per model. PASS if the pooled median of the 552B MoE equals 0.975 and the 35B MoE median rounds to 0.70 at two decimals (tolerance 1e-9 on the exact value 0.975).
2. **Gate.** The README threshold table is parsed (not typed). For each curve, the gate value is the arithmetic mean of its `swe_bench` scores (rules §4.3, mean-of-N, N = 4). PASS per curve if mean >= threshold. Also reported: number of scored points per curve (rules require exactly 4), whether each scored point's `point.yaml` region is distinct (one per region), and how many single runs fall below the threshold (allowed by the rules).
3. **Per-task receipts.** For every `docs/swe_bench/c<C>_swe_bench_results.json`: PASS if `resolved_instances / total_instances` equals the `swe_bench` score in the same curve's `r<C>/accuracy_results.json` (tolerance 1e-9), and if `len(resolved_ids) == resolved_instances`. Reported: whether all files list the same 200 IDs, whether the list is in lexicographic order, its first and last ID.
4. **Task-level bootstrap** (only where per-task outcomes exist, i.e. curves with receipt files). Seed 20261123, 10,000 replicates. Each replicate resamples the 200 task IDs with replacement and applies the same draw to every run of every curve (the task set is shared). Reported: 95% percentile interval of each curve's 4-run mean, of the 552B-minus-35B gap, and the share of replicates in which a curve's mean falls below its threshold. The resolution of one run is 1/200 = 0.005.
5. **Run-to-run task agreement** (receipt curves): the number of task IDs resolved in all four runs, in none, and in some but not all.

Failure sentence (fixed in advance): if test 1 fails, the paper's 0.975 is not supported by the record; if test 3 fails for any file, the published per-task lists contradict the recorded score and the score must not be printed without that caveat.

## Results and paper guidance

Run: `/usr/local/bin/python3 analysis.py` from this folder (about 2 s). `results.json` holds a `_manifest` with the SHA-256 of the script and of every input file, the Python/numpy/PyYAML versions, run time, seed, and replicate count. The folder is not a git repository, so the script hash identifies the code. It is not an independent verification: per the evidence contract, a session with no shared context still has to rerun it.

Every path below is relative to `data/raw/`. Line numbers are found by regex at run time and stored in `results.json` under `source_facts`. README = `endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md`; RULES = `endpoints/endpoints_policies_endpoints_rules.md`; A552, A35, B552, B35 = the four E3 submission packages under `endpoints/endpoints_results_v1.0/2026-11-C0/` (Sub-A and Sub-B, as `E3_CURVES` in the script).

### Pre-registered tests

| Test | Outcome | Key |
|---|---|---|
| 1 Median reproduced (552B = 0.975, 35B rounds to 0.70) | PASS: 0.975 and 0.7025 (n = 8 each) | `test1_median_reproduced`, `pooled_by_model` |
| 2 Every curve clears its mean-of-4 gate | PASS, 4 of 4 | `test2_all_curves_pass_gate`, `gate_by_curve` |
| 3 Per-task lists match recorded scores | PASS, 8 of 8 files | `test3_receipts_match_scores`, `receipt_files` |
| 4 Task-level bootstrap | run (Sub-B only) | `bootstrap_task_level` |
| 5 Run-to-run agreement | run (Sub-B only) | `run_agreement` |

### All v1.0 curves [`pooled_all_curves_by_model`]

Added 2026-12-05 after the audit (finding H8): `pooled_by_model` covers only the four E3 curves (8 runs per
model, cohort C0). Every v1.0 curve with SWE-bench runs gives 16 runs on 4 curves for each of DeepSeek-V4.1-Flash,
Kimi K3, and Qwen3.6-35B-A3B, from 3 submitters over cohorts C0 and C1. Pooled medians: 0.9825, 0.94, 0.7025.
The paper prints these medians (Section VI). The analysis asserts that every model has the same run and curve counts,
since the paper prints one count for all three.

### 1. What "first 200 pinned tasks" means

- README:247 says the ARM64 image builder covers "the first 200 pinned SWE-bench Verified tasks". README:270-271 says the builder pins "the SWE-bench Verified dataset revision" and validates "the ordered first 200 instance IDs". README:401 makes `num_instances` = 200 mandatory. The example YAML `dsv4_agentic_benchmark.yaml`:43-45 sets `subset: verified`, `split: test`, `num_instances: 200`.
- **Which revision.** Sub-B names it: `princeton-nlp/SWE-bench_Verified @ c104f840cc67f8b6eec6f759ebc8b2693d585d4a` (B552 `src/vllm-dynamo-gke/README.md`:62). Sub-A loads `princeton-nlp/SWE-bench_Verified`, split `test`, with no revision in that line (A552 `docs/dataset.md`:34). The README text quoted here does not give the revision hash: **not stated in the README**.
- **Which order.** The README says "ordered" but does not say what defines the order: **not stated in source**. The receipt files (measured from Sub-B's lists) show the order directly. All 8 files list the same 200 IDs in the same order (`receipt_same_ordered_id_list_all_files`). The list is in lexicographic order (`submitted_sorted` = true), runs from `astropy__astropy-12907` to `django__django-15569`, and covers **two repositories only: astropy (22 tasks) and django (178)** (`receipt_task_repositories`). Whether this equals the first 200 rows of the pinned revision cannot be checked: the dataset itself is not in `data/raw`.
- **Sub-A's 35B config** leaves `subset` and `split` unset (`config_swe_extras_scored_points`: null). The README calls both "Optional" (README:212) and does not state their defaults: **not stated in source**.

### 2. Scaffold and harness

- README:205-208: the benchmark framework "skips its built-in endpoint phase for the SWE-bench dataset. Instead, `SWEBenchScorer` submits the run to a native SWE-bench service. The service host owns Docker, `mini-swe-agent`, and the `swebench` evaluation harness, and it drives requests to the configured endpoint." So the scaffold is mini-swe-agent and the scoring is the swebench harness, both run by the external service.
- Harness version: README:256 installs `swebench==4.1.0` for the image build. Sub-A's 35B package uses `sweb.eval.arm64.<instance_id>:v4.1.0-arm64` images (A35 `docs/software_disclosure.md`:21). The mini-swe-agent version, step limit, and prompt are **not stated in source** (beyond the pinned Endpoints commits: A552 `src/deepseek-v4.1-flash/README.md`:111 `e9f427ce…`; A35 `src/qwen3.6-35b-a3b/README.md`:55 `d3c57f2…`; B552 `docs/README.md`:8 client tag `4235a9c`).
- Template: the 35B model must use `swebench_template: qwen_tools` and the 552B model must omit it (README:405-408). All 35B scored configs set `qwen_tools` and all 552B configs leave it unset (`config_swe_extras_scored_points`).
- The images are ARM64 compatibility builds that README:291-293 says are "not byte-for-byte identical to the x86 image".

### 3. How the task score relates to the performance run

- They are **separate runs**. The performance run replays the fixed 613-trajectory dataset, and its *inline* score compares responses with the expected assistant turns embedded in the dataset (README:147-156). The SWE-bench score comes from a live agent run of 200 tasks against the same endpoint, after the performance run (`both` mode, README:311; A552 README:146 "`both`: performance with inline accuracy, then 200 SWE-bench tasks"; A35 README:5).
- RULES:1341-1342 require the accuracy and performance runs to use the same server endpoint configuration, weights, and software stack. RULES:1368-1370 (mean-of-N) say that "Accuracy concurrency may differ". RULES:918 says accuracy runs use the un-salted reference dataset.
- **Agent parallelism is not the point's concurrency.** Each scored config sets `workers` explicitly: 10 for every 35B run and 12 for every 552B run, while the points sit at concurrency 16 to 2,048 (`config_workers_vs_target_concurrency`). README:225-227: `workers` defaults to `target_concurrency` only when unset. So the "concurrency" label of a scored point names the region it fills, not the load under which the 200 tasks were solved.
- On Sub-A's 35B line the client and SWE-bench service ran on a second node in the same rack (A35 `docs/software_disclosure.md`:26).
- The record carries no timing for the SWE run. Every one of the 16 `swe_bench` entries has `duration_s` 0.0 and `response_counts` all zero (issued, scored, empty, missing) (`swe_entry_field_counts`). That fits README:205 (the framework's own endpoint phase is skipped), so these zeros mean "not counted by the client", not "no tasks scored".

### 4. Threshold and whether every curve cleared it

- README:410-424: every submitted point must satisfy the model thresholds. For SWE-bench the mean of four results, one per mandatory region (N = 4), is compared with the threshold. README:424 (parsed): 35B `>= 69%` (reference 71.7%), 552B `>= 96.4%` (reference 97.5%). Sub-A's runbook restates the 552B threshold as 96.4 "as checker 1.5.0.0 applies them" (A552 README:23-25). RULES:1142 still marks rule-level tolerances as "[WIP …]", and RULES:1157-1158 defers to the benchmark definition (the README).
- Measured from the record: every curve has exactly 4 scored points, one per region (`low_latency`, `low_concurrency`, `med_concurrency`, `high_concurrency`), and all four clear the gate (`gate_by_curve`):

| Curve | Scored concurrencies | Scores | Mean | Threshold | Margin |
|---|---|---|---|---|---|
| Sub-A 35B | 32, 36, 64, 192 | 0.695, 0.695, 0.69, 0.72 | 0.700 | 0.69 | +0.010 |
| Sub-B 35B | 32, 36, 64, 192 | 0.71, 0.725, 0.69, 0.725 | 0.7125 | 0.69 | +0.0225 |
| Sub-A 552B | 16, 24, 128, 2048 | 0.975, 0.98, 0.975, 0.975 | 0.97625 | 0.964 | +0.01225 |
| Sub-B 552B | 16, 24, 128, 256 | 0.975, 0.975, 0.985, 0.985 | 0.980 | 0.964 | +0.016 |

  No single run falls below its threshold. Two 35B runs sit exactly on it (0.69).
- The 552B pooled median (0.975) equals the README reference mean for that model (97.5%).
- Small inconsistency in Sub-B's 552B package: its src README mode table, whose column is headed "drop MODE" (copied from Sub-A's drop), lists `both` at C16, C24, C128, and C2048 (B552 `src/vllm-dynamo-gke/README.md`:36, 37, 40, 44). Its docs README (B552 `docs/README.md`:38-41), its receipt files, and its `accuracy_results.json` all place the fourth run at C256.

### 5. Per-task logs

- RULES:2537-2542 require the SWE-bench result in the point's `accuracy_results.json` and nothing more. Sub-A's runbook tells operators to retain `run_logs/` with "the SWE-bench status" (A552 README:151-152), but none of it is in the published package.
- **Sub-B publishes per-task outcome lists.** `docs/swe_bench/c<C>_swe_bench_results.json` exists for all 4 scored points of each Sub-B curve (8 files). Each holds swebench-harness counters and instance-ID lists (`submitted_ids`, `resolved_ids`, `unresolved_ids`, `empty_patch_ids`, `error_ids`; `schema_version` 2). Every file's resolved/200 equals the recorded score (test 3). Sub-B's docs READMEs tabulate them (B552 `docs/README.md`:34-43, 4-band mean 98.00%; B35 `docs/README.md`:43, 71.25%).
- **Sub-A publishes none** (`curves_without_receipts` = Sub-A 35B, Sub-A 552B), so its 8 scores rest on the single `score` field.
- None of the files holds trajectories, patches, or test logs. The lists show which tasks resolved, not how.
- `data/raw/client` has no SWE-bench Verified material (`client_swebench_hits` is empty). Its SWE Agent prompts belong to a different benchmark.

### 6. Uncertainty (Sub-B only; derived from submitter-reported per-task lists)

- Resolution: one task is 0.005 of a run's score.
- Task-level bootstrap (seed 20261123, 10,000 replicates): Sub-B 552B 4-run mean 0.980, 95% interval [0.960, 0.995], below its threshold in 5.1% of replicates. Sub-B 35B 0.7125, interval [0.656, 0.766], below its threshold in 20.2%. The 552B-minus-35B gap is 0.2675, interval [0.215, 0.321]. The gap is far outside task-sampling noise. Threshold clearance is within it. The interval covers resampling of these 200 tasks, not of the agent's stochastic runs or of the two-repository task scope.
- Run-to-run agreement (`run_agreement`): the 552B model resolved 193 tasks in all 4 runs, 3 in none (`astropy__astropy-7606`, `-8707`, `-8872`), and 4 in some runs. The 35B model resolved 120 in all, 39 in none, and 41 in some.

### Paper guidance

The number 0.975 is reproduced from the record (submitter-reported; median derived). The current sentence after it is **partly wrong for Sub-B** and must change: "The result records carry no scored-response counts or per-task outcomes, so these scores cannot be checked against the public files." Its first clause is literally true of the result records (`accuracy_results.json`); the per-task lists sit in Sub-B's `docs/`, not in the result records. Its conclusion is too strong for Sub-B at the count level: Sub-B publishes per-task resolved lists that are consistent with all 8 of its scores (resolved/200 equals the recorded score). Only Sub-A's 8 scores lack per-task receipts. The zero `response_counts` reflect that the client does not count the external SWE run; they do not show that no tasks were scored.

Honest wording, one or two sentences (no vendor or chip names):

> "Submitter-reported task scores would reverse the turn ordering. In a separate gate run against the same endpoint, an agent scaffold attempts the first 200 tasks of a pinned SWE-bench Verified revision (178 of them from one repository) once in each of four concurrency regions; the 552B model scores a median 0.975 against 0.70 for the 35B, and all four curves clear their per-model mean thresholds (0.964 and 0.69). Because the record gives that run no duration and it uses a fixed agent parallelism rather than the point's load, the score cannot be combined with turn rate into tasks solved per second; one submitter publishes per-task resolved lists consistent with its scores but no patches or test logs, the other publishes only the score."

If space allows only one sentence after the number: "These come from a separate gate run on 200 pinned tasks, not from the timed performance run, and the record gives that run no duration, so they cannot be converted to tasks solved per second."

Wording rules:
- Call the scores **submitter-reported**. Call 0.975 and 0.70 **medians over 8 runs per model, pooled across both submitters**.
- Do not write "solved tasks" as a property of the performance points. The scores come from a different run at agent parallelism 10 to 12.
- Do not write that the scores "cannot be checked against the public files" without limiting it to one submitter.
- If "reverse the ordering" stays, qualify it as a capability comparison at the accuracy gate, not a throughput comparison.
- The 0.27 gap is well outside 200-task sampling noise (bootstrap interval 0.21 to 0.32, Sub-B only), so it can be stated. Do not claim more than "clears the threshold" for the 552B: its margin (0.012 to 0.016) is about 2 to 3 tasks per run.

**Conclusion.** Keep the point if the Conclusion argues that multi-turn benchmarks need per-task outcome logs tied to the timed run: the record supports that (one submitter has lists with no timing, the other has only scores). Do not cite 0.975 in the Conclusion as evidence that the 552B model "does more work per task". The score was not measured on the performance run, and the task set covers two repositories, so that claim goes beyond the source.

Kinds: scores **submitter-reported**; medians, means, gate margins **derived** from them; per-task agreement and bootstrap **derived** from submitter-reported lists; thresholds and run procedure **metadata** from rule documents; nothing here is modeled or assumed.

### All v1.0 runs: duration and agent count [`all_runs_duration_and_workers`]

Added 2026-12-06 (review of the Section VI sentence). Over all 48 v1.0 runs that carry a SWE-bench score, every
`swe_bench` entry has `duration_s` 0.0; 44 of the 48 point configurations carry a `swe_bench` block that sets
`workers` explicitly (the other 4, one Kimi K3 curve in cohort C0, have no `swe_bench` block in `config.yaml`), and in 3 of
those 44 the declared `workers` equals the point's `target_concurrency`. The paper prints 48 and 44.
