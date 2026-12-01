"""Pareto region boundaries from M = max_supported_concurrency.

Plain arithmetic (banker's-rounding boundary algorithm), with no dependency on the
official submission_checker.
"""
import math


def compute_regions(M: int) -> dict[str, tuple[int, int]]:
    assert M > 32, f"M must be > 32, got {M}"
    I = math.log2(M - 32) / 3
    low = round(32 + 2 ** I)
    med = round(32 + 2 ** (2 * I))
    # Guard against degenerate boundaries (collide/invert) for very small M, which would
    # produce empty/inverted region ranges. All real M (>=16384) are far from this.
    assert 32 < low < med < M, f"degenerate region boundaries for M={M}: low={low} med={med}"
    return {
        "low_latency": (1, 32),
        "low_throughput": (33, low),
        "med_throughput": (low + 1, med),
        "high_throughput": (med + 1, M),
    }


def assign_region(c: int, regions: dict) -> str:
    for name, (lo, hi) in regions.items():
        if lo <= c <= hi:
            return name
    hi = regions["high_throughput"][1]
    if hi < c <= math.ceil(hi * 1.10):   # 10% high-throughput margin
        return "high_throughput"
    return "out_of_range"

