"""File-access trace for reproduce.sh (provenance only; changes no analysis behavior).

reproduce.sh puts this directory on PYTHONPATH and sets REPRO_TRACE_LOG and REPRO_ROOT. Python
then imports this module at startup in every process it launches (including subprocesses an
analysis script starts), and the audit hook below records each file the process opens under the
paper folder or under the resolved path of data/raw (data/ is a symlink to a shared raw-data
checkout). At exit the process appends one line per distinct file to REPRO_TRACE_LOG:

    <R|W>\t<path relative to the paper folder>\t<script: sys.argv[0] relative to the paper folder>

R = opened read-only, W = opened for writing, appending, or update. artifact/repro/write_manifest.py
turns the log into artifact/MANIFEST.json, and artifact/repro/write_unit_inputs.py turns the lines of
each analysis.py into that unit's inputs.json ledger. Without REPRO_TRACE_LOG in the environment the module
does nothing, so running any script by hand is unaffected.
"""
import atexit
import os
import sys

_LOG = os.environ.get("REPRO_TRACE_LOG")
_ROOT = os.environ.get("REPRO_ROOT")

if _LOG and _ROOT:
    _ROOT = os.path.abspath(_ROOT)
    _RAW_LINK = os.path.join(_ROOT, "data", "raw")
    _RAW_REAL = os.path.realpath(_RAW_LINK)
    _WFLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
    _seen = set()
    _done = [False]

    def _rel(p):
        a = os.path.abspath(p)
        if a.startswith(_ROOT + os.sep):
            return os.path.relpath(a, _ROOT)
        r = os.path.realpath(a)
        if r.startswith(_RAW_REAL + os.sep):
            return os.path.join("data", "raw", os.path.relpath(r, _RAW_REAL))
        if r.startswith(_ROOT + os.sep):
            return os.path.relpath(r, _ROOT)
        return None

    def _hook(event, args):
        if event != "open" or _done[0]:
            return
        path, mode, flags = args
        if path is None or isinstance(path, int):
            return
        try:
            rel = _rel(os.fsdecode(path))
        except Exception:
            return
        if rel is None or "__pycache__" in rel:
            return
        if mode is None:
            w = bool((flags or 0) & _WFLAGS)
        else:
            w = any(c in mode for c in "wax+")
        _seen.add(("W" if w else "R", rel))

    def _flush():
        _done[0] = True
        if not _seen:
            return
        try:
            script = _rel(sys.argv[0]) if sys.argv and sys.argv[0] else None
        except Exception:
            script = None
        with open(_LOG, "a", encoding="utf-8") as fh:
            for kind, rel in sorted(_seen):
                fh.write(f"{kind}\t{rel}\t{script or '-'}\n")

    sys.addaudithook(_hook)
    atexit.register(_flush)
