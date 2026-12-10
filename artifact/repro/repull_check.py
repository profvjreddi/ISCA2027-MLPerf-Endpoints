#!/usr/bin/env python3
"""Re-pull check for the Endpoints snapshot: fetch the pinned public commits again and diff them
against data/raw, without writing into data/raw.

Run this before submission (it uses the network through the `gh` CLI; reproduce.sh never runs it):

    /usr/local/bin/python3 artifact/repro/repull_check.py                 # trees + branch heads
    /usr/local/bin/python3 artifact/repro/repull_check.py --fetch-changed # also download and diff changed files
    /usr/local/bin/python3 artifact/repro/repull_check.py --out DIR       # default: $TMPDIR/repull-<UTC stamp>/

For each Endpoints snapshot pinned in data/raw/raw_manifest.json (`pinned_upstream_commits`,
keys starting with "endpoints"):
  1. GET repos/<repo>/commits/<pinned sha>: the commit exists upstream; record its tree SHA and date.
  2. GET repos/<repo>/git/trees/<pinned sha>?recursive=1: the file listing at that commit. Compare it
     entry by entry (path, type, sha) with the listing saved in data/raw at harvest time.
  3. Compute the git blob SHA-1 of every local file under the snapshot folder in data/raw and match
     it to the fetched listing: match, mismatch, local-only, upstream-only.
  4. List the repo's branches. Report which branches point at the pinned commit and whether the
     cohort's branch has moved since the freeze; if it has, list the files the newer commit changes
     (GET repos/<repo>/compare/<pinned>...<head>).
  5. With --fetch-changed: download every blob that differs (step 3 mismatches and step 4 changed
     files) into <out>/blobs/ and write `diff -u` output against the local copy into <out>/diffs/.

Everything is written under --out (raw API responses, report.json). The script refuses an --out
folder inside data/raw, opens data/raw files read-only, and never modifies them.

Exit status: 0 = local files equal the pinned commits and no cohort branch moved; 1 = a local file
differs from, or is missing in, the pinned commit (the snapshot no longer matches its pin);
3 = local matches the pin but upstream has moved (a re-pull would change the data), or a cohort
branch newer than the pinned ones exists upstream (`unpinned_cohorts`); 2 = usage or network error.
Every other commit in `pinned_upstream_commits` (training, inference, tiny, storage, automotive) is
also checked to exist upstream; a pin that does not resolve exits 1.
Hand-written content: the snapshot-to-folder map below (paths and branch names). It prints counts
and paths only; it computes no paper number.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data", "raw")
# raw_manifest key -> (GitHub repo, local folder under data/raw, saved tree listing, cohort branch)
SNAPSHOTS = {
    "endpoints_results_2026_11_C0": ("mlcommons/endpoints_results", "endpoints/endpoints_results_v1.0/2026-11-C0",
                                     "endpoints/endpoints_results_2026_11_C0_tree.json", "2026-11-C0"),
    "endpoints_results_2026_11_C1": ("mlcommons/endpoints_results", "endpoints/endpoints_results_v1.0/2026-11-C1",
                                     "endpoints/endpoints_results_2026_11_C1_tree.json", "2026-11-C1"),
    "endpoints_results_2026_12_C0": ("mlcommons/endpoints_results", "endpoints/endpoints_results_v1.0/2026-12-C0",
                                     "endpoints/endpoints_results_2026_12_C0_tree.json", "2026-12-C0"),
    "endpoints_results_v0.7": ("mlcommons/endpoints_results_v0.7", "endpoints/endpoints_results_v0.7",
                               "endpoints/endpoints_results_v0.7_tree.json", "main"),
}


def gh(path, paginate=False):
    if paginate:  # list endpoints: walk &page=1,2,... until a short page
        rows, page = [], 1
        while True:
            chunk = gh("%s&page=%d" % (path, page))
            rows += chunk
            if len(chunk) < 100:
                return rows
            page += 1
    p = subprocess.run(["gh", "api", path], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        raise RuntimeError("gh api %s failed: %s" % (path, (p.stderr or p.stdout).strip()[:300]))
    return json.loads(p.stdout)


def blob_sha1(path):
    with open(path, "rb") as fh:
        data = fh.read()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def save(out, name, obj):
    p = os.path.join(out, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=None)
    ap.add_argument("--fetch-changed", action="store_true")
    a = ap.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = os.path.realpath(a.out or os.path.join(os.environ.get("TMPDIR", "/tmp"), "repull-" + stamp))
    raw_real = os.path.realpath(RAW)
    if out == raw_real or out.startswith(raw_real + os.sep):
        print("refusing --out inside data/raw: %s" % out, file=sys.stderr)
        return 2
    os.makedirs(out, exist_ok=True)

    with open(os.path.join(RAW, "raw_manifest.json")) as fh:
        pins = json.load(fh)["pinned_upstream_commits"]
    report = {"started_utc": stamp, "out": out, "snapshots": {}}
    status = 0
    try:
        for key, (repo, local_rel, tree_rel, branch) in SNAPSHOTS.items():
            sha = pins[key]
            r = {"repo": repo, "pinned": sha, "local_folder": "data/raw/" + local_rel, "cohort_branch": branch}
            commit = gh("repos/%s/commits/%s" % (repo, sha))
            save(out, "api/%s_commit.json" % key, commit)
            r["pinned_is_commit"] = commit.get("sha") == sha
            r["commit_tree_sha"] = commit["commit"]["tree"]["sha"]
            r["commit_date"] = commit["commit"]["committer"]["date"]

            tree = gh("repos/%s/git/trees/%s?recursive=1" % (repo, sha))
            save(out, "api/%s_tree.json" % key, tree)
            with open(os.path.join(RAW, tree_rel)) as fh:
                saved = json.load(fh)
            ent = lambda t: {(e["path"], e["type"], e["sha"]) for e in t["tree"]}  # noqa: E731
            r["tree_truncated"] = tree.get("truncated")
            r["listing_entries_fetched"] = len(tree["tree"])
            r["listing_entries_saved"] = len(saved["tree"])
            r["listing_only_fetched"] = sorted(p for p, _, _ in ent(tree) - ent(saved))
            r["listing_only_saved"] = sorted(p for p, _, _ in ent(saved) - ent(tree))

            blobs = {e["path"]: e["sha"] for e in tree["tree"] if e["type"] == "blob"}
            base = os.path.join(RAW, local_rel)
            local = {}
            for d, _, fs in os.walk(base):
                for f in fs:
                    full = os.path.join(d, f)
                    local[os.path.relpath(full, base)] = full
            mism = sorted(p for p, f in local.items() if p in blobs and blobs[p] != blob_sha1(f))
            r["local_files"] = len(local)
            r["upstream_blobs"] = len(blobs)
            r["blob_sha1_match"] = sum(1 for p, f in local.items() if p in blobs and p not in mism)
            r["blob_sha1_mismatch"] = mism
            r["local_only"] = sorted(p for p in local if p not in blobs)
            r["upstream_only_count"] = len([p for p in blobs if p not in local])
            if mism or r["local_only"] or r["listing_only_fetched"] or r["listing_only_saved"]:
                status = 1

            branches = gh("repos/%s/branches?per_page=100" % repo, paginate=True)
            save(out, "api/%s_branches.json" % key, branches)
            heads = {b["name"]: b["commit"]["sha"] for b in branches}
            r["branches_at_pinned"] = sorted(n for n, s in heads.items() if s == sha)
            head = heads.get(branch)
            r["cohort_branch_head"] = head
            r["cohort_branch_moved"] = head is not None and head != sha
            changed = []
            if r["cohort_branch_moved"]:
                cmp_ = gh("repos/%s/compare/%s...%s" % (repo, sha, head))
                save(out, "api/%s_compare.json" % key, cmp_)
                changed = [(f["filename"], f["status"], f.get("sha")) for f in cmp_.get("files", [])]
                r["upstream_changes_since_pin"] = [{"path": p, "status": s} for p, s, _ in changed]
                r["upstream_changes_truncated"] = len(cmp_.get("files", [])) >= 300
                if status == 0:
                    status = 3
            elif head is None:
                r["note"] = "cohort branch %s not found upstream" % branch

            if a.fetch_changed:
                todo = [(p, blobs[p]) for p in mism] + [(p, s) for p, st, s in changed if s and st != "removed"]
                for p, bsha in todo:
                    b = gh("repos/%s/git/blobs/%s" % (repo, bsha))
                    dst = os.path.join(out, "blobs", key, p)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with open(dst, "wb") as fh:
                        fh.write(base64.b64decode(b["content"]))
                    dif = os.path.join(out, "diffs", key, p + ".diff")
                    os.makedirs(os.path.dirname(dif), exist_ok=True)
                    lp = os.path.join(base, p)
                    d = subprocess.run(["diff", "-u", lp if os.path.exists(lp) else "/dev/null", dst],
                                       capture_output=True, text=True, errors="replace")
                    with open(dif, "w") as fh:
                        fh.write(d.stdout)
                r["fetched_blobs"] = len(todo)
            report["snapshots"][key] = r

        # Every other pin in raw_manifest.json must name a commit that exists upstream. A pin whose
        # key is not a mlcommons repository name (the Endpoints cohort keys) is checked above.
        report["pins"] = {}
        for key, sha in sorted(pins.items()):
            if key in SNAPSHOTS:
                continue
            repo = "mlcommons/" + key
            for attempt in range(3):  # retry transient server errors; "No commit found" is final
                try:
                    c = gh("repos/%s/commits/%s" % (repo, sha))
                    report["pins"][key] = {"repo": repo, "pinned": sha, "exists": c.get("sha") == sha,
                                           "commit_date": c["commit"]["committer"]["date"]}
                    break
                except RuntimeError as e:
                    missing = "No commit found" in str(e) or "Not Found" in str(e)
                    report["pins"][key] = {"repo": repo, "pinned": sha, "exists": False if missing else None,
                                           "error": str(e)[:200]}
                    if missing:
                        break
            if report["pins"][key]["exists"] is False:
                status = 1
            elif report["pins"][key]["exists"] is None:
                raise RuntimeError("could not check pin %s: %s" % (key, report["pins"][key]["error"]))

        # A cohort published upstream after the freeze shows up as a new branch, not as a moved one.
        pinned_cohorts = {b for _, (repo, _, _, b) in SNAPSHOTS.items() if repo == "mlcommons/endpoints_results"}
        ep_branches = gh("repos/mlcommons/endpoints_results/branches?per_page=100", paginate=True)
        cohort_re = re.compile(r"^\d{4}-\d{2}-C\d+$")
        report["unpinned_cohorts"] = sorted(
            b["name"] for b in ep_branches if cohort_re.match(b["name"]) and b["name"] not in pinned_cohorts
            and b["name"] >= min(pinned_cohorts))
        if report["unpinned_cohorts"] and status == 0:
            status = 3
    except (RuntimeError, subprocess.TimeoutExpired, KeyError, json.JSONDecodeError) as e:
        report["error"] = str(e)
        save(out, "report.json", report)
        print("ERROR:", e, file=sys.stderr)
        return 2

    report["exit_status"] = status
    report["finished_utc"] = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = save(out, "report.json", report)
    for key, r in report["snapshots"].items():
        print("%-30s commit=%s tree=%s  local %d/%d match, %d mismatch, %d local-only, %d upstream-only;"
              " listing diff +%d/-%d; branch %s %s" % (
                  key, r["pinned"][:10], r["commit_tree_sha"][:10], r["blob_sha1_match"], r["local_files"],
                  len(r["blob_sha1_mismatch"]), len(r["local_only"]), r["upstream_only_count"],
                  len(r["listing_only_fetched"]), len(r["listing_only_saved"]), r["cohort_branch"],
                  "MOVED to %s" % r["cohort_branch_head"][:10] if r["cohort_branch_moved"] else "at pin"))
    for key, p in report["pins"].items():
        if p["exists"] is False:
            print("%-30s PIN NOT FOUND upstream: %s@%s" % (key, p["repo"], p["pinned"][:10]))
    if report["unpinned_cohorts"]:
        print("cohorts published after the freeze, not in data/raw:", ", ".join(report["unpinned_cohorts"]))
    print("exit", status, "| report:", path)
    return status


if __name__ == "__main__":
    sys.exit(main())
