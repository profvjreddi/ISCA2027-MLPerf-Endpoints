"""Provenance writer shared by every figure and table script under artifact/figures and artifact/tables.

A plot or table script uses it in two lines. Near the top, once artifact/common is on sys.path and
before it opens any results.json:

    import provenance
    PROV = provenance.start(__file__, label="fig:family")

and as its last statement:

    PROV.write()

start() installs a Python audit hook that records every file the process opens (reads and writes)
and wraps json.load / json.loads so that, for each analyses/<unit>/results.json the script loads,
the top-level keys of its "results" block that the script touches are recorded (item access, get,
membership tests, and iteration, which records every key). Nothing else about the script changes:
the wrapped dictionary returns the same values.

write() then writes (or updates) provenance.yml next to the script: one file per folder holding one
record per script (a folder with two scripts keeps both records). Each record has:
  - the paper label, the script path and its sha256, the command, the UTC time, the git commit and
    dirty flag, the Python version and the versions of the packages the artifact uses;
  - for each results.json read: its unit, path, sha256, and the exact results keys read;
  - every data/raw file behind those results, with sha256: the raw files each unit's analysis.py
    read, taken from the unit's inputs.json ledger (written by artifact/repro/write_unit_inputs.py
    from the reproduce.sh file trace), followed through upstream units (a unit that reads another
    unit's results.json or code inherits that unit's raw inputs), plus any data/raw file the script
    opened itself;
  - every file the script wrote in its own folder, with sha256.

Every raw input is hashed again at write time and compared with the ledger; every results.json is
compared with the sha256 its ledger recorded. Any difference is provenance drift: write() prints
each mismatch and exits with status 1 (the figure files are already written, so they can be
inspected). A missing ledger is reported in provenance.yml and also fails, because the raw inputs
could not be listed. artifact/verify/check_provenance.py re-checks every provenance.yml later.
"""
import builtins
import datetime
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys

PAPER_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARTIFACT = os.path.join(PAPER_ROOT, "artifact")
ANALYSES = os.path.join(ARTIFACT, "analyses")
RAW_LINK = os.path.join(PAPER_ROOT, "data", "raw")
RAW_REAL = os.path.realpath(RAW_LINK)
PACKAGES = ["numpy", "pandas", "scipy", "matplotlib", "PyYAML", "Pillow"]
_WFLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


def sha256(path):
    h = hashlib.sha256()
    with builtins.open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    """Path relative to the paper folder; files under the resolved raw-data checkout map to data/raw/."""
    a = os.path.abspath(path)
    if a.startswith(PAPER_ROOT + os.sep):
        return os.path.relpath(a, PAPER_ROOT)
    r = os.path.realpath(a)
    if r.startswith(RAW_REAL + os.sep):
        return os.path.join("data", "raw", os.path.relpath(r, RAW_REAL))
    return None


class _KeyLog(dict):
    """dict that records which of its keys were read. Values are returned unchanged."""

    def __init__(self, data, log):
        self._log = set()  # accesses made while copying the data in are not reads by the script
        super().__init__(data)
        self._log = log

    def __getitem__(self, k):
        self._log.add(k)
        return super().__getitem__(k)

    def get(self, k, default=None):
        self._log.add(k)
        return super().get(k, default)

    def __contains__(self, k):
        self._log.add(k)
        return super().__contains__(k)

    def _all(self):
        self._log.update(super().keys())

    def keys(self):
        self._all()
        return super().keys()

    def values(self):
        self._all()
        return super().values()

    def items(self):
        self._all()
        return super().items()

    def __iter__(self):
        self._all()
        return super().__iter__()


class Provenance:
    def __init__(self, script, label):
        self.script = os.path.abspath(script)
        self.folder = os.path.dirname(self.script)
        self.label = label
        self.argv = list(sys.argv)
        self.reads, self.writes = set(), set()
        self.keys = {}            # results.json rel path -> set of results keys read
        self._last_results = None
        self._active = True
        sys.addaudithook(self._hook)
        self._orig_load, self._orig_loads = json.load, json.loads
        json.load, json.loads = self._load, self._loads

    # ---------------------------------------------------------------- recording
    def _hook(self, event, args):
        if event != "open" or not self._active:
            return
        path, mode, flags = args
        if path is None or isinstance(path, int):
            return
        try:
            r = rel(os.fsdecode(path))
        except Exception:
            return
        if r is None or "__pycache__" in r:
            return
        w = bool((flags or 0) & _WFLAGS) if mode is None else any(c in mode for c in "wax+")
        (self.writes if w else self.reads).add(r)
        if not w and r.endswith("results.json"):
            self._last_results = r

    def _wrap(self, data, r):
        # json.load calls json.loads internally, so the same data can arrive here twice; wrap it once.
        if isinstance(data, dict) and isinstance(dict.get(data, "results"), _KeyLog):
            return data
        if r and r.endswith("results.json") and isinstance(data, dict) and isinstance(data.get("results"), dict):
            log = self.keys.setdefault(r, set())
            data["results"] = _KeyLog(data["results"], log)
        return data

    def _load(self, fp, *a, **k):
        data = self._orig_load(fp, *a, **k)
        name = getattr(fp, "name", None)
        return self._wrap(data, rel(name) if isinstance(name, str) else self._last_results)

    def _loads(self, s, *a, **k):
        return self._wrap(self._orig_loads(s, *a, **k), self._last_results)

    # ---------------------------------------------------------------- writing
    def write(self, extra_outputs=()):
        self._active = False
        json.load, json.loads = self._orig_load, self._orig_loads
        problems = []
        folder_rel = rel(self.folder)
        outputs = sorted(p for p in self.writes | {rel(p) for p in extra_outputs}
                         if p and os.path.dirname(p).startswith(folder_rel)
                         and os.path.basename(p) != "provenance.yml" and os.path.exists(os.path.join(PAPER_ROOT, p)))

        results_read = sorted(p for p in self.reads if p.startswith("artifact/analyses/") and p.endswith("results.json"))
        units, raw, seen = [], {}, set()

        def add_unit(unit, via):
            if unit in seen:
                return
            seen.add(unit)
            ledger_p = os.path.join(ANALYSES, unit, "inputs.json")
            entry = {"unit": unit, "via": via}
            if not os.path.exists(ledger_p):
                entry["ledger"] = "missing: run artifact/reproduce.sh to write artifact/analyses/%s/inputs.json" % unit
                problems.append("no inputs.json ledger for unit %s" % unit)
                units.append(entry)
                return
            with builtins.open(ledger_p) as fh:
                led = self._orig_load(fh)
            entry["ledger"] = rel(ledger_p)
            entry["ledger_sha256"] = sha256(ledger_p)
            units.append(entry)
            res_p = "artifact/analyses/%s/results.json" % unit
            want = led.get("outputs", {}).get(res_p)
            if want is not None and os.path.exists(os.path.join(PAPER_ROOT, res_p)):
                now = sha256(os.path.join(PAPER_ROOT, res_p))
                if now != want:
                    problems.append("%s sha256 %s differs from its ledger %s (rerun reproduce.sh)" % (res_p, now, want))
            for p, h in led.get("raw_inputs", {}).items():
                raw.setdefault(p, {"sha256_ledger": h, "units": set()})["units"].add(unit)
            for p in led.get("artifact_inputs", {}):
                parts = p.split("/")
                if len(parts) > 3 and parts[:2] == ["artifact", "analyses"] and parts[2] != unit:
                    add_unit(parts[2], "%s reads %s" % (unit, p))

        for r in results_read:
            add_unit(r.split("/")[2], "script reads %s" % r)
        for p in sorted(self.reads):
            if p.startswith("data/raw/"):
                raw.setdefault(p, {"sha256_ledger": None, "units": set()})["units"].add("(this script)")

        raw_out = []
        for p in sorted(raw):
            now = sha256(os.path.join(PAPER_ROOT, p))
            led = raw[p]["sha256_ledger"]
            if led is not None and led != now:
                problems.append("raw input %s sha256 %s differs from ledger %s" % (p, now, led))
            raw_out.append({"path": p, "sha256": now, "read_by": sorted(raw[p]["units"])})

        try:
            commit = subprocess.run(["git", "-C", PAPER_ROOT, "rev-parse", "HEAD"], capture_output=True, text=True,
                                    check=True).stdout.strip()
            dirty = bool(subprocess.run(["git", "-C", PAPER_ROOT, "status", "--porcelain", "--untracked-files=no"],
                                        capture_output=True, text=True, check=True).stdout.strip())
        except Exception as exc:  # git missing or not a checkout
            commit, dirty = "unavailable (%s)" % type(exc).__name__, None
        versions = {}
        for pkg in PACKAGES:
            try:
                versions[pkg] = importlib.metadata.version(pkg)
            except importlib.metadata.PackageNotFoundError:
                versions[pkg] = "not installed"

        record = {
            "paper_label": self.label,
            "script": {"path": rel(self.script), "sha256": sha256(self.script)},
            "command": "cd %s && python3 %s" % (folder_rel, " ".join([os.path.basename(self.argv[0])] + self.argv[1:])),
            "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "git": {"commit": commit, "dirty": dirty},
            "python": platform.python_version(),
            "packages": versions,
            "results_read": [
                {"unit": r.split("/")[2], "path": r, "sha256": sha256(os.path.join(PAPER_ROOT, r)),
                 "keys_read": sorted(self.keys.get(r, set()))}
                for r in results_read],
            "analysis_units": units,
            "raw_inputs_count": len(raw_out),
            "raw_inputs": raw_out,
            "outputs": [{"path": p, "sha256": sha256(os.path.join(PAPER_ROOT, p))} for p in outputs],
            "drift": problems,
        }
        import yaml  # imported here so start() adds no import to scripts that never write
        out_p = os.path.join(self.folder, "provenance.yml")
        # One file per folder, one record per script. A folder with two scripts (fig02: panels a and b)
        # keeps the other script's record when only one of them reruns.
        others = []
        if os.path.exists(out_p):
            with builtins.open(out_p) as fh:
                old = yaml.safe_load(fh) or {}
            others = [r for r in old.get("records", []) if r["script"]["path"] != record["script"]["path"]
                      and os.path.exists(os.path.join(PAPER_ROOT, r["script"]["path"]))]
        records = sorted(others + [record], key=lambda r: r["script"]["path"])
        doc = {"folder": folder_rel,
               "generated_by": "artifact/common/provenance.py, when each script below runs (do not edit by hand)",
               "records": records}
        with builtins.open(out_p, "w") as fh:
            fh.write("# Generated by artifact/common/provenance.py. Do not edit by hand.\n")
            yaml.safe_dump(doc, fh, sort_keys=False, width=120, allow_unicode=True)
        print("wrote", rel(out_p), "(%d results files, %d raw inputs, %d outputs)" % (len(results_read), len(raw_out), len(outputs)))
        if problems:
            for p in problems:
                print("PROVENANCE DRIFT:", p, file=sys.stderr)
            sys.exit(1)


def start(script, label):
    return Provenance(script, label)
