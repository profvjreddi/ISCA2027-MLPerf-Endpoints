#!/usr/bin/env python3
"""Impact figures cited in the introduction.

Reads sources.json (verbatim quotes from fetched public pages, with URL and access date) and writes
results.json. Every value is extracted from its quote by the regex stored beside it, so no figure is
typed here. These are cited figures (kind "cited"), not measurements from data/raw.
Run: /usr/local/bin/python3 analysis.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as fh:
    SRC = json.load(fh)

R = {}
for s in SRC["sources"]:
    for key, pat in s["extract"].items():
        m = re.search(pat, s["quote"])
        assert m, (key, pat)
        R[key] = {"value": float(m.group(1)), "kind": "cited", "source": s["bib"], "url": s["url"],
                  "accessed": s.get("accessed", SRC["accessed"]), "quote": s["quote"]}
    R["quote_" + s["id"]] = {"value": s["quote"], "kind": "cited", "source": s["bib"], "url": s["url"],
                             "accessed": s.get("accessed", SRC["accessed"])}

with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
    json.dump({"note": SRC["note"], "results": R}, fh, indent=1, ensure_ascii=False)
print("wrote", len(R), "keys")
