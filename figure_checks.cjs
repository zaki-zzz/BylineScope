"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {compare,limits}=require("./figure_match.js");

// Synthetic raster fixtures. No external image, canvas, package or network.
function image(width,height,pixel){
 const data=new Uint8ClampedArray(width*height*4);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const p=pixel(x,y);
  data.set(typeof p==="number"?[p,p,p,255]:p,(y*width+x)*4)
 }
 return {width,height,data}
}
function at(im,x,y){
 const i=4*(y*im.width+x);
 return im.data.subarray(i,i+4)
}
function pad(im,l,t,r,b,bg=255){
 return image(im.width+l+r,im.height+t+b,(x,y)=>
  x>=l&&y>=t&&x<l+im.width&&y<t+im.height?at(im,x-l,y-t):bg)
}
function rotate(im,mirror,rotation){
 if(mirror){
  const src=im;
  im=image(src.width,src.height,(x,y)=>at(src,src.width-1-x,y))
 }
 for(let i=0;i<rotation;i+=90){
  const src=im;
  im=image(src.height,src.width,(x,y)=>at(src,y,src.height-1-x))
 }
 return im
}
function resized(im,scale,shift=0){
 const w=Math.round(im.width*scale),h=Math.round(im.height*scale);
 return image(w,h,(x,y)=>{
  const p=at(im,Math.floor((x+.5)*im.width/w),Math.floor((y+.5)*im.height/h));
  return [p[0]+shift,p[1]+shift,p[2]+shift,p[3]]
 })
}
function chart(type=0){
 return image(280,180,(x,y)=>{
  if(x<10||x>270||y<10||y>169)return 255;
  if(x<=13||y>=165||x<21&&y%30<2||y>156&&x%30<2)return 18;
  if(type===3)return 255;
  const trace=type===1?142-x*.34+19*Math.sin(x*.08):30+x*.22+14*Math.sin(x*.052);
  if(Math.abs(y-trace)<2.5)return [14,66,145,255];
  if(type===2&&Math.abs(y-(120-x*.02))<3)return 28;
  return x%30<2||y%30<2?221:255
 })
}
function surface(seed){
 return image(221,160,(x,y)=>[
  106+42*Math.sin(x*.15+seed*y*.09)+32*Math.cos(y*.21+seed),
  138+55*Math.cos((y+seed*x*.4)*.13)+15*Math.sin(y*.09),
  108+74*Math.cos((x+y*.23)*.15+seed),255
 ])
}
function pointCloud(seed){
 let state=seed;
 const random=()=>((state=Math.imul(1664525,state)+1013904223>>>0)/2**32);
 const img=image(240,160,(x,y)=>x<5||y>=155||x%46<2||y%38<2?30:255);
 for(let j=0;j<60;j++){
  const x0=8+Math.floor(random()*219),y0=4+Math.floor(random()*142);
  for(let y=0;y<5;y++)for(let x=0;x<5;x++)img.data.set([25,60,132,255],4*((y0+y)*img.width+x0+x))
 }
 return img
}

test("exact pixels and deterministic non-mutating output",()=>{
 const a=chart(),before=a.data.slice(),b=chart();
 const r=compare(a,b);
 assert.equal(r.method,"figure-match/1");
 assert.equal(r.status,"candidate");
 assert.equal(r.exact,true);
 assert.equal(r.score,1);
 assert.equal(r.structure,1);
 assert.equal(r.overlap,1);
 assert.equal(r.aspectDelta,0);
 assert.deepEqual([r.mirror,r.rotation],[false,0]);
 assert.deepEqual(compare(a,b),r);
 assert.deepEqual(a.data,before);
 assert.doesNotThrow(()=>JSON.stringify(r))
});

test("each transform tells the renderer how to align B with A",()=>{
 const a=surface(0);
 for(const mirror of [false,true])for(const rotation of [0,90,180,270]){
  const b=rotate(a,mirror,rotation),r=compare(a,b);
  assert.equal(r.status,"candidate");
  assert.equal(r.exact,!mirror&&!rotation);
  assert.equal(r.score,1);
  assert.equal(r.mirror,mirror);
  assert.equal(r.rotation,mirror?rotation:(360-rotation)%360);
  const aligned=rotate(b,r.mirror,r.rotation);
  assert.deepEqual(aligned.data,a.data)
 }
});

test("crop coordinates precede the transform and refer to each input independently",()=>{
 const a=surface(0);
 const b=pad(rotate(a,true,90),31,8,4,7);
 const r=compare(pad(a,13,12,14,18),b);
 assert.deepEqual(r.a,{x:13,y:12,width:a.width,height:a.height});
 assert.deepEqual(r.b,{x:31,y:8,width:a.height,height:a.width});
 assert.equal(r.score,1);
 assert.equal(r.exact,false);
 assert.equal(r.mirror,true);
 assert.equal(r.rotation,90)
});

test("rescaling, brightness shifts, asymmetric white margins and small border specks",()=>{
 for(const original of [chart(),surface(0),pointCloud(71)]){
  for(const scale of [.5,.7,1.35]){
   const changed=pad(rotate(resized(original,scale,12),true,270),6,5,9,7);
   changed.data.set([0,0,0,255],0);
   const r=compare(original,changed);
   assert.equal(r.status,"candidate",JSON.stringify(r));
   assert.equal(r.mirror,true);
   assert.equal(r.rotation,270);
   assert.equal(r.exact,false);
   assert.ok(r.score>=limits.minScore)
  }
 }
});

test("same axes and grid, different series or additional series",()=>{
 for(const other of [chart(1),chart(2)]){
  const r=compare(chart(),other);
  assert.equal(r.status,"different",JSON.stringify(r));
  assert.equal(r.reason,"mismatch")
 }
});

test("heavy common grid and tiny shared legend do not conceal different scatter data",()=>{
 const a=pointCloud(8);
 for(const seed of [1,2,3,4,5,6]){
  const b=pointCloud(seed);
  for(const im of [a,b])for(let x=184;x<221;x++)for(let y=16;y<20;y++)
   im.data.set([32,31,28,255],(y*im.width+x)*4);
  const r=compare(a,b);
  assert.equal(r.status,"different",JSON.stringify(r));
  assert.equal(r.reason,"mismatch")
 }
});

test("large shared margins cannot dominate distinct plots",()=>{
 const a=pad(resized(chart(),.5),135,90,185,150);
 const b=pad(resized(chart(1),.5),135,90,185,150);
 const r=compare(a,b);
 assert.equal(r.status,"different");
 assert.ok(r.a.width<150&&r.b.height<100)
});

test("unrelated textures and pure noise",()=>{
 const a=surface(0),b=surface(3);
 assert.equal(compare(a,b).status,"different");
 const noise=seed=>image(160,140,()=>((seed=Math.imul(seed,1664525)+1013904223)>>>24));
 assert.equal(compare(noise(1),noise(55)).status,"different")
});

test("incompatible proportions prevent even a highly correlated match",()=>{
 const a=surface(0);
 const wide=image(a.width*2,a.height,(x,y)=>at(a,x>>1,y));
 const r=compare(a,wide);
 assert.ok(r.score>.99);
 assert.equal(r.reason,"aspect");
 assert.equal(r.status,"different");
 assert.ok(r.aspectDelta>limits.maxAspectDelta)
});

test("plain backgrounds, hidden data, tiny content, axes, sparse and nearly straight evidence",()=>{
 const cases=[image(128,128,()=>255),image(48,85,()=>47),
  image(160,48,(x,y)=>[x,y,13,0]),image(24,23,()=>45),
  image(120,120,(x,y)=>160+2*Math.sin(x+y)),
  image(120,120,(x,y)=>x%25<3||y%25<3?0:255),
  image(120,120,(x,y)=>Math.abs(x-y)<3?0:255),
  image(120,120,(x,y)=>200*x/120),chart(3)];
 for(const sample of cases){
  const r=compare(sample,sample);
  assert.equal(r.exact,true);
  assert.equal(r.status,"insufficient",JSON.stringify(r));
  assert.ok(["small","sparse","low_contrast"].includes(r.reason));
  for(const k of ["score","structure","overlap","aspectDelta"])assert.equal(r[k],null)
 }
});

test("transparent hidden RGB has no influence on the score or crop",()=>{
 const a=surface(1);
 const result=compare(pad(a,8,4,9,7,[77,24,101,0]),pad(a,8,4,9,7,[41,65,0,0]));
 assert.equal(result.score,1);
 assert.equal(result.exact,false);
 assert.equal(result.status,"candidate")
});

test("symmetric metrics in both comparison directions and bounded maximum size",()=>{
 const a=pad(rotate(pointCloud(0),true,90),40,32,40,35);
 const b=resized(pointCloud(0),2);
 const ab=compare(a,b),ba=compare(b,a);
 assert.ok(ab.status==="candidate");
 for(const key of ["score","structure","overlap","aspectDelta"]){
  assert.ok(Number.isFinite(ab[key])&&ab[key]>=0&&ab[key]<=1);
  assert.equal(ab[key],ba[key])
 }
 assert.deepEqual(ab.a,ba.b);
 assert.deepEqual(ab.b,ba.a)
});

test("input shape, size and pixel buffer checks",()=>{
 const valid=chart();
 for(const bad of [null,{}, {width:0,height:5,data:new Uint8ClampedArray(0)},
  {width:1.5,height:2,data:new Uint8ClampedArray(12)},
  {width:1,height:1,data:new Uint8ClampedArray(3)},
  {width:1,height:1,data:new Uint8Array(4)},image(481,2,()=>0)]){
  assert.throws(()=>compare(valid,bad),TypeError);
  assert.throws(()=>compare(bad,valid),TypeError)
 }
});

test("dark or grey chart backgrounds with a shared high-contrast grid",()=>{
 for(const flip of [false,true]){
  const plot=fn=>image(220,180,(x,y)=>{
   const tone=x<6||y>173||x%20<2||y%20<2?25:Math.abs(y-80-fn(x)*40)<3?48:190;
   return flip?255-tone:tone
  });
  const a=plot(x=>Math.sin(x*.05)),b=plot(x=>Math.cos(x*.09));
  assert.equal(compare(a,b).status,"different");
  assert.equal(compare(a,resized(a,.8,10)).status,"candidate")
 }
});

test("40 seeded scatter plots retain transformed pairs and split controls",()=>{
 for(let i=0;i<40;i++){
  const a=pointCloud(i);
  const b=pad(rotate(resized(a,[.5,.65,.75,1.2,1.5][i%5],i%3===0?10:-10),!!(i%2),(i%4)*90),7,8,5,12);
  assert.equal(compare(a,b).status,"candidate","transformed "+i);
  assert.equal(compare(a,pointCloud(i+40)).status,"different","different "+i)
 }
});
