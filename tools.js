"use strict";
window.extractText50=async function(file){
 if(BrowserPdf.active())return BrowserPdf.extract(file);
 if(!file.size||file.size>24*1024*1024)throw Error("PDF 大小须在 24 MiB 以内。");
 const r=await fetch("/api/extract",{method:"POST",headers:{"Content-Type":"application/pdf","X-Study":"1"},body:file});
 const data=await r.json();
 if(!r.ok)throw Error(r.status===429?"上个任务还在运行，请稍后重试。":({
  need_poppler:"请在本机安装 Poppler 后重试。",no_text:"未能提取文字层，请改用纯文本。",not_pdf:"请选择 PDF 文件。"
 })[data.error]||"读取 PDF 失败，请检查文字层和 Poppler。");
 return data
};
$("closePage").onclick=()=>$("firstPage").close();
let generation49=0;
$("firstPage").onclose=()=>{++generation49;$("pageOutput").replaceChildren()};
async function showPage49(id,names=[],file=null,expected=""){
 const token=++generation49,out=$("pageOutput");
 out.textContent=file?"正在本机渲染…":"正在读取可公开访问的首页…";
 $("firstPage").showModal();
 try{
  let d;
  if(file){
   const r=await fetch("/api/front-local",{method:"POST",headers:{"X-Study":"1","Content-Type":"application/pdf"},body:file});
   if(!r.ok)throw Error();
   d=await r.json()
  }else{
   const terms=[...new Set(names.filter(Boolean).map(n=>n.replace(/\s+[0-9]{4}$/,"").slice(0,120)))].slice(0,24);
   d=await request47("front",{id,terms})
  }
  const image=new Image();
  image.src="data:image/png;base64,"+d.image;await image.decode();
  if(token!==generation49)return;
  const canvas=node("canvas");canvas.width=d.width;canvas.height=d.height;canvas.setAttribute("aria-label","PDF 首页");
  const ctx=canvas.getContext("2d");
  const toggle=do46("隐藏高亮",()=>{visible=!visible;paint()});
  const zoom=do46("放大原图",()=>{zoom.textContent=canvas.classList.toggle("zoom")?"适合宽度":"放大原图"});
  let visible=true;
  function paint(){
   ctx.drawImage(image,0,0);toggle.textContent=visible?"隐藏高亮":"显示高亮";
   if(visible)for(const b of d.boxes){
    ctx.fillStyle=b.kind==="name"?"rgba(0,185,170,.28)":"rgba(250,180,8,.36)";
    ctx.fillRect(b.x,b.y,b.w,b.h)
   }
  }
  paint();
  const wrapper=node("div","","sheet49");wrapper.append(canvas);
  const controls=node("div","","row");controls.append(toggle,zoom,node("span","青色 · 姓名　黄色 · 脚注关键词","caption"));
  if(expected&&d.sha256!==expected)d.notes.unshift("本次取得的 PDF 与已打开文件的哈希不同，请核实版本。");
  out.replaceChildren(node("p",d.notes.join(" ")),controls,wrapper,node("p","SHA-256 · "+d.sha256,"caption"))
 }catch{
  if(token===generation49)out.textContent="无法显示首页。请确认已安装 Poppler 的 pdftoppm 与 pdftotext。公开全文不可用时，可在「论文复算」中选择已取得的本机 PDF。"
 }
}
