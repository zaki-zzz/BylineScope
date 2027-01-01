const test=require("node:test"),assert=require("node:assert/strict");
const {claims,entries,compare,prepare,doiKey}=require("./cv_diff.js");
const title="Folding a paper aeroplane",doi="10.0000/fiction";
const base={title,doi,year:"2024",venue:"ACL",byline:{position:2,count:3,track:"Workshop"}};
const doc=(works=[base])=>({schema:"works/1",pid:"demo/001",profile:"A. Demo",source:"synthetic",works});
function row(s,byline={},works=null){
 return compare(s,prepare(doc(works||[{...base,byline:{...base.byline,...byline}}]))).rows[0]
}
function explicit(kind,pos=2){return {kind,target:true,coverage:"ok",position:pos,origin:"fixture"}}
test("co-first contribution can coexist with a second slot",()=>{
 const r=row(title+", first author",{evidence:[explicit("cofirst")]});
 assert.equal(r.match,"context");
 assert.match(r.checks[0].note,/共同一作/);
 assert.equal(row(title+", co-first author",{evidence:[explicit("cofirst")]}).match,"aligned");
 assert.equal(row(title+", co-first author",{evidence:[explicit("equal")]}).match,"unknown")
});
test("no explicit track in a bare venue name",()=>{
 assert.equal(row(title+", ACL 2024").match,"located");
 assert.equal(row(title+", ACL Main Track").match,"different");
 assert.equal(row(title+", ACL Workshop").match,"aligned");
 assert.equal(row(title+", main conference",{track:"预印本"}).match,"context")
});
test("correction notices are directional, never proof of non-disclosure",()=>{
 const ev={type:"correction",direction:"updated-by",doi:doi+".2"};
 const r=row(title,{updates:{state:"found",items:[ev]}});
 assert.equal(r.match,"context");assert.equal(r.work.inbound[0].doi,ev.doi);
 assert.equal(row(title,{updates:{state:"found",items:[{...ev,direction:"update-to"}]}}).match,"located")
});
test("a preprint DOI cannot be replaced by a different DOI",()=>{
 const r=row(title+" 10.48550/arxiv.1234.56789 第一作者");assert.equal(r.match,"candidate");assert.equal(r.checks.length,0)
});
test("a DOI URL split after 10. keeps the correct CV work and both lines",()=>{
 const url="https://doi.org/10.\n0000/fiction";
 const r=row("[1] "+title+" "+url);
 assert.deepEqual([r.line,r.last,r.work?.doi],[1,2,doi])
});
test("an ambiguous numeric tail cannot silently confirm the shorter DOI in a CV",()=>{
 for(const tail of ["2024","part.12"]){
  const r=row("[1] "+title+" https://doi.org/"+doi+".\n"+tail);
  assert.equal(r.last,2);
  assert.equal(r.work,null);
  assert.deepEqual(r.checks,[])
 }
});
test("a wrapped DOI selects the same work and preserves its line range",()=>{
 const prefix="10.0000/part-",full=prefix+"2";
 const short={...base,doi:prefix},right={...base,doi:full,byline:{position:1,count:3}};
 for(const gap of ["\n","\n  ","\r\n"]){
  const s="[1] "+title+" First author "+prefix+gap+"2";
  const out=compare(s,prepare(doc([short,right]))).rows;
  assert.equal(out.length,1);
  assert.deepEqual([out[0].line,out[0].last,out[0].match,out[0].work.doi],[1,2,"aligned",full]);
  const other=row(s,{},[short]);
  assert.equal(other.work,null);assert.deepEqual(other.checks,[])
 }
 for(const next of ["[2] Next paper","10.0000/other","Another paper title","--- PDF 2 ---\n2"]){
  assert.equal(entries(title+" "+prefix+"\n"+next).length,2)
 }
});
test("a hyphen and digits moved to the next line stay with the DOI",()=>{
 const raw=title+" First author "+doi+"\n-2";
 assert.equal(row(raw).work,null);
 assert.equal(row(raw,{},[base,{...base,doi:doi+"-2"}]).work.doi,doi+"-2")
});
test("a Han suffix never falls back to a shorter DOI",()=>{
 const id=doi+"中文",text=title+" First author "+id;
 assert.equal(row(text).work,null);
 assert.deepEqual(row(text).checks,[]);
 assert.equal(row(text,{},[base,{...base,doi:id}]).work.doi,id)
});
test("a DOI suffix cannot transfer authorship checks to a prefix or title match",()=>{
 const prefix="10.1002/(sici)1521-3951(199911)216:1";
 const id=prefix+"<135::aid-pssb135>3.0.co;2-#";
 const text=value=>title+" "+value+" First author";
 for(const value of [id,"https://doi.org/"+encodeURIComponent(id),id.replace("<","\n<")]){
  const wrong=row(text(value),{},[{...base,doi:prefix}]);
  assert.equal(wrong.match,"candidate");
  assert.equal(wrong.work,null);
  assert.deepEqual(wrong.checks,[]);
  const right=row(text(value),{},[{...base,doi:id}]);
  assert.equal(right.basis,"DOI");
  assert.deepEqual(right.ids,[id]);
  assert.equal(right.work.doi,id)
 }
 for(const value of [prefix+"<135::",doi+" https://doi.org/10.1111%2Fother",doi+" 10.1234/ab%ZZ"]){
  const r=row(text(value));
  assert.equal(r.match,"candidate");
  assert.equal(r.work,null);
  assert.equal(r.checks.length,0)
 }
 const other=row(text(doi),{},[{...base,doi:doi+"."}]);
 assert.equal(other.match,"candidate");
 assert.equal(other.work,null)
});
test("multiple works and incomplete titles stay candidates",()=>{
 const extra={...base,doi:doi+"2"};
 assert.equal(row(title,{},[base,extra]).match,"candidate");
 assert.equal(row(title,{},[{...base,title:title+": a follow-up"}]).match,"candidate");
 assert.equal(row(title+" "+doi,{},[base,extra]).basis,"DOI");
 assert.equal(row(title+" "+doi,{},[base,base]).match,"candidate");
 assert.equal(row(title+" "+doi+" "+extra.doi,{},[base,extra]).match,"candidate");
 assert.equal(row("A different report "+extra.doi,{},[base,{...extra,title:"A very different extended title"}]).match,"unknown");
 assert.equal(row(title+" "+extra.doi,{},[base,{...extra,title:"A very different extended title"}]).match,"candidate")
});
test("different person, incomplete notes and conflicting correspondence",()=>{
 const details=[explicit("corresponding")];
 assert.equal(row(title+" 通讯作者",{evidence:details}).match,"aligned");
 assert.equal(row(title+" 通讯作者",{evidence:details,correspondenceDiffers:true}).match,"unknown");
 assert.equal(row(title+" 通讯作者",{evidence:[explicit("corresponding",1)]}).match,"unknown");
 assert.equal(row(title+" 通讯作者",{evidence:[{...details[0],coverage:"partial"}]}).match,"unknown")
});
test("rank tokens do not overlap, negations and questions stay unresolved",()=>{
 assert.deepEqual(claims("共同第一作者").positions,[]);
 assert.deepEqual(claims("第十一作者").positions,[11]);
 assert.deepEqual(claims("第二十二作者").positions,[22]);
 assert.deepEqual(claims("第 113 作者").positions,[113]);
 assert.equal(row(title+" 非一作").match,"unknown");
 assert.equal(row(title+" 我是第一作者？").match,"unknown");
 assert.equal(row(title+" 二作").match,"aligned");
 assert.equal(row(title+" 三作").match,"different")
});
test("title words are not extracted as role or track",()=>{
 const name="The First Author Workshop Problem";
 assert.equal(row(name,{},[{...base,title:name}]).match,"located")
});
test("boundaries, PDF page labels and wrapped citation fragments",()=>{
 const x=entries("--- PDF 1 ---\nPrivate\nPublications\n[1] A long title\n   a subtitle\n   doi:10.1111/ab\n--- PDF 2 ---\n[2] Other title\nEducation\nPrivate");
 assert.equal(x.length,2);assert.equal(x[0].page,1);assert.equal(x[0].last,6);assert.equal(x[1].page,2);
 assert(!JSON.stringify(x).includes("Private"));assert.equal(doiKey("https://doi.org/10.1111/Ab(2)."),"10.1111/ab(2)");
 assert.throws(()=>entries("x\n".repeat(301)));assert.throws(()=>entries("a".repeat(2501)))
});
test("the report omits unrelated records and private notes",()=>{
 const prepared=prepare(doc([{...base,review:"SECRET",dblp:"https://example.invalid/"},{...base,title:"Unused private work"}]));
 const result=JSON.stringify(compare(title,prepared));
 assert(!result.includes("SECRET"));assert(!result.includes("Unused private work"));assert(!result.includes("example.invalid"));
 assert.throws(()=>prepare({schema:"profile/1",works:[]}))
});
