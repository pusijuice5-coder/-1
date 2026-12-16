// Карточки и листы: готовые вызовы для Figma (инструмент use_figma).
//   node cards_figma_pack.js <data_dir> <out_dir> [--min | --stored [--ids ids.json] [--per N]] [--clear]
// <data_dir> — данные от cards_figma.py, по одному .json на файл для печати.
//
// Обычный режим: <out_dir>/00_setup.js (палитра и страницы) и по вызову на группу файлов — объявления PAGE, ROW, FILES
// и код cards_figma_plugin.js без комментариев. Каждый вызов — не длиннее 47 000 знаков и 90 КБ: так его принимает use_figma.
//   --min     сжать код пакетом terser (npm i terser): вызовы на четверть короче, работает код так же.
//
// Режим --stored — когда вызовы передаёт ИИ-агент и каждый знак приходится набирать заново. Код и данные уходят в файл
// по одному разу, на служебную страницу, и сверяются по контрольной сумме; сборка страниц — короткими вызовами:
//   00_setup.js      палитра и страницы — как в обычном режиме;
//   S0_renderer.js   код сборки — текстовым узлом «renderer» на служебной странице;
//   S1_data_N.js     данные файлов — текстовыми узлами «data:K01» …;
//   R_N.js           сборка страницы N из сохранённого: пишется, когда задан --ids с id узлов из ответов S-вызовов
//                    ({"renderer": "id", "K01": "id", …}); с --per N — не больше N файлов в вызове (R_N_M.js), если
//                    страница целиком не успевает собраться за один вызов;
//   Z_cleanup.js     убрать служебную страницу, когда всё собрано и сверено.
// В calls.json — ожидаемые длина и контрольная сумма каждого сохранённого текста: ответ S-вызова должен совпасть.
//
//   --clear   пересборка: первый вызов каждой страницы сначала убирает с неё всё, что на ней было.
//
// Неразрывный пробел в данных записан знаком ~: невидимый знак легко потерять при передаче, а код вызова возвращает его на место.
// Строки вызова — не длиннее 1500 знаков: длинную строку инструменты чтения обрезают.
const fs = require('fs');
const path = require('path');

// страницы файла Figma: имя и коды файлов для печати — те же группы, что в главе «Печать и реквизит» тетради тренера
const PAGES = [
  ['Как печатать', ['00']],
  ['Каждому участнику · K01–K06', ['K01', 'K02', 'K03', 'K04', 'K05', 'K06']],
  ['Наборы парам и тройкам · K07–K14', ['K07', 'K08', 'K09', 'K10', 'K11', 'K12', 'K13', 'K14']],
  ['Тренеру · K15–K18', ['K15', 'K16', 'K17', 'K18']],
  ['Листы · K19–K21, D05–D06', ['K19', 'K20', 'K21', 'D05', 'D06']],
];
const SERVICE = 'Служебное · данные сборки';
const MAX_CHARS = 47000, MAX_BYTES = 90000, MAX_LINE = 1500;

const args = process.argv.slice(2);
const MIN = args.includes('--min'), STORED = args.includes('--stored'), CLEAR = args.includes('--clear');
const idsAt = args.indexOf('--ids'), perAt = args.indexOf('--per');
const idsPath = idsAt >= 0 ? path.resolve(args[idsAt + 1]) : null;
const PER = perAt >= 0 ? parseInt(args[perAt + 1], 10) : 0;
if (perAt >= 0 && !(PER >= 1)) throw new Error('--per: нужно целое число файлов на вызов, от 1');
const valueAt = new Set([idsAt, perAt].filter((i) => i >= 0).map((i) => i + 1));      // значения ключей --ids и --per — не пути
const [dataDir, outDir] = args.filter((a, i) => !a.startsWith('--') && !valueAt.has(i)).map((p) => path.resolve(p));
if (!dataDir || !outDir) throw new Error('нужны <data_dir> и <out_dir>');
if (MIN && STORED) throw new Error('--min и --stored вместе не нужны: в режиме --stored код уходит один раз, и несжатый код проще править');
fs.mkdirSync(outDir, { recursive: true });
for (const f of fs.readdirSync(outDir)) if (/^(\d\d|S\d|R|Z)_.*\.js$/.test(f) || f === 'calls.json') fs.unlinkSync(path.join(outDir, f));      // вызовы прошлой сборки

// та же контрольная сумма, что в cards_figma_plugin.js
const sum = (s) => {
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) { const ch = s.charCodeAt(i); a = Math.imul(a ^ ch, 2654435761); b = Math.imul(b ^ ch, 1597334677); }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
};
const SUM_SRC = `const sum = (s) => {
let a = 0xdeadbeef, b = 0x41c6ce57;
for (let i = 0; i < s.length; i++) { const ch = s.charCodeAt(i); a = Math.imul(a ^ ch, 2654435761); b = Math.imul(b ^ ch, 1597334677); }
a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
};`;

let core = fs.readFileSync(path.join(__dirname, 'cards_figma_plugin.js'), 'utf8').split('\n')
  .filter((l) => !/^\s*\/\//.test(l)).map((l) => l.replace(/^\s+/, '').replace(/\s+\/\/ [^'"`]*$/, '')).filter(Boolean).join('\n');
if (MIN) {
  let terser;
  try { terser = require('terser'); } catch (e) { throw new Error('нет пакета terser: поставьте его (npm i terser) или соберите вызовы без --min'); }
  // код вызова — тело функции: в нём await и return верхнего уровня
  const out = terser.minify_sync('async function __main(){' + core + '\n}', { compress: { passes: 2 }, mangle: true, format: { comments: false, max_line_len: 160 } }).code;
  const m = /^async function __main\(\)\{([\s\S]*)\}\s*$/.exec(out);
  if (!m) throw new Error('terser вернул код в неожиданном виде');
  core = m[1];
}

// данные файла: неразрывный пробел — знаком ~, перенос строки — только после запятой между значениями (не внутри строки)
const wrap = (json) => {
  if (json.includes('~')) throw new Error('в данных есть знак ~ — он занят под неразрывный пробел');
  const text = json.split('\u00a0').join('~');
  let out = '', start = 0, inString = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inString) { if (ch === '\\') i += 1; else if (ch === '"') inString = false; continue; }
    if (ch === '"') { inString = true; continue; }
    if (ch === ',' && i + 1 - start >= MAX_LINE - 400) { out += text.slice(start, i + 1) + '\n'; start = i + 1; }
  }
  return out + text.slice(start);
};
const canon = {}, data = {};
for (const f of fs.readdirSync(dataDir).filter((f) => f.endsWith('.json'))) {
  const code = f.split('_')[0];
  canon[code] = JSON.stringify(JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8')));
  data[code] = wrap(canon[code]);
}
const known = new Set(PAGES.flatMap((p) => p[1]));
for (const code of Object.keys(data)) if (!known.has(code)) throw new Error('файл ' + code + ' не приписан ни к одной странице');
for (const code of known) if (!data[code]) throw new Error('нет данных для ' + code);

const calls = [];
const write = (name, code, info) => {
  const bytes = Buffer.byteLength(code, 'utf8');
  if (code.length > MAX_CHARS || bytes > MAX_BYTES) throw new Error(name + ': вызов слишком велик — ' + code.length + ' знаков, ' + bytes + ' байт');
  const long = code.split('\n').filter((l) => l.length > MAX_LINE).length;
  if (long) throw new Error(name + ': строк длиннее ' + MAX_LINE + ' знаков — ' + long);
  fs.writeFileSync(path.join(outDir, name), code);
  calls.push(Object.assign({ call: name, chars: code.length, bytes, lines: code.split('\n').length }, info));
};
// группы файлов страницы, каждая — в один вызов: fixed — сколько знаков в вызове помимо данных
const chunks = (codes, fixed) => {
  const out = [];
  let chunk = [];
  const size = (list) => { const t = list.map((c) => data[c]).join(',\n'); return [t.length + fixed + 200, Buffer.byteLength(t, 'utf8') + 2 * fixed + 400]; };
  for (const code of codes) {
    const [ch, by] = size(chunk.concat([code]));
    if (chunk.length && (ch > MAX_CHARS || by > MAX_BYTES)) { out.push(chunk); chunk = []; }
    chunk.push(code);
  }
  if (chunk.length) out.push(chunk);
  return out;
};

write('00_setup.js', 'const SETUP = ' + JSON.stringify(PAGES.map((p) => p[0])) + ';\n' + core, { setup: true });

if (!STORED) {
  PAGES.forEach(([page, codes], pi) => {
    let row = 0;
    chunks(codes, core.length).forEach((chunk, ci) => {
      write(String(pi + 1).padStart(2, '0') + '_' + (ci + 1) + '.js', 'const PAGE = ' + JSON.stringify(page) + ';\nconst ROW = ' + row + ';\n' + (CLEAR && !row ? 'const CLEAR = true;\n' : '')
        + 'const FILES = [\n' + chunk.map((c) => data[c]).join(',\n') + '\n];\n' + core, { page, row, clear: CLEAR && !row, files: chunk.slice() });
      row += chunk.length;
    });
  });
} else {
  // служебная страница и запись текста в узел: общая часть S-вызовов
  const lib = SUM_SRC + `
await figma.loadFontAsync({ family: 'Inter', style: 'Regular' });
let svc = figma.root.children.find((p) => p.name === NAME);
if (!svc) { svc = figma.createPage(); svc.name = NAME; }
await figma.setCurrentPageAsync(svc);
const put = (name, text, i) => {
let t = svc.children.find((n) => n.type === 'TEXT' && n.name === name);
if (!t) { t = figma.createText(); svc.appendChild(t); t.name = name; t.fontSize = 2; t.resize(2000, 60); }
t.x = 0; t.y = i * 80;
t.characters = text;
return { name, id: t.id, len: t.characters.length, sum: sum(t.characters) };
};`;
  const head = 'const NAME = ' + JSON.stringify(SERVICE) + ';\n';
  // код сборки — строкой, кусками по ~1000 знаков
  const parts = [];
  for (let i = 0; i < core.length;) {
    let j = Math.min(core.length, i + 1000);
    const nl = core.lastIndexOf('\n', j);
    if (j < core.length && nl > i + 200) j = nl + 1;      // резать по концу строки кода
    parts.push(JSON.stringify(core.slice(i, j)));
    i = j;
  }
  write('S0_renderer.js', head + 'const SRC = [\n' + parts.join(',\n') + '\n].join(\'\');\n' + lib + '\nreturn { servicePageId: svc.id, stored: [put(\'renderer\', SRC, 0)] };',
    { store: 'renderer', expect: [{ name: 'renderer', len: core.length, sum: sum(core) }] });
  const order = PAGES.flatMap((p) => p[1]);
  let at = 1;
  chunks(order, lib.length + 400).forEach((chunk, ci) => {
    write('S1_data_' + (ci + 1) + '.js', head + 'const START = ' + at + ';\nconst FILES = [\n' + chunk.map((c) => data[c]).join(',\n') + '\n];\n' + lib
      + '\nreturn { servicePageId: svc.id, stored: FILES.map((F, i) => put(\'data:\' + F.file.split(\'_\')[0], JSON.stringify(F).split(\'~\').join(\'\\u00a0\'), START + i)) };',
      { store: 'data', files: chunk.slice(), expect: chunk.map((c) => ({ name: 'data:' + c, len: canon[c].length, sum: sum(canon[c]) })) });
    at += chunk.length;
  });
  if (idsPath) {
    const ids = JSON.parse(fs.readFileSync(idsPath, 'utf8'));
    for (const k of ['renderer'].concat(order)) if (!/^\d+:\d+$/.test(ids[k] || '')) throw new Error('в ' + idsPath + ' нет id для ' + k);
    PAGES.forEach(([page, codes], pi) => {
      const groups = [];
      for (let i = 0; i < codes.length; i += PER || codes.length) groups.push(codes.slice(i, i + (PER || codes.length)));
      let row = 0;
      groups.forEach((group, gi) => {
        write('R_' + (pi + 1) + (groups.length > 1 ? '_' + (gi + 1) : '') + '.js', 'const PAGE = ' + JSON.stringify(page) + ';\nconst ROW = ' + row + ';\nconst CLEAR = ' + (CLEAR && !row) + ';\nconst RENDERER = '
          + JSON.stringify(ids.renderer) + ';\nconst DATA_IDS = ' + JSON.stringify(group.map((c) => ids[c])) + `;
const rn = await figma.getNodeByIdAsync(RENDERER);
if (!rn || rn.type !== 'TEXT') return { missing: 'renderer ' + RENDERER };
const FILES = [];
for (const id of DATA_IDS) {
const n = await figma.getNodeByIdAsync(id);
if (!n || n.type !== 'TEXT') return { missing: id };
FILES.push(JSON.parse(n.characters));
}
return await new Function('figma', 'PAGE', 'ROW', 'FILES', 'CLEAR', 'return (async () => {\\n' + rn.characters + '\\n})();')(figma, PAGE, ROW, FILES, CLEAR);`,
        { render: true, page, row, clear: CLEAR && !row, files: group.slice() });
        row += group.length;
      });
    });
  }
  write('Z_cleanup.js', head + `const svc = figma.root.children.find((p) => p.name === NAME);
if (!svc) return { removed: false, pages: figma.root.children.map((p) => p.name) };
svc.remove();
return { removed: true, pages: figma.root.children.map((p) => p.name) };`, { cleanup: true });
}
fs.writeFileSync(path.join(outDir, 'calls.json'), JSON.stringify(calls, null, 1));
for (const c of calls) {
  console.log(c.call.padEnd(16), String(c.chars).padStart(6), 'знаков', String(c.bytes).padStart(6), 'байт ',
    c.setup ? 'палитра и страницы' : c.store === 'renderer' ? 'код сборки → служебная страница' : c.store ? 'данные → служебная страница · ' + c.files.join(', ')
      : c.cleanup ? 'убрать служебную страницу' : c.page + ' · ряд ' + c.row + (c.clear ? ' · с очисткой страницы' : '') + ' · ' + c.files.join(', '));
}
