// Карточки: HTML -> PDF через Chromium, с подгонкой кегля под размер карточки.
//   node cards_render.js <out_dir>            — все файлы из manifest.json
// Для каждой карточки ищем наибольший масштаб текста (--k) от MIN до data-grow, при котором текст помещается.
// Карточки с общим data-uni получают один масштаб — наименьший в наборе. Не поместилось при MIN — ошибка.
// Пишет <out_dir>/<file>.pdf и <out_dir>/fit.json: масштаб каждой карточки и список непоместившихся.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const MIN = 0.80, STEP = 0.02;

(async () => {
  const out = path.resolve(process.argv[2]);
  const manifest = JSON.parse(fs.readFileSync(path.join(out, 'manifest.json'), 'utf8'));
  const browser = await chromium.launch();
  const report = { files: [], overflow: [] };
  for (const f of manifest.files) {
    const page = await browser.newPage();
    await page.goto('file://' + path.join(out, f.file + '.html'));
    await page.evaluate(() => document.fonts.ready);
    const fit = await page.evaluate(({ MIN, STEP }) => {
      const cards = Array.from(document.querySelectorAll('.card'));
      const over = (card) => {
        const body = card.querySelector('.body');
        if (body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1) return true;
        const bb = body.getBoundingClientRect();
        // блок, вылезший за нижний край при выравнивании по центру
        return Array.from(body.children).some((el) => {
          const r = el.getBoundingClientRect();
          return r.bottom > bb.bottom + 1 || r.top < bb.top - 1;
        });
      };
      const set = (card, k) => card.style.setProperty('--k', String(k));
      const best = cards.map((card) => {
        const grow = parseFloat(card.dataset.grow || '1') || 1;
        let k = grow;
        set(card, k);
        while (over(card) && k - STEP >= MIN - 1e-9) { k = Math.round((k - STEP) * 100) / 100; set(card, k); }
        return k;
      });
      const groups = {};
      cards.forEach((card, i) => { const u = card.dataset.uni; if (u) groups[u] = Math.min(groups[u] === undefined ? 9 : groups[u], best[i]); });
      return cards.map((card, i) => {
        const k = card.dataset.uni ? groups[card.dataset.uni] : best[i];
        set(card, k);
        const body = card.querySelector('.body');
        const used = Array.from(body.children).reduce((m, el) => Math.max(m, el.getBoundingClientRect().bottom), 0) - body.getBoundingClientRect().top;
        return { id: card.dataset.id, side: card.dataset.side, k, overflow: over(card), fill: Math.round(100 * used / body.clientHeight) };
      });
    }, { MIN, STEP });
    await page.pdf({ path: path.join(out, f.file + '.pdf'), width: '210mm', height: '297mm', printBackground: true, preferCSSPageSize: true });
    await page.close();
    const bad = fit.filter((c) => c.overflow);
    const minK = fit.reduce((m, c) => Math.min(m, c.k), 9);
    const maxK = fit.reduce((m, c) => Math.max(m, c.k), 0);
    const minFill = fit.reduce((m, c) => Math.min(m, c.fill), 999);
    report.files.push({ file: f.file, cards: fit });
    bad.forEach((c) => report.overflow.push({ file: f.file, id: c.id, side: c.side }));
    console.log(`${f.file}: карточек ${fit.length}, масштаб ${minK}–${maxK}, наименьшее заполнение ${minFill}%, не поместилось ${bad.length}`);
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'fit.json'), JSON.stringify(report, null, 1));
  if (report.overflow.length) {
    console.log('НЕ ПОМЕСТИЛОСЬ: ' + report.overflow.map((c) => `${c.file}:${c.id}(${c.side})`).join(', '));
    process.exit(2);
  }
})().catch((e) => { console.error(e); process.exit(1); });
