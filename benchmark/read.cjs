// Standalone, uses the same canvas and automatic entry point as the page.
const { chromium } = require('playwright'),
  fs = require('node:fs'),
  path = require('node:path');
(async () => {
  const b = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true });
  try {
    const p = await b.newPage();
    for (const js of ['auto', 'digitize'])
      await p.addScriptTag({ path: path.join(__dirname, '../static', js + '.js') });
    const data = JSON.parse(fs.readFileSync(0, 'utf8')),
      out = [];
    for (const file of data) {
      const raw = fs.readFileSync(file);
      out.push(
        await p.evaluate(
          async ({ source, stress }) => {
            let img = new Image();
            img.src = source;
            await img.decode();
            let c = document.createElement('canvas'),
              s = Math.min(
                1,
                3200 / img.width,
                3400 / img.height,
                Math.sqrt(6800000 / (img.width * img.height)),
              );
            if (stress) s *= 0.75;
            c.width = Math.round(img.width * s);
            c.height = Math.round(img.height * s);
            const ctx = c.getContext('2d');
            ctx.fillStyle = 'white';
            ctx.fillRect(0, 0, c.width, c.height);
            ctx.drawImage(img, 0, 0, c.width, c.height);
            if (stress) {
              const jpeg = await createImageBitmap(
                await new Promise((resolve) => c.toBlob(resolve, 'image/jpeg', 0.7)),
              );
              ctx.drawImage(jpeg, 0, 0);
              jpeg.close();
            }
            const panels = window.analyzePixels(ctx.getImageData(0, 0, c.width, c.height));
            if (!window.panelsReady(panels)) return {};
            return Object.fromEntries(panels.map((x) => [x.type, x.text]));
          },
          {
            source: 'data:image/png;base64,' + raw.toString('base64'),
            stress: process.argv.includes('--jpeg'),
          },
        ),
      );
    }
    console.log(JSON.stringify(out));
  } finally {
    await b.close();
  }
})();
