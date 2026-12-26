"use strict";
const FigureInput=(()=>{
 const maxItems=8,edge=480,MiB=1024*1024;
 function pages(raw){
  const out=[];
  for(const piece of String(raw).replaceAll("，",",").split(",")){
   const v=/^\s*(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*$/.exec(piece);
   if(!v||+v[1]<1||+v[1]>160||(v[2]&&(+v[2]>160||+v[2]<+v[1])))throw Error("请输入 1 至 160 页，例如 2,4-6。");
   for(let n=+v[1];n<=+(v[2]||v[1]);n++)if(!out.includes(n))out.push(n);
   if(out.length>maxItems)throw Error("每组最多选 8 页。")
  }
  return out
 }
 function dimensions(data){
  const d=new DataView(data.buffer,data.byteOffset,data.byteLength);
  if(data.length>=24&&d.getUint32(0)===0x89504e47&&d.getUint32(4)===0x0d0a1a0a&&d.getUint32(12)===0x49484452)
   return [d.getUint32(16),d.getUint32(20)];
  if(data.length>=12&&d.getUint16(0)===0xffd8){
   let i=2;
   while(i+9<=data.length&&data[i]===255){
    while(i<data.length&&data[i]===255)i++;
    if(i+8>data.length)break;
    const tag=data[i++],size=d.getUint16(i);
    if(tag===0xda||size<2||size+i>data.length)break;
    if(size>=8&&[0xc0,0xc1,0xc2].includes(tag))return [d.getUint16(i+5),d.getUint16(i+3)];
    i+=size
   }
  }
  throw Error("请使用静态 PNG、JPEG 或单个 PDF。")
 }
 function scaled(w,h,side){
  const ratio=Math.min(1,side/Math.max(w,h));
  return [Math.max(1,Math.round(w*ratio)),Math.max(1,Math.round(h*ratio))]
 }
 function full(c){return {x:0,y:0,width:c.width,height:c.height}}
 function region(a,b,c){
  const bound=(q,n)=>Math.min(n,Math.max(0,Math.round(q)));
  const [x,y]=[bound(Math.min(a.x,b.x),c.width),bound(Math.min(a.y,b.y),c.height)];
  const width=bound(Math.max(a.x,b.x),c.width)-x,height=bound(Math.max(a.y,b.y),c.height)-y;
  return width<24||height<24?null:{x,y,width,height}
 }
 function canvas(w,h){
  const c=document.createElement("canvas");c.width=w;c.height=h;return c
 }
 function context(c){
  const g=c.getContext("2d",{willReadFrequently:true});
  if(!g)throw Error("浏览器可用内存不足，请减少材料数量。");
  g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);
  g.imageSmoothingQuality="high";return g
 }
 function section(source,box,limit){
  const c=canvas(...scaled(box.width,box.height,limit));
  context(c).drawImage(source,box.x,box.y,box.width,box.height,0,0,c.width,c.height);
  return c
 }
 function rotate(source,mirror,rotation){
  const swap=rotation%180!==0;
  const c=canvas(swap?source.height:source.width,swap?source.width:source.height);
  const g=context(c);
  g.translate(c.width/2,c.height/2);g.rotate(rotation*Math.PI/180);g.scale(mirror?-1:1,1);
  g.drawImage(source,-source.width/2,-source.height/2);
  return c
 }
 function make(c,fields){return {...fields,canvas:c,crop:full(c),locator:""}}
 function measure(item){
  const c=section(item.canvas,item.crop,edge);
  const pixels=c.getContext("2d").getImageData(0,0,c.width,c.height);
  return {c,pixels}
 }
 function describe(item,small){
  return {kind:item.kind,sha256:item.sha256,page:item.page||null,locator:item.locator.trim(),demo:!!item.demo,
   ...(item.kind==="pdf"?{engine:item.engine||"Poppler"}:{}),
   display:{width:item.canvas.width,height:item.canvas.height},crop:{...item.crop},sample:{width:small.width,height:small.height}}
 }
 async function raster(file){
  let img;
  try{img=await createImageBitmap(file)}
  catch{throw Error("图片解码失败，请改用截图或检查文件。")}
  try{
   if(img.width*img.height>24000000||Math.max(img.width,img.height)>12000)throw Error("请先裁剪大图。");
   return section(img,full(img),1800)
  }finally{img.close()}
 }
 async function poppler(file,page,signal){
  const r=await fetch("/api/figure-page",{method:"POST",headers:{"Content-Type":"application/pdf","X-Page":String(page),"X-Study":"1"},body:file,signal});
  if(!r.ok)throw Error(r.status===503?"未能调用 pdftoppm。请检查 Poppler 或改用截图。":r.status===429?"本机正在处理其他文档，请稍后重试。":"无法读取第 "+page+" 页，请检查页码、文件格式和加密情况。");
  return {...await r.json(),engine:"Poppler"}
 }
 async function pageImage(render,file,page,digest,signal){
  const doc=await render(file,page,signal);
  signal.throwIfAborted();
  if(doc?.sha256!==digest||doc.page!==page||typeof doc.image!=="string"||!doc.image.startsWith("data:image/png;base64,")||
     typeof doc.engine!=="string"||!doc.engine.trim())throw Error("页面来源或页码不一致，请重新载入。");
  if(![doc.width,doc.height].every(n=>Number.isInteger(n)&&n>0&&n<=1800))throw Error("返回页面尺寸不符。");
  const img=new Image();img.src=doc.image;
  await img.decode();
  signal.throwIfAborted();
  if(img.naturalWidth!==doc.width||img.naturalHeight!==doc.height)throw Error("返回页面尺寸不符。");
  const c=canvas(doc.width,doc.height);context(c).drawImage(img,0,0);
  return make(c,{kind:"pdf",sha256:digest,page,engine:doc.engine,localName:file.name})
 }
 async function read(files,range,signal,notify){
  if(!files.length||files.length>maxItems)throw Error("每组选择 1 至 8 张图片，或单个 PDF。");
  const pdf=files.some(f=>/\.pdf$/i.test(f.name)||f.type==="application/pdf");
  if(pdf&&files.length>1)throw Error("单次只能选一个 PDF，可指定多页。");
  if(files.some(f=>!f.size||f.size>(pdf?24:12)*MiB)||files.reduce((n,f)=>n+f.size,0)>48*MiB)
   throw Error("PDF 上限 24 MiB，单图 12 MiB，单批图片合计 48 MiB，不接受空文件。");
  const result=[];
  if(pdf){
   signal.throwIfAborted();
   // Fix the renderer for all selected pages. Never resend a failed local read to a server.
   const reader=globalThis.BrowserPdf;
   const render=reader?.active?.()?reader.raster.bind(reader):live?poppler:null;
   if(!render)throw Error("找不到浏览器 PDF 组件。请完整解压，或使用本机启动器和 Poppler。");
   const selection=pages(range),digest=await BylineBag.hash(await files[0].arrayBuffer());
   for(const n of selection){
    signal.throwIfAborted();notify("正在本机渲染第 "+n+" 页…");
    result.push(await pageImage(render,files[0],n,digest,signal))
   }
  }else{
   for(const f of files){
    signal.throwIfAborted();notify("正在读取图片 "+(result.length+1)+" / "+files.length+"…");
    const data=new Uint8Array(await f.arrayBuffer()),[w,h]=dimensions(data);
    if(!w||!h||Math.max(w,h)>12000||w*h>24000000)throw Error("图片超过 2400 万像素或边长 12000，或尺寸无效。");
    result.push(make(await raster(f),{kind:"image",sha256:await BylineBag.hash(data),localName:f.name}))
   }
  }
  return result
 }
 function chart(variant=0){
  const c=canvas(660,420),g=context(c);
  g.fillStyle="#edf4f1";g.fillRect(53,26,565,345);
  for(let i=0;i<5;i++){g.fillStyle="#c8d8d3";g.fillRect(53,48+i*70,565,2)}
  const series=variant?[210,120,300,210,240,95,190,250]:[74,188,110,288,174,246,315,229];
  for(const [i,v] of series.entries()){
   g.fillStyle=i%3===0?"#e99447":"#238375";g.fillRect(72+68*i,369-v,39,v)
  }
  g.strokeStyle="#1f3855";g.lineWidth=6;g.beginPath();
  for(const [i,v] of series.entries())g.lineTo(91+68*i,314-v*.77-(i%3)*12);
  g.stroke();
  g.fillStyle="#152b42";g.fillRect(51,24,5,348);g.fillRect(51,368,570,5);
  return c
 }
 async function example(){
  const a=chart(),opposite=rotate(a,true,0);
  const item=async(c,label)=>make(c,{kind:"synthetic",localName:label,demo:true,
   sha256:await BylineBag.hash(c.getContext("2d").getImageData(0,0,c.width,c.height).data)});
  return [[await item(a,"虚构数据 · 原图")],[await item(section(opposite,full(opposite),510),"翻转并缩小"),await item(chart(1),"同一坐标轴，另一组数据")]]
 }
 function difference(rgba,gain){
  if(![1,4,16].includes(gain))throw Error("未知的显示倍率。");
  for(let k=0;k<rgba.length;k+=4){
   const value=Math.min(255,gain*Math.max(rgba[k],rgba[k+1],rgba[k+2]));
   rgba[k]=rgba[k+1]=rgba[k+2]=value
  }
 }
 function restore(items,snapshot){
  const index=items.findIndex(x=>x.sha256===snapshot?.sha256&&x.kind===snapshot.kind&&(x.page||null)===snapshot.page);
  if(index<0)throw Error("没有载入相同的原文件与页码。请按原顺序载入两组材料。");
  // Older figure-pair/1 records only supported Poppler.
  if(snapshot.kind==="pdf"&&(items[index].engine??"Poppler")!==(snapshot.engine??"Poppler"))
   throw Error("PDF 渲染引擎不同。请按原记录选择相同的引擎并重新载入。 Use the original PDF renderer.");
  const c=items[index].canvas;
  if(c.width!==snapshot.display?.width||c.height!==snapshot.display?.height)throw Error("渲染尺寸发生变化，无法按原坐标复现。");
  const {x,y,width,height}=snapshot.crop||{};
  if(![x,y,width,height].every(Number.isInteger)||x<0||y<0||width<1||height<1||x+width>c.width||y+height>c.height)
   throw Error("记录中的选区越界。");
  return {index,box:{x,y,width,height}}
 }
 function compareRecord(current,old){
  if(!["left","right"].every(k=>["sha256","width","height"].every(f=>current[k].sample[f]===old[k]?.sample?.[f])))return "pixels";
  const a=current.match,b=old.match;
  if(!["method","status","reason","rotation","mirror","exact","score","overlap","structure","aspectDelta"].every(k=>a[k]===b?.[k])||
     !["a","b"].every(t=>["x","y","width","height"].every(k=>a[t][k]===b?.[t]?.[k])))return "result";
  return "same"
 }
 return {pages,dimensions,scaled,full,region,canvas,context,section,rotate,read,measure,describe,example,difference,restore,compareRecord}
})();
if(typeof module!=="undefined")module.exports=FigureInput;
