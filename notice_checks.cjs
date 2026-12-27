"use strict";
const {test}=require("node:test"),assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {createHash}=require("node:crypto");
const N=require("./notices.js");
const sample=readFileSync(require.resolve("./evidence/updates.csv"));
const header="Record ID,RetractionDate,RetractionDOI,OriginalPaperDOI,RetractionNature";
const fake=(n,shift=0)=>Buffer.from([header,...Array.from({length:n},(_,i)=>
 (i+1)+",,unavailable,10.1234/t"+(i+shift)+",Retraction")].join("\r\n"));

test("four independent events survive BOM, CSV quoting and mixed case",async()=>{
 assert.equal(N.example,sample.toString("utf8").replaceAll("\r\n","\n"));
 const buffer=Buffer.concat([Buffer.from([239,187,191]),sample]);
 const idx=await N.build(buffer);
 assert.equal(idx.total,5);
 assert.equal(idx.missing,1);
 assert.equal(idx.noNotice,1);
 assert.equal(idx.records.size,1);
 assert.equal(idx.sha256,createHash("sha256").update(buffer).digest("hex"));
 const hits=N.lookup(idx,"https://doi.org/10.1234/Example");
 assert.deepEqual(hits.events.map(e=>e.kind),["Correction","Expression of concern","Retraction","Reinstatement"]);
 assert.equal(hits.events[3].notice,"");
 assert.deepEqual(Object.keys(hits.events[0]).sort(),["date","id","kind","notice"]);
 assert.deepEqual(N.lookup(idx,"10.1234/notice").events,[]);
 assert.deepEqual(N.lookup(idx,"10.1234/orphan").events,[]);
 assert.throws(()=>N.lookup(idx,"10.1234/../hidden"));
});
test("coverage compares original DOI sets even when size stays constant",async()=>{
 const first=await N.build(fake(20));
 const next=await N.build(fake(20,1),first);
 assert.equal(next.lost,1);
 await assert.rejects(N.build(fake(20,2),first),/loss/);
 assert.equal(first.records.size,20);
 assert.equal(N.lookup(first,"10.1234/t0").events.length,1);
});
test("schema, malformed records and invalid UTF-8 fail without a partial index",async()=>{
 for(const bad of [header+"\n",header+"\n1,,,",header+"\n1,,,10.1234/t,Unknown",
  header+"\n1,,,10.1234/t,Retraction\n1,,,10.1234/v,Correction",header+'\n1,,,"broken,Correction',
  header+"\n1,,,broken,Retraction",header.replace("Record ID","RetractionDate"),""]){
  await assert.rejects(N.build(Buffer.from(bad)))
 }
 await assert.rejects(N.build(Buffer.from([255,1,2])));
});
test("cancellation rejects the new candidate and leaves the old data intact",async()=>{
 const before=await N.build(fake(20));
 await assert.rejects(N.build(fake(2200),before,()=>{throw Error("stop")}),/stop/);
 assert.equal(before.records.size,20)
});
