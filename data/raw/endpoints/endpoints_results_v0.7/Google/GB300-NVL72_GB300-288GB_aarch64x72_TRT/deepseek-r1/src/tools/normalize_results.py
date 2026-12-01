"""Reduce every results/point_<C>/ to the canonical contract (D4/D5/D6):
   - results_summary.json  (rename result_summary.json -> it if the
     canonical name is missing, i.e. GB300 dsr1)
   - accuracy/.gitkeep  (empty placeholder)

Removes (per D5/D6): mlperf_endpoints_log_detail.json, redundant result_summary.json,
system_desc.json, the nested results/ subdir, results.json, report.txt, summary.csv.

NEVER edits a measurement file's *contents* — it only renames result_summary.json to
the canonical name (byte-for-byte) and deletes the non-canonical extras. Idempotent.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PARETO = REPO / "NVIDIA" / "pareto"
CANON = "results_summary.json"
DROP = {
    "mlperf_endpoints_log_detail.json",
    "system_desc.json",
    "result_summary.json",
    "results.json",
    "report.txt",
    "summary.csv",
}


def normalize(pdir: Path) -> None:
    canon = pdir / CANON
    rs = pdir / "result_summary.json"
    if not canon.exists() and rs.exists():
        rs.rename(canon)                 # GB300 dsr1: result_summary.json -> canonical (content unchanged)
    for f in list(pdir.iterdir()):       # materialize: we mutate the dir below
        if f.is_dir() and f.name == "results":
            for sub in sorted(f.rglob("*"), reverse=True):
                if sub.is_file():
                    sub.unlink()
            for sub in sorted(f.glob("**/*"), reverse=True):
                if sub.is_dir():
                    sub.rmdir()
            f.rmdir()
        elif f.is_file() and f.name in DROP:
            f.unlink()
    (pdir / "accuracy").mkdir(exist_ok=True)
    (pdir / "accuracy" / ".gitkeep").touch()
    assert canon.exists(), f"{pdir}: missing {CANON} after normalize"


if __name__ == "__main__":
    n = 0
    for pdir in sorted(PARETO.glob("*/*/results/point_*")):
        normalize(pdir)
        n += 1
        print("normalized", pdir.relative_to(REPO))
    print(f"normalized {n} result dirs")

