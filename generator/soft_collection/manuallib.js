// The trainer's manual in the layout of the «Стресс-менеджмент» manual: every block of the day is a table of two columns
// (Время, Тема, Результат, Подготовка и материалы, Ход работы, Вывод, Связка, Для тренера).
// Sizes, colours and the font are the same as in that manual. Added here: appendices (headings, tables, scripts).
const D = require('docx');

const FONT = 'Times New Roman';
const SZ = 24;                                   // half-points: 12 pt
const W_LABEL = 2418, W_BODY = 7694;             // widths of the two columns, as in the old manual
const C = { light: 'DEEAF6', mid: '9CC2E5', head: '5B9BD5', white: 'FFFFFF', black: '000000', red: 'FF0000', grey: '333333' };

const mins = t => { const [h, m] = t.split(':').map(Number); return h * 60 + m; };
function minutesWord(n) {                        // 1 минута, 2 минуты, 5 минут
  const a = n % 10, b = n % 100;
  if (a === 1 && b !== 11) return 'минута';
  if (a >= 2 && a <= 4 && (b < 12 || b > 14)) return 'минуты';
  return 'минут';
}
const dur = n => `${n} ${minutesWord(n)}`;

// ---------- inline text: **bold**, {{red field}} ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\{\{[^}]+\}\})/g;
  let last = 0, m;
  const push = (s, extra) => { if (s) out.push(new D.TextRun({ text: s, font: FONT, size: SZ, ...base, ...extra })); };
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index), {});
    const tok = m[0];
    if (tok.startsWith('**')) push(tok.slice(2, -2), { bold: true });
    else push(tok.slice(2, -2), { color: C.red });
    last = m.index + tok.length;
  }
  push(text.slice(last), {});
  return out;
}

const para = (children, opts = {}) => new D.Paragraph({ children, spacing: { before: 60, after: 60 }, ...opts });
const J = D.AlignmentType.JUSTIFIED;

// ---------- the pieces of «Ход работы» ----------
// No «keep with next» in the pieces: Word reads it as «keep this row with the next one» and would move the whole long row.
// Only the short head rows of a block (Время, Тема, Результат, Подготовка) carry it, so that the head is not left alone at the foot of a page.
// step:    ['step', 'Приветствие', 2] -> «1. Приветствие – 2 минуты.» bold and underlined
// say:     what the trainer says: italic, the first line is indented
// do:      what the trainer does: bold
// ask:     the questions of the trainer: «?» and the question in italic
// list:    bullets inside the speech: italic
// plain:   bullets in plain type
// note:    a remark in plain type
function piece(p, stepNo) {
  const [kind, body, n] = p;
  switch (kind) {
    case 'step':
      return [para([new D.TextRun({ text: `${stepNo}.  `, font: FONT, size: SZ, bold: true }),
        new D.TextRun({ text: `${body} – ${dur(n)}.`, font: FONT, size: SZ, bold: true, underline: {} })],
      { spacing: { before: 160, after: 80 }, indent: { left: 360 } })];
    case 'say':
      return [para(runs(body, { italics: true }), { indent: { firstLine: 340 }, alignment: J })];
    case 'do':
      return [para(runs(body, { bold: true }), { alignment: J })];
    case 'note':
      return [para(runs(body), { alignment: J })];
    case 'ask':
      return body.map(q => para([new D.TextRun({ text: '?   ', font: FONT, size: SZ, color: C.grey }), ...runs(q, { italics: true })],
        { indent: { left: 560, hanging: 320 }, spacing: { before: 20, after: 20 } }));
    case 'list':
      return body.map(q => para(runs(q, { italics: true }),
        { numbering: { reference: 'dots', level: 0 }, spacing: { before: 20, after: 20 }, alignment: J }));
    case 'plain':
      return body.map(q => para(runs(q),
        { numbering: { reference: 'dots', level: 0 }, spacing: { before: 20, after: 20 }, alignment: J }));
    default:
      throw new Error('unknown piece: ' + kind);
  }
}

const border = { style: D.BorderStyle.SINGLE, size: 4, color: C.black };
const borders = { top: border, bottom: border, left: border, right: border };
const margins = { top: 40, bottom: 40, left: 108, right: 108 };

function labelCell(text, strong, keep) {
  return new D.TableCell({
    width: { size: W_LABEL, type: D.WidthType.DXA }, borders, margins,
    shading: { type: D.ShadingType.CLEAR, fill: strong ? C.mid : C.light, color: 'auto' },
    verticalAlign: strong ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP,
    children: [para([new D.TextRun({ text, font: FONT, size: SZ, bold: true, color: strong ? C.white : C.black })],
      { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 60 }, keepNext: !!keep })],
  });
}

function bodyCell(children, fill, width = W_BODY) {
  return new D.TableCell({
    width: { size: width, type: D.WidthType.DXA }, borders, margins,
    shading: fill ? { type: D.ShadingType.CLEAR, fill, color: 'auto' } : undefined,
    verticalAlign: fill ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP,
    children,
  });
}

const row = (cells, opts = {}) => new D.TableRow({ children: cells, ...opts });
const timeLabel = b => `${b.start} - ${b.end}`;

// ---------- one block of the day; no is its number in the programme ----------
function block(b, no) {
  const head = (strongText, rest) => bodyCell([para([
    new D.TextRun({ text: strongText, font: FONT, size: SZ, bold: true, color: C.white }),
    ...(rest ? [new D.TextRun({ text: rest, font: FONT, size: SZ, color: C.white })] : []),
  ], { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 100 }, keepNext: true })], C.head);

  const plain = (t, keep) => (Array.isArray(t) ? t : [t]).map(s => para(runs(s), { alignment: J, keepNext: !!keep }));
  const speech = t => (Array.isArray(t) ? t : [t]).map(s => para(runs(s, { italics: true }), { alignment: J }));

  let n = 0;
  const flow = [];
  for (const p of b.flow) { if (p[0] === 'step') n += 1; flow.push(...piece(p, n)); }

  const forTrainer = b.forTrainer && b.forTrainer.length
    ? b.forTrainer.map(s => para(runs(s), { numbering: { reference: 'dots', level: 0 }, alignment: J }))
    : [para([])];

  return new D.Table({
    width: { size: W_LABEL + W_BODY, type: D.WidthType.DXA },
    columnWidths: [W_LABEL, W_BODY],
    layout: D.TableLayoutType.FIXED,
    rows: [
      row([labelCell('Время', false, true), head(timeLabel(b) + ' ', `(${dur(mins(b.end) - mins(b.start))})`)], { cantSplit: true }),
      row([labelCell('Тема', false, true), head(`${no}. ${b.theme}`)], { cantSplit: true }),
      row([labelCell('Результат', true, true), bodyCell(plain(b.result, true))], { cantSplit: true }),
      row([labelCell('Подготовка и материалы', true, true), bodyCell(plain(b.prep, true))], { cantSplit: true }),
      row([labelCell('Ход работы'), bodyCell(flow)]),
      row([labelCell('Вывод'), bodyCell(speech(b.conclusion))], { cantSplit: true }),
      row([labelCell('Связка'), bodyCell(speech(b.link))], { cantSplit: true }),
      row([labelCell('Для тренера', true), bodyCell(forTrainer)]),
    ],
  });
}

function pauseTable(b) {
  const w = W_LABEL + W_BODY;
  return new D.Table({
    width: { size: w, type: D.WidthType.DXA }, columnWidths: [w], layout: D.TableLayoutType.FIXED,
    rows: [row([new D.TableCell({ width: { size: w, type: D.WidthType.DXA }, borders, margins,
      shading: { type: D.ShadingType.CLEAR, fill: C.light, color: 'auto' },
      children: [para([new D.TextRun({ text: `${b.start} – ${b.end} (${dur(mins(b.end) - mins(b.start))}: ${b.pause})`, font: FONT, size: SZ, bold: true })],
        { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 100 } })] })])],
  });
}

// ---------- the programme of the day: one table on the first page ----------
function programme(blocks) {
  const W = [560, 1700, 7852];
  const cell = (text, i, o = {}) => new D.TableCell({
    width: { size: W[i], type: D.WidthType.DXA }, borders, margins,
    shading: o.fill ? { type: D.ShadingType.CLEAR, fill: o.fill, color: 'auto' } : undefined,
    children: [para(runs(text, { bold: !!o.bold, color: o.color }), { alignment: i < 2 ? D.AlignmentType.CENTER : D.AlignmentType.LEFT, spacing: { before: 40, after: 40 } })],
  });
  const th = { fill: C.head, bold: true, color: C.white };
  const rows = [row([cell('№', 0, th), cell('Время', 1, th), cell('Блок', 2, th)], { tableHeader: true })];
  let no = 0;
  for (const b of blocks) {
    if (b.pause) rows.push(row([cell('', 0, { fill: C.light }), cell(`${b.start} – ${b.end}`, 1, { fill: C.light }), cell(b.pause[0].toUpperCase() + b.pause.slice(1), 2, { fill: C.light })]));
    else rows.push(row([cell(String(++no), 0, { bold: true }), cell(`${b.start} – ${b.end}`, 1), cell(b.theme + (b.inside ? `. ${b.inside}` : ''), 2)]));
  }
  return new D.Table({ width: { size: W[0] + W[1] + W[2], type: D.WidthType.DXA }, columnWidths: W, layout: D.TableLayoutType.FIXED, rows });
}

// ---------- a legend on the first page: a name and what it stands for ----------
function legend(rows) {
  const W = [1900, 8212];
  return new D.Table({ width: { size: W[0] + W[1], type: D.WidthType.DXA }, columnWidths: W, layout: D.TableLayoutType.FIXED,
    rows: rows.map(([name, text]) => row([
      new D.TableCell({ width: { size: W[0], type: D.WidthType.DXA }, borders, margins, shading: { type: D.ShadingType.CLEAR, fill: C.light, color: 'auto' },
        children: [para([new D.TextRun({ text: name, font: FONT, size: SZ, bold: true })], { alignment: D.AlignmentType.CENTER, spacing: { before: 40, after: 40 } })] }),
      new D.TableCell({ width: { size: W[1], type: D.WidthType.DXA }, borders, margins,
        children: [para(runs(text), { spacing: { before: 40, after: 40 } })] }),
    ], { cantSplit: true })) });
}

// ---------- the checks: the time of the steps and of the blocks ----------
function check(blocks) {
  const errors = [];
  let total = 0;
  blocks.forEach((b, i) => {
    const len = mins(b.end) - mins(b.start);
    if (len <= 0) errors.push(`${b.start}: the block ends before it starts`);
    if (i > 0 && blocks[i - 1].end !== b.start) errors.push(`${b.start}: the block does not start where the previous one ends (${blocks[i - 1].end})`);
    if (b.pause) return;
    total += len;
    const steps = b.flow.filter(p => p[0] === 'step');
    const sum = steps.reduce((s, p) => s + p[2], 0);
    if (steps.some(p => !Number.isInteger(p[2]) || p[2] <= 0)) errors.push(`${b.start} ${b.theme}: a step without minutes`);
    if (sum !== len) errors.push(`${b.start} ${b.theme}: the steps take ${sum} minutes, the block ${len}`);
    for (const k of ['theme', 'result', 'prep', 'conclusion', 'link']) if (!b[k] || !String(b[k]).length) errors.push(`${b.start}: no «${k}»`);
  });
  return { errors, total };
}

// ---------- appendices: headings, paragraphs, bullets, tables ----------
// A cell is a string or an array of lines. A line may start with:
//   «О: » the words of the operator (italic), «К: » the words of the client, «! » a remark in bold, «• » a bullet.
const W_PAGE = W_LABEL + W_BODY;
function cellLines(lines, o = {}) {
  return (Array.isArray(lines) ? lines : [lines]).map(line => {
    const sp = { before: 30, after: 30 };
    if (line.startsWith('О: ')) return para([new D.TextRun({ text: 'Оператор: ', font: FONT, size: SZ, bold: true }), ...runs(line.slice(3), { italics: true })], { spacing: sp });
    if (line.startsWith('К: ')) return para([new D.TextRun({ text: 'Клиент: ', font: FONT, size: SZ, bold: true }), ...runs(line.slice(3))], { spacing: sp });
    if (line.startsWith('! ')) return para(runs(line.slice(2), { bold: true }), { spacing: sp });
    if (line.startsWith('• ')) return para(runs(line.slice(2), { bold: !!o.bold, color: o.color }), { numbering: { reference: 'dots', level: 0 }, spacing: { before: 10, after: 10 } });
    return para(runs(line, { bold: !!o.bold, color: o.color }), { spacing: sp, keepNext: !!o.keepNext, alignment: o.center ? D.AlignmentType.CENTER : D.AlignmentType.LEFT });
  });
}

// { w: [..] widths in DXA (sum = W_PAGE), head: [..] or null, rows: [[cell, ..]], label: true – the first column is a blue label }
function gridTable(t) {
  const W = t.w;
  const cell = (c, i, o = {}) => new D.TableCell({
    width: { size: W[i], type: D.WidthType.DXA }, borders, margins,
    shading: o.fill ? { type: D.ShadingType.CLEAR, fill: o.fill, color: 'auto' } : undefined,
    verticalAlign: o.middle ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP,
    children: cellLines(c, o),
  });
  const rows = [];
  if (t.head) rows.push(row(t.head.map((h, i) => cell(h, i, { fill: C.head, bold: true, color: C.white, center: true, middle: true })), { tableHeader: true, cantSplit: true }));
  for (const r of t.rows) {
    if (r.length === 1) {                                   // a band across the table
      rows.push(row([new D.TableCell({ columnSpan: W.length, width: { size: W.reduce((a, b) => a + b, 0), type: D.WidthType.DXA }, borders, margins,
        shading: { type: D.ShadingType.CLEAR, fill: C.mid, color: 'auto' }, children: cellLines(r[0], { bold: true, color: C.white, center: true, keepNext: true }) })], { cantSplit: true }));
      continue;
    }
    rows.push(row(r.map((c, i) => cell(c, i, i === 0 && t.label !== false ? { fill: C.light, bold: true, center: true } : {})), { cantSplit: t.split !== 'long' }));   // a row stays on one page; split: 'long' – for a row longer than a page
  }
  return new D.Table({ width: { size: W.reduce((a, b) => a + b, 0), type: D.WidthType.DXA }, columnWidths: W, layout: D.TableLayoutType.FIXED, rows });
}

// pieces: ['h', text]  ['p', text]  ['plain', [..]]  ['table', {...}]  ['gap']  ['break']
function appendixPieces(pieces) {
  const out = [];
  for (const [kind, body] of pieces) {
    if (kind === 'h') out.push(para([new D.TextRun({ text: body, font: FONT, size: SZ, bold: true })], { spacing: { before: 240, after: 100 }, keepNext: true }));
    else if (kind === 'p') out.push(para(runs(body), { alignment: J, spacing: { before: 60, after: 60 } }));
    else if (kind === 'plain') out.push(...body.map(q => para(runs(q), { numbering: { reference: 'dots', level: 0 }, spacing: { before: 20, after: 20 }, alignment: J })));
    else if (kind === 'table') { out.push(gridTable(body)); out.push(para([], { spacing: { before: 0, after: 60 } })); }
    else if (kind === 'gap') out.push(para([], { spacing: { before: 0, after: 100 } }));
    else if (kind === 'break') out.push(new D.Paragraph({ children: [new D.PageBreak()] }));
    else throw new Error('unknown appendix piece: ' + kind);
  }
  return out;
}

function appendix(a, no) {
  return [
    new D.Paragraph({ children: [new D.PageBreak()] }),
    gridTable({ w: [W_LABEL, W_BODY], head: [`Приложение ${no}`, a.title], rows: [], label: false }),
    ...(a.forWhom ? [para(runs(a.forWhom), { alignment: J, spacing: { before: 120, after: 60 } })] : []),
    ...appendixPieces(a.pieces),
  ];
}

// ---------- the document ----------
function manual({ title, lead, blocks, footer, withProgramme, passport, legends, appendices }) {
  const children = [
    para([new D.TextRun({ text: title, font: FONT, size: 28, bold: true, italics: true })],
      { alignment: D.AlignmentType.CENTER, spacing: { before: 0, after: 200 } }),
  ];
  for (const s of (lead || [])) children.push(para(runs(s), { alignment: J, spacing: { before: 0, after: 100 } }));
  if (passport) {                                           // { title, rows: [[name, text]] }
    children.push(para([new D.TextRun({ text: passport.title, font: FONT, size: SZ, bold: true })], { spacing: { before: 120, after: 100 } }));
    children.push(legend(passport.rows));
  }
  if (withProgramme) {
    children.push(para([new D.TextRun({ text: 'Программа дня', font: FONT, size: SZ, bold: true })], { spacing: { before: 240, after: 100 }, keepNext: true }));
    children.push(programme(blocks));
    for (const l of (legends || [])) {                      // { title, rows: [[name, text]], after: [text] }
      children.push(para([new D.TextRun({ text: l.title, font: FONT, size: SZ, bold: true })], { spacing: { before: 240, after: 100 }, keepNext: true }));
      if (l.rows) children.push(legend(l.rows));
      for (const s of (l.after || [])) children.push(para(runs(s), { alignment: J, spacing: { before: 100, after: 0 } }));
    }
    children.push(new D.Paragraph({ children: [new D.PageBreak()] }));
  }
  let no = 0;
  blocks.forEach((b, i) => {
    children.push(b.pause ? pauseTable(b) : block(b, ++no));
    if (i < blocks.length - 1) children.push(para([], { spacing: { before: 0, after: 160 } }));
  });
  (appendices || []).forEach((a, i) => children.push(...appendix(a, i + 1)));

  return new D.Document({
    styles: { default: { document: { run: { font: FONT, size: SZ }, paragraph: { spacing: { line: 264 } } } } },
    numbering: { config: [{ reference: 'dots', levels: [{ level: 0, format: D.LevelFormat.BULLET, text: '\u2022', alignment: D.AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 440, hanging: 260 } }, run: { font: 'Symbol' } } }] }] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 851, bottom: 1134, left: 1000, right: 794 } } },
      footers: { default: new D.Footer({ children: [new D.Paragraph({ alignment: D.AlignmentType.CENTER, children: [
        ...(footer ? [new D.TextRun({ text: footer + '   ', font: FONT, size: 18, color: '666666' })] : []),
        new D.TextRun({ children: [D.PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
      children,
    }],
  });
}

module.exports = { manual, check, D, W_PAGE, W_LABEL, W_BODY };
