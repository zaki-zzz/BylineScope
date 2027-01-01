"use strict";
// Reconstruct nearby runs in content-stream order. A text box estimates a font's
// extent, not the ink of each glyph. No reading-order inference across columns.
const BrowserLines=(()=>{
 const maxUnits=524288,maxLines=4096;
 const marker=/^(?:[*†‡§¶#✉]{1,2}|[⁰¹²³⁴⁵⁶⁷⁸⁹\d]{1,3}[,*†‡]?)$/u;
 const cjk=/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]$/u;
 const startsCjk=/^[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u;
 const warning={
  invalid:"部分文字超出页面或缺少有效坐标，已跳过。 / Off-page or unpositioned text omitted.",
  clipped:"部分文字框在页边被裁切。 / Some text boxes cross the page edge.",
  tall:"过高的文字行仅保留文字和位置，无法截取选区。 / Tall lines retained for reading only.",
  break:"单个文字片段含换行，请回看版面。 / Embedded line break. Check the page layout."
 };
 function matrix(m){
  if(!(Array.isArray(m)||ArrayBuffer.isView(m))||m.length!==6)return false;
  for(let i=0;i<6;i++)if(!Number.isFinite(m[i]))return false;
  const det=m[0]*m[3]-m[1]*m[2];
  return Number.isFinite(det)&&det!==0
 }
 const limit=()=>{throw Error("limit")};
 // The viewport contains the page offset, rotation, user unit and display scale.
 // The advance is already in page units. Font size applies only to the cross axis.
 function measure(item,style,v){
  const t=item.transform;
  if(!matrix(t))return null;
  const [a,b,c,d,e,f]=v;
  const x=a*t[4]+c*t[5]+e,y=b*t[4]+d*t[5]+f;
  const ax=a*t[0]+c*t[1],ay=b*t[0]+d*t[1],bx=a*t[2]+c*t[3],by=b*t[2]+d*t[3];
  const sx=Math.hypot(ax,ay),em=Math.hypot(bx,by);
  const vertical=style?.vertical||item.dir==="ttb";
  const size=vertical?item.height:item.width;
  if(!Number.isFinite(size)||size<=0||!(sx>0&&em>0))return null;
  const length=vertical?size*em/Math.hypot(t[2],t[3]):size*sx/Math.hypot(t[0],t[1]);
  const u=(vertical?-ay:ax)/sx,w=(vertical?ax:ay)/sx;
  const ascent=style?.ascent,descent=style?.descent;
  const asc=Number.isFinite(ascent)&&ascent>0&&ascent<=2?ascent:0.8;
  const desc=Number.isFinite(descent)&&descent<=0&&descent>=-1?descent:-0.2;
  const upX=vertical?w*em:bx,upY=vertical?-u*em:by;
  const dx=u*length,dy=w*length;
  const left=x+Math.min(0,dx)+Math.min(asc*upX,desc*upX);
  const right=x+Math.max(0,dx)+Math.max(asc*upX,desc*upX);
  const top=y+Math.min(0,dy)+Math.min(asc*upY,desc*upY);
  const bottom=y+Math.max(0,dy)+Math.max(asc*upY,desc*upY);
  if(![left,right,top,bottom,length].every(Number.isFinite)||right<=left||bottom<=top)return null;
  return {x,y,u,w,length,em,left,right,top,bottom,dir:item.dir||"ltr"}
 }
 // Project the gap along the previous run and the baseline offset across the
 // first regular run. Do not let a series of small shifts drift into another row.
 function separator(row,next,space){
  const base=row.base,last=row.last;
  if(base.dir!==next.dir||base.u*next.u+base.w*next.w<0.999)return null;
  const em=Math.max(base.em,next.em);
  const gap=(next.x-last.x)*last.u+(next.y-last.y)*last.w-last.length;
  const rise=(next.x-base.x)*base.w-(next.y-base.y)*base.u;
  const raised=next.mark&&next.em<=base.em&&rise>0||
   base.mark&&base.em<=next.em&&rise<0;
  if(Math.abs(rise)>(raised?0.65:0.2)*em||!raised&&Math.min(base.em,next.em)<0.64*em)return null;
  if(gap<-0.22*em||gap>Math.min(52,em*(raised?0.4:1.04)))return null;
  if(space)return " ";
  if(gap<0.13*em||cjk.test(last.text)&&startsCjk.test(next.text))return "";
  return " "
 }
 function read(content,viewport){
  if(!matrix(viewport?.transform)||![viewport.width,viewport.height].every(n=>Number.isFinite(n)&&n>0&&n<=4096))throw Error("viewport");
  if(!Array.isArray(content?.items))throw Error("text");
  if(content.items.length>maxUnits)limit();
  const width=Math.ceil(viewport.width),height=Math.ceil(viewport.height);
  const lines=[],notes=new Set(),v=viewport.transform;
  let row=null,space=false,raw=0,units=0;
  function emit(rect,text){
   const x=Math.max(0,Math.floor(rect.left)),y=Math.max(0,Math.floor(rect.top));
   const w=Math.min(width,Math.ceil(rect.right))-x,h=Math.min(height,Math.ceil(rect.bottom))-y;
   units+=text.length;
   if(lines.length>=maxLines||units>maxUnits)limit();
   if(h>224)notes.add(warning.tall);
   lines.push({text,x,y,w,h,kind:"line"});
  }
  function flush(){
   space=false;
   if(row)emit(row,row.parts.join(""));
   row=null
  }
  for(const item of content.items){
   if(typeof item?.str!=="string"){if(item?.hasEOL)flush();continue}
   const s=item.str;
   raw+=s.length;
   if(raw>maxUnits)limit();
   const hard=/[\r\n\f\u2028\u2029]/u.test(s);
   if(hard)flush();
   const text=s.trim().replace(/\s+/gu," ");
   if(!text){
    if(item.hasEOL||hard)flush();
    else if(s)space=true;
    continue
   }
   if(hard)notes.add(warning.break);
   const run=measure(item,content.styles?.[item.fontName],v);
   if(!run||run.left>=viewport.width||run.top>=viewport.height||run.right<=0||run.bottom<=0){
    notes.add(warning.invalid);flush();continue
   }
   if(run.left<0||run.top<0||run.right>width||run.bottom>height)notes.add(warning.clipped);
   if(hard){
    // No per-character geometry is available. Keep the original box on each
    // separate fragment so a break never manufactures a new statement.
    for(const part of s.split(/[\r\n\f\u2028\u2029]+/u)){
     const clean=part.trim().replace(/\s+/gu," ");
     if(clean)emit(run,clean)
    }
    continue
   }
   run.text=text;run.mark=marker.test(text);
   const sep=row?separator(row,run,space||/^\s/u.test(s)):null;
   if(sep===null){
    flush();
    row={base:run,parts:[text],left:run.left,right:run.right,top:run.top,bottom:run.bottom}
   }else{
    row.parts.push(sep,text);
    if(row.base.mark&&!run.mark)row.base=run;
    row.left=Math.min(row.left,run.left);row.right=Math.max(row.right,run.right);
    row.top=Math.min(row.top,run.top);row.bottom=Math.max(row.bottom,run.bottom)
   }
   row.last=run;space=/\s$/u.test(s);
   if(item.hasEOL)flush()
  }
  flush();
  return {lines,notes:[...notes]}
 }
 function spansPair(lines,left,top,right,bottom){
  if(lines.length!==2)return false;
  const [first,last]=lines[0].y<=lines[1].y?lines:[lines[1],lines[0]];
  // A single tight rectangle may have its centre in the interline gap.
  // A page-wide annotation must not turn two unrelated marks into evidence.
  return first.y+first.h<=last.y&&
   last.y-first.y-first.h<=1.5*Math.max(first.h,last.h)&&
   Math.abs(top-first.y)<=first.h/2&&Math.abs(bottom-last.y-last.h)<=last.h/2&&
   lines.every(l=>Math.min(right,l.x+l.w)-Math.max(left,l.x)>=l.w/2)&&
   left>=Math.min(first.x,last.x)-2*Math.max(first.h,last.h)&&
   right<=Math.max(first.x+first.w,last.x+last.w)+2*Math.max(first.h,last.h)
 }
 // PDF.js emits eight coordinates per area, normalized to two horizontal pairs.
 function linkAreas({rect,quadPoints:q}){
  if(q==null)return [rect];
  if(!(Array.isArray(q)||ArrayBuffer.isView(q))||!q.length||q.length%8)return null;
  const areas=[];
  for(let i=0;i<q.length;i+=8){
   const x=q[i],y=q[i+1],x2=q[i+2],y2=q[i+5];
   if(![x,y,x2,y2].every(Number.isFinite)||q[i+3]!==y||q[i+4]!==x||q[i+6]!==x2||q[i+7]!==y2)return null;
   areas.push([x,y,x2,y2])
  }
  return areas
 }
 function rectangularTargets(annotations){
  const targets=new Set();
  for(const a of annotations){
   if(a?.subtype!=="Link"||a.quadPoints!=null||!Array.isArray(a.rect)||
      a.rect.length!==4||!a.rect.every(Number.isFinite))continue;
   const [x,y,x2,y2]=a.rect;
   if(x!==x2&&y!==y2)targets.add(a.url)
  }
  return targets
 }
 // Work in the same viewport as the printed lines. Link rectangles are
 // independent of their visible labels, so never complete a DOI from text.
 function destination(annotations,view,lines){
  const hits=new Set();
  let rectangles,doi="",multiple=false;
  for(const a of annotations){
   if(a?.subtype!=="Link"||typeof a.url!=="string")continue;
   const match=/^https?:\/\/(?:dx\.)?doi\.org\/(10\.\d{4,9}\/[A-Z0-9._:;()+%/-]{1,480})$/i.exec(a.url);
   if(!match)continue;
   if(!Array.isArray(a.rect)||a.rect.length!==4||!a.rect.every(Number.isFinite))return {state:"unreadable"};
   if(!matrix(view.transform))return {state:"unreadable"};
   const [xx,xy,yx,yy,dx,dy]=view.transform;
   const areas=linkAreas(a);
   if(!areas)return {state:"unreadable"};
   for(const [u,v,u2,v2] of areas){
    const x=xx*u+yx*v+dx,y=xy*u+yy*v+dy;
    const x2=xx*u2+yx*v2+dx,y2=xy*u2+yy*v2+dy;
    if(![x,y,x2,y2].every(Number.isFinite))return {state:"unreadable"};
    if(a.quadPoints==null&&u===u2&&v===v2&&
       lines.every(l=>x<l.x||x>l.x+l.w||y<l.y||y>l.y+l.h)){
     rectangles??=rectangularTargets(annotations);
     if(rectangles.has(a.url))continue;
    }
    if(x===x2||y===y2)return {state:"unreadable"};
    const pair=!a.quadPoints?.length&&spansPair(lines,Math.min(x,x2),Math.min(y,y2),Math.max(x,x2),Math.max(y,y2));
    for(const line of lines){
     const w=Math.min(line.x+line.w,Math.max(x,x2))-Math.max(line.x,Math.min(x,x2));
     // Thin continuation links can fit completely inside a taller line.
     // Each vertical interval must contain the centre of the other.
     const separation=Math.abs(y+y2-(2*line.y+line.h));
     const height=Math.abs(y2-y);
     if(!pair&&(height>2*line.h||w<Math.min(line.w,Math.abs(x2-x))*.5||
        separation>Math.min(line.h,height)))continue;
     if(doi&&doi.toLowerCase()!==match[1].toLowerCase())multiple=true;
     doi=doi||match[1];
     hits.add(line)
    }
   }
  }
  if(multiple)return {state:"multiple"};
  return doi?{doi,covered:hits.size}:{state:"absent"}
 }
 return Object.freeze({read,destination})
})();
if(typeof module!=="undefined")module.exports=BrowserLines;
