// Макеты карточек и листов в Figma: тот же вид, что в PDF (cards.py), но из автолейаутов и живого текста.
// Код исполняется в файле Figma (инструмент use_figma, Plugin API). Перед ним вызывающий объявляет одно из двух:
//   const SETUP = ['имя страницы', ...];                 // первый вызов: палитра переменными и страницы файла
//   const PAGE = 'имя страницы'; const ROW = 0;          // остальные вызовы: с какого ряда на странице ставить файлы
//   const FILES = [ ...данные из cards_figma.py, по одному объекту на файл для печати... ];
//   const CLEAR = true;                                 // по желанию: перед сборкой убрать со страницы всё, что на ней было
// Готовые вызовы собирает cards_figma_pack.js. На каждый файл — ряд: подпись и листы А4 слева направо.
// Лист тиража: первая карточка — компонент, остальные — его копии.
// В данных вызова неразрывный пробел записан знаком ~ (в текстах карточек этого знака нет): так он не теряется при передаче.
// Ответ вызова — отчёт по файлам: что не влезло, где изменён масштаб, контрольные суммы текста каждой карточки, чужие шрифты.
// Размеры в пунктах (1 мм = 72/25.4): лист 595,28 × 841,89 — кадр листа экспортируется в PDF один к одному.
const MM = 72 / 25.4;
const PAL = { dark: '0B3C49', main: '0F7F8C', light: 'E6F0F2', soft: 'C9E1E5', muted: '4C6770', text: '1D2B30', rule: '9FB6BC',
  red: 'F0323C', redTint: 'FDE8E9', yellowTint: 'FFF6D9', yellow: 'E0A800', greenTint: 'E3F6EA', green: '2AA35C',
  white: 'FFFFFF', black: '000000', field: '8A5A00' };
// раскладки листа: ячейка w × h мм, поля ячейки pv/ph, кегль текста base, поля содержания bt/bh/bb, подпись fh/fb, заголовок h1, крупная фраза big
const LAY = {
  a6: { cols: 2, rows: 2, w: 105, h: 148.5, pv: 6, ph: 6, base: 9.6, bt: 4, bh: 5, bb: 1.5, fh: 5, fb: 2.2, h1: 1.75, big: 1.6 },
  a7: { cols: 2, rows: 4, w: 105, h: 74.25, pv: 5, ph: 5, base: 9.6, bt: 3, bh: 4.5, bb: 1, fh: 4.5, fb: 1.8, h1: 1.25, big: 2.05 },
  a5: { cols: 1, rows: 2, w: 210, h: 148.5, pv: 8, ph: 10, base: 10, bt: 5, bh: 7, bb: 2, fh: 5, fb: 2.2, h1: 1.75, big: 2.05 },
  a4: { cols: 1, rows: 1, w: 210, h: 297, pv: 12, ph: 14, base: 10.5, bt: 7, bh: 9, bb: 3, fh: 5, fb: 2.2, h1: 1.75, big: 2.05 },
};
const TONE = { dark: 'dark', main: 'main', urgent: 'red', warn: 'yellow', ok: 'green' };
const BOX = { info: ['light', 'main'], warn: ['yellowTint', 'yellow'], urgent: ['redTint', 'red'], ok: ['greenTint', 'green'], plain: [null, 'main'] };
const REG = { family: 'Inter', style: 'Regular' }, BOLD = { family: 'Inter', style: 'Bold' };
await figma.loadFontAsync(REG);
await figma.loadFontAsync(BOLD);

const rgb = (h) => ({ r: parseInt(h.slice(0, 2), 16) / 255, g: parseInt(h.slice(2, 4), 16) / 255, b: parseInt(h.slice(4, 6), 16) / 255 });
// Палитра — переменными файла: цвет меняется в одном месте, перекрашиваются все карточки.
const COLLECTION = 'Палитра карточек';
const VNAME = { dark: 'Основные/Тёмный', main: 'Основные/Главный', light: 'Основные/Светлый фон', soft: 'Основные/Мягкий', text: 'Текст/Основной',
  muted: 'Текст/Приглушённый', field: 'Текст/Поле банка', rule: 'Линии/Линейка и рез', red: 'Сигнал/Красный', redTint: 'Сигнал/Красный фон',
  yellow: 'Сигнал/Жёлтый', yellowTint: 'Сигнал/Жёлтый фон', green: 'Сигнал/Зелёный', greenTint: 'Сигнал/Зелёный фон', white: 'Базовые/Белый', black: 'Базовые/Чёрный' };
const VARS = {};
const palette = (await figma.variables.getLocalVariableCollectionsAsync()).find((c) => c.name === COLLECTION);
if (palette) for (const v of await figma.variables.getLocalVariablesAsync('COLOR')) if (v.variableCollectionId === palette.id) VARS[v.name] = v;
const paint = (c, o) => {
  if (!c) return [];
  const p = { type: 'SOLID', color: rgb(PAL[c]) };
  // Полупрозрачную заливку к переменной не привязываю: у заливки с привязанным цветом Figma сбрасывает прозрачность в 100 %.
  if (o != null) return [Object.assign(p, { opacity: o })];
  const v = VARS[VNAME[c]];
  return [v ? figma.variables.setBoundVariableForPaint(p, 'color', v) : p];
};

if (typeof SETUP !== 'undefined') {
  const coll = palette || figma.variables.createVariableCollection(COLLECTION);
  if (!palette) coll.renameMode(coll.modes[0].modeId, 'Бирюзовая');
  const created = [];
  for (const k of Object.keys(PAL)) {
    if (VARS[VNAME[k]]) continue;
    const v = figma.variables.createVariable(VNAME[k], coll, 'COLOR');
    v.setValueForMode(coll.modes[0].modeId, Object.assign(rgb(PAL[k]), { a: 1 }));
    v.scopes = ['ALL_FILLS', 'STROKE_COLOR'];
    created.push(v.id);
  }
  const pages = SETUP.map((name, i) => {
    let pg = figma.root.children.find((p) => p.name === name);
    if (!pg && i === 0 && figma.root.children.length === 1 && figma.root.children[0].children.length === 0) pg = figma.root.children[0];      // пустая первая страница нового файла
    if (!pg) pg = figma.createPage();
    pg.name = name;
    return { id: pg.id, name: pg.name };
  });
  return { collectionId: coll.id, variablesCreated: created.length, variablesTotal: coll.variableIds.length, pages };
}

// Автолейаут, сразу вложенный в родителя. o: fill, op, gap, p [верх, право, низ, лево], r, ca, pa, clip,
// w и h: 'fill' — растянуть, число — задать, иначе — по содержимому.
function al(parent, dir, name, o = {}) {
  const f = figma.createAutoLayout(dir === 'H' ? 'HORIZONTAL' : 'VERTICAL');
  f.name = name;
  f.fills = paint(o.fill, o.op);
  f.itemSpacing = o.gap || 0;
  const p = o.p || [0, 0, 0, 0];
  f.paddingTop = p[0]; f.paddingRight = p[1]; f.paddingBottom = p[2]; f.paddingLeft = p[3];
  // Пустой автолейаут «по содержимому» в Figma не сжимается — остаётся того размера, с каким создан (100 × 100).
  // Поэтому сразу делаю его размером с собственные поля: пустой блок займёт столько же, сколько в PDF.
  f.resize(Math.max(p[1] + p[3], 0.01), Math.max(p[0] + p[2], 0.01));
  if (o.r) f.cornerRadius = o.r;
  if (o.ca) f.counterAxisAlignItems = o.ca;
  if (o.pa) f.primaryAxisAlignItems = o.pa;
  f.clipsContent = !!o.clip;
  parent.appendChild(f);
  const nw = typeof o.w === 'number', nh = typeof o.h === 'number';
  if (nw || nh) f.resize(nw ? o.w : Math.max(f.width, 1), nh ? o.h : Math.max(f.height, 1));
  f.layoutSizingHorizontal = o.w === 'fill' ? 'FILL' : nw ? 'FIXED' : 'HUG';
  f.layoutSizingVertical = o.h === 'fill' ? 'FILL' : nh ? 'FIXED' : 'HUG';
  return f;
}

// Текст. **полужирный**, [поле банка] — цветом. o: fs, b, c, lh, ls, al, hug (не переносить), fc (цвет поля).
function tx(parent, s, o) {
  const t = figma.createText();
  t.fontName = o.b ? BOLD : REG;
  t.fontSize = Math.round(o.fs * 100) / 100;
  t.lineHeight = { unit: 'PERCENT', value: o.lh || 130 };
  if (o.ls) t.letterSpacing = { unit: 'PERCENT', value: o.ls };
  t.fills = paint(o.c || 'text');
  if (o.al) t.textAlignHorizontal = o.al;
  parent.appendChild(t);
  // Пустой текст в Figma — нулевой ширины, а текст нулевой ширины по FILL не растягивается: остаётся шириной 0 и переносится
  // по одной букве. Поэтому сначала даю ему ненулевую ширину, потом — высоту по содержанию и ширину по родителю.
  if (!o.hug) { t.resize(50, t.height); t.textAutoResize = 'HEIGHT'; t.layoutSizingHorizontal = 'FILL'; }
  let out = '';
  const marks = [];
  String(s).split('**').forEach((part, i) => {
    if (i % 2 && !o.b) marks.push([out.length, out.length + part.length, 'b']);
    const re = /\[[^\[\]]+\]/g;
    let m;
    while ((m = re.exec(part))) marks.push([out.length + m.index, out.length + m.index + m[0].length, 'f']);
    out += part;
  });
  t.characters = out;
  for (const [a, b, k] of marks) {
    if (b <= a) continue;
    if (k === 'b') t.setRangeFontName(a, b, BOLD); else t.setRangeFills(a, b, paint(o.fc || 'field'));
  }
  return t;
}

// Обводка с одной стороны: 'T' | 'B'
function edge(f, color, w, side) {
  f.strokes = paint(color);
  f.strokeAlign = 'INSIDE';
  f.strokeTopWeight = side === 'T' ? w : 0;
  f.strokeBottomWeight = side === 'B' ? w : 0;
  f.strokeLeftWeight = 0;
  f.strokeRightWeight = 0;
}

function ring(node, color, w) { node.strokes = paint(color); node.strokeWeight = w; node.strokeAlign = 'INSIDE'; }

function dot(parent, d, fill, stroke) {
  const e = figma.createEllipse();
  e.name = 'Точка';
  e.resize(d, d);
  e.fills = paint(fill);
  if (stroke) ring(e, stroke, 0.3 * MM);
  parent.appendChild(e);
  return e;
}

function square(parent, d) {
  const q = figma.createRectangle();
  q.name = 'Квадрат для отметки';
  q.resize(d, d);
  q.cornerRadius = 0.6 * MM;
  q.fills = paint('white');
  ring(q, 'main', 0.3 * MM);
  parent.appendChild(q);
  return q;
}

// Блоки содержания. flow: 'flex' — тело карточки (отступы соседей складываются), 'block' — колонка (отступы схлопываются).
function blocks(parent, list, C, flow) {
  const made = list.map((b) => block(parent, b, C, flow));
  made.forEach(([w, mt, mb], i) => {
    if (flow === 'flex') { w.paddingTop = mt; w.paddingBottom = mb; return; }
    w.paddingTop = i ? 0 : mt;
    w.paddingBottom = i < made.length - 1 ? Math.max(mb, made[i + 1][1]) : mb;
  });
}

const NAMES = { p: 'Абзац', h: 'Подзаголовок', list: 'Список', steps: 'Шаги', say: 'Фразы', box: 'Рамка', quote: 'Фраза', big: 'Крупная фраза',
  kv: 'Таблица', checks: 'Отметки', lines: 'Строки для записи', fields: 'Поля', scale: 'Шкала', cols: 'Колонки', spacer: 'Пружина',
  level: 'Уровень', h1: 'Заголовок', lead: 'Вводка' };

// Один блок: обёртка на всю ширину; возвращает [обёртка, отступ сверху, отступ снизу].
function block(parent, b, C, flow) {
  const em = C.em, L = C.L;
  const w = al(parent, 'V', NAMES[b.t] || b.t, { w: 'fill' });
  const tail = (inner, outer) => (flow === 'flex' ? inner + outer : Math.max(inner, outer)) * em;      // отступ последнего пункта и самого списка
  switch (b.t) {
    case 'level': {
      const r = al(w, 'H', 'Точки уровня', { gap: 0.473 * em, ca: 'CENTER' });
      for (let i = 0; i < 3; i++) dot(r, 0.705 * em, i < b.n ? 'main' : null, 'main');
      tx(r, 'Уровень ' + b.n + ' из 3', { fs: 0.86 * em, b: 1, c: 'main', hug: 1 });
      return [w, 0, 0.473 * em];
    }
    case 'h1':
      tx(w, b.text, { fs: L.h1 * em, b: 1, c: 'dark', lh: 112 });
      return [w, 0, 0.17 * L.h1 * em];
    case 'lead':
      tx(w, b.text, { fs: 0.98 * em, c: 'muted' });
      return [w, 0, 0.637 * em];
    case 'p':
      tx(w, b.text, b.small ? { fs: 0.86 * em, c: 'muted' } : { fs: em });
      return [w, 0, (b.small ? 0.456 : 0.53) * em];
    case 'h':
      tx(w, b.text, { fs: 0.82 * em, b: 1, c: 'main', ls: 4 });
      return [w, 0.3526 * em, 0.3526 * em];
    case 'list':
      w.itemSpacing = 0.27 * em;
      for (const it of b.items) {
        const li = al(w, 'H', 'Пункт', { w: 'fill' });
        dot(al(li, 'V', 'Маркер', { w: 1.06 * em, p: [0.5 * em, 0, 0, 0.18 * em] }), 0.38 * em, 'main');
        tx(li, it, { fs: em });
      }
      return [w, 0, tail(0.27, 0.53)];
    case 'checks':
      w.itemSpacing = 0.41 * em;
      for (const it of b.items) {
        const li = al(w, 'H', 'Пункт', { w: 'fill' });
        square(al(li, 'V', 'Место для отметки', { w: 1.77 * em, p: [0.12 * em, 0, 0, 0] }), em);
        tx(li, it, { fs: em });
      }
      return [w, 0, tail(0.41, 0.53)];
    case 'steps':
      w.itemSpacing = 0.44 * em;
      b.items.forEach(([h, d], i) => {
        const li = al(w, 'H', 'Шаг ' + (i + 1), { w: 'fill' });
        li.minHeight = 1.6 * em;
        const c = al(al(li, 'V', 'Номер', { w: 2.2 * em }), 'H', 'Круг', { fill: 'main', r: em, w: 1.548 * em, h: 1.548 * em, pa: 'CENTER', ca: 'CENTER' });
        tx(c, String(i + 1), { fs: 0.86 * em, b: 1, c: 'white', hug: 1 });
        const col = al(li, 'V', 'Текст шага', { w: 'fill' });
        tx(col, h, { fs: em, b: 1, c: 'dark' });
        if (d) tx(col, d, { fs: 0.93 * em });
      });
      return [w, 0, tail(0.44, 0.53)];
    case 'say': {
      if (b.label) tx(w, b.label, { fs: 0.82 * em, b: 1, c: 'main', ls: 4 });
      const ol = al(w, 'V', 'Реплики', { w: 'fill', gap: 0.38 * em, p: [b.label ? 0.3526 * em : 0, 0, 0, 0] });
      b.items.forEach((it, i) => {
        const li = al(ol, 'H', 'Реплика ' + (i + 1), { w: 'fill', fill: 'light', r: 1.6 * MM, p: [0.32 * em, 0.65 * em, 0.32 * em, 0.65 * em] });
        tx(al(li, 'V', 'Номер', { w: 1.4 * em }), String(i + 1), { fs: em, b: 1, c: 'main', hug: 1 });
        tx(li, it, { fs: em });
      });
      return [w, b.label ? 0.3526 * em : 0, tail(0.38, 0.53)];
    }
    case 'box': {
      const [bg, bar] = BOX[b.tone] || BOX.info;
      const bx = al(w, 'H', 'Плашка', { w: 'fill', fill: bg, r: 1.6 * MM, clip: 1 });
      if (b.tone === 'plain') ring(bx, 'soft', 0.3 * MM);
      const br = figma.createRectangle();
      br.name = 'Цветной край';
      br.resize(0.9 * MM, 10);
      br.fills = paint(bar);
      bx.appendChild(br);
      br.layoutSizingVertical = 'FILL';
      const col = al(bx, 'V', 'Текст рамки', { w: 'fill', p: [0.47 * em, 0.77 * em, 0.47 * em, 0.77 * em] });
      if (b.title) tx(al(col, 'V', 'Заголовок рамки', { w: 'fill', p: [0, 0, 0.18 * em, 0] }), b.title, { fs: em, b: 1, c: 'dark' });
      const ps = al(col, 'V', 'Строки рамки', { w: 'fill', gap: 0.24 * em });
      for (const x of b.lines) tx(ps, x, { fs: em });
      return [w, 0, 0.53 * em];
    }
    case 'quote':
      tx(al(w, 'V', 'Плашка', { w: 'fill', fill: 'dark', r: 1.6 * MM, p: [0.53 * em, 0.88 * em, 0.53 * em, 0.88 * em] }), b.text,
        { fs: 1.06 * em, b: 1, c: 'white', lh: 125, fc: 'yellow' });
      return [w, 0.18 * em, 0.583 * em];
    case 'big':
      tx(w, b.text, { fs: L.big * em, b: 1, c: 'dark', lh: 116, al: 'CENTER' });
      return [w, 0, 0];
    case 'kv': {
      const fr = (C.tables && C.tables[C.ti]) || null;
      C.ti += 1;
      const tb = al(w, 'V', 'Строки таблицы', { w: 'fill' });
      const tw = tb.width;
      b.rows.forEach((row, ri) => {
        const head = !!b.head && ri === 0, fs = head ? 0.82 * em : em;
        const r = al(tb, 'H', head ? 'Шапка' : 'Строка ' + (b.head ? ri : ri + 1), { w: 'fill' });
        const cells = row.map((cell, ci) => {
          const first = ci === 0, last = ci === row.length - 1;
          const cw = last ? 'fill' : fr ? fr[ci] * tw : first ? ((b.kw || (b.wide ? 50 : 34)) / 100) * tw : 'fill';
          const c = al(r, 'H', 'Ячейка ' + (ci + 1), { w: cw, gap: 0.47 * em, p: [0.3 * fs, 0.41 * fs, 0.3 * fs, 0.41 * fs] });
          if (b.grid) { c.strokes = paint('rule'); c.strokeWeight = 0.25 * MM; c.strokeAlign = 'CENTER'; }
          if (b.rowh && !head) c.minHeight = b.rowh * MM;
          if (b.check && !head && first) square(al(c, 'V', 'Место для отметки', { p: [0.15 * em, 0, 0, 0] }), 0.95 * em);
          if (cell !== '') tx(c, cell, head ? { fs, b: 1, c: 'main', ls: 3 } : first ? { fs, b: 1, c: 'dark' } : { fs });
          return c;
        });
        // Ячейки ряда с сеткой — одной высоты: самая высокая из непустых задаёт, остальные тянутся. Пустая ячейка тянется
        // в любой таблице: высоту ряда она задавать не должна (пустой автолейаут в Figma не сжимается по содержимому).
        const hs = cells.map((c) => (c.children.length ? c.height : -1)), top = hs.indexOf(Math.max(...hs));
        cells.forEach((c, i) => { if (i !== top && (b.grid || !c.children.length)) c.layoutSizingVertical = 'FILL'; });
        if (head) edge(r, 'main', 0.3 * MM, 'B');
        else if (!b.grid && ri > (b.head ? 1 : 0)) edge(r, 'soft', 0.2 * MM, 'T');
      });
      return [w, 0, 0.53 * em];
    }
    case 'lines':
      if (b.label) tx(al(w, 'V', 'Подпись строк', { w: 'fill', p: [0, 0, 0.086 * em, 0] }), b.label, { fs: 0.86 * em, c: 'muted' });
      for (let i = 0; i < b.n; i++) edge(al(w, 'H', 'Строка ' + (i + 1), { w: 'fill', h: (b.h || 6.6) * MM }), 'rule', 0.25 * MM, 'B');
      return [w, 0, 0.53 * em];
    case 'fields':
      w.itemSpacing = 0.8 * MM;
      for (const x of b.rows) {
        const r = al(w, 'H', 'Поле', { w: 'fill', gap: 2 * MM, ca: 'MAX' });
        r.minHeight = 7.4 * MM;
        tx(r, x, { fs: em, b: 1, c: 'dark', hug: 1 });
        edge(al(r, 'H', 'Линия', { w: 'fill', h: 5.6 * MM }), 'rule', 0.25 * MM, 'B');
      }
      return [w, 0, tail((0.8 * MM) / em, 0.53)];
    case 'scale': {
      const r = al(w, 'H', 'Деления', { w: 'fill', gap: MM });
      for (const x of b.items) {
        const c = al(r, 'V', 'Деление ' + x, { w: 'fill', r: 1.2 * MM, ca: 'CENTER', p: [0.2944 * em, 0, 0.2944 * em, 0] });
        ring(c, 'rule', 0.3 * MM);
        tx(c, x, { fs: 0.92 * em, b: 1, c: 'dark', hug: 1 });
      }
      return [w, 0.17 * em, 0.6 * em];
    }
    case 'cols': {
      const r = al(w, 'H', 'Ряд колонок', { w: 'fill', gap: 0.9 * em });
      for (const col of b.cols) blocks(al(r, 'V', 'Колонка', { w: 'fill' }), col, C, 'block');
      return [w, 0, 0.53 * em];
    }
    case 'spacer':
      w.layoutSizingVertical = 'FILL';
      return [w, 0, 0];
    default:
      throw new Error('неизвестный блок: ' + b.t);
  }
}

// Содержание карточки при масштабе k; возвращает, на сколько пунктов текст выходит за низ (≤ 0 — помещается).
function fill(body, c, L, k) {
  for (const ch of [...body.children]) ch.remove();
  const list = [];
  if (c.level) list.push({ t: 'level', n: c.level });
  if (c.title) list.push({ t: 'h1', text: c.title });
  if (c.lead) list.push({ t: 'lead', text: c.lead });
  blocks(body, list.concat(c.blocks), { em: L.base * k, L, tables: c.tables, ti: 0 }, 'flex');
  let h = body.paddingTop + body.paddingBottom;
  for (const ch of body.children) if (ch.layoutSizingVertical !== 'FILL') h += ch.height;
  return h - body.height;
}

function card(parent, c, L, name, asComponent) {
  const f = asComponent ? figma.createComponent() : figma.createFrame();
  f.name = name;
  f.layoutMode = 'VERTICAL';
  f.itemSpacing = 0;
  f.resize((L.w - 2 * L.ph) * MM, (L.h - 2 * L.pv) * MM);
  f.fills = paint('white');
  ring(f, 'rule', 0.3 * MM);
  f.strokesIncludedInLayout = true;
  f.cornerRadius = 3 * MM;
  f.clipsContent = true;
  parent.appendChild(f);
  const warn = c.tone === 'warn', ink = warn ? 'text' : 'white';
  const band = al(f, 'H', 'Полоса с видом карточки', { w: 'fill', fill: TONE[c.tone] || 'dark', gap: 3 * MM, ca: 'CENTER', p: [2 * MM, 4.5 * MM, 2 * MM, 4.5 * MM] });
  tx(band, c.band, { fs: 7, b: 1, c: ink, ls: 5 });
  tx(al(band, 'H', 'Код карточки', { fill: warn ? 'black' : 'white', op: warn ? 0.1 : 0.18, r: 1.2 * MM, p: [0.3 * MM, 1.6 * MM, 0.3 * MM, 1.6 * MM] }), c.code, { fs: 7, b: 1, c: ink, hug: 1 });
  const body = al(f, 'V', 'Содержание', { w: 'fill', h: 'fill', clip: 1, pa: c.center ? 'CENTER' : 'MIN', p: [L.bt * MM, L.bh * MM, L.bb * MM, L.bh * MM] });
  if (c.gate) {
    const g = al(al(f, 'V', 'Черновик — убрать после согласования', { w: 'fill', p: [0, 5 * MM, 1.5 * MM, 5 * MM] }), 'V', 'Красная строка',
      { w: 'fill', fill: 'redTint', r: 1.2 * MM, p: [0.8 * MM, 2 * MM, 0.8 * MM, 2 * MM] });
    tx(g, c.gate, { fs: 6.4, b: 1, c: 'red' });
  }
  const foot = al(f, 'H', 'Подпись внизу', { w: 'fill', gap: 3 * MM, ca: 'MAX', p: [0, L.fh * MM, L.fb * MM, L.fh * MM] });
  tx(foot, c.foot, { fs: 6.2, c: 'muted' });
  if (c.example) {
    const ex = al(foot, 'H', 'Плашка «пример»', { fill: 'yellowTint', r: 1.2 * MM, p: [0.3 * MM, 1.6 * MM, 0.3 * MM, 1.6 * MM] });
    ring(ex, 'yellow', 0.2 * MM);
    tx(ex, c.example, { fs: 6.2, hug: 1 });
  }
  let k = c.k, over = fill(body, c, L, k);
  const used = Math.round((over + body.height) * 10) / 10, room = Math.round(body.height * 10) / 10;      // для сверки с замером при сборке PDF
  while (over > 0.5 && k - 0.02 >= 0.8 - 1e-9) { k = Math.round((k - 0.02) * 100) / 100; over = fill(body, c, L, k); }      // в Figma строки легли иначе — уменьшаем, как при сборке PDF
  return { node: f, body, c, k, over, used, room };
}

function sheet(page, F, pg, n, x, y, built) {
  const L = LAY[F.layout], W = 210 * MM, H = 297 * MM;
  const s = figma.createFrame();
  s.name = F.file + ' · лист ' + n + (pg.side === 'оборот' ? ' · оборот' : '');
  s.resize(W, H);
  s.fills = paint('white');
  s.clipsContent = true;
  page.appendChild(s);
  s.x = x; s.y = y;
  const count = {}, main = {};
  pg.slots.forEach((key) => { if (key) count[key] = (count[key] || 0) + 1; });
  pg.slots.forEach((key, i) => {
    if (!key) return;
    let node;
    if (main[key]) { node = main[key].createInstance(); s.appendChild(node); } else {
      const c = F.cards[key];
      const r = card(s, c, L, c.code + (pg.side === 'оборот' ? ' · оборот' : ''), count[key] > 1);
      node = r.node;
      built.push(r);
      if (count[key] > 1) { main[key] = node; node.description = 'Карточка тиража: правьте этот компонент — остальные карточки листа обновятся сами.'; }
    }
    node.x = (i % L.cols) * L.w * MM + L.ph * MM;
    node.y = Math.floor(i / L.cols) * L.h * MM + L.pv * MM;
  });
  let d = '';
  for (let c = 1; c < L.cols; c++) d += 'M' + c * L.w * MM + ' 0V' + H;
  for (let r = 1; r < L.rows; r++) d += 'M0 ' + r * L.h * MM + 'H' + W;
  if (d) {
    const cut = figma.createNodeFromSvg('<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="' + d
      + '" stroke="#9FB6BC" stroke-width="0.57" stroke-dasharray="2 2"/></svg>');
    cut.name = 'Линии реза';
    for (const v of cut.findAll((n) => n.type === 'VECTOR')) v.strokes = paint('rule');
    s.appendChild(cut);
    cut.x = 0; cut.y = 0;
    cut.locked = true;
  }
  s.exportSettings = [{ format: 'PDF' }];
  return s;
}

const page = figma.root.children.find((p) => p.name === PAGE);
if (!page) return { pageNotFound: PAGE };
await figma.setCurrentPageAsync(page);
if (typeof CLEAR !== 'undefined' && CLEAR) for (const n of [...page.children]) n.remove();
const DATA = JSON.parse(JSON.stringify(FILES).split('~').join('\u00a0'));
// Контрольная сумма текста: та же функция считает её при пробной сборке вне Figma — так сверяется каждая карточка.
const sum = (s) => {
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) { const ch = s.charCodeAt(i); a = Math.imul(a ^ ch, 2654435761); b = Math.imul(b ^ ch, 1597334677); }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
};
const texts = (n, out) => { if (n.type === 'TEXT') out.push(n); else if ('children' in n) for (const c of n.children) texts(c, out); return out; };
const SIZE = { a6: 'А6, 4 на листе', a7: 'А7, 8 на листе', a5: 'А5, 2 на листе', a4: 'А4' };
const report = [];
DATA.forEach((F, fi) => {
  const y = (ROW + fi) * 1100, built = [];
  const cap = figma.createText();
  cap.fontName = BOLD;
  cap.fontSize = 28;
  cap.fills = paint('dark');
  cap.characters = F.file + ' · ' + F.title;
  page.appendChild(cap);
  cap.x = 0; cap.y = y - 96;
  const sub = figma.createText();
  sub.fontName = REG;
  sub.fontSize = 18;
  sub.fills = paint('muted');
  sub.characters = SIZE[F.layout] + ' · ' + F.print + ' · листов: ' + F.pages.length;
  page.appendChild(sub);
  sub.x = 0; sub.y = y - 52;
  const sheets = F.pages.map((pg, pi) => sheet(page, F, pg, pi + 1, pi * 680, y, built));
  // общий масштаб набора: наименьший из подобранных
  const groups = {};
  built.forEach((r) => { if (r.c.uni) (groups[r.c.uni] = groups[r.c.uni] || []).push(r); });
  Object.values(groups).forEach((g) => {
    const mn = Math.min(...g.map((r) => r.k));
    g.forEach((r) => { if (r.k > mn) { r.over = fill(r.body, r.c, LAY[F.layout], mn); r.k = mn; } });
  });
  const tn = built.map((r) => texts(r.node, []));
  report.push({
    file: F.file,
    captionIds: [cap.id, sub.id],
    sheetIds: sheets.map((s) => s.id),
    cards: built.length,
    scaled: built.filter((r) => r.k !== r.c.k).map((r) => r.c.code + ': ' + r.c.k + ' → ' + r.k),
    overflow: built.filter((r) => r.over > 0.5).map((r) => r.c.code + ': +' + Math.round(r.over * 10) / 10),
    heights: built.map((r) => [r.node.name, r.used, r.room]),      // высота текста при масштабе из PDF и высота места, пункты
    sums: [sum(cap.characters + '\n' + sub.characters)].concat(tn.map((l) => sum(l.map((t) => t.characters).join('\n')))),      // подпись ряда, затем каждая карточка
    texts: tn.reduce((a, l) => a + l.length, 0),
    collapsed: tn.reduce((a, l) => a + l.filter((t) => t.characters.length && t.width < 1).length, 0),      // тексты, схлопнувшиеся в нулевую ширину: должно быть 0
    chipOpacity: [...new Set(built.map((r) => { const f = r.node.findOne((n) => n.name === 'Код карточки'); return f && f.fills[0] ? Math.round(f.fills[0].opacity * 100) / 100 : null; }))],      // прозрачность плашки с кодом: 0.18, на жёлтой полосе — 0.1
    otherFonts: tn.reduce((a, l) => a + l.filter((t) => t.getStyledTextSegments(['fontName']).some((g) => g.fontName.family !== 'Inter')).length, 0),
  });
});
return { page: page.name, pageId: page.id, variablesBound: Object.keys(VARS).length, files: report };
