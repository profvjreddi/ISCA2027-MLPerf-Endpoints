#!/usr/bin/env python3
"""Write artifact/analyses/<unit>/inputs.json for every analysis unit, from the reproduce.sh file trace.

The trace (artifact/repro/trace/sitecustomize.py) records, for every Python process, each file it
opened and the script that process ran. For each artifact/analyses/<unit>/analysis.py this script
collects the lines of that script and writes a ledger next to it:

    raw_inputs       every data/raw file the analysis opened for reading, with its sha256
    artifact_inputs  every other file under the paper folder it read (another unit's results.json or
                     code, a class map), with its sha256
    outputs          every file it wrote (results.json and any side file), with its sha256
    script_sha256    sha256 of analysis.py

The ledger holds paths and hashes only. Its raw_inputs part repeats exactly across runs whose raw
data is unchanged; the sha256 of results.json files (in outputs, and in artifact_inputs for units
that read another unit) changes on every run, because each results.json records its own run time.
artifact/common/provenance.py reads these ledgers to list the raw inputs behind each figure and
table, and artifact/verify/check_provenance.py re-hashes them.

Run: called by artifact/reproduce.sh after the analysis stage; not meant to be run by hand.
    python3 artifact/repro/write_unit_inputs.py --trace <trace.tsv>
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANALYSES = os.path.join(ROOT, "artifact", "analyses")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", required=True)
    a = ap.parse_args()
    by_script = {}
    with open(a.trace, encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 3:
                continue
            kind, path, script = parts
            by_script.setdefault(script, set()).add((kind, path))
    missing = []
    for unit in sorted(os.listdir(ANALYSES)):
        script = "artifact/analyses/%s/analysis.py" % unit
        if not os.path.isfile(os.path.join(ROOT, script)):
            continue
        lines = by_script.get(script)
        if not lines:
            missing.append(unit)
            continue
        writes = {p for k, p in lines if k == "W"}
        reads = {p for k, p in lines if k == "R"} - writes - {script}
        ledger = {
            "unit": unit,
            "script": script,
            "script_sha256": sha256(os.path.join(ROOT, script)),
            "written_by": "artifact/repro/write_unit_inputs.py from the artifact/reproduce.sh file trace",
            "raw_inputs": {p: sha256(os.path.join(ROOT, p)) for p in sorted(reads)
                           if p.startswith("data/raw/") and os.path.isfile(os.path.join(ROOT, p))},
            "artifact_inputs": {p: sha256(os.path.join(ROOT, p)) for p in sorted(reads)
                                if not p.startswith("data/raw/") and os.path.isfile(os.path.join(ROOT, p))},
            "outputs": {p: sha256(os.path.join(ROOT, p)) for p in sorted(writes)
                        if os.path.isfile(os.path.join(ROOT, p))},
        }
        with open(os.path.join(ANALYSES, unit, "inputs.json"), "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, indent=1)
            fh.write("\n")
        print("  %-22s raw %4d  artifact %2d  outputs %d" % (unit, len(ledger["raw_inputs"]),
                                                               len(ledger["artifact_inputs"]), len(ledger["outputs"])))
    if missing:
        print("ERROR: no trace lines for analysis.py of: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
