const assert=require("node:assert/strict"),test=require("node:test");
const {createHash}=require("node:crypto");
const D=require("./parallel_docs.js");
const sha=async text=>createHash("sha256").update(text).digest("hex");
const prep=(...pages)=>D.prepare({kind:"text",pages,locator:" title "},{},sha);
test("page and line positions survive trimming, CRLF, reference exclusion",async()=>{
 const a=await prep("\n  one \r\ntwo\r\n\nthree","four\nV. 参考文献：\n[1]","five");
 assert.deepEqual(a.texts,["one\ntwo","three","four"]);
 assert.equal(a.metadata.locator,"title");
 assert.deepEqual(a.metadata.excluded,{page:2,line:2});
 assert.equal(a.metadata.pages,3);
 assert.deepEqual(a.metadata.segments.map(s=>[s.page,s.from,s.to]),[[1,2,3],[1,5,5],[2,1,1]]);
 assert.equal(a.metadata.segments[1].sha256,await sha("three"));
 const b=D.parts(["a\nb\nreferences\n[1]"],{mode:"line",omit:false});
 assert.deepEqual(b.segments.map(s=>s.text),["a","b","references","[1]"]);
});
test("split keeps a surrogate pair intact and does not silently drop text",()=>{
 const line="a".repeat(1999)+"🦊"+"b".repeat(1899);
 const {segments}=D.parts([line]);
 assert.deepEqual(segments.map(s=>s.part),[1,2]);
 assert.ok(segments[1].text.startsWith("🦊"));
 assert.equal(segments.map(s=>s.text).join(""),line);
 assert.throws(()=>D.parts(["references\nhello"]),{code:"empty"});
 assert.throws(()=>D.parts(["a".repeat(480001)]),{code:"large"});
 assert.throws(()=>D.parts(["a\n\n".repeat(241)]),{code:"count"});
});
async function sample(){
 const a=await prep("甲","乙"),b=await prep("X","Y");
 const doc={schema:"semantic-pairs/1",model:"test",leftHashes:a.hashes,rightHashes:b.hashes,
  leftTruncated:[0],rightTruncated:[],pairs:[{a:0,b:0,score:.9},{a:0,b:1,score:.1},{a:1,b:0,score:0},{a:1,b:1,score:-.1}]};
 return {a,b,doc}
}
test("segment order & every hash must agree",async()=>{
 const {a,b,doc}=await sample();
 assert.deepEqual(D.input(a,b),{schema:"paragraphs/1",left:["甲","乙"],right:["X","Y"]});
 assert.deepEqual(D.semantic(doc,a,b).pairs,doc.pairs);
 const changed=await prep("甲","甲"),reversed=await prep("Y","X");
 assert.throws(()=>D.semantic(doc,changed,b),{code:"binding"});
 assert.throws(()=>D.semantic(doc,a,reversed),{code:"binding"});
});
test("invalid, duplicate and partial results cannot look complete",async()=>{
 const {a,b,doc}=await sample(),p=doc.pairs;
 for(const bad of [{leftTruncated:[1,1]},{rightTruncated:[2]},{pairs:p.slice(1)},
   {pairs:[...p.slice(0,3),p[0]]},{pairs:[...p.slice(0,3),{a:1,b:1,score:1.1}]},
   {pairs:[...p.slice(0,3),{a:{toString:0},b:1,score:.1}]}]){
  assert.throws(()=>D.semantic({...doc,...bad},a,b),{code:"shape"});
 }
});
test("review follows exact pair across methods, cosine zero remains a score",async()=>{
 const {a,b,doc}=await sample(),lex={pairs:[{a:1,b:0,score:.34}]};
 const prev=D.merge(a,b,lex);prev[0].review={state:"distinct",note:"opposite"};
 const rows=D.merge(a,b,lex,D.semantic(doc,a,b),prev);
 assert.equal(rows[0].review.note,"opposite");assert.equal(rows[0].cosine,0);
 assert.equal(rows[0].lexical.score,.34);assert.equal(rows[1].review.note,"");
 assert.deepEqual(D.summarize(rows),{total:4,lexicalOnly:0,both:1,modelOnly:3,reviewed:1});
});
