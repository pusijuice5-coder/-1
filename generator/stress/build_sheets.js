// Build a printed document of numbered sheets: every sheet is exactly one A4 page (workbook, forms, handouts).
//
// usage: node build_sheets.js <prepared.json> <out.docx>
//   prepared.json comes from prep_doc.py: { title, footer, pages: [ { n, kind?, title, tag?, lead?, items: [...] } ] }
//   kind: 'cover' - no title band and no footer; otherwise a title band with the sheet tag.
// The builder prints the height left on every sheet; a negative number means the sheet does not fit.
const L = require('./doclib');
const B = require('./docblocks');
const { D, fs, mm, tw, PT2MM, C, P, pH, gap, NONE, line, noBorders, cell, row, table, split, lineCount } = L;

const PAGE = { w: 11906, h: 16838, top: 14, bottom: 17, left: 18, right: 18, footer: 8 };
const CW = PAGE.w - mm(PAGE.left) - mm(PAGE.right);
const BODY_H = 297 - PAGE.top - PAGE.bottom;        // mm
const SAFETY = 5;                                    // mm kept free at the bottom of every sheet

function titleBand(pg) {
  const [w1, w2] = split(CW, [0.74, 0.26]);
  const size = pg.titleSize || 17;
  const lines = lineCount(pg.title, w1 - mm(2), size, true);
  const o = { size, bold: true, color: C.dark, lh: 1.18 };
  const band = table([row([
    cell([P(pg.title, o)], { w: w1, valign: D.VerticalAlign.BOTTOM, borders: { ...noBorders, bottom: line(C.main, 14) },
      margins: { top: 0, bottom: mm(1.8), left: 0, right: mm(2) } }),
    cell([P(pg.tag || '', { size: 8, bold: true, color: C.main, caps: true, align: D.AlignmentType.RIGHT })],
      { w: w2, valign: D.VerticalAlign.BOTTOM, borders: { ...noBorders, bottom: line(C.main, 14) }, margins: { top: 0, bottom: mm(2.2), left: 0, right: 0 } }),
  ])], [w1, w2]);
  let h = pH(lines, size, o) + 1.8 + 0.6;
  const els = [band, gap(3.5)];
  h += 3.5;
  if (pg.lead) {
    const lo = { size: 10.5, color: C.muted, after: 0 };
    els.push(P(pg.lead, lo), gap(3));
    h += pH(lineCount(pg.lead, CW, 10.5), 10.5, lo) + 3;
  }
  return { els, h };
}

function footer(text) {
  return new D.Footer({ children: [P('', {
    size: 8, color: C.muted, tabStops: [{ type: D.TabStopType.RIGHT, position: CW }],
    children: [
      new D.TextRun({ text, size: 16, color: C.muted, font: L.FONT }),
      new D.TextRun({ children: ['\tстр. ', D.PageNumber.CURRENT], size: 19, bold: true, color: C.dark, font: L.FONT }),
    ],
  })] });
}

function build(data) {
  L.setup(data);
  const report = [];
  const sections = data.pages.map((pg, idx) => {
    const cover = pg.kind === 'cover';
    const head = cover ? { els: [], h: 0 } : titleBand(pg);
    const avail = BODY_H - head.h - SAFETY;
    const body = B.stack(pg.items, CW, avail, pg.gap);
    report.push({ n: pg.n, left: Math.round((avail - body.h) * 10) / 10, title: pg.title });
    return {
      properties: {
        page: { size: { width: PAGE.w, height: PAGE.h },
          margin: { top: mm(PAGE.top), bottom: mm(PAGE.bottom), left: mm(PAGE.left), right: mm(PAGE.right), header: mm(6), footer: mm(PAGE.footer) } },
        titlePage: false,
      },
      footers: cover ? { default: new D.Footer({ children: [gap(1)] }) } : { default: footer(data.footer || '') },
      children: [...head.els, ...body.els],
    };
  });
  const doc = new D.Document({
    creator: 'Учебный центр', title: data.title || '', description: '',
    styles: { default: { document: { run: { font: L.FONT, size: 21, color: C.text } } } },
    sections,
  });
  return { doc, report };
}

async function main() {
  const [src, out] = process.argv.slice(2);
  const data = JSON.parse(fs.readFileSync(src, 'utf8'));
  const { doc, report } = build(data);
  fs.writeFileSync(out, await D.Packer.toBuffer(doc));
  let bad = 0;
  for (const r of report) {
    const flag = r.left < 0 ? '  <-- DOES NOT FIT' : '';
    if (r.left < 0) bad += 1;
    console.log(`sheet ${String(r.n).padStart(2)}: ${String(r.left).padStart(6)} mm left${flag}`);
  }
  console.log(`built ${out} | sheets ${report.length} | do not fit: ${bad}`);
  if (bad) process.exitCode = 2;
}

main();
