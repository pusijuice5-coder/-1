#!/bin/bash
# Builds the trainer deck (70 slides, the appendix П1-П2, the hidden spare slide 15-В) with the notes, the three video
# scenes and the break timer; then runs the checks and copies the file to the kit.
#
# usage: build_deck.sh [out_dir]
#   out_dir   where 01_Prezentaciya_trenera.pptx goes (default: Stress_menedzhment/komplekt next to the generator)
#   KEEP=dir  (environment) keep the intermediate files there: the raw deck, build logs, check reports
#   PALETTE=bank|teal|green  (environment) the look: bank (default) - light glass, white cards, the corporate greens,
#             cut-out pictures from assets/bank; teal, green - the first look on the «We build Products» template
#
# The steps: check_notes.py (the notes bring nothing the structure does not have) -> build_deck.py (the palette,
# the videos from generator/stress/media) -> check_deck.py (headings word for word as in the structure, the order,
# the notes, the fit of the texts) -> finalize_pptx.py (document properties, the first slide as the thumbnail)
# -> check_pptx.py (the package). A failed check stops the build: nothing is copied to out_dir.
# The deck has no red notes «Черновик…» and no key --final.
#
# needs: python3 with python-pptx and Pillow, LibreOffice (soffice), poppler (pdftoppm), the font Inter
set -e
set -o pipefail
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Stress_menedzhment/komplekt}"
STRUCT="$G/../../Stress_menedzhment/Struktura_novogo_treninga.md"
T="$(mktemp -d)"
trap '[ -n "$KEEP" ] && mkdir -p "$KEEP" && cp -r "$T"/. "$KEEP"/; rm -rf "$T"' EXIT
D=01_Prezentaciya_trenera

step() {       # step <name of the log> <summary line: a pattern> <what failed> <command...>; a failure stops the build
    local name="$1" log="$T/$1.log" line="$2" what="$3"
    shift 3
    if "$@" > "$log" 2>&1; then
        echo "$name: $(grep -m 1 -E "$line" "$log")"
    else
        cat "$log"
        echo "$D: $what - nothing is copied to $OUT"
        exit 1
    fi
}

step notes_check '^ИТОГ' "the notes break a rule of check_notes.py" python3 "$G/check_notes.py" "$G/notes.json" "$STRUCT"
step build '^palette' "build_deck.py failed" python3 "$G/build_deck.py" "$G/base_template.pptx" "$G/assets" "$G/notes.json" "$T/${D}_raw.pptx" "${PALETTE:-bank}" "$G/media"
step deck_check '^ИТОГ' "the slides differ from the structure or a text does not fit" python3 "$G/check_deck.py" "$T/${D}_raw.pptx" "$STRUCT" "$G/notes.json"

N=$(python3 -c "import sys; from pptx import Presentation; print(len(Presentation(sys.argv[1]).slides._sldIdLst))" "$T/${D}_raw.pptx")
(cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/${D}_raw.pptx" >/dev/null 2>&1)
[ -s "$T/${D}_raw.pdf" ] || { echo "$D: no pdf - LibreOffice did not convert the pptx"; exit 2; }
pdftoppm -jpeg -f 1 -l 1 -scale-to-x 256 -scale-to-y 144 "$T/${D}_raw.pdf" "$T/thumb" 2>/dev/null
THUMB="$(ls "$T"/thumb-*.jpg | head -n 1)"
python3 -I "$G/finalize_pptx.py" "$T/${D}_raw.pptx" "$T/$D.pptx" "Стресс-менеджмент: тренинг навыков" "$N" "$THUMB" >/dev/null
python3 -I "$G/check_pptx.py" "$T/$D.pptx" > "$T/package_check.log"
grep -q '^RESULT OK' "$T/package_check.log" || { cat "$T/package_check.log"; echo "$D: the package check failed - nothing is copied to $OUT"; exit 1; }
echo "$D: slides $N | package $(grep '^RESULT' "$T/package_check.log") | $(grep '^parts' "$T/package_check.log")"

mkdir -p "$OUT"
cp "$T/$D.pptx" "$OUT"/
echo "done: $OUT"
