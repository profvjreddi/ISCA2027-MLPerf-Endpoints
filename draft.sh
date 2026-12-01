#!/usr/bin/env bash
# Build a stamped review copy of the paper for sharing (Google Drive, email).
#
#   bash draft.sh v1
#
# Every page carries "Review draft v1 | <commit> | <date>" in small gray type at the bottom.
# Line numbers stay on, so a comment cites "p5 l.312" and maps to the exact source.
# Writes drafts/ISCA27-Endpoints-draft-v1-<commit>.pdf, tags the commit draft-v1, and keeps
# main.pdf unstamped (reproduce.sh hashes main.pdf, and the submission build must carry no stamp).
set -euo pipefail
cd "$(dirname "$0")"

label="${1:?usage: bash draft.sh <label, e.g. v1>}"
if [ -n "$(git status --porcelain -- sections main.tex references.bib artifact)" ]; then
  echo "Uncommitted changes in the paper sources. Commit first so the stamp names the exact source." >&2
  exit 1
fi

sha="$(git rev-parse --short=8 HEAD)"
date="$(git log -1 --format=%cd --date=format:%Y-%m-%d)"
name="ISCA27-Endpoints-draft-${label}-${sha}"
stamp="Review draft ${label} | commit ${sha} | ${date} | for coauthor comments, not for distribution"

mkdir -p drafts
latexmk -pdf -silent -jobname="$name" -outdir=drafts \
  -usepretex="\\def\\DraftStamp{${stamp}}" main.tex >/dev/null
grep -q "undefined" "drafts/${name}.log" && { echo "undefined references in the draft build" >&2; exit 1; }

git tag -f "draft-${label}" HEAD >/dev/null
echo "drafts/${name}.pdf"
echo "tagged draft-${label} at ${sha}"
