"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {spawnSync}=require("node:child_process");
const vm=require("node:vm");
const P=require("./pdf_roles.js");
const names=["Ada Demo","Bo Example","Cy Fixture"];
const pairs=r=>r.items.map(x=>[x.name,x.kind]);
const scan=rows=>P.scan(rows,names);
test("the browser and Node agree on fictional author and declaration lines",()=>{
 const ctx=vm.createContext({});
 vm.runInContext(readFileSync(require.resolve("./pdf_roles.js"),"utf8"),ctx);
 const out=scan(P.demo);
 assert.equal(vm.runInContext('JSON.stringify(PdfRoles.scan(PdfRoles.demo,["Ada Demo","Bo Example","Cy Fixture"]))',ctx),JSON.stringify(out));
 assert.deepEqual(out.items.map(r=>[r.name,r.kind,r.authorLine,r.line,r.end,r.marker]),[
  [names[0],"equal",5,23,23,"*"],[names[1],"equal",6,23,23,"*"],[names[2],"corresponding",7,24,24,""]]);
 assert.deepEqual(out.unbound,[])
});
test("real pdftotext bbox lines from demo_paper.build() retain the source anchors",t=>{
 const run=spawnSync(process.env.BYLINE_PYTHON||(process.platform==="win32"?"python":"python3"),
  ["-B","-X","utf8","-c",[
   "import demo_paper, subprocess as sp, shutil, json, sys, xml.etree.ElementTree as ET",
   "if not shutil.which('pdftotext'):sys.exit(77)",
   "data=sp.check_output(['pdftotext','-f','1','-l','1','-cropbox','-bbox-layout','-enc','UTF-8','-','-'],input=demo_paper.build(),timeout=10)",
   "print(json.dumps([' '.join(w.text or '' for w in n) for n in ET.fromstring(data).iter() if n.tag.endswith('line')]))"
  ].join("\n")],{cwd:__dirname,encoding:"utf8",timeout:15000});
 if(run.status===77){t.skip("Install Poppler for this test");return}
 assert.equal(run.status,0,run.error?.message||run.stderr);
 const lines=JSON.parse(run.stdout),r=scan(lines);
 assert.deepEqual(pairs(r),pairs(scan(P.demo)));
 for(const item of r.items){
  assert.ok(lines[item.authorLine-1].includes(item.name));
  assert.equal(lines[item.line-1].trim(),item.basis);
  assert.ok(item.authorLine<item.line)
 }
});
test("co-first, equal and corresponding remain different roles",()=>{
 const line="Ada Demo1,*†, Bo Example2,* and Cy Fixture†";
 const result=scan([line,"Abstract","* These authors are co-first authors.","† Co-corresponding authors."]);
 assert.deepEqual(pairs(result),[[names[0],"cofirst"],[names[1],"cofirst"],[names[0],"cocorresponding"],[names[2],"cocorresponding"]]);
 assert.deepEqual(pairs(scan([line,"* These authors contributed equally to this work."])),[[names[0],"equal"],[names[1],"equal"]]);
 assert.deepEqual(pairs(scan([line,"* Joint last authors."])),[[names[0],"colast"],[names[1],"colast"]]);
});
test("Chinese names and statements, CJK spaces, full-width punctuation",()=>{
 const r=P.scan(["示 例 甲＊、示例乙＊、示例丙†","摘要","＊ 示例甲与示例乙为共同第一作者。","† 实验室","通 讯 作 者：示例丙。"],["示例甲","示例乙","示例丙"]);
 assert.deepEqual(pairs(r),[["示例甲","cofirst"],["示例乙","cofirst"],["示例丙","corresponding"]]);
 assert.deepEqual(pairs(P.scan(["甲甲、乙乙貢獻相同。","通訊作者：乙乙"],["甲甲","乙乙"])),[["甲甲","equal"],["乙乙","equal"],["乙乙","corresponding"]]);
});
test("no author roster, no attachment even on direct statements",()=>{
 const r=P.scan(P.demo);
 assert.deepEqual(r.items,[]);assert.deepEqual(r.unbound.map(v=>v.line),[23,24]);assert.ok(r.notes.length)
});
test("overlapping and repeated names never match by suffix, prefix or order",()=>{
 assert.deepEqual(pairs(P.scan(["Corresponding author: Ada Demo"],["Ada","Demo",...names])),[[names[0],"corresponding"]]);
 for(const list of [["Ada"],["Demo"],["Ada Demo","ADA  DEMO"]]){
  const r=P.scan(["Corresponding author: Ada Demo"],list);
  assert.equal(r.items.length,0);assert.equal(r.unbound.length,1)
 }
 assert.equal(scan(["Ada Demo*","Ada Demo†","* Corresponding author."]).items.length,0)
});
test("ambiguous markers, split text, qualified statements and collisions remain unbound",()=>{
 for(const rows of [
  ["Ada Demo*","* Lab of examples","* Corresponding author"],
  ["Ada Demo*","* Corresponding author","* Corresponding author"],
  ["Ada Demo*","* Corresponding author: Bo Example."],
  ["Ada Demo*","Bo Example*","* Corresponding author"],
  ["Ada Demo*","Inconsistent List*","* Corresponding author"],
  ["Ada Demo*","* Corresponding author: Bo Example and Unknown"],
  ["Ada Demo*","* These authors contributed equally."],
  ["Ada Demo*","* Ada Demo is not the corresponding author."],
  ["Ada Demo*","* No corresponding author."],
  ["Ada Demo*","* Corresponding author?"],
  ["Ada Demo*","* Corresponding author: Cy Fixture. Ada Demo and Bo Example contributed equally."],
  ["Abstract","Ada Demo*","* Corresponding author"],
  ["Ada Demo","*","* Corresponding author"],
  ["Ada Demo","Corresponding author:","Cy Fixture"],
  ["Ada Demo*","* Corresponding author:","Cy Fixture"],
  ["* Corresponding author","Cy Fixture*"],
  ["Ada Demo*Bo Example†","* Corresponding author"],
  ["Ada Demo†","* Corresponding author."],
  ["Ada Demo*","*","* Corresponding author."],
  ["Ada Demo*","* Co-first authors: Ada Demo and Bo Example"],
  ["Corresponding author: Not Ada Demo"],
  ["通讯作者不是示例甲"],
  ["Ada Demo","Unknown and Bo Example contributed equally."]
 ]){
  const r=scan(rows);assert.deepEqual(r.items,[],JSON.stringify(rows));assert.ok(r.unbound.length,JSON.stringify(rows))
 }
});
test("emails, affiliations, order, numeric superscripts and unsupported symbols are insufficient",()=>{
 for(const s of ["Lab A", "Ada Demo¹ and Bo Example²", "Last author: Cy Fixture", "ada@example.invalid","* Contact fixture@example.invalid"]){
  assert.equal(scan([s]).items.length,0)
 }
 assert.equal(scan(["Ada Demo1","1 Corresponding author"]).items.length,0);
 assert.equal(scan(["Corresponding author: fixture@example.invalid"]).items.length,0);
 assert.equal(scan(["Ada Demo**","* Corresponding author"]).items.length,0)
});
test("a shared numeral cannot distinguish a contribution note from affiliation 1",()=>{
 for(const [authors,lab,equal,first] of [
  [names,"Fictional lab","These authors contributed equally.","Joint first authors."],
  [["示例甲","示例乙","示例丙"],"示例实验室","同等贡献。","共同第一作者。"]
 ]){
  for(const digit of ["1","１","¹","₁"]){
   const rows=[...authors.map(name=>name+digit),"1 "+lab];
   for(const [kind,note] of [["equal",equal],["cofirst",first]]){
    const statement=digit+" "+note;
    const r=P.scan([...rows,statement],authors);
    assert.deepEqual(r.items,[],statement);
    assert.deepEqual(r.unbound.map(v=>[v.line,v.kind,v.basis]),[[5,kind,statement]])
   }
  }
 }
});
test("explicit names or distinct stars bind only the two authors sharing the note",()=>{
 for(const [authors,lab,note,kind] of [
  [names,"1 Fictional lab","Ada Demo and Bo Example contributed equally.","equal"],
  [["示例甲","示例乙","示例丙"],"１ 示例实验室","＊ 共同第一作者。","cofirst"]
 ]){
  const star=kind==="cofirst"?"＊":"";
  const rows=[authors[0]+"¹"+star,authors[1]+"１"+star,authors[2]+"₁",lab,note];
  const r=P.scan(rows,authors);
  assert.deepEqual(pairs(r),[[authors[0],kind],[authors[1],kind]]);
  assert.deepEqual(r.items.map(v=>[v.authorLine,v.line]),[[1,5],[2,5]]);
  assert.deepEqual(r.unbound,[])
 }
});
test("reject invalid types and oversized inputs rather than hiding truncation",()=>{
 for(const args of [[{},[]],[[1],[]],[[],[{}]],[[null],[]],[["x"],null]])assert.throws(()=>P.scan(...args));
 assert.throws(()=>P.scan(Array(4097).fill("")));
 assert.throws(()=>P.scan(["z".repeat(524289)]));
 assert.throws(()=>P.scan([],Array(513).fill("A")));
 const r=scan(["Ada Demo*","x".repeat(4097),"* Corresponding author."]);
 assert.equal(r.items.length,0);assert.ok(r.notes.length)
});
test("bounded work on repeated markers and long prefix collisions", {timeout:10000},()=>{
 const roster=Array.from({length:512},(_,n)=>"A".repeat(200)+n);
 const r=P.scan(Array(128).fill("*".repeat(4000)+"Corresponding author."),roster);
 assert.equal(r.items.length,0);
 assert.ok(r.unbound.length<=512);
 const capped=scan(Array(4096).fill("Corresponding author: Cy Fixture"));
 assert.equal(capped.items.length,512);
 assert.ok(capped.notes.length)
});
