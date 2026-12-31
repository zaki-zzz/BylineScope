'use strict';
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { join } = require('node:path');
const { chromium, firefox, webkit } = require('playwright-core');
const url = pathToFileURL(process.env.PANEL_HTML || join(__dirname, 'docs', 'panels.html')).href;

async function replay(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 800 }, offline: true });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => { if (/^https?:/.test(r.url())) errors.push(r.url()); });
  await page.goto(url + '#en');
  const initial = await page.evaluateHandle(() => document);
  const cost = () => page.locator('#cost').innerText();
  const state = () => page.evaluate(() => ({
    files: Array.from(document.querySelectorAll('#files [aria-pressed=true]'), b => b.dataset.file),
    mode: document.querySelector('#case').selectedIndex,
    cost: document.querySelector('#cost').textContent.match(/^\d+/)?.[0],
    order: document.querySelector('#full').textContent,
    row: document.querySelector('#actual').textContent.match(/\d+/)?.[0],
    hidden: document.querySelector('#reference').hidden
  }));
  async function check(hash, lang, expected) {
    await page.waitForFunction(([hash, lang]) =>
      location.hash === hash && document.documentElement.lang === lang, [hash, lang], { timeout: 3000 });
    assert(await initial.evaluate(doc => doc === document));
    assert.deepEqual(await state(), expected);
    assert.equal(await page.locator('#language').innerText(), lang === 'zh' ? 'English' : '中文');
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  assert.equal(await cost(), '49 edits · feasible');
  await page.click('#toggle');
  assert.equal(await cost(), 'Impossible');
  const seven = await state();
  assert.equal(seven.files.length, 7);
  await page.goto(url + '#zh');
  await check('#zh', 'zh', seven);
  assert.equal(await cost(), '不可达');
  await page.selectOption('#case', '3');
  const revised = await state();
  assert.equal(revised.mode, 3);
  assert(!revised.hidden && revised.row && revised.cost);
  await page.goBack();
  await check('#en', 'en', revised);
  await page.goForward();
  await check('#zh', 'zh', revised);
  const length = await page.evaluate(() => history.length);
  await page.click('#language');
  await check('#en', 'en', revised);
  await page.click('#language');
  await check('#zh', 'zh', revised);
  assert.equal(await page.evaluate(() => history.length), length);
  await page.goto(url + '#unknown');
  await check('#unknown', 'en', revised);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const names = process.argv.slice(2);
  for (const name of names.length ? names : ['chrome']) {
    const engine = { chromium, firefox, webkit }[name];
    const browser = await (engine || chromium).launch(engine ? {} : { channel: name });
    try {
      for (const width of [390, 1280]) await replay(browser, width);
      console.log(name, 'passed language links, history, selection and result at 390 and 1280 px');
    } finally {
      await browser.close();
    }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
