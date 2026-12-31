'use strict';
// Run locally with playwright-core and Chrome. Pass engine names for other browsers.
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { pathToFileURL } = require('node:url');
const { join } = require('node:path');
const { chromium, firefox, webkit } = require('playwright-core');
const url = process.env.PAIRED_URL || pathToFileURL(join(__dirname, 'docs', 'paired.html')).href;

async function replay(browser, width) {
  const local = url.startsWith('file:');
  const page = await browser.newPage({ viewport: { width, height: 820 }, offline: local });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => {
    if (/^https?:/.test(r.url()) && (local || r.url().split('#')[0] !== url)) errors.push(r.url());
  });
  page.on('console', e => { if (e.type() === 'error') errors.push(e.text().slice(0, 180)); });
  const state = name => page.locator('#report[data-state="' + name + '"]').waitFor();
  const fits = async () => assert.equal(await page.evaluate(() =>
    document.documentElement.scrollWidth <= innerWidth), true);
  const input = key => page.locator('#' + key);
  async function save() {
    const event = page.waitForEvent('download');
    await input('export').click();
    const download = await event;
    assert.equal(download.suggestedFilename(), 'paired.json');
    const receipt = JSON.parse(await readFile(await download.path(), 'utf8'));
    assert.equal(receipt.sha256, createHash('sha256').update(JSON.stringify(receipt.payload)).digest('hex'));
    assert.ok((await input('digest').textContent()).includes(receipt.sha256));
    await download.delete();
    return receipt;
  }
  try {
    await page.goto(url + '#en');
    await state('incompatible');
    assert.equal(await input('cards').locator('article').count(), 2);
    assert.match(await input('explain').innerText(), /0 of 11/);
    assert.equal((await save()).sha256, 'c2cbe6d70b29f1949efc31ca172f07f6f7a036c340d0b1ee3c22edcd7699721c');
    await fits();
    await page.locator('[data-role=higher] button').click();
    await state('compatible');
    await input('language').click();
    await page.locator('html[lang=zh-CN]').waitFor();
    assert.equal(await input('p').inputValue(), '0.013');
    assert.match(await input('status').innerText(), /存在相容表/);
    const result = (await save()).payload;
    assert.equal(result.matched, 1);
    assert.deepEqual(result.hit.cells, [78, 2, 12, 8]);
    await fits();
    await input('p').fill('0.01');
    assert.equal(await input('report').isVisible(), false);
    assert.equal(await input('export').isVisible(), false);
    await input('p').press('Enter');
    await state('compatible');
    assert.equal((await save()).payload.matched, 2);
    await page.goto(url + '#en');
    await page.locator('html[lang=en]').waitFor();
    assert.equal(await input('p').inputValue(), '0.01');
    await page.goBack();
    await page.locator('html[lang=zh-CN]').waitFor();
    assert.equal(await input('p').inputValue(), '0.01');
    await input('size').fill('3');
    await input('submit').click();
    await state('no-margins');
    assert.equal(await page.locator('figure').isVisible(), false);
    assert.deepEqual((await save()).payload.bins, []);
    await input('p').fill('0.0000001');
    await input('submit').click();
    await page.locator('#p[aria-invalid=true]').waitFor();
    assert.equal(await input('report').isVisible(), false);
    await input('gap').click();
    await state('incompatible');
    await input('match').click();
    await state('compatible');
    await input('more').click();
    await fits();
    assert.deepEqual(errors, []);
  } catch (error) {
    console.error(width, errors, await input('notice').textContent({timeout: 1000}).catch(() => ''));
    throw error;
  } finally {
    await page.close();
  }
}
(async () => {
  const names = process.argv.slice(2);
  for (const name of names.length ? names : ['chrome']) {
    const engine = { chromium, firefox, webkit }[name];
    const browser = await (engine || chromium).launch(engine ? {} : { channel: name });
    try {
      for (const width of [320, 390, 1280]) await replay(browser, width);
      console.log(name, 'paired reports, downloads and language history passed at 320, 390 and 1280 px');
    } finally {
      await browser.close();
    }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
