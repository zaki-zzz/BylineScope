"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),F=require("./figure_input.js");
test("difference view selects the largest RGB channel and saturates only the display",()=>{
 const x=Uint8ClampedArray.of(0,0,0,255,3,2,5,255,130,1,2,255);
 F.difference(x,4);assert.deepEqual([...x],[0,0,0,255,20,20,20,255,255,255,255,255]);
 assert.throws(()=>F.difference(x,0))
});
test("replay binds crops to the right page and display geometry",()=>{
 const display={width:800,height:600},crop={x:205,y:450,width:595,height:150};
 const pdf={kind:"pdf",sha256:"a".repeat(64),page:3},doc={...pdf,crop,display};
 const items=[{...pdf,page:2,canvas:display},{...pdf,canvas:display}];
 assert.deepEqual(F.restore(items,doc),{index:1,box:crop});
 for(const bad of [{page:1},{kind:"image"},{sha256:"b".repeat(64)},{display:{}},
  {crop:{...crop,y:451}},{crop:{...crop,x:1.5}},{crop:{...crop,width:0}}])
  assert.throws(()=>F.restore(items,{...doc,...bad}))
});
test("replay distinguishes changed pixels from a changed comparison",()=>{
 const side={sample:{sha256:"c".repeat(64),width:240,height:480}};
 const rect={x:3,y:0,width:30,height:40},row={left:side,right:side,
  match:{a:rect,b:rect,status:"different",score:0.7,mirror:true,rotation:180}};
 const change=structuredClone(row);
 assert.equal(F.compareRecord(row,change),"same");
 change.match.score=0.8;assert.equal(F.compareRecord(row,change),"result");
 change.match.score=0.7;change.match.a.x=2;assert.equal(F.compareRecord(row,change),"result");
 change.left.sample.height=10;assert.equal(F.compareRecord(row,change),"pixels")
});
test("user-selected PDF page order, limits and duplicates",()=>{
 assert.deepEqual(F.pages("4， 2 - 5,160, 04"),[4,2,3,5,160]);
 assert.deepEqual(F.pages("1-8"),[1,2,3,4,5,6,7,8]);
 for(const raw of ["","-1","4-1","4-161","1-9","0",",1","2,","1-3,8-14","1.5","Infinity","1;2","<b>"])assert.throws(()=>F.pages(raw))
});
test("crop normalizes drag direction and clamps out-of-bounds pointers",()=>{
 const c={width:320,height:180},a={x:170.6,y:190},b={x:-12,y:9.3};
 assert.deepEqual(F.region(a,b,c),{x:0,y:9,width:171,height:171});
 assert.deepEqual(F.region(a,b,c),F.region(b,a,c));
 assert.equal(F.region(a,{x:170,y:179},c),null);
 assert.deepEqual(F.scaled(3600,1800,480),[480,240]);assert.deepEqual(F.scaled(50,100,480),[50,100]);
 assert.deepEqual(F.scaled(1,9999,480),[1,480])
});
test("pixel bounds for PNG and JPEG are read before decoding",()=>{
 const png=Buffer.from("89504e470d0a1a0a0000000d494844520000020000000100","hex");
 assert.deepEqual(F.dimensions(png),[512,256]);
 const jpeg=Buffer.from("ffd8ffe00005000000ffc2000b080120020001011100ffd9","hex");
 assert.deepEqual(F.dimensions(jpeg),[512,288]);
 for(const bad of [Buffer.alloc(0),Buffer.from("ffd8ffda1234567890123456","hex"),png.subarray(0,20),jpeg.subarray(0,13),Buffer.from("<svg></svg>")])
  assert.throws(()=>F.dimensions(bad))
});
test("export descriptors retain page and coordinates, not local paths or pixels",()=>{
 const r=F.describe({kind:"pdf",page:17,sha256:"0".repeat(64),canvas:{width:360,height:640},
  localName:"private filename.pdf",locator:"  Table 2  ",crop:{x:10,y:5,width:40,height:99}},{width:40,height:99});
 assert.equal(r.page,17);assert.equal(r.locator,"Table 2");assert.equal(r.crop.width,40);
 assert.equal(JSON.stringify(r).includes("private"),false);assert.equal("canvas" in r,false)
});

// Simulate PDF adapters and a decoded PNG. No network access or browser dependencies.
const vm=require("node:vm"),source=require("node:fs").readFileSync(require.resolve("./figure_input.js"),"utf8");
function fixture({live=false,active=true,missing=false,browserRender,decode}={}){
 const requests=[],controller=new AbortController(),digest="f".repeat(64),engine="PDF.js fixture";
 const result=page=>({page,sha256:digest,width:300,height:400,image:"data:image/png;base64,WA=="});
 const file={name:"fictional.pdf",type:"application/pdf",size:5,arrayBuffer:async()=>Buffer.from("%PDF-")};
 const env={live,BylineBag:{hash:async()=>digest},
  Image:class {
   naturalWidth=300;naturalHeight=400;
   async decode(){decode?.(controller)}
  },
  document:{createElement:()=>({getContext:()=>({fillRect(){},drawImage(){}})})},
  fetch:async (url,options)=>{
   requests.push("server");
   assert.equal(url,"/api/figure-page");assert.equal(options.body,file);
   assert.equal(options.signal,controller.signal);assert.equal(options.method,"POST");
   assert.equal(options.headers["X-Study"],"1");
   return {ok:true,json:async()=>result(+options.headers["X-Page"])}
  }
 };
 if(!missing)env.BrowserPdf={active:()=>active,async raster(input,page,signal){
  requests.push("browser");
  assert.equal(input,file);assert.equal(signal,controller.signal);
  const doc={...result(page),engine};
  return browserRender?browserRender(doc,controller,this):doc
 }};
 const mod=vm.runInNewContext(source+"\nFigureInput",env);
 const read=(pages="1",files=[file])=>mod.read(files,pages,controller.signal,()=>{});
 return {requests,read,controller,file,engine}
}
test("browser route preserves page order and pins the selected engine through the batch",async()=>{
 for(const live of [false,true]){
  const f=fixture({live,browserRender(doc,_,reader){reader.active=()=>false;return doc}});
  const items=await f.read("4,1,4");
  assert.deepEqual(f.requests,["browser","browser"]);
  assert.deepEqual(Array.from(items,x=>x.page),[4,1]);
  const doc=F.describe(items[0],items[0].canvas);
  assert.equal(doc.engine,f.engine);
  assert.equal(F.restore(items,doc).index,0);
  for(const engine of [undefined,"Poppler","PDF.js other"])
   assert.throws(()=>F.restore(items,{...doc,engine}),/渲染引擎/)
 }
});
test("loopback dispatch still accepts legacy PDF records and missing optional scripts",async()=>{
 for(const missing of [false,true]){
  const f=fixture({live:true,active:false,missing});
  const items=await f.read("5"),doc=F.describe(items[0],items[0].canvas);
  assert.deepEqual(f.requests,["server"]);assert.equal(doc.page,5);assert.equal(doc.engine,"Poppler");
  delete doc.engine;assert.equal(F.restore(items,doc).index,0);
  assert.throws(()=>F.restore(items,{...doc,engine:f.engine}),/渲染引擎/)
 }
 const offline=fixture({missing:true});
 await assert.rejects(offline.read(),/组件/);
 assert.deepEqual(offline.requests,[])
});
test("failed browser pages never fall back to loopback or bypass page and dimension checks",async()=>{
 for(const patch of [{page:2},{sha256:"0".repeat(64)},{image:"https://example.invalid/"},{engine:""},
  {width:301},{height:1801},{width:0}]){
  const f=fixture({live:true,browserRender:doc=>({...doc,...patch})});
  await assert.rejects(f.read(),/不一致|尺寸不符/);
  assert.deepEqual(f.requests,["browser"])
 }
 const f=fixture({live:true,browserRender(){throw Error("Render unavailable")}});
 await assert.rejects(f.read(),/Render unavailable/);
 assert.deepEqual(f.requests,["browser"])
});
test("abort before, during, and after PDF rendering stops the rest of the batch",async()=>{
 const before=fixture();before.controller.abort();
 await assert.rejects(before.read(),{name:"AbortError"});assert.deepEqual(before.requests,[]);
 for(const opts of [{browserRender(doc,c){c.abort();return doc}},{decode:c=>c.abort()}]){
  const f=fixture(opts);
  await assert.rejects(f.read("1-3"),{name:"AbortError"});
  assert.deepEqual(f.requests,["browser"])
 }
});
test("browser rendering enforces input size, page and single-file bounds first",async()=>{
 const f=fixture();
 for(const size of [0,24*1024*1024+1])await assert.rejects(f.read("1",[{...f.file,size}]),/24 MiB/);
 await assert.rejects(f.read("161"),/160/);
 await assert.rejects(f.read("1",[f.file,f.file]),/单次/);
 assert.deepEqual(f.requests,[])
});
