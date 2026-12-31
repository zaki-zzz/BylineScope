'use strict';
// Uses playwright-core with system Chrome by default. Run from the repository root.
const assert = require('node:assert/strict');
const { readFile } = require('node:fs/promises');
const { createHash } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { pathToFileURL } = require('node:url');
const { join } = require('node:path');
const { chromium, firefox, webkit } = require('playwright-core');

const source = process.env.JOINT_URL || pathToFileURL(join(__dirname,'docs','joint.html')).href;
const local = source.startsWith('file:');
const ids = ['n','a','b','c','ab','ac','bc'];
async function checkPage(browser, width) {
  const page = await browser.newPage({offline:local, viewport:{width,height:840}});
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('request',r => {
    if (/^https?:/.test(r.url()) && (local || r.url().split('#')[0] !== source)) errors.push(r.url());
  });
  page.on('pageerror',e => errors.push(e.message));
  page.on('console',m => { if (m.type()==='error') errors.push(m.text().slice(0,160)); });
  const find = id => page.locator('#'+id);
  const click = id => find(id).click();
  const text = id => find(id).innerText();
  const state = async expected => {
    await page.locator('#report[data-state="'+expected+'"]').waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  };
  async function input(s) {
    const row = s.split(' ');
    for (let i=0; i<7; ++i) await find(ids[i]).fill(row[i]);
    await state('edited');
    assert.ok(await find('export').isHidden());
    await click('go');
  }
  async function download() {
    const event = page.waitForEvent('download');
    await click('export');
    const file = await event;
    assert.equal(file.suggestedFilename(),'joint.json');
    const path = await file.path();
    const receipt = JSON.parse(await readFile(path,'utf8'));
    const hash = createHash('sha256').update(JSON.stringify(receipt.payload)).digest('hex');
    assert.equal(receipt.sha256,hash);
    assert.ok((await text('hash')).includes(hash));
    const verified = execFileSync(process.env.JOINT_PYTHON || 'python',
      ['-IB',join(__dirname,'joint_report.py'),'--verify',path],{encoding:'utf8'});
    assert.ok(verified.includes(hash));
    await file.delete();
    return receipt.payload;
  }
  try {
    await page.goto(source+'#en');
    await state('joint-conflict');
    await page.keyboard.press('Tab');
    assert.deepEqual(await page.evaluate(() => [document.activeElement.id,
      getComputedStyle(document.activeElement).outlineWidth]),['lang','3px']);
    assert.equal(await text('pair'),'3 / 3');
    assert.equal(await text('equation'),'AC 20 > 4 + 4');
    assert.equal((await download()).conflict.reason,'AC');
    await click('pass');
    await state('compatible');
    assert.equal(await find('counts').locator('b').count(),8);
    assert.deepEqual((await download()).witness.cells,[6,4,0,4,0,0,0,6]);
    await click('lang');
    await page.locator('html[lang="zh-CN"]').waitFor();
    assert.match(await text('status'),/相容/);
    assert.equal(await find('ac').inputValue(),'0.008');
    await page.goto(source+'#en');
    await page.locator('html[lang="en"]').waitFor();
    await page.goBack();
    await page.locator('html[lang="zh-CN"]').waitFor();
    await state('compatible');
    await input('20 30 50 70 0.454 0.115 0.454');
    await state('joint-conflict');
    assert.equal(await text('equation'),'16 + 20 + 16 > 40');
    await input('200 1 3 4 0.3 0.0 0.6');
    await state('compatible');
    assert.equal(await text('shared'),'2');
    assert.equal(await text('feasible'),'1');
    assert.ok(await find('blocked').isVisible() && await find('cells').isVisible());
    assert.equal((await download()).conflict.reason,'BC');
    await input('200 1 2 4 0.6 0.0 0.5');
    await state('totals-conflict');
    await input('3 10 100 100 1.0 1.0 1.0');
    await state('no-margins');
    await input('20 30 50 70 0.126 0.115 0.125');
    await state('pair-impossible');
    await find('ac').fill('0.1150000');
    await click('go');
    await state('error');
    assert.ok(await find('export').isHidden());
    await input('5000 50 50 50 1.0 1.0 1.0');
    await click('reset');
    await state('edited');
    assert.equal(await find('n').inputValue(),'');
    await click('fail');
    await state('joint-conflict');
    assert.deepEqual(errors,[]);
  } finally {
    await page.close();
  }
}

(async () => {
  for (const name of process.argv.length > 2 ? process.argv.slice(2) : ['chrome']) {
    const engine = {chromium, firefox, webkit}[name];
    const browser = await (engine || chromium).launch(engine ? {} : {channel:name});
    try {
      for (const width of [320,390,1280]) await checkPage(browser,width);
      console.log(name,'joint report, downloads, history and edits passed at 320, 390 and 1280 px');
    } finally {
      await browser.close();
    }
  }
})().catch(e => { console.error(e); process.exitCode=1; });
