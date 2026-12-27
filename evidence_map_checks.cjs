"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const {zipSync} = require("./fflate.min.js");
const B = require("./bundle.js"), incoming = require("./received_bag.js");
const map = require("./evidence_map.js"), metric = require("./metric.js");
const doi = "10.0000/orbit", other = "10.0000/notice";
const work = (pid,orcid) => ({schema:"works/1",profile:"Demo",pid,orcid,works:[{doi,title:"Orbit"}]});
async function pack(...docs) {
 const zip = await B.build(docs.map(d => ({
  label:"writer-secret",origin:"file",status:"confirmed",note:"writer-secret",added:0,
  ext:"json",data:B.bytes(typeof d==="string"?d:JSON.stringify(d))
 })), "writer-secret","writer-secret",zipSync);
 const bag = await incoming.open(zip.archive,zip.sha256);
 const model = map.build(bag);
 assert.ok(!JSON.stringify(model).includes("writer-secret"));
 for(const e of model.edges) {
  const raw = bag.files.get(model.items[e.item].path);
  const o = e.pointer.slice(1).split("/").reduce((a,k)=>a[k],JSON.parse(new TextDecoder().decode(raw)));
  assert.notEqual(o,undefined,"pointer resolved");
 }
 return model;
}
test("frozen example ZIP is the downloadable synthetic example", async()=>{
 const path = require("node:path").join(__dirname,"evidence","map-example.zip");
 const {archive,sha256} = await map.sample(zipSync);
 assert.equal(await B.hash(fs.readFileSync(path)),sha256);
 await assert.rejects(incoming.open(archive,"0".repeat(64)),e=>e.code==="receipt");
 const r = map.build(await incoming.open(archive,sha256));
 assert.equal(r.sha256,sha256);
 assert.equal(r.items.length,6);
 assert.equal(r.nodes.filter(x=>x.kind==="person").length,2);
 assert.ok(r.nodes.every(n=>n.sample));
 assert.deepEqual(["fact","difference","lead"].map(l=>r.edges.filter(e=>e.layer===l).length),[5,1,1]);
});
test("PID links aliases, a late contradictory ORCID bridge keeps the entire group split",async()=>{
 const a=work("ex/Alpha"), b={...work("ex/Alpha","9999-0000-0000-0019"),profile:"Alias"};
 const c=work("ex/Beta","9999-0000-0000-0019");
 const first=await pack(a,b,{...a,demo:true},work(),work());
 assert.equal(first.nodes.filter(n=>n.kind==="person").length,4);
 assert.equal(first.nodes.filter(n=>n.kind==="paper").length,2);
 assert.equal(first.edges.filter(e=>e.relation==="unresolved").length,2);
 const after=await pack(a,b,c);
 assert.equal(after.nodes.filter(n=>n.kind==="person").length,3);
 assert.equal(after.edges.filter(e=>e.layer==="lead"&&e.relation==="conflict").length,3);
});
test("notice fields in either direction resolve original to update and exclude malformed events",async()=>{
 const notice=(doi,events)=>({summary:{},review_queue:[],works:[{doi,events}]});
 const a=await pack(notice(doi,[{direction:"updated-by",doi:other}]),
  notice(other,[{direction:"update-to",doi:"https://doi.org/10.0000/ORBIT"}]),
  notice(doi,[{direction:"other",doi:other},{direction:"updated-by",doi}]));
 assert.equal(a.edges.length,2);
 for(const e of a.edges) {
  assert.equal(a.nodes.find(n=>n.id===e.from).detail,doi);
  assert.equal(a.nodes.find(n=>n.id===e.to).label,other);
 }
 assert.equal(a.items[2].status,"invalid");
});
test("recompute metric rows, flag stored conflicts and never parse a DOI out of prose",async()=>{
 const receipt=metric.check("Orbit 0.80 0.60 0.75",{average:"binary",scale:"ratio",locator:doi});
 const r=await pack(work("lab/Example"),receipt,{...receipt,locator:"Note "+doi},
  {...receipt,rows:[{...receipt.rows[0],state:"exact"}]},{...receipt,scale:"invalid"});
 const [author,direct,free,conflict]=r.edges;
 assert.equal(author.to,direct.from);
 assert.equal(direct.layer,"difference");
 assert.notEqual(free.from,direct.from);
 assert.equal(conflict.relation,"conflict");
 assert.equal(conflict.layer,"lead");
 assert.equal(r.items[4].status,"invalid");
});
test("figure crops are leads and link to source hashes only within one namespace",async()=>{
 const pdf={sha256:"a".repeat(64)};
 const pair={schema:"figure-pair/1",match:{status:"candidate"},left:pdf,right:{sha256:"b".repeat(64)}};
 const report={schema:"authorship/1",facts:{authors:["Q"],pdf,doi}};
 const r=await pack(pair,report,{...report,synthetic:true});
 const [lead,left,right,,fromPaper,,fromSample]=r.edges;
 assert.equal(lead.layer,"lead");
 assert.equal(left.to,fromPaper.to);
 assert.notEqual(left.to,fromSample.to);
 assert.notEqual(right.to,fromPaper.to);
 const capped=await pack({schema:"figure-batch/1",pairs:Array(100).fill(pair)});
 assert.equal(capped.items[0].status,"limit");
 assert.equal(capped.edges.length,255);
});
test("strict duplicate rejection, explicit omissions, unkeyed titles stay local",async()=>{
 const a={...work("ex/B"),works:[{title:"Orbit"},{title:"Orbit"}]};
 const r=await pack('{"schema":"works/1","schema":"works/1"}',{unknown:true},a,
  {schema:"works/1",works:[]},{huge:"_".repeat(2**21)});
 assert.deepEqual(r.items.map(x=>x.status),["invalid","opaque","indexed","invalid","limit"]);
 assert.equal(r.nodes.filter(n=>n.kind==="paper").length,2);
});
