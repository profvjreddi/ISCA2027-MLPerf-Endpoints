#!/usr/bin/env python3
"""Re-check every provenance record in the artifact against the files on disk.

Checks, for each artifact/figures/<fig>/provenance.yml and artifact/tables/<tab>/provenance.yml:
  - the file exists for every figure and generated table folder and holds one record per script in
    that folder;
  - each record's `drift` list is empty (the writer found no mismatch when it ran);
  - the sha256 of the script, of every results.json read, of every raw input, and of every output
    equals the file on disk now;
and, for each artifact/analyses/<unit>/inputs.json ledger, that every raw input, artifact input, and
output it lists still has the recorded sha256.

A difference means a file changed after its provenance was written (provenance drift): rerun
artifact/reproduce.sh. Exits 1 on any difference or missing record, 0 otherwise. Reads hashes only.

Run from the paper folder: python3 artifact/verify/check_provenance.py
"""
import glob
import hashlib
import json
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HAND_WRITTEN = {"artifact/tables/tab04_related"}  # hand-written table: README.md + SOURCES.md, no script
_cache = {}


def sha256(rel):
    if rel not in _cache:
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            _cache[rel] = None
        else:
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            _cache[rel] = h.hexdigest()
    return _cache[rel]


def main():
    bad = []
    folders = sorted(glob.glob(os.path.join(ROOT, "artifact", "figures", "*"))) + \
        sorted(glob.glob(os.path.join(ROOT, "artifact", "tables", "*")))
    n_files = 0
    for f in folders:
        rel_f = os.path.relpath(f, ROOT)
        if rel_f in HAND_WRITTEN:
            continue
        yp = os.path.join(f, "provenance.yml")
        if not os.path.isfile(yp):
            bad.append("%s: no provenance.yml" % rel_f)
            continue
        doc = yaml.safe_load(open(yp))
        records = doc.get("records") or []
        if not records:
            bad.append("%s: provenance.yml has no records" % rel_f)
        scripts_here = sorted(os.path.relpath(s, ROOT) for s in glob.glob(os.path.join(f, "*.py")))
        recorded = sorted(r["script"]["path"] for r in records)
        if recorded != scripts_here:
            bad.append("%s: records %s do not match the scripts in the folder %s" % (rel_f, recorded, scripts_here))
        for rec in records:
            for d in rec.get("drift") or []:
                bad.append("%s: drift recorded at write time: %s" % (rel_f, d))
            checks = [(rec["script"]["path"], rec["script"]["sha256"])]
            checks += [(r["path"], r["sha256"]) for r in rec.get("results_read", [])]
            checks += [(r["path"], r["sha256"]) for r in rec.get("raw_inputs", [])]
            checks += [(o["path"], o["sha256"]) for o in rec.get("outputs", [])]
            if not rec.get("outputs"):
                bad.append("%s: %s lists no outputs" % (rel_f, rec["script"]["path"]))
            for path, want in checks:
                n_files += 1
                now = sha256(path)
                if now != want:
                    bad.append("%s: %s sha256 %s, recorded %s" % (rel_f, path, now, want))
            print("  %-58s results %d  raw %4d  outputs %d" % (rec["script"]["path"], len(rec.get("results_read", [])),
                                                              len(rec.get("raw_inputs", [])), len(rec.get("outputs", []))))
    for lp in sorted(glob.glob(os.path.join(ROOT, "artifact", "analyses", "*", "inputs.json"))):
        led = json.load(open(lp))
        rel_l = os.path.relpath(lp, ROOT)
        for section in ("raw_inputs", "artifact_inputs", "outputs"):
            for path, want in led.get(section, {}).items():
                n_files += 1
                now = sha256(path)
                if now != want:
                    bad.append("%s: %s %s sha256 %s, recorded %s" % (rel_l, section, path, now, want))
        if sha256(led["script"]) != led["script_sha256"]:
            bad.append("%s: script %s changed since the ledger was written" % (rel_l, led["script"]))
    units = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, "artifact", "analyses", "*", "analysis.py")))
    for u in units:
        if not os.path.isfile(os.path.join(ROOT, "artifact", "analyses", u, "inputs.json")):
            bad.append("artifact/analyses/%s: no inputs.json ledger" % u)
    print("checked %d recorded hashes (%d distinct files)" % (n_files, len(_cache)))
    if bad:
        print("PROVENANCE DRIFT (%d):" % len(bad))
        for b in bad:
            print("  " + b)
        return 1
    print("provenance OK: every record matches the files on disk")
    return 0


if __name__ == "__main__":
    sys.exit(main())
