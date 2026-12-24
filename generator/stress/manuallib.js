// The trainer's manual in the layout of the old one: every block of the day is a table of two columns
// (Время, Тема, Результат, Подготовка и материалы, Ход работы, Вывод, Связка, Для тренера).
// Sizes, colours and the font are taken from the old manual of the training.
const D = require('docx');

const FONT = 'Times New Roman';
const SZ = 24;                                   // half-points: 12 pt
const W_LABEL = 2418, W_BODY = 7694;             // widths of the two columns, as in the old manual
const C = { light: 'DEEAF6', mid: '9CC2E5', head: '5B9BD5', white: 'FFFFFF', black: '000000', red: 'FF0000', grey: '333333' };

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

// ---------- the pieces of «Ход работы» ----------
// No «keep with next» inside a cell: Word reads it as «keep this row with the next one» and moves the whole row.
// step:    «1. Приветствие – 2 минуты.» bold and underlined
// say:     what the trainer says: italic, the first line is indented
// do:      what the trainer does: bold
// ask:     the questions of the trainer: «?» and the question in italic
// list:    bullets inside the speech: italic
// note:    a remark in plain type
function piece(p, stepNo) {
  const [kind, body] = p;
  switch (kind) {
    case 'step':
      return [para([new D.TextRun({ text: `${stepNo}.  `, font: FONT, size: SZ, bold: true }),
        new D.TextRun({ text: body, font: FONT, size: SZ, bold: true, underline: {} })],
      { spacing: { before: 160, after: 80 }, indent: { left: 360 } })];
    case 'say':
      return [para(runs(body, { italics: true }), { indent: { firstLine: 340 }, alignment: D.AlignmentType.JUSTIFIED })];
    case 'do':
      return [para(runs(body, { bold: true }), { alignment: D.AlignmentType.JUSTIFIED })];
    case 'note':
      return [para(runs(body), { alignment: D.AlignmentType.JUSTIFIED })];
    case 'ask':
      return body.map(q => para([new D.TextRun({ text: '?   ', font: FONT, size: SZ, color: C.grey }), ...runs(q, { italics: true })],
        { indent: { left: 560, hanging: 320 }, spacing: { before: 20, after: 20 } }));
    case 'list':
      return body.map(q => para(runs(q, { italics: true }),
        { numbering: { reference: 'dots', level: 0 }, spacing: { before: 20, after: 20 }, alignment: D.AlignmentType.JUSTIFIED }));
    case 'plain':
      return body.map(q => para(runs(q),
        { numbering: { reference: 'dots', level: 0 }, spacing: { before: 20, after: 20 }, alignment: D.AlignmentType.JUSTIFIED }));
    default:
      throw new Error('unknown piece: ' + kind);
  }
}

const border = { style: D.BorderStyle.SINGLE, size: 4, color: C.black };
const borders = { top: border, bottom: border, left: border, right: border };
const margins = { top: 40, bottom: 40, left: 108, right: 108 };

function labelCell(text, strong) {
  return new D.TableCell({
    width: { size: W_LABEL, type: D.WidthType.DXA }, borders, margins,
    shading: { type: D.ShadingType.CLEAR, fill: strong ? C.mid : C.light, color: 'auto' },
    verticalAlign: strong ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP,
    children: [para([new D.TextRun({ text, font: FONT, size: SZ, bold: true, color: strong ? C.white : C.black })],
      { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 60 } })],
  });
}

function bodyCell(children, fill) {
  return new D.TableCell({
    width: { size: W_BODY, type: D.WidthType.DXA }, borders, margins,
    shading: fill ? { type: D.ShadingType.CLEAR, fill, color: 'auto' } : undefined,
    verticalAlign: fill ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP,
    children,
  });
}

const row = (cells, opts = {}) => new D.TableRow({ children: cells, ...opts });

// ---------- one block of the day ----------
function block(b) {
  const head = (strongText, rest) => bodyCell([para([
    new D.TextRun({ text: strongText, font: FONT, size: SZ, bold: true, color: C.white }),
    ...(rest ? [new D.TextRun({ text: rest, font: FONT, size: SZ, color: C.white })] : []),
  ], { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 100 } })], C.head);

  const plain = t => (Array.isArray(t) ? t : [t]).map(s => para(runs(s), { alignment: D.AlignmentType.JUSTIFIED }));
  const speech = t => (Array.isArray(t) ? t : [t]).map(s => para(runs(s, { italics: true }), { alignment: D.AlignmentType.JUSTIFIED }));

  let n = 0;
  const flow = [];
  for (const p of b.flow) { if (p[0] === 'step') n += 1; flow.push(...piece(p, n)); }

  const forTrainer = b.forTrainer && b.forTrainer.length
    ? b.forTrainer.map(s => para(runs(s), { numbering: { reference: 'dots', level: 0 }, alignment: D.AlignmentType.JUSTIFIED }))
    : [para([])];

  return new D.Table({
    width: { size: W_LABEL + W_BODY, type: D.WidthType.DXA },
    columnWidths: [W_LABEL, W_BODY],
    layout: D.TableLayoutType.FIXED,
    rows: [
      row([labelCell('Время'), head(b.time + ' ', `(${b.minutes})`)], { cantSplit: true }),
      row([labelCell('Тема'), head(b.theme)], { cantSplit: true }),
      row([labelCell('Результат', true), bodyCell(plain(b.result))], { cantSplit: true }),
      row([labelCell('Подготовка и материалы', true), bodyCell(plain(b.prep))]),
      row([labelCell('Ход работы'), bodyCell(flow)]),
      row([labelCell('Вывод'), bodyCell(speech(b.conclusion))], { cantSplit: true }),
      row([labelCell('Связка'), bodyCell(speech(b.link))], { cantSplit: true }),
      row([labelCell('Для тренера', true), bodyCell(forTrainer)]),
    ],
  });
}

// ---------- the document ----------
function manual({ title, lead, blocks, footer }) {
  const children = [
    para([new D.TextRun({ text: title, font: FONT, size: 28, bold: true, italics: true })],
      { alignment: D.AlignmentType.CENTER, spacing: { before: 0, after: 200 } }),
  ];
  for (const s of (lead || [])) children.push(para(runs(s), { alignment: D.AlignmentType.JUSTIFIED, spacing: { before: 0, after: 100 } }));
  blocks.forEach((b, i) => {
    if (b.pause) {
      children.push(new D.Table({
        width: { size: W_LABEL + W_BODY, type: D.WidthType.DXA }, columnWidths: [W_LABEL + W_BODY], layout: D.TableLayoutType.FIXED,
        rows: [row([new D.TableCell({ width: { size: W_LABEL + W_BODY, type: D.WidthType.DXA }, borders, margins,
          shading: { type: D.ShadingType.CLEAR, fill: C.light, color: 'auto' },
          children: [para([new D.TextRun({ text: b.pause, font: FONT, size: SZ, bold: true })], { alignment: D.AlignmentType.CENTER, spacing: { before: 100, after: 100 } })] })])],
      }));
    } else {
      children.push(block(b));
    }
    if (i < blocks.length - 1) children.push(para([], { spacing: { before: 0, after: 160 } }));
  });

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

module.exports = { manual, D };
