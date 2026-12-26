"use strict";
const openProof55=(()=>{
 const panel=$("proofPanel"),P=RoleProof;
 const en=()=>document.documentElement.dataset.guide==="en";
 const t=(zh,eng)=>en()?eng:zh;
 const roles=k=>t(...({equal:["同等贡献","Equal"],cofirst:["共同一作","Joint first"],colast:["共同末位","Joint last"],corresponding:["通讯作者","Corresponding"],cocorresponding:["共同通讯","Joint contact"]})[k]);
 const tiers=k=>t(...({original:["原始材料","Primary"],full_text_annotation:["全文注释","Full text"],aggregated_metadata:["汇总记录","Aggregated"]})[k]);
 const decisions=k=>t(...({pending:["待看原文","Pending"],confirmed:["文字支持","Supported"],uncertain:["仍有疑问","Unclear"],excluded:["关联有误","Wrong link"]})[k]);
 const warns=k=>t(...({tex_order:["LaTeX 署名顺序或人数不同","TeX roster differs"],registry_order:["目录署名顺序或人数不同","Catalog roster differs"],duplicate_names:["名单含重名","Repeated names"],tex_partial:["LaTeX 提取不完整","Partial TeX extraction"]})[k]);
 const id=(el,k)=>{el.id="proof"+k;return el};
 const button=(k,name,fn,cls="")=>id(do46(name,fn,cls),k);
 const bar=(...els)=>{const wrap=node("div","","proofBar");wrap.append(...els);return wrap};
 const guide=(file,name)=>{const a=node("a",name+" ↗");a.href=file+".md";a.target="_blank";a.rel="noreferrer";return a};
 const sha=bytes=>BylineBag.hash(bytes);
 const field=(k,placeholder,rows=0)=>{
  const el=id(node(rows?"textarea":"input"),k);if(rows)el.rows=rows;
  el.placeholder=placeholder;el.setAttribute("aria-label",placeholder);el.spellcheck=false;
  return el
 };
 const loc=field("Title","题名、版本或 DOI"),names=field("Names","按原文顺序，每行一人",4),tex=field("Tex","粘贴署名相关 LaTeX 源码",5);
 loc.maxLength=400;
 const note=id(node("div","","caption"),"Status"),edit=node("div"),summary=node("div"),out=id(node("div"),"Result");
 note.setAttribute("role","status");
 let catalog=null,page=null,source=null,fileText=null,active=null,busy=false,example=false;
 const pdfLabel=node("p","","caption"),picked=node("div","","caption");
 const save=(file,obj)=>save46(file+".json",JSON.stringify(obj,null,2),"application/json");
 const list=()=>P.roster(names.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean));
 const errors={roster:"名单最多 512 人，每人 180 字。 Check the author list.",
  different:"当前材料、版本或提取结果与报告不同。 Original sources or results differ.",
  review:"复核记录格式错误。 Malformed notes.",encoding:"需 UTF-8 纯文本。 Use UTF-8 text.",
  pdf:"无法读取首页。请检查大小，或选择浏览器引擎。 Check file size or choose the browser engine.",
  limit:"材料过大，请缩小范围。 Reduce the input size.",
  empty:"请提供 PDF、LaTeX 或从论文列表载入记录。 Add a source first."};
 async function task(fn){
  if(busy)return;
  busy=true;edit.inert=out.inert=true;panel.setAttribute("aria-busy","true");note.textContent="";
  try{await fn()}catch(err){note.textContent=((err.code&&err.message)||errors[err.message]||"请核对当前材料的格式和长度。 Check file format and limits.")+(active?" 保留上次结果。 Previous results retained.":"")}
  finally{busy=false;edit.inert=out.inert=false;panel.removeAttribute("aria-busy")}
 }
 function picker(k,accept,work){
  const input=id(node("input"),k);input.type="file";input.hidden=true;input.accept=accept;
  input.onchange=()=>{const f=input.files[0];input.value="";if(f)task(()=>work(f))};
  return input
 }
 async function textFile(f,limit){
  if(!f.size||f.size>limit)throw Error("limit");
  const bytes=await f.arrayBuffer();let value;
  try{value=new TextDecoder("utf-8",{fatal:true}).decode(bytes)}catch{throw Error("encoding")}
  return {hash:await sha(bytes),value}
 }
 function forget(){
  if(active?.reviews.some(r=>r.state!=="pending"||r.note))note.textContent="材料已改动，旧记录已清除。 Inputs changed. Notes cleared.";
  active=null;out.replaceChildren();summary.replaceChildren()
 }
 function clear(){
  page=source=catalog=fileText=null;example=false;
  loc.value=names.value=tex.value="";forget();note.textContent="";refresh()
 }
 function canReplace(){
  return !(active?.reviews.some(x=>x.state!=="pending"||x.note)||page||catalog||names.value||tex.value||loc.value)||
   confirm("更换当前材料并清除笔记？ Replace inputs and notes?")
 }
 const local=picker("PDF",".pdf",async f=>{
  if(f.size>24*1024*1024||!f.size)throw Error("pdf");
  const digest=await sha(await f.arrayBuffer());
  let data;
  if(BrowserPdf.active())data=await BrowserPdf.front(f);
  else{
   const r=await fetch("/api/front-local",{method:"POST",headers:{"X-Study":"1","X-Byline":"1","Content-Type":"application/pdf"},body:f});
   if(!r.ok)throw Error("pdf");
   data=await r.json()
  }
  if(data.sha256!==digest)throw Error("pdf");
  forget();page=data;source="local";refresh()
 });
 const texFile=picker("File",".tex,.txt",async f=>{
  const {value,hash}=await textFile(f,2097152);
  if(value.length>524288)throw Error("limit");
  forget();tex.value=value;fileText=hash;refresh()
 });
 for(const el of [names,tex,loc])el.oninput=()=>{if(el===tex)fileText=null;forget();refresh()};
 const remote=button("Fetch","读取公开首页",()=>task(async()=>{
  const data=await request47("front",{id:catalog.identifier,byline:true});
  forget();page=data;source=data.source||"public";refresh();await calculate()
 }));
 const drop=button("Drop","移除 PDF",()=>{forget();page=null;source=null;refresh()});
 function refresh(){
  pdfLabel.textContent=page?(page.engine||"Poppler")+" · "+page.lines.length+t(" 行"," lines")+" · SHA-256 "+page.sha256:
   t("支持 24 MiB 以内本地 PDF 首页","Local PDF first page up to 24 MiB");
  picked.textContent=(example?t("含虚构示例　","Synthetic sample　"):"")+(catalog?t("从论文列表载入：","Loaded from list: ")+catalog.title:"");
  remote.hidden=!live||!catalog?.identifier;
  drop.hidden=!page
 }
 async function calculate(){
  if(!page&&!tex.value.trim()&&!catalog)throw Error("empty");
  const draft=tex.value.trim()?TexRoles.scan(tex.value):null;
  const typed=list(),authors=typed.length?typed:P.roster(draft?.names||[]);
  const scan=page?PdfRoles.scan(page.lines.map(r=>r.text),authors):null;
  if(page?.engine)scan.notes.push(...page.notes);
  const match=P.compare({names:authors,tex:draft,pdf:scan,registry:catalog});
  const facts={...match,title:loc.value.trim(),doi:catalog?.doi||"",work:catalog?.key||"",alpha:!!catalog?.alpha,
   roster:typed.length?"input":authors.length?"LaTeX":"none",example,registry:catalog?catalog.names:[],
   pdf:page?{sha256:page.sha256,source,...(page.engine?{engine:page.engine}:{}),lines:page.lines.length,layout:await sha(BylineBag.bytes(JSON.stringify(page.lines)))}:null,
   tex:draft?{sha256:await sha(BylineBag.bytes(tex.value)),original:fileText,names:draft.names}:null,
   notes:[...(draft?.notes||[]),...(scan?.notes||[])]};
  const previous=active&&P.canonical(active.facts)===P.canonical(facts)?active.reviews:null;
  const reviews=previous||facts.items.map(x=>({id:x.id,state:"pending",note:""}));
  active={facts,reviews,generated:new Date().toISOString()};
  draw()
 }
 function report(){return {schema:"authorship/1",demo:example,...active}}
 const load=picker("Restore",".json",async f=>{
  if(!active)throw Error("empty");
  const doc=JSON.parse((await textFile(f,16*1024*1024)).value);
  const reviews=P.restore(doc,active.facts);
  if(active.reviews.some(x=>x.note||x.state!=="pending")&&!confirm("替换当前笔记？ Replace review notes?"))return;
  active.reviews=reviews;draw();
  note.textContent="材料与识别结果一致，已载入笔记。 Sources and extraction match. Notes loaded."
 });
 const demo=button("Demo","试用虚构论文",()=>task(async()=>{
  if(!canReplace())return;
  clear();example=true;loc.value="Timing a paper aeroplane · synthetic";
  page=RoleDemoPage;source="example";tex.value=TexRoles.demo;
  names.value="Ada Demo\nBo Example\nCy Fixture";refresh();await calculate()
 }));
 const a=node("div"),b=node("div"),pair=node("div","","proofSides");
 const selectPdf=button("Open","打开 PDF",()=>local.click());
 const clearBtn=button("Clear","清空",clear),guideProof=guide("PROOF","操作说明");
 const chooseTex=button("Choose","打开 TeX",()=>texFile.click()),guideTex=guide("TEX-ROLES","语法说明");
 const runBtn=button("Run","对照署名",()=>task(calculate),"go"),loadBtn=button("Load","载入已存笔记",()=>load.click());
 const bylineLabel=label46("署名顺序",names),texLabel=label46("LaTeX 源码",tex);
 const texHint=node("p","静态解析文本，不执行编译；名单留空时使用源码顺序。","caption");
 const saveHint=node("p","修改输入前请先导出；载入笔记需先在相同材料上运行对照。","caption");
 const pageTitle=node("h1","署名证据核对"),pageLead=node("p","并排核对 PDF 首页、LaTeX 源码与目录记录中的姓名、贡献说明和通讯标记。");
 a.append(bylineLabel,bar(selectPdf,remote,drop,local),pdfLabel);
 b.append(texLabel,bar(chooseTex,texFile,guideTex),texHint);
 pair.append(a,b);
 edit.append(bar(demo,clearBtn,guideProof),picked,loc,pair,bar(runBtn,loadBtn,load),saveHint);
 panel.append(pageTitle,pageLead,edit,note,summary,out);
 function syncProofLang(){
  pageTitle.textContent=t("署名证据核对","Byline evidence");
  pageLead.textContent=t("并排核对 PDF 首页、LaTeX 源码与目录记录中的姓名、贡献说明和通讯标记。","Compare author order, contribution notes and correspondence markers across PDF, LaTeX and catalog records.");
  demo.textContent=t("试用虚构论文","Try sample");
  clearBtn.textContent=t("清空","Clear");
  guideProof.textContent=t("操作说明 ↗","Guide ↗");
  selectPdf.textContent=t("打开 PDF","Open PDF");
  remote.textContent=t("读取公开首页","Fetch PDF");
  drop.textContent=t("移除 PDF","Remove PDF");
  chooseTex.textContent=t("打开 TeX","Open TeX");
  guideTex.textContent=t("语法说明 ↗","Syntax ↗");
  runBtn.textContent=t("对照署名","Compare byline");
  loadBtn.textContent=t("载入已存笔记","Restore notes");
  bylineLabel.firstChild.nodeValue=t("署名顺序","Byline order");
  texLabel.firstChild.nodeValue=t("LaTeX 源码","LaTeX source");
  loc.placeholder=t("题名、版本或 DOI","Title, version or DOI");
  names.placeholder=t("按原文顺序，每行一人","One author name per line");
  tex.placeholder=t("粘贴署名相关 LaTeX 源码","Paste TeX author declarations");
  texHint.textContent=t("静态解析文本，不执行编译；名单留空时使用源码顺序。","Static parsing only. Leave byline blank to use TeX order.");
  saveHint.textContent=t("修改输入前请先导出；载入笔记需先在相同材料上运行对照。","Export before editing. Run comparison on identical inputs before restoring notes.");
  refresh();if(active)draw()
 }
 document.addEventListener("guidechange",syncProofLang);refresh();
 function draw(){
  summary.replaceChildren();out.replaceChildren();
  const state=active,f=state.facts,totals=f.summary;
  const banner=node("div","","proofTotals");
  for(const [label,value] of [[t("署名人数","Authors"),totals.authors],[t("角色依据","Entries"),totals.entries],[t("待关联","Unbound"),totals.unresolved],[t("名单差异","Differences"),totals.differences]]){
   const tile=node("div");tile.append(node("b",String(value)),node("span",label));banner.append(tile)
  }
  summary.append(banner);
  if(f.example)summary.append(node("b",t("含虚构材料","Includes synthetic material")));
  if(f.pdf&&!f.pdf.lines)summary.append(node("p",t("未定位到可用的文字行，请查看完整首页。","No usable text lines. Inspect the full page."),"proofWarn"));
  if(f.pdf&&!totals.authors)summary.append(node("p",t("请按原文输入署名名单，或载入同一版本的 TeX。","Add the byline or matching TeX to link names."),"proofWarn"));
  if(f.alpha)summary.append(node("p",t("可能按字母排序，位次不能说明贡献比例。","Check alphabetical ordering."),"proofWarn"));
  for(const w of f.warnings)summary.append(node("p",warns(w),"proofWarn"));
  for(const record of f.comparisons.filter(x=>x.state==="different")){
   summary.append(node("p",roles(record.kind)+" · "+t("名单不一致，分开保留：","Lists differ: ")+
    record.sources.map(s=>s.origin+" "+s.positions.map(i=>"#"+i).join(", ")+(s.partial?" (?)":"")).join(" / "),"proofWarn"))
  }
  const more=node("details");
  more.append(node("summary",t("来源与提取范围","Sources and coverage")));
  if(f.pdf)more.append(node("p","PDF SHA-256　"+f.pdf.sha256),f.pdf.source.startsWith("https://")?link(f.pdf.source,t("打开原件 ↗","Source ↗")):node("p",f.pdf.source));
  if(f.tex)more.append(node("p","TeX SHA-256　"+f.tex.sha256),node("p","TeX　"+f.tex.names.join(" · ")));
  if(f.registry.length)more.append(node("p","DBLP　"+f.registry.join(" · ")));
  if(f.notes.length)more.open=true;
  for(const n of f.notes)more.append(node("p",n,"caption"));
  more.append(bar(guide("PDF-ROLES","PDF"),guide("ROLE-CLIPS",t("截图说明","Clips"))));
  summary.append(more);
  if(page?.image){
   const full=node("details"),img=new Image();img.alt=t("PDF 首页","First page");img.src="data:image/png;base64,"+page.image;
   full.append(node("summary",t("查看完整首页","Full first page")),img);summary.append(full)
  }
  const list=node("div","","proofRoster");
  for(const r of f.authors){
   const row=node("div"),name=node("b","#"+r.position+"　"+r.name);
   row.append(name);
   if(!r.entries.length)row.append(node("span",t("未查到标记","No label found"),"caption"));
   for(const index of r.entries){
    const x=f.items[index-1],chip=do46(x.origin+"　"+roles(x.kind),()=>select(x.id));
    chip.dataset.entry=String(x.id);if(r.disputed.includes(x.kind))chip.classList.add("disputed");
    row.append(chip)
   }
   list.append(row)
  }
  summary.append(node("p",t("序号仅代表排列位置，未标明的角色保持未知。点标签查看原文依据。","Order alone establishes no role. Select a label to inspect its source."),"caption"),list);
  if(f.unbound.length){
   const d=node("details");
   d.append(node("summary",t("未关联的 PDF 线索 ","Unbound PDF lines ")+f.unbound.length));
   for(const x of f.unbound)d.append(node("p","L"+x.line+"　"+x.basis),node("p",x.reason,"caption"));
   summary.append(d)
  }
  const menu=id(node("select"),"Entry");menu.setAttribute("aria-label",t("署名线索","Evidence"));
  for(const x of f.items)menu.add(new Option("#"+x.id+" · "+x.origin+" · "+(x.name||"—")+" · "+roles(x.kind)+(x.reason?"　?":""),x.id));
  menu.hidden=!f.items.length;
  const evidence=id(node("div"),"Evidence");
  menu.onchange=()=>select(+menu.value,false);
  const download=button("JSON",t("导出 JSON","Export JSON"),()=>save(example?"example-authorship":"authorship",report()));
  out.append(bar(menu,download,bundleButton("署名证据",report,example)),node("p",t("JSON 含署名、原文片段、摘要和笔记，截图需单独保存。","JSON includes names, excerpts, digests and notes. Save screenshots separately."),"caption"),evidence);
  let revision=0;
  if(f.items.length)select(1,false);
  else evidence.append(node("p",t("尚未定位到明确角色声明，请查看原件。","No explicit role statement located. Check the original.")));
  async function select(index,scroll=true){
   if(state!==active)return;
   const ticket=++revision;
   menu.value=String(index);
   for(const chip of list.querySelectorAll("button"))chip.classList.toggle("picked",chip.dataset.entry===String(index));
   const x=f.items[index-1],r=state.reviews[index-1];
   const title=node("h2",(x.name||"—")+"　"+roles(x.kind));
   evidence.replaceChildren(title,node("small",x.origin+" · "+tiers(x.level)));
   if(x.reason)evidence.append(node("p",t("待核对姓名、次序或覆盖，未归入名单：","Unmatched or incomplete source: ")+x.reason,"proofWarn"));
   if(x.marker)evidence.append(node("p",t("标记 ","Marker ")+x.marker));
   evidence.append(node("p",x.basis,"proofExcerpt"));
   if(x.source)evidence.append(link(x.source,t("查看来源 ↗","Read source ↗")));
   const preview=node("div","","proofClip");
   const choice=id(node("select"),"Decision"),comment=field("Note",t("记录原文依据、版本差异或待确认问题","Record source basis, version differences or open questions"),2);comment.maxLength=700;
   choice.setAttribute("aria-label",t("人工复核","Review"));
   for(const k of P.decisions)choice.add(new Option(decisions(k),k));
   choice.value=r.state;choice.onchange=()=>r.state=choice.value;
   comment.value=r.note;comment.oninput=()=>r.note=comment.value;
   evidence.append(preview,bar(choice,comment));
   if(scroll)evidence.scrollIntoView({block:"start"});
   if(!x.line)return;
   const via=x.markerLine&&x.markerLine!==x.line?" → "+t("标记 L","Marker L")+x.markerLine:"";
   preview.append(node("p",t("署名 L","Name L")+x.authorLine+via+" → "+t("声明 L","Statement L")+x.line+(x.end!==x.line?"–"+x.end:""),"caption"));
   if(x.origin==="LaTeX"){
    const lines=tex.value.split(/\r\n?|\n/);
    const indices=new Set([x.authorLine,x.markerLine,x.line,x.end]);
    if(x.end-x.line<=10)for(let n=x.line;n<=x.end;n++)indices.add(n);
    else preview.append(node("p","长声明只显示首尾。 Full declaration in source.","caption"));
    for(const n of [...indices].sort((a,b)=>a-b)){
     const line=lines[n-1]||"";
     preview.append(node("pre","L"+n+"　"+line.slice(0,2400)+(line.length>2400?" …":"")))
    }
    return
   }
   if(x.origin!=="PDF"||!page)return;
   if(x.authorLine===x.line)preview.append(node("p","只在声明中定位到姓名。两块截图来自同一行。 Name found in the note only. Both crops show one line.","proofWarn"));
   const original=page,img=new Image();
   try{
    img.src="data:image/png;base64,"+original.image;await img.decode();
    const canvas=await RoleClips.render(img,original.lines,x);
    if(ticket!==revision||active!==state)return;
    preview.append(canvas,node("p","截图可能含同一行的其他姓名和邮箱，分享前请核对。 May include other names and email addresses.","caption"),
     button("PNG","保存选区 PNG / Save clip",()=>canvas.toBlob(b=>{if(b)save46("byline-p1-"+original.sha256.slice(0,12)+"-"+x.id+".png",b)})))
   }catch{preview.append(node("p","选区无法定位，请直接看完整首页。 Check the full first page.","proofWarn"))}
  }
 }
 return data=>{
  if(busy||!canReplace())return;
  clear();
  if(data.page){
   page=data.page;source="local";example=!!data.demo;
   loc.value=data.title;names.value=data.names;refresh();location.hash="proof";fromLink();
   panel.scrollIntoView();task(calculate);return
  }
  catalog=data;example=data.demo;loc.value=(data.title||"").slice(0,400);
  names.value=data.names.join("\n");refresh();location.hash="proof";fromLink();
  panel.scrollIntoView();task(calculate)
 }
})();
