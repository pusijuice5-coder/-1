// Готовит графику курса: логотип, иконки, сжатые 3D-иллюстрации.
// Запуск: node assets.js <dir_with_generated_png> <logo.svg> <out_dir>
const path = require('path'), fs = require('fs');
const sharp = require('sharp');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const lu = require('react-icons/lu');
const [, , GEN, LOGO, OUT] = process.argv;

const ARTS = ['hero', 'lang', 'compass', 'm1_book', 'm2_folder', 'm3_clipboard', 'h1_temple', 'h2_shield', 'h3_ship',
  'h4_city', 'globe_lock', 'list_ban', 'embargo', 'risk', 'scale', 'person', 'building', 'handshake', 'magnifier',
  'trophy', 'stop'];

const ICONS = {
  target: 'LuTarget', cap: 'LuGraduationCap', trend: 'LuTrendingUp', users: 'LuUsers', landmark: 'LuLandmark',
  truck: 'LuTruck', factory: 'LuFactory', user: 'LuUser', ban: 'LuBan', lock: 'LuLock', layers: 'LuLayers',
  gavel: 'LuGavel', filetext: 'LuFileText', fileplus: 'LuFilePlus', receipt: 'LuReceipt', info: 'LuInfo',
  filex: 'LuFileX', listx: 'LuListX', packagex: 'LuPackageX', percent: 'LuPercent', flag: 'LuFlag',
  workflow: 'LuWorkflow', globe: 'LuGlobe', search: 'LuSearch', check: 'LuCheck', chart: 'LuChartColumn',
  clipboard: 'LuClipboardList', eye: 'LuEye', book: 'LuBookOpen', megaphone: 'LuMegaphone', clock: 'LuClock',
  arrow: 'LuArrowRight', news: 'LuNewspaper', mail: 'LuMail', shield: 'LuShieldCheck', alert: 'LuTriangleAlert',
  x: 'LuX', down: 'LuArrowDown', scale: 'LuScale', filecheck: 'LuFileCheck', usercheck: 'LuUserCheck',
  send: 'LuSend', folder: 'LuFolderOpen', badge: 'LuBadgeCheck', upleft: 'LuArrowUpLeft', upright: 'LuArrowUpRight',
  downright: 'LuArrowDownRight', handshake: 'LuHandshake', scroll: 'LuScrollText', calendar: 'LuCalendarClock',
  building: 'LuBuilding2', filesearch: 'LuFileSearch', quote: 'LuQuote', pointer: 'LuMousePointerClick',
  package: 'LuPackage', briefcase: 'LuBriefcase', lockopen: 'LuLockOpen', monitor: 'LuMonitorCheck',
};
const COLORS = { d: '#173F35', g: '#02691A', w: '#FFFFFF', b: '#4CEA4C', r: '#F8485E' };

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  // 3D-иллюстрации: обрезаем прозрачные поля, 640 px, палитровый PNG
  for (const a of ARTS) {
    const src = path.join(GEN, a + '.png');
    const trimmed = await sharp(src).trim({ threshold: 8 }).toBuffer();
    await sharp(trimmed).resize(640, 640, { fit: 'inside' })
      .png({ palette: true, quality: 92, effort: 9, dither: 1 }).toFile(path.join(OUT, 'art_' + a + '.png'));
  }
  // Логотип: цветной и вариант с белым текстом для тёмных слайдов
  const svg = fs.readFileSync(LOGO, 'utf8');
  await sharp(Buffer.from(svg), { density: 600 }).png().toFile(path.join(OUT, 'logo.png'));
  await sharp(Buffer.from(svg.replace(/#02691A/gi, '#FFFFFF')), { density: 600 }).png().toFile(path.join(OUT, 'logo_w.png'));
  // Иконки
  const missing = [];
  for (const [key, comp] of Object.entries(ICONS)) {
    if (!lu[comp]) { missing.push(comp); continue; }
    for (const [ck, col] of Object.entries(COLORS)) {
      const m = renderToStaticMarkup(React.createElement(lu[comp], { size: 256, color: col, strokeWidth: 1.9 }));
      await sharp(Buffer.from(m)).resize(192, 192).png().toFile(path.join(OUT, `ic_${key}_${ck}.png`));
    }
  }
  if (missing.length) { console.error('MISSING', missing.join(' ')); process.exit(1); }
  console.log('ok');
})();
