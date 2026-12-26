"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const M=require("./metric.js");
const run=(line,opts={})=>M.check(line,{average:"binary",...opts}).rows[0];
test("fictional walkthrough has honest provenance, status counts and serializable fractions",()=>{
 const r=M.check(M.sample,{average:"binary",locator:" Table 2 "});
 assert.deepEqual(r.summary,{total:6,exact:1,compatible:2,boundary:1,outside:1,undefined:1,skipped:0,invalid:0});
 assert.equal(r.schema,"metric-check/1");assert.equal(r.demo,true);assert.equal(r.locator,"Table 2");
 assert.deepEqual(JSON.parse(JSON.stringify(r)),r);assert.equal(r.rows[0].line,2);
 assert.equal(r.rows[2].label,"Glider");assert.equal(r.rows[2].calculated.nominal,"24/35")
});
test("precision is preserved as written and percentages normalize to unit fractions",()=>{
 const a=run(".80 .60 .69"),b=run("80% 60% 69%"),c=run("80 60 69",{scale:"percent"});
 assert.equal(a.reported.P.lower,"159/200");assert.equal(a.reported.P.upper,"161/200");
 assert.equal(a.state,"compatible");assert.deepEqual(a.calculated,b.calculated);assert.deepEqual(b.calculated,c.calculated);
 assert.equal(run(".8000 .6000 .6900").state,"outside");
 assert.equal(run("100.00％ 100.00％ 100.00％").reported.P.upper,"1")
});
test("adjacent cells only touching at a half step remain a separate state",()=>{
 assert.equal(run(".80 .80 .81").state,"boundary");
 assert.equal(run(".800000000 .800000000 .800000001").state,"boundary");
 assert.equal(run(".800000000 .800000000 .800000002").state,"outside");
 assert.equal(run("0.12 0.12 0.12 1 7 7").state,"boundary"); // 1/8 at the upper boundary
 assert.equal(run("0.13 0.13 0.13 1 7 7").state,"boundary")
});
test("micro is eligible but unspecified, averaged and differently weighted aggregates are not",()=>{
 assert.equal(run(".90 .90 .10",{average:"micro"}).state,"outside");
 assert.equal(M.check(".90 .90 .10").rows[0].state,"skipped");
 for(const average of ["unknown","macro","weighted","samples","runs"]){
  const r=run(".90 .90 .10 1 1 1",{average});
  assert.equal(r.state,"skipped");assert(!r.comparisons);assert(!r.calculated)
 }
 assert.equal(run("Macro .90 .90 .10").state,"skipped")
});
test("unknown denominators and true zeros are handled per metric",()=>{
 assert.equal(run("0.00 0.00 1.00").state,"undefined");
 assert.equal(run("0.00 0.10 0.00").state,"undefined");
 assert.equal(run("0.00 0.00 0.00 0 7 1").state,"exact");
 const a=run("0.00 0.00 0.00 0 0 4");
 assert.equal(a.state,"undefined");assert.equal(a.reported.P.lower,"0");
 assert.deepEqual(a.comparisons.map(c=>c.value),[null,"0","0"]);
 const b=run("1.00 0.00 0.00 0 0 0");
 assert(b.comparisons.every(c=>c.state==="undefined"));
 const c=run("1.00 0.00 0.30 0 0 4");
 assert.equal(c.state,"outside");assert.equal(c.comparisons[0].state,"undefined");
 assert.equal(c.comparisons[2].state,"outside")
});
test("a plausible harmonic relation can still disagree with supplied counts",()=>{
 assert.equal(run(".80 .80 .80").state,"exact");
 const r=run(".80 .80 .80 3 1 1");
 assert.equal(r.state,"outside");assert.deepEqual(r.comparisons.map(c=>c.value),["3/4","3/4","3/4"]);
 assert.equal(run(".75 .60 .67 3 1 2").comparisons[2].value,"2/3")
});
test("counts beyond the safe range of a floating point integer retain exact fractions",()=>{
 const r=run(".50 .50 .50 9007199254740993 9007199254740992 9007199254740992");
 assert.equal(r.comparisons[0].value,"9007199254740993/18014398509481985");
 assert.equal(r.state,"compatible")
});
test("the source line and model labels survive mixed input with invalid rows",()=>{
 const x=M.check("Model, Precision, Recall, F1\r\n\r\nRun A，80%，80%，80%\nBroken\t0.4\t0.9\nA\t.75\t.75\t.75",{average:"binary"});
 assert.equal(x.rows.length,3);assert.deepEqual(x.rows.map(r=>r.line),[3,4,5]);
 assert.equal(x.rows[0].label,"Run A");assert.equal(x.summary.exact,2);assert.equal(x.summary.invalid,1);
 assert.equal(x.rows[1].input,"Broken\t0.4\t0.9")
});
test("reject ambiguous rows, malformed labels, invalid units or counts without guessing",()=>{
 for(const s of ["80 60 69","80% .60 .69","x,0.8,,0.8","0.90 .80 .60 .70","-1 .6 .7",
  "N/A .8 0.7","1e-1 .1 .1","0.1234567890 .6 .7","1.01 .5 .6","0.7 0.7 0.7 1 2",
  "0.7 0.7 0.7 -1 2 3","0.7 0.7 0.7 1.1 2 3","0.7 0.7 0.7 1234567890123456789 2 3"]){
   assert.equal(run(s).state,"invalid",s)
 }
 assert.throws(()=>M.check(".80 .60 .70",{scale:"mixed"}));assert.throws(()=>M.check("p r f1"));
 assert.throws(()=>M.check("1 1 1",{average:"constructor"}))
});
test("size limits are explicit, never silently truncate a row or batch",()=>{
 assert.equal(M.check("1 1 1\n".repeat(120)).summary.total,120);
 assert.throws(()=>M.check("1 1 1\n".repeat(121)),/120/);
 assert.throws(()=>M.check(" ".repeat(32769)),/32,768/)
});
test("all small positive confusion matrices round inside both methods",()=>{
 for(let tp=1;tp<=8;tp++)for(let fp=0;fp<=6;fp++)for(let fn=0;fn<=6;fn++){
  const values=[tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)].map(n=>n.toFixed(3)).join(" ");
  for(const row of [values,values+" "+[tp,fp,fn].join(" ")])
   assert(["exact","compatible","boundary"].includes(run(row).state),row)
 }
});
