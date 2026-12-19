// Готовит графику курса: логотип банка (цветной и белый) и линейные иконки для кружков-маркеров.
// Запуск: node assets.js <logo.svg> <out_dir>
// В репозитории лежат только те варианты иконок, что попали в курс; скрипт заново делает все пять цветов.
const path = require('path'), fs = require('fs');
const sharp = require('sharp');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const lu = require('react-icons/lu');
const [, , LOGO, OUT] = process.argv;

const ICONS = {
  arrow: 'LuArrowRight', ban: 'LuBan', book: 'LuBookOpen', briefcase: 'LuBriefcase', calendar: 'LuCalendarClock',
  cap: 'LuGraduationCap', chart: 'LuChartColumn', check: 'LuCheck', eye: 'LuEye', factory: 'LuFactory',
  filecheck: 'LuFileCheck', filesearch: 'LuFileSearch', filetext: 'LuFileText', filex: 'LuFileX', flag: 'LuFlag',
  folder: 'LuFolderOpen', globe: 'LuGlobe', info: 'LuInfo', landmark: 'LuLandmark', listx: 'LuListX',
  lock: 'LuLock', megaphone: 'LuMegaphone', monitor: 'LuMonitorCheck', packagex: 'LuPackageX',
  percent: 'LuPercent', send: 'LuSend', shield: 'LuShieldCheck', trend: 'LuTrendingUp', truck: 'LuTruck',
  user: 'LuUser', usercheck: 'LuUserCheck', users: 'LuUsers', workflow: 'LuWorkflow', x: 'LuX',
};
// d — тёмно-зелёный, g — зелёный, w — белый, b — ярко-зелёный, r — красный
const COLORS = { d: '#173F35', g: '#02691A', w: '#FFFFFF', b: '#4CEA4C', r: '#F8485E' };

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  // Логотип: цветной и вариант с белым текстом для тёмной формы
  const svg = fs.readFileSync(LOGO, 'utf8');
  await sharp(Buffer.from(svg), { density: 600 }).png().toFile(path.join(OUT, 'logo.png'));
  await sharp(Buffer.from(svg.replace(/#02691A/gi, '#FFFFFF')), { density: 600 }).png()
    .toFile(path.join(OUT, 'logo_w.png'));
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
