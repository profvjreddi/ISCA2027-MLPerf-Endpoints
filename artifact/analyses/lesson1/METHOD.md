# Lesson 1 method: model lifecycle and coverage

Script: `analysis.py` (reads `data/raw`, writes `results.json`). Run it with `/usr/local/bin/python3` from this folder. `results.json` holds a manifest with the SHA-256 of both raw inputs and of `analysis.py`, the library versions, and the run time. The folder is not a git repository, so the script hash identifies the code. Every number below is a key in `results.json`; the kind (count, derived, constructed) is stored with it.

## Inputs and filters

Inference numbers come from `data/raw/inference/mlperf_inference_all_14_rounds_public.csv.gz`. The analysis keeps rows with `division == 'closed'` and `track == 'datacenter'`, which gives 9,086 rows (`inf_cdc_rows`) across 13 rounds, v0.7 to v6.1. The 12 v5.0 rows tagged `datacenter,edge` are excluded, and v0.5 has no datacenter track. The 166 rows flagged `inferred` are included in the primary analysis. The sensitivity check below shows what changes without them. The column's origin is not documented in `data/raw` (neither the inference README nor the manifests describe it), so the paper attributes the flag only to the public results table, not to the submission checker. The rules (`inference_policies_inference_rules.adoc`, lines 330 to 342) define an inferred result only for edge scenario conversions, while all 166 flagged rows are v6.0 or v6.1 datacenter rows (46 of them under `vlm`).

Each row's `canonical_model` string maps to a model family through a list of regular expressions. Accuracy variants (99 and 99.9), the interactive variant of the 70B LLM, and spelling aliases (`resnet` and `resnet50`, `3d-u-net` and `3d-unet`) all fold into one family. In v6.1 two benchmarks appear under new names: `vlm` and `text-to-video`. In v6.0 they were `qwen3-vl-235b-a22b` and `wan-2.2-t2v-a14b`. The script checks that each pair carries the same `model_raw` string before it merges the pair (`alias_check_*`). The same test keeps the two v6.1 end-to-end benchmarks apart: `end-to-end-question-answering` carries `model_raw` `e2e-rag-qna` and `end-to-end-vector-database` carries `e2e-rag-db`, so they are two families ("Retrieval QA pipeline" and "Retrieval vector DB"), and the script stops if their `model_raw` sets ever overlap (`split_check_e2e`). Until 2026-11-21 they were merged into one family without a check; the split adds one family and changes only v6.1 coverage (families offered 10 to 11, mean coverage 0.355 to 0.326). No retired-family result changes, since both are v6.1-only with 1 submitter each. All 9,086 rows map to one of 23 families, and the script stops if any row is left unmapped.

Organizations are normalized by lowercasing, removing non-alphanumeric characters, and stripping one corporate suffix (inc, corp, ltd, llc, and similar). This is the same rule the corpus unit uses. No organization merge map is applied, so spelling variants that the suffix rule does not catch count as separate submitters.

## Submitter matrix (Fig. 2a cells)

Each cell is the number of distinct normalized organizations with at least one closed datacenter row for that family in that round (`submitters_matrix`). The scenario, accuracy target, and system make no difference: one row is enough. Rows of the figure are sorted by entry round and then by family id (`family_order`). Row labels are vendor-neutral descriptions (`family_labels`). A label carries a size, such as "70B" or "8x7B", only when that size appears in the family's raw `canonical_model` or `model_raw` strings, and the script checks this. The small 2023 LLM has no size in its raw strings, so its label is "Small LLM".

## Lifecycle quantities

For each family, the entry round is the first round with at least one submitter and the exit round is the last. A family counts as retired when it is absent from v6.1, the final round in the file. No family skips a round between entry and exit. Peak is the largest cell in the family's row. Final is the cell in its exit round. The ratio final/peak is computed unrounded and stored to six decimals (`lifecycle`).

- `retired_n` is 12 of 23 families.
- `retired_median_final_over_peak` is 0.757. It is the median of the 12 unrounded ratios. The full value, 0.757353, is given in the note field.
- `retired_final_ge10_n` is 9 of 12 families with at least 10 submitters in their exit round. Among those nine, the exit-round count ranges from 11 (`retired_final_ge10_min`) to 16 (`retired_final_ge10_max`).
- `retired_at_peak` lists four families whose exit round was also their peak: the large object detector (13), recommender v1 (12), the small LLM (16), and text-to-image (14).
- `retired_exceptions` lists the three families with fewer than 10 submitters at exit: the 8x7B MoE LLM (1 of a peak of 12), the 405B LLM (5 of 14), and recommender v2 (9 of 12).
- `retired_final_over_peak_sorted` lists the 12 retired families in ascending final/peak. The two lowest are the 8x7B MoE LLM (0.083) and the 405B LLM (0.357); the next is the object detector (0.579). The object detector's ratio is below 0.58, so the section names it as the next lowest (0.58 rounded, 11 submitters) rather than giving a bound. The section reports only the timing of the two LLMs' declines from `submitters_matrix` (the 8x7B MoE LLM fell from 12 to 8 in v5.1, when the reasoning and 8B LLMs entered; in v6.0, when the 120B MoE LLM and the 235B vision-language model entered, the 8x7B MoE LLM fell from 8 to 1 and the 405B LLM fell from 14 to 5, the 405B LLM's first fall; text-to-video and recommender v3 also entered in v6.0). It makes no causal claim: with two families and no task field, the data cannot show that newer models drew submitters away.
- Successor markers were removed on 2026-11-21. The raw files carry no task field, so a same-task successor relation cannot be derived from `data/raw`, and the exit-entry timing rule alone admits many unrelated pairs (see the audit probe). Whether retirements were replacements stays an open author question (memo Q1). `results.json` no longer has a `successor_pairs` key, and Fig. 2a draws no successor marks.

In Fig. 2a, a vermilion edge on the right of a cell marks a retired family's exit round. The number beside it is that family's final/peak, rounded to two decimals for display. The key for these marks sits directly below the heatmap's bottom row, inside panel a's area, so it cannot be read as belonging to panel b.

## Coverage (Fig. 2b)

These values are computed per round (`coverage_by_round`). Fig. 2b has two strips that share the round axis but not a value axis: the upper strip plots family counts on a 0 to 12 axis, and the lower strip plots mean coverage fraction on its own 0 to 1 axis. No twin axis is used, so no gridline implies an equivalence between families and coverage. A row under the round labels prints the number of submitters per round (`coverage_by_round[r]['submitters']`), the denominator of the mean and the median.

- **Families offered** (gray bars): the number of families with at least one submitter in the round.
- **Median families per submitter** (blue dots): for each submitter, the number of distinct families it ran in the round, then the median across submitters.
- **Mean coverage fraction** (vermilion line, lower strip): for each submitter, the families it ran divided by the families offered, then the mean across submitters.
- **Single-family submitters**: submitters that ran exactly one family.

**Cohort split** (`coverage_cohort_split`, one entry per round against the previous round): returning submitters are normalized organizations present in both rounds, entrants are present in the current round only, and leavers in the previous round only. The change in mean coverage splits exactly into `delta_leavers` (previous-round mean of returning submitters minus the previous-round mean), `delta_within` (returning submitters this round minus the same submitters last round), and `delta_entrants` (this round's mean minus the returning submitters' mean this round). For v5.1, families offered is 10 in both rounds; the 12 entrants average 0.200 and the 17 returning submitters fall from 0.653 to 0.565, so `delta_entrants` = -0.151 and `delta_within` = -0.088 of a total -0.239. For v6.0 the within term dominates: returning submitters fall from 0.505 to 0.378. Entrants are normalized organizations absent from the previous round, not first-time submitters. The split stores the entrant names (`entrants`) and the entrants with rows in any round before the previous one (`entrants_seen_before_prev`); for v5.1 that is 2 of the 12. Joint submissions count as their own organizations, so some entrants are joint names of returning companies. No merge map is applied, and the split has not been recomputed under one.

Through v5.0 the mean coverage fraction stays between 0.653 and 0.845. After v5.0 it is 0.414 (v5.1), 0.336 (v6.0), and 0.326 (v6.1). Median families per submitter is 7 in v4.0 to v5.0 and 3 in v5.1 to v6.1. Single-family submitters number 6, 5, and 8 in v5.1, v6.0, and v6.1.

## 24-month survival

A month is 365.25/12 = 30.4375 days. A family is followed for 24 months if its entry date falls at least 24 months before the v6.1 date. It counts as alive at 24 months if it is present in the first round dated on or after entry plus 24 months. Families split into two groups by entry year, 2022 or earlier against 2023 or later. The 2x2 table of alive and gone by group is tested with a two-sided Fisher exact test. For Inference, 6 of 7 early families are alive at 24 months against 1 of 5 late ones, p = 0.072 (`inf_surv24_*`). The difference is not significant at 0.05. The result does not change with calendar months or a 730-day threshold (`sens_surv24_month_convention`). Five families per arm is too few to settle the question.

**Exit convention.** The rule above dates a family's exit at its last round (it must be present in the first round on or after the due date). The half-life headline instead counts a workload as measured until the round after its last result. `inf_surv24_families_in_force` applies that convention: alive when the round after the family's last result is dated on or after entry plus 24 months, or the family is in the final round. Three families flip to alive (DLRM v2, SDXL, Mixtral), so by type (generations `turnover_24_months_by_type_in_force`) 7 of 8 predictive and 3 of 4 generative families are still measured, against 6 of 8 and 1 of 4 under last-round dating. GPT-J stays gone under both: its exit round, v5.1 (2025-09-09), falls one day before its due date. Calendar-month and 730-day due dates give the same flags (`sens_surv24_in_force_month_convention`).

## Training corroboration

Training numbers come from `data/raw/training/mlperf_training_all_versions.csv`. The script uses the MLCommons tableau export rows. It also keeps any historical-export row that does not match a tableau row on round, public_id, benchmark, and minutes (rounded to 0.001); none are unmatched, so 2,747 rows remain. Benchmark aliases `bert_1`/`bert_large` and `stable_diffusion_v2` are merged. Applying `division == 'closed'` leaves 2,715 rows. The lifecycle definitions match Inference, and the final round is Training v6.1.

- 17 of 24 families are retired.
- All 17 kept at least half their peak submitters in their exit round (`trn_retired_ge_half_peak_n`). The minimum ratio is 0.5.
- The median final/peak is 0.833.
- 24-month survival is 9 of 12 against 2 of 5, p = 0.28, also not significant.
- Excluding the "Reference" submitter changes none of these numbers (`sens_trn_excl_reference`).

## Sensitivity checks

- **Without inferred rows** (`sens_excl_inferred`, 8,920 rows): every v6.1 row under the `vlm` label is flagged inferred. The vision-language family therefore disappears from v6.1, which raises the retired count to 13 and the median final/peak to 0.765. The count of retired families with at least 10 final-round submitters stays at 9, and the survival test stays at p = 0.072. Post-v5.0 mean coverage changes by about 0.008 at most (`sens_excl_inferred.max_abs_cov_change_after_v5_0`; full value 0.008162 in v6.1, per-round values in `abs_cov_change_after_v5_0_full`).
- **Without the v6.0 to v6.1 alias** (`sens_no_alias`): the two renamed benchmarks would count as retired in v6.0. That gives 14 retired families, a median of 0.789, and 9 families with at least 10 final-round submitters. The `model_raw` check supports the alias.

## Governance statements

The raw results record a retirement only as a family's absence from later rounds. Neither the results nor `data/raw/inference/inference_policies_inference_rules.adoc` describe how a model is removed, so the section states the suite's choice of models as its process, not as a finding. Nothing in `data/raw` measures whether a model was stale, so the section makes no staleness claim, and it says retirement rested on the consortium's choice rather than that the consortium had to retire models.

The cohort split's ordering is a choice: `delta_entrants` is measured against this round's returning submitters, so the entrant term is computed after the within term. The section names the split once when it reports the v5.1 decomposition.

## LLM milestones and model names asks when LLMs entered datacenter Inference and when one first drew the most submitters. The raw files carry no model-type field, so the LLM set is a constructed classification (`llm_families`): the seven decoder-only text-generation families GPT-J, Llama 2 70B, Mixtral 8x7B, Llama 3.1 405B, DeepSeek-R1, Llama 3.1 8B, and GPT-OSS-120B. BERT (an encoder) and the vision-language family are left out. Counting the vision-language family as an LLM changes neither milestone (`sens_llm_incl_vlm`).

- `chatgpt_release_date` is 2022-11-30. It is an external date, cited to OpenAI's announcement page (bib entry), not read from `data/raw`; its kind is `cited`.
- `max_submitters_families_by_round` lists every family at each round's maximum submitter count. It exists because `max_submitters_one_family_by_round` keeps one family on a tie (pandas `idxmax`), and v2.0, v3.1, and v4.0 have ties (three, two, and three families). Text that names "the most-submitted family" for those rounds must use the tie-aware key.
- `llm_first_entry`: the first round with an LLM family is v3.1 (2023-09-11), where GPT-J entered with 11 submitters. That is the second Inference round after ChatGPT's release (v3.0 came between) and 9.36 months after it (days / 30.4375; 9 whole calendar months).
- `llm_first_most_submitted`: the first round in which LLM families alone hold the round's maximum is v4.1 (2024-08-28): Llama 2 70B had 15 Closed datacenter submitters against 14 for the runner-up, ResNet-50. That is 20.93 months after ChatGPT's release (20 whole calendar months) and 11.56 months after the first LLM entered. An LLM family led every round from v4.1 to v6.1 (`llm_led_every_round_since`): Llama 2 70B through v6.0 and GPT-OSS-120B in v6.1. In v4.0, Llama 2 70B's entry round, the maximum (15) was shared by BERT, ResNet-50, and RetinaNet.
- `family_public_names` gives each family's public model name for Fig. 2a. The script checks that every word of a name (split on spaces and hyphens, lowercased, non-alphanumerics dropped) occurs in that family's raw `canonical_model` or `model_raw` strings (`family_public_names_check`), so no name is typed beyond what the data say. The large object detector is "SSD-Large", the name the raw files use. `family_labels` (the vendor-neutral class labels) is kept unchanged for older uses.


## Fig. 2a lifelines

Fig. 2a is again the heatmap drawn by `plot_a_heatmap.py`, panel b by `plot_b_coverage.py`, and panel c
by `plot_c_halflife.py` from `artifact/analyses/halflife/results.json`. The lifeline note below is history.

Fig. 2a is now a lifeline chart drawn by `artifact/figures/fig02_lifecycle/plot_a_lifelines.py` from `family_order`, `family_public_names`, `lifecycle` (entry, exit, retired), `inf_rounds`, `inf_round_dates`, and `chatgpt_release_date`. The heatmap and half-life panel descriptions above are superseded for the paper; the half-life figure stays in the artifact (`fig_model_halflife.pdf`).

## Values not used

`results.json` stores a span in months for each family as bookkeeping, but the section does not use it. The memo bans the half-life trend and the claim that lifetimes halved.

## Caption requirements for Fig. 2

The caption must say that panel b's two strips have independent value axes (families counted on the upper strip, a 0 to 1 fraction on the lower strip), and that the bottom row gives submitters per round, with joint submissions counted as their own organizations. It must not describe successor marks; the figure has none.
