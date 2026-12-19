/* Check each real UI replay against the anonymous peak tables from evaluate.py. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const read = (name) => JSON.parse(fs.readFileSync(path.join(__dirname, name), 'utf8'));
const cases = read('cases.json');
(async () => {
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome' });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.setDefaultTimeout(9000);
    await page.goto('http://127.0.0.1:' + (process.argv[2] || 8765) + '/#tests');
    await page.waitForSelector('#benchList .caseLine');
    await page.waitForSelector('#mol');
    const storage = () => page.evaluate(() => JSON.stringify(localStorage));
    const before = await storage();
    let last;
    page.on('request', (req) => {
      if (req.url().endsWith('/api/analyze')) last = req.postDataJSON();
    });
    let checked = 0;
    for (const jpeg of [false, true]) {
      const expected = read('cache/peaks-all' + (jpeg ? '-jpeg' : '') + '.json');
      assert.equal(expected.length, cases.length);
      await page.setChecked('#jpegTest', jpeg);
      for (const category of ['single', 'combined']) {
        await page.selectOption('#category', category);
        const indices = await page
          .locator('[data-case]')
          .evaluateAll((btns) => btns.map((b) => +b.dataset.case));
        for (const i of indices) {
          last = undefined;
          const r = cases[i];
          const ref = jpeg ? r.jpeg : r;
          await page.locator('[data-case="' + i + '"]').click();
          await page.waitForSelector('#backBench');
          const text = await page.innerText('#benchResult');
          assert.deepEqual(last, { inputs: expected[i] }, r.name + ' ' + r.kind + ' ' + text.slice(0, 100));
          assert.equal(
            text.includes('首位命中'),
            !!(ref.complete && ref.rank === 1 && !ref.tie),
            text.slice(0, 140),
          );
          assert.ok(
            ref.first ? text.includes('1　' + ref.first + '　') : text.includes('没有候选'),
            text.slice(0, 140),
          );
          await page.click('#backBench');
          checked++;
        }
        console.log(jpeg ? 'JPEG' : 'Original', category, indices.length, 'checked');
      }
    }
    assert.equal(checked, 2 * cases.length);
    assert.deepEqual(errors, []);
    assert.equal(await storage(), before);
    console.log('Verified', checked, 'replays without modifying workbench storage.');
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
