"use strict";
const {test}=require("node:test"),assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const T=require("./tex_roles.js");
const raw=String.raw;
const rows=s=>T.scan(s).items.map(x=>[x.name,x.kind]);
test("demo retains both author and shared footnote anchors",()=>{
 const {names,items,notes}=T.scan(T.demo);
 assert.deepEqual(names,["Ada Demo","Bo Example","Cy Fixture"]);
 assert.deepEqual(items.map(x=>[x.authorLine,x.line,x.end,x.kind]),[[1,2,2,"equal"],[3,2,2,"equal"],[5,6,6,"corresponding"]]);
 assert.deepEqual(items.map(x=>x.markerLine),[2,4,6]);
 assert.equal(items[1].marker,"authornotemark[1]");
 assert.deepEqual(notes,[]);
 assert.deepEqual(T.scan("\uFEFF"+T.demo.replaceAll("\n","\r\n")),T.scan(T.demo))
});
test("thanks inside an author group only links its own segment",()=>{
 const s=raw`\author{
 Ada Demo\thanks{Joint first author.}
 \and Bo Example\thanks{These authors
 contributed equally.}
 \and Cy Fixture
}
\authornote{Corresponding author}`;
 const x=T.scan(s);
 assert.deepEqual(x.names,["Ada Demo","Bo Example","Cy Fixture"]);
 assert.deepEqual(rows(s),[["Ada Demo","cofirst"],["Bo Example","equal"]]);
 assert.equal(x.items[1].authorLine,3);assert.equal(x.items[1].end,4);
 assert.ok(x.notes.length)
});
test("Chinese declarations separate co-first, co-last, equal and correspondence",()=>{
 const s=raw`\author{示例甲\thanks{共同第一作者。}\and 示例乙\thanks{同等贡献。}
 \and 示例丙\thanks{共同通讯作者。}\and 示例丁\thanks{共同末位作者。}}`;
 assert.deepEqual(rows(s),[["示例甲","cofirst"],["示例乙","equal"],["示例丙","cocorresponding"],["示例丁","colast"]])
});
test("a named reference on its own line remains linked to its command",()=>{
 const s=raw`\author{Bo Example
\fnref{joint}}
\fntext[joint]{Equal contribution.}`;
 const x=T.scan(s).items[0];
 assert.deepEqual([x.authorLine,x.markerLine,x.line],[1,2,3])
});
test("explicit labels support shared notes, forward references and separate namespaces",()=>{
 const s=raw`\author[lab]{Ada Demo\fnref{shared}}
\author{Bo Example\fnref{shared}}
\author{Cy Fixture\corref{shared}}
\fntext[shared]{Equal contribution.}
\cortext[shared]{Corresponding author: x@example.invalid}`;
 const x=T.scan(s);
 assert.deepEqual(x.items.map(a=>[a.line,a.kind,a.marker]),[[4,"equal","shared"],[4,"equal","shared"],[5,"corresponding","shared"]]);
 assert.doesNotMatch(JSON.stringify(x),/example\.invalid/);
 assert.equal(T.scan(s+"\n\\fntext[shared]{Co-first authors}").items.length,1);
 assert.deepEqual(T.scan(s.replaceAll("[shared]","[different]")).items,[])
});
test("do not infer contact or rank from order, symbols, duplicate names or negation",()=>{
 for(const msg of ["Not a corresponding author","No equal contribution","Corresponding author?","These authors did not contribute equally","非通讯作者","equal contribution except A","Contact: x@y.invalid","Thanks to a corresponding author","Corresponding author: Another Person"]){
  assert.deepEqual(rows("\\author{A Demo}\\authornote{"+msg+"}"),[],msg)
 }
 assert.deepEqual(rows("\\author{Dana Example}\\email{d@example.invalid}\\author{Last Example}"),[]);
 assert.deepEqual(rows("\\author{Ada Demo}\\authornote{equal contribution}\\author{ADA   DEMO}"),[]);
 assert.deepEqual(rows("\\author{Ada Demo, Bo Example}\\authornote{Corresponding author}"),[]);
 assert.deepEqual(rows("\\author{A*}\\author{B}"),[])
});
test("do not transfer labels across skipped numbering or unrecognized markers",()=>{
 for(const extra of ["\\titlenote{Example}","\\setcounter{footnote}{3}","\\footnote{}"]){
  assert.deepEqual(rows(extra+T.demo),[["Ada Demo","equal"],["Cy Fixture","corresponding"]])
 }
 assert.deepEqual(rows(T.demo.replace("[1]","[9]")),[["Ada Demo","equal"],["Cy Fixture","corresponding"]]);
 assert.deepEqual(rows(T.demo.replace("[1]","[bad]")),[["Ada Demo","equal"],["Cy Fixture","corresponding"]]);
 assert.deepEqual(rows(T.demo.replace("These authors contributed equally.","Corresponding author.")),[["Ada Demo","corresponding"],["Cy Fixture","corresponding"]])
});
test("skip comments, hidden content, macro definitions and the body",()=>{
 const fake="\\author{Fake}\\authornote{Corresponding author.}";
 const s=["% "+fake,"\\begin{comment}",fake,"\\end{comment}","\\iffalse "+fake+" \\fi",
  "\\newcommand{\\sample}{"+fake+"}","\\verb|"+fake+"|","\\begin{verbatim}"+fake+"\\end{verbatim}",
  "\\author{Ada Demo}% "+fake,"\\authornote{% "+fake,"Equal contribution.}","\\maketitle",fake].join("\n");
 const x=T.scan(s);
 assert.deepEqual(x.names,["Ada Demo"]);
 assert.deepEqual(x.items.map(a=>[a.kind,a.authorLine,a.line,a.end]),[["equal",9,10,11]]);
 assert.deepEqual(T.scan("\\author{\\input{a}}\\authornote{Corresponding author}").items,[])
});
test("unsupported input is bounded and cannot reinterpret document text as JS",()=>{
 assert.throws(()=>T.scan(Buffer.from("")),TypeError);
 assert.throws(()=>T.scan("x".repeat(524289)),RangeError);
 for(const invalid of ["{".repeat(42),"}","\\iffalse","\\verb|","\\begin{minted}","[ ".repeat(81000)]){
  const parsed=T.scan(T.demo+"\n"+invalid);assert.deepEqual(parsed.items,[]);assert.ok(parsed.notes.length)
 }
 const context=vm.createContext({}, {codeGeneration:{strings:false,wasm:false}});
 const code=fs.readFileSync(path.join(__dirname,"tex_roles.js"),"utf8");
 const data=vm.runInContext(code+"\nTexRoles.scan(TexRoles.demo)",context,{timeout:1500});
 assert.deepEqual(JSON.parse(JSON.stringify(data)),T.scan(T.demo))
});

test("custom definitions, excessive rosters and huge comment sections",()=>{
 for(const command of ["\\renewcommand{\\author}[1]{#1}","\\def\\authornote#1{#1}","\\let\\thanks\\foo"]){
  const x=T.scan(command+T.demo);assert.deepEqual(x.items,[]);assert.ok(x.notes.length)
 }
 const many=T.scan("\\author{Ada}".repeat(513));assert.deepEqual(many.names,[]);assert.ok(many.notes.length);
 const commented=T.scan("%x\n".repeat(120000)+T.demo);
 assert.equal(commented.items.length,3);assert.equal(commented.items[0].authorLine,120001)
});
