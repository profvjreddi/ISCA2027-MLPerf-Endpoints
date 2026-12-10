#!/bin/bash
# Rebuild data/raw/inference/results_repos_precision/ from the MLCommons inference_results_<round> repositories.
# Uses the network, so it is not part of reproduce.sh; reproduce.sh only reads the files this script wrote.
#
# For each round v0.5..v5.1 it makes a blob-filtered, sparse, depth-1 clone holding only
#   closed/*/systems/*.json, closed/*/measurements/**/*.json, closed/*/results/**/performance/run_1/mlperf_log_summary.txt
# then, reading from the git tree objects, keeps, for every performance summary whose system description exists, that summary, the system description,
# and the first measurement JSON in the same <system>/<benchmark>/<scenario> folder that carries weight_data_types,
# and packs them into one deterministic <round>.tar.gz (sorted entries, mtime 0, uid/gid 0). It also saves the one
# README used as evidence in artifact/analyses/precision_history/METHOD.md. SOURCE.json records each repo commit.
#
# Usage: artifact/repro/fetch_results_repos_precision.sh [WORKDIR]   (WORKDIR defaults to a new temp folder)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DST="$ROOT/data/raw/inference/results_repos_precision"
WORK="${1:-$(mktemp -d)}"
mkdir -p "$WORK" "$DST"
ROUNDS="v0.5 v0.7 v1.0 v1.1 v2.0 v2.1 v3.0 v3.1 v4.0 v4.1 v5.0 v5.1"
: > "$WORK/commits.txt"
for v in $ROUNDS; do
  [ -d "$WORK/$v" ] || git clone -q --filter=blob:none --no-checkout --depth 1 \
      "https://github.com/mlcommons/inference_results_$v.git" "$WORK/$v"
  ( cd "$WORK/$v"
    git sparse-checkout init --no-cone
    git sparse-checkout set '/closed/*/systems/*.json' '/closed/*/measurements/**/*.json' \
        '/closed/*/results/**/performance/run_1/mlperf_log_summary.txt'
    if [ "$v" = "v4.1" ]; then
      git sparse-checkout add '/closed/NVIDIA/code/llama2-70b/tensorrt/README.md'
    fi
    git checkout -q
    echo "$v $(git rev-parse HEAD)" >> "$WORK/commits.txt" )
done
python3 - "$WORK" "$DST" $ROUNDS <<'PY'
# Every file is read from the git tree (ls-tree + cat-file), not the working tree: on a case-insensitive file system
# two paths that differ only in case (v3.1 has two Dell systems, ..._PCIE_... and ..._PCIe_...) would collide on disk.
import gzip, io, json, os, re, subprocess, sys, tarfile
work, dst, rounds = sys.argv[1], sys.argv[2], sys.argv[3:]
commits = dict(line.split() for line in open(os.path.join(work, "commits.txt")))
SUMMARY = re.compile(r"^closed/([^/]+)/results/([^/]+)/([^/]+)/([^/]+)/performance/run_1/mlperf_log_summary\.txt$")
SYSTEM = re.compile(r"^closed/([^/]+)/systems/([^/]+)\.json$")
MEAS = re.compile(r"^closed/([^/]+)/measurements/([^/]+)/([^/]+)/([^/]+)/[^/]+\.json$")


class Repo:
    def __init__(self, root):
        self.root = root
        out = subprocess.run(["git", "-C", root, "ls-tree", "-r", "HEAD"], capture_output=True, check=True).stdout
        self.blob = {}
        for line in out.decode("utf-8", "surrogateescape").splitlines():
            meta, path = line.split("\t", 1)
            if meta.split()[1] == "blob":
                self.blob[path] = meta.split()[2]
        self.cat = subprocess.Popen(["git", "-C", root, "cat-file", "--batch"], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE)

    def read(self, path):
        self.cat.stdin.write((self.blob[path] + "\n").encode()); self.cat.stdin.flush()
        header = self.cat.stdout.readline().split()
        data = self.cat.stdout.read(int(header[2])); self.cat.stdout.read(1)
        return data


for v in rounds:
    repo = Repo(os.path.join(work, v))
    systems = {(m.group(1), m.group(2)): p for p in repo.blob if (m := SYSTEM.match(p))}
    meas = {}
    for p in sorted(repo.blob):
        m = MEAS.match(p)
        if m:
            meas.setdefault(m.groups(), []).append(p)
    keep = {}
    for p in sorted(repo.blob):
        m = SUMMARY.match(p)
        if not m or (m.group(1), m.group(2)) not in systems:
            continue
        keep[p] = repo.read(p)
        s = systems[(m.group(1), m.group(2))]
        keep[s] = repo.read(s)
        for mp in meas.get(m.groups(), []):
            data = repo.read(mp)
            try:
                d = json.loads(data.decode("utf-8", "replace"))
            except ValueError:
                continue
            if isinstance(d, dict) and "weight_data_types" in d:
                keep[mp] = data
                break
    low = {}
    for p in keep:
        low.setdefault(p.lower(), []).append(p)
    collisions = {k: ps for k, ps in low.items() if len(ps) > 1}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for p in sorted(keep):
            ti = tarfile.TarInfo(name=v + "/" + p)
            ti.size, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname, ti.mode = len(keep[p]), 0, 0, 0, "", "", 0o644
            tf.addfile(ti, io.BytesIO(keep[p]))
    with open(os.path.join(dst, v + ".tar.gz"), "wb") as out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as gz:
            gz.write(buf.getvalue())
    print(v, len(keep), "files;", len(collisions), "case-variant path groups kept distinct")
    if v == "v4.1":
        ev = repo.read("closed/NVIDIA/code/llama2-70b/tensorrt/README.md")
        os.makedirs(os.path.join(dst, "evidence"), exist_ok=True)
        open(os.path.join(dst, "evidence", "v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md"), "wb").write(ev)
    repo.cat.stdin.close(); repo.cat.wait()
meta = {"what": "Subset of the MLCommons inference_results_<round> repositories, one deterministic tar.gz per round",
        "fetched_by": "artifact/repro/fetch_results_repos_precision.sh (network; not part of reproduce.sh)",
        "read_from": "git tree objects at the commit below (ls-tree + cat-file), so case-variant paths stay distinct",
        "upstream": {v: {"repo": f"https://github.com/mlcommons/inference_results_{v}", "commit": commits[v]} for v in rounds},
        "evidence": {"v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md":
                     "inference_results_v4.1 closed/NVIDIA/code/llama2-70b/tensorrt/README.md"}}
json.dump(meta, open(os.path.join(dst, "SOURCE.json"), "w"), indent=1)
PY
