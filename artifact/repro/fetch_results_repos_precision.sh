#!/bin/bash
# Rebuild data/raw/inference/results_repos_precision/ from the MLCommons inference_results_<round> repositories.
# Uses the network, so it is not part of reproduce.sh; reproduce.sh only reads the files this script wrote.
#
# For each round v0.5..v5.1 it makes a blob-filtered, sparse, depth-1 clone holding only
#   closed/*/systems/*.json, closed/*/measurements/**/*.json, closed/*/results/**/performance/run_1/mlperf_log_summary.txt
# then keeps, for every performance summary whose system description exists, that summary, the system description,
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
import glob, gzip, io, json, os, shutil, sys, tarfile
work, dst, rounds = sys.argv[1], sys.argv[2], sys.argv[3:]
commits = dict(line.split() for line in open(os.path.join(work, "commits.txt")))
for v in rounds:
    root = os.path.join(work, v)
    keep, sysf = [], set()
    for f in glob.glob(os.path.join(root, "closed", "*", "results", "*", "*", "*", "performance", "run_1",
                                    "mlperf_log_summary.txt")):
        p = os.path.relpath(f, root).split(os.sep)
        i = p.index("results")
        org, system, bench, scen = p[i - 1], p[i + 1], p[i + 2], p[i + 3]
        s = os.path.join(root, "closed", org, "systems", system + ".json")
        if not os.path.exists(s):
            continue
        keep.append(f)
        sysf.add(s)
        for mf in sorted(glob.glob(os.path.join(root, "closed", org, "measurements", system, bench, scen, "*.json"))):
            try:
                d = json.load(open(mf, encoding="utf-8", errors="replace"))
            except Exception:
                continue
            if isinstance(d, dict) and "weight_data_types" in d:
                keep.append(mf)
                break
    keep = sorted(set(keep) | sysf)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for f in keep:
            ti = tf.gettarinfo(f, arcname=os.path.join(v, os.path.relpath(f, root)))
            ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname, ti.mode = 0, 0, 0, "", "", 0o644
            with open(f, "rb") as fh:
                tf.addfile(ti, fh)
    with open(os.path.join(dst, v + ".tar.gz"), "wb") as out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as gz:
            gz.write(buf.getvalue())
    print(v, len(keep), "files")
ev = os.path.join(work, "v4.1", "closed", "NVIDIA", "code", "llama2-70b", "tensorrt", "README.md")
os.makedirs(os.path.join(dst, "evidence"), exist_ok=True)
shutil.copy2(ev, os.path.join(dst, "evidence", "v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md"))
meta = {"what": "Subset of the MLCommons inference_results_<round> repositories, one deterministic tar.gz per round",
        "fetched_by": "artifact/repro/fetch_results_repos_precision.sh (network; not part of reproduce.sh)",
        "upstream": {v: {"repo": f"https://github.com/mlcommons/inference_results_{v}", "commit": commits[v]} for v in rounds},
        "evidence": {"v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md":
                     "inference_results_v4.1 closed/NVIDIA/code/llama2-70b/tensorrt/README.md"}}
json.dump(meta, open(os.path.join(dst, "SOURCE.json"), "w"), indent=1)
PY
