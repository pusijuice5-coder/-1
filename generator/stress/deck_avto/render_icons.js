// Render Tabler outline icons (MIT licence) to transparent PNG files with Playwright's Chromium.
// usage: node render_icons.js <tabler outline dir> <out dir> <list.json>
// list.json: [{ "name": "steering-wheel", "color": "FFFFFF", "stroke": 1.6, "size": 512, "opacity": 1, "out": "steering-wheel_w" }, ...]
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const [src, dst, listFile] = process.argv.slice(2);
  const list = JSON.parse(fs.readFileSync(listFile, 'utf8'));
  fs.mkdirSync(dst, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  let made = 0;
  const missing = [];
  for (const it of list) {
    const file = path.join(src, it.name + '.svg');
    if (!fs.existsSync(file)) { missing.push(it.name); continue; }
    let svg = fs.readFileSync(file, 'utf8');
    svg = svg.replace(/<!--[\s\S]*?-->/g, '')
      .replace(/width="24"/, `width="${it.size}"`).replace(/height="24"/, `height="${it.size}"`)
      .replace(/stroke="currentColor"/, `stroke="#${it.color}"`)
      .replace(/stroke-width="[^"]+"/, `stroke-width="${it.stroke}"`);
    await page.setViewportSize({ width: it.size, height: it.size });
    await page.setContent(`<html><body style="margin:0;background:transparent"><div id="i" style="opacity:${it.opacity};width:${it.size}px;height:${it.size}px">${svg}</div></body></html>`);
    await (await page.$('#i')).screenshot({ path: path.join(dst, it.out + '.png'), omitBackground: true });
    made++;
  }
  await browser.close();
  console.log('icons rendered:', made, 'missing:', missing.join(', ') || 'none');
})();
