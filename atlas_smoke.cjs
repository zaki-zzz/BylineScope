"use strict";
// Registry metadata only. Block all external requests and author APIs.
const {chromium}=require("playwright-core"),assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url"),path=require("node:path"),fs=require("node:fs");
const {createHash}=require("node:crypto");
const channel=process.env.BYLINE_BROWSER||(process.platform==="win32"?"msedge":"chrome");
const base=process.argv[2]||pathToFileURL(path.join(__dirname,"index.html")).href;
const local=base.startsWith("file:");
if(!local&&!/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base))throw Error("Expected a loopback URL");
async function smoke(){
 const browser=await chromium.launch({channel});
 try{
  const context=await browser.newContext({viewport:{width:1120,height:990},offline:local});
  const errors=[],net=[];
  await context.route(/^https?:/i,r=>{
   if(!local&&r.request().url().startsWith(base)&&!r.request().url().startsWith(base+"api/")&&r.request().method()==="GET")return r.continue();
   net.push(r.request().url());return r.abort()
  });
  const page=await context.newPage();
  page.setDefaultTimeout(35000);
  page.on("pageerror",e=>{errors.push(e.stack);console.error(e.stack)});
  page.on("dialog",async d=>d.accept());
  const click=selector=>page.locator(selector).click();
  const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Horizontal overflow at "+page.url());
  const json=async selector=>{
   const [result]=await Promise.all([page.waitForEvent("download"),click(selector)]);
   return JSON.parse(fs.readFileSync(await result.path(),"utf8"))
  };
  const status=expr=>page.waitForFunction(s=>document.querySelector("#atlasStatus").textContent.includes(s),expr);
  const card=id=>'#atlasRows [data-org="'+id+'"]';
  const waitFor=id=>page.locator(card(id)).waitFor({state:"visible"});
  const query=async t=>{await page.fill("#atlasQ",t);await click("#atlasGo")};
  const pick=async t=>page.locator(".atlasChips button").getByText(t,{exact:true}).click();
  const details=async id=>{
   await waitFor(id);await click(card(id)+" .atlasLink");
   await page.locator('#atlasDetail [data-bookmark="'+id+'"]').waitFor()
  };
  const snapshot=async name=>{
   if(!process.env.BYLINE_QA_DIR)return;
   await page.evaluate(()=>document.querySelector("#atlas57").scrollIntoView());
   if(name==="byline-atlas"){
    await page.locator("#atlas57").screenshot({path:path.join(process.env.BYLINE_QA_DIR,name+".png")})
   }else await page.screenshot({path:path.join(process.env.BYLINE_QA_DIR,name+".png")})
  };
  const assets=[];page.on("request",r=>{if(/atlas_(labels|data)\.min\.js/.test(r.url()))assets.push(r.url())});
  await page.goto(base+"#people");assert.equal(assets.length,0);
  const start=Date.now();await click("#byLab");await status("149,903");
  assert.equal(assets.length,2);console.log("Index ready in",Date.now()-start,"ms");
  assert.equal(await page.locator("#atlasRows article").count(),12);
  assert.equal(await page.locator("#atlasCountry option").count(),230);
  assert.equal(await page.locator("#reader56").isVisible(),false);
  await fit();await click("#atlasNext");await status("13–24");await click("#atlasPrev");await status("1–12");
  await pick("中国");await status("8,946");
  assert.equal(await page.locator("#atlasRegion option").count(),35);
  for(const [zone,term,id] of [["中国香港","香港大学","02zhqgq86"],["中国澳门","澳门大学","01r4q9n85"],["中国台湾","台湾大学","05bqach95"]]){
   await pick(zone);await query(term);await waitFor(id);
   assert.equal(await page.inputValue("#atlasRegion"),zone)
  }
  await pick("微软亚洲研究院");await details("0300m5276");await fit();
  assert.match(await page.innerText("#atlasDetail"),/Wikidata/);
  await snapshot("byline-atlas");
  assert.equal(await page.locator("#atlasRows").isVisible(),false);
  assert.equal(await page.locator("#atlasDetail .atlasActions button").count(),local?1:2);
  await click("#atlasDetail [data-bookmark]");
  await query("The University of Hong Kong");await waitFor("02zhqgq86");
  await click(card("02zhqgq86")+" [data-bookmark]");
  await click("#language53");assert.equal(await page.innerText("#byLab"),"Global institutions");
  const data=await json("#atlasListJSON");
  assert.deepEqual(data.items.map(x=>x.id),["0300m5276","02zhqgq86"]);
  assert.equal(data.source.version,"v2.17");
  const [csv]=await Promise.all([page.waitForEvent("download"),click("#atlasListCSV")]);
  assert.match(fs.readFileSync(await csv.path(),"utf8"),/https:\/\/ror.org\/0300m5276/);
  await pick("Inria");await details("02kvxyf05");await fit();
  assert.match(await page.innerText("#atlasDetail"),/Children · 46/);
  await page.locator("#atlasDetail").getByText("Next",{exact:true}).click();
  await page.getByText("11–20 / 46",{exact:true}).waitFor();
  await page.locator(".atlasTree>div:last-child .atlasLink").first().click();
  await page.waitForFunction(()=>!document.querySelector('#atlasDetail [data-bookmark="02kvxyf05"]'));
  await page.locator(".atlasTree>div:first-child .atlasLink").first().waitFor();
  await page.setViewportSize({width:360,height:800});await fit();await snapshot("atlas-narrow");
  await click("#atlasSleep");await status("unloaded");
  assert.equal(await page.locator("#atlasSaved tbody tr").count(),2);
  await click("#atlasClear");await status("149,903");await fit();
  await click("#atlasListClear");await click("#byName");
  assert.equal(await page.locator("#reader56").isVisible(),true);
  await page.goto(base+"#institutions");await status("149,903");
  assert.equal(await page.locator("#atlasSaved").isVisible(),false);
  assert.deepEqual(net,[]);assert.deepEqual(errors,[]);
  console.log(local?"offline file":"loopback browser mode","global search, relationships, export and reload OK")
 }finally{await browser.close()}
}
smoke().catch(e=>{console.error(e);process.exitCode=1});
