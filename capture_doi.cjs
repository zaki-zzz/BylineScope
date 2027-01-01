"use strict";
// Rebuild the static exercise from the single bundled synthetic PDF.
const {chromium}=require("playwright-core");
const {createHash}=require("node:crypto");
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),{pathToFileURL}=require("node:url");
const file=name=>path.join(__dirname,name);
async function capture(){
 const browser=await chromium.launch({channel:process.env.BYLINE_BROWSER||(process.platform==="win32"?"msedge":"chrome")});
 try{
  const page=await browser.newPage({offline:true});
  const unexpected=[];
  page.on("request",r=>{if(/^https?:/i.test(r.url()))unexpected.push(r.url())});
  page.on("pageerror",e=>unexpected.push(e.message));
  await page.goto(pathToFileURL(file("index.html")).href+"#references");
  const pdf=fs.readFileSync(file("evidence/doi-destinations.pdf"));
  const record=await page.evaluate(async encoded=>{
   const raw=Uint8Array.from(atob(encoded),s=>s.charCodeAt(0));
   const sheet=await BrowserPdf.raster(new File([raw],"sample.pdf",{type:"application/pdf"}),1,undefined,true);
   const url=URL.createObjectURL(new Blob([BylinePdfAssets.worker],{type:"text/javascript"}));
   const port=new Worker(url);
   const worker=new pdfjsLib.PDFWorker({port,verbosity:0});
   const task=pdfjsLib.getDocument({data:raw,worker,verbosity:0,enableXfa:false,isEvalSupported:false,useWasm:false});
   try{
    const doc=await task.promise,source=await doc.getPage(1);
    const {width,height}=source.getViewport({scale:1});
    const {transform}=source.getViewport({scale:1799.999/Math.max(width,height)});
    const annotations=(await source.getAnnotations({intent:"display"})).map(({subtype,url,rect,quadPoints})=>{
     if(quadPoints?.length)throw Error("Expected plain rectangles");
     return {subtype,url,rect}
    });
    const rows=sheet.lines.flatMap((line,i,lines)=>line.text.startsWith("10.5555/")?[lines.slice(i,i+2)]:[]);
    return {engine:sheet.engine,sha256:sheet.sha256,width:sheet.width,height:sheet.height,transform,
            rows,annotations,image:sheet.image}
   }finally{await task.destroy();worker.destroy();port.terminate();URL.revokeObjectURL(url)}
  },pdf.toString("base64"));
  assert.deepEqual(unexpected,[]);
  assert.equal(record.sha256,createHash("sha256").update(pdf).digest("hex"));
  assert.equal(record.rows.length,5);
  assert.equal(record.annotations.length,7);
  const picture=Buffer.from(record.image.split(",")[1],"base64");
  delete record.image;
  record.png=createHash("sha256").update(picture).digest("hex");
  fs.writeFileSync(file("docs/doi-sheet.png"),picture);
  fs.copyFileSync(file("browser_lines.js"),file("docs/browser_lines.js"));
  fs.writeFileSync(file("docs/doi-sample.js"),"const doiSample = "+JSON.stringify(record,null,1)+";\n");
  console.log(record.engine,picture.length,record.rows)
 }finally{await browser.close()}
}
capture().catch(e=>{console.error(e);process.exitCode=1});
