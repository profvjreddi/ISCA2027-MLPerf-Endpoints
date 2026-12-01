# Suites and state per request: pre-registration

Written 2026-11-24 before `analysis.py` existed or ran. Not edited after the first run; any later change is
recorded in METHOD.md under "Deviations from the pre-registration". `analysis.py` asserts the SHA-256 of this
file and copies it into `results.json` under `manifest.prereg_sha256`.

Disclosure: before writing this file the session had seen (1) the round, workload and category value counts of
`storage/mlperf_storage_all_versions.csv`; (2) the first round of every `canonical_benchmark` in
`training/mlperf_training_all_versions.csv`; (3) the Closed Inference row counts by round and `canonical_model`;
(4) the Inference rules appendix "Datacenter Bandwidth Requirements" (input and output size per sample), the
max_new_tokens table, the Storage KV-cache README, the Training LLM post-training README (turn and context
settings), and the Edge Agentic Example README performance table; (5) the audited keys corpus
`closed_results_by_lane_round`, lesson1 `lifecycle`, `llm_families`, `llm_first_entry`, `trn_lifecycle`, and
session_workload `mean_assistant_turns_per_session`, `input_tokens_per_turn_windowed`,
`output_tokens_per_turn_full_run`, endpoints `agentic_isl_mean_range_tokens`, findings-work
`e4_input_over_output_range`. The rules below were fixed with those values in view; each judgment call has a
stated sensitivity.

## Questions

Q1. How much does one request carry, per workload generation, in quantities the benchmark definitions state?
Q2. In which round did generative and state-oriented workloads first enter each MLPerf suite (Inference,
Training, Storage, Endpoints), and how many Closed results did each type collect per round?

## Workload type (the generation of a workload is its type, not its round year)

Three mutually exclusive types, assigned per benchmark from its definition, with precedence
stateful > generative > predictive:

- Stateful: the benchmark definition carries state across requests or turns, or stores serving state:
  multi-turn conversations or agent rollouts (Endpoints multi-turn curves, Training multi-turn RL
  post-training, Inference agentic edge replay), KV-cache offload (Storage kv_cache), and vector-database
  retrieval (Storage vector_database, Inference end-to-end RAG).
- Generative: decoder language models (lesson1 `llm_families` for Inference; the vision-language model), and
  image or video generators (diffusion), plus Storage checkpointing of LLMs.
- Predictive: everything else (vision, speech recognition, recommendation including DLRM v3, graph, language
  encoders such as BERT, translation models GNMT and Transformer, reinforcement learning for Go, Storage
  training-data workloads).

Sensitivities: (s1) Whisper counted generative (it decodes text); (s2) translation (Inference v0.5 NMT,
Training GNMT and Transformer) counted generative; (s3) DLRM v3 and DLRM-v4 HSTU counted generative; (s4) RAG
not counted stateful; (s5) Inference agentic edge not counted stateful. Each reports whether any entry round
moves.

## Era boundaries (data-derived)

- Generative era starts at the release date of the first Inference round with a Closed result of an LLM family
  (lesson1 `llm_first_entry`, recomputed here).
- Stateful era starts at the release date of the earliest round, in any suite, with a Closed result of a
  stateful workload (Endpoints: the first release with a multi-turn curve). The key lists every suite and the
  round in which its first stateful workload entered.

## Result counts

Closed division, reference implementations excluded, results counted as distinct corpus `RESULT_KEYS` per
suite (one system on one benchmark, scenario and accuracy target under one submission ID in one round).
Inference: all tracks (primary) and datacenter only. Training: the Tableau master export rows (corpus
deduplication; the historical export adds no unmatched row). Storage: all categories. Endpoints: curves per
release (no division field). For every suite and round the per-type counts must sum to corpus
`closed_results_by_lane_round`; the script fails otherwise.

## State per request (Q1)

Only values stated in a file in `data/raw` or held in an audited results key. Each value carries file and line
(checked present by the script) or the key it copies. No value is estimated; a quantity with no file is
recorded as not stated and dropped.

- Predictive: input size per sample in the Inference rules ingress table (numeric input size formula, in
  values; bytes need a data type the table leaves open), for the predictive models it lists; the Storage v0.5
  workload labels (bytes per training sample) as a second source on a different quantity.
- Generative: maximum input sequence length per sample (ingress table) and max_new_tokens (rules table) for
  each LLM the rules list, with its Inference entry round; the reference mean generation length where the rules
  state it.
- Stateful: Endpoints multi-turn sessions from audited keys only (assistant turns per session, context length
  at a turn, input over output per turn); and outside Endpoints the stated caps of the Training multi-turn
  rollout (maximum agent turns, benchmark context length) and the Edge Agentic replay table (conversations,
  generated turns, peak input length).

## Failure sentence

If a type, round or count cannot be computed from `data/raw` or an audited key, the cell is recorded as not
stated with the reason; no value is carried from earlier drafts.
