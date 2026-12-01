"""Derive plot/point metrics from a single results_summary.json.

All fields are computable from the summary alone + (total_gpus, concurrency).
Emits BOTH tps_per_user definitions (plan resolved-decision #1):
  tps_per_user_sys  = system_tps / concurrency   (Plot 2 x-axis)
  tps_per_user_tpot = 1000 / tpot_p50_ms         (Plot 1 x-axis, SemiAnalysis/DLSim-aligned)

Percentile keys differ across models — gpt-oss uses "95" / "50", GB300 dsr1 uses
"95.0" / "50.0" — so percentiles are matched by NUMERIC value, not string key.
"""
import json
from pathlib import Path


def _pct_ms(block: dict, pct: float) -> float:
    """Percentile (ns) -> ms, matching the percentile key by numeric value
    so both "95" and "95.0" key formats resolve."""
    pmap = {float(k): v for k, v in block["percentiles"].items()}
    return round(pmap[float(pct)] / 1e6, 6)


def metrics_from_summary(path, total_gpus: int, concurrency: int) -> dict:
    d = json.loads(Path(path).read_text())
    duration_s = d["duration_ns"] / 1e9
    osl = d["output_sequence_lengths"]
    system_tps = osl["total"] / duration_s
    tpot_p50 = _pct_ms(d["tpot"], 50)
    return {
        "tps_per_gpu": system_tps / total_gpus,
        "tps_per_user_sys": system_tps / concurrency,
        "tps_per_user_tpot": (1000.0 / tpot_p50) if tpot_p50 > 0 else None,
        "system_tps_derived": system_tps,
        "output_tps": system_tps,
        "osl_mean": osl.get("avg"),
        "ttft_p50_ms": _pct_ms(d["ttft"], 50),
        "ttft_p95_ms": _pct_ms(d["ttft"], 95),
        "ttft_p99_ms": _pct_ms(d["ttft"], 99),
        "tpot_p50_ms": tpot_p50,
        "tpot_p95_ms": _pct_ms(d["tpot"], 95),
        "throughput_req_per_s": d["n_samples_completed"] / duration_s,
        "duration_s": duration_s,
        "n_samples_completed": d["n_samples_completed"],
    }

