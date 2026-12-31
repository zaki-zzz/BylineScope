"use strict";
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright-core');
const url=process.env.MATRICES_URL || pathToFileURL(path.join(__dirname,'docs','matrices.html')).href;
const local=url.startsWith('file:');
const data=JSON.parse(fs.readFileSync(path.join(__dirname,'evidence','claim.json'),'utf-8')).expected.matrices;
const out=process.env.MATRICES_OUT;
if(out) fs.mkdirSync(out,{recursive:true});
const pretty=n=>n.toLocaleString('en-US');
const pct=(x,y)=>(100*x/y).toFixed(2)+'%';
(async()=>{
 const browser=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
 const log={browser:browser.version(),screens:[],errors:[],network:[],checked:0};
 try{
  const page=await browser.newPage({viewport:{width:1280,height:840},reducedMotion:'reduce',offline:local});
  page.setDefaultTimeout(8000);
  page.on('pageerror',e=>log.errors.push(String(e)));
  page.on('console',e=>{if(e.type()==='error')log.errors.push(e.text())});
  page.on('request',r=>{if(r.url().split('#')[0]!==url)log.network.push(r.url())});
  async function fit(){
    const overflow=await page.evaluate(()=>[...document.querySelectorAll('body,main,section,button,td,summary,table,h2,p,div,span,a,code')].filter(el=>el.clientWidth>0&&el.scrollWidth>el.clientWidth+2).map(el=>[el.id||el.tagName,el.clientWidth,el.scrollWidth]));
    assert.deepEqual(overflow,[]);
  }
  async function snap(name){
    if(!out)return;
    await page.screenshot({path:path.join(out,name+'.png'),fullPage:true});
    log.screens.push(name);
  }
  for(const width of [1280,360]){
   await page.setViewportSize({width,height:840});
   await page.goto(url+'#zh',{timeout:25000});
   await page.reload();
   await page.locator('#bar-boolq').waitFor();
   assert.equal(await page.locator('#formula').textContent(),'238 > 108 + 114 = 222');
   await snap('zh-'+width);
   await page.keyboard.press('Tab');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'lang');
   assert.equal(await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle),'solid');
   for(const lang of ['zh','en']){
    if(lang==='en'){
     await page.click('#lang');
     await page.locator('html[lang=en]').waitFor();
    }
    assert.equal(await page.getAttribute('#live','href'),'https://zaki-zzz.github.io/BylineScope/joint.html#'+lang);
    for(const mode of ['rows','cols']){
     await page.click('#'+mode);
     for(const arm of ['swap','digit']){
      await page.click('#'+arm);
      assert.equal(await page.getAttribute('#'+mode,'aria-pressed'),'true');
      assert.equal(await page.getAttribute('#'+arm,'aria-pressed'),'true');
      const sum=field=>Object.values(data[mode]).map(t=>t[arm][field]).reduce((x,y)=>x+y,0);
      const pass=sum('still_possible')+sum('joint_extra');
      assert.equal(await page.textContent('#rate'),pct(sum('joint_extra'),pass));
      assert.equal(await page.textContent('#all'),pct(sum('joint_extra'),sum('edited')));
      for(const n of [pass,sum('joint_extra')])assert((await page.textContent('#summary')).includes(pretty(n)));
      if(lang==='en'&&mode==='cols'&&arm==='digit'){
       await page.evaluate(()=>scrollTo(0,0));
       await snap('en-'+width);
      }
      for(const [key,s] of Object.entries(data[mode])){
       const b=page.locator('#bar-'+key);
       const e=s[arm];
       const denom=e.still_possible+e.joint_extra;
       assert.equal(await b.locator('strong').textContent(),pct(e.joint_extra,denom));
       assert.equal(await b.locator('.ratio').textContent(),pretty(e.joint_extra)+' / '+pretty(denom));
       const [filled,track]=await b.locator('i').evaluate(el=>[el.getBoundingClientRect().width,el.parentNode.getBoundingClientRect().width]);
       assert(Math.abs(filled-track*100*e.joint_extra/denom/(arm==='swap'?40:10))<.03);
       await b.click();
       assert.equal(await b.getAttribute('aria-pressed'),'true');
       for(const n of [s.missing,s.items,s.models])assert((await page.textContent('#sample')).includes(pretty(n)));
       const example=e.first;
       assert.equal(await page.locator('#none').isVisible(),!example);
       if(example){
        const rows=await page.locator('#pairs tr').evaluateAll(trs=>trs.map(t=>[...t.cells].map(x=>x.textContent)));
        for(const [j,row] of rows.entries()){
         assert.equal(row[1],example.original[4+j]);
         assert.equal(row[2].replace('→ ',''),example.changed[4+j]);
         const [lo,hi]=example.conflict.ranges[j];
         assert.equal(row[3],lo===hi?pretty(lo):pretty(lo)+'–'+pretty(hi));
        }
        const i=['AB','AC','BC'].indexOf(example.conflict.reason);
        const max=example.conflict.ranges.reduce((v,r,j)=>v+(i===j?0:r[1]),0);
        assert.equal((await page.textContent('#formula')).split(' = ').pop(),String(max));
        await page.click('#modelinfo summary');
        for(const m of example.models)assert((await page.textContent('#models')).includes(m));
       }
       if(width===360){
         await page.click('#back');
         assert.equal(await page.evaluate(()=>document.activeElement.id),'bar-'+key);
       }
       await fit();
       log.checked++;
      }
     }
    }
   }
  }
  await page.click('footer summary');
  for(const width of [320,390,540,541,730,731,850,930,931,1050,1061,1190,1366]){
   await page.setViewportSize({width,height:840});
   await fit();
  }
  assert.deepEqual(log.errors,[]);
  assert.deepEqual(log.network,[]);
  if(out)fs.writeFileSync(path.join(out,(process.env.CHANNEL||'chrome')+'-checks.json'),JSON.stringify(log,null,2));
  console.log(log);
 }catch(e){console.log(log);throw e}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
