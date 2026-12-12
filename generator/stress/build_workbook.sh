#!/bin/bash
# Builds the participant workbook and its spare sheets: docx + pdf, then runs the checks.
#
# usage: build_workbook.sh [out_dir] [--final]
#   out_dir   where the four files go (default: Stress_menedzhment/komplekt next to the generator)
#   --final   print the sheets without the red notes «Черновик листа» (only after the bank has approved the sheets 6, 7, 8 and 17)
#
# A failed check stops the build: nothing is copied to out_dir.
#
# needs: python3, node with the package `docx`, LibreOffice (soffice), poppler (pdftotext), the font Inter
set -e
set -o pipefail      # the checks print through `tail`: without pipefail their exit code is lost and the files are copied anyway
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Stress_menedzhment/komplekt}"
FINAL=""
for a in "$@"; do [ "$a" = "--final" ] && FINAL="--final"; done
[ "$OUT" = "--final" ] && OUT="$G/../../Stress_menedzhment/komplekt"
mkdir -p "$OUT"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

build() {      # build <name of the result> <argument of workbook.py>
    python3 -I "$G/workbook.py" "$T/$1_src.json" $2
    python3 -I "$G/prep_doc.py" "$T/$1_src.json" "$T/$1_prep.json" "$G/assets"
    node "$G/build_sheets.js" "$T/$1_prep.json" "$T/$1.docx" $FINAL       # exit code 2: a sheet does not fit its page
    zip -q -d "$T/$1.docx" '*/' >/dev/null 2>&1 || true                    # no folder entries in the archive
    (cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/$1.docx" >/dev/null 2>&1)
}

build 02_Rabochaya_tetrad ""
python3 -I "$G/check_sheets.py" "$T/02_Rabochaya_tetrad_src.json" "$T/02_Rabochaya_tetrad.pdf" "$T/02_Rabochaya_tetrad.docx" \
    --pages 26 --gates 6,7,8,17 --slides --skip-slides 15-В $FINAL | tail -4

build 02_Rabochaya_tetrad_zapasnye_listy spare
python3 -I "$G/check_sheets.py" "$T/02_Rabochaya_tetrad_zapasnye_listy_src.json" "$T/02_Rabochaya_tetrad_zapasnye_listy.pdf" \
    "$T/02_Rabochaya_tetrad_zapasnye_listy.docx" --pages 3 --gates 7,19,20 --last 26 $FINAL | tail -1

cp "$T"/02_Rabochaya_tetrad.docx "$T"/02_Rabochaya_tetrad.pdf "$T"/02_Rabochaya_tetrad_zapasnye_listy.docx "$T"/02_Rabochaya_tetrad_zapasnye_listy.pdf "$OUT"/
echo "done: $OUT"
