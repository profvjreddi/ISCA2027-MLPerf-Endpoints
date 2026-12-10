#!/usr/bin/env python3
"""Write artifact/numbers/numbers.tex from artifact/numbers/registry.yml and the analyses' results.json files.

Every data-derived number printed in the paper is written in the LaTeX source as \\val{key}. This script is
the only place those numbers are produced: for each registry entry it reads
artifact/analyses/<unit>/results.json, follows the entry's path from the file's "results" block, formats the
value, and writes one line of numbers.tex:

    \\defval{corpus-results}{67{,}774}% corpus: corpus_results_total.value.all_divisions = 67774

Registry entry fields (see README.md):
  key      short name used in the paper as \\val{key}: lowercase letters, digits, and hyphens
  unit     analysis folder under artifact/analyses/
  path     where the value sits, starting at results[...]: dotted names, [i] for a list index,
           ["name"] for a dict key that holds a dot or other punctuation (for example ["v5.0"])
  format   optional mapping, applied in this order:
             offset    added to the value first (default 0; -1 turns a ratio 1.041 into an excess 0.041)
             scale     then multiplied (default 1; 100 prints a fraction as a percent, 0.001 prints W as kW)
             abs       true prints the absolute value
             floor_to  round down to a multiple of this before printing (for "more than 2,200" wording)
             ceil_to   round up to a multiple of this before printing (for "at most" wording)
             decimals  digits after the point (default 0), rounded half away from zero
             sep       thousands separator written between digit groups: "{,}" or "," (default none)
  what     one line, in plain words, describing the quantity

The script fails (exit status 1, message naming the key) on a duplicate key, a malformed key, a missing unit or
path, or a value that is not a number. It writes numbers.tex and nothing else.

Usage: /usr/local/bin/python3 artifact/numbers/build_numbers.py [--registry FILE] [--out FILE]
"""
import argparse
import decimal
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
KEY_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOKEN_RE = re.compile(r'\.?([A-Za-z0-9_\-]+)|\[(\d+)\]|\["([^"]+)"\]')
FORMAT_FIELDS = {"offset", "scale", "abs", "floor_to", "ceil_to", "decimals", "sep"}
HEADER = """\
% GENERATED FILE: do not edit.
% Written by artifact/numbers/build_numbers.py from artifact/numbers/registry.yml and the
% artifact/analyses/<unit>/results.json files. To change a number, edit registry.yml (or the analysis that
% computes it) and run build_numbers.py, or run artifact/reproduce.sh, which runs it.
% The paper prints each number with \\val{key} (defined in main.tex). Each line below gives the printed text,
% then a comment with the unit, the path inside that unit's results.json, and the unrounded value.
"""


class RegistryError(Exception):
    pass


def parse_path(path, key):
    tokens, pos = [], 0
    while pos < len(path):
        m = TOKEN_RE.match(path, pos)
        if not m or (pos > 0 and m.group(1) is not None and path[pos] != "."):
            raise RegistryError("%s: cannot parse path %r at character %d" % (key, path, pos))
        if m.group(1) is not None:
            tokens.append(m.group(1))
        elif m.group(2) is not None:
            tokens.append(int(m.group(2)))
        else:
            tokens.append(m.group(3))
        pos = m.end()
    if not tokens:
        raise RegistryError("%s: empty path" % key)
    return tokens


_RESULTS = {}


def load_results(unit, key):
    if unit not in _RESULTS:
        p = os.path.join(ROOT, "artifact", "analyses", unit, "results.json")
        if not os.path.exists(p):
            raise RegistryError("%s: unit %r has no results.json (%s)" % (key, unit, os.path.relpath(p, ROOT)))
        with open(p) as fh:
            data = json.load(fh)
        _RESULTS[unit] = data["results"] if isinstance(data, dict) and "results" in data else data
    return _RESULTS[unit]


def resolve(unit, path, key):
    node = load_results(unit, key)
    walked = []
    for tok in parse_path(path, key):
        if isinstance(tok, int):
            if not isinstance(node, list) or tok >= len(node):
                raise RegistryError("%s: %s/results.json has no list index [%d] under %s"
                                    % (key, unit, tok, ".".join(map(str, walked)) or "results"))
        elif not isinstance(node, dict) or tok not in node:
            raise RegistryError("%s: %s/results.json has no field %r under %s"
                                % (key, unit, tok, ".".join(map(str, walked)) or "results"))
        node = node[tok]
        walked.append(tok)
    if isinstance(node, bool) or not isinstance(node, (int, float)):
        raise RegistryError("%s: %s/results.json %s is not a number (found %s: %r)"
                            % (key, unit, path, type(node).__name__, node if not isinstance(node, (dict, list)) else "..."))
    return node


def format_value(v, fmt, key):
    fmt = fmt or {}
    unknown = set(fmt) - FORMAT_FIELDS
    if unknown:
        raise RegistryError("%s: unknown format field(s) %s" % (key, ", ".join(sorted(unknown))))
    d = decimal.Decimal(repr(float(v)))
    d = (d + decimal.Decimal(str(fmt.get("offset", 0)))) * decimal.Decimal(str(fmt.get("scale", 1)))
    if fmt.get("abs"):
        d = abs(d)
    if fmt.get("floor_to"):
        step = decimal.Decimal(str(fmt["floor_to"]))
        d = (d / step).to_integral_value(rounding=decimal.ROUND_FLOOR) * step
    if fmt.get("ceil_to"):
        step = decimal.Decimal(str(fmt["ceil_to"]))
        d = (d / step).to_integral_value(rounding=decimal.ROUND_CEILING) * step
    places = int(fmt.get("decimals", 0))
    d = d.quantize(decimal.Decimal(1).scaleb(-places), rounding=decimal.ROUND_HALF_UP)
    if d == 0:
        d = abs(d)  # never print "-0"
    sign, text = ("-", str(-d)) if d < 0 else ("", str(d))
    whole, _, frac = text.partition(".")
    sep = fmt.get("sep", "")
    if sep not in ("", ",", "{,}"):
        raise RegistryError("%s: sep must be \"{,}\" or \",\"" % key)
    if sep:
        groups = []
        while len(whole) > 3:
            groups.insert(0, whole[-3:])
            whole = whole[:-3]
        whole = sep.join([whole] + groups)
    return sign + whole + ("." + frac if frac else "")


def build(registry_path):
    with open(registry_path) as fh:
        entries = yaml.safe_load(fh) or []
    if not isinstance(entries, list):
        raise RegistryError("registry must be a YAML list of entries")
    seen, lines = set(), []
    for i, e in enumerate(entries):
        key = e.get("key") if isinstance(e, dict) else None
        if not key:
            raise RegistryError("entry %d has no key" % (i + 1))
        if not KEY_RE.match(key):
            raise RegistryError("%s: key must be lowercase letters, digits, and single hyphens" % key)
        if key in seen:
            raise RegistryError("%s: duplicate key" % key)
        seen.add(key)
        for f in ("unit", "path", "what"):
            if not e.get(f):
                raise RegistryError("%s: missing field %r" % (key, f))
        v = resolve(e["unit"], e["path"], key)
        text = format_value(v, e.get("format"), key)
        lines.append("\\defval{%s}{%s}%% %s: %s = %r\n" % (key, text, e["unit"], e["path"], v))
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--registry", default=os.path.join(HERE, "registry.yml"))
    ap.add_argument("--out", default=os.path.join(HERE, "numbers.tex"))
    a = ap.parse_args()
    try:
        lines = build(a.registry)
    except RegistryError as err:
        print("build_numbers.py: ERROR: %s" % err, file=sys.stderr)
        return 1
    with open(a.out, "w") as fh:
        fh.write(HEADER + "".join(lines))
    print("build_numbers.py: wrote %d numbers to %s" % (len(lines), os.path.relpath(a.out, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
