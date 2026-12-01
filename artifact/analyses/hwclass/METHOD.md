# Method: hardware classes and diversity unit

Run order: `/usr/local/bin/python3 analysis.py`. The script reads only six files under `data/raw` and writes two files next to itself: `hwclass_map.csv` (the class map) and `results.json` (every number, with a manifest of input SHA-256 hashes, the script hash and the map hash). It is a check run by the producer, not an independent verification. `work/` holds scratch scripts used to inspect strings while the rules were written. They feed nothing.

Every record in `results.json` has a `kind`. `count` means rows, results or distinct strings counted after the class map is applied. `derived` means computed from counts, with a `formula` field. `constructed` means the record reports properties of the authors' mapping. `declared` means a value stated by a raw file, such as a round label. Records that mix kinds list them per field in `field_kinds`. `results.json` holds no vendor or product names. The map CSV is an internal working file, and it contains names.

## Inputs and universe

The suites are Inference (`inference/mlperf_inference_all_14_rounds_public.csv.gz`), Training (`training/mlperf_training_all_versions.csv`), HPC (`hpc/mlperf_hpc_all_versions.csv`), Mobile (`mobile/mlperf_mobile_public.csv`), Tiny (`tiny/mlperf_tiny_public.csv`) and Automotive (`automotive_and_algoperf/mlperf_automotive_v0.5.csv`). The universe of rows is the corpus unit's diversity universe:

- all divisions;
- Training deduplicated with the corpus rule (Tableau rows plus the HPCA-2025 export rows whose key (round, public_id, mapped benchmark, minutes to 3 dp) is not already in Tableau), with the `Reference` submitter removed;
- Closed rows whose Organization names a reference implementation removed from Mobile and Tiny.

Storage, AlgoPerf, Endpoints and Client are out of scope. Storage simulates its accelerators, AlgoPerf has no hardware field, and Endpoints and Client record no accelerator class. `hardware_specs/` was checked and not used. Its files cover specific cards for energy and spec comparisons and carry no class field for the corpus strings.

## The hardware string of a row

Columns used:

| Suite | Accelerator column | Host column |
|---|---|---|
| Inference | `accelerator` | `host_cpu` |
| Training | `accelerator` | `host_processor` |
| HPC | `accelerator` | `host_processor` |
| Mobile | `accelerator_model_name` | `host_processor_model_name` |
| Tiny | `accelerator_model_name` | `host_processor_model_name` |
| Automotive | `Accelerator` | `Processor` |

A value is missing when it is empty or one of `na`, `n/a`, `none`, `null`, `nan`, `-`, `--`, `0`, after stripping whitespace (corpus `clean_str`).

- A row that declares an accelerator takes its accelerator string (`field = accelerator`).
- A row with no accelerator but a host processor takes the host string (`field = host`). These are CPU-only systems in Inference, Training, HPC and Automotive, and microcontroller boards in Tiny.
- A row with neither is class `other/unknown`: hardware not recorded.

The map key is corpus `norm_l1`: lowercase, `(r)` and `(tm)` removed, non-ASCII removed, letters and digits only. The rules match on a readable form of the same string (lowercase ASCII, whitespace collapsed).

## The class map (constructed)

There are seven classes:

- **GPU**
- **ASIC**: a custom accelerator, including TPU-like parts
- **FPGA**
- **NPU/DSP**: neural or signal-processing units of mobile and edge SoCs and MCUs
- **CPU-only**
- **microcontroller**: Tiny MCU-class cores
- **other/unknown**

`RULES` in `analysis.py` is an ordered list of regular expressions, each tagged with a field. The first match wins. Every one of the 388 distinct strings (269 accelerator, 119 host) matched a rule (`map_unmatched = 0`). Each map row records:

- `class`
- `basis`: the keyword or product family that justifies the class
- `confidence`: high, medium or low, an author judgment
- `evidence`: the kind of support, listed below
- `field`
- `example_raw`: the first raw spelling seen
- `suites`: rows per suite
- `rows`: rows in total
- `kind = constructed`

Evidence kinds, from strongest to weakest:

- `in_string`: the string names its class (`gpu`, `graphics`, `fpga`, `npu`, `dsp`, `signal processor`, `tpu`, `cpu`, or the host marker `[GPU]`).
- `system_name` (the FPGA-prototype rule): every row of an accelerator string runs on an FPGA, either because every system name contains `fpga` or because every system name is an FPGA development board (`FPGA_BOARD` in `analysis.py`). This check is in code. It overrides an ASIC, NPU/DSP or unknown assignment. It affects two strings: a prototype listed under an ASIC product name (system name says `fpga`, high), and a Tiny neural-unit string whose every row runs on an FPGA development board (4 Closed Tiny results, moved from NPU/DSP to FPGA, medium). When the string is an ISA extension of a core prototyped on an FPGA board (two Tiny strings), the class stays microcontroller, the confidence drops to low, and the basis says so.
- `corpus_cooccurrence`: a `documented_family` assignment whose part token also appears in another corpus string that names the same class. For example, a bare part number that appears elsewhere next to the word `gpu`. Part tokens are tokens of three or more characters that contain a digit. Memory, power, clock and size tokens are dropped.
- `documented_family`: a widely documented product family with no in-data keyword, such as Alveo, Zynq, Instinct, Gaudi, Hexagon or Cortex-M.
- `declared_fields`: the row declares a host processor and no accelerator, so the system is CPU-only as recorded.
- `submitter_context`: one string. A submitter's bare product string in v1.0 to v2.0 is assigned FPGA because the same submitter's v0.7 string is the `-FPGA` variant and its ASIC part carries a different model name from v3.0. Confidence low.
- `isa_extension`: two Tiny strings name a RISC-V ISA extension, not a separate unit. They are classed microcontroller.

Judgment calls a reader should know:

- Mobile unit lists such as `NPU; CPU; GPU` are NPU/DSP: the NPU is listed first, and these are phone SoCs.
- A string naming a Hexagon DSP and an Adreno GPU is NPU/DSP.
- A mobile `APU` string is NPU/DSP (medium).
- Embedded SoC modules (Jetson, Xavier, Orin, Thor) are GPU at medium confidence, because their AI engine in these systems is the integrated GPU. The modules also carry DLA units.
- A discrete edge inference chip on a card or USB stick is ASIC, not NPU/DSP. NPU/DSP is kept for units inside an SoC or MCU.
- Tiny hosts that are 64-bit application-class cores (a Raspberry Pi SoC, RV64GC cores, AX45MP/AX46MPV, C906) are CPU-only (medium), not microcontroller.
- A bare `RISC-V` Tiny host is microcontroller (low).
- One host string that marks its integrated GPU (`[GPU]`) on a row with no discrete accelerator is GPU (medium).
- A mobile accelerator field that names only a CPU is CPU-only.
- Strings that list two GPU families, or one GPU from each of two vendors, are GPU.
- One Open Inference string (`NPU 3.0`, 3 rows, edge track, v3.0) sits on a system whose name says cloud server, but whose host string names an edge SoC with an on-die NPU. It stays NPU/DSP, because NPU/DSP is the class for units inside an SoC, at medium confidence with the judgment noted in its basis (`JUDGMENT` in `analysis.py`). Reclassifying it as ASIC would move 3 Open Inference results and no Closed result.

Map summary: high 350, medium 34, low 4 strings (`map_confidence`). Rows resting on low-confidence strings: 6 in Inference and 11 in Tiny (`rows_on_low_confidence_strings`).

## Results and rounds

A result is a distinct corpus `RESULT_KEYS` tuple per suite, the same unit as the corpus `results_by_suite_division`:

| Suite | Key |
|---|---|
| Inference | release, track, public_id, system_name, model_raw, scenario, accuracy |
| Training | round, public_id, system, canonical_benchmark |
| HPC | round, public_id, system, benchmark, scaling_mode (from `units`) |
| Mobile | version, Public ID, SystemName, Model, Scenario |
| Tiny | version, Public ID, SystemName, Model |
| Automotive | one row (no key) |

A result's class is the class of its first row. All rows of a key share one hardware string.

Closed means `division`, `Division` or `Category` equals `closed`. Inference datacenter means track `datacenter`. Edge means a track containing `edge`, which includes the rows tagged `datacenter,edge`, as in the corpus unit. Rounds are ordered by `release_date` for Inference, Training and HPC, and by version number for Mobile and Tiny.

Records:

- `results_per_class_per_suite_closed` and `results_per_class_per_suite_all_divisions`: results per class per suite. Each carries `N` per suite.
- `results_share_per_class_per_suite_closed`: shares to 3 decimal places. A share that rounds to 0.0 is a nonzero count; read the count.
- `results_per_class_inference_all_divisions_excl_open_bulk4`: Inference without the Open rows of the four bulk Open submitters (corpus `inf_open_bulk4_rows`). Those submitters supply most of the 49,458 CPU-only Inference results in all divisions.
- `closed_results_per_class_per_round` and `closed_distinct_classes_per_round`: class counts per round. The second counts known classes only.
- `classes_present_by_suite`, `classes_present_by_suite_closed` and `suites_per_class`: which classes appear in which suites.

## Distinct accelerators per class

`distinct_accelerator_strings_per_class` counts distinct accelerator strings, not chips, at two normalizations:

- `l1`, the map key, is an upper bound. SKU, memory, power-cap and partition variants stay apart.
- `l2` is corpus `acc_l2`. It also drops memory sizes, wattage, clocks, form-factor words and company words, so most variants of one part merge.

A string that names several units, or two GPU families, counts once. The host strings of CPU-only rows are counted separately in `distinct_host_strings_per_class_cpu_only_rows`.

## Concentration (Closed datacenter Inference)

For each round with Closed datacenter results (v0.7 to v6.1; v0.5 has no datacenter rows), `concentration_closed_dc_inference_by_round` reports:

- `largest_class_share`: the largest class's results divided by `N_results`.
- `largest_vendor_share`: the largest vendor's results divided by `N_results`.
- `hhi_class` and `hhi_vendor_attributed`: sums of squared shares, computed over classes and over attributed single-vendor buckets.
- `N_systems` and the `*_by_system` shares: the same shares when each distinct (normalized submitter, normalized system name) counts once. This is a sensitivity check against submitters that post many results per system.

Vendor attribution is constructed with the corpus `div_accelerator_vendors` method. A string is credited to a vendor when it contains the company name, or a product-line word that co-occurs with that company name in some accelerator string of the corpus. Two acquired companies are merged into their acquirers. CPU-only results are credited by host-string patterns (`HOST_VENDOR`). Strings with no match are `unattributed`. Strings that credit two vendors are `multi`. Both stay in `N_results`, so `largest_vendor_share` is a lower bound. Vendor identity is never written. `concentration_same_top_vendor_every_round` says only whether the largest vendor bucket was the same in every round.

## Span

`span_accelerator_count_by_suite_class` uses the corpus `div_accelerators_per_system` fields, with values greater than 0, over all divisions:

- Inference: `total_accelerators`.
- Training: `accelerator_count`, falling back to `accelerators_per_node` only on rows with no `nodes` value.
- HPC: `accelerators_per_node`, **assumed** to hold the system total. The HPC file's `accelerator_count` and `nodes` columns are empty on every row, so no raw column confirms this; the corpus unit makes the same assumption. The record labels it (`assumptions.hpc_accelerators_per_node_is_system_total.kind = assumed`).
- Automotive: `a#`.

Mobile and Tiny list one accelerator on every row and are left out. `span_largest_system` reports the maximum and its class, suite and round. The maximum (11,616 accelerators, GPU, Training, Closed) appears on two rows, one in v4.0 and one in v4.1 (`rounds_at_max`), so it is one system size reported in two rounds, not a single-round peak. `span_smallest_systems` reports the microcontroller-class Tiny results. No size or power field is common to all suites, so "smallest" is a class statement, not a measured quantity. `span_nodes_max_by_suite` reports the maximum of the `nodes` column. HPC `nodes` is empty in the raw file, so its value is null.

## Sensitivities and caveats

- **Declared fields, not inspection.** The class follows what the submitter wrote. 70 Closed Inference results classed CPU-only (of 952) carry a system name that names an accelerator product, most often an embedded GPU module, in rounds v0.7 to v3.1. The fields declare no accelerator for them, so they may be CPU runs on an accelerator board (`sens_closed_cpu_only_with_accelerator_in_system_name`). They stay CPU-only by default.
- **Unrecorded hardware.** Training v0.5 (47 Closed results after deduplication) has no accelerator or host string, so it is `other/unknown`. Classifying those results from the system name with `SYS_RULES` gives GPU 28, ASIC 11 and CPU-only 8 (`sens_unrecorded_hardware_closed_by_system_name`, constructed). Training v0.5 therefore shows 0 known classes in `closed_distinct_classes_per_round`.
- **Inference v0.5** public rows are incomplete and edge-only (corpus note). Its per-round class counts describe what was published, not the whole round.
- **Small cells.** Automotive has 2 Closed results (9 rows in all), HPC has 102 Closed results, and the Closed Inference NPU/DSP cell holds 6 results from 1 submitter, 1 system and 1 round (v3.1; `inference_closed_npu_dsp_cell`). That cell describes one submission, not a class trend. Shares in cells this small should be quoted as counts.
- **Per-class counts rest on a constructed classification.** Every per-class record is `kind = count` because results were counted, but each result's class comes from the author-built map. Each such record carries a `note` saying so. Reclassifying a string moves its results between classes; the FPGA-prototype change above moved 4 Closed Tiny results from NPU/DSP to FPGA (Tiny Closed: FPGA 12, NPU/DSP 99).
- **Class labels on edge parts are judgment calls.** Moving the embedded GPU modules to NPU/DSP, or the discrete edge chips to NPU/DSP, would shift edge-lane counts. The affected strings are flagged medium in the map. Any paper claim about edge class mix should be tested against those flags.
- **Vendor attribution is lower-bound and constructed.** No raw column records a vendor.
