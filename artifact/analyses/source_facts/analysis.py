#!/usr/bin/env python3
"""Source facts unit: rule and client numbers that the paper takes from the public MLPerf Endpoints repositories.

Every number in Sec. IV and VI that comes from the Endpoints rules, submission rules, reference-client
documentation, or the archived MLCommons benchmark page (not from data/raw) is read here from the exact file and
line, the quoted text is checked present at that line, each number is parsed from the quoted text itself, and the
result is written as a results key that the sections cite in their % source lines.

Inputs: the repository files recorded in artifact/sources/ENDPOINTS_REPOS_MANIFEST.json, at the recorded commits,
read from the local cache artifact/sources/repo_cache/<repo>/<path> (sha256 checked against the manifest), and
artifact/sources/mlcommons_endpoints_page_2026-11-24.txt. The default run needs no network. With --fetch, a
missing or mismatched cache file is re-fetched with git at the recorded commit, checked against the manifest
hash, and written to the cache.

No outcome number is typed by hand: each value is parsed from the quoted source text, and the only literals are
the file paths, line numbers and quotes that locate it. Writes results.json next to this script.
Run: /usr/local/bin/python3 analysis.py [--fetch]
"""
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "artifact" / "sources"
CACHE = SRC / "repo_cache"
MANIFEST = SRC / "ENDPOINTS_REPOS_MANIFEST.json"
PAGE = SRC / "mlcommons_endpoints_page_2026-11-24.txt"
OUT = HERE / "results.json"

SHORT = {"POL": "https://github.com/mlcommons/endpoints_policies",
         "EP": "https://github.com/mlcommons/endpoints"}


def sha256(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


M = json.loads(MANIFEST.read_text(encoding="utf-8"))
REPO = {r["repo"]: r for r in M["repositories"]}


def expected_sha(short, path):
    for f in REPO[SHORT[short]]["files_read"]:
        if f["path"] == path:
            return f["sha256"]
    raise KeyError((short, path))


def fetch(short, path, dest):
    rec = REPO[SHORT[short]]
    with tempfile.TemporaryDirectory() as td:
        run = lambda *a: subprocess.run(["git", "-C", td, *a], check=True, capture_output=True)
        run("init", "-q")
        run("remote", "add", "origin", rec["repo"])
        run("fetch", "-q", "--depth", "1", "origin", rec["commit"])
        run("checkout", "-q", "FETCH_HEAD")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pathlib.Path(td) / path, dest)


def source_file(short, path):
    dest = CACHE / short / path
    want = expected_sha(short, path)
    if not dest.exists() or sha256(dest) != want:
        if "--fetch" not in sys.argv[1:]:
            raise SystemExit(f"cache file {dest} missing or not matching the manifest; rerun with --fetch")
        fetch(short, path, dest)
    assert sha256(dest) == want, (short, path)
    return dest


NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text):
    return [float(m.replace(",", "")) for m in NUM.findall(text)]


# (key, repo, path, line, quote, numbers parsed from the quote that the paper uses, unit, paper wording)
FACTS = [
    ("curve_points_min_max", "PAGE", None, 1, "A submission includes at least 7 and at most 32 points.", [7, 32],
     "points", "at least 7 load points, at most 32 (Sec. IV-A)"),
    ("curve_point_cap_rationale", "POL", "endpoints_rules.md", 2226,
     "The 32-point cap balances comprehensive characterization against review burden", [32], "points",
     "a curve holds at most 32 points, a cap that balances ... (Sec. IV-A)"),
    ("ultra_low_cmin_max", "POL", "endpoints_rules.md", 2024, r"with $1 \le C_{min} \le 32$", [1, 32],
     "concurrency", "C_min ... is at most 32 (Sec. IV-A)"),
    ("duration_example_values_flag", "POL", "endpoints_rules.md", 2375, "Example values — subject to ratification.",
     [], "", "example values that await ratification (Sec. IV-A)"),
    ("agentic_table_header", "POL", "endpoints_rules.md", 2392, "For all Agentic benchmarks:", [], "",
     "the next two rows are the agentic table"),
    ("agentic_min_duration_low_s", "POL", "endpoints_rules.md", 2396, "| 1–32 (inclusive) | 600 seconds |",
     [1, 32, 600], "s", "600 seconds at concurrency 1 to 32 (Sec. IV-A)"),
    ("agentic_min_duration_high_s", "POL", "endpoints_rules.md", 2397, "| Greater than 32 | 2400 seconds |",
     [32, 2400], "s", "2,400 seconds above 32 (Sec. IV-A)"),
    ("ttft_percentile_v07", "POL", "endpoints_rules.md", 1321, "The historical v0.7 rules used **P95**", [0.7, 95],
     "percentile", "where the v0.7 rules used P95 (Sec. IV-A, VI-A)"),
    ("ttft_percentile_v10", "POL", "endpoints_rules.md", 1322, "These v1.0 rules use **P90**", [1.0, 90],
     "percentile", "reported at the 90th percentile (Sec. IV-A)"),
    ("model_list_lead_weeks", "POL", "endpoints_rules.md", 1260, "at least 6 weeks before the submission round opens",
     [6], "weeks", "published at least six weeks before a round opens (Sec. IV-B)"),
    ("per_query_tag_min_bits", "POL", "endpoints_rules.md", 898, "carry at least 64 bits of entropy per query", [64],
     "bits", "a per-query tag of at least 64 bits (Sec. IV-C)"),
    ("swe_bench_runs_agentic", "POL", "endpoints_rules.md", 1362, "| Agentic | **4** | One SWE-bench evaluation per concurrency region",
     [4], "runs", "runs SWE-bench exactly four times, once per mandatory concurrency region (Sec. IV-C)"),
    ("drafter_lead_cohorts", "POL", "endpoints_rules.md", 738, "submission is **at least two cohorts dates after** the cohort in which the drafter was approved",
     [], "cohorts", "no earlier than two cohort dates after its approval (Sec. IV-F); 'two' is a word in the source"),
    ("cohort_cadence", "POL", "endpoints_submission_rules.md", 320, "on the **1st and 3rd Wednesday of each month", [1, 3],
     "per month", "publish twice a month on fixed Wednesdays (Sec. IV-F)"),
    ("publication_modes", "POL", "endpoints_submission_rules.md", 621, "Every submission declares one of three publication modes at submission time",
     [], "modes", "one of three publication modes (Sec. IV-F); 'three' is a word in the source"),
    ("embargo_max_days", "POL", "endpoints_submission_rules.md", 645, "may be up to **60 days after the completion of", [60],
     "days", "embargoed up to 60 days after review (Sec. IV-F)"),
    ("review_window_days", "POL", "endpoints_submission_rules.md", 689, "21 days (3 weeks) after the review eligibility date",
     [21, 3], "days", "reviewers have 21 days to file objections (Sec. IV-F)"),
    ("objection_resolution_days", "POL", "endpoints_submission_rules.md", 787, "Unresolved objections at the end of 42 days (6 weeks)",
     [42, 6], "days", "resolved by day 42 or escalate (Sec. IV-F)"),
    ("seed_set_refresh_and_adoptable", "POL", "endpoints_submission_rules.md", 452, "the refresh occurs every two cohorts and each set remains adoptable for four",
     [], "cohorts", "publishes every two cohorts and keeps adoptable for four (Sec. IV-F); words in the source"),
    ("repro_margin_independent_pct", "POL", "endpoints_submission_rules.md", 898, "**Up to 10%** variability is expected and allowed when an independent party re-runs",
     [10], "%", "10% on an independent rerun (Sec. VI-B)"),
    ("repro_margin_same_system_pct", "POL", "endpoints_submission_rules.md", 901, "**Within 5%** when re-running on the **exact same system**",
     [5], "%", "5% on the same system (Sec. VI-B)"),
    ("repro_margin_pending_decision", "POL", "endpoints_submission_rules.md", 926, "The 10% and 5% throughput margins are current proposals",
     [10, 5], "%", "a margin that still awaits a working-group decision (Sec. VI-B)"),
    ("ttft_zmq_bias_us", "EP", "docs/load_generator/DESIGN.md", 968, "This adds 20-100μs of systematic bias.", [20, 100],
     "microseconds", "a systematic bias ... 20 to 100 microseconds (Sec. IV-D)"),
    ("client_offline_query_size_chars", "EP", "docs/ENDPOINT_CLIENT.md", 1353, "1 query = 1000 characters/tokens", [1, 1000],
     "characters", "non-streaming queries of 1,000 characters (Sec. IV-D)"),
    ("client_offline_qps_k_and_workers", "EP", "docs/ENDPOINT_CLIENT.md", 1359, "reaches ~300k QPS at ~14 workers on both x86 and ARM Grace",
     [300, 14], "k queries/s; workers", "about 300k queries/s at 14 workers on two-socket x86 and Arm servers (Sec. IV-D)"),
    ("client_test_machines_two_socket", "EP", "docs/ENDPOINT_CLIENT.md", 122, "x86 = Intel Xeon Platinum 8570 × 2", [8570, 2],
     "sockets", "two-socket x86 server (Sec. IV-D); the ARM line 123 reads 'NVIDIA Grace × 2'"),
    ("client_test_machines_two_socket_arm", "EP", "docs/ENDPOINT_CLIENT.md", 123, "ARM = NVIDIA Grace × 2", [2],
     "sockets", "two-socket Arm server (Sec. IV-D)"),
    ("client_per_request_overhead_us", "EP", "docs/ENDPOINT_CLIENT.md", 119, "~47µs pure client overhead", [47],
     "microseconds", "about 47 microseconds of client overhead per request (Sec. IV-D)"),
    ("client_streaming_send_qps_k", "EP", "docs/ENDPOINT_CLIENT.md", 1322, "x86: ~90.6k QPS @ 96 workers; ARM Grace: ~133k QPS @ 132 workers",
     [90.6, 96, 133, 132], "k queries/s", "about 90.6k queries/s on x86 and 133k on Arm (Sec. IV-D)"),
    ("client_streaming_one_char_per_event", "EP", "docs/ENDPOINT_CLIENT.md", 118, "`stream_interval=1` (1 char per SSE chunk",
     [1], "characters per event", "streaming one character per event (Sec. IV-D)"),
    ("client_streaming_recv_limited", "EP", "docs/ENDPOINT_CLIENT.md", 1389, "recv-limited (main process fan-in bottleneck).",
     [], "", "limited by the main process's receive path (Sec. IV-D)"),
    ("drain_tail_up_to_an_hour", "EP", "examples/10_Agentic_Inference/README.md", 162, "In large runs this tail can last up to an hour",
     [], "", "this tail can last up to an hour (Sec. IV-A)"),
    ("agentic_dataset_trajectories", "EP", "examples/10_Agentic_Inference/README.md", 381, "contains 613 trajectories", [613],
     "conversations", "a fixed dataset of 613 multi-turn conversations (Sec. IV-C); also session_workload dataset_trajectories"),
]

R = {}
files = {}
for key, short, path, line, quote, nums, unit, wording in FACTS:
    if short == "PAGE":
        p = PAGE
        rel = str(p.relative_to(ROOT))
        commit = None
    else:
        p = source_file(short, path)
        rel = f"{SHORT[short]}@{REPO[SHORT[short]]['commit'][:12]}:{path}"
        commit = REPO[SHORT[short]]["commit"]
    lines = p.read_text(encoding="utf-8").splitlines()
    text = lines[line - 1]
    assert quote in text, f"{key}: quote not at {rel}:{line}\n  line: {text!r}\n  quote: {quote!r}"
    parsed = numbers_in(quote)
    for n in nums:
        assert any(abs(n - v) < 1e-9 for v in parsed), f"{key}: {n} not in quote numbers {parsed}"
    files[str(p.relative_to(ROOT))] = sha256(p)
    R[key] = {"value": [v for v in parsed if any(abs(v - n) < 1e-9 for n in nums)], "kind": "sourced",
              "unit": unit, "source": {"repo": SHORT.get(short, "archived page"), "commit": commit,
                                       "file": path or rel, "line": line, "quote": quote},
              "paper": wording}

R["summary"] = {"value": {"n_facts": len(FACTS), "n_files": len(files)}, "kind": "count"}


def git(*a):
    try:
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


man = {
    "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "script": str(pathlib.Path(__file__).resolve().relative_to(ROOT)),
    "script_sha256": sha256(__file__),
    "code_sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
    "command": "cd artifact/analyses/source_facts && /usr/local/bin/python3 analysis.py",
    "python": platform.python_version(), "platform": platform.platform(),
    "sources_manifest": {"path": str(MANIFEST.relative_to(ROOT)), "sha256": sha256(MANIFEST)},
    "inputs": {k: {"sha256": v} for k, v in sorted(files.items())},
}
OUT.write_text(json.dumps({"manifest": man, "results": R}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT, len(FACTS), "facts from", len(files), "files")
