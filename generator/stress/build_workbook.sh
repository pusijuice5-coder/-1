#!/bin/bash
# Builds the participant workbook and its spare sheets: docx + pdf, then runs the checks.
#
# usage: build_workbook.sh [out_dir] [--final]
#   out_dir   where the four files go (default: Stress_menedzhment/komplekt next to the generator)
#   --final   print without the red notes: «Черновик листа» on the sheets 6, 7, 8, 17 and the spare sheet 7, «Запасной лист» on the
#             spare sheets 19 and 20 (only after the bank has approved every sheet that goes to print)
#
# A failed check stops the build: nothing is copied to out_dir.
#
# needs: python3, node with the package `docx`, LibreOffice (soffice), poppler (pdftotext), the font Inter
set -e
set -o pipefail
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

check() {      # check <name of the result> <lines of the summary> <arguments of check_sheets.py>: a failure stops the build
    local n="$1" k="$2"
    shift 2
    if python3 -I "$G/check_sheets.py" "$T/${n}_src.json" "$T/$n.pdf" "$T/$n.docx" "$@" $FINAL > "$T/${n}_check.log"; then
        tail -n "$k" "$T/${n}_check.log"
    else
        cat "$T/${n}_check.log"
        echo "$n: the check failed - nothing is copied to $OUT"
        exit 1
    fi
}

build 02_Rabochaya_tetrad ""
check 02_Rabochaya_tetrad 4 --pages 26 --gates 6,7,8,17 --slides --skip-slides 15-В

build 02_Rabochaya_tetrad_zapasnye_listy spare
check 02_Rabochaya_tetrad_zapasnye_listy 1 --pages 3 --gates 7,19,20 --last 26

cp "$T"/02_Rabochaya_tetrad.docx "$T"/02_Rabochaya_tetrad.pdf "$T"/02_Rabochaya_tetrad_zapasnye_listy.docx "$T"/02_Rabochaya_tetrad_zapasnye_listy.pdf "$OUT"/
echo "done: $OUT"
