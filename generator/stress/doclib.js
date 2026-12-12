// Shared helpers for the docx builders (workbook, trainer notebook, handouts).
// Every paragraph has an exact line height and every writing row an exact height,
// so a block is as tall in Word as it is in LibreOffice and the builder can fill a page to the line.
const D = require('docx');
const fs = require('fs');
const path = require('path');

const MM = 56.6929;                       // twentieths of a point in one millimetre
const mm = v => Math.round(v * MM);
const tw = v => Math.round(v * 20);       // points -> twentieths of a point
const PT2MM = 0.352778;
const FONT = 'Inter';
const LH = 1.32;                          // line height as a share of the font size

const C = {
  dark: '0B3C49', main: '0F7F8C', light: 'E6F0F2', soft: 'C9E1E5', muted: '4C6770', text: '1D2B30', rule: '9FB6BC',
  bright: '5FE0D0', white: 'FFFFFF', green: '3CD278', yellow: 'FFC837', orange: 'FF784B', red: 'F0323C',
  redTint: 'FDE8E9', yellowTint: 'FFF6D9', greenTint: 'E3F6EA', orangeTint: 'FFEBE3',
};

let METRICS = { r: {}, b: {} };
let ICONS = '';
const setup = (data) => { METRICS = data._metrics; ICONS = data._icons; };

// ---------- text measuring ----------
function textW(s, size, bold) {           // width in points
  const tab = METRICS[bold ? 'b' : 'r'];
  let w = 0;
  for (const ch of s) w += (tab[ch] !== undefined ? tab[ch] : 0.62);
  return w * size;
}

function parseMarkup(s) {                 // '**bold**' -> segments
  const out = [];
  String(s).split('**').forEach((p, i) => { if (p) out.push({ text: p, bold: i % 2 === 1 }); });
  return out.length ? out : [{ text: '', bold: false }];
}

function lineCount(s, widthDxa, size, bold) {
  const W = (widthDxa / 20) * 0.975;      // the renderers measure a little differently
  const anyBold = bold || String(s).includes('**');
  const plain = String(s).replace(/\*\*/g, '');
  const sp = textW(' ', size, anyBold);
  let lines = 1, cur = 0;
  for (const word of plain.split(' ')) {
    const w = textW(word, size, anyBold);
    if (cur === 0) cur = w;
    else if (cur + sp + w <= W) cur += sp + w;
    else { lines += 1; cur = w; }
  }
  return lines;
}

// Typography glues short words to their neighbours with no-break spaces. In a narrow cell such a chain can be wider
// than the cell, and the renderer then breaks it in the middle of a word: unglue the chains that do not fit.
function loosen(s, widthDxa, size, bold) {
  const W = (widthDxa / 20) * 0.975;
  return String(s).split(' ').map(tok => {
    if (!tok.includes('\u00a0')) return tok;
    const wide = textW(tok.replace(/\*\*/g, ''), size, bold || tok.includes('**')) > W;
    return wide ? tok.replace(/\u00a0/g, ' ') : tok;
  }).join(' ');
}

// ---------- paragraphs ----------
function P(text, o = {}) {
  const size = o.size || 10.5;
  const segs = Array.isArray(text) ? text : parseMarkup(text);
  const runs = segs.map(seg => new D.TextRun({
    text: seg.text, bold: !!(o.bold || seg.bold), italics: !!o.italic, size: Math.round(size * 2),
    color: seg.color || o.color || C.text, font: FONT, allCaps: !!o.caps, characterSpacing: o.track,
  }));
  return new D.Paragraph({
    children: o.children || runs, alignment: o.align, keepNext: !!o.keepNext, keepLines: true,
    spacing: { before: tw(o.before || 0), after: tw(o.after || 0), line: tw(size * (o.lh || LH)), lineRule: D.LineRuleType.EXACT },
    indent: o.indent, pageBreakBefore: !!o.pageBreak, tabStops: o.tabStops, border: o.border, numbering: o.numbering,
  });
}
const pH = (lines, size, o = {}) => (lines * size * (o.lh || LH) + (o.before || 0) + (o.after || 0)) * PT2MM;   // mm

function gap(h, keepNext) {               // empty paragraph h millimetres tall; keepNext: it stays on the page of the next block
  return new D.Paragraph({
    keepNext: !!keepNext,
    children: [new D.TextRun({ text: '', size: 2, font: FONT })],
    spacing: { before: 0, after: 0, line: Math.max(20, mm(h)), lineRule: D.LineRuleType.EXACT },
  });
}

// ---------- tables ----------
const NONE = { style: D.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const line = (color = C.rule, size = 6) => ({ style: D.BorderStyle.SINGLE, size, color });
const noBorders = { top: NONE, bottom: NONE, left: NONE, right: NONE };
const allBorders = (b = line()) => ({ top: b, bottom: b, left: b, right: b });

function cell(children, o = {}) {
  return new D.TableCell({
    children: children.length ? children : [gap(1)],
    width: { size: o.w, type: D.WidthType.DXA },
    shading: o.fill ? { type: D.ShadingType.CLEAR, fill: o.fill, color: 'auto' } : undefined,
    borders: o.borders || noBorders,
    verticalAlign: o.valign || D.VerticalAlign.CENTER,
    margins: o.margins || { top: 0, bottom: 0, left: mm(1.6), right: mm(1.6) },
    columnSpan: o.span, rowSpan: o.rowSpan,
  });
}

function row(cells, o = {}) {
  return new D.TableRow({
    children: cells, cantSplit: true, tableHeader: !!o.header,
    height: o.h ? { value: mm(o.h), rule: o.exact === false ? D.HeightRule.ATLEAST : D.HeightRule.EXACT } : undefined,
  });
}

function table(rows, widths, o = {}) {
  return new D.Table({
    rows, columnWidths: widths, layout: D.TableLayoutType.FIXED,
    width: { size: widths.reduce((a, b) => a + b, 0), type: D.WidthType.DXA },
    alignment: o.align, indent: o.indent ? { size: o.indent, type: D.WidthType.DXA } : undefined,
    borders: { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE },
  });
}

function split(W, shares) {               // column widths that add up to W exactly
  const total = shares.reduce((a, b) => a + b, 0);
  const ws = shares.map(s => Math.floor(W * s / total));
  ws[ws.length - 1] += W - ws.reduce((a, b) => a + b, 0);
  return ws;
}

function icon(name, sizeMm) {
  const px = Math.round(sizeMm / 0.264583);
  return new D.ImageRun({ type: 'png', data: fs.readFileSync(path.join(ICONS, name + '.png')), transformation: { width: px, height: px } });
}

function picture(file, wMm, hMm, type) {
  const k = 1 / 0.264583;
  return new D.ImageRun({ type: type || (file.toLowerCase().endsWith('.png') ? 'png' : 'jpg'), data: fs.readFileSync(file),
    transformation: { width: Math.round(wMm * k), height: Math.round(hMm * k) } });
}

// ---------- lists ----------
// Real Word lists (the trainer edits the file): one bullet list and a numbered list that restarts with every `instance`.
const LIST_INDENT = 5.2;                  // mm: where the text of a list item starts
const NUMBERING = {
  config: [
    { reference: 'bul', levels: [{ level: 0, format: D.LevelFormat.BULLET, text: '•', alignment: D.AlignmentType.LEFT,
      style: { paragraph: { indent: { left: mm(LIST_INDENT), hanging: mm(3.6) } }, run: { font: FONT, color: C.main, bold: true } } }] },
    { reference: 'num', levels: [{ level: 0, format: D.LevelFormat.DECIMAL, text: '%1.', alignment: D.AlignmentType.LEFT,
      style: { paragraph: { indent: { left: mm(LIST_INDENT), hanging: mm(LIST_INDENT) } }, run: { font: FONT, color: C.main, bold: true } } }] },
  ],
};

module.exports = { D, fs, path, MM, mm, tw, PT2MM, FONT, LH, C, setup, textW, parseMarkup, lineCount, loosen, P, pH, gap, NONE, line, noBorders, allBorders,
  cell, row, table, split, icon, picture, NUMBERING, LIST_INDENT };
