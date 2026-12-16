// Карточки: замеры для макетов в Figma.
//   node cards_measure.js <build_dir>     — папка сборки cards.py + cards_render.js (в ней *.html, manifest.json, fit.json)
// Для каждой карточки на листе ставит масштаб текста из fit.json и снимает то, чего нет в содержании:
// доли ширины столбцов каждой таблицы (браузер делит ширину по тексту) и высоту, занятую текстом.
// Пишет <build_dir>/measure.json: {files: [{file, cards: [{id, side, k, tables: [[доли]], used, room}]}]} в порядке листов.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const out = path.resolve(process.argv[2]);
  const manifest = JSON.parse(fs.readFileSync(path.join(out, 'manifest.json'), 'utf8'));
  const fit = JSON.parse(fs.readFileSync(path.join(out, 'fit.json'), 'utf8'));
  const browser = await chromium.launch();
  const report = { files: [] };
  for (const f of manifest.files) {
    const ks = fit.files.find((x) => x.file === f.file).cards.map((c) => c.k);
    const page = await browser.newPage();
    await page.goto('file://' + path.join(out, f.file + '.html'));
    await page.evaluate(() => document.fonts.ready);
    const cards = await page.evaluate((ks) => {
      const r4 = (x) => Math.round(x * 10000) / 10000;
      return Array.from(document.querySelectorAll('.card')).map((card, i) => {
        card.style.setProperty('--k', String(ks[i]));
        const body = card.querySelector('.body');
        const bb = body.getBoundingClientRect();
        const used = Array.from(body.children).reduce((m, el) => Math.max(m, el.getBoundingClientRect().bottom), bb.top) - bb.top;
        const tables = Array.from(body.querySelectorAll('table.kv')).map((t) => {
          const w = t.getBoundingClientRect().width;
          return Array.from(t.rows[0].cells).map((c) => r4(c.getBoundingClientRect().width / w));
        });
        return { id: card.dataset.id, side: card.dataset.side, k: ks[i], tables, used: r4(used), room: r4(body.clientHeight) };
      });
    }, ks);
    await page.close();
    if (cards.length !== ks.length) throw new Error(`${f.file}: карточек на листах ${cards.length}, в fit.json ${ks.length}`);
    report.files.push({ file: f.file, cards });
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'measure.json'), JSON.stringify(report));
  console.log(`measure.json: файлов ${report.files.length}, карточек ${report.files.reduce((n, f) => n + f.cards.length, 0)}`);
})().catch((e) => { console.error(e); process.exit(1); });
