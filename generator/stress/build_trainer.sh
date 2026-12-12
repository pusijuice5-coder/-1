#!/bin/bash
# Builds the trainer notebook and the brief for the customer: docx + pdf, then runs the checks.
#
# usage: build_trainer.sh [out_dir] [--final]
#   out_dir   where the four files go (default: Stress_menedzhment/komplekt next to the generator)
#   --final   print the page «Если участнику стало плохо» without the red note «Порядок — предложение…»
#             (only after HR and the psychologist or the doctor of the bank have approved the order)
#   KEEP=dir  (environment) keep the intermediate files there: sources, build logs, check reports, pages.json
#
# A failed check stops the build: nothing is copied to out_dir.
#
# The notebook is built at least twice: the contents and the references «стр. N» need the page of every chapter,
# and the pages are known only after the layout. The build repeats until the page numbers stop changing.
#
# needs: python3, node with the package `docx`, LibreOffice (soffice), poppler (pdftotext, pdffonts), the font Inter
set -e
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Stress_menedzhment/komplekt}"
FINAL=""
for a in "$@"; do [ "$a" = "--final" ] && FINAL="--final"; done
[ "$OUT" = "--final" ] && OUT="$G/../../Stress_menedzhment/komplekt"
mkdir -p "$OUT"
T="$(mktemp -d)"
trap '[ -n "$KEEP" ] && mkdir -p "$KEEP" && cp -r "$T"/. "$KEEP"/; rm -rf "$T"' EXIT

build() {      # build <name of the result> <argument of trainer_book.py: pages.json, brief or nothing>
    python3 -I "$G/trainer_book.py" "$T/$1_src.json" $2 >/dev/null
    python3 -I "$G/prep_doc.py" "$T/$1_src.json" "$T/$1_prep.json" "$G/assets" >/dev/null
    node "$G/build_sheets.js" "$T/$1_prep.json" "$T/$1.docx" $FINAL > "$T/$1_build.log"
    zip -q -d "$T/$1.docx" '*/' >/dev/null 2>&1 || true                    # no folder entries in the archive
    (cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/$1.docx" >/dev/null 2>&1)
    [ -s "$T/$1.pdf" ] || { echo "$1: no pdf - LibreOffice did not convert the docx"; exit 2; }
}

check() {      # check <name of the result> <arguments of check_flow.py>: the summary; a failure stops the build
    if python3 -I "$G/check_flow.py" "$T/$1_src.json" "$T/$1.pdf" "$T/$1.docx" $2 $FINAL > "$T/$1_check.log"; then
        grep -v '^   \|^      \|^fields' "$T/$1_check.log"
    else
        cat "$T/$1_check.log"
        echo "$1: the check failed - nothing is copied to $OUT"
        exit 1
    fi
}

N=03_Tetrad_trenera
build $N ""
python3 -I "$G/flow_pages.py" "$T/${N}_src.json" "$T/$N.pdf" "$T/pages.json" >/dev/null
STABLE=""
for pass in 2 3 4 5; do
    cp "$T/pages.json" "$T/pages_prev.json"
    build $N "$T/pages.json"
    python3 -I "$G/flow_pages.py" "$T/${N}_src.json" "$T/$N.pdf" "$T/pages.json" >/dev/null
    if cmp -s "$T/pages.json" "$T/pages_prev.json"; then STABLE=$pass; break; fi
done
[ -n "$STABLE" ] || { echo "the page numbers did not settle in five passes"; exit 2; }
echo "trainer notebook: the page numbers are stable after pass $STABLE"
check $N "--pages $T/pages.json --max-pages 50"

B=04_Brif_zakazchiku
build $B brief
check $B "--max-pages 2"

cp "$T/$N.docx" "$T/$N.pdf" "$T/$B.docx" "$T/$B.pdf" "$OUT"/
echo "done: $OUT"
