"use strict";
// Pixel crops only. The text layer identifies lines but is never typeset here.
const RoleClips=(()=>{
 const limits=Object.freeze({side:4096,lines:4096,span:12,width:1664,height:1472});
 const gutter=22,header=62,pad=18,maxDrawHeight=600;
 const invalid=()=>{throw RangeError("无法定位首页高亮，请核对原件与行号。 Check the first page and line numbers.")};
 function area(w,h,x,y,right,bottom){
  x=Math.max(0,Math.floor(x));y=Math.max(0,Math.floor(y));
  return {x,y,w:Math.min(w,Math.ceil(right))-x,h:Math.min(h,Math.ceil(bottom))-y}
 }
 function crop(w,h,lines,first,last,byline){
  if(![first,last].every(n=>Number.isInteger(n)&&n>=1&&n<=lines.length)||last<first||last-first>=limits.span)invalid();
  const marks=[];
  for(let n=first;n<=last;n++){
   const {x,y,w:dx,h:dy}=lines[n-1]||{};
   if(![x,y,dx,dy].every(Number.isFinite)||x<0||y<0||dx<1||dy<1||dy>224||x+dx>w||y+dy>h)invalid();
   marks.push(area(w,h,x,y,x+dx,y+dy))
  }
  const heights=marks.map(m=>m.h).sort((a,b)=>a-b);
  const typical=heights[Math.floor((heights.length-1)/2)];
  // Never stitch together a distant column or an intervening block as one note.
  for(let i=1;i<marks.length;i++){
   const a=marks[i-1],b=marks[i];
   if(b.y<a.y-typical||b.y-a.y-a.h>Math.max(28,typical*2.5)||
      Math.max(a.x,b.x)-Math.min(a.x+a.w,b.x+b.w)>typical*2)invalid()
  }
  const x=Math.min(...marks.map(m=>m.x)),y=Math.min(...marks.map(m=>m.y));
  const right=Math.max(...marks.map(m=>m.x+m.w)),bottom=Math.max(...marks.map(m=>m.y+m.h));
  if(bottom-y>640)invalid();
  const px=Math.min(144,Math.max(18,typical)*(byline?3:1.6));
  const py=Math.min(64,Math.max(8,typical*1.3));
  // Keep the immediate margins, but avoid half a neighbouring author, title
  // or footnote when a separate text box crosses the proposed crop edge.
  let l=x-px,t=y-py,r=right+px,b=bottom+py;
  for(let n=0;n<lines.length;n++){
   if(n+1>=first&&n+1<=last)continue;
   const {x:u,y:v,w:dx,h:dy}=lines[n]||{};
   if(![u,v,dx,dy].every(Number.isFinite)||dx<=0||dy<=0||u<0||v<0||u+dx>w||v+dy>h)continue;
   if(u>=r||v>=b||u+dx<=l||v+dy<=t)continue;
   if(u>=l&&v>=t&&u+dx<=r&&v+dy<=b)continue;
   if(v+dy<=y)t=Math.max(t,(v+dy+y)/2);
   else if(v>=bottom)b=Math.min(b,(v+bottom)/2);
   else if(u+dx<=x)l=Math.max(l,(u+dx+x)/2);
   else if(u>=right)r=Math.min(r,(u+right)/2)
  }
  const src=area(w,h,l,t,r,b);
  const scale=Math.min(2.5,Math.max(1,32/typical),maxDrawHeight/src.h);
  return {first,last,marks,src,scale}
 }
 function plan(w,h,lines,item){
  if(![w,h].every(n=>Number.isInteger(n)&&n>0&&n<=limits.side)||
     !Array.isArray(lines)||!lines.length||lines.length>limits.lines||!item)invalid();
  const panels=[crop(w,h,lines,item.authorLine,item.authorLine,true),crop(w,h,lines,item.line,item.end,false)];
  const width=Math.min(limits.width,Math.max(720,...panels.map(p=>Math.ceil(p.src.w*p.scale)+2*gutter)));
  let height=0;
  for(const panel of panels){
   const {src}=panel,scale=Math.min(panel.scale,(width-2*gutter)/src.w);
   const dw=Math.round(src.w*scale),dh=Math.round(src.h*scale);
   if(!dw||!dh)invalid();
   panel.dst={x:Math.floor((width-dw)/2),y:height+header,w:dw,h:dh};
   delete panel.scale;
   height+=header+dh+pad
  }
  if(height>limits.height)invalid();
  return {width,height,panels}
 }
 const label=p=>p.first===p.last?"L"+p.first:"L"+p.first+"–"+p.last;
 function draw(g,img,panel,byline,width,shared){
  const {src:s,dst:d,marks}=panel;
  const top=d.y-header;
  const ink=byline?"#12604a":"#85500a";
  g.fillStyle=byline?"#eef6f1":"#fff6e8";
  g.fillRect(0,top,width,header-8);
  g.fillStyle=ink;g.fillRect(0,top,7,header-8);
  g.font='600 24px "Segoe UI","Microsoft YaHei",sans-serif';
  g.textAlign="left";g.textBaseline="middle";
  g.fillText(byline?(shared?"声明中的姓名  /  Name in note":"署名栏  /  Byline"):"声明  /  Note",gutter,top+27);
  g.textAlign="right";g.font='600 21px Consolas,monospace';
  g.fillText("P1    "+label(panel),width-gutter,top+27);
  g.drawImage(img,s.x,s.y,s.w,s.h,d.x,d.y,d.w,d.h);
  g.save();g.beginPath();g.rect(d.x,d.y,d.w,d.h);g.clip();
  // Multiplication leaves black glyphs intact. The labels stay outside the source image.
  g.globalCompositeOperation="multiply";
  g.fillStyle=byline?"#b9efd0":"#ffe2a1";
  const rx=d.w/s.w,ry=d.h/s.h;
  for(const m of marks){
   const x=d.x+(m.x-s.x)*rx,y=d.y+(m.y-s.y)*ry;
   g.fillRect(x-3,y-1,m.w*rx+6,m.h*ry+2)
  }
  g.restore()
 }
 async function render(img,lines,item){
  if(typeof document==="undefined"||typeof HTMLImageElement==="undefined"||
      !(img instanceof HTMLImageElement)||!img.complete||!img.naturalWidth)
   throw TypeError("请等待 PDF 首页载入。 Load the first-page image first.");
  const {width,height,panels}=plan(img.naturalWidth,img.naturalHeight,lines,item);
  const c=document.createElement("canvas");c.width=width;c.height=height;
  const g=c.getContext("2d");
  if(!g)throw Error("浏览器无法创建画布。 Canvas unavailable.");
  g.fillStyle="#ffffff";g.fillRect(0,0,width,height);
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";
  const shared=item.authorLine===item.line;
  panels.forEach((panel,i)=>draw(g,img,panel,i===0,width,shared));
  try{g.getImageData(0,0,1,1)}
  catch{throw Error("无法在本机导出此图像。 Image unavailable for local export.")}
  c.setAttribute("role","img");
  c.setAttribute("aria-label","首页原图节选 / First page · "+(shared?"声明中姓名 / Name in note ":"署名 / Byline ")+label(panels[0])+" · 声明 / Note "+label(panels[1]));
  return c
 }
 return Object.freeze({plan,render,limits})
})();
if(typeof module!=="undefined")module.exports=RoleClips;
