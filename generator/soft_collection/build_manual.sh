#!/bin/bash
# Builds the trainer's manual «Soft Collection»: docx + pdf.
# usage: build_manual.sh [out_dir]     default: Soft_collection next to the generator
# The build stops if the minutes of the steps do not add up to the block or the blocks do not fill the day.
# needs: node with the package `docx` (NODE_PATH may point to it), LibreOffice (soffice)
set -e
G="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$G/../../Soft_collection}"
mkdir -p "$OUT"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
[ -d /opt/node-tools/node_modules/docx ] && export NODE_PATH="/opt/node-tools/node_modules${NODE_PATH:+:$NODE_PATH}"
node "$G/build_manual.js" "$T/Manual_trenera.docx"
zip -q -d "$T/Manual_trenera.docx" '*/' >/dev/null 2>&1 || true        # no folder entries in the archive
(cd "$T" && soffice --headless --convert-to pdf --outdir "$T" "$T/Manual_trenera.docx" >/dev/null 2>&1)
[ -s "$T/Manual_trenera.pdf" ] || { echo "no pdf - LibreOffice did not convert the docx"; exit 2; }
cp "$T/Manual_trenera.docx" "$T/Manual_trenera.pdf" "$OUT/"
echo "pages: $(pdfinfo "$T/Manual_trenera.pdf" | awk '/^Pages/{print $2}')  ->  $OUT"
