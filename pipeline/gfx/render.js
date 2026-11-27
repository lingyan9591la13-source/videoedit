// node render.js <layer:front|back|glass> <f0> <f1> <outdir> [--debug-bg dir] [--all]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [layer, f0s, f1s, outdir] = process.argv.slice(2);
  const f0 = +f0s, f1 = +f1s, all = process.argv.includes('--all');
  fs.mkdirSync(outdir, { recursive: true });
  const browser = await chromium.launch({ args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'] });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('PAGEERROR', e.message); process.exitCode = 2; });
  page.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))));
  // warm up CJK fonts
  await page.evaluate(() => { window.renderAt(30, 'front'); window.renderAt(110, 'back'); });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  let shot = 0, skip = 0; const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    const busy = await page.evaluate(([t, L]) => { window.renderAt(t, L); return window.layerBusy(L); }, [f / 60, layer]);
    if (!busy && !all) { skip++; continue; }
    const r = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
    fs.writeFileSync(path.join(outdir, String(f).padStart(5, '0') + '.png'), Buffer.from(r.data, 'base64'));
    shot++;
  }
  console.log(`${layer} ${f0}-${f1}: ${shot} frames written, ${skip} empty, ${((Date.now() - t0) / Math.max(1, shot + skip)).toFixed(1)} ms/frame`);
  await browser.close();
})();
