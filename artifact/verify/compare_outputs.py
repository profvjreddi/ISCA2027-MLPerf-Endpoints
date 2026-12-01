#!/usr/bin/env python3
"""Compare the outputs of this reproduce.sh run with the outputs it moved aside before rebuilding.

artifact/reproduce.sh moves every generated output to <work>/previous/<same relative path> before it
rebuilds (stage 1), then calls this script at the end with --reference <work>/previous. For every file
present in the reference it compares the rebuilt file:

  results.json              the "results" block (the whole file when there is none), by value, leaving
                            out the top-level "manifest" / "_manifest" entries some units keep inside
                            that block (run time, script hash); a manifest-only difference is listed
                            as metadata, not as a change
  inputs.json (ledgers)     raw_inputs by value (path and sha256) and the lists of artifact_inputs and
                            outputs by path; their sha256 values are those of results.json files, which
                            embed their run time, so a hash-only difference there is listed as metadata
  other .json               by value; a difference only in run metadata keys (run_utc, generated_utc,
                            script_sha256) is listed as metadata; paths compare by value
  main.pdf                  the text (pdftotext -layout); a byte difference alone is listed as metadata
  provenance.yml            skipped (holds its own run time; check_provenance.py re-checks it)
  everything else           byte for byte (figure pdf/png/svg, table .tex, csv, .out)

A missing rebuilt file or any difference fails (exit 1), so an unintended change in a figure, table,
or result cannot pass unnoticed. After an intended change, rerun with --accept-changes (reproduce.sh
passes it through) and review the listed differences.

Run: python3 artifact/verify/compare_outputs.py --reference DIR [--accept-changes] [--json OUT]
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Run metadata only: times and the script hash. Paths are not excepted: every output stores paths
# relative to the paper folder (or data/raw), so they compare by value like any other field.
DROP_KEYS = {"run_utc", "generated_utc", "script_sha256"}


def strip_times(x):
    if isinstance(x, dict):
        return {k: strip_times(v) for k, v in x.items() if k not in DROP_KEYS}
    if isinstance(x, list):
        return [strip_times(v) for v in x]
    return x


def results_block(path):
    d = json.load(open(path))
    b = d.get("results", d) if isinstance(d, dict) else d
    meta = {k: b[k] for k in ("manifest", "_manifest") if isinstance(b, dict) and k in b}
    if isinstance(b, dict):
        b = {k: v for k, v in b.items() if k not in ("manifest", "_manifest")}
    return b, meta


def pdftext(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True)
    ap.add_argument("--accept-changes", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    ref_root = os.path.abspath(a.reference)
    report = {"identical": [], "changed": [], "missing": [], "metadata_only": [], "skipped": []}
    for dirpath, _, files in os.walk(ref_root):
        for fn in sorted(files):
            ref = os.path.join(dirpath, fn)
            rel = os.path.relpath(ref, ref_root)
            cur = os.path.join(ROOT, rel)
            if fn == "provenance.yml":
                report["skipped"].append(rel)
                continue
            if not os.path.exists(cur):
                report["missing"].append(rel)
                continue
            if fn == "results.json":
                (rb, rm), (cb, cm) = results_block(ref), results_block(cur)
                if rb != cb:
                    report["changed"].append(rel)
                elif rm != cm or open(ref, "rb").read() != open(cur, "rb").read():
                    report["metadata_only"].append(rel)
                else:
                    report["identical"].append(rel)
            elif fn == "inputs.json":
                rj, cj = json.load(open(ref)), json.load(open(cur))
                key = lambda d: (d.get("raw_inputs"), sorted(d.get("artifact_inputs", {})), sorted(d.get("outputs", {})))
                if key(rj) != key(cj):
                    report["changed"].append(rel)
                else:
                    report["identical" if rj == cj else "metadata_only"].append(rel)
            elif fn.endswith(".json"):
                rj, cj = json.load(open(ref)), json.load(open(cur))
                if strip_times(rj) != strip_times(cj):
                    report["changed"].append(rel)
                else:
                    report["identical" if rj == cj else "metadata_only"].append(rel)
            elif rel == "main.pdf":
                if pdftext(ref) != pdftext(cur):
                    report["changed"].append(rel)
                elif open(ref, "rb").read() != open(cur, "rb").read():
                    report["metadata_only"].append(rel)
                else:
                    report["identical"].append(rel)
            else:
                same = open(ref, "rb").read() == open(cur, "rb").read()
                report["identical" if same else "changed"].append(rel)
    for k in ("identical", "metadata_only", "skipped", "changed", "missing"):
        print("%-14s %d" % (k, len(report[k])))
    for k in ("metadata_only", "changed", "missing"):
        for rel in report[k]:
            print("  %s: %s" % (k, rel))
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(report, fh, indent=1)
    if report["changed"] or report["missing"]:
        if a.accept_changes:
            print("differences accepted (--accept-changes); review the list above")
            return 0
        print("OUTPUT DRIFT: rebuilt outputs differ from the previous ones (rerun with --accept-changes "
              "after reviewing an intended change)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
