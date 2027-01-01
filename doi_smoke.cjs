"use strict";
const assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright-core");

const local=name=>pathToFileURL(join(__dirname,name)).href;
const sample=join(__dirname,"evidence","doi-destinations.pdf");
const digest=createHash("sha256").update(readFileSync(sample)).digest("hex");
const buttons="#cases button[data-row]";
const channel=process.env.BYLINE_BROWSER||(process.platform==="win32"?"msedge":"chrome");

// The full reader withholds competing targets. The exercise shows both as text.
async function original(page){
  await page.goto(local("index.html")+"#references");
  await page.setInputFiles("#refFile",sample);
  const open=page.locator("#refRows .refOrigin"),sheet=page.locator("#refSheet[open]");
  await open.first().waitFor();
  assert.equal(await open.count(),5);
  assert.match(await page.locator("#refRows .refSource").nth(1).innerText(),/print\.\s+2025/);
  const rows=[];
  for(let i=0;i<5;i++){
    await open.nth(i).click();
    await sheet.locator("canvas").waitFor();
    assert.ok((await sheet.locator(".refDigest").innerText()).includes(digest));
    const panel=sheet.locator(".refTarget");
    const codes=await panel.locator("code").allTextContents();
    if(i===2){
      assert.deepEqual(codes,[]);
      assert.match(await panel.innerText(),/Multiple DOI targets/);
      rows.push({targets:["10.5555/conflict.2023","10.5555/other.2023"],covered:2});
    }else rows.push({targets:codes,covered:Number(await panel.getAttribute("data-covered"))});
    await page.keyboard.press("Escape");
    await sheet.waitFor({state:"detached"});
  }
  assert.deepEqual(rows.map(r=>r.covered),[2,2,2,0,1]);
  assert.deepEqual(rows[1].targets,["10.5555/print.2026"]);
  assert.deepEqual(rows[3].targets,[]);
  return rows;
}

async function demo(page,language,width,rows){
  const url=local("docs/doi.html");
  await page.setViewportSize({width,height:width===360?740:960});
  await page.goto(url+"#"+language+"/2");
  const at=n=>page.locator(buttons+'[data-row="'+n+'"]');
  const preview=page.locator("#preview");
  const check=async(n,lang=language)=>{
    await page.waitForURL(url+"#"+lang+"/"+n);
    // A hash update can precede its handler, especially when the row stays selected.
    await page.locator('html[lang|="'+lang+'"] '+buttons+'[data-row="'+n+'"][aria-current="true"]').waitFor();
    assert.equal(await page.locator(buttons+'[aria-current="true"]').count(),1);
    assert.equal((await page.locator("html").getAttribute("lang")).split("-")[0],lang);
    assert.equal(await page.locator("#paperTitle").innerText(),lang==="zh"?"原文":"Printed page");
    assert.equal(await page.locator("#language").innerText(),lang==="zh"?"English":"中文");
    const row=rows[n-1];
    assert.deepEqual((await page.locator("#targets code").allInnerTexts()).sort(),[...row.targets].sort());
    assert.ok((await page.locator("#coverage").innerText()).includes(row.covered+"/2"),"coverage on row "+n);
    assert.equal(await page.locator('#targets a,a[href*="doi.org"],input[type=file]').count(),0);
    assert.ok((await page.locator("#digest").textContent()).includes(digest));
    const img=preview.locator("img");
    await img.waitFor();
    await img.evaluate(el=>el.decode());
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"overflow at "+width);
  };
  await check(2);
  assert.equal(await page.locator(buttons).count(),rows.length);
  const overlay=page.locator("#overlay"),mode=page.locator("#pageMode");
  assert.equal(await overlay.getAttribute("aria-pressed"),"true");
  const pixels=()=>preview.screenshot({animations:"disabled"});
  const marked=await pixels();
  await overlay.click();
  assert.equal(await overlay.getAttribute("aria-pressed"),"false");
  assert.ok(!(await pixels()).equals(marked),"overlay must change the visible marks");
  await overlay.click();
  await mode.click();
  await check(2);
  assert.ok(!(await pixels()).equals(marked),"whole page must differ from the crop");
  await mode.click();
  const change=page.locator("#language");
  await change.click();
  await check(2,language==="en"?"zh":"en");
  await change.click();
  await check(2);
  for(const n of [1,2,3,4,5]){
    await at(n).click();
    await check(n);
  }
  await page.goBack();
  await check(4);
  await page.goForward();
  await check(5);
  await at(2).click();
  await check(2);
  await at(2).focus();
  await page.keyboard.press("ArrowRight");
  await check(3);
  await page.keyboard.press("ArrowLeft");
  await check(2);
}

async function main(){
  const browser=await chromium.launch({channel});
  try{
    const context=await browser.newContext({offline:true});
    const problems=[];
    context.setDefaultTimeout(12000);
    await context.route(/^https?:/i,route=>{
      problems.push(route.request().url());
      return route.abort();
    });
    const page=await context.newPage();
    page.on("pageerror",error=>problems.push(error.message));
    page.on("console",msg=>{if(msg.type()==="error")problems.push(msg.text())});
    const rows=await original(page);
    console.log("Original PDF in the offline reader",digest);
    await demo(page,"en",1440,rows);
    await demo(page,"zh",360,rows);
    assert.deepEqual(problems,[]);
    console.log("DOI exercise OK at 1440 and 360 px. Both languages, five rows, history and keyboard.");
  }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1});
