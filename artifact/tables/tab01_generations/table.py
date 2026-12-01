#!/usr/bin/env python3
"""Writes the generations table (artifact/tables/tab01_generations/table_generations.tex) from
artifact/analyses/generations/results.json and artifact/analyses/suites_state/results.json only. No raw data is read
here and no data value is typed here.

Layout: double column (table*), one column per workload generation, where a generation is a workload
TYPE (Gen I Predictive, Gen II Generative, Gen III Stateful agentic; generations by-type keys) and an era is a span
of time dated by the round a type first entered. The SPEC CPU column of earlier rounds is dropped (the SPEC contrast
stays one sentence in the introduction). Rows fall in three groups separated by midrules: workloads, how serving
works, systems. Caption is one line; details live in the notes and the text. Every number is formatted from a
results key: counts as integers, shares with one decimal.
Run after the generations analysis: /usr/local/bin/python3 table.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import provenance  # noqa: E402
PROV = provenance.start(__file__, label="tab:generations")
OUT = os.path.join(HERE, "table_generations.tex")
R = json.load(open(os.path.join(ROOT, "artifact", "analyses", "generations", "results.json")))["results"]
V = lambda k: R[k]["value"]  # noqa: E731
S = json.load(open(os.path.join(ROOT, "artifact", "analyses", "suites_state", "results.json")))["results"]
SV = lambda k: S[k]["value"]  # noqa: E731

GR = V("gen_rounds")
D = V("gen_definitions")
REP = V("representative_workloads")
NEW = V("representative_new_workloads")
DESC = V("descriptive_cells")
G72 = V("ge72_share")
G3 = V("gen3_ge72_curves")
DOM = V("gen3_curves_on_72way_domain_hardware")
PREC = V("dominant_lowest_weight_precision")
TURN = V("turnover_24_months")
SPEC = V("spec_contrast")
NET = V("network_division_note")
EMPTY = ""
SP = SV("state_predictive")["inference_input_per_sample"]
SG = SV("state_generative")
SS = SV("state_stateful")
ES = SS["endpoints_sessions"]
CTX = ES["context_tokens_at_turn_median_of_point_medians"]
FE = SV("first_entry_by_suite")
ENTR = SV("entrants_by_suite")
ERA = SV("era_boundaries")
RD = SV("round_dates")
PUBN = SV("inference_public_names")
assert FE["training"]["generative"]["round"] == ENTR["training"][0]["entry_round"]
assert len(ERA["stateful_entry_years"]) == 1
assert min(RD["training"], key=lambda r: RD["training"][r]) == "v0.5" and min(RD["storage"], key=lambda r: RD["storage"][r]) == "v0.5"


def n(x):
    return "{:,}".format(int(x)).replace(",", "{,}")


def pct(x):
    return "%.1f\\%%" % x


def names(fams):
    return ", ".join(f["public_name"] for f in fams)


def years(g):
    return "%s to %s" % (GR[g]["first_date"][:4], GR[g]["last_date"][:4])


def rounds(g):
    return "%s to %s" % (GR[g]["all_rounds"][0], GR[g]["all_rounds"][-1])


def tex(s):
    return s.replace("%", "\\%")


assert not any(REP[g]["tie_at_third"] or NEW[g]["tie_at_third"] for g in ("gen1", "gen2"))
assert NEW["gen1"]["families"] == REP["gen1"]["families"]
g3_models = REP["gen3"]["families"]
assert len({f["score"] for f in g3_models}) == 1
p2, p3 = PREC["gen2"], PREC["gen3"]
assert not PREC["gen1"]["recorded"] and len(p2["classes"]) == 1 and len(p3["classes"]) == 1

# ---------------------------------------------------------------- generation = workload TYPE
# Columns are the three workload types (generations unit by-type keys, from suites_state types and era
# boundaries); Gen III counts Endpoints v1.0 multi-turn curves. Rows fall in three groups separated by midrules:
# the workloads, how serving works, and the systems.
TD = V("type_definitions")["names"]
ER = V("era_rounds")
RT = V("representative_by_type")
G72T = V("ge72_by_type")
G72TE = V("ge72_by_type_and_era")
PT = V("precision_by_type")
TT = V("turnover_24_months_by_type_in_force")  # half-life headline exit convention (was the last-round key)
ROWS_T = V("closed_dc_rows_by_type")
T3 = ("predictive", "generative", "stateful")
assert not any(RT[t]["tie_at_third"] for t in ("predictive", "generative"))
assert PT["predictive"]["classes"] == ["8-bit"] and PT["generative"]["classes"] == ["8-bit"]
first_llm = FE["inference"]["generative"]
g2_late = G72TE["generative"]["stateful"]
assert ER["stateful"]["closed_dc_rounds"] == [FE["inference"]["stateful"]["round"]]


def share(k, nn, p):
    # a share that rounds to 0.0% prints as below 0.1% (reader test)
    return "%s of %s (%s)" % (n(k), n(nn), pct(p) if p >= 0.05 else "$<$0.1\\%")


groups = [
    [  # workloads
        ("Era begins", [
            "%s (Inference %s)" % (ER["predictive"]["start_date"][:4], ER["predictive"]["all_rounds"][0]),
            "%s (Inference %s, %s)" % (first_llm["date"][:4], first_llm["round"], PUBN[first_llm["benchmarks"][0]]),
            "%s (Storage %s, Inference %s, Endpoints v1.0)" % (ERA["stateful_era_start"]["date"][:4],
                                                              FE["storage"]["stateful"]["round"],
                                                              FE["inference"]["stateful"]["round"])]),
        ("Most-run workloads", [
            names(RT["predictive"]["families"]), names(RT["generative"]["families"]),
            "%s (%d curves each)" % (names(g3_models), g3_models[0]["score"])]),
        ("Input per request", [
            "one input, such as a %d$\\times$%d image (%s) or a %d-token passage (%s)"
            % (SP["resnet50"]["image_pixels"][0], SP["resnet50"]["image_pixels"][1], PUBN["resnet50"],
               SP["bert"]["max_seq_len_tokens"], PUBN["bert"]),
            "a prompt of at most %s (%s) to %s tokens (%s)"
            % (n(SG["llm_max_input_tokens"]["llama2-70b"]["max_input_tokens"]), PUBN["llama2-70b"],
               n(SG["llm_max_input_tokens"]["llama3.1-405b"]["max_input_tokens"]), PUBN["llama3.1-405b"]),
            "a median context of %s to %s tokens per turn (median of each curve's timed-window load-point medians), from the only %d of %d curves that record input tokens, about %d turns per session"
            % (n(min(CTX.values())), n(max(CTX.values())), ES["curves_measuring_context"], ES["multiturn_curves"],
               round(ES["assistant_turns_per_session_mean"]))]),
        ("What it stresses (our reading)", [  # authors' characterization of each workload type
            "compute throughput and batching on small, stateless inputs",
            "memory bandwidth and capacity within one request, per-token latency, models larger than one device",
            "state kept across requests (KV capacity over turns and across memory tiers), routing each turn to its context, rack-scale service"]),
        ("Still measured 24 months after entry", [
            "%d of %d eligible workloads" % (TT["predictive"]["alive"], TT["predictive"]["followed"]),
            "%d of %d eligible workloads" % (TT["generative"]["alive"], TT["generative"]["followed"]),
            "not yet measurable"]),
    ],
    [  # how serving works
        ("Unit of work", [DESC["unit_of_work"][g]["text"] for g in ("gen1", "gen2", "gen3")]),
        ("State between requests", [DESC["state"][g]["text"] for g in ("gen1", "gen2", "gen3")]),
        ("Harness", [DESC["harness"][g]["text"] for g in ("gen1", "gen2", "gen3")]),
    ],
    [  # systems
        ("Results on 72 or more accelerators", [
            share(G72T["predictive"]["k"], G72T["predictive"]["n"], G72T["predictive"]["pct"]),
            "%s; %s in %s" % (share(G72T["generative"]["k"], G72T["generative"]["n"], G72T["generative"]["pct"]),
                               share(g2_late["k"], g2_late["n"], g2_late["pct"]), ER["stateful"]["closed_dc_rounds"][0]),
            "%d of %d multi-turn curves (at most %d accelerators); %d of %d use part of a 72-way rack-scale domain"
            % (G3["k"], G3["n"], G3["max_accelerators"], DOM["k"], DOM["n"])]),
        ("Lowest weight precision (%s to %s)" % (PT["predictive"]["rounds_recorded"][0],
                                                PT["predictive"]["rounds_recorded"][-1]), [
            "8-bit, %s of %s results" % (pct(PT["predictive"]["share_pct_by_class"]["8-bit"]), n(PT["predictive"]["total"])),
            "8-bit %s and 4-bit %s of %s results" % (pct(PT["generative"]["share_pct_by_class"]["8-bit"]),
                                                     pct(PT["generative"]["share_pct_by_class"]["4-bit"]),
                                                     n(PT["generative"]["total"])),
            "%s, %d of %d curves" % (p3["classes"][0], p3["count"], p3["total"])]),
    ],
]
assert PT["predictive"]["rounds_recorded"] == PT["generative"]["rounds_recorded"]

caption = "Three generations of AI serving workloads in MLPerf."
notes = ("\\textit{Notes.} Gen I and Gen II count Closed datacenter Inference results of that workload type in every "
         "round; Gen III counts Endpoints v1.0 multi-turn curves. Most-run workloads rank by submitters summed over rounds (Gen III by curves). A workload counts as measured until the round after its last result, and eligible workloads entered at least 24 months before the last round.")

head = ["", TD["predictive"], TD["generative"], TD["stateful"]]
L = ["% Generated by artifact/tables/tab01_generations/table.py from artifact/analyses/generations/results.json. "
     "Do not edit by hand.",
     "% source: artifact/analyses/generations/ and artifact/analyses/suites_state/ (input per request and other "
     "suites rows; keys listed in artifact/tables/tab01_generations/README.md)",
     "\\begin{table*}[t]",
     "\\centering",
     "\\caption{%s}" % caption,
     "\\label{tab:generations}",
     "\\scriptsize",
     "\\setlength{\\tabcolsep}{3.0pt}",
     "\\renewcommand{\\arraystretch}{1.0}",  # 1.1 -> 1.0 (layout only)
     "\\begin{tabularx}{\\textwidth}{@{}>{\\raggedright\\arraybackslash}p{2.6cm}"
     ">{\\raggedright\\arraybackslash}X>{\\raggedright\\arraybackslash}X"
     ">{\\raggedright\\arraybackslash}X@{}}",
     "\\toprule",
     " & ".join("\\textbf{%s}" % h for h in head) + " \\\\"]
for grp in groups:
    L.append("\\midrule")
    for label, cells in grp:
        assert len(cells) == 3, label
        L.append("%s & %s \\\\" % (label, " & ".join(tex(c) if "\\%" not in c else c for c in cells)))
L += ["\\bottomrule", "\\end{tabularx}", "\\par\\smallskip",
      "\\parbox{\\textwidth}{\\scriptsize %s}" % notes, "\\end{table*}"]
with open(OUT, "w") as f:
    f.write("\n".join(L) + "\n")
print("wrote", OUT)
PROV.write()
