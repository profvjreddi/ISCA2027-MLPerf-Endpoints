"""Structural lint for the refactored tree (repo conventions, not the official checker).

Checks:
 - no non_pareto anywhere under NVIDIA/
 - every results/point_<C>/ holds exactly results_summary.json + config.yaml + accuracy/
   at the point root; accuracy/ may contain results.json when an accuracy phase ran
 - every result point has a 1:1 src/configs/.../point_<C>/ dir
 - points/ set == results/ set per combo
 - point-set consistency: src/configs point dirs without a matching result are surfaced
   as a non-fatal WARNING (e.g. a WIP/unmeasured concurrency intentionally kept) so an
   accidental orphan can't slip into a partner drop unnoticed. Counts are derived from the
   tree, never hardcoded.
 - points/ is freshly regenerable (generate_points --check finds no drift)

Exit 0 = clean, 1 = problems. Warnings do not affect the exit code.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.generate_points import write_points   # noqa: E402

REPO = Path(__file__).resolve().parents[3]
PARETO = REPO / "NVIDIA" / "pareto"
CONFIGS = REPO / "NVIDIA" / "src" / "configs"
ALLOWED = {"results_summary.json", "config.yaml", "accuracy"}


def main() -> int:
    errs: list[str] = []
    warns: list[str] = []
    if list(PARETO.rglob("non_pareto")):
        errs.append("non_pareto dirs still present under NVIDIA/")
    for res in sorted(PARETO.glob("*/*/results")):
        sys_id, model = res.parts[-3], res.parts[-2]
        pts = {p.stem for p in (res.parent / "points").glob("point_*.yaml")}
        rds = {d.name for d in res.glob("point_*")}
        if pts != rds:
            errs.append(f"{sys_id}/{model}: points {sorted(pts)} != results {sorted(rds)}")
        for d in res.glob("point_*"):
            stray = {x.name for x in d.iterdir()} - ALLOWED
            if stray:
                errs.append(f"{d.relative_to(REPO)}: stray {sorted(stray)}")
            if not (d / "results_summary.json").is_file():
                errs.append(f"{d.relative_to(REPO)}: missing results_summary.json")
            if not (d / "accuracy").is_dir():
                errs.append(f"{d.relative_to(REPO)}: missing accuracy/ placeholder")
            if not (CONFIGS / sys_id / model / d.name).is_dir():
                errs.append(f"{d.relative_to(REPO)}: missing src/configs mirror")
    # Point-set consistency from the other direction: a src/configs/<combo>/point_<C>/ with
    # no matching results/point_<C>/ is an orphan config (e.g. a WIP concurrency kept on
    # purpose). Non-fatal, but surfaced so it can't silently ship in a partner drop. Derived
    # from the tree — no hardcoded point counts.
    for cfg_combo in sorted(CONFIGS.glob("*/*")):
        sys_id, model = cfg_combo.parts[-2], cfg_combo.parts[-1]
        cfg_pts = {d.name for d in cfg_combo.glob("point_*") if d.is_dir()}
        res_dir = PARETO / sys_id / model / "results"
        res_pts = {d.name for d in res_dir.glob("point_*")} if res_dir.exists() else set()
        orphans = cfg_pts - res_pts
        if orphans:
            warns.append(f"{sys_id}/{model}: src/configs without results (WIP?): {sorted(orphans)}")

    drift = write_points(check=True)
    if drift:
        errs.append(f"points stale ({len(drift)}): run generate_points.py")
    for w in warns:
        print("WARN:", w)
    for e in errs:
        print("FAIL:", e)
    print("OK" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())

