#!/usr/bin/env bash
# artifact/reproduce.sh: rebuild every number, figure, and table in the paper from data/raw, then the PDF.
#
#   artifact/reproduce.sh                   full run
#   artifact/reproduce.sh --keep            do not move existing outputs aside first (also skips the
#                                           stage 6 comparison, which needs the moved-aside copies)
#   artifact/reproduce.sh --accept-changes  report, but do not fail on, outputs that differ from the
#                                           previous ones (use after an intended change)
#   PYTHON=/path/to/python3 artifact/reproduce.sh   another interpreter (default /usr/local/bin/python3)
#
# Stages (see artifact/README.md for the figure and table map):
#   0  preflight: interpreter, packages, data/raw, latexmk, pdftotext
#   1  move every generated output aside to $TMPDIR/reproduce-<stamp>/previous (nothing is deleted),
#      so a step that silently fails to write cannot be masked by a stale file
#   2  analyses: artifact/analyses/<unit>/analysis.py, raw-only units first, then units that read
#      another unit's results.json or code; then artifact/repro/write_unit_inputs.py writes each
#      unit's inputs.json ledger (raw files read, with sha256) from the file trace
#   3  figures and tables: artifact/figures/<fig>/plot*.py and artifact/tables/<tab>/table.py, each
#      writing its outputs and provenance.yml (artifact/common/provenance.py); then artifact/numbers/build_numbers.py writes artifact/numbers/numbers.tex,
#      the printed text of every \val{key} number in the paper, from registry.yml and the results.json files
#   4  artifact/verify/prose_numbers.py: every \val{key} defined in numbers.tex, and every number still
#      typed in sections/ and \input tables against results.json; fails on any undefined macro or
#      UNSOURCED or union_only number
#   5  LaTeX: latexmk forced rebuild of main.pdf; fails on errors or undefined references/citations
#   6  provenance: artifact/verify/check_provenance.py (every provenance.yml and inputs.json against
#      the files on disk) and artifact/verify/compare_outputs.py (rebuilt outputs against the copies
#      moved aside in stage 1); fails on any drift
#   7  artifact/MANIFEST.json: code SHA, dirty flag, command, timestamps, Python, platform, and the
#      sha256 of every data/raw input read and every output written (artifact/repro/write_manifest.py)
#
# Every Python step runs with artifact/repro/trace on PYTHONPATH; its sitecustomize.py records the
# files each process opens (provenance only). Each step runs from its script's own folder. Any
# non-zero exit stops the run with the step name and log path. data/raw is never
# written; stage 7 fails if any step wrote there.
# Step commands are recorded with the work folder written as $WORK, so MANIFEST.json holds no
# host-specific absolute path.

set -euo pipefail

ART="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$ART")"
cd "$ROOT"
PY="${PYTHON:-/usr/local/bin/python3}"
DO_CLEAN=1
ACCEPT=""
for arg in "$@"; do
  case "$arg" in
    --keep) DO_CLEAN=0 ;;
    --accept-changes) ACCEPT="--accept-changes" ;;
    -h|--help) sed -n '2,35p' "$0"; exit 0 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
WORK="${TMPDIR:-/tmp}/reproduce-${STAMP}"
LOGDIR="$WORK/logs"
mkdir -p "$LOGDIR"
TRACE="$WORK/trace.tsv"
STEPS="$WORK/steps.tsv"
: > "$TRACE"
: > "$STEPS"

export REPRO_TRACE_LOG="$TRACE"
export REPRO_ROOT="$ROOT"
export PYTHONPATH="$ART/repro/trace${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
# Look for bytecode only in an empty per-run folder, so a __pycache__ left in the tree by a manual run is never
# read: every imported module is compiled from its source file, which the trace then records as an input.
export PYTHONPYCACHEPREFIX="$WORK/pycache-unused"
export MPLBACKEND=Agg

die() {
  echo "" >&2
  echo "==================== REPRODUCE FAILED ====================" >&2
  echo "$*" >&2
  echo "logs: $LOGDIR" >&2
  exit 1
}

# run_py <step-name> <script path relative to ROOT> [stdout-file relative to the script folder] [args...]
# Runs the script from its own folder. stdout goes to the step log, or to the named file when the
# script documents a redirect (its log then holds stderr only). Pass "" as the third argument to
# give script arguments without a redirect.
run_py() {
  local name="$1" script="$2" redirect="${3:-}"
  shift 2; if [ "$#" -gt 0 ]; then shift; fi
  local args=("$@")
  local dir base log t0 rc
  dir="$(dirname "$script")"; base="$(basename "$script")"
  log="$LOGDIR/${name//\//_}.log"
  [ -f "$ROOT/$script" ] || die "step $name: missing script $script"
  printf '  %-58s' "$name"
  t0=$(date +%s)
  set +e
  if [ -n "$redirect" ]; then
    (cd "$ROOT/$dir" && "$PY" "$base" ${args[@]+"${args[@]}"} > "$redirect" 2> "$log")
  else
    (cd "$ROOT/$dir" && "$PY" "$base" ${args[@]+"${args[@]}"} > "$log" 2>&1)
  fi
  rc=$?
  set -e
  local secs=$(( $(date +%s) - t0 ))
  local cmd="cd $dir && $PY $base${args[*]+ ${args[*]}}${redirect:+ > $redirect}"
  printf '%s\t%s\t%s\t%s\n' "$name" "${cmd//$WORK/\$WORK}" "$rc" "$secs" >> "$STEPS"
  if [ "$rc" -ne 0 ]; then
    echo "FAIL (exit $rc, ${secs}s)"
    tail -25 "$log" >&2 || true
    return "$rc"
  fi
  echo "ok (${secs}s)"
}

step() { run_py "$@" || die "step $1 failed (script $2); see $LOGDIR/${1//\//_}.log"; }

# run_tool <step-name> <log-name> <command...>: a check run from ROOT whose exit status gates the run.
run_tool() {
  local name="$1" logname="$2"; shift 2
  printf '  %-58s' "$name"
  local t0 rc; t0=$(date +%s)
  set +e; "$@" > "$LOGDIR/$logname.log" 2>&1; rc=$?; set -e
  local cmd="$*"
  printf '%s\t%s\t%s\t%s\n' "$name" "${cmd//$WORK/\$WORK}" "$rc" "$(( $(date +%s) - t0 ))" >> "$STEPS"
  if [ "$rc" -ne 0 ]; then echo "FAIL"; tail -40 "$LOGDIR/$logname.log" >&2; return "$rc"; fi
  echo "ok"
}

# ------------------------------------------------------------------ stage 0: preflight
echo "== stage 0: preflight"
[ -x "$PY" ] || die "python interpreter not found: $PY (set PYTHON=...)"
"$PY" - <<'EOF' || die "missing Python packages; see artifact/requirements.txt"
import sys
need = ["pandas", "numpy", "scipy", "yaml", "matplotlib"]
missing = []
for m in need:
    try:
        __import__(m)
    except ImportError:
        missing.append(m)
print("  python", sys.version.split()[0], "|", "missing: " + ", ".join(missing) if missing else "all packages present")
sys.exit(1 if missing else 0)
EOF
[ -d "$ROOT/data/raw" ] || die "data/raw not found (data/raw ships inside the project folder; see artifact/README.md)"
command -v latexmk >/dev/null || die "latexmk not found"
command -v pdftotext >/dev/null || die "pdftotext not found (poppler)"
echo "  work folder: $WORK"

# ------------------------------------------------------------------ stage 1: clean
# Generated outputs, moved aside (not deleted). The fig05 script's own
# *.provenance.{yml,md} sidecars are rewritten in place by their scripts and are not moved.
shopt -s nullglob
GENERATED=(
  artifact/analyses/*/results.json
  artifact/analyses/*/inputs.json
  artifact/analyses/hwclass/hwclass_map.csv
  artifact/analyses/halflife/internal_workloads.json
  artifact/analyses/spread/groups_internal.csv
  artifact/verify/prose_numbers.out.json
  artifact/claims/provenance.yml
  artifact/numbers/numbers.tex
  artifact/figures/*/*.pdf artifact/figures/*/*.png artifact/figures/*/*.svg
  artifact/figures/*/provenance.yml
  artifact/tables/tab02_endpoints/table_endpoints.tex artifact/tables/tab02_endpoints/provenance.yml
  artifact/tables/tab01_generations/table_generations.tex artifact/tables/tab01_generations/provenance.yml
  main.pdf
)
shopt -u nullglob
if [ "$DO_CLEAN" -eq 1 ]; then
  echo "== stage 1: move generated outputs aside -> $WORK/previous"
  n=0
  for f in "${GENERATED[@]}"; do
    [ -e "$f" ] || continue
    mkdir -p "$WORK/previous/$(dirname "$f")"
    mv "$f" "$WORK/previous/$f"
    n=$((n + 1))
  done
  echo "  moved $n files (restore with: rsync -a \"$WORK/previous/\" \"$ROOT/\")"
else
  echo "== stage 1: skipped (--keep)"
fi

# ------------------------------------------------------------------ stage 2: analyses
echo "== stage 2: analyses"
# 2-. The three Endpoints v1.0 index files that the units read (per-point CSV, combined CSV, per-curve power
#     records) must equal a rebuild from the results tree; this check fails on any drift.
step endpoints_index/check artifact/repro/build_endpoints_index.py "" --check
# 2a. Fig. 6 (Endpoints architecture) reads data/raw directly; it runs first because
#     endpoints/analysis.py (Part F, key fig5_label_checks) checks the labels drawn in its SVG.
step fig05/plot artifact/figures/fig05_endpoints_architecture/plot.py   # fig:endpoints-arch
# 2b. Units that read only data/raw.
# source_facts reads artifact/sources/ (repository files cached with sha256), not data/raw.
for u in corpus endpoints findings-curves findings-work frame halflife hwclass impact \
         lesson1 lesson2 lesson3 lesson4 multinode_scaling rules_changelog spread \
         swebench_provenance source_facts; do
  step "$u/analysis" "artifact/analyses/$u/analysis.py"
done
# 2c. Units that read another unit's output or code.
step session_workload/analysis  artifact/analyses/session_workload/analysis.py  # asserts against endpoints/results.json
step range/analysis             artifact/analyses/range/analysis.py             # hwclass/hwclass_map.csv, corpus/results.json
step interactivity/analysis     artifact/analyses/interactivity/analysis.py     # asserts labels against endpoints/results.json
step stepcost/analysis          artifact/analyses/stepcost/analysis.py          # interactivity/results.json; execs the findings-curves loader prefix
step suites_state/analysis      artifact/analyses/suites_state/analysis.py      # corpus, lesson1, endpoints, session_workload, findings-work results.json (read)
step crossings/analysis         artifact/analyses/crossings/analysis.py         # interactivity, endpoints results.json (read)
step surface/analysis           artifact/analyses/surface/analysis.py           # corpus, interactivity, endpoints results.json (read; asserts against interactivity)
step curve_cost/analysis        artifact/analyses/curve_cost/analysis.py        # endpoints results.json + data/raw result_summary.json
step views/analysis             artifact/analyses/views/analysis.py             # endpoints, interactivity results.json + data/raw per-point files (Section V)
step software/analysis          artifact/analyses/software/analysis.py          # data/raw v1.0 per-point files; endpoints labels (Section V-C)
step config_load/analysis       artifact/analyses/config_load/analysis.py       # data/raw v1.0 launch records and recipes; endpoints labels (Section V-D)
step agentic/analysis           artifact/analyses/agentic/analysis.py           # data/raw v1.0 multi-turn points; endpoints labels (Section V-E)
step pools_inuse/analysis       artifact/analyses/pools_inuse/analysis.py       # findings-curves, endpoints results.json
step precision_history/analysis artifact/analyses/precision_history/analysis.py # lesson2/results.json (asserts v5.0, v5.1 counts)
step generations/analysis       artifact/analyses/generations/analysis.py       # lesson1, lesson2, halflife, endpoints, corpus, suites_state results.json (read), by type
# 2d. Per-unit raw-input ledgers from the file trace (read by the provenance writer in stage 3).
step ledgers artifact/repro/write_unit_inputs.py "" --trace "$TRACE"

# ------------------------------------------------------------------ stage 3: figures, tables, cross-checks
echo "== stage 3: figures, tables, cross-checks"
F=artifact/figures
step fig01/plot    $F/fig01_family_tree/plot.py                # fig:family
step fig02/plot    $F/fig02_lifecycle/plot.py                  # fig:lifecycle (a, b, c in one figure)
step fig03/plot    $F/fig03_bytes_per_token/plot.py            # fig:bytes
step fig04/plot    $F/fig04_system_scale/plot.py               # fig:scale
step fig09/plot    $F/fig09_config_load/plot.py                # fig:endpoints-config
step fig08/plot    $F/fig08_views/plot.py                      # fig:views
step tab02/table   artifact/tables/tab02_endpoints/table.py    # tab:endpoints
step tab01/table   artifact/tables/tab01_generations/table.py  # tab:generations
# the printed text of every \val{key} number (artifact/numbers/README.md); after every analysis, before
# stage 4 (prose_numbers checks each key is defined) and stage 5 (main.tex inputs numbers.tex).
step numbers/build artifact/numbers/build_numbers.py

# ------------------------------------------------------------------ stage 4: prose numbers
echo "== stage 4: prose numbers"
run_tool "verify/prose_numbers --json" verify_prose_numbers \
  "$PY" artifact/verify/prose_numbers.py --json artifact/verify/prose_numbers.out.json \
  || die "prose_numbers.py: unsourced numbers"
grep -E "^(macros|numbers_ok|union_only|UNSOURCED)" "$LOGDIR/verify_prose_numbers.log" | sed 's/^/    /' || true
n_union="$(sed -n 's/^union_only.*: \([0-9][0-9]*\)$/\1/p' "$LOGDIR/verify_prose_numbers.log")"
[ "${n_union:-x}" = "0" ] || die "prose_numbers.py: ${n_union:-?} union_only number(s): matched only by a unit the file does not cite (see $LOGDIR/verify_prose_numbers.log)"
# claims provenance (artifact/claims/README.md): every printed number traced to a unit key under its
# paragraph's own pointers; fails on any discriminating number that is unmatched or matched only at file scope.
run_tool "claims/build_claims_provenance --check" claims_provenance \
  "$PY" artifact/claims/build_claims_provenance.py --check \
  || die "claims provenance: a printed number has no paragraph-level evidence (see $LOGDIR/claims_provenance.log)"
grep -E '"(claims|numbers|numbers_matched_in_paragraph_pointers|numbers_unmatched_discriminating|numbers_from_registry|macros_undefined)"' "$LOGDIR/claims_provenance.log" | sed 's/^/    /' || true

# ------------------------------------------------------------------ stage 5: LaTeX
echo "== stage 5: LaTeX"
printf '  %-58s' "latexmk main.tex"
t0=$(date +%s)
set +e
# SOURCE_DATE_EPOCH = 1700000000, the same fixed value the figure scripts use (no git needed, so a
# copy without .git reproduces); pdfTeX then writes a fixed CreationDate, ModDate, and /ID, so
# main.pdf repeats byte for byte. FORCE_SOURCE_DATE is not set, so no typeset text changes.
SOURCE_DATE_EPOCH=1700000000 \
  latexmk -pdf -g -interaction=nonstopmode -halt-on-error main.tex > "$LOGDIR/latexmk.log" 2>&1
rc=$?
set -e
printf '%s\t%s\t%s\t%s\n' "latex" "SOURCE_DATE_EPOCH=1700000000 latexmk -pdf -g -interaction=nonstopmode -halt-on-error main.tex" "$rc" "$(( $(date +%s) - t0 ))" >> "$STEPS"
[ "$rc" -eq 0 ] || { echo "FAIL"; tail -40 "$LOGDIR/latexmk.log" >&2; die "latexmk failed (exit $rc)"; }
if grep -E "undefined references|Citation .* undefined|Reference .* undefined|File .* not found" main.log >/dev/null; then
  echo "FAIL"; grep -E "undefined|not found" main.log | head -20 >&2
  die "main.log reports undefined references, citations, or missing files"
fi
echo "ok ($(pdfinfo main.pdf 2>/dev/null | awk '/^Pages/{print $2}') pages)"

# ------------------------------------------------------------------ stage 6: provenance
echo "== stage 6: provenance"
run_tool "verify/check_provenance" check_provenance "$PY" artifact/verify/check_provenance.py \
  || die "provenance drift: a file changed after its provenance was written (see $LOGDIR/check_provenance.log)"
if [ "$DO_CLEAN" -eq 1 ]; then
  run_tool "verify/compare_outputs (vs outputs moved aside in stage 1)" compare_outputs \
    "$PY" artifact/verify/compare_outputs.py --reference "$WORK/previous" --json "$WORK/compare_outputs.json" $ACCEPT \
    || die "output drift: rebuilt outputs differ from the previous ones (see $LOGDIR/compare_outputs.log)"
  sed -n '1,5p' "$LOGDIR/compare_outputs.log" | sed 's/^/    /'
else
  echo "  compare_outputs skipped (--keep: nothing was moved aside)"
fi

# ------------------------------------------------------------------ stage 7: manifest
echo "== stage 7: manifest"
FINISHED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
PYTHONPATH= "$PY" artifact/repro/write_manifest.py --trace "$TRACE" --steps "$STEPS" \
  --command "artifact/reproduce.sh $*" --started "$STARTED" --finished "$FINISHED" \
  --extra-output main.pdf --extra-output main.bbl \
  || die "manifest step failed (or a step wrote under data/raw)"
echo ""
echo "REPRODUCE OK  ($STARTED -> $FINISHED)   logs: $LOGDIR"
