// node cues.js <out.json> : dump the animation event list for sound design
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch(); const page = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', e => { console.error('PAGEERROR', e.message); process.exitCode = 2; });
  await page.goto('file://' + path.join(__dirname, 'index.html')); await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))));
  const ev = await page.evaluate(() => window.cueList());
  fs.writeFileSync(process.argv[2], JSON.stringify(ev)); console.log(ev.length, 'events'); await b.close();
})();
