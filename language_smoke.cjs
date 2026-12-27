"use strict";
// Test the UI, without sending any bibliographic data outside this machine.
const {chromium}=require("playwright-core"),assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url"),path=require("node:path");
const channel=process.env.BYLINE_BROWSER||(process.platform==="win32"?"msedge":"chrome");
const base=process.argv[2]||pathToFileURL(path.join(__dirname,"index.html")).href;
const offline=base.startsWith("file:");
if(!offline&&!/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base))throw Error("Expected loopback");

async function main(){
 const b=await chromium.launch({channel});
 try{
  const p=await b.newPage({offline,viewport:{width:390,height:800}});
  p.setDefaultTimeout(8000);
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  await p.route(/^https?:/,r=>{
   if(!offline&&r.request().url().startsWith(base))return r.continue();
   errors.push(r.request().url());return r.abort();
  });
  await p.goto(base);
  const click=id=>p.locator("#"+id).click();
  for(const width of [390,1280]){
   await p.setViewportSize({width,height:800});
   await click("language53");
   assert.equal(await p.getAttribute("html","lang"),"en");
   for(const id of ["people","proofTab","paperTab","versionsTab","batchTab","cvTab","referenceTab","artifactTab",
                     "figureTab","metricTab","citeMapTab","parallelTab","bundleTab"]){
    await click(id);
    const check=await p.evaluate(()=>{
     const visible=el=>el.getClientRects().length&&!el.closest("[hidden]");
     const labels=[...document.querySelectorAll("main :is(input,textarea,select,button,[aria-label],option)")].
       filter(el=>visible(el.closest("select")||el)).
       flatMap(el=>[el.placeholder,el.getAttribute("aria-label"),el.title,el.tagName==="OPTION"?el.textContent:""]);
     return {chinese:[...document.querySelector("main").innerText.split("\n"),...labels].filter(x=>x&&/[\u3400-\u9fff]/.test(x)),
       overflow:document.documentElement.scrollWidth-innerWidth};
    });
    assert.deepEqual(check.chinese,[],id+" · "+check.chinese.join(" / "));
    assert.ok(check.overflow<=1,id+" overflow "+check.overflow);
   }
   await click("cvTab");
   assert.deepEqual(await p.locator(".cvSetup h2").allTextContents(),["Choose a reference catalog","Import CV publications"]);
   await p.fill("#cvText","待核查\n导出 JSON\nAlice 王");
   await click("cvRun");
   assert.match(await p.innerText("#cvStatus"),/catalog JSON/);
   await click("language53");
   assert.equal(await p.getAttribute("html","lang"),"zh-CN");
   assert.equal(await p.inputValue("#cvText"),"待核查\n导出 JSON\nAlice 王");
   assert.match(await p.innerText("#cvStatus"),/请先读取/);
   await click("cvClear");
  }
  await click("language53");
  await click("cvDemo");
  assert.equal(await p.innerText("#cvJSON"),"Export JSON");
  const note=p.locator("#cvReport article input").first();
  await note.fill("有差异");
  const choice=p.locator("#cvReport article select").first();
  await choice.selectOption({label:"Unresolved"});
  assert.equal(await choice.inputValue(),"存疑");
  await click("language53");
  assert.equal(await choice.inputValue(),"存疑");
  assert.equal(await note.inputValue(),"有差异");
  await click("language53");
  await click("cvClear");
  assert.equal(await p.innerText("#cvSource"),"No catalog selected");
  await click("paperTab");
  assert.match(await p.innerText("#sourceHint"),offline?/start.cmd.*sh start.sh/:/Crossref/);
  await click("people");
  if(offline){
   await p.fill("#name","测试");
   await p.locator("#search button").click();
   assert.match(await p.innerText("#status"),/start.cmd.*sh start.sh/);
  }
  await click("byLab");
  await p.waitForSelector("#atlasRows article");
  assert.match(await p.innerText("#atlasGo"),/Search/);
  const labs=p.locator("#liveLabs");
  await labs.locator("summary").click();
  const region=labs.locator("select").first(),kind=labs.locator("select").last();
  await region.selectOption("HK");
  await kind.selectOption("company");
  await labs.locator("input").fill("机构关键词");
  for(const lang of ["en","zh-CN","en"]){
   if(await p.getAttribute("html","lang")!==lang)await click("language53");
   assert.equal(await region.inputValue(),"HK");
   assert.equal(await kind.inputValue(),"company");
   assert.equal(await labs.locator("input").inputValue(),"机构关键词");
   assert.equal(await region.locator("option:checked").innerText(),lang==="en"?"Hong Kong, China":"中国香港");
   assert.equal(await kind.locator("option:checked").innerText(),lang==="en"?"Company":"企业");
   if(lang==="en"){
    assert.doesNotMatch(await labs.innerText(),/[一-鿿]/);
    assert.doesNotMatch(await labs.locator("input").getAttribute("placeholder"),/[一-鿿]/);
    for(const field of await labs.locator("input,select").all())assert.doesNotMatch(await field.getAttribute("aria-label"),/[一-鿿]/);
   }
  }
  await click("bundleTab");
  await click("receiveOpen");
  await p.waitForSelector("#rvDemo");
  assert.doesNotMatch(await p.innerText("#rvDemo"),/[\u3400-\u9fff]/);
  assert.deepEqual(errors,[]);
  console.log("English controls, language round trips and local input preservation OK",offline?"file":"loopback");
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
