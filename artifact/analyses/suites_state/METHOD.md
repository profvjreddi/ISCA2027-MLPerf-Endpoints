# Suites and state per request: method

Run with `/usr/local/bin/python3` from each script's folder, or through `artifact/reproduce.sh` (stage 2c, after every unit this one reads). The pre-registration is `PREREG.md`; `analysis.py` asserts its SHA-256.

## Rule: generation = workload type, era = time

A workload's generation is its type, assigned once per benchmark from its definition (PREREG): stateful
(carries state across requests or turns, or stores serving state) > generative (LLMs, the vision-language
model, diffusion image and video generators, Storage checkpointing of LLMs) > predictive (everything else).
Eras are dated by the first round a type entered, derived from the data:

- Generative era: from Inference v3.1 (2023-09-11), the first round with a Closed LLM result (GPT-J); equal to
  lesson1 `llm_first_entry` (asserted).
- Stateful era: from Storage v3.0 (2026-09-01), the earliest round in any suite with a Closed stateful result.
  Stateful workloads entered all four suites in 2026: Storage v3.0 (KV cache, 20 results; vector database, 1),
  Inference v6.1 (2026-09-16; agentic edge 5, RAG 2), Endpoints v1.0 (2026-11 cohorts; 12 multi-turn curves),
  Training v6.1 (2026-11-11; multi-turn RL post-training, 29).

## Results (all measured from `data/raw` or copied from audited keys; see `results.json`)

| Key | What it holds |
|---|---|
| `closed_results_by_type` | Closed results per suite, round and type; each round sums to corpus `closed_results_by_lane_round` (asserted) |
| `entrants_by_suite` | every generative and stateful benchmark with entry round, results in that round, all-round results, public name |
| `first_entry_by_suite`, `era_boundaries` | first generative and stateful round, date and results per suite; era starts |
| `predictive_after_generative_era` | predictive results and share per round from v3.1 on (Inference 91.7% at v3.1 to 10.1% at v6.1; Training 92.3% to 8.0%) |
| `state_predictive` | Inference rules ingress table: input values per sample (ResNet-50 3x224x224 = 150,528; RetinaNet 1,920,000; 3D-UNet 32,944,795 average; BERT 3x384 = 1,152, max_seq_len 384; DLRM v3 98,368 bytes) |
| `storage_v05_sample_sizes` | Storage v0.5 labels: BERT 2.5 KB and 3D U-Net 146 MB per training sample (a different quantity: emulated training data) |
| `state_generative` | LLM max input tokens per sample (Llama 2 70B 1,024 to Llama 3.1 405B 20,000), max_new_tokens, reference tokens per sample; all caps except the reference lengths |
| `inference_llm_caps_by_entry` | max input and output caps of the Inference LLMs ordered by entry round |
| `state_stateful` | Endpoints sessions (copies of audited keys: 33.3 assistant turns per session; context at a turn, median of point medians, 51,671 DeepSeek-V4.1-Flash and 58,870 Qwen3.6-35B-A3B on 2 of 12 curves; ratio to the Llama 2 70B cap 50.5 and 57.5, to the largest Gen II cap 2.6 and 2.9); Training post-training README caps (30 agent turns, 65,536-token context); Edge Agentic replay (20 conversations, 1,007 generated turns, peak input about 23.5K); Storage KV-cache README (cache "grows with conversation length"; 200, 100, 70 users) |
| `sens_type_rules` | s1 Whisper generative, s3 DLRM v3/HSTU generative, s4 RAG not stateful, s5 agentic edge not stateful: no entry round moves. s2 translation generative: Inference and Training first generative move to v0.5. s4 and s5 together: Inference has no stateful workload |
| `not_stated` | quantities no file states (KV bytes per request, Gen I input bytes, GPT-J max input, context on 10 of 12 multi-turn curves, context growth within a session) |

## Caveats

- Input sizes per request are the rules' stated sizes (maxima for prompts and outputs), not measured
  distributions; the Gen III context is measured, but on 2 of 12 multi-turn curves only. A cap and a median are
  different statistics, so the 50x ratio to the Llama 2 70B cap understates the measured context over a typical
  prompt only if prompts are shorter than the cap, and it compares a cap with a median; prose should say "cap".
- By raw input size, predictive inputs are not smaller than generative prompts: a 3D-UNet sample is about
  33 million values and a BERT query 1,152. What grows across the generations is the state kept, not the input:
  none (predictive), the KV cache of one request (generative), conversation context carried across about
  33 turns (stateful). KV bytes are not stated in `data/raw`, so no byte value is given for state.
- The type of a benchmark is a judgment (PREREG list). The one judgment that moves a boundary is translation
  (s2): counting GNMT and Transformer as generative would start the generative type in 2018 to 2019. The era rule
  keys on LLMs, as the authors' guardrail (b) states.
- The Inference v6.1 agentic edge row is typed stateful from the Inference README ("recorded agentic-coding
  replay") and the Endpoints edge example README ("replays recorded multi-turn agentic-coding trajectories");
  that both describe the same replay is assumed from the matching text. RAG is typed stateful because it
  retrieves from a vector database; with neither (s4 and s5), Inference has no stateful entry.
- Storage results before v3.0 come from Tableau metric rows and v3.0 from the results repository; counts use the
  corpus result key, so they are comparable to corpus counts but not row counts.
- Endpoints curve counts are copied from corpus `ep_by_release` and session_workload `n_multiturn_curves`.
- An independent reviewer must still rerun it from the manifest.
