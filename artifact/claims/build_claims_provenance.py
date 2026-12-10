#!/usr/bin/env python3
"""Build artifact/claims/provenance.yml: one record per paragraph of the paper that prints a number or cites a
source, saying how each printed number was arrived at.

For every paragraph in sections/*.tex (LaTeX comments stripped from the text, but the paragraph's own
"% source:" lines kept as its evidence pointers), the script:
  1. extracts each printed number with the same tokenizer and rounding rule as artifact/verify/prose_numbers.py
     (a printed value with d decimals matches v when |v - p| <= 0.5 * 10**-d; percent and thousands scaling);
  2. resolves the paragraph's "% source: artifact/analyses/<unit>/ <key.path>" pointers in that unit's
     results.json and searches the numeric leaves under each pointed key for a value that rounds to the number;
  3. if the paragraph's own pointers do not hold it, searches every key of the units the file cites
     (recorded as match_scope "file"), and otherwise records it as unmatched;
  4. records, per unit used, the results.json path and sha256, the analysis script and its sha256, METHOD.md,
     the audit entry point, and the raw input files with sha256 from the unit's inputs.json ledger;
  5. lists the citations (\\cite keys) and artifact/sources files the paragraph names, for facts that are not
     computed (rules, reference client, cited web pages).
Integers 0..12 are recorded but flagged non_discriminating (they match almost any pool).
most printed numbers are now \\val{key} macros (artifact/numbers/README.md). For each one the record
takes its unit, path, unrounded value, and format straight from artifact/numbers/registry.yml (match_scope
"registry", no value search), its printed text from artifact/numbers/numbers.tex, and notes whether the unit is
among the paragraph's own "% source:" pointers (unit_in_paragraph_pointers). The value search of steps 1 to 3
still runs on the digits that remain typed.
No value is typed here; everything is read from the files named above.
Usage: /usr/local/bin/python3 artifact/claims/build_claims_provenance.py [--check]
  --check exits 1 if any non-weak typed number in the paper has no match, is matched only at file scope, or if a
  \\val{key} is not defined in registry.yml and numbers.tex.
"""
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "verify"))
import prose_numbers as PN  # noqa: E402  (same tokenizer and rounding rule)
sys.path.insert(0, os.path.join(ROOT, "artifact", "numbers"))
import build_numbers as BN  # noqa: E402  (registry path resolver)
import yaml  # noqa: E402

with open(os.path.join(ROOT, "artifact", "numbers", "registry.yml")) as _fh:
    REGISTRY = {e["key"]: e for e in (yaml.safe_load(_fh) or [])}
MACROS = PN.load_macros()  # key -> printed text, from numbers.tex

# The sections main.tex inputs, in order (acknowledgements carry no claims), so an added or removed section file is
# picked up without editing this list.
ORDER = [m for m in re.findall(r"^\\input\{sections/([A-Za-z0-9_]+)\}", open(os.path.join(ROOT, "main.tex")).read(), re.M)
         if m != "acknowledgements"]
SRC = re.compile(r"artifact/analyses/([a-z0-9_-]+)/\s*([A-Za-z0-9_.\[\]-]*)")


def sha(p):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, p), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


_RES = {}


def results(unit):
    if unit not in _RES:
        p = os.path.join(ROOT, "artifact", "analyses", unit, "results.json")
        _d = json.load(open(p)) if os.path.exists(p) else None
        _RES[unit] = (_d.get("results", _d) if isinstance(_d, dict) else None)
    return _RES[unit]


def leaves(x, path):
    if isinstance(x, bool):
        return
    if isinstance(x, (int, float)):
        yield path, float(x)
    elif isinstance(x, dict):
        for k, v in x.items():
            for m in PN.NUM_IN_STR.findall(str(k)):
                yield path + "." + str(k) + "(key)", float(m)
            yield from leaves(v, path + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, "%s[%d]" % (path, i))
    elif isinstance(x, str):
        for m in PN.NUM_IN_STR.findall(x.replace(",", "")):
            yield path + "(text)", float(m)


def resolve(unit, keypath):
    R = results(unit)
    if R is None:
        return None, None
    if not keypath:
        return {k: v.get("value") if isinstance(v, dict) else v for k, v in R.items()}, ""
    top, _, rest = keypath.partition(".")
    if top not in R:
        return None, None
    if not rest:  # a pointer to a whole key also covers its record fields (value, N, filter counts)
        return R[top], top
    node = R[top].get("value") if isinstance(R[top], dict) and "value" in R[top] else R[top]
    for part in [p for p in rest.split(".") if p]:
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return R[top].get("value") if isinstance(R[top], dict) else R[top], top
    return node, keypath


TRANSFORMS = [("none", lambda z: abs(z)), ("x100", lambda z: abs(z) * 100.0), ("x1000", lambda z: abs(z) * 1000.0),
              ("/1000", lambda z: abs(z) / 1000.0), ("(v-1)x100", lambda z: (z - 1.0) * 100.0),
              ("(1-v)x100", lambda z: (1.0 - z) * 100.0), ("lower bound", None)]


def find_in(p, d, targets, pct=False, bound=False):
    """Try each transform across ALL target keys before the next transform, so an exact match anywhere in the
    paragraph's pointers wins over a scaled one. Numbers parsed out of text fields only match exactly."""
    tol = 0.5 * 10 ** (-d) + 1e-9
    nodes = []
    for unit, keypath in targets:
        node, base = resolve(unit, keypath)
        if node is not None:
            nodes.append((unit, list(leaves(node, base))))
    for tag, f in TRANSFORMS:
        if tag in ("(v-1)x100", "(1-v)x100") and not pct:
            continue
        if tag == "lower bound" and not bound:
            continue
        for unit, lv in nodes:
            for path, v in lv:
                textual = path.endswith("(text)") or path.endswith("(key)")
                if textual and tag != "none":
                    continue
                if tag == "lower bound":
                    ok = p < abs(v) <= 1.10 * p
                else:
                    ok = abs(f(v) - p) <= tol
                if ok:
                    t = "lower bound (printed 'more than' or 'at least')" if tag == "lower bound" else tag
                    return {"unit": unit, "key": path.lstrip("."), "value": v, "transform": t}
    return None


def numbers(text):
    text = PN.VAL.sub(" ", text)  # macros are recorded from the registry, not searched
    text = re.sub(r"95\\%\s+confidence", "CI confidence", text)  # nomenclature, not a measured value
    s = PN.DROP_ENV.sub(" ", text)
    s = PN.DROP_CMDS.sub(" ", s)
    s = PN.DROP_MISC.sub(" ", s)
    s = PN.normalize(s)
    s = PN.NOMEN.sub(" ", s)
    s = PN.IDENT.sub(" ", s)
    out = []
    for m in PN.NUM.finditer(s):
        whole, frac, k = m.group(1), m.group(2) or "", m.group(3)
        p = float(whole.replace(",", "") + frac)
        d = len(frac) - 1 if frac else 0
        if k:
            p *= 1000.0
            d -= 3
        after, before = s[m.end():m.end() + 2], s[max(0, m.start() - 14):m.start()].lower()
        pct = "%" in after
        bound = bool(re.search(r"(more than|at least|over)\s*$", before))
        out.append((m.group(0).strip(), p, d, (not frac and not k and 0 <= p <= 12), pct, bound))
    return out


def paragraphs(path):
    lines = open(path).read().split("\n")
    paras, cur, srcs, start = [], [], [], None
    for i, ln in enumerate(lines, 1):
        st = ln.strip()
        if not st:
            if cur:
                paras.append((start, " ".join(cur), srcs))
            elif srcs and paras:  # a comment-only block after a paragraph carries that paragraph's pointers
                paras[-1] = (paras[-1][0], paras[-1][1], paras[-1][2] + srcs)
            cur, srcs, start = [], [], None
            continue
        if st.startswith("%"):
            if "source:" in st or "artifact/analyses/" in st:
                srcs.append(st)
            continue
        if st.startswith("\\providecommand"):
            continue
        body = re.sub(r"(?<!\\)%.*$", "", ln)
        if start is None:
            start = i
        cur.append(body.strip())
    if cur:
        paras.append((start, " ".join(cur), srcs))
    return paras


def unit_record(unit):
    rec = {"results": "artifact/analyses/%s/results.json" % unit}
    if os.path.exists(os.path.join(ROOT, rec["results"])):
        # sha256 of the results block only (canonical JSON): stable across runs, since each results.json also
        # carries a run timestamp in its manifest
        _d = json.load(open(os.path.join(ROOT, rec["results"])))
        _r = _d.get("results", _d) if isinstance(_d, dict) else _d
        _r = {k: v for k, v in _r.items() if not k.startswith("_")} if isinstance(_r, dict) else _r  # drop run metadata such as _manifest
        rec["results_values_sha256"] = hashlib.sha256(json.dumps(_r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    led = os.path.join(ROOT, "artifact", "analyses", unit, "inputs.json")
    if os.path.exists(led):
        L = json.load(open(led))
        rec["script"] = L.get("script")
        rec["script_sha256"] = L.get("script_sha256")
        rec["raw_inputs"] = L.get("raw_inputs", {})
        if L.get("artifact_inputs"):
            # upstream results recorded by their results-block hash (stable across runs), other files by sha256
            ups = {}
            for q in sorted(L["artifact_inputs"]):
                if q.endswith("results.json") and os.path.exists(os.path.join(ROOT, q)):
                    _u = json.load(open(os.path.join(ROOT, q)))
                    _u = _u.get("results", _u) if isinstance(_u, dict) else _u
                    _u = {k: v for k, v in _u.items() if not k.startswith("_")} if isinstance(_u, dict) else _u
                    ups[q] = "results:" + hashlib.sha256(json.dumps(_u, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                else:
                    ups[q] = L["artifact_inputs"][q]
            rec["upstream_inputs"] = ups
    for name, field in (("METHOD.md", "method"),):
        if os.path.exists(os.path.join(ROOT, "artifact", "analyses", unit, name)):
            rec[field] = "artifact/analyses/%s/%s" % (unit, name)
    return rec


def main():
    claims, units_used, unmatched, undefined = [], set(), [], []
    for name in ORDER:
        rel = "sections/%s.tex" % name
        path = os.path.join(ROOT, rel)
        file_units = sorted(PN.units_cited(path))
        for n, (line, text, srcs) in enumerate(paragraphs(path), 1):
            # a paragraph that opens with \label{...} followed by prose (Sec. II-B) is kept
            lead = re.sub(r"^\s*(?:\\label\{[^}]*\}\s*)+(?=\S)", "", text)
            if lead.lstrip().startswith(("\\begin{figure", "\\includegraphics", "\\label", "\\input", "\\section",
                                          "\\subsection", "\\providecommand", "\\end{")) and "\\caption" not in text:
                continue
            ptrs = []
            for s in srcs:
                ptrs += [(u, k.rstrip(".,;:)")) for u, k in SRC.findall(s)]
            cites = sorted(set(c.strip() for grp in re.findall(r"\\cite\{([^}]*)\}", text) for c in grp.split(",")))
            srcfiles = sorted(set(re.findall(r"artifact/sources/[A-Za-z0-9_./-]+", " ".join(srcs))))
            nums = numbers(text)
            vals = PN.VAL.findall(text)
            if not nums and not cites and not vals:
                continue
            recs = []
            ptr_units = {u for u, _ in ptrs}
            for key in vals:
                e = REGISTRY.get(key)
                if e is None or key not in MACROS:
                    undefined.append((rel, line, key))
                    recs.append({"macro": key, "match_scope": "undefined"})
                    continue
                recs.append({"printed": MACROS[key], "macro": key, "unit": e["unit"], "key": e["path"],
                             "value": BN.resolve(e["unit"], e["path"], key),
                             "transform": "format " + json.dumps(e.get("format") or {}, sort_keys=True),
                             "match_scope": "registry", "unit_in_paragraph_pointers": e["unit"] in ptr_units})
                units_used.add(e["unit"])
            for tok, p, d, weak, pct, bound in nums:
                hit, scope = find_in(p, d, ptrs, pct, bound), "paragraph"
                if not hit:
                    hit, scope = find_in(p, d, [(u, "") for u in file_units], pct, bound), "file"
                r = {"printed": tok}
                if hit:
                    r.update(hit)
                    r["match_scope"] = scope
                    units_used.add(hit["unit"])
                else:
                    r["match_scope"] = "none"
                if weak:
                    r["non_discriminating"] = True
                elif not hit:
                    unmatched.append((rel, line, tok))
                recs.append(r)
            shown = PN.VAL.sub(lambda m: MACROS.get(m.group(1), m.group(0)), text)  # print macros as the PDF does
            sent = re.sub(r"\s+", " ", re.sub(r"\\(?:cite|ref|label)\{[^}]*\}", "", shown)).strip()
            claims.append({"id": "%s:p%d" % (name, n), "file": rel, "line": line, "text": sent[:400],
                           "numbers": recs, "citations": cites, "source_files": srcfiles,
                           "evidence_pointers": ["%s/%s" % (u, k) for u, k in ptrs]})
    units = {u: unit_record(u) for u in sorted(units_used)}
    meta = {"generated_by": "artifact/claims/build_claims_provenance.py",
            "generator_sha256": sha("artifact/claims/build_claims_provenance.py"),
            "matching_rule": "printed value p with d decimals matches f(v) within 0.5*10^-d, f in {v, 100v, v/1000, 1000v, 100(v-1), 100(1-v)} (each match names its transform); "
                             "paragraph pointers first, then every key of the units the file cites",
            "claims": len(claims),
            "numbers": sum(len(c["numbers"]) for c in claims),
            "numbers_matched_in_paragraph_pointers": sum(1 for c in claims for x in c["numbers"] if x["match_scope"] == "paragraph"),
            "numbers_matched_in_file_units": sum(1 for c in claims for x in c["numbers"] if x["match_scope"] == "file"),
            "numbers_unmatched_discriminating": len(unmatched),
            "numbers_from_registry": sum(1 for c in claims for x in c["numbers"] if x["match_scope"] == "registry"),
            "numbers_from_registry_unit_not_in_paragraph_pointers": sum(
                1 for c in claims for x in c["numbers"] if x["match_scope"] == "registry"
                and not x["unit_in_paragraph_pointers"]),
            "macros_undefined": len(undefined)}
    out = {"meta": meta, "units": units, "claims": claims}
    txt = yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=120)
    open(os.path.join(HERE, "provenance.yml"), "w").write(txt)
    print(json.dumps(meta, indent=1))
    for u in unmatched:
        print("UNMATCHED", *u)
    for u in undefined:
        print("UNDEFINED_MACRO", *u)
    for c in claims:
        for x in c["numbers"]:
            if x["match_scope"] == "registry" and not x["unit_in_paragraph_pointers"]:
                print("MACRO_UNIT_NOT_IN_PARAGRAPH_POINTERS", c["file"], c["line"], x["macro"], x["unit"])
    filescope = [(c["file"], c["line"], x["printed"]) for c in claims for x in c["numbers"]
                 if x["match_scope"] == "file" and not x.get("non_discriminating")]
    for u in filescope:
        print("FILE_SCOPE_ONLY", *u)
    if "--check" in sys.argv and (unmatched or filescope or undefined):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
