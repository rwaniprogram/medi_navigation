const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage();
  p.on('console', m => console.log('[c]', m.text())); p.on('pageerror', e => console.log('[err]', e.message));
  for (const sex of ['male', 'female']) { await p.goto('http://127.0.0.1:8799/prep.html?sex=' + sex); await p.waitForFunction('window.done', null, { timeout: 300000 });
    const o = await p.evaluate('window.OUT'); fs.writeFileSync('mesh-' + sex + '.json', JSON.stringify({ hdr: o.hdr, b64: o.b64 }));
    const d = await p.evaluate('window.DBG'); fs.writeFileSync('dbg-' + sex + '.json', JSON.stringify(d));
    console.log(sex, 'bytes', o.bytes, 'tris', o.tris, 'spots miss', Object.entries(o.hdr.spots).filter(([k, v]) => !v[2]).map(x => x[0]).join(','), JSON.stringify(o.hdr.land)); }
  await b.close(); })();
