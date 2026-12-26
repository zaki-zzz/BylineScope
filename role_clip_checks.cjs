"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const {plan,render,limits}=require("./role_clips.js");
const box=(x,y,w,h)=>({x,y,w,h});
const lines=[box(60,70,440,18),box(20,727,390,15),box(24,749,180,15)];
const item={authorLine:1,line:2,end:3};
function bounds(w,h,geometry){
 const {width,height,panels}=geometry;
 assert.ok(width<=limits.width&&height<=limits.height);
 assert.equal(panels.length,2);
 for(const {src,dst,marks} of panels){
  for(const [a,b,c] of [[src,w,h],[dst,width,height]]){
   assert.ok(Object.values(a).every(Number.isInteger));
   assert.ok(a.w>0&&a.h>0&&a.x>=0&&a.y>=0&&a.x+a.w<=b&&a.y+a.h<=c)
  }
  for(const m of marks){
   assert.ok(src.x<=m.x&&src.y<=m.y&&m.x+m.w<=src.x+src.w&&m.y+m.h<=src.y+src.h)
  }
 }
 const [a,b]=panels;
 assert.ok(a.dst.y>0&&a.dst.y+a.dst.h<b.dst.y&&b.dst.y+b.dst.h<height)
}
test("first and last snippets exclude the body and preserve each note line",()=>{
 const p=plan(650,800,lines,item);
 bounds(650,800,p);
 const [a,b]=p.panels;
 assert.deepEqual(a.marks,lines.slice(0,1));
 assert.deepEqual(b.marks,lines.slice(1));
 assert.ok(a.src.y+a.src.h<200&&b.src.y>650);
 assert.equal(b.first,2);assert.equal(b.last,3)
});
test("a shared line is shown twice with independent crops; no text is needed",()=>{
 const row=Object.freeze({...box(300,90,280,25),get text(){throw Error("private text read")}});
 const p=plan(900,360,[row],{authorLine:1,line:1,end:1});
 bounds(900,360,p);
 const [a,b]=p.panels;
 assert.deepEqual(a.marks,b.marks);
 assert.ok(a.src.w>b.src.w);
 assert.doesNotMatch(JSON.stringify(p),/text/i)
});
test("avoid clipping fragments of a neighbouring author, title and contact row",()=>{
 const rows=[box(146,330,738,61),box(146,434,198,35),box(394,434,222,35),
             box(146,1470,618,27),box(146,1526,731,27)];
 const p=plan(1300,1800,rows,{authorLine:2,line:4,end:4});
 bounds(1300,1800,p);
 const [a,b]=p.panels;
 assert.ok(a.src.y>=391&&a.src.x+a.src.w<=394);
 assert.ok(b.src.y+b.src.h<=1526)
});
test("pixel rounding and edge clamps retain each selected glyph box",()=>{
 const p=plan(480,640,[box(0,0,47.1,19.8),box(430.4,609.2,49.6,30.8)],{...item,end:2});
 bounds(480,640,p);
 assert.deepEqual(p.panels[0].marks[0],box(0,0,48,20));
 const edge=p.panels[1].src;
 assert.equal(edge.x+edge.w,480);assert.equal(edge.y+edge.h,640)
});
test("a large source and the maximum note length stay within the canvas budget",()=>{
 const many=Array.from({length:limits.span},(_,i)=>box(100,3200+i*47,3600,39));
 const p=plan(4096,4096,[box(0,2,4096,160),...many],{...item,end:many.length+1});
 bounds(4096,4096,p);
 assert.equal(p.panels[1].marks.length,limits.span)
});
test("reject foreign, non-finite or implausible coordinates and ambiguous spans",()=>{
 for(const patch of [{line:1.2},{line:0},{authorLine:"1"},{end:4},{end:1},{end:undefined}]){
  assert.throws(()=>plan(650,800,lines,{...item,...patch}),RangeError)
 }
 for(const point of [null,box(100,200,0,20),box(30,20,40,Infinity),box(-1,0,10,10),
                     box(649,40,2,4),box(10,10,20,300),box(NaN,50,20,10)]){
  assert.throws(()=>plan(650,800,[point,...lines.slice(1)],item),RangeError)
 }
 for(const arr of [[lines[0],box(10,81,80,20),lines[2]],
     [lines[0],box(24,720,110,19),box(390,738,220,20)],
     [lines[0],lines[2],lines[1]],new Array(limits.lines+1)]){
  assert.throws(()=>plan(650,800,arr,item),RangeError)
 }
 for(const dim of [-1,0,Infinity,1.5,limits.side+1]){
  assert.throws(()=>plan(dim,800,lines,item),RangeError)
 }
 assert.throws(()=>plan(650,800,Array(16).fill(lines[0]),{...item,end:15}),RangeError)
});
test("render rejects an undecoded image before allocating a canvas",async()=>{
 await assert.rejects(render(null,lines,item),TypeError)
});
