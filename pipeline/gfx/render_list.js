// node render_list.js <layer> <outdir> f1 f2 ...   (renders specific frames; used for previews)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [layer, outdir, ...fs_] = process.argv.slice(2); fs.mkdirSync(outdir, { recursive: true });
  const b = await chromium.launch({ args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'] });
  const page = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', e => console.error('PAGEERROR', e.message));
  await page.goto('file://' + path.join(__dirname, 'index.html')); await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))));
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  for (const f of fs_.map(Number)) {
    // render a short run-up so stateful placement settles exactly like sequential rendering
    for (const g of [f - 2, f - 1, f]) await page.evaluate(([t, L]) => window.renderAt(t, L), [g / 60, layer]);
    const busy = await page.evaluate(L => window.layerBusy(L), layer);
    if (!busy) continue;
    const r = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
    fs.writeFileSync(path.join(outdir, String(f).padStart(5, '0') + '.png'), Buffer.from(r.data, 'base64'));
  }
  await b.close();
})();
