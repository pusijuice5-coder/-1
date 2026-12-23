#!/bin/bash
# Builds the files of the folder 06_Do_i_posle: the questionnaire before the training, the memo for the manager,
# the reminders (docx + pdf) and the slides of the meeting in a month (pptx); then runs the checks.
# The two printed sheets of the meeting (D05, D06) come from build_cards.sh.
#
# usage: build_after.sh [kit_dir] [--final]
#   kit_dir   the kit folder (default: Stress_menedzhment/komplekt next to the generator); the files go to its 06_Do_i_posle
#   --final   print the questionnaire and the memo without the red notes «Черновик…» (only after the bank has approved them)
#   KEEP=dir  (environment) keep the intermediate files there: sources, build logs, check reports
#
# A failed check stops the build: nothing is copied to the kit.
#
# needs: python3 with python-pptx, node with the package `docx`, LibreOffice (soffice), poppler, the font Inter
set -e
G="$(cd "$(dirname "$0")" && pwd)"
KIT="${1:-$G/../../Stress_menedzhment/komplekt}"
FINAL=""
for a in "$@"; do [ "$a" = "--final" ] && FINAL="--final"; done
[ "$KIT" = "--final" ] && KIT="$G/../../Stress_menedzhment/komplekt"
OUT="$KIT/06_Do_i_posle"
T="$(mktemp -d)"
trap '[ -n "$KEEP" ] && mkdir -p "$KEEP" && cp -r "$T"/. "$KEEP"/; rm -rf "$T"' EXIT

doc() {        # doc <name of the result> <document of after_docs.py> <pages allowed>
    python3 -I "$G/after_docs.py" "$T/$1_src.json" $2 >/dev/null
    python3 -I "$G/prep_doc.py" "$T/$1_src.json" "$T/$1_prep.json" "$G/assets" >/dev/null
    node "$G/build_sheets.js" "$T/$1_prep.json" "$T/$1.docx" $FINAL > "$T/$1_build.log"
    zip -q -d "$T/$1.docx" '*/' >/dev/null 2>&1 || true                    # no folder entries in the archive
    (cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/$1.docx" >/dev/null 2>&1)
    [ -s "$T/$1.pdf" ] || { echo "$1: no pdf - LibreOffice did not convert the docx"; exit 2; }
    if python3 -I "$G/check_flow.py" "$T/$1_src.json" "$T/$1.pdf" "$T/$1.docx" --max-pages $3 $FINAL > "$T/$1_check.log"; then
        echo "$1: $(grep '^RESULT' "$T/$1_check.log") | $(grep -c '^warn' "$T/$1_check.log") warnings | $(grep '^fields' "$T/$1_check.log")"
    else
        cat "$T/$1_check.log"
        echo "$1: the check failed - nothing is copied to $OUT"
        exit 1
    fi
}

doc D01_Anketa_do_treninga anketa 2
doc D02_Pamyatka_rukovoditelyu pamyatka 2
doc D03_Napominaniya napominaniya 2

# the slides of the meeting in a month: build, check the package, put the title and the first slide as the thumbnail
D=D04_Vstrecha_cherez_mesyac
if python3 "$G/build_meeting.py" "$G/base_template.pptx" "$G/assets" "$G/meeting_notes.json" "$T/${D}_raw.pptx" "${PALETTE:-bank}" > "$T/${D}_build.log"; then
    echo "$D: $(grep '^RESULT' "$T/${D}_build.log") | $(grep '^palette' "$T/${D}_build.log")"
else
    cat "$T/${D}_build.log"
    echo "$D: the slides differ from the list or a text does not fit - nothing is copied to $OUT"
    exit 1
fi
(cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/${D}_raw.pptx" >/dev/null 2>&1)
[ -s "$T/${D}_raw.pdf" ] || { echo "$D: no pdf - LibreOffice did not convert the pptx"; exit 2; }
pdftoppm -jpeg -f 1 -l 1 -scale-to-x 256 -scale-to-y 144 "$T/${D}_raw.pdf" "$T/thumb"
python3 -I "$G/finalize_pptx.py" "$T/${D}_raw.pptx" "$T/$D.pptx" "Встреча через месяц · Стресс-менеджмент: тренинг навыков" 9 "$T/thumb-1.jpg" >/dev/null
python3 -I "$G/check_pptx.py" "$T/$D.pptx" > "$T/${D}_check.log"
grep -q '^RESULT OK' "$T/${D}_check.log" || { cat "$T/${D}_check.log"; echo "$D: the package check failed - nothing is copied to $OUT"; exit 1; }
echo "$D: package $(grep '^RESULT' "$T/${D}_check.log") | $(grep '^parts' "$T/${D}_check.log")"

mkdir -p "$OUT"
for n in D01_Anketa_do_treninga D02_Pamyatka_rukovoditelyu D03_Napominaniya; do cp "$T/$n.docx" "$T/$n.pdf" "$OUT"/; done
cp "$T/$D.pptx" "$OUT"/
echo "done: $OUT"
