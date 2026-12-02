const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const scale = parseFloat(process.argv[2]); const b = await chromium.launch();
  for (const f of process.argv.slice(3)) {
    const svg = fs.readFileSync(f, 'utf8');
    const w = Math.ceil(parseFloat(svg.match(/width="([\d.]+)"/)[1])), h = Math.ceil(parseFloat(svg.match(/height="([\d.]+)"/)[1]));
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale });
    await p.setContent('<html><body style="margin:0">' + svg + '</body></html>');
    await p.screenshot({ path: f.replace(/\.svg$/, '.png'), clip: { x: 0, y: 0, width: w, height: h } });
    await p.close();
  }
  await b.close();
})();
