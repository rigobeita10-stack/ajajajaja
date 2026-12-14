const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('err:', e.message));
  await p.goto('file://' + __dirname + '/cover3d.html');
  await p.waitForFunction(() => window.done, null, { timeout: 60000 });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  await p.screenshot({ path: process.argv[2], type: 'jpeg', quality: 90 });
  await b.close();
})();
