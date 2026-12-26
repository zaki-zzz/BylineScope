"use strict";
const {test}=require("node:test"),assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm");
const B=require("./bundle.js"),{zipSync}=require("./fflate.min.js");
const reader=require("./received_bag.js"),S=require("./second_review.js");
const stamp="2020-01-02T03:04:05.000Z";
const blank=()=>({status:"pending",note:""});
const entries=()=>[{status:"confirmed",note:"Read page 1"},{status:"excluded",note:"Column order checked"},blank()];
const source=[{demo:true,row:"Glider",operation:"mean",inputs:[2,6],reported:4.8,recomputed:4},
 {schema:"blind-review/1",trace:{provider:"manual"},result:{op:"difference",inputs:["2","6"],
  expected:"4.8",value:"4",positions:[[1,2,3],[1,2,4],[1,2,5]],units:["%","%","%"]}},
 {demo:true,document:"Private attachment contents"}];
async function fixture(){
 const files=source.map((d,i)=>({data:B.bytes(JSON.stringify(d)),ext:"json",label:"Source label "+i,origin:"snapshot",
  locator:"Page "+(i+1),observation:"Original observation "+i,added:stamp,
  ...(i===2?blank():{status:"confirmed",note:"Source reason "+i})}));
 const built=await B.build(files,"Synthetic paper","Private summary",zipSync,new Date(stamp));
 return reader.open(built.archive,built.sha256)
}
test("a receipt includes decisions and exact identifiers without copying original notes or raw materials",async()=>{
 const bag=await fixture(),saved=S.make(bag,entries(),"Checked on paper");
 const raw=JSON.stringify(saved);
 assert.deepEqual(Object.keys(saved),["schema","bag_sha256","created_utc","summary","items"]);
 assert.equal(saved.schema,"bylinescope-second/1");assert.equal(saved.bag_sha256,bag.sha256);
 assert.deepEqual(saved.items[0],{path:"data/items/001.json",sha256:bag.review.items[0].sha256,...entries()[0]});
 assert.doesNotMatch(raw,/Synthetic paper|Source label|Source reason|Private|observation|Glider|matched/);
 assert.deepEqual(S.parse(bag,"\ufeff"+raw),saved);
 assert.deepEqual(S.parse(bag,JSON.stringify(saved,null,2)),saved)
});
test("missing or invisible reasons, unsupported statuses, lengths and counts",async()=>{
 const bag=await fixture();
 for(const note of ["","\t\n ","\u2066\u202e\u200b\u200f","\u200c\u200d\u00ad"]){
  for(const status of ["confirmed","uncertain","excluded"])
   assert.throws(()=>S.make(bag,[blank(),{status,note},blank()]),{code:"note",index:1})
 }
 for(const item of [null,{status:"bad",note:"a"},{status:"toString",note:"a"},{status:"pending",note:1},{}])
  assert.throws(()=>S.make(bag,[blank(),blank(),item]),{code:"format",index:2});
 for(const value of [null,{},[],entries().slice(1),[...entries(),blank()],new Array(3)])
  assert.throws(()=>S.make(bag,value),{code:"format"});
 const max="字".repeat(2000);
 const saved=S.make(bag,[{...blank(),note:max},blank(),blank()],max);
 assert.equal(S.parse(bag,JSON.stringify(saved)).summary,max);
 assert.throws(()=>S.make(bag,entries(),max+"a"),{code:"limit"});
 assert.throws(()=>S.make(bag,[blank(),blank(),{...blank(),note:max+"a"}]),{code:"limit",index:2})
});
test("strict import rejects unexpected, repeated, missing and malformed fields",async()=>{
 const bag=await fixture(),good=S.make(bag,entries()),raw=JSON.stringify(good);
 for(const bad of ["{","null","0","[]",raw+"[]",raw.replace("{",'{"summary":"repeated",'),
  raw.replace('"note":','"no\\u0074e":"repeated","note":'),raw.replace('"schema":','"__proto__":{},"schema":')])
  assert.throws(()=>S.parse(bag,bad),{code:"format"});
 for(const mutate of [d=>d.extra=true,d=>delete d.summary,d=>d.items[1].source=1,d=>d.items.pop(),
  d=>d.items[0].note=null,d=>d.schema="bylinescope-bag/1",d=>d.created_utc="2020-02-31T01:02:03.004Z"]){
  const copy=JSON.parse(raw);mutate(copy);
  assert.throws(()=>S.parse(bag,JSON.stringify(copy)),{code:"format"})
 }
 assert.throws(()=>S.parse(bag,"中".repeat(180000)),{code:"limit"});
 assert.throws(()=>S.parse(bag,raw.replace("Read page 1","")),{code:"note",index:0});
 assert.throws(()=>S.parse(bag,raw.replace("Read page 1","a".repeat(2001))),{code:"limit",index:0})
});
test("another ZIP, modified identifiers, reordered or repeated items are rejected on import and comparison",async()=>{
 const bag=await fixture(),good=S.make(bag,entries());
 for(const mutate of [d=>d.items.reverse(),d=>d.items[0]=d.items[1],d=>d.items[0].sha256="0".repeat(64),
  d=>d.items[1].path="../private",d=>d.bag_sha256="a".repeat(64)]){
  const copy=structuredClone(good);mutate(copy);
  assert.throws(()=>S.parse(bag,JSON.stringify(copy)),{code:"bag"});
  assert.throws(()=>S.compare(bag,good,copy),{code:"bag"});
  assert.throws(()=>S.report(bag,copy),{code:"bag"})
 }
 assert.throws(()=>S.make({...bag,sha256:"bad"},entries()),{code:"bag"})
});
test("pending on either side is always counted separately, including two pending choices",async()=>{
 const bag=await fixture(),a=S.make(bag,entries());
 const original=S.compare(bag,a);
 assert.deepEqual(original.map(r=>r.state),["same","different","pending"]);
 assert.deepEqual(original[0],{path:"data/items/001.json",first:entries()[0],
  second:{status:"confirmed",note:"Source reason 0"},state:"same"});
 const b=S.make(bag,[blank(),{status:"excluded",note:"Different reason"},{status:"uncertain",note:"No data"}]);
 const compared=S.compare(bag,a,b);
 assert.deepEqual(compared.map(r=>r.state),["pending","same","pending"]);
 compared[1].first.note="Changed";assert.equal(a.items[1].note,"Column order checked");
 assert.doesNotMatch(S.report(bag,a,b,"en"),/Private summary|Source reason/);
 assert.match(S.report(bag,a,b,"en"),/Review B/)
});
test("bilingual report quotes recorded methods, digests, labels and source coordinates",async()=>{
 const bag=await fixture(),a=S.make(bag,entries(),"Second summary");
 const zh=S.report(bag,a),en=S.report({...bag,matched:false},a,null,"en");
 for(const report of [zh,en]){
  assert(report.includes(bag.sha256));assert(report.includes(bag.review.items[1].sha256));
  for(const text of ["2, 6","4.8","2%, 6%","B − A","P1 L2 #4","manual","Page 1","Source reason 0","Read page 1",
   "Original observation 2","Second summary","Private summary"])assert(report.includes(text),text);
  assert.doesNotMatch(report,/Private attachment contents/)
 }
 assert.match(zh,/状态相同 1 +状态不同 1 +待复核 1/);
 assert.match(en,/Same status 1 +Different status 1 +Pending 1/);
 assert.match(en,/Items with different statuses +data\/items\/002.json/);
 assert.match(en,/Internal consistency only/);assert.match(zh,/整包与提供的摘要一致/);
 assert.match(zh,/含虚构示例/);assert.match(en,/INCLUDES EXAMPLES/);
 const {files,...without}=bag;
 assert.doesNotMatch(S.report(without,a,null,"en"),/Calculation as recorded/)
});
test("untrusted fields cannot start another report line or reverse following text",async()=>{
 const bag=await fixture(),rows=entries(),trick="test\r\n\u2028\u2029\u202e\u2067\u001b\u0000end";
 rows[0].note=bag.review.title=bag.review.items[1].observation=trick;
 const a=S.make(bag,rows,trick);
 assert.equal(a.items[0].note,"test end");assert.equal(a.summary,"test end");
 const report=S.report(bag,a);
 assert.doesNotMatch(report,/[\r\u2028\u2029\u202e\u2067\u001b\u0000]/);
 assert.doesNotMatch(report,/^end/m)
});
test("classic scripts work in a browser context with no CommonJS bindings",async()=>{
 const bag=await fixture(),context=vm.createContext({TextEncoder,TextDecoder,bag,rows:entries()});
 for(const file of ["bundle.js","received_bag.js","second_review.js"])
  vm.runInContext(fs.readFileSync(require.resolve("./"+file),"utf8"),context);
 const output=vm.runInContext("SecondReview.report(bag,SecondReview.parse(bag,JSON.stringify(SecondReview.make(bag,rows))))",context);
 assert.match(output,/等权均值/)
});
