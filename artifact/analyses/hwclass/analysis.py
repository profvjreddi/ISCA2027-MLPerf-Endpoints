#!/usr/bin/env python3
"""Hardware classes and diversity unit.

Reads only files under data/raw (read-only). Writes, next to this script:
  hwclass_map.csv  author-constructed mapping of every distinct normalized accelerator string (and the host-processor
                   string of rows that declare no accelerator) to a hardware class, with basis, evidence, confidence
  results.json     every number this unit reports, each with kind, N, filter and source
No outcome number is typed by hand. The class rules below are author judgments (kind = constructed); every count is
computed from the raw rows after applying them. results.json holds no vendor or product names by design; the map
CSV (internal working file) does.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import csv
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

import pandas as pd

sys.path.insert(0, os.path.join(_PAPER_ROOT, "artifact", "common"))
from inference_rows import load_inference  # noqa: E402

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
MAP_OUT = os.path.join(HERE, "hwclass_map.csv")

INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "training": "training/mlperf_training_all_versions.csv",
    "hpc": "hpc/mlperf_hpc_all_versions.csv",
    "mobile": "mobile/mlperf_mobile_public.csv",
    "tiny": "tiny/mlperf_tiny_public.csv",
    "automotive": "automotive_and_algoperf/mlperf_automotive_v0.5.csv",
}
SUITES = ["inference", "training", "hpc", "mobile", "tiny", "automotive"]
CLASSES = ["GPU", "ASIC", "FPGA", "NPU/DSP", "CPU-only", "microcontroller", "other/unknown"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None, field_kinds=None, formula=None,
        assumptions=None):
    """kind: count (rows/results/distinct strings counted after the class map), derived (computed from counts, with
    formula), constructed (a mapping or rule made by the authors), declared (a value a raw file states)."""
    rec = {"value": value, "kind": kind}
    for k, v in (("field_kinds", field_kinds), ("formula", formula), ("N", n), ("filter", filt), ("source", source),
                 ("assumptions", assumptions), ("note", note)):
        if v is not None:
            rec[k] = v
    R[key] = rec


# ------------------------------------------------------------------ normalizers (same rules as analysis/corpus)
def norm_org(s):
    if s is None or pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


MISSING = {"", "na", "n/a", "none", "null", "nan", "-", "--", "0"}


def clean_str(x):
    if x is None or pd.isna(x):
        return None
    x = str(x).strip()
    return None if x.lower() in MISSING else x


def norm_l1(x):
    """corpus norm_l1: lowercase, drop (r)/(tm) and non-ASCII, keep letters and digits. The map key."""
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", "").replace("(tm)", "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", x) or None


def text_of(x):
    """Readable form the class rules match on: lowercase ASCII, marks removed, whitespace collapsed."""
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", " ").replace("(tm)", " ").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", x).strip()


ACC_STRIP_WORDS = {"virtualized", "sxm", "sxm2", "sxm3", "sxm4", "sxm5", "pcie", "pci", "nvl", "hhhl", "fhfl", "cts",
                   "hbm3", "hbm3e", "hbm", "dlc", "mig", "gpu", "server", "edition", "tensor", "core", "superchip",
                   "accelerator", "ai", "processor", "graphics", "power", "cap",
                   "nvidia", "tesla", "amd", "instinct", "intel", "qualcomm", "google", "xilinx", "arm", "habana",
                   "huawei", "graphcore", "samsung", "furiosaai", "moffett", "untetherai", "sapeon", "neuchips",
                   "centaur", "syntiant", "silicon", "labs", "maxsun", "ms"}


def acc_l2(x):
    """corpus acc_l2 (sensitivity): also drops memory sizes, wattage, clocks, form factor and company words."""
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", " ").replace("(tm)", " ").encode("ascii", "ignore").decode()
    x = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", x)
    x = re.sub(r"[-_/,;:+&]", " ", x)
    x = re.sub(r"\b\d+(\.\d+)?\s*(gb|g|gib|w|mhz|ghz|v)\b", " ", x)
    toks = [t for t in re.split(r"\s+", x) if t and t not in ACC_STRIP_WORDS]
    return re.sub(r"[^a-z0-9]", "", "".join(toks)) or None


# ------------------------------------------------------------------ load suites (same universe as corpus div_*)
# Same Inference rows as corpus (v0.5 from the Tableau export): artifact/common/inference_rows.py
d, _v05 = load_inference(RAW)
d["release_date"] = pd.to_datetime(d["release_date"])
d["org"] = d.organization.map(norm_org)
INF_ROUNDS = list(d.groupby("release")["release_date"].first().sort_values().index)

t = pd.read_csv(RAW + INPUTS["training"], low_memory=False)
t["release_date"] = pd.to_datetime(t["release_date"])
tab = t[t.source.str.startswith("mlcommons")].copy()
hp = t[~t.source.str.startswith("mlcommons")].copy()
HPCA_TRN = [(r"ssd", "ssd_resnet34"), (r"mask", "maskrcnn"), (r"mini", "minigo"), (r"resnet", "resnet50"),
            (r"nmt", "gnmt"), (r"transformer", "transformer"), (r"ncf", "ncf")]


def hmap(b):
    b = str(b).lower()
    for pat, v in HPCA_TRN:
        if re.search(pat, b):
            return v
    return b


hp["canonical_benchmark"] = hp["canonical_benchmark"].map(hmap)
_k = lambda df: list(zip(df["round"], df["public_id"].astype(str), df["canonical_benchmark"],
                         df["minutes"].astype(float).round(3)))
_tk = set(_k(tab))
T = pd.concat([tab, hp[[k not in _tk for k in _k(hp)]]], ignore_index=True)
T["org"] = T.submitter.map(norm_org)
T = T[T.org != "reference"]
TRN_ROUNDS = list(T.groupby("round")["release_date"].first().sort_values().index)

h = pd.read_csv(RAW + INPUTS["hpc"])
h["org"] = h.submitter.map(norm_org)
h["scaling_mode"] = h.units.fillna("").astype(str).str.lower().map(lambda u: "strong" if "minute" in u else "weak")
HPC_ROUNDS = list(h.groupby("round").release_date.first().sort_values().index)


def vsort(vs):
    return sorted(vs, key=lambda v: [int(x) for x in v.lstrip("v").split(".")])


mo = pd.read_csv(RAW + INPUTS["mobile"])
mo["org"] = mo.Organization.map(norm_org)
ti = pd.read_csv(RAW + INPUTS["tiny"])
ti["org"] = ti.Organization.map(norm_org)
ti = ti[~(ti.Division.str.lower().eq("closed") & ti.Organization.astype(str).str.contains("reference", case=False))]
mo = mo[~(mo.Division.str.lower().eq("closed") & mo.Organization.astype(str).str.contains("reference", case=False))]
a = pd.read_csv(RAW + INPUTS["automotive"])
a["org"] = a.Submitter.map(norm_org)

F = {"inference": d, "training": T, "hpc": h, "mobile": mo, "tiny": ti, "automotive": a}
ROUND_COL = {"inference": "release", "training": "round", "hpc": "round", "mobile": "version", "tiny": "version",
             "automotive": "version"}
ROUNDS = {"inference": INF_ROUNDS, "training": TRN_ROUNDS, "hpc": HPC_ROUNDS, "mobile": vsort(mo.version.unique()),
          "tiny": vsort(ti.version.unique()), "automotive": sorted(a.version.astype(str).unique())}
DIV_COL = {"inference": "division", "training": "division", "hpc": "division", "mobile": "Division",
           "tiny": "Division", "automotive": "Category"}
SYS_COL = {"inference": "system_name", "training": "system", "hpc": "system", "mobile": "SystemName",
           "tiny": "SystemName", "automotive": "System"}
ACC_COL = {"inference": "accelerator", "training": "accelerator", "hpc": "accelerator",
           "mobile": "accelerator_model_name", "tiny": "accelerator_model_name", "automotive": "Accelerator"}
CPU_COL = {"inference": "host_cpu", "training": "host_processor", "hpc": "host_processor",
           "mobile": "host_processor_model_name", "tiny": "host_processor_model_name", "automotive": "Processor"}
RESULT_KEYS = {  # corpus RESULT_KEYS; automotive has none, so one row = one result (corpus auto_rows)
    "inference": ["release", "track", "public_id", "system_name", "model_raw", "scenario", "accuracy"],
    "training": ["round", "public_id", "system", "canonical_benchmark"],
    "hpc": ["round", "public_id", "system", "benchmark", "scaling_mode"],
    "mobile": ["version", "Public ID", "SystemName", "Model", "Scenario"],
    "tiny": ["version", "Public ID", "SystemName", "Model"],
    "automotive": None,
}
for su in SUITES:
    F[su] = F[su].copy()
    F[su]["_round"] = F[su][ROUND_COL[su]].astype(str)
    F[su]["_closed"] = F[su][DIV_COL[su]].astype(str).str.lower().eq("closed")
    # hardware key of the row: the accelerator string when present, else the host-processor string
    acc = pd.Series([clean_str(x) for x in F[su][ACC_COL[su]].tolist()], dtype=object)
    cpu = pd.Series([clean_str(x) for x in F[su][CPU_COL[su]].tolist()], dtype=object)
    F[su]["_field"] = ["accelerator" if x is not None else ("host" if c is not None else "none")
                       for x, c in zip(acc.tolist(), cpu.tolist())]
    F[su]["_key"] = [norm_l1(x) if fld == "accelerator" else (norm_l1(c) if fld == "host" else None)
                     for x, c, fld in zip(acc.tolist(), cpu.tolist(), F[su]["_field"].tolist())]
    F[su]["_raw"] = [x if fld == "accelerator" else (c if fld == "host" else None)
                     for x, c, fld in zip(acc.tolist(), cpu.tolist(), F[su]["_field"].tolist())]

# ------------------------------------------------------------------ distinct strings + in-data evidence
strings = {}  # (field, key) -> dict(raw, text, suites Counter, systems set)
for su in SUITES:
    f = F[su]
    for fld, key, raw, sysn in zip(f._field, f._key, f._raw, f[SYS_COL[su]]):
        if fld == "none" or key is None:
            continue
        s = strings.setdefault((fld, key), {"raw": raw, "text": text_of(raw), "suites": Counter(), "systems": set()})
        s["suites"][su] += 1
        s["systems"].add(str(sysn).lower())

# Class keywords: a string that contains one of these names its class itself (evidence = in_string).
CLASS_KW = {"GPU": r"\bgpu\b|graphics|\bgfx\b", "FPGA": r"fpga", "NPU/DSP": r"\bnpu\b|\bdsp\b|signal processor",
            "ASIC": r"\btpu", "CPU-only": r"\bcpu\b", "microcontroller": r"\b32-bit\b"}


def model_tokens(txt):
    """Part-number-like tokens (letters+digits or 3+ digits), memory/clock/power tokens dropped."""
    toks = set(re.split(r"[^a-z0-9]+", txt))
    out = set()
    for x in toks:
        if len(x) < 3 or not re.search(r"\d", x):
            continue
        if re.fullmatch(r"\d+(gb|g|gib|w|mhz|ghz|v|nm|bit|mac|core|x)", x):  # memory, power, clock, size tokens
            continue
        out.add(x)
    return out


kw_tokens = defaultdict(set)  # class -> part tokens seen in strings that name that class in the string
for (fld, key), s in strings.items():
    for cl, kw in CLASS_KW.items():
        if re.search(kw, s["text"]):
            kw_tokens[cl] |= model_tokens(s["text"])

# Rules: (field, regex on text_of(raw), class, basis, confidence, evidence). First match wins. Author-constructed.
# evidence: in_string (the string names the class), system_name (every row's system name says fpga, checked in
# code), documented_family (widely documented product family; may be upgraded to corpus_cooccurrence below),
# submitter_context (inferred from the same submitter's other strings), isa_extension, declared_fields (the
# row declares a host processor and no accelerator).
RULES = [
    ("accelerator", r"fpga", "FPGA", "string contains 'fpga'", "high", "in_string"),
    ("accelerator", r"alveo|vck5000|u280|zynq|xc7z|artix", "FPGA",
     "documented FPGA / adaptive-SoC family (Alveo, Versal VCK5000, Zynq, XC7Z, Artix-7)", "high", "documented_family"),
    ("accelerator", r"dpucvdx8g", "FPGA", "documented soft DPU core for adaptive SoCs (DPUCVDX8G)", "medium",
     "documented_family"),
    ("accelerator", r"^neuchips recaccel$", "FPGA",
     "same submitter's earlier string is 'RecAccel-FPGA' (v0.7); its ASIC part carries the N3000 name from v3.0",
     "low", "submitter_context"),
    ("accelerator", r"\btpu", "ASIC", "string contains 'tpu' (custom tensor ASIC)", "high", "in_string"),
    ("accelerator", r"coral", "ASIC", "documented Edge TPU USB accelerator", "high", "documented_family"),
    ("accelerator", r"kryo.*\bcpu\b", "CPU-only", "accelerator field names a CPU", "high", "in_string"),
    ("accelerator", r"^npu|\bnpu\b|neural-art", "NPU/DSP", "string names an NPU (mobile/edge SoC unit list or NPU)",
     "high", "in_string"),
    ("accelerator", r"\bdsp\b|signal processor", "NPU/DSP", "string names a DSP / signal processor", "high",
     "in_string"),
    ("accelerator", r"hexagon", "NPU/DSP", "documented mobile SoC DSP/NPU family (Hexagon)", "high",
     "documented_family"),
    ("accelerator", r"\bapu\b", "NPU/DSP", "documented mobile SoC AI processing unit (APU)", "medium",
     "documented_family"),
    ("accelerator", r"andla|anpu|\bne16\b|nnpa|syntiant core|\bmvp\b|sensing hub", "NPU/DSP",
     "documented MCU-attached neural / matrix-vector unit (AnDLA, ANPU, NE16, NNPA, Syntiant Core, MVP, Sensing Hub)",
     "medium", "documented_family"),
    ("accelerator", r"risc-v [pv] extension", "microcontroller",
     "field names an ISA extension of the host core, not a separate unit", "medium", "isa_extension"),
    ("accelerator", r"\bgpu\b|graphics", "GPU", "string contains 'gpu' or 'graphics'", "high", "in_string"),
    ("accelerator", r"geforce|quadro|radeon|\bmali\b|adreno|titan|\barc\b|tensorflow-metal", "GPU",
     "documented GPU family (GeForce, Quadro, Radeon, Mali, Adreno, TITAN, Arc; Metal is a GPU API)", "high",
     "documented_family"),
    ("accelerator", r"jetson|xavier|orin|thor", "GPU",
     "documented embedded SoC family whose AI engine in these systems is the integrated GPU (it also carries DLA units)",
     "medium", "documented_family"),
    ("accelerator", r"br104", "GPU", "documented general-purpose GPU card (BR104)", "medium", "documented_family"),
    ("accelerator", r"nvidia|tesla|\b[abhklptv]\d{1,3}[a-z]?\b|\bgb\d{2,3}\b|\bgh200\b|\brtx\b|rubin|\bvr200\b", "GPU",
     "documented data-center / workstation GPU family", "high", "documented_family"),
    ("accelerator", r"instinct|\bmi\d{3}", "GPU", "documented data-center GPU family (Instinct MI)", "high",
     "documented_family"),
    ("accelerator", r"gaudi|goya|inferentia|\bipu\b|ascend|davinci|hanguang|cloud ai 100|warboy|renegade|moffett|"
                    r"rbln|sapeon|untether|speedai|recaccel n3000|centaur|nervana|hailo|mlsoc", "ASIC",
     "documented custom AI accelerator family", "high", "documented_family"),
    ("host", r"\[gpu\]", "GPU", "host string marks the integrated GPU '[GPU]' and no discrete accelerator is declared",
     "medium", "in_string"),
    ("host", r"^undefined$", "other/unknown", "host string is 'undefined'", "high", "in_string"),
    ("host", r"cortex-m|\brv32|rh850|renesas rx|32-bit", "microcontroller",
     "documented microcontroller core family (Cortex-M, RV32, RH850, RX)", "high", "documented_family"),
    ("host", r"^risc-v$", "microcontroller", "bare 'RISC-V' in Tiny; core class not stated", "low",
     "documented_family"),
    ("host", r"bcm2711|risc-v 64|ax45mp|ax46mpv|c906", "CPU-only",
     "documented 64-bit application-class core (BCM2711, RV64GC, AX45MP/AX46MPV, C906)", "medium",
     "documented_family"),
    ("host", r".", "CPU-only", "host processor with no accelerator declared", "high", "declared_fields"),
]

# FPGA development boards named in system names without the word 'fpga' (Xilinx/AMD evaluation boards and similar).
FPGA_BOARD = r"\b(zcu\d{3}|vcu\d{3}|vck\d{3}|kcu\d{3}|kc705|arty|zybo|zedboard|pynq|ultra96)\b"
# Judgment calls flagged in the map without a class change (key -> extra basis text, confidence).
JUDGMENT = {
    ("accelerator", "npu30"): (
        "judgment call: the system name says cloud server, but the host string names an edge SoC whose NPU is "
        "on-die, so the unit is kept NPU/DSP (an SoC unit) rather than ASIC; 3 Open Inference rows only", "medium"),
}

MAP = {}
for (fld, key), s in sorted(strings.items()):
    txt = s["text"]
    cls = basis = conf = ev = None
    for rf, pat, c, b, cf, e in RULES:
        if rf == fld and re.search(pat, txt):
            cls, basis, conf, ev = c, b, cf, e
            break
    if cls is None:
        cls, basis, conf, ev = "other/unknown", "no rule matched", "low", "none"
    # in-data evidence from the system name: every row of this accelerator string has 'fpga' in its system name.
    # It overrides an ASIC or unknown assignment (a prototype on an FPGA); for an ISA extension of a core that is
    # prototyped on an FPGA board the class stays microcontroller and the confidence drops to low.
    # FPGA-prototype rule: an accelerator string whose every row runs on an FPGA (system name says 'fpga', or names an
    # FPGA development board) is an FPGA prototype. It overrides ASIC, NPU/DSP or unknown; an ISA extension of the
    # host core stays microcontroller (low confidence).
    sys_word = all("fpga" in x for x in s["systems"])
    sys_board = all(re.search(FPGA_BOARD, x) for x in s["systems"])
    base = fld == "accelerator" and not re.search("fpga", txt)
    sys_fpga = base and (sys_word or sys_board)
    if sys_fpga and cls in ("ASIC", "NPU/DSP", "other/unknown"):
        why = "every row's system name contains 'fpga'" if sys_word else \
            "every row's system name is an FPGA development board (FPGA-prototype rule)"
        cls, basis, conf, ev = "FPGA", why + " (overrides " + basis + ")", "high" if sys_word else "medium", \
            "system_name"
    elif base and sys_word and cls != "FPGA":
        basis += "; every row's system name contains 'fpga' (core prototyped on an FPGA board)"
        conf = "low"
    if ev == "documented_family" and cls in kw_tokens and (model_tokens(txt) & kw_tokens[cls]):
        shared = sorted(model_tokens(txt) & kw_tokens[cls])
        ev = "corpus_cooccurrence"
        basis += f"; part token(s) {', '.join(shared)} also appear in a corpus string that names the class"
    if (fld, key) in JUDGMENT:
        basis += "; " + JUDGMENT[(fld, key)][0]
        conf = JUDGMENT[(fld, key)][1]
    MAP[(fld, key)] = {"class": cls, "basis": basis, "confidence": conf, "evidence": ev}

with open(MAP_OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["string", "class", "basis", "confidence", "evidence", "field", "example_raw", "suites", "rows", "kind"])
    for (fld, key), s in sorted(strings.items(), key=lambda kv: (kv[0][0], MAP[kv[0]]["class"], kv[0][1])):
        m = MAP[(fld, key)]
        w.writerow([key, m["class"], m["basis"], m["confidence"], m["evidence"], fld, s["raw"],
                    ";".join(f"{k}:{v}" for k, v in sorted(s["suites"].items())), sum(s["suites"].values()),
                    "constructed"])

for su in SUITES:
    F[su]["_class"] = [MAP[(fl, k)]["class"] if fl != "none" else "other/unknown"
                       for fl, k in zip(F[su]._field, F[su]._key)]

# ------------------------------------------------------------------ map summary
by_field_class = {fld: {c: sum(1 for (f_, _), m in MAP.items() if f_ == fld and m["class"] == c) for c in CLASSES}
                  for fld in ("accelerator", "host")}
put("map_strings", {"accelerator": sum(by_field_class["accelerator"].values()), "host": sum(by_field_class["host"].values()),
                    "total": len(MAP)}, "count", source="all six suite files",
    filt="distinct norm_l1 strings: accelerator column on rows that declare one; host-processor column on rows that "
         "declare no accelerator", note="the map file is hwclass_map.csv (constructed)")
put("map_strings_by_field_class", by_field_class, "constructed", field_kinds={"*.*": "count"},
    note="counts of distinct strings per author-assigned class")
put("map_confidence", dict(Counter(m["confidence"] for m in MAP.values())), "constructed",
    field_kinds={"*": "count"}, n=len(MAP))
put("map_evidence", dict(Counter(m["evidence"] for m in MAP.values())), "constructed", field_kinds={"*": "count"},
    n=len(MAP), note="in_string: the string names the class; system_name: every row's system name says fpga or "
                     "names an FPGA development board; "
                     "corpus_cooccurrence: a part token of the string also appears in another corpus string that "
                     "names the class; documented_family: outside product documentation only; submitter_context; "
                     "isa_extension")
put("map_unmatched", sum(1 for m in MAP.values() if m["basis"] == "no rule matched"), "count")
rows_cover = {su: {"accelerator": int((F[su]._field == "accelerator").sum()), "host_only": int((F[su]._field == "host").sum()),
                   "neither": int((F[su]._field == "none").sum()), "rows": int(len(F[su]))} for su in SUITES}
put("row_hardware_field_coverage", rows_cover, "count",
    filt="corpus universe rows (all divisions; Training deduplicated, Reference excluded; Closed reference rows of "
         "Mobile and Tiny excluded)", note="rows with neither string are class other/unknown (hardware not recorded)")
lowconf_rows = {su: int(sum(MAP[(fl, k)]["confidence"] == "low" for fl, k in zip(F[su]._field, F[su]._key)
                            if fl != "none")) for su in SUITES}
put("rows_on_low_confidence_strings", lowconf_rows, "count")

# ------------------------------------------------------------------ distinct accelerators per class
acc_l1 = defaultdict(set)
acc_2 = defaultdict(set)
host_l1 = defaultdict(set)
acc_l1_suite = {su: defaultdict(set) for su in SUITES}
for (fld, key), s in strings.items():
    c = MAP[(fld, key)]["class"]
    if fld == "accelerator":
        acc_l1[c].add(key)
        acc_2[c].add(acc_l2(s["raw"]))
        for su in s["suites"]:
            acc_l1_suite[su][c].add(key)
    else:
        host_l1[c].add(key)
put("distinct_accelerator_strings_per_class", {
    "l1": {c: len(acc_l1[c]) for c in CLASSES}, "l2": {c: len(acc_2[c]) for c in CLASSES},
    "l1_total": sum(len(v) for v in acc_l1.values()), "l2_total": len(set().union(*acc_2.values())),
    "by_suite_l1": {su: {c: len(acc_l1_suite[su][c]) for c in CLASSES} for su in SUITES}},
    "count", source="all six suite files", filt="accelerator strings only (rows that declare an accelerator)",
    note="distinct name strings, not distinct chips: l1 (norm_l1) keeps SKU/memory/partition variants apart (upper "
         "bound); l2 (acc_l2) merges most. A string naming several units (mobile 'NPU; CPU; GPU') or two GPU families "
         "is one string. l2_total can be below the sum of per-class l2 if one l2 name spans classes")
put("distinct_host_strings_per_class_cpu_only_rows", {c: len(host_l1[c]) for c in CLASSES}, "count",
    filt="host-processor strings of rows that declare no accelerator")


CLASS_NOTE = ("kind=count means results were counted, but the class of each result comes from the author-constructed "
              "class map (hwclass_map.csv); per-class counts therefore rest on a constructed classification and move "
              "if a string is reclassified")

# ------------------------------------------------------------------ results per class per suite
def results(frame, su):
    keys = RESULT_KEYS[su]
    return frame if keys is None else frame.drop_duplicates(keys)


def cls_counts(frame):
    vc = frame._class.value_counts()
    return {c: int(vc.get(c, 0)) for c in CLASSES}


res_closed, res_all = {}, {}
for su in SUITES:
    res_closed[su] = cls_counts(results(F[su][F[su]._closed], su))
    res_all[su] = cls_counts(results(F[su], su))
inf_c = F["inference"][F["inference"]._closed]
res_closed["inference_closed_datacenter"] = cls_counts(results(inf_c[inf_c.track == "datacenter"], "inference"))
res_closed["inference_closed_edge"] = cls_counts(results(inf_c[inf_c.track.str.contains("edge")], "inference"))
put("results_per_class_per_suite_closed", res_closed, "count",
    n={k: sum(v.values()) for k, v in res_closed.items()},
    filt="Closed division (Automotive: Category closed); reference implementations excluded; distinct corpus "
         "RESULT_KEYS (Automotive rows); Inference datacenter = track 'datacenter', edge = track contains 'edge'",
    source="all six suite files + hwclass_map.csv (constructed classes)", note=CLASS_NOTE)
put("results_per_class_per_suite_all_divisions", res_all, "count", n={k: sum(v.values()) for k, v in res_all.items()},
    filt="all divisions (Inference includes open and network); same keys and exclusions", note=CLASS_NOTE)
AUTO = ["krai", "ctuning", "gateoverflow", "dividiti"]  # corpus inf_open_bulk4 names (normalized)
_inf_nb = F["inference"][~((F["inference"].division == "open") & F["inference"].org.isin(AUTO))]
put("results_per_class_inference_all_divisions_excl_open_bulk4", cls_counts(results(_inf_nb, "inference")), "count",
    filt="Inference, all divisions, minus Open rows of the four bulk Open submitters (corpus inf_open_bulk4_rows)",
    note="the bulk Open submitters supply most CPU-only Inference results; this shows the class mix without them. "
         + CLASS_NOTE)

shares_closed = {su: {c: round(v / sum(cnt.values()), 3) for c, v in cnt.items() if v} for su, cnt in res_closed.items()
                 if sum(cnt.values())}
put("results_share_per_class_per_suite_closed", shares_closed, "derived",
    formula="results_per_class_per_suite_closed[suite][class] / sum over classes, 3 dp; classes with 0 omitted",
    note=CLASS_NOTE)

presence = {c: [su for su in SUITES if res_all[su][c] > 0] for c in CLASSES}
put("classes_present_by_suite", {su: [c for c in CLASSES if res_all[su][c] > 0] for su in SUITES}, "count",
    filt="class has at least one result in any division", note=CLASS_NOTE)
put("suites_per_class", {c: len(v) for c, v in presence.items()}, "count",
    note="number of the six suites with the class. " + CLASS_NOTE)
put("classes_present_by_suite_closed", {su: [c for c in CLASSES if res_closed[su][c] > 0] for su in SUITES}, "count",
    note=CLASS_NOTE)
# the Closed Inference NPU/DSP cell: how many submitters, systems and rounds stand behind it
_npu = results(inf_c, "inference")
_npu = _npu[_npu._class == "NPU/DSP"]
put("inference_closed_npu_dsp_cell", {"results": int(len(_npu)), "submitters": int(_npu.org.nunique()),
                                      "systems": int(_npu.system_name.map(norm_l1).nunique()),
                                      "rounds": sorted(_npu._round.unique().tolist())}, "count",
    field_kinds={"rounds": "declared"}, filt="Closed Inference results classed NPU/DSP (all tracks)",
    note="a cell this small describes one submission, not a class trend. " + CLASS_NOTE)

# ------------------------------------------------------------------ sensitivities on the declared-field rule
# (a) Rows with neither an accelerator nor a host string (hardware not recorded in the fields), classified from the
#     system name instead. Not used in the default counts.
SYS_RULES = [(r"tpu", "ASIC"), (r"fpga", "FPGA"),
             (r"v100|p100|volta|pascal|dgx|\bgpu\b|a100|t4\b|xavier|jetson|orin", "GPU"),
             (r"skx|clx|xeon|cpx|epyc|\bcpu\b", "CPU-only")]


def sys_class(name):
    x = str(name).lower()
    for pat, c in SYS_RULES:
        if re.search(pat, x):
            return c
    return "other/unknown"


sens_none = {}
for su in SUITES:
    rc = results(F[su][F[su]._closed], su)
    g = rc[rc._field == "none"]
    if len(g):
        sens_none[su] = {"results": int(len(g)), "rounds": sorted(g._round.unique().tolist()),
                         "by_system_name_class": dict(Counter(sys_class(x) for x in g[SYS_COL[su]]))}
put("sens_unrecorded_hardware_closed_by_system_name", sens_none, "constructed",
    field_kinds={"*.results": "count", "*.rounds": "declared", "*.by_system_name_class": "count"},
    filt="Closed results whose rows carry neither an accelerator nor a host-processor string",
    note="default counts keep these as other/unknown; this reclassifies them from the system name with SYS_RULES "
         "(constructed). Training v0.5 is the main case")
# (b) Closed CPU-only results whose system name names an accelerator product: the fields declare no accelerator but
#     the name suggests one may exist on the board. Kept CPU-only by default (the record declares none).
_acc_name = r"jetson|xavier|orin|\bgpu\b|a100|h100|\bt4\b|tpu|fpga|cloud ai|qaic|gaudi"
sens_cpu = {}
for su in SUITES:
    rc = results(F[su][F[su]._closed], su)
    g = rc[(rc._class == "CPU-only") & rc[SYS_COL[su]].astype(str).str.lower().str.contains(_acc_name)]
    sens_cpu[su] = {"results": int(len(g)), "of_cpu_only": int((rc._class == "CPU-only").sum()),
                    "rounds": sorted(g._round.unique().tolist())}
put("sens_closed_cpu_only_with_accelerator_in_system_name", sens_cpu, "count",
    field_kinds={"*.rounds": "declared"}, filt="Closed CPU-only results whose system name matches the product-name pattern _acc_name in analysis.py",
    note="such results may have run on the host CPU of an accelerator board; the record declares no accelerator")

# ------------------------------------------------------------------ class counts per round over time (Closed)
per_round = {}
for su in SUITES:
    rc = results(F[su][F[su]._closed], su)
    per_round[su] = {r: cls_counts(rc[rc._round == r]) for r in ROUNDS[su] if (rc._round == r).any()}
for lane, sel in (("inference_closed_datacenter", inf_c.track == "datacenter"),
                  ("inference_closed_edge", inf_c.track.str.contains("edge"))):
    rc = results(inf_c[sel], "inference")
    per_round[lane] = {r: cls_counts(rc[rc._round == r]) for r in INF_ROUNDS if (rc._round == r).any()}
put("closed_results_per_class_per_round", per_round, "count",
    n={k: {r: sum(v.values()) for r, v in rr.items()} for k, rr in per_round.items()},
    filt="as results_per_class_per_suite_closed, split by round; rounds with no Closed result omitted", note=CLASS_NOTE)
ncls = {k: {r: sum(1 for c in CLASSES if c != "other/unknown" and v[c] > 0) for r, v in rr.items()}
        for k, rr in per_round.items()}
put("closed_distinct_classes_per_round", ncls, "count",
    note="known classes (other/unknown not counted) with >= 1 result. " + CLASS_NOTE)

# ------------------------------------------------------------------ concentration: Closed datacenter Inference
# Vendor attribution (constructed), same method as corpus div_accelerator_vendors: company name in the string, or a
# product-line word admitted only when it co-occurs with the company name in some accelerator string of the corpus.
# CPU-only results are attributed by the host-processor string with HOST_VENDOR. Names stay in code only.
VENDOR_NAMES = {"nvidia": r"\bnvidia\b", "amd": r"\bamd\b", "intel": r"\bintel\b", "habana": r"\bhabana\b",
                "qualcomm": r"\bqualcomm\b", "google": r"\bgoogle\b", "arm": r"\barm\b", "xilinx": r"\bxilinx\b",
                "graphcore": r"\bgraphcore\b", "furiosa": r"\bfuriosaai\b", "huawei": r"\bhuawei\b",
                "samsung": r"\bsamsung\b", "syntiant": r"\bsyntiant\b", "siliconlabs": r"\bsilicon labs\b",
                "neuchips": r"\bneuchips\b", "centaur": r"\bcentaur\b", "moffett": r"\bmoffett\b",
                "untether": r"\buntetherai\b", "sapeon": r"\bsapeon\b", "hailo": r"\bhailo"}
VENDOR_LINES = {"nvidia": ["tesla", "geforce", "quadro", "titan", "jetson", "xavier", "orin", "a100", "h100", "t4", "v100",
                           "gb200", "gb300", "gh200"],
                "amd": ["instinct", "radeon"], "intel": ["gaudi", "arc", "nervana", "iris", "xe"], "habana": ["gaudi", "goya"],
                "qualcomm": ["hexagon", "adreno", "kryo", "cloud ai 100", "sensing hub"], "google": ["tpu\\w*", "coral"],
                "arm": ["mali", "ethos"], "xilinx": ["alveo", "zynq", "xc7z\\w*", "vck5000", "artix"],
                "graphcore": ["ipu"], "furiosa": ["warboy", "renegade"], "huawei": ["ascend\\w*", "davinci"],
                "neuchips": ["recaccel"], "siliconlabs": ["mvp"]}
OWNER_MERGE = {"habana": "intel", "xilinx": "amd"}
HOST_VENDOR = {"intel": r"\bintel\b|\bxeon\b|\bclx\b", "amd": r"\bamd\b|\bepyc\b|\bryzen\b",
               "arm": r"\bneoverse|\bcortex-a|\barmv8|\barm\b", "aws": r"graviton", "apple": r"\bapple\b",
               "fujitsu": r"fujitsu", "nvidia": r"\bnvidia\b"}
_acc_txt = {s["text"] for (fld, _), s in strings.items() if fld == "accelerator"}
admitted = {}
for ven, lines in VENDOR_LINES.items():
    for ln in lines:
        pat = rf"\b{ln}\b"
        if any(re.search(pat, x) and re.search(VENDOR_NAMES[ven], x) for x in _acc_txt):
            admitted.setdefault(ven, []).append(pat)


def vendor_of(field, txt):
    if field == "accelerator":
        v = {ven for ven, p in VENDOR_NAMES.items() if re.search(p, txt)}
        v |= {ven for ven, pats in admitted.items() if any(re.search(p, txt) for p in pats)}
    elif field == "host":
        v = {ven for ven, p in HOST_VENDOR.items() if re.search(p, txt)}
        if "arm" in v and len(v) > 1:  # e.g. an SoC vendor string that also says Arm: keep the named company
            v.discard("arm")
    else:
        v = set()
    if not v:
        return "unattributed"
    v = {OWNER_MERGE.get(x, x) for x in v}
    return "+".join(sorted(v)) if len(v) > 1 else next(iter(v))


cdc = results(inf_c[inf_c.track == "datacenter"], "inference").copy()
cdc["_vendor"] = [vendor_of(fl, text_of(r) or "") for fl, r in zip(cdc._field, cdc._raw)]
cdc["_sys"] = list(zip(cdc.org, cdc.system_name.map(norm_l1)))


def hhi(counter):
    tot = sum(counter.values())
    return round(sum((v / tot) ** 2 for v in counter.values()), 3) if tot else None


conc = {}
for r in INF_ROUNDS:
    g = cdc[cdc._round == r]
    if g.empty:
        continue
    n = len(g)
    cc = Counter(g._class)
    vc = Counter(g._vendor)
    att = Counter({k: v for k, v in vc.items() if k != "unattributed" and "+" not in k})
    top_c = max(cc.items(), key=lambda kv: kv[1])
    top_v = max(att.values()) if att else 0
    # sensitivity: weight each distinct (submitter, system name) once instead of each result
    gs = g.drop_duplicates("_sys")
    cs, vs = Counter(gs._class), Counter(gs._vendor)
    atts = Counter({k: v for k, v in vs.items() if k != "unattributed" and "+" not in k})
    conc[r] = {
        "N_results": n,
        "largest_class": top_c[0], "largest_class_results": top_c[1], "largest_class_share": round(top_c[1] / n, 3),
        "largest_vendor_results": top_v, "largest_vendor_share": round(top_v / n, 3),
        "results_unattributed_vendor": int(vc.get("unattributed", 0)),
        "results_multi_vendor_string": int(sum(v for k, v in vc.items() if "+" in k)),
        "distinct_classes": len([c for c in cc if c != "other/unknown"]), "distinct_vendors": len(att),
        "hhi_class": hhi(cc), "hhi_vendor_attributed": hhi(att),
        "N_systems": len(gs), "largest_class_share_by_system": round(max(cs.values()) / len(gs), 3),
        "largest_vendor_share_by_system": round(max(atts.values()) / len(gs), 3) if atts else None,
    }
put("concentration_closed_dc_inference_by_round", conc, "derived",
    n={r: v["N_results"] for r, v in conc.items()},
    filt="Closed division, track 'datacenter', distinct RESULT_KEYS; rounds with no such result omitted",
    formula="largest_*_share = largest bucket count / N_results (3 dp); hhi = sum of squared shares over buckets "
            "(class: all classes incl. other/unknown; vendor: attributed single-vendor buckets only); *_by_system "
            "repeats the shares counting each distinct (normalized submitter, normalized system name) once",
    field_kinds={"*.largest_class": "constructed", "*.N_results": "count", "*.largest_class_results": "count",
                 "*.largest_vendor_results": "count", "*.results_unattributed_vendor": "count",
                 "*.results_multi_vendor_string": "count", "*.distinct_classes": "count",
                 "*.distinct_vendors": "count", "*.N_systems": "count"},
    note="vendor attribution is constructed (company name or co-occurring product word; CPU-only results by host "
         "string); vendor identity is withheld by design. Unattributed and multi-vendor results stay in N_results, so "
         "largest_vendor_share is a lower bound on the top vendor's share")
_r = [r for r in conc]
put("concentration_closed_dc_inference_summary", {
    "rounds": len(_r), "first_round": _r[0], "last_round": _r[-1],
    "largest_class_share_first": conc[_r[0]]["largest_class_share"],
    "largest_class_share_last": conc[_r[-1]]["largest_class_share"],
    "largest_class_share_min": min(v["largest_class_share"] for v in conc.values()),
    "largest_class_share_max": max(v["largest_class_share"] for v in conc.values()),
    "largest_vendor_share_first": conc[_r[0]]["largest_vendor_share"],
    "largest_vendor_share_last": conc[_r[-1]]["largest_vendor_share"],
    "largest_vendor_share_min": min(v["largest_vendor_share"] for v in conc.values()),
    "largest_vendor_share_max": max(v["largest_vendor_share"] for v in conc.values()),
    "same_largest_class_every_round": len({v["largest_class"] for v in conc.values()}) == 1,
    "N_results_min": min(v["N_results"] for v in conc.values()),
    "N_results_max": max(v["N_results"] for v in conc.values()),
}, "derived", formula="min/max/first/last over concentration_closed_dc_inference_by_round",
    field_kinds={"first_round": "declared", "last_round": "declared"})
# same-vendor identity across rounds without naming it: is the top attributed vendor the same bucket every round?
_tops = []
for r in _r:
    g = cdc[cdc._round == r]
    att = Counter({k: v for k, v in Counter(g._vendor).items() if k != "unattributed" and "+" not in k})
    _tops.append(max(att.items(), key=lambda kv: kv[1])[0] if att else None)
put("concentration_same_top_vendor_every_round", {"same": len(set(_tops)) == 1, "distinct_top_vendors": len(set(_tops))},
    "count", note="identity withheld; counts how many different vendors were ever the largest")

# ------------------------------------------------------------------ span: smallest and largest systems
acc_n = {
    "inference": pd.to_numeric(F["inference"].total_accelerators, errors="coerce"),
    "training": pd.to_numeric(F["training"].accelerator_count, errors="coerce").fillna(
        pd.to_numeric(F["training"].accelerators_per_node, errors="coerce").where(F["training"].nodes.isna())),
    "hpc": pd.to_numeric(F["hpc"].accelerators_per_node, errors="coerce"),
    "automotive": pd.to_numeric(F["automotive"]["a#"], errors="coerce"),
}
span_cls = {}
for su, v in acc_n.items():
    f = F[su].assign(_n=v.values)
    span_cls[su] = {}
    for c in CLASSES:
        x = f[(f._class == c) & (f._n > 0)]._n
        if len(x):
            span_cls[su][c] = {"min": int(x.min()), "max": int(x.max()), "rows": int(len(x))}
allv = pd.concat([F[su].assign(_n=acc_n[su].values, _suite=su)[["_n", "_class", "_suite", "_round", "_closed"]]
                  for su in acc_n])
allv = allv[allv._n > 0]
top = allv.sort_values("_n", ascending=False).iloc[0]
put("span_accelerator_count_by_suite_class", span_cls, "count",
    filt="inference total_accelerators; training accelerator_count, falling back to accelerators_per_node on rows with "
         "no nodes value; hpc accelerators_per_node (assumed to hold the system total); automotive a#; values > 0; "
         "all divisions",
    field_kinds={"hpc.*": "count on an assumed field meaning"},
    assumptions={"hpc_accelerators_per_node_is_system_total": {
        "kind": "assumed",
        "basis": "the HPC file's accelerator_count and nodes columns are empty on every row "
                 f"(rows with accelerator_count > 0: {int(pd.to_numeric(F['hpc'].accelerator_count, errors='coerce').gt(0).sum())}; "
                 f"rows with nodes > 0: {int(pd.to_numeric(F['hpc'].nodes, errors='coerce').gt(0).sum())}), so "
                 "accelerators_per_node is read as the system total, as in corpus div_accelerators_per_system; no raw "
                 "column confirms this"}},
    note="same fields as corpus div_accelerators_per_system. Mobile and Tiny list one accelerator on every row and are "
         "left out. For CPU-only rows a positive count is a submitter entry and is reported as recorded. " + CLASS_NOTE)
_atmax = allv[allv._n == top._n]
put("span_largest_system", {"accelerators": int(top._n), "class": top._class, "suite": top._suite, "round": top._round,
                            "rounds_at_max": sorted(_atmax._round.unique().tolist()),
                            "suites_at_max": sorted(_atmax._suite.unique().tolist()),
                            "closed": bool(top._closed), "all_rows_at_max_closed": bool(_atmax._closed.all()),
                            "rows_at_max": int(len(_atmax))}, "count",
    field_kinds={"class": "constructed", "suite": "declared", "round": "declared", "rounds_at_max": "declared",
                 "suites_at_max": "declared"},
    note="'round' is the first row at the maximum in sort order; rounds_at_max lists every round with a row at the "
         "maximum",
    filt="largest accelerator count over the four suites in span_accelerator_count_by_suite_class")
put("span_smallest_systems", {
    "microcontroller_results_tiny_all_divisions": res_all["tiny"]["microcontroller"],
    "microcontroller_results_tiny_closed": res_closed["tiny"]["microcontroller"],
    "tiny_distinct_mcu_host_strings": len({k for fl, k, c in zip(F["tiny"]._field, F["tiny"]._key, F["tiny"]._class)
                                            if c == "microcontroller" and fl == "host"}),
    "single_accelerator_rows_by_suite": {su: int((acc_n[su] == 1).sum()) for su in acc_n},
}, "count", note="the smallest systems are microcontroller-class Tiny results (no accelerator, or an ISA extension); "
                 "no power or size field is common to all suites, so 'smallest' is by class, not a measured quantity")
nodes = {"inference": pd.to_numeric(F["inference"].nodes, errors="coerce"),
         "training": pd.to_numeric(F["training"].nodes, errors="coerce"),
         "hpc": pd.to_numeric(F["hpc"].nodes, errors="coerce")}
put("span_nodes_max_by_suite", {su: (int(v.max()) if v.notna().any() else None) for su, v in nodes.items()}, "count",
    filt="nodes column, all divisions", note="training nodes is missing on older rounds (see corpus fallback rule)")

# ------------------------------------------------------------------ MANIFEST
try:
    py = subprocess.run(["/usr/local/bin/python3", "--version"], capture_output=True, text=True).stdout.strip()
except Exception:
    py = sys.version
manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": py, "pandas": pd.__version__, "platform": platform.platform(),
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "outputs": {"hwclass_map.csv": sha256(MAP_OUT)},
    "code_repo": "not a git repository; script hash recorded instead",
}
json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1, default=str)
for k, v in R.items():
    print(f"{k}: {json.dumps(v['value'], default=str)[:600]}")
print("wrote", OUT, MAP_OUT)
