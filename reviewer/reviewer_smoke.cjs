"use strict";
// No requests. Test the unzipped demo with ordinary local-file permissions.
const {chromium} = require("playwright-core");
const {pathToFileURL} = require("node:url");
const {join,resolve} = require("node:path");
const {readFileSync} = require("node:fs");
const {createHash} = require("node:crypto");
const assert = require("node:assert/strict");
const R = require("./records.js");
const channel = process.env.BYLINE_BROWSER || (process.platform === "win32" ? "msedge" : "chrome");
async function test() {
  const browser = await chromium.launch({channel});
  try {
    const ctx = await browser.newContext({offline:true, viewport:{width:1280,height:900}});
    const events = [];
    await ctx.route(/^https?:/i,route => { events.push("http"); return route.abort(); });
    const page = await ctx.newPage();
    page.setDefaultTimeout(9000);
    page.on("pageerror",e => events.push(e.message));
    page.on("console",m => { if (m.type()==="error") events.push(m.text()); });
    const root = process.argv[2] ? resolve(process.argv[2]) : __dirname;
    const el = s => page.locator(s);
    const click = s => el(s).click();
    const choose = name => click('[data-choice="'+name+'"]');
    const cell = (l,c) => '[data-line="'+l+'"][data-column="'+c+'"]';
    const pressed = s => el(s).getAttribute("aria-pressed");
    const open = data => el("#upload").setInputFiles({name:"DEMO.csv",mimeType:"text/csv",buffer:data});
    const capture = async name => {
      if (process.env.REVIEW_SHOTS) await page.screenshot({
        path:join(process.env.REVIEW_SHOTS,name+".png"), fullPage:true});
    };
    await page.goto(pathToFileURL(join(root,"index.html")).href);
    await el("#challenge").waitFor();
    const packet = JSON.parse(await el("#packet-data").textContent());
    assert.equal(packet.packet,"DEMO");
    if (await el("html").getAttribute("lang")!=="en") await click("#language");
    assert.equal(await el("#rows button").count(),9);
    assert.equal(await el("#hint").isVisible(),false);
    assert.equal(await el("button[aria-pressed=true]").count(),0);
    await click(cell(4,4));
    await page.keyboard.press("c");
    assert.equal(await pressed('[data-choice="C"]'),"true");
    await capture("review-en");
    await click("#language");
    assert.equal(await pressed(cell(4,4)),"true");
    await click("#next");
    assert.equal(await el("#hint").isVisible(),true);
    await choose("D");
    await click("#next");
    await click("#save");
    assert.equal(await el("#case").textContent(),"T02");
    assert.equal(await el("#notice[data-error]").count(),1);
    await click(cell(3,2));
    await capture("review-zh");
    for (const width of [320,390,768,860,920,1280]) {
      await page.setViewportSize({width,height:840});
      for (let i=0;i<2;i++) {
        await click("#language");
        assert.equal(await page.evaluate(()=> document.documentElement.scrollWidth),width);
        if (width===390 && i===1) await capture("review-phone");
      }
    }
    await click("#next");
    await click(cell(5,3));
    await choose("U");
    assert.equal(await el("#rows [aria-pressed=true]").count(),0);
    await click("#next");
    await choose("D");
    await click(cell(4,3)); // Deliberately wrong line. The form must preserve it.
    await click("#next");
    await choose("U");
    await click("#next");
    await choose("C");
    await click(cell(4,3));
    await click("#clear");
    const [dl] = await Promise.all([page.waitForEvent("download"), click("#save")]);
    assert.equal(dl.suggestedFilename(),"DEMO.csv");
    const bytes = readFileSync(await dl.path());
    const csv = bytes.toString("utf8");
    assert.deepEqual(R.decode(packet,csv).map(a=>[a.decision,a.line,a.column]),[
      ["C","4","4"],["D","3","2"],["U","",""],["D","4","3"],["U","",""],["","",""]]);
    const digest = createHash("sha256").update(bytes).digest("hex");
    assert((await el("#notice").textContent()).includes(digest));
    if (process.env.REVIEW_SHOTS) await dl.saveAs(join(process.env.REVIEW_SHOTS,"DEMO.csv"));
    await click("#prev");
    await click("#clear");
    await open(Buffer.from(csv.replace("DEMO","P01")));
    await el("#notice[data-error]").waitFor();
    assert.equal(await el("#list [data-state=done]").count(),4);
    await open(bytes);
    await click("#cancel");
    assert.equal(await el("#list [data-state=done]").count(),4);
    await open(bytes);
    await click("#replace");
    assert.equal(await el("#list [data-state=done]").count(),5);
    assert.equal(await el("#case").textContent(),"T06");
    await page.reload();
    await el("#challenge").waitFor();
    assert.equal(await el("#list [data-state=done]").count(),0);
    await open(bytes);
    await el('#list [data-state="done"]').first().waitFor();
    assert.equal(await el("#list [data-state=done]").count(),5);
    assert.deepEqual(events,[]);
    console.log("PASS",channel,browser.version(),"offline, both languages, six widths, CSV",digest);
  } finally {
    await browser.close();
  }
}
test().catch(e=>{console.error(e);process.exitCode=1;});
