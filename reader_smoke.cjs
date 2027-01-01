"use strict";
// Optional Playwright run with a synthetic PDF. No author lookups or downloads from a server.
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
   if(!local&&r.request().url().startsWith(base)&&r.request().method()==="GET")return r.continue();
   net.push(r.request().url());return r.abort()
  });
  const page=await context.newPage();
  page.setDefaultTimeout(16000);
  page.on("pageerror",e=>{errors.push(e.stack);console.error(e.stack)});
  page.on("dialog",async d=>d.accept());
  const click=selector=>page.locator(selector).click();
  const file=(selector,buffer,name="sample.pdf")=>page.setInputFiles(selector,{name,mimeType:"application/pdf",buffer});
  const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"Horizontal overflow at "+page.url());
  const json=async selector=>{
   const [result]=await Promise.all([page.waitForEvent("download"),click(selector)]);
   return JSON.parse(fs.readFileSync(await result.path(),"utf8"))
  };
  const snapshot=async name=>{
   if(process.env.BYLINE_QA_DIR)await page.locator("#reader56").screenshot({path:path.join(process.env.BYLINE_QA_DIR,name+".png")})
  };
  await page.goto(base+"#people");
  assert.equal(await page.evaluate(()=>typeof globalThis.BylinePdfAssets),"undefined");
  const updates=page.locator("#localSources");
  await updates.locator("summary").click();
  await updates.locator("input[type=file]").setInputFiles(path.join(__dirname,"evidence","updates.csv"));
  await updates.getByText(/SHA-256 [a-f0-9]{64}/).waitFor();
  await updates.getByLabel("原论文 DOI").fill("10.1234/example");
  await updates.getByText("查本地索引",{exact:true}).click();
  await updates.getByText(/恢复 · #4/).waitFor();
  assert.equal(await updates.locator("a[href^='https://doi.org/']").count(),3);
  await updates.getByText("清除索引",{exact:true}).click();
  assert.equal(await updates.locator("a[href^='https://doi.org/']").count(),0);
  await updates.locator("summary").click();
  await click("#readDemo");await page.waitForSelector(".readPage button");
  for(const n of [5,6,7])await click('.readPage button[title^="L'+n+' · "]');
  assert.equal(await page.inputValue("#readNames"),"Ada Demo\nBo Example\nCy Fixture");
  await click('.readPage button[title^="L6 · "]');
  assert.equal(await page.inputValue("#readNames"),"Ada Demo\nCy Fixture");
  await click("#readUndo");
  for(const n of [6,7])await click('.readPage button[title^="L'+n+' · "]');
  assert.equal(await page.locator('.readPage button[aria-pressed="true"]').count(),3);
  await fit();await snapshot("byline-reader");
  await click("#readProof");await page.waitForSelector("#proofPNG");
  const sample=await json("#proofJSON");
  assert.equal(sample.demo,true);
  assert.deepEqual(sample.facts.authors.map(a=>a.roles),[["equal"],["equal"],["corresponding"]]);
  assert.deepEqual(sample.facts.items.map(x=>[x.authorLine,x.line]),[[5,23],[6,23],[7,24]]);
  assert.match(sample.facts.pdf.engine,/^PDF\.js /);
  await click("#proofClear");await click("#people");await click("#readClear");
  assert.equal(await page.locator(".readPage button").count(),0);
  assert.equal(await page.inputValue("#readNames"),"");
  const fixture=await context.newPage();
  await fixture.setContent('<!doctype html><meta charset=utf-8><style>body{font:18px Arial, sans-serif;margin:40px}section{break-before:page}</style><h1>Fictional paper</h1><p>Ada Demo * </p><p>Bo Example *</p><p>Cy Fixture</p><p>* Ada Demo and Bo Example contributed equally.</p><p>Corresponding author: Cy Fixture</p><p>Test paragraph [1].</p><section>Second page</section><p>References</p><p>[1] Example. Test source. 2012. 10.0000/fold</p>');
  const pdf=await fixture.pdf({format:"A4"});
  await fixture.setContent('<p>References</p><p>[1] 10.1234/page-</p><p style="break-before:page">2024</p><p>[2] 10.1234/other</p>');
  const pageSplit=await fixture.pdf({format:"A4"});
  await fixture.setContent('<p>References</p><p>[1] 10.1234/repeat.</p><p>2024</p>'+
    '<p style="break-before:page">[1] 10.1234/repeat.</p><p>2024</p>');
  const repeated=await fixture.pdf({format:"A4"});
  // One link rectangle per page. The last covers the whole page.
  const rectangles=[["wrapped",162,44,32,180],["gap",183,2,32,180],["page",0,360,0,520]];
  await fixture.setContent('<style>@page{margin:0}body{margin:0;font:16px/22px monospace}'+
    'section{position:relative;height:360px;padding-left:32px}p{margin:0;padding-top:140px}a{position:absolute}</style>'+
    rectangles.map(([key,y,h,x,w],i)=>
      '<section><p>References<br>['+(i+1)+'] 10.5555/'+key+'.<br>2024</p>'+
      '<a href="https://doi.org/10.5555/'+key+'.2024" style="top:'+y+'px;height:'+h+'px;left:'+x+'px;width:'+w+'px"></a></section>'
    ).join(""));
  const wrapped=await fixture.pdf({width:"520px",height:"360px"});
  const digest=createHash("sha256").update(pdf).digest("hex");
  await fixture.close();
  await file("#readFile",pdf);
  await page.waitForSelector(".readPage button");
  assert.match(await page.innerText(".readHead"),/1 \/ 2/);
  assert(await page.locator(".readPage button").count()>=7);
  assert.equal(await page.locator('.readPage button[title*="Second page"]').count(),0);
  await click("#language53");await page.setViewportSize({width:360,height:840});await fit();
  assert.equal(await page.innerText("#readOpen"),"Open PDF");
  await click("#language53");await page.setViewportSize({width:1120,height:990});
  await fit();await snapshot("multi-reader");
  await click("#readTocvFile");
  await page.waitForFunction(()=>document.querySelector("#cvText").value.includes("Second page"));
  assert((await page.textContent("#cvFileInfo")).includes(digest));
  assert.equal(await page.inputValue("#pdfMode56"),"browser");
  await click("#people");await click("#readToparaAFile");
  await page.waitForFunction(()=>document.querySelector("#paraAText").value.includes("Second page"));
  assert(await page.locator("#paraAText").evaluate(x=>x.readOnly));
  await click("#people");await click("#readTociteMapFile");
  await page.waitForSelector("#citeMapJSON");
  assert((await page.inputValue("#citeMapText")).includes("Test paragraph"));
  await click("#people");await click("#readTorefFile");
  await page.waitForFunction(()=>[...document.querySelectorAll("#refRows input")].some(x=>x.value.includes("10.0000/fold")));
  if(local)assert(await page.isDisabled("#refRun"));
  // Inspect editable fields as well as the preview. A truncated prefix can
  // pass DOI validation by itself even if the original break is ambiguous.
  const refs=async text=>{
    await page.fill("#refPaste",text);await click("#refParse");
    return page.locator('#refRows input[name="doi"]').evaluateAll(xs=>xs.map(x=>x.value))
  };
  const broken="https://doi.org/10.1234/j.\n2024";
  assert.deepEqual(await refs('References\n[1] Study (2018). "Clock". '+broken+"\n[2] 10.1234/next"),["","10.1234/next"]);
  assert.ok((await page.locator("#refRows .refSource").first().innerText()).includes(broken));
  assert.equal(await page.locator('#refRows input[name="title"]').first().inputValue(),"Clock");
  assert.equal(await page.locator('#refRows input[name="year"]').first().inputValue(),"2018");
  assert.doesNotMatch(await page.innerText("#refPreview"),/10\.1234\/j/);
  await page.check("#refTitles");
  assert.doesNotMatch(await page.innerText("#refPreview"),/10\.1234\/j|Clock/);
  await page.locator('#refRows input[name="doi"]').first().fill("10.1234/j.2024");
  assert.match(await page.innerText("#refPreview"),/10\.1234\/j\.2024/);
  assert.equal(await page.isChecked("#refTitles"),false);
  for(const gap of ["\n\n","\f"]){
    assert.deepEqual(await refs("[1] 10.1234/part-"+gap+"2024"),[""]);
    assert.equal(await page.locator('#refRows input[name="year"]').first().inputValue(),"");
  }
  assert.deepEqual(await refs("10.1234/part-\n2024"),["10.1234/part-2024"]);
  assert.deepEqual(await refs("10.1234/j.\tTitle\tName\t2024"),["10.1234/j."]);
  await file("#refFile",pageSplit);
  await page.waitForFunction(()=>document.querySelector("#refRows").textContent.includes("10.1234/other"));
  assert.deepEqual(await page.locator('#refRows input[name="doi"]').evaluateAll(xs=>xs.map(x=>x.value)),["","10.1234/other"]);
  const anchors=page.locator("#refRows .refOrigin");
  assert.equal(await anchors.count(),2,"a held fragment across a page break needs both pages");
  assert.match(await anchors.nth(0).innerText(),/Page 1\b/);
  assert.match(await anchors.nth(1).innerText(),/Page 2\b/);
  await file("#refFile",repeated);
  await page.waitForFunction(()=>document.querySelector("#refRows").textContent.includes("10.1234/repeat"));
  assert.equal(await anchors.count(),2);
  const previewBefore=await page.innerText("#refPreview");
  // Finish the first image after another reference has already opened.
  await page.evaluate(()=>{
    const decode=HTMLImageElement.prototype.decode;
    HTMLImageElement.prototype.decode=async function(){
      HTMLImageElement.prototype.decode=decode;
      await decode.call(this);
      await new Promise(resolve=>{window.releaseFirst=resolve})
    }
  });
  await anchors.first().click();
  await page.waitForFunction(()=>window.releaseFirst);
  await page.keyboard.press("Escape");
  await page.waitForSelector("#refSheet",{state:"detached"});
  const size=page.viewportSize();
  await page.setViewportSize({width:360,height:740});
  for(const i of [1,0]){
    await anchors.nth(i).click();
    await page.waitForSelector("#refSheet[open] canvas");
    if(i===1){
      await page.evaluate(()=>window.releaseFirst());
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      const buttons=page.locator("#refSheet button");
      const full=await buttons.filter({hasText:"Full page"}).boundingBox();
      const hide=await buttons.filter({hasText:"Hide marks"}).boundingBox();
      assert.ok(Math.abs(full.y-hide.y)<=2,"keep both toggles on the same line at 360px");
      if(process.env.BYLINE_QA_DIR)await page.locator("#refSheet").screenshot({path:path.join(process.env.BYLINE_QA_DIR,"source-mobile.png")})
    }
    assert.equal(await page.locator("#refSheet canvas").count(),1);
    assert.ok(await page.locator("#refSheet").evaluate(s=>s.scrollWidth<=s.clientWidth));
    const source=await page.innerText("#refSheet");
    assert.match(source,new RegExp("Page "+(i+1)+"\\b"));
    assert.ok(source.includes(createHash("sha256").update(repeated).digest("hex")));
    assert.match(source,/2 lines/);
    const canvas=page.locator("#refSheet canvas");
    assert.ok(await canvas.evaluate(c=>c.clientWidth>=c.width),"read detail without shrinking the glyphs");
    const crop=await canvas.evaluate(c=>c.height);
    await page.locator("#refSheet button").filter({hasText:"Full page"}).click();
    assert.ok(await canvas.evaluate(c=>c.height)>crop);
    await page.locator("#refSheet button").filter({hasText:"Hide marks"}).click();
    await page.locator("#refSheet button").filter({hasText:"Show marks"}).waitFor();
    await page.keyboard.press("Escape");
    await page.waitForSelector("#refSheet canvas",{state:"detached"});
    await page.setViewportSize(size);
  }
  assert.equal(await page.innerText("#refPreview"),previewBefore);
  await page.click("#refClear");
  assert.equal(await anchors.count(),0);
  await page.evaluate(()=>{
    const extract=window.extractText50;
    window.extractText50=async f=>{
      window.extractText50=extract;
      return {...await extract(f),sha256:"0".repeat(64)}
    }
  });
  await file("#refFile",repeated);
  await anchors.first().click();
  await page.locator("#refSheet").getByText(/File or page changed/).waitFor();
  assert.equal(await page.locator("#refSheet canvas").count(),0);
  await page.keyboard.press("Escape");
  await page.click("#refClear");
  await file("#refFile",fs.readFileSync(path.join(__dirname,"evidence","printed-pages.pdf")));
  await anchors.nth(1).waitFor();
  assert.deepEqual(await anchors.allTextContents(),["查看第 1 页 / Page 1","查看第 2 页 / Page 2"]);
  await anchors.nth(1).click();
  await page.waitForSelector("#refSheet canvas");
  await page.getByRole("button",{name:/Full page/}).click();
  if(process.env.BYLINE_QA_DIR)await page.locator("#refSheet").screenshot({path:path.join(process.env.BYLINE_QA_DIR,"printed.png")});
  await page.keyboard.press("Escape");
  await page.click("#refClear");
  await file("#refFile",fs.readFileSync(path.join(__dirname,"evidence","doi-destinations.pdf")));
  await anchors.first().waitFor();
  const targets=[
    ["10.5555/split.2024",2],
    ["10.5555/print.2026",2], // The paper prints 2025.
    [null,0,/Multiple DOI targets/],
    [null,0,/No readable DOI link/],
    ["10.5555/footer",1] // The next digit is the physical page number.
  ];
  assert.equal(await anchors.count(),targets.length);
  const form=async()=>page.evaluate(()=>({
    fields:Array.from(document.querySelectorAll("#refRows input"),el=>el.value),
    preview:document.querySelector("#refPreview").innerText,
    report:document.querySelector("#refReport").innerText
  }));
  const untouched=await form();
  assert.deepEqual(await page.locator('#refRows input[name="doi"]').evaluateAll(xs=>xs.map(x=>x.value)),targets.map(()=>""));
  assert.match(await page.locator("#refRows .refSource").nth(1).innerText(),/10\.5555\/print\.\s+2025/);
  for(const [i,[destination,covered,reason]] of targets.entries()){
    await anchors.nth(i).click();
    const sheet=page.locator("#refSheet[open]");
    await sheet.locator("canvas").waitFor();
    const evidence=sheet.locator(".refTarget");
    assert.equal(await evidence.count(),1,"Missing DOI evidence on row "+(i+1));
    assert.equal(await sheet.locator("a").count(),0);
    assert.deepEqual(await evidence.locator("code").allTextContents(),destination?[destination]:[]);
    if(destination){
      assert.equal(await evidence.getAttribute("data-covered"),String(covered));
      assert.ok((await evidence.innerText()).includes(covered+"/2"));
    }else assert.match(await evidence.innerText(),reason);
    if(process.env.BYLINE_QA_DIR&&i===1)await sheet.screenshot({path:path.join(process.env.BYLINE_QA_DIR,"doi-target.png")});
    await page.keyboard.press("Escape");
    await sheet.waitFor({state:"detached"});
    assert.deepEqual(await form(),untouched,"Inspecting a destination changed row "+(i+1));
  }
  await page.click("#refClear");
  await file("#refFile",wrapped);
  await anchors.first().waitFor();
  assert.equal(await anchors.count(),rectangles.length);
  const beforeWrapped=await form();
  for(const [i,[key]] of rectangles.entries()){
    await anchors.nth(i).click();
    const sheet=page.locator("#refSheet[open]");
    await sheet.locator("canvas").waitFor();
    assert.match(await sheet.innerText(),/2 lines marked/);
    const evidence=sheet.locator(".refTarget");
    assert.equal(await evidence.count(),1);
    assert.deepEqual(await evidence.locator("code").allTextContents(),
      key==="wrapped"?["10.5555/wrapped.2024"]:[],key+" link rectangle");
    if(key==="wrapped")assert.match(await evidence.innerText(),/2\/2/);
    await page.keyboard.press("Escape");
    await sheet.waitFor({state:"detached"});
    assert.deepEqual(await form(),beforeWrapped,"Inspecting the "+key+" link changed a field");
  }
  await page.click("#refClear");
  await click("#people");await click("#readTofigAFiles");
  await page.waitForFunction(()=>document.querySelector("#figAList").options.length&&document.querySelector("#figurePanel").innerText.includes("PDF.js"));
  await page.fill("#figBPages","2");await file("#figBFiles",pdf);
  await page.waitForFunction(()=>document.querySelector("#figBList").options.length>0);
  await click("#proofTab");await file("#proofPDF",pdf);
  await page.waitForFunction(d=>document.querySelector("#proofPanel").textContent.includes(d),digest);
  await page.fill("#proofNames","Ada Demo\nBo Example\nCy Fixture");
  await click("#proofRun");await page.waitForSelector("#proofPNG");
  const own=await json("#proofJSON");
  assert.equal(own.demo,false);assert.equal(own.facts.pdf.sha256,digest);
  assert.deepEqual(own.facts.authors.map(a=>a.roles),[["equal"],["equal"],["corresponding"]]);
  await click("#people");await click("#readClear");
  await file("#readFile",Buffer.from("bad"));
  await page.waitForFunction(()=>document.querySelector("#readStatus").textContent.includes("PDF header"));
  assert.equal(await page.locator(".readPage button").count(),0);
  assert.deepEqual(net,[]);assert.deepEqual(errors,[]);
  console.log(local?"offline file":"loopback browser mode","byline, CV, text, citations, references and figures OK")
 }finally{await browser.close()}
}
smoke().catch(e=>{console.error(e);process.exitCode=1});
