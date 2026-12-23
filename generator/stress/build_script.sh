#!/bin/bash
# Builds the rehearsal script of the trainer (script_book.py): docx + pdf, then runs the checks.
#
# usage: build_script.sh [out_dir]
#   out_dir   where the two files go (default: Stress_menedzhment/komplekt next to the generator)
#   KEEP=dir  (environment) keep the intermediate files there
#
# The speech comes from notes.json, the headings from the structure: after a change of either, build the script again.
# A failed check stops the build: nothing is copied to out_dir.
#
# needs: python3, node with the package `docx`, LibreOffice (soffice), poppler (pdftotext, pdffonts), the font Inter
set -e
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Stress_menedzhment/komplekt}"
T="$(mktemp -d)"
trap '[ -n "$KEEP" ] && mkdir -p "$KEEP" && cp -r "$T"/. "$KEEP"/; rm -rf "$T"' EXIT
N=07_Scenariy_trenera

python3 -I "$G/script_book.py" "$T/${N}_src.json"
python3 -I "$G/prep_doc.py" "$T/${N}_src.json" "$T/${N}_prep.json" "$G/assets" >/dev/null
node "$G/build_sheets.js" "$T/${N}_prep.json" "$T/$N.docx" > "$T/build.log"
zip -q -d "$T/$N.docx" '*/' >/dev/null 2>&1 || true                        # no folder entries in the archive
(cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/$N.docx" >/dev/null 2>&1)
[ -s "$T/$N.pdf" ] || { echo "$N: no pdf - LibreOffice did not convert the docx"; exit 2; }
if python3 -I "$G/check_flow.py" "$T/${N}_src.json" "$T/$N.pdf" "$T/$N.docx" --max-pages 30 > "$T/check.log"; then
    grep -v '^   \|^      \|^fields' "$T/check.log"
else
    cat "$T/check.log"
    echo "$N: the check failed - nothing is copied to $OUT"
    exit 1
fi
mkdir -p "$OUT"
cp "$T/$N.docx" "$T/$N.pdf" "$OUT"/
echo "done: $OUT"
