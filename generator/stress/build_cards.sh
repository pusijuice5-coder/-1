#!/bin/bash
# Builds the cards, memos and print sheets: PDF for printing, then runs the checks and copies the files to the kit.
#
# usage: build_cards.sh [kit_dir] [--final]
#   kit_dir   the kit folder (default: Stress_menedzhment/komplekt next to the generator); every file goes to the
#             subfolder named in its `dir` in cards_content/files.json
#   --final   print without the red notes «Черновик…» (only after the bank has approved these cards)
#   KEEP=dir  (environment) keep the intermediate files there: html, manifest.json, fit.json, the check report
#
# A failed check stops the build: nothing is copied to the kit.
#
# needs: python3, node with the package `playwright` and its Chromium, poppler (pdftotext, pdffonts, pdfinfo)
set -e
G="$(cd "$(dirname "$0")" && pwd)"
KIT="${1:-$G/../../Stress_menedzhment/komplekt}"
FINAL=""
for a in "$@"; do [ "$a" = "--final" ] && FINAL="--final"; done
[ "$KIT" = "--final" ] && KIT="$G/../../Stress_menedzhment/komplekt"
T="$(mktemp -d)"
trap '[ -n "$KEEP" ] && mkdir -p "$KEEP" && cp -r "$T"/. "$KEEP"/; rm -rf "$T"' EXIT

python3 -I "$G/cards_print.py" "$G/cards_content" $FINAL > "$T/print.log"         # the sheet «Как печатать»: copies and sheets per group size
python3 -I "$G/cards.py" "$G/cards_content" "$T" $FINAL > "$T/build.log"
node "$G/cards_render.js" "$T" > "$T/render.log" || { cat "$T/render.log"; echo "the cards do not fit - nothing is copied to $KIT"; exit 1; }
if python3 -I "$G/cards_check.py" "$T" $FINAL > "$T/check.log"; then
    tail -n 3 "$T/check.log"
else
    cat "$T/check.log"
    echo "the check failed - nothing is copied to $KIT"
    exit 1
fi
python3 -I - "$T" "$KIT" <<'PY'
import io, json, os, shutil, sys
t, kit = sys.argv[1:3]
man = json.load(io.open(os.path.join(t, 'manifest.json'), encoding='utf-8'))
n = 0
for f in man['files']:
    d = os.path.join(kit, f.get('dir') or '')
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(t, f['file'] + '.pdf'), os.path.join(d, f['file'] + '.pdf'))
    n += 1
print('copied %d files to %s' % (n, os.path.abspath(kit)))
PY
