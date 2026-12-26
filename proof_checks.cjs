"use strict";
// Synthetic, offline integration tests. Use the same PDF first page as the UI.
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {createHash}=require("node:crypto");
const vm=require("node:vm");
const P=require("./proof_model.js"),T=require("./tex_roles.js"),D=require("./pdf_roles.js");
const names=["Ada Demo","Bo Example","Cy Fixture"];
const src=name=>readFileSync(require.resolve("./"+name+".js"),"utf8");
const page=JSON.parse(vm.runInNewContext(src("role_demo")+"\nJSON.stringify(RoleDemoPage)",{}, {timeout:2000}));
const tex=T.scan(T.demo),pdf=D.scan(page.lines.map(x=>x.text),names);
const hash=s=>createHash("sha256").update(s,"utf8").digest("hex");
const state=(c,kind)=>c.comparisons.find(x=>x.kind===kind).state;
const item=(origin,position,kind="corresponding",coverage="ok")=>({
 origin,position,name:names[position-1],kind,coverage,basis:"Fictional annotation",
 source:"https://example.invalid/fixture"
});
const registry=(...items)=>({names,items});
const report=()=>{
 const f=P.compare({names,tex,pdf});
 const facts={...f,title:"Fictional paper",doi:"",work:"",alpha:false,roster:"input",example:true,registry:[],
  pdf:{sha256:page.sha256,source:"example",lines:page.lines.length,layout:hash(JSON.stringify(page.lines))},
  tex:{sha256:hash(T.demo),original:null,names:tex.names},notes:[...tex.notes,...pdf.notes]};
 const reviews=facts.items.map(x=>({id:x.id,state:"pending",note:""}));
 reviews[0]={id:1,state:"confirmed",note:"First note checked / 已检查脚注"};
 return {schema:"authorship/1",demo:true,facts,reviews}
};

test("bundled PDF and TeX agree on six source anchors without promoting equal to co-first",()=>{
 const q=P.compare({names,tex,pdf});
 assert.deepEqual(q.summary,{authors:3,entries:6,unresolved:0,differences:0});
 assert.deepEqual(q.authors.map(a=>a.roles),[["equal"],["equal"],["corresponding"]]);
 assert.deepEqual(q.authors.map(a=>a.position),[1,2,3]);
 assert.equal(state(q,"equal"),"same");
 assert.equal(state(q,"corresponding"),"same");
 assert.equal(state(q,"cofirst"),"unknown");
 assert.equal(state(q,"colast"),"unknown");
 for(const a of q.authors){
  const links=a.entries.map(id=>q.items.find(x=>x.id===id));
  assert.deepEqual(links.map(x=>x.origin).sort(),["LaTeX","PDF"]);
  for(const x of links){
   assert.equal(x.level,"original");
   assert.equal(x.position,a.position);
   const lines=x.origin==="PDF"?page.lines.map(r=>r.text):T.demo.split("\n");
   assert.ok(lines[x.authorLine-1].includes(a.name));
   assert.ok(lines.slice(x.line-1,x.end).join(" ").includes(x.basis))
  }
 }
});

test("registry disagreement preserves each assertion and suspends only the disputed role",()=>{
 const j=item("JATS",3),oa=item("OpenAlex",1);
 const q=P.compare({names,tex,pdf,registry:registry(j,oa)});
 assert.equal(q.summary.differences,1);
 assert.equal(state(q,"corresponding"),"different");
 assert.equal(state(q,"equal"),"same");
 assert.deepEqual(q.authors.map(x=>x.roles),[["equal"],["equal"],[]]);
 assert.deepEqual(q.authors.map(x=>x.disputed),[["corresponding"],[],["corresponding"]]);
 assert.equal(q.items.find(x=>x.origin==="JATS").level,"full_text_annotation");
 assert.equal(q.items.find(x=>x.origin==="OpenAlex").level,"aggregated_metadata");
 assert.ok(q.items.some(x=>x.origin==="PDF"&&x.position===3));
 assert.ok(q.items.some(x=>x.origin==="OpenAlex"&&x.position===1))
});

test("joint contact and contact lists share a comparison while role names stay distinct",()=>{
 const q=P.compare({names,registry:registry(item("JATS",1,"cocorresponding"),
  item("JATS",2,"cocorresponding"),item("OpenAlex",2),item("OpenAlex",1),item("OpenAlex",2))});
 assert.equal(state(q,"corresponding"),"same");
 assert.equal(q.summary.differences,0);
 for(const a of q.authors.slice(0,2)){
  assert.deepEqual([...a.roles].sort(),["cocorresponding","corresponding"])
 }
 assert.deepEqual(q.authors[2].roles,[])
});

test("missing and partial metadata are explicitly different from conflicting lists",()=>{
 assert.equal(state(P.compare({names,registry:registry()}),"corresponding"),"unknown");
 const partial=item("OpenAlex",1,"corresponding","partial");
 const missing=P.compare({names,registry:registry(partial)});
 assert.equal(state(missing,"corresponding"),"unresolved");
 assert.equal(missing.items[0].position,null);
 assert.equal(missing.items[0].reason,"partial");
 const q=P.compare({names,registry:registry(item("JATS",3),partial)});
 assert.equal(state(q,"corresponding"),"single");
 assert.equal(q.summary.differences,0);
 assert.deepEqual(q.authors[2].roles,["corresponding"]);
 assert.deepEqual(q.authors[0].roles,[]);
 assert.equal(q.summary.unresolved,1)
});

test("a partial source cannot create a disagreement and a changed catalog cannot reuse a review",()=>{
 const catalog=registry(item("JATS",3),item("OpenAlex",1),item("OpenAlex",2,"corresponding","partial"));
 const compare=()=>({...P.compare({names,tex,pdf,registry:catalog}),registry:catalog.names.slice()});
 const facts=compare(),reviews=facts.items.map(({id})=>({id,state:"uncertain",note:"Check coverage"}));
 const doc={schema:"authorship/1",facts,reviews};
 assert.equal(state(facts,"corresponding"),"same");
 assert.equal(facts.summary.differences,0);
 assert.equal(facts.summary.unresolved,1);
 assert.ok(facts.comparisons.find(x=>x.kind==="corresponding").sources.find(s=>s.origin==="OpenAlex").partial);
 assert.deepEqual(P.restore(doc,compare()),reviews);
 catalog.items[0].source+="/updated";
 assert.throws(()=>P.restore(doc,compare()),/different/);
 catalog.items[2].coverage="ok";
 const completed=compare();
 assert.equal(state(completed,"corresponding"),"different");
 assert.equal(completed.summary.unresolved,0);
 assert.throws(()=>P.restore(doc,completed),/different/)
});

test("different rosters and per-entry positions cannot borrow the current byline order",()=>{
 const other=[names[2],names[1],names[0]];
 const q=P.compare({names:other,tex,registry:registry(item("JATS",2))});
 assert.ok(q.warnings.includes("registry_order")&&q.warnings.includes("tex_order"));
 assert.ok(q.items.every(x=>x.reason==="order"&&x.position===null));
 assert.ok(q.authors.every(x=>!x.roles.length));
 const bad=P.compare({names,registry:registry({...item("JATS",2),position:3})});
 assert.equal(bad.items[0].reason,"order");
 assert.equal(bad.items[0].sourcePosition,3);
 const incomplete=P.compare({names,tex:{...tex,notes:["Unknown macro"]}});
 assert.ok(incomplete.warnings.includes("tex_partial"));
 assert.ok(incomplete.items.every(x=>x.position===null))
});

test("repeated normalized names, missing identities and lone PDF markers stay unbound",()=>{
 const roster=[names[0],"  ADA   DEMO  ",names[2]];
 const result=P.compare({names:roster,registry:{names:roster,items:[item("JATS",1),item("OpenAlex",2)]}});
 assert.ok(result.warnings.includes("duplicate_names"));
 assert.deepEqual(result.items.map(e=>e.reason),["repeated","no_name"]);
 assert.ok(result.authors.every(a=>a.roles.length===0));
 const unbound=P.compare({names:[],pdf:D.scan(["* These authors contributed equally."],[])});
 assert.equal(unbound.summary.unresolved,1);
 assert.equal(state(unbound,"equal"),"unresolved");
 assert.equal(unbound.unbound[0].kind,"equal");
 assert.equal(unbound.items.length,0);
 assert.equal(unbound.authors.length,0)
});

test("an unmatched PDF footnote makes only that role partial, suppressing agreement and disagreement",()=>{
 const lines=page.lines.map(row=>row.text);
 const extra=D.scan([...lines,"# These authors contributed equally."],names);
 const q=P.compare({names,tex,pdf:extra});
 assert.equal(q.summary.unresolved,1);
 assert.equal(q.unbound[0].kind,"equal");
 assert.equal(state(q,"equal"),"single");
 assert.equal(state(q,"corresponding"),"same");
 const row=q.comparisons.find(x=>x.kind==="equal").sources.find(s=>s.origin==="PDF");
 assert.ok(row.partial);
 assert.deepEqual(row.positions,[1,2]);
 const other=P.compare({names,pdf:extra,registry:registry(item("JATS",3,"equal"))});
 assert.equal(state(other,"equal"),"single");
 assert.equal(other.summary.differences,0);
 assert.equal(state(P.compare({names,pdf:extra}),"equal"),"unresolved")
});

test("only matching inputs restore notes, independently of object key order",()=>{
 const r=report(),stored=JSON.parse(JSON.stringify(r));
 stored.facts=Object.fromEntries(Object.entries(stored.facts).reverse());
 const loaded=P.restore(stored,r.facts);
 assert.deepEqual(loaded,r.reviews);
 loaded[0].note="Independent review";
 assert.notEqual(stored.reviews[0].note,loaded[0].note);
 for(const change of [
  f=>{f.pdf.sha256=hash("other PDF")},f=>{f.pdf.layout=hash("new boxes")},
  f=>{f.tex.sha256=hash(T.demo+"\n% new version")},f=>{f.title+=" v2"},
  f=>{f.items[0].line++},f=>{f.items[1].kind="cofirst"},f=>{f.items[0].basis="altered"},
  f=>{f.items.reverse()},f=>{f.authors[1].roles.push("cofirst")},f=>{f.summary.entries++}
 ]){
  const next=structuredClone(stored);change(next.facts);
  assert.throws(()=>P.restore(next,r.facts),/different/)
 }
 assert.throws(()=>P.restore({...stored,schema:"authorship/other"},r.facts),/different/)
});

test("review import rejects duplicate or reordered IDs, missing rows, bad states and malformed notes",()=>{
 const r=report();
 for(const change of [a=>a.reverse(),a=>a.pop(),a=>a.push(a[0]),a=>{a[0]=null},
   a=>{a[1].id=1},a=>{a[0].id="1"},a=>{a[0].state="unrecognized"},
   a=>{a[0].note={}},a=>{a[0].note="x".repeat(701)}]){
  const next=structuredClone(r);change(next.reviews);
  assert.throws(()=>P.restore(next,r.facts),/review/)
 }
});

test("truncated PDF extraction never establishes agreement with another source",()=>{
 const partial=D.scan([...D.demo,"a".repeat(4097)],names);
 assert.ok(partial.notes.length);
 const f=P.compare({names,tex,pdf:partial});
 assert.equal(state(f,"corresponding"),"single");
 assert.equal(f.summary.differences,0)
});

test("browser script globals produce the same comparison without Node dependencies",()=>{
 const c=vm.createContext({}, {codeGeneration:{strings:false,wasm:false}});
 for(const file of ["tex_roles","pdf_roles","role_demo","proof_model"]){
  vm.runInContext(src(file),c,{timeout:2000})
 }
 const result=vm.runInContext(`(()=>{
  const tex=TexRoles.scan(TexRoles.demo),names=tex.names;
  const pdf=PdfRoles.scan(RoleDemoPage.lines.map(x=>x.text),names);
  return JSON.stringify(RoleProof.compare({names,tex,pdf}))
 })()`,c,{timeout:2000});
 assert.deepEqual(JSON.parse(result),JSON.parse(JSON.stringify(P.compare({names,tex,pdf}))))
});
