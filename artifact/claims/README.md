# Claims provenance

`provenance.yml` says, for every paragraph of the paper that prints a number or cites a source, how each printed number was arrived at. It is generated, never hand-edited.

## Files
- `build_claims_provenance.py`: the generator. It reads `sections/*.tex`, each paragraph's own `% source:` pointers, the `results.json` of the units they name, and each unit's `inputs.json` ledger. It types no value.
- `provenance.yml`: the output.
- `README.md`: this file.

## What a record holds
- `meta`: generator path and sha256, the matching rule, and counts (claims, numbers, how many matched in the paragraph's own pointers, how many only in the file's cited units, how many unmatched).
- `units`: for every analysis unit a claim uses, its `results.json` path and the sha256 of its results block (canonical JSON, stable across runs), the analysis script and its sha256, `METHOD.md`, and the raw input files with sha256 (from `inputs.json`, written by `artifact/repro/write_unit_inputs.py` from the reproduce file trace).
- `claims`: one entry per paragraph, with its file, line, text, the evidence pointers it names, its citations and source files, and one record per printed number: the printed token, the unit and key path of the matching value, the value, the transform applied (none, x100, x1000, /1000, (v-1)x100 or (1-v)x100 for printed percentages, or a checked lower bound for "more than" or "at least"), and the scope of the match (`paragraph` = found under the paragraph's own pointers; `file` = found only among the units the file cites; `none`).

## Matching rule
A printed value with d decimals matches when the transformed value is within 0.5 x 10^-d (stated rounding), the same tokenizer and rule as `artifact/verify/prose_numbers.py`. Exact matches across all of a paragraph's pointers are tried before any scaled transform; numbers that appear inside text fields or key names match only exactly. Integers 0 to 12 are recorded but flagged `non_discriminating`.

## How to verify a claim
1. Find the paragraph in `provenance.yml` by its id (`<section file>:p<n>`) or line.
2. For a number, open the named unit's `results.json` at the key path, apply the named transform, and round.
3. Rerun the unit: `/usr/local/bin/python3 artifact/analyses/<unit>/analysis.py`. The script and raw input hashes in `units` must match the files on disk.
4. For rules and reference-client facts, the `source_facts` unit quotes each number from a pinned repository file (cached under `artifact/sources/repo_cache/` with sha256). For cited web figures, the `impact` unit extracts each value from a saved quote with its URL and access date.

## Rebuild and check
`/usr/local/bin/python3 artifact/claims/build_claims_provenance.py --check` (run by `artifact/reproduce.sh`, stage 5). `--check` fails if any discriminating number has no match or matches only at file scope.
