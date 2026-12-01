#!/usr/bin/env python3
"""Write artifact/MANIFEST.json for one artifact/reproduce.sh run.

Inputs (all passed by reproduce.sh):
  --trace  file-access log written by artifact/repro/trace/sitecustomize.py (R/W, relative path, script)
  --steps  TSV of the steps reproduce.sh ran: name, command, exit status, seconds
  --command, --started, --finished   the reproduce.sh invocation and its UTC start/end times
  --extra-output PATH (repeatable)    outputs written by non-Python steps (the LaTeX build)

Records: code SHA (git rev-parse HEAD) and dirty flag with the dirty paths, command, timestamps,
Python version, platform, package versions, the sha256 of every data/raw file any Python step
opened for reading, and the sha256 of every file any step wrote. Exits 1 if any step wrote under
data/raw (read-only by policy). It computes hashes only; it reads no result value.

Run: called at the end of reproduce.sh; not meant to be run by hand.
"""
import argparse
import hashlib
import importlib
import json
import os
import platform
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "artifact", "MANIFEST.json")
PACKAGES = ["pandas", "numpy", "scipy", "yaml", "matplotlib", "PIL"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    # a copy without .git (e.g., an unpacked artifact archive) records "unavailable" instead of failing
    try:
        return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unavailable"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", required=True)
    ap.add_argument("--steps", required=True)
    ap.add_argument("--command", required=True)
    ap.add_argument("--started", required=True)
    ap.add_argument("--finished", required=True)
    ap.add_argument("--extra-output", action="append", default=[])
    a = ap.parse_args()

    reads, writes = set(), set()
    with open(a.trace, encoding="utf-8") as fh:
        for line in fh:
            kind, rel = line.rstrip("\n").split("\t")[:2]
            (writes if kind == "W" else reads).add(rel)
    writes.update(a.extra_output)

    raw_writes = sorted(p for p in writes if p.startswith("data/raw/"))
    raw_reads = sorted(p for p in reads if p.startswith("data/raw/") and os.path.isfile(os.path.join(ROOT, p)))
    other_reads = sorted(p for p in reads - writes if not p.startswith("data/raw/")
                         and os.path.isfile(os.path.join(ROOT, p)))

    def hashed(paths):
        out = {}
        for p in sorted(paths):
            fp = os.path.join(ROOT, p)
            out[p] = sha256(fp) if os.path.isfile(fp) else None  # None: written, then removed by its step
        return out

    steps = []
    with open(a.steps, encoding="utf-8") as fh:
        for line in fh:
            name, cmd, rc, secs = line.rstrip("\n").split("\t")
            steps.append({"step": name, "command": cmd, "exit_status": int(rc), "seconds": int(secs)})

    pkgs = {}
    for m in PACKAGES:
        try:
            pkgs[m] = getattr(importlib.import_module(m), "__version__", "unknown")
        except ImportError:
            pkgs[m] = None

    _st = git("status", "--porcelain")
    dirty = None if _st == "unavailable" else [ln for ln in _st.splitlines() if ln.strip()]
    manifest = {
        "artifact": "ISCA 2027 Industry Track paper: analysis, figures, tables, PDF",
        "code_sha": git("rev-parse", "HEAD").strip(),
        "dirty": (None if dirty is None else bool(dirty)),
        "dirty_paths_at_finish": dirty,
        "command": a.command,
        "started_utc": a.started,
        "finished_utc": a.finished,
        "python": sys.version.split()[0],
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "packages": pkgs,
        "env": {k: os.environ.get(k) for k in ("SOURCE_DATE_EPOCH", "FORCE_SOURCE_DATE", "MPLBACKEND")},
        "steps": steps,
        "raw_inputs_sha256": hashed(raw_reads),
        "intermediate_inputs_sha256": hashed(other_reads),
        "outputs_sha256": hashed(p for p in writes if not p.startswith("data/raw/")),
        "raw_writes": raw_writes,
        "note": ("raw_inputs = data/raw files opened for reading by any Python step (audit hook trace); "
                 "intermediate_inputs = non-raw files read but not written in this run (code read as data, "
                 "style module, hand-written tables, class maps); outputs = every file written. "
                 "results.json manifests carry their own run_utc, so their bytes differ run to run."),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, sort_keys=False)
        fh.write("\n")
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(raw_reads)} raw inputs, "
          f"{len(manifest['outputs_sha256'])} outputs, dirty={manifest['dirty']}")
    if raw_writes:
        print("ERROR: steps wrote under data/raw:", *raw_writes, sep="\n  ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
