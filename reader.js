"use strict";
(()=>{
 const root=$("reader56"),settings=$("engine56");
 const en=()=>document.documentElement.dataset.guide==="en";
 const t=(zh,eng)=>en()?eng:zh;
 const strings=[];
 function label(el,zh,eng){
  strings.push(()=>el.textContent=t(zh,eng));strings.at(-1)();return el
 }
 function tag(type,zh,eng,cls=""){return label(node(type,"",cls),zh,eng)}
 function action(k,zh,eng,handler,cls=""){
  const el=tag("button",zh,eng,cls);el.type="button";el.id="read"+k;el.onclick=handler;return el
 }
 const menu=node("select");menu.id="pdfMode56";menu.setAttribute("aria-label","本地 PDF 引擎 / Local PDF engine");
 menu.add(new Option("PDF.js "+BrowserPdf.engine.split(" ")[1],"browser"));
 if(live)menu.add(new Option("Poppler","server"));
 menu.value=live?"server":"browser";
 menu.onchange=()=>{BrowserPdf.choose(menu.value==="browser");refresh()};
 const about=tag("a","使用说明 ↗","Guide ↗");about.href="READER.md";about.target="_blank";about.rel="noreferrer";
 const modeHint=node("span");
 settings.append(tag("b","本地 PDF","Local PDFs"),menu,modeHint,about);
 const head=node("div","","readIntro"),intro=node("div"),toolbar=node("div","","readActions");
 const picker=node("input");picker.type="file";picker.hidden=true;picker.accept=".pdf,application/pdf";picker.id="readFile";
 const open=action("Open","打开 PDF","Open PDF",()=>picker.click(),"go");
 const demo=action("Demo","试读虚构 PDF","Try sample",()=>{
  const bytes=Uint8Array.from(atob(RoleDemoPage.sample),c=>c.charCodeAt(0));
  start(new File([bytes],"aeroplane.pdf",{type:"application/pdf"}),true)
 });
 intro.append(tag("small","本机阅读　／　PDF.js","LOCAL READER　／　PDF.js"),
  tag("h2","点选原文中的姓名，追到脚注。","Pick a name. Follow the footnote."),
  tag("p","拖入论文或选择文件，浏览器直接读取。文件上限 24 MiB。","Drop a paper here or choose a file. Read up to 24 MiB in this browser."));
 toolbar.append(open,demo,picker);head.append(intro,toolbar);
 const status=node("div","","readStatus");status.id="readStatus";status.setAttribute("role","status");
 const clear=action("Clear","移除原件","Remove PDF",()=>{if(canReplace())reset()});
 const cancel=action("Cancel","取消读取","Cancel reading",()=>reset());
 const panel=node("div","","readBody"),top=node("div","","readHead"),meta=node("b");
 const preview=node("div","","readPage"),side=node("div","","readNotes");
 const pageImage=new Image();pageImage.alt="PDF 首页 / First page";pageImage.draggable=false;
 const names=node("textarea");names.rows=4;names.id="readNames";names.spellcheck=false;
 const topic=node("input");topic.id="readTitle";topic.maxLength=400;
 const title=tag("label","论文题名或版本（可选）","Title or version (optional)");title.htmlFor=topic.id;
 const roster=tag("label","按署名次序，每行一个姓名","Byline order, one name per line");roster.htmlFor=names.id;
 const explain=tag("p","按顺序点选首页姓名，再点一次可取消。同一行有多人时，请手动分行并去掉机构编号。","Select names in order. Click a line again to undo it. Split shared lines and remove affiliation numbers.","caption");
 const next=action("Proof","查看署名证据 →","Check byline →",()=>{
  if(record)openProof55({page:record.page,names:names.value,title:topic.value,demo:record.sample})
 },"go");
 const undo=action("Undo","撤销末行","Undo last line",()=>{names.value=names.value.trimEnd().split("\n").slice(0,-1).join("\n");mark()});
 const tally=node("p","","caption");tally.setAttribute("role","status");
 const tools=node("div","","readActions"),source=node("details"),digest=node("p","","caption"),notes=node("div","","caption");
 source.append(tag("summary","原件与识别范围","File and coverage"),digest,notes);
 const transfers=[
  ["citeMapTab","citeMapFile","引文定位","Map citations"],
  ["referenceTab","refFile","参考文献","List references"],
  ["figureTab","figAFiles","图像 A","Figures A"],
  ["parallelTab","paraAFile","中英对照 A","Passages A"],
  ["cvTab","cvFile","简历对账","CV check"]
 ];
 for(const [tab,id,zh,eng] of transfers)tools.append(action("To"+id,zh,eng,()=>transfer(tab,id,zh,eng)));
 const others=node("div","","readMore");
 others.append(tag("b","用同一份 PDF 继续","Use this PDF in another tool"),tools,tag("p","在浏览器中替换目标页的输入。不会自动发起检索或调用 AI。","Uses the browser reader and replaces the destination input. No automatic lookup or AI call.","caption"));
 const controls=node("div","","readActions");controls.append(next,undo);
 side.append(explain,title,topic,roster,names,tally,controls,source,others);
 const columns=node("div","","readColumns");columns.append(preview,side);top.append(meta,clear);
 panel.append(top,columns);root.append(head,status,cancel,panel);
 let record=null,owner=null,anchors=[];
 function refresh(){
  const route=location.hash.slice(1);
  settings.hidden=!["proof","figures","cv","references","parallel","cite-map"].includes(route);
  menu.hidden=!live;
  modeHint.textContent=live?(BrowserPdf.active()?t("浏览器读取新文件","New files open in the browser"):
    t("需已安装 Poppler，可切换 PDF.js","Requires Poppler or switch to PDF.js")):
    t("浏览器读取 · 无需安装","Browser reader · No installation");
  if(!record)return;
  const {page,sample,file}=record;
  meta.textContent=(sample?t("虚构论文","Fictional paper"):file.name)+"　·　1 / "+page.total+"　·　"+page.engine;
  digest.textContent=t("仅预览首页。提取到 ","Page 1 only. Extracted ")+page.lines.length+t(" 行。"," lines.")+" SHA-256 "+page.sha256;
  notes.textContent=page.notes.join(" ");
  if(!page.lines.length)notes.textContent+=" "+t("没有可点选的文字层，未进行 OCR。","No selectable text. No OCR was run.");
  source.open=!!notes.textContent;
  others.hidden=sample;mark()
 }
 function mark(){
  const rows=names.value.split("\n");
  const count=rows.filter(x=>x.trim()).length;
  for(const a of anchors){
   if(rows[a.index]!==a.text)a.index=-1;
   a.el.setAttribute("aria-pressed",String(a.index>=0))
  }
  undo.disabled=count===0;
  tally.textContent=t("名单共 "+count+" 行 · 请核对署名顺序",count+" rows · Check byline order")
 }
 function display(){
  const {page}=record;
  pageImage.src="data:image/png;base64,"+page.image;
  preview.replaceChildren(pageImage);anchors=[];
  for(const [i,line] of page.lines.entries()){
   const el=node("button");el.type="button";
   el.title="L"+(i+1)+" · "+line.text;el.setAttribute("aria-label",el.title);
   el.style.left=100*line.x/page.width+"%";el.style.width=100*line.w/page.width+"%";
   el.style.top=100*line.y/page.height+"%";el.style.height=100*line.h/page.height+"%";
   const text=line.text.replace(/[\s*†‡§¶#✉]+$/gu,"").trim();
   const anchor={el,text,index:-1};
   el.disabled=!text;
   el.onclick=()=>{
    const rows=names.value.trimEnd()?names.value.trimEnd().split("\n"):[];
    if(anchor.index>=0){
     rows.splice(anchor.index,1);
     for(const a of anchors)if(a.index>anchor.index)a.index--;
     anchor.index=-1
    }else{anchor.index=rows.length;rows.push(text)}
    names.value=rows.join("\n");mark()
   };
   preview.append(el);anchors.push(anchor)
  }
  mark();refresh();panel.hidden=false
 }
 function transfer(tab,id,zh,eng){
  if(!record||record.sample||owner)return;
  const el=$(id);
  if(!el||el.disabled||el.closest("[inert]")||!window.DataTransfer){
   status.textContent=t("请到目标页手动选择原件。","Select the source file from the destination tool.");return
  }
  if(!confirm(t("将当前 PDF 载入「"+zh+"」并替换该页输入。请先保存已有记录。继续吗？",
    "Replace the input in "+eng+" with this PDF? Save existing notes first.")))return;
  try{
   const data=new DataTransfer();data.items.add(record.file);el.files=data.files;
   menu.value="browser";BrowserPdf.choose(true);
   $(tab).click();refresh();el.dispatchEvent(new Event("change",{bubbles:true}));
   settings.scrollIntoView({block:"start"})
  }catch{status.textContent=t("请到目标页手动选择 PDF。","Choose the file from the destination tool.")}
 }
 function canReplace(){
  return !(names.value.trim()||topic.value.trim())||confirm(t("清除阅读区的名单和题名？其他工具中的记录会保留。","Clear the reader's names and title? Other tools keep their copies."))
 }
 function reset(){
  owner?.abort();owner=null;record=null;anchors=[];
  preview.replaceChildren();pageImage.removeAttribute("src");meta.textContent=digest.textContent=notes.textContent="";
  names.value=topic.value=status.textContent=tally.textContent="";panel.hidden=cancel.hidden=true;
  root.removeAttribute("aria-busy");open.disabled=demo.disabled=false
 }
 async function start(file,sample=false){
  if(owner||!canReplace())return;
  reset();
  const session=new AbortController();owner=session;
  open.disabled=demo.disabled=true;cancel.hidden=false;root.setAttribute("aria-busy","true");
  status.textContent=t("正在浏览器中读取首页…","Opening page 1 in this browser…");
  try{
   const page=await BrowserPdf.front(file,session.signal);
   if(owner!==session)return;
   const example=page.sha256===RoleDemoPage.sha256;
   if(sample&&!example)throw Error("Example digest mismatch");
   record={page,file,sample:example};
   if(example)topic.value="Timing a paper aeroplane · synthetic";
   status.textContent="";display()
  }catch(e){
   if(owner!==session)return;
   reset();status.textContent=e.code&&e.message?e.message:t("无法读取 PDF。请检查文件格式。","The PDF could not be opened.")
  }finally{
   if(owner===session){
    owner=null;open.disabled=demo.disabled=false;cancel.hidden=true;root.removeAttribute("aria-busy")
   }
  }
 }
 names.addEventListener("input",mark);
 picker.onchange=()=>{const f=picker.files[0];picker.value="";if(f)start(f)};
 head.ondragover=e=>{e.preventDefault();head.classList.add("dragging")};
 head.ondragleave=()=>head.classList.remove("dragging");
 head.ondrop=e=>{
  e.preventDefault();head.classList.remove("dragging");
  if(e.dataTransfer.files.length===1)start(e.dataTransfer.files[0]);
  else status.textContent=t("请一次拖入一个 PDF。","Drop one PDF at a time.")
 };
 document.addEventListener("guidechange",()=>{for(const fn of strings)fn();refresh()});
 window.addEventListener("hashchange",refresh);reset();refresh()
})();
