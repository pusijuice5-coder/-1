// Blocks of a printed sheet: each returns { els, h } - docx elements and their height in millimetres.
// A block with n: 'fill' (lines, table) or h: 'fill' (write) takes the height the page has left.
const L = require('./doclib');
const { D, mm, PT2MM, LH, C, P, pH, gap, NONE, line, noBorders, allBorders, cell, row, table, split, icon, picture, lineCount, textW, loosen } = L;

const COLORS = { muted: C.muted, main: C.main, dark: C.dark, text: C.text, white: C.white, red: 'B3202A' };
const col = (name, dflt) => (name ? (COLORS[name] || name) : dflt);
const PADX = 1.6;                                   // side padding of a table cell, mm
// A flowing document (trainer notebook, brief) does not fill pages to the line: its rows take the height of their text
// instead of the estimated one, a heading stays with the block under it, a table does not leave one row alone on a page.
let FLOW = false;
const setFlow = v => { FLOW = !!v; };
const inner = (w, pad = PADX) => w - 2 * mm(pad);   // text width inside a cell

function textH(text, W, size, o = {}) {             // height of a paragraph, mm
  return pH(lineCount(text, W, size, o.bold), size, o);
}

// ---------- simple text ----------
function bP(b, W) {
  const size = b.size || 10.5;
  const o = { size, bold: b.bold, color: col(b.color, C.text), align: b.align === 'center' ? D.AlignmentType.CENTER : undefined, lh: b.lh, italic: b.italic, keepNext: !!b.keepNext };
  return { els: [P(b.text, o)], h: textH(b.text, W, size, o) };
}
function bH(b, W) {
  const o = { size: b.size || 12, bold: true, color: C.dark, after: 1.5, keepNext: true, pageBreak: !!b.pageBreak };   // pageBreak: the heading opens a new page
  return { els: [P(b.text, o)], h: textH(b.text, W, o.size, o) };
}

let LISTS = 0;                                      // every numbered list is its own instance and starts from 1
function bList(b, W) {
  const size = b.size || 10.5;
  const inst = b.ordered ? ++LISTS : 0;
  const els = [];
  let h = 0;
  b.items.forEach((t, i, arr) => {
    const o = { size, after: i < arr.length - 1 ? (b.inGap === undefined ? 1.2 : b.inGap) : 0,
      numbering: b.ordered ? { reference: 'num', level: 0, instance: inst } : { reference: 'bul', level: 0 } };
    els.push(P(t, o));
    h += textH(t, W - mm(L.LIST_INDENT), size, o);
  });
  return { els, h };
}
function bNote(b, W) {
  const o = { size: 8.5, color: C.muted };
  return { els: [P(b.text, o)], h: textH(b.text, W, 8.5, o) };
}
function bSpace(b) { return { els: [gap(b.mm || 3)], h: b.mm || 3 }; }

function label(text, W) {
  const o = { size: 10, bold: true, color: C.dark, after: 1 };
  return { els: [P(text, o)], h: textH(text, W, 10, o) };
}

// ---------- writing areas ----------
function bLines(b, W, fillH) {
  const lh = b.lh || 8.5;
  const lab = b.label ? label(b.label, W) : { els: [], h: 0 };
  const n = b.n === 'fill' ? Math.max(1, Math.floor((fillH - lab.h) / lh)) : b.n;
  const rows = [];
  for (let i = 0; i < n; i++) rows.push(row([cell([gap(1)], { w: W, borders: { ...noBorders, bottom: line() } })], { h: lh }));
  return { els: [...lab.els, table(rows, [W])], h: lab.h + n * lh };
}

function bWrite(b, W, fillH) {
  const lab = b.label ? label(b.label, W) : { els: [], h: 0 };
  const h = b.h === 'fill' ? Math.max(12, fillH - lab.h) : b.h;
  const kids = b.hint ? [P(b.hint, { size: 8, color: C.muted })] : [gap(1)];
  const c = cell(kids, { w: W, borders: allBorders(), valign: D.VerticalAlign.TOP, margins: { top: mm(1.2), bottom: 0, left: mm(1.8), right: mm(1.8) } });
  return { els: [...lab.els, table([row([c], { h })], [W])], h: lab.h + h };
}

function bFields(b, W) {
  const lh = b.lh || 9;
  const [lw, fw] = split(W, [b.lw || 0.3, 1 - (b.lw || 0.3)]);
  const rows = [];
  let h = 0;
  for (const f of b.rows) {
    const n = f.lines || 1;
    for (let i = 0; i < n; i++) {
      const lab = i === 0 ? [P(f.label || '', { size: 9.5, bold: true, color: C.dark })] : [gap(1)];
      const pre = i === 0 && f.pre ? [P(f.pre, { size: 9.5, color: C.muted })] : [gap(1)];
      const rh = i === 0 ? Math.max(lh, textH(f.label || '', lw - mm(1.5), 9.5, { bold: true }) + 1.4) : lh;
      rows.push(row([
        cell(lab, { w: lw, valign: D.VerticalAlign.BOTTOM, margins: { top: 0, bottom: mm(0.9), left: 0, right: mm(1.5) } }),
        cell(pre, { w: fw, valign: D.VerticalAlign.BOTTOM, borders: { ...noBorders, bottom: line() }, margins: { top: 0, bottom: mm(0.9), left: mm(0.8), right: 0 } }),
      ], { h: rh, exact: i !== 0 }));
      h += rh;
    }
  }
  return { els: [table(rows, [lw, fw])], h };
}

// ---------- tables ----------
function bTable(b, W, fillH) {
  const size = b.size || 9.5;
  const ws = split(W, b.cols.map(c => c.w || 1));
  const minH = b.rowH || 9;
  const padV = 1.1;
  const rows = [];
  let h = 0;
  const hasHead = b.head !== false && b.cols.some(c => c.head);
  if (hasHead) {
    let hh = 7;
    b.cols.forEach((c, i) => { hh = Math.max(hh, textH(c.head || '', inner(ws[i]), 8.5, { bold: true }) + 2 * padV); });
    rows.push(row(b.cols.map((c, i) => cell([P(c.head || '', { size: 8.5, bold: true, color: C.dark, keepNext: FLOW })],
      { w: ws[i], fill: C.light, borders: allBorders() })), { h: hh, exact: false, header: true }));
    h += hh;
  }
  const nRows = (b.rows || []).length;
  (b.rows || []).forEach((r0, ri) => {
    const r = FLOW ? r0.map((t, i) => (typeof t === 'string' ? loosen(t, inner(ws[i]), size, i === 0 && b.first === 'bold') : t)) : r0;
    // keep: true - the table is not split between pages; in a flowing document the last row never goes to the next page alone
    const keepRow = ri < nRows - 1 && (b.keep || (FLOW && ri === nRows - 2));
    let rh = (b.rowHs && b.rowHs[ri]) || minH;
    const isHint = t => typeof t === 'string' && t[0] === '~';      // '~text' - a small grey prompt at the top of a writing cell
    r.forEach((t, i) => {
      if (!t) return;
      if (isHint(t)) rh = Math.max(rh, textH(t.slice(1), inner(ws[i]), 8.5) + 2 * padV + 6);
      else rh = Math.max(rh, textH(t, inner(ws[i]), size, { bold: i === 0 && b.first === 'bold' }) + 2 * padV);
    });
    rows.push(row(r.map((t, i) => {
      const hint = isHint(t);
      const top = b.valign === 'top';                               // reading tables of a flowing document: the text starts at the top of the cell
      const o = { w: ws[i], borders: allBorders(), valign: t && !hint && !top ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP };
      if (hint) o.margins = { top: mm(1.1), bottom: 0, left: mm(PADX), right: mm(PADX) };
      else if (top) o.margins = { top: mm(padV), bottom: mm(padV), left: mm(PADX), right: mm(PADX) };
      if (i === 0 && b.marks && b.marks[ri]) { o.borders = { ...allBorders(), left: line(b.marks[ri], 48) }; o.fill = b.tints ? b.tints[ri] : undefined; }
      if (b.fillFirst && i === 0) o.fill = C.light;
      if (b.shade && b.shade[ri]) o.fill = C.light;                 // shade: [true, false, ...] - rows with a light fill (group rows)
      if (hint) return cell([P(t.slice(1), { size: 8.5, color: C.muted, keepNext: keepRow })], o);
      return cell(t ? [P(t, { size, bold: i === 0 && b.first === 'bold', color: i === 0 && b.first === 'bold' ? C.dark : C.text, keepNext: keepRow })] : [gap(1, keepRow)], o);
    }), { h: FLOW ? ((b.rowHs && b.rowHs[ri]) || minH) : rh, exact: false }));
    h += rh;
  });
  const extra = b.n === 'fill' ? Math.max(1, Math.floor((fillH - h) / minH)) : (b.n || 0);
  for (let k = 0; k < extra; k++) {
    rows.push(row(ws.map(w => cell([gap(1)], { w, borders: allBorders() })), { h: minH }));
    h += minH;
  }
  return { els: [table(rows, ws)], h };
}

function bGrid(b, W) {
  const ch = b.h || 14;
  const ws = split(W, Array(b.cols).fill(1));
  const rows = [];
  let k = 1;
  for (let r = 0; r < b.rows; r++) {
    rows.push(row(ws.map(w => cell([P(String(k++), { size: 8, color: C.muted })],
      { w, borders: allBorders(), valign: D.VerticalAlign.TOP, margins: { top: mm(0.9), bottom: 0, left: mm(1.2), right: 0 } })), { h: ch }));
  }
  return { els: [table(rows, ws)], h: b.rows * ch };
}

function bScale(b, W) {
  const lab = b.label ? label(b.label, W) : { els: [], h: 0 };
  const names = b.rows || [''];
  const lw = b.rows ? mm(b.lw || 24) : 0;
  const cw = Math.min(mm(11.5), Math.floor((W - lw) / 11));
  const ws = (lw ? [lw] : []).concat(Array(11).fill(cw));
  const rh = b.rowH || 8.5;
  const rows = names.map(name => {
    const cells = [];
    if (lw) cells.push(cell([P(name, { size: 9.5, bold: true, color: C.dark })], { w: lw, margins: { top: 0, bottom: 0, left: 0, right: mm(1) } }));
    for (let i = 0; i <= 10; i++) {
      cells.push(cell([P(String(i), { size: 10, color: C.muted, align: D.AlignmentType.CENTER })], { w: cw, borders: allBorders(), margins: { top: 0, bottom: 0, left: 0, right: 0 } }));
    }
    return row(cells, { h: rh });
  });
  return { els: [...lab.els, table(rows, ws)], h: lab.h + names.length * rh };
}

function bChecks(b, W) {
  const k = b.cols || 1;
  const size = b.size || 10;
  const bw = mm(6.5);
  const gr = b.gapR || 0.8;                 // gapR: millimetres between the text of a column and the box of the next one
  const tw_ = Math.floor(W / k) - bw;
  const ws = [];
  for (let i = 0; i < k; i++) ws.push(bw, tw_);
  ws[ws.length - 1] += W - ws.reduce((a, c) => a + c, 0);
  const rows = [];
  let h = 0;
  const perCol = Math.ceil(b.items.length / k);
  for (let r = 0; r < perCol; r++) {
    const cells = [];
    let rh = b.rowH || 6.6;
    for (let c = 0; c < k; c++) {
      const t = b.items[c * perCol + r];
      const txtW = ws[c * 2 + 1];
      const mr = c < k - 1 ? gr : 0.8;
      if (t !== undefined) rh = Math.max(rh, textH(t, txtW - mm(0.8 + mr), size) + 1.6);
      cells.push(cell(t !== undefined ? [new D.Paragraph({ children: [icon(b.icon || 'box', 3.8)], spacing: { before: 0, after: 0 } })] : [gap(1)],
        { w: ws[c * 2], valign: D.VerticalAlign.TOP, margins: { top: mm(1.1), bottom: 0, left: 0, right: 0 } }));
      cells.push(cell(t !== undefined ? [P(t, { size })] : [gap(1)],
        { w: txtW, valign: D.VerticalAlign.TOP, margins: { top: mm(0.8), bottom: mm(0.8), left: mm(0.8), right: mm(mr) } }));
    }
    rows.push(row(cells, { h: FLOW ? (b.rowH || 6.6) : rh, exact: false }));
    h += rh;
  }
  return { els: [table(rows, ws)], h };
}

// ---------- tinted box ----------
const TONES = {
  info: [C.light, C.main], warn: [C.yellowTint, 'E0A800'], urgent: [C.redTint, C.red], ok: [C.greenTint, '2AA35C'], plain: [null, C.main],
};
function bBox(b, W) {
  const [fill, accent] = TONES[b.tone || 'info'];
  const size = b.size || 10;
  const bar = mm(1.5);                               // the accent bar is a narrow filled column: a thick cell border sits differently in Word and LibreOffice
  const bw = W - bar;
  const padL = 2.4, padR = 3, padV = 2.2;
  const tw_ = bw - mm(padL + padR);
  const kids = [];
  let h = 2 * padV;
  if (b.title) {
    const o = { size: size + 0.5, bold: true, color: C.dark, after: (b.lines || []).length ? 1.5 : 0 };
    kids.push(P(b.title, o));
    h += textH(b.title, tw_, o.size, o);
  }
  (b.lines || []).forEach((t, i, arr) => {
    const o = { size, after: i < arr.length - 1 ? 1.6 : 0 };
    kids.push(P(t, o));
    h += textH(t, tw_, size, o);
  });
  const zero = { top: 0, bottom: 0, left: 0, right: 0 };
  const barCell = cell([gap(1)], { w: bar, fill: accent, borders: noBorders, margins: zero });
  const body = cell(kids, { w: bw, fill, borders: fill ? noBorders : { top: line(), bottom: line(), right: line(), left: NONE },
    valign: D.VerticalAlign.TOP, margins: { top: mm(padV), bottom: mm(padV), left: mm(padL), right: mm(padR) } });
  return { els: [table([row([barCell, body])], [bar, bw])], h };
}

function bPill(b, W) {
  const size = 8;
  const w = Math.min(W, Math.round(textW(b.text.toUpperCase(), size, true) * 20 * 1.12) + mm(6));
  const hh = Math.max(5.6, textH(b.text.toUpperCase(), w - mm(3), size, { bold: true }) + 1.6);   // a pill wider than the column wraps
  const c = cell([P(b.text, { size, bold: true, color: C.dark, caps: true, align: D.AlignmentType.CENTER })], { w, fill: C.bright, margins: { top: 0, bottom: 0, left: mm(1.5), right: mm(1.5) } });
  return { els: [table([row([c], { h: hh, exact: false })], [w])], h: hh };
}

// ---------- plan «если — то» ----------
function bIfThen(b, W) {
  const keys = b.keys || ['Если', 'то'];
  const kw = mm(b.kw || 15);
  const ws = [kw, W - kw];
  const hs = b.hintSize || 9.5;
  const base = (b.rowH || 9.5) * (b.lines || 1);
  const need = t => (t ? textH(t, W - kw - mm(3.3), hs) + 1.3 + (b.room === undefined ? 0 : b.room) : 0);   // room: mm left under the prompt for writing
  const rh1 = Math.max(base, need(b.if)), rh2 = Math.max(base, need(b.then));
  const mk = (key, pre, dark, rh) => row([
    cell([P(key, { size: 9, bold: true, color: dark ? C.white : C.main, caps: true, align: D.AlignmentType.CENTER })],
      { w: kw, fill: dark ? C.main : C.light, borders: allBorders(line(dark ? C.main : C.soft)), margins: { top: 0, bottom: 0, left: 0, right: 0 } }),
    cell(pre ? [P(pre, { size: hs, color: C.muted })] : [gap(1)],
      { w: W - kw, borders: allBorders(), valign: D.VerticalAlign.TOP, margins: { top: mm(1.3), bottom: 0, left: mm(1.8), right: mm(1.5) } }),
  ], { h: rh, exact: false });
  const els = [];
  let h = 0;
  if (b.label) { const p = bPill({ text: b.label }, W); els.push(...p.els, gap(1.5)); h += p.h + 1.5; }
  els.push(table([mk(keys[0], b.if, false, rh1), mk(keys[1], b.then, true, rh2)], ws));
  h += rh1 + rh2;
  return { els, h };
}

// ---------- steps ----------
function bSteps(b, W) {
  const items = b.items;
  if ((b.dir || 'col') === 'row') {
    const ws = split(W, items.map(() => 1));
    let h = 0;
    const cells = items.map((it, i) => {
      const iw = ws[i] - mm(4.4);
      const kids = [];
      let ch = 4.4;
      if (it.k) { kids.push(P(it.k, { size: 15, bold: true, color: C.main, after: 1 })); ch += pH(1, 15, { after: 1 }); }
      if (it.title) { const o = { size: 10, bold: true, color: C.dark, after: it.text ? 1 : 0 }; kids.push(P(it.title, o)); ch += textH(it.title, iw, 10, o); }
      if (it.text) { kids.push(P(it.text, { size: 9 })); ch += textH(it.text, iw, 9); }
      h = Math.max(h, ch);
      return cell(kids, { w: ws[i], fill: C.light, valign: D.VerticalAlign.TOP,
        borders: { top: NONE, bottom: NONE, left: i ? line(C.white, 24) : NONE, right: i < items.length - 1 ? line(C.white, 24) : NONE },
        margins: { top: mm(2.2), bottom: mm(2.2), left: mm(2.2), right: mm(2.2) } });
    });
    return { els: [table([row(cells, { h, exact: false })], ws)], h };
  }
  const kw = mm(b.kw || 11);
  const ws = [kw, W - kw];
  let h = 0;
  const rows = items.map((it, i) => {
    const iw = ws[1] - mm(5);
    const kids = [];
    let ch = 3;
    if (it.title) { const o = { size: 10, bold: true, color: C.dark, after: it.text ? 0.8 : 0 }; kids.push(P(it.title, o)); ch += textH(it.title, iw, 10, o); }
    if (it.text) { kids.push(P(it.text, { size: 9.5 })); ch += textH(it.text, iw, 9.5); }
    ch = Math.max(ch, b.rowH || 8.5);
    h += ch;
    const sep = i < items.length - 1 ? line(C.white, 18) : NONE;
    return row([
      cell([P(String(it.k || i + 1), { size: 12, bold: true, color: C.white, align: D.AlignmentType.CENTER })],
        { w: kw, fill: C.main, borders: { ...noBorders, bottom: sep }, margins: { top: 0, bottom: 0, left: 0, right: 0 } }),
      cell(kids, { w: ws[1], fill: C.light, borders: { ...noBorders, bottom: sep }, margins: { top: mm(1.5), bottom: mm(1.5), left: mm(2.5), right: mm(2.5) } }),
    ], { h: FLOW ? (b.rowH || 8.5) : ch, exact: false });
  });
  return { els: [table(rows, ws)], h };
}

// ---------- picture ----------
function bImg(b, W) {
  const wMm = Math.min(b.w || 60, W / L.MM);
  const hMm = wMm * b._px[1] / b._px[0];
  const al = b.align === 'left' ? D.AlignmentType.LEFT : (b.align === 'right' ? D.AlignmentType.RIGHT : D.AlignmentType.CENTER);
  return { els: [new D.Paragraph({ children: [picture(b._path, wMm, hMm)], alignment: al, spacing: { before: 0, after: 0 } })], h: hMm + 1.2 };
}

// ---------- columns ----------
function bCols(b, W) {
  const g = mm(b.gap === undefined ? 5 : b.gap);
  const n = b.cols.length;
  const ws = split(W, b.cols.map(c => c.w || 1));
  let h = 0;
  const cells = b.cols.map((c, i) => {
    const iw = ws[i] - (i < n - 1 ? g : 0);
    const r = stack(c.items, iw, null, b.inGap);
    h = Math.max(h, r.h);
    const kids = r.els.slice();
    kids.push(gap(0.4));                             // a cell may not end with a table
    return cell(kids, { w: ws[i], valign: D.VerticalAlign.TOP, margins: { top: 0, bottom: 0, left: 0, right: i < n - 1 ? g : 0 } });
  });
  return { els: [table([row(cells)], ws)], h: h + 0.4 };
}

const RENDER = { p: bP, h: bH, list: bList, note: bNote, space: bSpace, lines: bLines, write: bWrite, fields: bFields, table: bTable, grid: bGrid,
  scale: bScale, checks: bChecks, box: bBox, pill: bPill, ifthen: bIfThen, steps: bSteps, img: bImg, cols: bCols };

const isFill = b => (b.n === 'fill' && (b.t === 'lines' || b.t === 'table')) || (b.h === 'fill' && b.t === 'write');

// Stack blocks one under another with gaps; availH (mm) is needed only when some block wants to fill.
function stack(items, W, availH, dfltGap) {
  const G = dfltGap === undefined ? 3 : dfltGap;
  const gaps = items.map((b, i) => (i < items.length - 1 ? (b.gap === undefined ? G : b.gap) : 0));
  const done = items.map(b => {
    if (!RENDER[b.t]) throw new Error('unknown block: ' + b.t);
    return isFill(b) ? null : RENDER[b.t](b, W);
  });
  const fixed = done.reduce((a, r) => a + (r ? r.h : 0), 0) + gaps.reduce((a, c) => a + c, 0);
  const fills = items.filter(isFill);
  let over = 0;
  if (fills.length) {
    if (availH === null || availH === undefined) throw new Error('a fill block needs a page: ' + JSON.stringify(fills[0]).slice(0, 80));
    const left = availH - fixed;
    const total = fills.reduce((a, b) => a + (b.weight || 1), 0);
    items.forEach((b, i) => { if (isFill(b)) done[i] = RENDER[b.t](b, W, Math.max(0, left) * (b.weight || 1) / total); });
    // every fill block rounds down to whole lines: hand the remainder out line by line, top to bottom
    let rest = left - items.reduce((a, b, i) => a + (isFill(b) ? done[i].h : 0), 0);
    for (let moved = true; moved;) {
      moved = false;
      items.forEach((b, i) => {
        if (!isFill(b) || b.t === 'write') return;
        const step = b.t === 'lines' ? (b.lh || 8.5) : (b.rowH || 9);
        if (rest < step - 1e-6) return;
        const r = RENDER[b.t](b, W, done[i].h + step + 1e-6);
        const d = r.h - done[i].h;
        if (d > 1e-6 && d <= rest + 1e-6) { rest -= d; done[i] = r; moved = true; }
      });
    }
  }
  const els = [];
  let h = 0;
  done.forEach((r, i) => {
    els.push(...r.els);
    h += r.h;
    const keep = FLOW && (items[i].t === 'h' || !!items[i].keepNext);   // a heading (or a stage cue) and the gap under it stay with the next block
    if (gaps[i]) { els.push(gap(gaps[i], keep)); h += gaps[i]; }
    else if (i < items.length - 1) els.push(gap(0.3, keep));   // two tables must not merge
  });
  if (availH !== null && availH !== undefined) over = h - availH;
  return { els, h, over };
}

module.exports = { RENDER, stack, isFill, textH, setFlow };
