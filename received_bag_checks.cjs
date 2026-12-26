"use strict";
const {test}=require("node:test"),assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),vm=require("node:vm");
const {spawnSync}=require("node:child_process");
const {zipSync,unzipSync}=require("./fflate.min.js");
const B=require("./bundle.js"),R=require("./received_bag.js");
const now=new Date("2026-01-02T03:04:05.678Z"),mib=1024*1024;
const item=(overrides={})=>({ext:"json",status:"pending",origin:"snapshot",label:'虚构材料 "A:B"',
 added:now,locator:"P1",observation:"虚构观测",data:B.bytes('{"synthetic":true}'),...overrides});
const example=(...items)=>B.build(items,"虚构标题","人工小结 <tag>",zipSync,now);
const invalid=(bytes,code,expected)=>assert.rejects(R.open(bytes,expected),e=>
 e.code===code&&e.message==="BylineScope: "+code);
const text=data=>new TextDecoder().decode(data);
const pack=files=>zipSync(files,{level:0,mtime:now});
const source=async()=>unzipSync((await example(item())).archive);
async function manifest(files,keys){
 return B.bytes((await Promise.all(keys.sort().map(async k=>await B.hash(files[k])+"  "+k+"\n"))).join(""))
}
// Rebuild every hash to test rules that a digest match alone cannot establish.
async function rewrite(files,edit=()=>{}){
 const payload=Object.keys(files).filter(k=>k.startsWith("data/"));
 const sum=payload.reduce((n,k)=>n+files[k].length,0);
 files["bag-info.txt"]=B.bytes("Bagging-Date: 2026-01-02\nPayload-Oxum: "+sum+"."+payload.length+"\n");
 files["manifest-sha256.txt"]=await manifest(files,payload);
 edit(files);
 files["tagmanifest-sha256.txt"]=await manifest(files,["bag-info.txt","bagit.txt","manifest-sha256.txt"]);
 return pack(files)
}
test("browser and Python verify all 24 attachments and opaque nested archives",async()=>{
 const entries=Array.from({length:B.max},(_,i)=>item({
  ext:B.extensions[i%B.extensions.length],data:B.bytes("fictional "+i),note:"source 1",
  status:Object.keys(B.states)[i%4],origin:i%2?"file":"example"}));
 const {archive,sha256,review}=await example(...entries);
 const folder=fs.mkdtempSync(path.join(os.tmpdir(),"byline-received-")),filename=path.join(folder,"case.zip");
 try{
  fs.writeFileSync(filename,archive);
  const run=()=>spawnSync(process.env.BYLINE_PYTHON||(process.platform==="win32"?"python":"python3"),
   ["-B","-X","utf8",path.join(__dirname,"verify_bundle.py"),filename,"--sha256",sha256],{encoding:"utf8"});
  const good=run();
  assert.equal(good.status,0,good.stderr||String(good.error));assert.match(good.stdout,/24 attachments/);
  const bag=await R.open(archive,sha256.toUpperCase());
  assert.equal(bag.sha256,sha256);assert.equal(bag.matched,true);
  assert.deepEqual(bag.review,review);assert.equal(bag.files.size,30);
  for(const [i,row] of review.items.entries())assert.deepEqual(bag.files.get(row.path),entries[i].data);
  const broken=archive.slice();broken[43]^=1;
  fs.writeFileSync(filename,broken);
  assert.equal(run().status,1);await invalid(broken,"receipt",sha256)
 }finally{fs.unlinkSync(filename);fs.rmdirSync(folder)}
});
test("independent receipt is optional but never ignored, input bytes are snapshotted",async()=>{
 const {archive,sha256}=await example(item());
 for(const receipt of [" ","xy",null,1,"0".repeat(64),sha256+"   sample.zip"])await invalid(archive,"receipt",receipt);
 const offset=Buffer.concat([Buffer.from([1,2]),archive,Buffer.from([3])]).subarray(2,-1);
 const task=R.open(offset);offset.fill(0);
 const bag=await task;
 assert.equal(bag.matched,false);assert.equal(bag.sha256,sha256);
 assert.equal(text(bag.files.get("data/items/001.json")),'{"synthetic":true}')
});
test("classic browser scripts need no ZIP unpacker or network to read a bag",async()=>{
 const {archive,sha256}=await example(item());
 const scripts=["bundle.js","received_bag.js"].map(file=>fs.readFileSync(path.join(__dirname,file),"utf8"));
 const task=vm.runInNewContext(scripts.join("\n")+"\nReceivedBag.open(bytes,receipt)",
  {bytes:archive,receipt:sha256,crypto:globalThis.crypto,Uint8Array,TextDecoder,TextEncoder},
  {timeout:5000,contextCodeGeneration:{strings:false,wasm:false}});
 assert.equal((await task).review.items[0].origin,"example")
});
test("a truncated Unicode character at the metadata limit preserves the emitted bytes",async()=>{
 const {archive,review}=await example(item({label:"x".repeat(99)+"🧪"}));
 assert.deepEqual((await R.open(archive)).review,review)
});
test("JSON parser catches repeated keys, including escaped and nested keys",()=>{
 const record={'':['"x":"\\','A:B',{"":1}],rows:[{x:12.5},{x:-1e8}],":":true};
 assert.deepEqual(R.parseJSON(JSON.stringify(record)),record);
 for(const src of ['{"x":2,"x":2}','{"a":{"x":3,"\\u0078":9}}','[{"":1,"":2}]',
  '{"__proto__":"first","__proto__":{}}','{"secret":1e900}',"not-json",null])
  assert.throws(()=>R.parseJSON(src),{code:"review"});
 for(const src of ["[".repeat(65)+"]".repeat(65),'"'+"声".repeat(700000)+'"'])
  assert.throws(()=>R.parseJSON(src),{code:"limit"})
});
test("only bounded, contiguous, uncompressed ZIP32 entries with known paths",async()=>{
 const base=Buffer.from((await example(item())).archive);
 const central=base.readUInt32LE(base.length-6);
 for(const data of [base.subarray(1),base.subarray(0,-1),new Uint8Array(),Uint8Array.of(1),Buffer.concat([base,Buffer.from([0])])])
  await invalid(data,"zip");
 for(const [p,code] of [[0,"zip"],[6,"zip"],[8,"zip"],[14,"zip"],[30,"zip"],[39,"checksum"],
   [central,"zip"],[central+8,"zip"],[central+16,"zip"],[central+42,"zip"],[central+46,"zip"],[base.length-2,"zip"]]){
  const b=Buffer.from(base);
  b[p]^=1;await invalid(b,code)
 }
 const symlink=Buffer.from(base);
 symlink.writeUInt32LE(0xa0000000,central+38);
 await invalid(symlink,"zip");
 const files=await source();
 await invalid(zipSync(files,{level:6}),"zip");
 for(const key of ["../raw","DATA/items/002.txt","data/items/003.txt","data/items/001.bib","data/report.html"])
  await invalid(pack({...files,[key]:B.bytes("dummy")}),"zip");
 const duplicate=Buffer.from(pack({...files,"data/items/002.json":B.bytes("other")}));
 for(let i=0;(i=duplicate.indexOf("data/items/002.json",i))!==-1;i++)
  duplicate.write("data/items/001.json",i);
 await invalid(duplicate,"zip")
});
test("limits are checked before any metadata parsing",async()=>{
 const files=await source();
 await invalid(pack({...files,"bag-info.txt":new Uint8Array(65537)}),"limit");
 await invalid(pack({...files,"data/report.txt":new Uint8Array(2*mib)}),"limit");
 await invalid(pack({...files,"data/items/001.json":new Uint8Array()}),"limit");
 await invalid(new Uint8Array(67*mib+1),"limit")
});
test("manifest, digest and payload declarations checked independently",async()=>{
 const files=await source();
 for(const key of Object.keys(files)){
  const data=files[key].slice();data[0]=0x7f;
  await invalid(pack({...files,[key]:data}),key==="tagmanifest-sha256.txt"?"manifest":"checksum")
 }
 for(const [name,change] of [
  ["bag-info.txt",s=>s.replace("Payload-Oxum: ","Payload-Oxum: 0")],
  ["bagit.txt",s=>s.replace("1.0","1.2")],
  ["manifest-sha256.txt",s=>s.replace("data/review.json","data/report.txt")],
  ["manifest-sha256.txt",s=>s.slice(0,-1)]]){
  await invalid(await rewrite({...files},f=>{f[name]=B.bytes(change(text(f[name])))}),"manifest")
 }
});
test("fully rehashed bundles still require consistent review metadata and report",async()=>{
 const sourceFiles=await source(),key="data/review.json";
 for(const mutate of [
  (d,x)=>{x.bytes++},(d,x)=>{x.path="data/items/002.json"},(d,x)=>{x.sha256="1".repeat(64)},
  (d,x)=>{x.status="confirmed";x.note="  "},(d,x)=>{x.status="__proto__"},(d,x)=>{x.origin="file";d.includes_examples=false},
  (d,x)=>{x.observation="\u202e"},(d,x)=>{x.note="a".repeat(1501)},(d,x)=>{x.locator={}},
  (d,x)=>{x.added_utc="invalid"},d=>{d.title=""},d=>{d.summary=false},d=>{d.extra="unknown"},
  d=>{d.includes_examples=false},d=>{d.schema="new"},d=>{d.items=[]}]){
  const d=JSON.parse(text(sourceFiles[key]));mutate(d,d.items[0]);
  const files={...sourceFiles,[key]:B.bytes(JSON.stringify(d))};
  await invalid(await rewrite(files),"review")
 }
 const original=text(sourceFiles[key]);
 for(const raw of [B.bytes(original.replace("{",'{ "schema": "previous",')),
   B.bytes(original.replace(/"bytes": (\d+)/,'"bytes": $1.0')),Uint8Array.of(255,255),B.bytes("null")])
  await invalid(await rewrite({...sourceFiles,[key]:raw}),"review");
 await invalid(await rewrite({...sourceFiles,"data/report.txt":B.bytes("a different summary")}),"review")
});
