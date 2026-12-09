# Method: did multi-node Inference results deliver more per accelerator than single-node ones?

`analysis.py` reads only `data/raw` and writes every number below to `results.json` (key names in brackets). It uses
the Python standard library only. Nothing is sampled, so there are no seeds. Section III-C (Lesson 3) prints the
primary-series numbers.

## Question

Inference accepted multi-node submissions from v4.1. If a multi-node result simply replicates a single-node
deployment across nodes (data parallelism), each accelerator delivers what it delivers in one node, and throughput
per accelerator matches the same submitter's single-node result. If the multi-node system does something one node
cannot, such as serving one model across a larger scale-up domain more efficiently, throughput per accelerator can
rise above it.

## Inputs and filters

`inference/mlperf_inference_all_14_rounds_public.csv.gz`, rows with `division == 'closed'` and
`track == 'datacenter'` exactly (as in `lesson3`), `total_accelerators >= 1`, a positive numeric `result`, and
scenario Offline, Server or Interactive. Rows flagged `inferred` (results the submitter derived from another
scenario) are left out of the primary series and kept in a sensitivity series whose keys start with `withinf_`.

## Pairing

A pairing key is (release, organization, accelerator, canonical_model, scenario, unit), using the raw strings.
The single-node reference for a key is the best `result / total_accelerators` among its rows with `nodes == 1`.
Each multi-node row (`nodes > 1`) whose key has a reference gives one ratio:

    ratio = (result / total_accelerators) / best single-node (result / total_accelerators)

A row counts as a tray system when its accelerator or system name matches `GB200|GB300|VR200`, the pattern
`lesson3` uses. For those products `nodes` counts compute trays, so the single-node reference is one tray.

## Results (primary series)

- Multi-node rows: 184 [`multinode_rows`]. Rows with a same-key single-node reference: 20, from 5 submitters
  [`pairs_n`, `submitters`].
- Ratio: median 0.997, quartiles 0.968 and 1.002, range 0.672 to 1.085 [`ratio_summary`]. 19 of 20 lie within
  0.9 to 1.1 [`within_10pct`], and none exceeds 1.1 [`above_1_10`].
- Tray systems: 6 pairs, median 1.008. Network-linked systems: 14 pairs, median 0.972 [`ratio_by_system_kind`].
- By model: Llama 2 70B (both accuracy targets) and GPT-OSS-120B near 1; the two DeepSeek-R1 pairs lower (median
  0.82) [`ratio_by_model`]. Every pair is listed in [`pairs`].

## Sensitivity (inferred rows kept)

229 multi-node rows, 29 pairs from 7 submitters, median 0.997, 25 of 29 within 0.9 to 1.1. Two pairs exceed 1.1,
both in v6.1 and both inferred-row workloads that the primary series leaves out: a text-to-video Offline result on
a 72-accelerator tray rack (1.61) and a VLM Interactive result on four trays (2.49) [`withinf_*`].

## Caveats

- Only 20 of 184 multi-node rows have a same-key single-node row, so the result describes the submitters who
  published both, not every multi-node result.
- A ratio near 1 is consistent with data-parallel replication but does not prove it: software, host and settings
  can differ between the two results, and the record does not say how a multi-node system partitioned the model.
- Organization strings are used as written, so a joint submission does not pair with either partner's results.
