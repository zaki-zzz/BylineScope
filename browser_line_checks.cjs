"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {read}=require("./browser_lines.js");
const roles=require("./pdf_roles.js"),clips=require("./role_clips.js");
const view={width:600,height:800,transform:[1,0,0,-1,0,800]};
const styles={plain:{ascent:0.8,descent:-0.2}};
const run=(str,x,y,width=20,em=10,extra={})=>({
 str,width,height:em,transform:[em,0,0,em,x,y],fontName:"plain",dir:"ltr",...extra
});
const rows=(items,v=view)=>read({items,styles},v);
const texts=items=>rows(items).lines.map(l=>l.text);

test("stream order, fractional positions, affine offset and actual font metrics",()=>{
 const v={width:419.2,height:340.2,transform:new Float32Array([2,0,0,-2,-5,350])};
 const t=run("A",0,0,12.25,10,{transform:new Float32Array([10,0,0,10,30.25,150])});
 const c={items:[t],styles:{plain:{ascent:0.7,descent:-0.3}}};
 const expected={lines:[{text:"A",x:55,y:36,w:25,h:20,kind:"line"}],notes:[]};
 assert.deepEqual(read(c,v),expected);
 assert.deepEqual(read(c,v),expected);
 assert.equal(t.transform[4],30.25)
});

test("keep columns separate even when a space item bridges the gap",()=>{
 const data=[run("May",25,700,20),run(" ",45,700,180,0),run("Example",225,700,42),
  run("by",25,686),run("Ada",225,686),run("Bo",205,686)];
 assert.deepEqual(texts(data),["May","Example","by","Ada","Bo"]);
 assert.deepEqual(texts([run("Ada",20,700),run("Demo",40,690)]),["Ada","Demo"])
});

test("whitespace, small gaps, adjacent Han characters and explicit line breaks",()=>{
 const items=[run("Ad",20,672,12),run("a",32,672,6),run("Demo ",41,672,30),
  run("and",71,672,14),{str:" "},run(" Bo",85,672,15),{str:"",hasEOL:true},
  run("示",100,672,9),run("例",111,672,10,10,{hasEOL:true}),run("甲",121,672)];
 assert.deepEqual(texts(items),["Ada Demo and Bo","示例","甲"]);
 assert.deepEqual(texts([run("name",12,400),{str:"\n"},run("*",33,400,4)]),["name","*"])
});

test("a break inside a single text item cannot create a declaration",()=>{
 const result=rows([run("Ada and Bo contributed\r\nequally.",20,560,166)]);
 assert.deepEqual(result.lines.map(r=>r.text),["Ada and Bo contributed","equally."]);
 assert.equal(result.lines[0].w,result.lines[1].w);
 assert.ok(result.notes.length)
});

test("raised shared marker and note remain compatible with byline and clip modules",()=>{
 const data=rows([
  run("Ada Demo",10,755,48),run("*",58,759,4,6),
  run("Bo Example",160,755,58),run("*",218,759,4,6),
  run("*",10,84,4,6),run("These authors",16,80,66),run("contributed equally.",85,80,98)]);
 assert.deepEqual(data.notes,[]);
 assert.deepEqual(data.lines.map(x=>x.text),["Ada Demo*","Bo Example*","* These authors contributed equally."]);
 assert.deepEqual(data.lines[0],{text:"Ada Demo*",x:10,y:36,w:52,h:11,kind:"line"});
 const result=roles.scan(data.lines.map(x=>x.text),["Ada Demo","Bo Example"]);
 assert.deepEqual(result.items.map(t=>[t.kind,t.authorLine,t.line]),[["equal",1,3],["equal",2,3]]);
 const plan=clips.plan(view.width,view.height,data.lines,result.items[1]);
 assert.deepEqual(plan.panels.map(p=>p.first),[2,3])
});

test("a detached marker and a different baseline cannot bridge an unrelated run",()=>{
 assert.deepEqual(texts([run("Ada Demo",20,680,50),run("*",93,684,4,6)]),["Ada Demo","*"]);
 assert.deepEqual(texts([run("A",20,680,10),run("*",30,689,4,6),run("b",36,680)]),["A","*","b"]);
 assert.deepEqual(texts([run("first",20,680),run("line",42,681),run("second",64,683)]),["first line","second"])
});

test("right angles, mixed baselines, vertical scripts and compensated rotation",()=>{
 const item=run("Name",10,100,24);
 const sideways={width:800,height:600,transform:[0,1,1,0,0,0]};
 assert.deepEqual(rows([item],sideways).lines,[{text:"Name",x:98,y:10,w:10,h:24,kind:"line"}]);
 const upright={...item,transform:[0,10,-10,0,10,100]};
 assert.deepEqual(rows([upright],sideways).lines,[{text:"Name",x:100,y:2,w:24,h:10,kind:"line"}]);
 const vertical={...item,dir:"ttb",height:80};
 assert.deepEqual(rows([vertical]).lines,[{text:"Name",x:8,y:700,w:10,h:80,kind:"line"}]);
 assert.deepEqual(texts([run("A",12,500),run("B",32,500,20,10,{transform:[0,10,-10,0,32,500]})]),["A","B"])
});

test("retain text even for long rotated rows unsuitable for crop mode",()=>{
 const r=rows([run("long vertical example",30,500,300)],{width:800,height:600,transform:[0,1,1,0,0,0]});
 assert.equal(r.lines[0].h,300);
 assert.equal(r.lines[0].text,"long vertical example");
 assert.ok(r.notes.some(t=>t.includes("Tall")))
});

test("invalid and off-page runs break joins, edge pixels are clipped",()=>{
 const data=rows([run("A",2,670),run("ghost",620,670),run("B",22,670),
  run("off",20,-99),run("missing",80,600,0),run("no",50,555,8,0),run("bad",0,0,8,10,{transform:{length:6}}),
  run("bad",0,0,8,10,{transform:[1,1,0,1,0,NaN]}),run("cut",-4,799,20),run("end",592,1,20)]);
 assert.deepEqual(data.lines.map(x=>x.text),["A","B","cut","end"]);
 assert.equal(data.notes.length,2);
 assert.deepEqual(data.lines[2],{text:"cut",x:0,y:0,w:16,h:3,kind:"line"});
 assert.deepEqual(data.lines[3],{text:"end",x:592,y:791,w:8,h:9,kind:"line"});
 assert.throws(()=>rows([],{...view,transform:[0,0,0,1,0,0]}),/viewport/);
 assert.throws(()=>rows([],{...view,width:Infinity}),/viewport/);
 assert.throws(()=>read({},view),/text/)
});

test("line count and UTF-16 bounds include inferred spaces",()=>{
 const sample=run("x",1,3,5,10,{hasEOL:true});
 assert.equal(rows(Array(4096).fill(sample)).lines.length,4096);
 const over=e=>e instanceof Error&&e.message==="limit";
 assert.throws(()=>rows(Array(4097).fill(sample)),over);
 const full="🙂".repeat(262144);
 assert.equal(texts([run(full,20,600)])[0].length,524288);
 assert.throws(()=>rows([run(full+"a",20,600)]),over);
 assert.throws(()=>rows([run(full.slice(2),20,600),run("ab",43,600)]),over)
});

test("classic script needs neither the DOM nor a PDF.js global",()=>{
 const script=require("node:fs").readFileSync(require.resolve("./browser_lines.js"),"utf8");
 const browser=require("node:vm").runInNewContext(script+"\nBrowserLines",{});
 const data={items:[run("联",20,500),run("系",42,500)],styles};
 assert.equal(JSON.stringify(browser.read(data,view)),JSON.stringify(read(data,view)))
});
