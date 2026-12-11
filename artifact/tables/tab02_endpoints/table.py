#!/usr/bin/env python3
"""Writes Table I (artifact/tables/tab02_endpoints/table_endpoints.tex) from results.json only. No raw data is read here.

layout, column width, one part: the v1.0 curves (cohort, submitter, model, accelerator class,
provisioned accelerators, workload type, points), with a one-line caption and a one-line note. The design
grid (part a) and the disaggregation column left the table (); the grid asserts still run.
Run after the endpoints analysis: /usr/local/bin/python3 table.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import provenance  # noqa: E402
PROV = provenance.start(__file__, label="tab:endpoints")
OUT = os.path.join(HERE, "table_endpoints.tex")
R = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"]
V = lambda k: R[k]["value"]  # noqa: E731
rows = V("table2_rows")
# models by public name, hardware by technology (endpoints display_names)
DN = V("display_names")
MNAME = {m: v["short"] for m, v in DN["models"].items()}
MFULL = {m: v["public_name"] for m, v in DN["models"].items()}
ACC_SHORT = {c: v["paper_label"] for c, v in DN["accelerator_classes"].items()}

# Neutral accelerator-class codes, assigned by first appearance in the stored row order (the same rule the
# interactivity unit repeats and asserts, so Acc-k means the same class in every figure and table).
ACC_CODE = {}
for r in rows:
    c = r["accel_class"]
    if c.startswith("CPU"):
        ACC_CODE[c] = "CPU"
    elif c not in ACC_CODE:
        ACC_CODE[c] = "Acc-%d" % (1 + sum(1 for v in ACC_CODE.values() if v != "CPU"))


def frac(k, n):
    return "all" if k == n else ("none" if k == 0 else "%d/%d" % (k, n))


def short_model(label):
    """'552B MoE' -> '552B', 'largest MoE' -> 'largest' (display only; every model is a mixture of experts)."""
    assert "MoE" in label, label
    return label.split(" ")[0]


def size_key(label):
    m = re.match(r"(\d+)B", label)
    return int(m.group(1)) if m else float("inf")


# ---------------- part (a): the design-dimension grid
cells = V("dimension_cells")
wl_c, wl_p = V("curve_workload_type_by_release"), V("point_workload_type_by_release")
scen = V("point_client_scenario_by_release")
status = V("point_status_by_release")
division = V("point_division_by_release")
REL = ["v0.7", "v1.0"]
# every point of both releases is Standardized and Available (asserted, so the grid can put them in one cell)
for rel in REL:
    assert list(division[rel]) == ["Standardized"] and list(status[rel]) == ["Available"], rel
    assert not any(k.split("|")[1] == "CoN" for k in cells[rel]), "no point records Client over Network"
assert set(scen["v1.0"]) == {"not recorded"}
assert set(scen["v0.7"]) <= {"CoP", "not recorded"}
assert not V("rules_system_desc_fields_scenario")["scenario_fields"]


def cp(rel, wl=None):
    c = sum(wl_c[rel].values()) if wl is None else wl_c[rel].get(wl, 0)
    p = sum(wl_p[rel].values()) if wl is None else wl_p[rel].get(wl, 0)
    return "%d / %d" % (c, p) if c else "none"


DAG = r"$^{\dagger}$"
grid = [
    r"Standardized & CoP & %s%s & %s \\" % (cp("v0.7"), DAG, cp("v1.0")),
    r"\quad multi-turn & & %s & %s \\" % (cp("v0.7", "multi-turn"), cp("v1.0", "multi-turn")),
    r"\quad single-turn & & %s & %s \\" % (cp("v0.7", "single-turn"), cp("v1.0", "single-turn")),
    r"Standardized & CoN & none & not offered \\",
    r"Serviced & CoN & none & not offered \\",
    r"RDI & CoP or CoN & none & not offered \\",
]

# ---------------- part (b): the 14 v1.0 curves, grouped by workload type, then model size
order = sorted(rows, key=lambda r: (not r["workload"].startswith("multi"), size_key(r["model_label"]),
                                    ACC_CODE[r["accel_class"]], r["cohort"], r["sub"]))
lines = []
for r in order:
    lines.append(" & ".join([
        r["cohort"][5:], r["sub"], MNAME[r["model"]], ACC_SHORT[r["accel_class"]],
        str(r["accelerators"]) if r["accelerators"] else "none",
        "multi" if r["workload"].startswith("multi") else "single", str(r["points"]),
    ]) + r" \\")

# the key is regrouped per panel as one glossary sentence each (caption density); same facts and values
legend_acc = "; ".join("%s (%s)" % (v, k) for k, v in ACC_CODE.items() if v != "CPU")  # kept for audit; not printed


def acc_parts(c):
    mem, kind, n = re.match(r"([\d.-]+)~GB (HBM\w+), (\d+) per", c).groups()
    dom = re.search(r"(\d+)-way domain", c)
    return mem, kind, n, (dom.group(1) if dom else None)


# Accelerator glossary built from the stored class strings (no value typed here). The rack-scale classes share
# GPU count, capacity, and domain size (asserted) and differ only in memory type.
trays = [c for c in ACC_CODE if "domain" in c]
tp = [acc_parts(c) for c in trays]
assert len({(m, n, d) for m, _, n, d in tp}) == 1, tp
others = [c for c in ACC_CODE if c not in trays and not c.startswith("CPU")]
cpu = [c for c in ACC_CODE if c.startswith("CPU")]
assert len(cpu) == 1 and "2 sockets" in cpu[0]
parts = ["rack-scale tray of %s accelerators with %s~GB each in a %s-accelerator domain, %s (%s)" % (
    tp[0][2], tp[0][0], tp[0][3], " or ".join(k for _, k, _, _ in tp), " and ".join(ACC_SHORT[c] for c in trays))]
for c in others:
    m, k, n, _ = acc_parts(c)
    parts.append("server of %s accelerators with %s~GB %s each (%s)" % (n, m, k, ACC_SHORT[c]))
parts.append("two-socket server without accelerators (%s)" % ACC_SHORT[cpu[0]])
legend_acc_r15 = ", ".join(parts[:-1]) + ", or " + parts[-1]
mods = sorted({r["model"] for r in rows}, key=lambda m: (
    not next(r for r in rows if r["model"] == m)["workload"].startswith("multi"),
    size_key(next(r for r in rows if r["model"] == m)["model_label"])))
legend_mod_r15 = ", ".join("%s is %s" % (MNAME[m], MFULL[m]) for m in mods if MNAME[m] != MFULL[m])
n_c, n_p = V("n_curves"), V("n_points")
v07_cop, v07_n = scen["v0.7"].get("CoP", 0), sum(scen["v0.7"].values())
# part (a) is dropped (the text says v1.0 opens one cell); the curve list keeps seven
# short columns, a one-line caption, and a one-line note. The accelerator and model glossaries above stay computed
# (and asserted) for the text and the audit, but only the tray definition is printed.
tex = r"""% Generated by artifact/tables/tab02_endpoints/table.py from artifact/analyses/endpoints/results.json. Do not edit by hand.
\begin{table}[t]
\centering
\caption{The """ + str(n_c) + r""" \Endpoints v1.0 load curves, with submitters anonymized. A tray platform joins """ + str(tp[0][2]) + r"""-accelerator trays in one """ + str(tp[0][3]) + r"""-accelerator domain, and Tray B is a newer accelerator generation than Tray A. Servers A and B hold eight accelerators each, of different models. Cohort 11-C0 is 2026-11-C0.}
\label{tab:endpoints}
\scriptsize
\setlength{\tabcolsep}{3.0pt}
\renewcommand{\arraystretch}{1.08}
\begin{tabular}{@{}lllllrr@{}}
\toprule
\textbf{Cohort} & \textbf{Submitter} & \textbf{Model} & \textbf{Platform} & \textbf{Accel.} & \textbf{Turns} & \textbf{Points} \\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(tex)
print("wrote", OUT)
PROV.write()
