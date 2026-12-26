"use strict";
// Synthetic attachments only. Block all external requests and author APIs.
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
  page.setDefaultTimeout(13500);
  page.on("pageerror",e=>{errors.push(e.stack);console.error(e.stack)});
  page.on("dialog",async d=>d.accept());
  const click=selector=>page.locator(selector).click();
  const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Horizontal overflow at "+page.url());
  const json=async selector=>{
   const [result]=await Promise.all([page.waitForEvent("download"),click(selector)]);
   return JSON.parse(fs.readFileSync(await result.path(),"utf8"))
  };
  const download=async selector=>{
   const [d]=await Promise.all([page.waitForEvent("download"),click(selector)]);
   return fs.readFileSync(await d.path())
  };
  const upload=async(selector,obj,name="review.json")=>{
   const buffer=Buffer.isBuffer(obj)?obj:Buffer.from(JSON.stringify(obj));
   await page.setInputFiles(selector,{name,buffer,mimeType:name.endsWith(".zip")?"application/zip":"application/json"})
  };
  const status=(word,id="#rvStatus")=>page.locator(id).getByText(word,{exact:false}).or(page.locator(id).filter({hasText:word})).first().waitFor();
  const snapshot=async (name,selector)=>{
   if(process.env.BYLINE_QA_DIR)await page.locator(selector).screenshot({path:path.join(process.env.BYLINE_QA_DIR,name+".png")})
  };
  const jump=i=>click('#rvCollection [data-pos="'+i+'"]');
  await page.goto(base+"#bundle");await click("#receiveOpen");await click("#rvDemo");
  await page.locator("#rvExampleZip").waitFor();await fit();
  assert.equal(await page.locator("#bagExport").isVisible(),false);
  const archive=await download("#rvExampleZip"),sha=createHash("sha256").update(archive).digest("hex");
  assert(!((await page.innerText("#receive58")).includes("Weights are missing")));
  assert.equal(await page.inputValue("#rvState"),"pending");
  await page.selectOption("#rvState","excluded");await click("#rvSave");await status("填写复核依据");
  await page.fill("#rvNote","等权均值是 4.0。见附录 A，表中使用加权结果。");
  await jump(1);await page.selectOption("#rvState","confirmed");await page.fill("#rvNote","2 × 0.30 + 6 × 0.70 = 4.8");
  await page.fill("#rvSummary","两处数字采用了不同的权重。");
  await page.locator("#rvSummary").blur();
  await snapshot("byline-receive","#receive58");
  const sheet=await json("#rvSave");
  assert.equal(sheet.bag_sha256,sha);assert.equal(sheet.items[0].status,"excluded");
  assert(!JSON.stringify(sheet).includes("Glider"));
  await click("#rvCompare");
  assert.equal(await page.locator('#rvComparison [data-state="different"]').count(),1);
  assert.equal(await page.locator('#rvComparison [data-state="same"]').count(),1);
  assert.match((await download("#rvReport")).toString(),/Weights are missing/);
  await click("#rvTask summary");
  await click("#rvDemoTask");await page.locator(".rvQuote").nth(1).waitFor();
  assert.match(await page.innerText("#rvQuotes"),/预设示例/);
  await click("#rvCheck");assert.match(await page.innerText("#rvQuotes"),/预设示例/);
  await page.locator("#rvPreview").selectText();await click("#rvUse");
  assert.match(await page.inputValue("#rvText"),/weight 0.70/);
  await page.fill("#rvQuestion","What weights appear in run A?");
  await click("#rvPrepare");const task=await json("#rvSaveTask");
  assert.equal(task.lines[1].n,2);assert(!JSON.stringify(task).includes(sha));
  const response={ticket:task.ticket,observations:[{line:2,quote:"weight 0.95",comment:"Test explanation"}]};
  await page.fill("#rvReply",JSON.stringify(response));await click("#rvCheck");
  await status("引句与指定行不一致","#rvTaskStatus");assert.equal(await page.locator(".rvQuote").count(),0);
  response.observations[0].quote="weight 0.30";
  await upload("#rvReplyFile",response);await page.locator(".rvQuote").waitFor();
  await click(".rvQuote button");assert.match(await page.inputValue("#rvNote"),/Test explanation/);
  assert.equal(await page.inputValue("#rvState"),"confirmed");
  assert.equal(await page.locator("#rvReport").count(),0);
  await click("#language53");await page.setViewportSize({width:360,height:880});await fit();
  await snapshot("task-narrow","#rvTask");
  assert.match(await page.inputValue("#rvQuestion"),/weights/);
  await click("#rvClose");
  const damaged=Buffer.from(archive);damaged[80]^=1;
  await upload("#rvZip",damaged,"broken.zip");await click("#rvCheckZip");
  await page.locator("#rvStatus.rvError").waitFor();assert.equal(await page.locator("#rvState").count(),0);
  await upload("#rvZip",archive,"demo.zip");await page.fill("#rvDigest","0".repeat(64));await click("#rvCheckZip");
  await status("external digest differs");
  await page.fill("#rvDigest",sha+"  file.zip");await click("#rvCheckZip");await page.locator("#rvMine").waitFor();
  assert.match(await page.innerText(".rvChecked"),/Receipt and internal/);
  await upload("#rvMineFile",{...sheet,bag_sha256:"b".repeat(64)});await status("another ZIP");
  assert.equal(await page.inputValue("#rvState"),"pending");
  await upload("#rvMineFile",sheet);await status("restored");
  assert.equal(await page.inputValue("#rvState"),"excluded");
  assert.deepEqual(await json("#rvSave"),sheet);
  const second=structuredClone(sheet);
  second.items[0].status="pending";second.items[0].note="";
  second.items[1].status="uncertain";second.items[1].note="Check units";
  await upload("#rvOtherFile",second);await page.locator("#rvReport").waitFor();
  assert.equal(await page.locator('#rvComparison [data-state="different"]').count(),1);
  assert.equal(await page.locator('#rvComparison [data-state="pending"]').count(),1);
  const report=(await download("#rvReport")).toString();
  assert.match(report,/Check units/);assert(report.includes(sha));assert(report.includes("Calculation as recorded"));
  await fit();await jump(1);await click("#rvTask summary");await upload("#rvTaskFile",task);
  await page.locator("#rvSaveTask").waitFor();assert.deepEqual(await json("#rvSaveTask"),task);
  await upload("#rvReplyFile",response);await page.locator(".rvQuote").waitFor();
  await click("#rvClose");await click("#rvBack");await click("#bagDemo");
  const fromEditor=await download("#bagExport");
  await click("#receiveOpen");await upload("#rvZip",fromEditor,"generated.zip");await click("#rvCheckZip");
  await page.locator("#rvState").waitFor();assert.match(await page.inputValue("#rvPreview"),/Glider/);
  await page.reload();await page.locator("#rvZip").waitFor();
  assert.deepEqual(net,[]);assert.deepEqual(errors,[]);
  console.log(local?"offline file":"loopback browser","ZIP, receipt, blind notes, peer comparison, quote handoff and reload OK")
 }finally{await browser.close()}
}
smoke().catch(e=>{console.error(e);process.exitCode=1});
