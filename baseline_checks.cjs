"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const B=require("./baseline.js");
function compare(a,b,sa="ratio",sb="ratio"){
 const p=B.sample();
 Object.assign(p.original,{value:a,scale:sa});Object.assign(p.citing,{value:b,scale:sb});
 return B.check(p)
}
test("fictional example reports exact non-overlap and retains separate versions and locators",()=>{
 const r=B.check(B.sample());
 assert.equal(r.demo,true);assert.equal(r.schema,"baseline-check/1");assert.equal(r.state,"outside");
 assert.equal(r.comparison.gap,"1/125");assert.equal(B.decimal(r.comparison.gap),"0.008");
 assert.equal(r.original.value,"80.1%");assert.equal(r.citing.value,"0.810");
 assert(r.locator.includes("表 1")&&r.locator.includes("表 3"));
 assert.deepEqual(JSON.parse(JSON.stringify(r)),r)
});
test("direct quotations normalize mixed units with exact rational boundaries",()=>{
 const r=compare("80.0％","0.800","percent");
 assert.equal(r.state,"exact");assert.equal(r.intervals.original.nominal,"4/5");
 assert.equal(B.decimal(r.intervals.original.lower),"0.7995");assert.equal(B.decimal(r.intervals.original.upper),"0.8005");
 assert.deepEqual(r.comparison.intersection,{lower:"1599/2000",upper:"1601/2000"});
 assert.equal(compare("0.8","80","ratio","percent").state,"exact");
 assert.equal(compare("0.80","80.4%","ratio","percent").state,"compatible");
 assert.equal(compare("0.800","80.4%","ratio","percent").state,"outside")
});
test("touching closed intervals and very small separations remain visible",()=>{
 const r=compare("0.80","0.81");assert.equal(r.state,"boundary");
 assert.deepEqual(r.comparison.intersection,{lower:"161/200",upper:"161/200"});
 const tiny=compare("0.000000001%","0.000000003%","percent","percent");
 assert.equal(tiny.state,"outside");assert.equal(B.decimal(tiny.comparison.gap),"0.00000000001");
 assert.equal(B.decimal(tiny.intervals.original.lower),"0.000000000005");
 assert.equal(compare("1.000","100.0%","ratio","percent").intervals.original.upper,"1");
 assert.equal(compare(".000","0.000").intervals.original.lower,"0")
});
test("reruns, adaptations and unknown provenance are never compared even if all scores match",()=>{
 for(const relation of ["rerun","adapted","unknown",undefined]){
  const p=B.sample();
  p.relation=relation;p.citing.value="0.801";
  const r=B.check(p);
  assert.equal(r.state,"skipped");assert.equal(r.comparison,null);assert.equal(r.intervals.citing.nominal,"801/1000");
  assert(r.problems.length>0)
 }
});
test("each criterion is mandatory and mismatches suppress the score comparison",()=>{
 for(const field of Object.keys(B.fields)){
  for(const text of ["", "?", "未说明","N/A","unknown","  ","Other"]){
   const p=B.sample();p.citing[field]=text;
   const r=B.check(p);assert.equal(r.state,"skipped",field);assert.equal(r.comparison,null,field);
   assert.equal(r.criteria[field],text==="Other"?"different":"unknown",field);
   assert.equal(r.citing[field],text)
  }
 }
});
test("both records require separate source IDs and locations",()=>{
 for(const side of ["original","citing"])for(const field of ["location","source"]){
  const p=B.sample();p[side][field]="";assert.equal(B.check(p).state,"skipped")
 }
 const p=B.sample();p.citing.source="  "+p.original.source+" ";assert.equal(B.check(p).state,"skipped")
});
test("whitespace normalization preserves original input and case-sensitive method versions",()=>{
 const p=B.sample();p.citing.method=" Glider   Base · 12 层   ";
 const r=B.check(p);assert.equal(r.criteria.method,"equal");assert.equal(r.citing.method,p.citing.method);
 p.original.version="V2";assert.equal(B.check(p).state,"skipped")
});
test("malformed scores or units cannot produce a comparison",()=>{
 for(const v of ["", "1.01","0.800 ± .01","8e-1","0%","0.8%","-1","Infinity","0.0000000000"]){
  const r=compare(v,".85");assert.equal(r.state,"invalid",v);assert(r.errors.original);assert.equal(r.comparison,null)
 }
 assert.equal(compare("101%","0.1","percent").state,"invalid");
 assert.equal(compare("0.1","0.1","other").state,"invalid");
 assert.throws(()=>B.check({relation:"constructor"}));assert.throws(()=>B.check({citing:{source:"x".repeat(501)}}))
});
test("saved reports do not depend on subsequent edits",()=>{
 const p=B.sample();p.original.source="Fictional A";p.citing.source="Fictional B";
 const first=B.check(p);assert.equal(first.demo,false);
 p.original.value="100%";assert.equal(first.original.value,"80.1%");assert.equal(B.check(p,true).demo,true)
});
