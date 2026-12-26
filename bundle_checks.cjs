"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs"),os=require("node:os"),path=require("node:path");
const {spawnSync}=require("node:child_process");
const {zipSync,unzipSync}=require("./fflate.min.js");
const B=require("./bundle.js");
test("metric, baseline and figure cards distinguish review states",()=>{
 const report={schema:"metric-check/1",summary:{outside:2,total:10,skipped:1,undefined:2,invalid:0}};
 assert.match(B.describe("指标",report).observation,/不相容 2 行，未计算 3 行/);
 assert.equal(B.describe("基线",{schema:"baseline-check/1",reason:"重跑"}).observation,"重跑");
 const pairs=["candidate","different","insufficient"].map(status=>({match:{status}}));
 assert.match(B.describe("图像",{schema:"figure-batch/1",pairs}).observation,/共 3 对图像，其中 1 对/);
 assert.equal(B.describe("对照",{schema:"figure-pair/1",pair:"A1 × B1",left:{locator:"p.3"},
  right:{locator:"p.9"}}).locator,"p.3 / p.9")
})
const now=new Date("2024-03-01T09:21:04.111Z");
const fixture=(overrides={})=>({data:B.bytes('{"source":"synthetic"}'),status:"pending",origin:"file",ext:"json",
 label:"论文版本",localName:"test-user-sensitive-filename.json",added:now.toISOString(),...overrides});
const build=(...rows)=>B.build(rows,"核对\n标题","memo",zipSync,now);
const decoded=raw=>Buffer.from(raw).toString("utf8");
test("fixed clock and unchanged bytes give a stable ZIP and a separate SHA-256",async()=>{
 const a=await build(fixture()),b=await build(fixture());
 assert.deepEqual(a.archive,b.archive);
 assert.equal(a.sha256,crypto.createHash("sha256").update(a.archive).digest("hex"));
 const c=await build(fixture({note:"修订"}));
 assert.notEqual(c.sha256,a.sha256)
});
test("saves raw bytes, synthetic provenance and human notes without local filenames",async()=>{
 const file=Uint8Array.of(0,1,2,255);
 const {archive,review}=await build(fixture(),fixture({ext:"pdf",data:file,status:"confirmed",note:"page 1"}));
 const files=unzipSync(archive);
 assert.equal(Object.keys(files).length,8);
 assert.equal(review.includes_examples,true);
 assert.equal(review.items[0].origin,"example");
 assert.equal(review.items[1].origin,"file");
 assert.deepEqual(files["data/items/002.pdf"],file);
 assert.equal(decoded(archive).includes("test-user-sensitive"),false);
 assert.deepEqual(JSON.parse(decoded(files["data/review.json"])),review);
 const report=decoded(files["data/report.txt"]);
 assert.match(report,/INCLUDES SYNTHETIC/);assert.match(report,/已确认该项事实/);assert.match(report,/核对 标题/);
 assert.match(report,/page 1/);assert.equal(review.created_utc,now.toISOString())
});
test("snapshot captions distinguish repositories and preserve the date caveat",()=>{
 const r=B.describe("论文仓库",{schema:"artifact/1",name:"example/imaginary",relation:"after",days:7});
 assert.match(r.label,/example\/imaginary/);assert.match(r.observation,/晚 7 天/);assert.match(r.observation,/写作时间/);
 const unknown=B.describe("论文仓库",{schema:"artifact/1",state:"rate_limited"});
 assert.match(unknown.observation,/未取得/);
 assert.equal(B.describe("论文仓库",{schema:"artifact/1",relation:"before",days:-7}).observation.includes("早 7 天"),true)
});
test("safe extensions and limits before allocating a batch",()=>{
 assert.equal(B.extension("自选材料.JPG"),"jpg");
 for(const name of ["x.exe","y.js","x.pdf.txt.exe","nodot","archive.ZIP."])assert.throws(()=>B.extension(name));
 assert.throws(()=>B.check([]));assert.throws(()=>B.check([{size:0}]));
 assert.equal(B.check([{size:B.limit}]),B.limit);
 assert.throws(()=>B.check([{size:B.limit},{size:1}]));
 assert.throws(()=>B.check(Array.from({length:25},()=>({size:1}))))
});
test("decisions require a note and constrained metadata",async()=>{
 for(const status of ["confirmed","uncertain","excluded"])await assert.rejects(build(fixture({status,note:"  "})),/复核依据/);
 for(const arg of [{status:"constructor"},{ext:"../data"},{origin:"foo"}])await assert.rejects(build(fixture(arg)));
 await assert.rejects(build())
});
test("Python independently verifies the exported ZIP; recomputing a ZIP CRC alone cannot change an item",async()=>{
 const folder=fs.mkdtempSync(path.join(os.tmpdir(),"byline-test-"));
 const filename=path.join(folder,"test.zip");
 const run=extra=>spawnSync(process.env.BYLINE_PYTHON||(process.platform==="win32"?"python":"python3"),["-B","-X","utf8",path.join(__dirname,"verify_bundle.py"),filename,...extra],{encoding:"utf8"});
 try{
  const {archive,sha256}=await build(...Array.from({length:24},()=>fixture()));
  fs.writeFileSync(filename,archive);
  const verified=run(["--sha256",sha256]);
  assert.equal(verified.status,0,verified.stderr||String(verified.error));
  assert.match(verified.stdout,/BUNDLE OK/);
  const altered=unzipSync(archive);altered["data/items/002.json"][1]=65;
  fs.writeFileSync(filename,zipSync(altered,{level:0}));
  const result=run([]);
  assert.equal(result.status,1);
  assert.match(result.stderr,/checksum mismatch.*002.json/)
 }finally{if(fs.existsSync(filename))fs.unlinkSync(filename);fs.rmdirSync(folder)}
})
