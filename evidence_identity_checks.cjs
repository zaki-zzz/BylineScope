"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {resolve}=require("./evidence_identity.js");
const {profiles,pairs}=require("./evidence/identities.json");

const input=(pid="",orcid="",sample=true)=>({name:"Same printed name",pid,orcid,sample});
const one="9999-0000-0000-0019",two="9999-0000-0000-0027";

function joins(rows,sameGroup){
 const result=[];
 for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++){
  if(sameGroup(rows[i],rows[j]))result.push([i,j])
 }
 return result
}

test("the frozen 24-profile corpus measures both over-joining and lost links",()=>{
 const actual=resolve(profiles);
 assert.deepEqual(joins(actual,(a,b)=>a.group===b.group),pairs);
 assert.equal(actual.filter(p=>p.state==="conflict").length,7);
 assert.equal(actual.filter(p=>p.state==="unlinked").length,3);
 const candidates=joins(profiles,(a,b)=>a.sample===b.sample);
 const same=candidates.filter(([i,j])=>profiles[i].name===profiles[j].name);
 const correct=same.filter(([i,j])=>pairs.some(([a,b])=>a===i&&b===j)).length;
 assert.deepEqual([candidates.length,correct,same.length-correct,pairs.length-correct],[213,1,9,6])
});

test("a later bridge joins both ends, preserving only the identifiers observed in each row",()=>{
 const inputs=[input(" x/Example_Old "),input("",one),input("https://dblp.org/pid/x/Example_Old.html",one)];
 const frozen=Object.freeze(inputs.map(Object.freeze));
 assert.deepEqual(resolve(frozen),[
  {group:0,state:"both",pid:"x/Example_Old",orcid:""},
  {group:0,state:"both",pid:"",orcid:one},
  {group:0,state:"both",pid:"x/Example_Old",orcid:one}
 ])
});

test("PID spelling, zero padding and case survive normalization",()=>{
 const rows=["08/0001","https://www.dblp.org/pid/08/0001","08/1","x/DemoA","x/demoa",
             "old-key/Author_42","old-key/Author_42"].map(p=>input(p));
 assert.deepEqual(resolve(rows).map(x=>x.group),[0,0,2,3,4,5,5]);
 const invalid=["","alias","../x","x/..","/x/test","x/123/456","x/123.html","x/a?b","x/e#fragment",
                "https://dblp.org.e.invalid/pid/x/a","https://dblp.org/pid/x/a%20",
                "x/"+"a".repeat(101),"a".repeat(13)+"/id",{},["x/DemoA"],null];
 for(const p of invalid)assert.deepEqual(resolve([input(p)])[0],{group:0,state:"unlinked",pid:"",orcid:""})
});

test("ORCID accepts checksum-valid hyphenated values and exact registry URLs only",()=>{
 const x="9999-0000-0000-006X";
 const ids=[x,"   https://orcid.org/"+x.toLowerCase()+"  ","http://orcid.org/"+x];
 for(const p of resolve(ids.map(id=>input("",id))))assert.deepEqual(p,{group:0,state:"orcid",pid:"",orcid:x});
 for(const bad of [x.slice(0,-1)+"0",one.slice(1),one.replaceAll("-",""),one+"/","orcid:"+one,
                   one+"?query", "https://example.invalid/"+one, "https://orcid.org/../"+one, [one],true]){
  assert.deepEqual(resolve([input("",bad)])[0],{group:0,state:"unlinked",pid:"",orcid:""})
 }
 assert.equal(resolve([input("x/A","bad")])[0].state,"pid");
 assert.equal(resolve([input("../A",one)])[0].state,"orcid")
});

test("two conflicting PID or ORCID anchors quarantine all links independent of order",()=>{
 for(const chain of [
  [input("x/Red"),input("x/Red",one),input("y/Blue",one),input("y/Blue")],
  [input("",one),input("x/Red",one),input("x/Red",two),input("",two)]
 ]){
  for(let i=0;i<chain.length;i++){
   const rows=resolve(chain);
   assert.deepEqual(rows.map(row=>row.group),[0,1,2,3]);
   assert.ok(rows.every(row=>row.state==="conflict"));
   chain.push(chain.shift())
  }
 }
});

test("a conflict inside examples leaves the ordinary namespace untouched",()=>{
 const rows=resolve([input("demo/1",one,false),input("demo/1",one),
                     input("demo/1",two),input("",one,false)]);
 assert.deepEqual(rows.map(x=>[x.group,x.state]),[[0,"both"],[1,"conflict"],[2,"conflict"],[0,"both"]])
});

test("missing identifiers are private singletons and malformed namespaces are rejected",()=>{
 assert.deepEqual(resolve([]),[]);
 assert.deepEqual(resolve([input(),input(),input()]).map(a=>a.group),[0,1,2]);
 for(const rows of [null,{},[{}],[null],[input("x/Id",one,"false")],Array(1),Array(25).fill(input())]){
  assert.throws(()=>resolve(rows),TypeError)
 }
});
