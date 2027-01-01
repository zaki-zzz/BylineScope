'use strict';
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const root=__dirname;
const packet=JSON.parse(fs.readFileSync(0,'utf8'));
const channel=process.env.BYLINE_BROWSER||(process.platform==='win32'?'msedge':'chrome');
async function main(){
 const browser=await chromium.launch({channel});
 try{
  const errors=[],page=await browser.newPage({offline:true});
  page.on("request",r=>{if(/^https?:/i.test(r.url()))errors.push(r.url())});
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.resolve(root,'index.html')).href+'#references');
  const observations=await page.evaluate(async({encoded,items,sha})=>{
   const f=new File([Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))],'generated.pdf',{type:'application/pdf'});
   const result=[];
   for(const n of new Set(items.map(r=>r.page))){
    const page=await BrowserPdf.raster(f,n,undefined,true);
    if(page.sha256!==sha||page.page!==n||page.engine!=="PDF.js 6.5.438")throw Error('input');
    for(const r of items.filter(r=>r.page===n)){
     const marks=r.lines.map(s=>page.lines.map(({text},index)=>({text,index})).filter(t=>t.text.trim()===s));
     let actual={state:'missing-line'};
     if(marks.every(m=>m.length===1)){
      const review=await BrowserPdf.raster(f,n,undefined,true,marks.flat());
      if(review.sha256!==sha||review.page!==n)throw Error('page');
      actual=review.destination||{state:'missing-decision'};
     }
     result.push({id:r.id,actual});
    }
   }
   return result;
  },packet);
  assert.deepEqual(errors,[]);
  assert.equal(observations.length,packet.items.length);
  process.stdout.write(JSON.stringify(observations))
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
