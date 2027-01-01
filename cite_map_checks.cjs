"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict");
const M=require("./cite_map.js");
const parse=(text,opts)=>M.analyze(text.split("\f"),opts);
const checks={title:"match",author:"omitted",year:"match"};
function snapshot(doi="10.0000/fold"){
 return {schema:"references/1",checked_at:"2025-01-02T00:00:00Z",demo:false,
  rows:[{input:{doi,title:"Example title",author:"",year:"2020"},state:"matched",checks,
   candidates:[{doi,title:"Example title",years:["2020"],authors:["A. Example"],checks}]}]}
}
const paper="The clock [1].\nReferences\n[1] Original string. https://doi.org/10.0000/FOLD.";
test("fictional walkthrough distinguishes five signals and retains both sides",()=>{
 const r=M.analyze(M.sample);
 assert.equal(r.demo,true);
 assert.equal(r.schema,"cite-map/1");
 assert.ok(Number.isFinite(Date.parse(r.generated)));
 assert.deepEqual(r.summary,{total:9,spans:5,entries:6,duplicateKeys:1,attached:0,
  linked:4,missing:1,duplicate:1,uncertain:2,unknown:0,unseen:1,mentions:6});
 assert.deepEqual(r.rows.slice(0,4).map(row=>row.number),[1,3,4,5]);
 assert.equal(r.rows[0].context.marker,"[1, 3–5]");
 assert.deepEqual(r.entries[0].mentions,[0,6]);
 assert.equal(r.rows[7].page,2);
 assert.deepEqual(r.rows[7].entryIds,[1,2]);
 assert.equal(r.rows.at(-1).number,6);
 assert.equal(r.rows.at(-1).type,"entry");
 assert.deepEqual(r.rows[7].review,{state:"pending",note:""})
});
test("page, line and UTF-16 column survive Unicode, fullwidth labels and page breaks",()=>{
 const r=parse("Intro\r\n🌱 Flight ［３、３］.\fIV. 參考文獻：\r\n  ［３］ Beginning.\fcontinued\nAppendix A\n[1] ignored");
 const [a]=r.rows,[b]=r.entries;
 assert.equal(r.rows.length,1);assert.equal(a.column,11);
 assert.equal(a.page,1);assert.equal(a.line,2);
 assert.equal(a.context.marker,"［３、３］");assert.equal(a.state,"linked");
 assert.equal(b.page,2);assert.equal(b.column,3);assert.equal(b.endPage,3);
 assert.equal(b.text,"  ［３］ Beginning.\ncontinued");
 assert.equal(r.entries.length,1)
});
test("brackets with ranges, adjacent markers and numbered bibliography styles",()=>{
 const r=parse("Prior work [1-2; 4][3].\n参考文献\n1. One\n2、 Two\n(3) Three\n4) Four");
 assert.equal(r.summary.spans,2);assert.equal(r.summary.linked,4);
 assert.deepEqual(r.rows.map(row=>row.number),[1,2,4,3])
});
test("formulae, intervals, years, ordinals and unsupported lists stay unbound",()=>{
 const r=parse("x [1] = 3; CI [1,2], Eq. [1], 图【2】, [2019].\n[2]\nThe clock [8–3] [0.2, 0.3] [1-9999] [0] [3-54].\nReferences\n[1] Item\n[2] Another");
 assert.equal(r.summary.uncertain,11);
 assert.equal(r.summary.linked+r.summary.missing+r.summary.unseen,0);
 assert.equal(r.summary.unknown,2);
 assert.ok(r.rows.filter(x=>x.type==="mention").every(x=>!x.entryIds.length));
 assert.ok(r.entries.every(x=>x.possible.length))
});
test("incomplete text boxes keep citation gaps unresolved without a false page limit",()=>{
 const r=parse("Observe [1].\nReferences\n[2] Fixture.",{kind:"pdf",layoutPartial:true});
 assert.equal(r.source.layoutPartial,true);assert.equal(r.source.truncated,false);
 assert.equal(r.source.coverage,"partial");assert.equal(r.summary.missing+r.summary.unseen,0)
});
test("missing or incomplete sections leave gaps unresolved",()=>{
 for(const [text,coverage,truncated] of [
  ["Prior work [1]","no_heading",false],
  ["Prior work [1]\nReferences\nExample (2019).","no_keys",false],
  ["Prior work [1]\nReferences\n[a] A\n[2] Another","partial",false],
  ["Prior work [1]\nReferences\n[2] Item","partial",true]
 ]){
  const r=parse(text,{truncated});
  assert.equal(r.source.coverage,coverage);assert.equal(r.summary.missing+r.summary.unseen,0);
  assert.equal(r.rows[0].state,"unknown")
 }
 assert.equal(parse("Author (2000).\nReferences\n[1] Item").rows[0].state,"unknown");
 assert.equal(parse("Prior work [2].\nReferences\n[2]").rows[0].state,"unknown")
});
test("hostile-looking text remains literal, marker order is stable",()=>{
 const r=parse("Literal <script> [5].\nReferences\n[5] <b>hi</b>\n[2] Q\n[2] R");
 assert.equal(r.entries[0].text,"[5] <b>hi</b>");
 assert.equal(r.summary.duplicateKeys,1);assert.equal(r.summary.duplicate,2)
});

test("only a unique DOI reuses imported field comparisons and their provenance",()=>{
 const s=snapshot("doi:10.0000/fold"),opts={kind:"pdf",sha256:"source",locator:"page label",snapshot:s,snapshotSha256:"snapshot"};
 const r=parse(paper,opts);
 assert.equal(r.summary.attached,1);
 assert.deepEqual(r.source.references,{sha256:"snapshot",demo:false,checked_at:s.checked_at});
 assert.equal(r.source.locator,"page label");assert.equal(r.source.sha256,"source");
 assert.equal(r.entries[0].reference.indexed.title,"Example title");
 assert.equal(r.entries[0].reference.checks.author,"omitted");
 assert.equal(r.entries[0].text,paper.split("\n")[2]);
 assert.equal(r.rows[0].state,"linked");
 assert.ok(!("supports" in r.rows[0]))
});
test("ambiguous, title-only, unavailable and inconsistent records cannot import checks",()=>{
 const state=(s,text=paper)=>parse(text,{snapshot:s}).entries[0].reference.state;
 const two=snapshot();two.rows.push(two.rows[0]);
 assert.equal(state(two),"repeated_row");
 assert.equal(state(snapshot(),paper+"\n[2] Duplicate. 10.0000/fold"),"repeated_doi");
 assert.equal(state(snapshot(),paper+" 10.0000/other"),"multiple_dois");
 assert.equal(state(snapshot(),"Prior [1]\nReferences\n[1] Example title."),"no_doi");
 const title=snapshot();title.rows[0].input.doi="";
 assert.equal(state(title),"no_row");
 const missing=snapshot();missing.rows[0].state="not_indexed";missing.rows[0].candidates=[];
 assert.equal(state(missing),"not_indexed");
 const foreign=snapshot();foreign.rows[0].candidates[0].doi="10.0000/unrelated";
 assert.equal(state(foreign),"unverified");
 const malformed=snapshot();malformed.rows[0].checks={...checks,title:"different"};
 assert.equal(state(malformed),"unverified")
});
test("a resolver can break after 10. without making a list item a DOI",()=>{
 for(const resolver of ["https://doi.org/","http://dx.doi.org/"]){
  const line=resolver+"10.\n   1234/part.05";
  const r=parse("Study [1].\nReferences\n[1] "+line,{snapshot:snapshot("10.1234/part.05")});
  assert.equal(r.summary.attached,1);
  assert.deepEqual(r.entries[0].dois,["10.1234/part.05"]);
  assert.equal(r.entries[0].text,"[1] "+line);
  assert.equal(r.entries[0].endLine,4)
 }
 for(const text of ["10.\n2024/05","https://doi.org/10.\n\n2024/05","https://doi.org/10.\f2024/05",
                   "https://doi.org/10.\n2024/05 Another field","https://example.org/10.\n2024/05"]){
  assert.equal(parse("Study [1].\nReferences\n[1] "+text,{snapshot:snapshot("10.2024/05")}).summary.attached,0)
 }
});
test("numeric line after a suffix period can be either a page or part of the identifier",()=>{
 for(const [part,rest] of [["part.","2024"],["part.","2020.108046"],["j.","t.2023.5"],
                           ["part_","26"],["part(2001)","058%3C1341:OPPITV%3E2.0.CO;2"]]){
  const prefix="10.0000/"+part, short=prefix.replace(/\.$/,"");
  for(const saved of [short,prefix+rest]){
   const text="[1] https://doi.org/"+prefix+"\n"+rest;
   const r=parse("Study [1].\nReferences\n"+text,{snapshot:snapshot(saved)});
   assert.equal(r.summary.attached,0);
   assert.equal(r.entries[0].reference.state,"unverified");
   assert.deepEqual(r.entries[0].dois,[]);
   assert.equal(r.entries[0].text,text)
  }
 }
});
test("ordinary text, decorated page numbers and new references stay independent",()=>{
 for(const line of ["Another field", "2024 edition","-2-","[2] 10.0000/other","2. Another paper","Appendix"]){
  const r=parse(paper+"\n"+line,{snapshot:snapshot()});
  assert.equal(r.summary.attached,1,line)
 }
 const r=parse(paper+"\n10.0000/other",{snapshot:snapshot()});
 assert.equal(r.entries[0].reference.state,"multiple_dois")
});
test("recognize a complete SICI tail after its marker, never its partial snapshot",()=>{
 const prefix="10.1002/(SICI)",rest="1521-3951(199911)216:1<135::AID-PSSB135>3.0.CO;2-#";
 const full=prefix+rest, url="https://doi.org/"+prefix+"\n"+encodeURIComponent(rest);
 const read=(s,doi)=>parse("Study [1].\nReferences\n[1] "+s,{snapshot:snapshot(doi)});
 assert.equal(read(url,prefix).summary.attached,0);
 assert.equal(read(url,full).summary.attached,1);
 assert.equal(read(url.split("%3C")[0],prefix).summary.attached,0);
 assert.equal(read(url.replace("\n","\f"),full).summary.attached,0)
});
test("parenthesized codes and dotted words do not donate a snapshot to the prefix",()=>{
 for(const [prefix,tail] of [["a(81)","90108-5"],["cran.","package.example"],["pkg.bio.","Library"]]){
  const p="10.0000/"+prefix;
  for(const saved of [p.replace(/\.$/,""),p+tail]){
   const r=parse("Study [1].\nReferences\n[1] https://doi.org/"+p+"\n"+tail,{snapshot:snapshot(saved)});
   assert.equal(r.summary.attached,0);
   assert.equal(r.entries[0].reference.state,"unverified")
  }
 }
});
test("a wrapped suffix can include a parenthesized number",()=>{
 const doi="10.0000/0045-7930(73)90027-3";
 const r=parse("Study [1].\nReferences\n[1] https://doi.org/10.0000/\n0045-7930(73)90027-3",{snapshot:snapshot(doi)});
 assert.equal(r.summary.attached,1);
 assert.deepEqual(r.entries[0].dois,[doi])
 const earlier=parse("Study [1].\nReferences\n[1] https://doi.org/10.\n0000/0045-7930(73)90027-3",{snapshot:snapshot(doi)});
 assert.equal(earlier.summary.attached,1)
});
test("wrapped DOI does not inherit the short identifier's evidence",()=>{
 const read=(s,d)=>parse("Paper [1].\nReferences\n[1] "+s,{snapshot:snapshot(d)});
 for(const prefix of ["10.0000/part-","10.0000/part/","10.0000/"]){
  for(const gap of ["\n","\r\n  "]){
   const text=prefix+gap+"2",id=prefix+"2",r=read(text,id);
   assert.equal(r.summary.attached,1);
   if(prefix.endsWith("-"))assert.equal(read(text,prefix).summary.attached,0);
   assert.deepEqual(r.entries[0].dois,[id]);
   assert.equal(r.entries[0].endLine,4)
  }
 }
 const r=read("10.0000/part-\n10.0000/other","10.0000/part-");
 assert.equal(r.entries[0].reference.state,"multiple_dois")
});
test("a page footer does not extend an otherwise complete DOI",()=>{
 const id="10.0000/part";
 const r=parse("Study [1].\nReferences\n[1] "+id+"\n-2-",{snapshot:snapshot(id)});
 assert.equal(r.summary.attached,1)
});
test("a possible page number never completes an identifier across a page or section gap",()=>{
 for(const gap of ["\f","\n\n"]){
  for(const doi of ["10.0000/part-","10.0000/part-2"]){
   const r=parse("Paper [1].\nReferences\n[1] 10.0000/part-"+gap+"2",{snapshot:snapshot(doi)});
   assert.equal(r.summary.attached,0);
   assert.deepEqual(r.entries[0].dois,[])
  }
 }
});
test("legacy suffixes never inherit a prefix's field comparisons",()=>{
 const prefix="10.1002/(SICI)1521-3951(199911)216:1";
 const doi=prefix+"<135::AID-PSSB135>3.0.CO;2-#";
 const encoded="https://doi.org/"+encodeURIComponent(doi).replace("%2F","/");
 const report=(text,row)=>parse("Study [1].\nReferences\n[1] "+text,{snapshot:row});
 for(const value of [doi,encoded,"https://doi.org/"+doi.replace("#","%23"),
                      doi.replace("<","\n<"),encoded.replace("%3C","\n%3C")]){
  const r=report(value+".",snapshot(doi));
  assert.deepEqual(r.entries[0].dois,[doi.toLowerCase()]);
  assert.equal(r.summary.attached,1);
  assert.equal(r.entries[0].text,"[1] "+value+".");
  assert.equal(report(value,snapshot(prefix)).summary.attached,0);
  assert.equal(report(value,snapshot(doi.replace("135::","136::"))).summary.attached,0)
 }
 assert.equal(report(prefix+"<135::",snapshot(prefix)).summary.attached,0);
 assert.equal(report(prefix+"\n<135::",snapshot(prefix)).summary.attached,0);
 assert.equal(report(doi+"\n[2] "+encoded,snapshot(doi)).entries[0].reference.state,"repeated_doi");
});
test("compare complete structured DOI fields and count encoded alternatives",()=>{
 const id="10.1234/a+b", link="https://dx.doi.org/10.1234%2Fa%2Bb";
 const compare=(value,s)=>parse("Study [1].\nReferences\n[1] "+value,{snapshot:s}).entries[0].reference.state;
 assert.equal(compare(id,snapshot(id+".")),"no_row");
 const foreign=snapshot(id);foreign.rows[0].candidates[0].doi=id+".";
 assert.equal(compare(id,foreign),"unverified");
 assert.equal(compare(link,snapshot(id)),"attached");
 assert.equal(compare(id,snapshot(link)),"attached");
 assert.equal(compare("<"+link+">.",snapshot(id)),"attached");
 assert.equal(compare(id+" "+link,snapshot(id)),"attached");
 assert.equal(compare(id+" https://doi.org/10.1234%2Fdef",snapshot(id)),"multiple_dois");
 const both=snapshot(id);both.rows.push(snapshot(link).rows[0]);
 assert.equal(compare(id,both),"repeated_row");
 for(const other of ["10.1234/b%25FF", "10.1234/b%ZZ","10.1234/b<1::","https://doi.org/10.1234/b?x=1"]){
  assert.notEqual(compare(id+" "+other,snapshot(id)),"attached")
 }
});

test("examples cannot be merged with a non-demo snapshot or unsupported JSON",()=>{
 const s=snapshot();
 assert.throws(()=>M.analyze(M.sample,{snapshot:s}),/示例/);
 s.demo=true;
 assert.throws(()=>parse(paper,{snapshot:s}),/示例/);
 assert.equal(M.analyze(M.sample,{snapshot:s}).summary.attached,1);
 for(const input of [{},[],{...s,rows:[null]},{...s,rows:[]}]){
  assert.throws(()=>parse(paper,{snapshot:input}),/references\/1/)
 }
});
test("bounded inputs reject empty sources, explosive ranges and duplicate fan-out",()=>{
 assert.throws(()=>parse("\n "),/粘贴/);
 assert.throws(()=>M.analyze(Array(161).fill("a")),/160/);
 assert.throws(()=>parse("\n".repeat(60000)),/60,000/);
 assert.throws(()=>parse("Prior [1-50]\n".repeat(81)),/4000/);
 assert.throws(()=>parse("Prior [1]\nReferences\n"+"[1] Duplicate\n".repeat(25)),/24/);
 assert.throws(()=>parse("Prior [1]\n".repeat(1001)+"References\n"+"[1] Duplicate\n".repeat(12)),/重复编号/)
});
