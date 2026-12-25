#!/bin/bash
# Builds the deck «Soft Collection»: pptx + pdf (the pdf is a preview: the notes are only in the pptx).
# usage: build_deck.sh [out_dir]     default: Soft_collection next to the generator
# needs: python3 with python-pptx, numpy, Pillow; node (the notes are taken from the manual's sources); LibreOffice (soffice)
# The text is set in Tahoma: on a machine without it the line breaks are measured with a similar font.
set -e
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Soft_collection}"
mkdir -p "$OUT"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
[ -d /opt/node-tools/node_modules ] && export NODE_PATH="/opt/node-tools/node_modules${NODE_PATH:+:$NODE_PATH}"
python3 "$G/deck/build_deck.py" "$T/Prezentaciya_treninga.pptx" "$T/outline.txt"
(cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/Prezentaciya_treninga.pptx" >/dev/null 2>&1)
[ -s "$T/Prezentaciya_treninga.pdf" ] || { echo "no pdf - LibreOffice did not convert the pptx"; exit 2; }
cp "$T/Prezentaciya_treninga.pptx" "$T/Prezentaciya_treninga.pdf" "$OUT/"
[ -n "$OUTLINE" ] && cp "$T/outline.txt" "$OUTLINE"
echo "pages: $(pdfinfo "$T/Prezentaciya_treninga.pdf" | awk '/^Pages/{print $2}')  ->  $OUT"
