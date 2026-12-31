// NODE_PATH must expose playwright-core. Requires an installed Google Chrome.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const hash = text => require('node:crypto').createHash('sha256').update(text).digest('base64');
const source = resolve(__dirname, 'docs/drop.html');
const url = process.env.DROP_URL || pathToFileURL(source).href;
const local = url.startsWith('file:');
const folder = process.env.DROP_OUT;
if(folder)
fs.mkdirSync(folder, { recursive:true });
const html = fs.readFileSync(source, 'utf8').replaceAll('\r\n', '\n');
for (const tag of ['script','style']) {
  const block = html.split('<' + tag + '>')[1].split('</' + tag + '>')[0];
  assert(html.includes(tag + "-src 'sha256-" + hash(block) + "'"));
}
const data = [[5761,5069],[1192,2852],[541,7394],[5000,4518],[12032,3777],[756,3849],[25282,4251]];
const counts = (n,u) => {
  const a = [];
  for(let k=0;k<=n;k++) if(Math.floor((20000*k+n)/(2*n))===u) a.push(k);
  return a;
};
const fmt = n => n.toLocaleString('en-US');
const range = a => a.length > 1 ? fmt(a[0])+'–'+fmt(a.at(-1)) : a.length ? fmt(a[0]) : '∅';
async function test(browser,width,lang) {
  const context = await browser.newContext({offline:local, viewport:{width,height:width<600?800:900}});
  const p = await context.newPage();
  const trouble = [];
  p.on('request', req=>{ if(!req.url().startsWith('file:') && req.url().split('#')[0] !== url) trouble.push(req.url()); });
  p.on('console', msg=>{ if(msg.type()==='error') trouble.push(msg.text()); });
  p.on('pageerror', err=>trouble.push(err.message));
  await p.goto(url+'#'+lang);
  const text = selector => p.locator(selector).textContent();
  const fields = p.locator('tbody input');
  const pooled = p.locator('#pooled');
  const shots = label => folder && p.screenshot({path:resolve(folder,lang+'-'+width+'-'+label+'.png'),fullPage:true});
  const checkSize = async() => {
    const bad = await p.evaluate(() => [...document.querySelectorAll('html,button,tbody,td,th,section,input')]
      .filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.outerHTML.slice(0,80)));
    assert.deepEqual(bad,[]);
  };
  assert.equal(await p.locator('html').getAttribute('lang'),lang);
  assert.equal(await fields.count(),6);
  assert.equal(await p.locator('a[href$="#page=17"]').count(),1);
  assert.equal(await p.locator('a[href$="#page=8"]').count(),2);
  assert.match(await text('#headline'),/6/);
  assert.equal(await text('#parts'),'10,754–10,755');
  assert.deepEqual(await p.locator('.key b').allTextContents(),['10,754–10,755','10,747–10,748']);
  assert.deepEqual(await p.locator('tbody td:last-child').allTextContents(),data.slice(0,6).map(d=>range(counts(...d))));
  await checkSize();
  await shots('original');
  await p.keyboard.press('Tab');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'lang');
  assert.equal(await p.evaluate(()=>getComputedStyle(document.activeElement).outlineWidth),'3px');
  await p.keyboard.press('Tab');
  await p.keyboard.press('Enter');
  assert.equal(await pooled.inputValue(),'42.54');
  assert.match(await text('#mode'),/人为|hypothetical/);
  assert.deepEqual(await p.locator('.key b').allTextContents(),['10,754–10,755','10,754–10,756']);
  assert.match(await text('#reason'),/10,754–10,755/);
  await checkSize();
  await shots('simulation');
  const switched = lang==='zh'?'en':'zh';
  await p.click('#lang');
  await p.waitForSelector('html[lang="'+switched+'"]');
  assert.equal(await pooled.inputValue(),'42.54');
  await fields.nth(1).fill('28.53');
  assert.equal(await fields.nth(1).getAttribute('aria-invalid'),'true');
  assert.equal(await text('#parts'),'—');
  assert.equal(await p.locator('#plot svg').count(),0);
  assert.match(await text('#reason'),/GPQA/);
  await p.click('#reset');
  assert.equal(await fields.nth(1).inputValue(),'28.52');
  assert.equal(await pooled.inputValue(),'42.51');
  for (const bad of ['','99','1.234',' 2.00','-1.00','100.01','2e-4']) {
    await pooled.fill(bad);
    assert.equal(await pooled.getAttribute('aria-invalid'),'true');
    assert.equal(await p.locator('#plot svg').count(),0);
    assert.equal(await text('#parts'),'10,754–10,755');
  }
  for (const val of ['0.00','100.00']) {
    await pooled.fill(val);
    for (let i=0;i<6;i++) await fields.nth(i).fill(val);
    const expected = val==='0.00'?'0':'25,282';
    assert.deepEqual(await p.locator('.key b').allTextContents(),[expected,range(counts(25282,Number(val)*100))]);
    await checkSize();
  }
  await p.click('#reset');
  await pooled.fill('42.57');
  assert.match(await text('#reason'),/10,762 − 10,755 = 7/);
  const checked = await p.evaluate(() => {
    const tests = [];
    for (const n of [20000,40000,5761,1192,541,5000,12032,756,25282]) {
      for (const u of [0,1,2,51,98,4251,4252,4253,4254,5000,9999,10000]) {
        tests.push([n,u,bounds((u/100).toFixed(2),n)]);
      }
    }
    return tests;
  });
  for (const [n,u,[lo,hi]] of checked) {
    const a=counts(n,u);
    assert.deepEqual(a,Array.from({length:hi-lo+1},(_,i)=>lo+i));
  }
  await p.click('summary');
  await checkSize();
  assert.deepEqual(trouble,[]);
  await context.close();
  console.log({width,lang,comparisons:checked.length,unexpectedRequests:0,errors:0});
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
  try {
    console.log('Chrome',browser.version());
    for(const width of [360,1280]) for(const lang of ['en','zh']) await test(browser,width,lang);
  } finally { await browser.close(); }
})().catch(err=>{console.error(err); process.exitCode=1;});
