# Printed numbers come from code

Every data-derived number in the paper's prose, captions, and abstract is written in the LaTeX source as
`\val{key}`, never as typed digits. The value behind each key is read from the analysis that computes it, so
a number in the PDF cannot drift from the code.

```
artifact/analyses/<unit>/results.json   computed by analysis.py from data/raw (or artifact/sources)
        |
artifact/numbers/registry.yml           one entry per number: key, unit, path, format, what
        |  build_numbers.py
artifact/numbers/numbers.tex            generated; one \defval{key}{text} line per number
        |  \input by main.tex
\val{key} in sections/*.tex             prints the text
```

## Reading `\val{key}` in the source

`\val{corpus-results}` prints `67,774`. To see where a number comes from, find its key in `registry.yml`: the
entry names the unit (`artifact/analyses/<unit>/`), the path inside that unit's `results.json`, the format, and
a one-line description. `numbers.tex` repeats the unit and path for each key, with the unrounded value, e.g.

```
\defval{corpus-results}{67{,}774}% corpus: corpus_results_total.value.all_divisions = 67774
```

A path starts at the `results` block of the file: `corpus_results_total.value.all_divisions` is
`results["corpus_results_total"]["value"]["all_divisions"]`. Some printed counts sit beside `value` (a
denominator `N`), so paths name `value` explicitly. `[3]` is a list index and `["v5.1"]` a field name that
holds a dot or spaces. A paragraph's `% source:` comments still name the units and keys behind it.

`\val` and `\defval` are defined in the preamble of `main.tex`. An unknown key stops the LaTeX build with an
error that names it.

## Adding or changing a number

1. Write `\val{new-key}` in the text.
2. Add an entry to `registry.yml` at its place in paper order (`key`, `unit`, `path`, `format`, `what`). If the
   value is an aggregate the analysis does not store (a minimum over curves, say), add it to that unit's
   `analysis.py` and rerun it rather than computing it here.
3. Run `/usr/local/bin/python3 artifact/numbers/build_numbers.py`, or the whole `artifact/reproduce.sh`, which
   runs it after the analyses and before the prose check and the LaTeX build.

`build_numbers.py` exits 1 with a message naming the key on a duplicate key, a malformed key, a missing unit
or path, or a value that is not a number. It writes `numbers.tex` and nothing else. `verify/prose_numbers.py`
counts every `\val{key}` (the `macros` tally) and fails on a key that `numbers.tex` does not define;
`claims/build_claims_provenance.py` records each macro with its registry unit, path, value, and format.

There are no `compute:` entries: every printed value is a stored number in some `results.json`.

## What is deliberately not a macro

- **Generated tables.** Tables I and III (`artifact/tables/tab02_endpoints`, `tab01_generations`) are written
  by their `table.py` from `results.json`, so their digits already come from code; they are left as generated.
  Table II (`tab04_related`) is hand-written and prints no data.
- **Labels, not quantities.** Section, figure, and table numbers; citation keys; release labels (v5.1, v1.0,
  2026-11-C0); model names and sizes (Llama 2 70B, Llama 3.1 405B, Mixtral 8x7B, ResNet-50, 3D-UNet);
  nomenclature (Tier 3, P90, 4-bit, HBM3e, Gen II, Lessons 2 to 4).
- **Years and dates used as identifiers** ("since 2019", "June 26, 2026"). The two years that are themselves
  sourced facts with their own keys, TPC-C's approval (1992) and the first TOP500 list (1993), are macros.
- **Spelled-out words.** "two to two and a half years", "about nine years", "six submitters", "Nine of the
  13", "Sixteen of the 119", "exactly four times" stay words. They are rounded wording of a key that the
  paragraph's `% source:` line names.
- **Preset analysis parameters** that no `results.json` stores as their own number: the 100 tok/s per-user
  read-off target (Fig. 7 caption, Sec. V-A; `READ_AT` in the Fig. 7 script and `targets_tok_s_user` in
  interactivity), the 24-month turnover horizon (Sec. III-A), the 72-accelerator size threshold and the
  72-accelerator tray-rack rule (Sec. III-C and its footnote), and the 95% confidence level (Sec. III-A).
- **Definitions.** "so 1.00 means it retired at its peak" (Fig. 2 caption) explains the scale of a ratio.
- **Layout values** (font sizes in `\figpanelhead`, figure widths) and anything inside a `%` comment.

## Left typed because one printed number stands for two keys

- `sections/sec3_lesson1.tex:118`, "either alternative count ... gives 24~months": the 3D-UNet split
  (`halflife` `inf_datacenter_summary.value.sensitivity.split_3dunet_dataset.halflife_snapshot_months`,
  24.15) and dating each exit at its last round (`inf_datacenter_summary.value.halflife_snapshot_last_measured_months`,
  23.66) both round to 24. Pointing the token at either key alone would hide the other.

## Choices to know about

- "about 1.8 times" (abstract, Sec. I, Fig. 7 caption, Sec. VI) is `gen-peak-ratio-min-1d`, the lowest peak
  ratio of the three system-generation pairs (1.83) at one decimal; the median (1.83) gives the same text, the
  highest (1.88) does not. Sec. V-B prints the full range, 1.83 to 1.88.
- "about 1.7" (`gen-kw-ratio`) and "about 1.1" (`gen-per-kw-peak-ratio-min`) in Sec. V-B print the lowest pair;
  all three pairs round to the same text.
- added the stored aggregates these keys read, each commented "for artifact/numbers":
  `interactivity` `gen_pairs_range`, `frac_peak_range_by_model`, `official_dataset_hash_curves`;
  `lesson1` `after_v5_0_ranges`; `lesson2` `rules_v61_dc_accuracy_targets_pct`; `endpoints`
  `curves_with_stated_kw`; `findings-curves` `e2_figb_curve_steps`. No existing key changed.

## How the PDF was checked

The conversion changed no printed character. Before it, `pdftotext main.pdf` and `pdftotext -layout main.pdf`
of the commit it started from (a90501a) were saved. After each section file was converted, the PDF was
rebuilt with `latexmk -pdf main.tex` and both text extractions were compared with `diff` against those
baselines; every comparison was empty, as was the final one after `artifact/reproduce.sh`.
