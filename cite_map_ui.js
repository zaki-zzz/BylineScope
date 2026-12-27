"use strict";
(()=>{
 const M=CiteMap,panel=$("citeMapPanel");
 if(!panel)return;
 const tag=(id,el)=>{el.id="citeMap"+id;return el};
 const bar=(...els)=>{const line=node("div","","cmBar");line.append(...els);return line};
 const fileInput=(id,formats)=>{const f=tag(id,node("input"));f.type="file";f.accept=formats;f.hidden=true;return f};
 const body=tag("Text",node("textarea")),source=fileInput("File",".pdf,.txt,application/pdf,text/plain");
 const refs=fileInput("Refs",".json,application/json"),loc=tag("Locator",node("input"));
 const info=tag("Info",node("p","","caption")),message=tag("Status",node("p","","caption"));
 const en=()=>document.documentElement.dataset.guide==="en";
 const t=(zh,eng)=>en()?eng:zh;
 const out=tag("Result",node("div")),edit=node("div"),clear=tag("Clear",do46("清空",reset));
 const run=tag("Run",do46("定位引文",calculate,"go"));
 const demo=tag("Demo",do46("试用虚构示例",()=>{
  reset();sample=true;kind="example";body.value=M.sample.join("\f");calculate()
 }));
 const remove=tag("Drop",do46("移除 JSON",()=>{snapshot=null;refHash="";if(report)calculate();else hint()}));
 const reader=tag("Context",node("dialog")),guide=node("a","使用说明 ↗");
 const captions={attached:"按唯一 DOI 对应导入的字段",no_doi:"未提取到 DOI",multiple_dois:"条目含多个 DOI",
  repeated_doi:"文末多个条目共用该 DOI",no_row:"快照未含该 DOI 查询",repeated_row:"快照重复查询该 DOI",
  not_indexed:"原快照未收录",unavailable:"原快照查询不可用",skipped:"原快照未查询",invalid:"原查询格式待核",unverified:"未确认唯一同一 DOI"};
 const known={match:"相符",different:"不同",unknown:"未查到",omitted:"未填写"};
 const decisions={pending:"待核对",read:"已回看原文",followup:"需补材料",other:"非引文或提取有误"};
 const labels={linked:"按编号对应。请看被引原文及适用条件。",missing:"在已识别的文末列表中没有对应编号。请核对分栏、断行和版本。",
  duplicate:"文末同号多条，未自动选择。",uncertain:"可能是数值、图号、公式或不支持的范围，未自动绑定。",
  unknown:"现有编号、文档范围或格式不足以确认对应关系。",unseen:"当前正文中未定位到清晰的同号标记。请核对其他引用格式。"};
 let layoutPartial=false,engine="";
 let version=0,kind="paste",sample=false,truncated=false,fileHash="",refHash="",snapshot=null,report=null,lines=[];
 body.rows=6;body.spellcheck=false;body.placeholder="A clock follows the earlier design [1].\nReferences\n[1] Example. Folding a clock. 2020.";
 loc.maxLength=400;loc.placeholder="论文题名、版本或页码";
 guide.href="CITE-MAP.md";guide.target="_blank";guide.rel="noreferrer";
 message.setAttribute("role","status");reader.setAttribute("aria-label","原文上下文");
 const kindNames={paste:"粘贴文字",pdf:"PDF 文字层",text:"TXT",edited:"已编辑文字",example:"虚构示例"};
 function busy(on){edit.inert=out.inert=on;panel.setAttribute("aria-busy",String(on))}
 function hint(){
  remove.hidden=!snapshot;
  const kindEn={paste:"Pasted text",pdf:"PDF text layer",text:"TXT",edited:"Edited text",example:"Sample"};
  info.textContent=[t(kindNames[kind],kindEn[kind]),engine,layoutPartial?"请核对文字框":"",sample&&kind!=="example"?"含示例":"",truncated?"仅前 160 页":"",fileHash?"源文件 SHA-256 "+fileHash:"",
   snapshot?(snapshot.demo?"虚构快照":"已加载参考文献快照")+" · "+snapshot.rows.length+" 条":t("未加载参考文献 JSON","No references JSON attached")].filter(Boolean).join(" · ")
 }
 function forget(){
  report=null;lines=[];out.replaceChildren();message.textContent="";if(reader.open)reader.close();reader.replaceChildren()
 }
 function reset(){
  version++;kind="paste";layoutPartial=false;engine="";truncated=sample=false;snapshot=null;
  body.value=loc.value=source.value=refs.value=fileHash=refHash="";
  busy(false);forget();hint()
 }
 function invalidate(){
  const reviewed=report?.rows.some(r=>r.review.note||r.review.state!=="pending");
  if(kind!=="paste")kind="edited";
  fileHash="";forget();hint();
  if(reviewed)message.textContent="原文已变，旧定位和笔记已清除。请重新定位。"
 }
 body.oninput=invalidate;
 loc.oninput=()=>{if(report)report.source.locator=loc.value};
 const hash=data=>BylineBag.hash(data);
 async function calculate(){
  const token=++version,prior=report;
  busy(true);forget();hint();message.textContent="正在定位…";
  try{
   const text=body.value;
   if(text.length>M.maxText)throw Error("请缩小输入范围，每次最多 150 万字符。");
   const textHash=await hash(BylineBag.bytes(text));if(token!==version)return;
   const pages=text.split("\f");
   const mapped=M.analyze(pages,{kind,demo:sample,truncated,layoutPartial,sha256:fileHash,locator:loc.value,snapshot,snapshotSha256:refHash});
   mapped.source.textSha256=textHash;if(engine)mapped.source.engine=engine;
   if(prior?.source.textSha256===textHash)for(const r of mapped.rows)r.review=prior.rows[r.id].review;
   lines=pages.map(s=>s.split(/\r\n?|\n/));report=mapped;draw()
  }catch(e){if(token===version)message.textContent=e.message}
  finally{if(token===version)busy(false)}
 }
 async function load(file,asRef){
  const token=++version;busy(true);
  const pdf=!asRef&&(/\.pdf$/i.test(file.name)||file.type==="application/pdf");
  message.textContent="正在本机读取… / Reading locally…";
  try{
   if(!file.size||file.size>(pdf?24:4)*1024*1024)throw Error("请选择不超过 24 MiB 的 PDF 或 4 MiB 的 UTF-8 TXT / JSON。");
   if(asRef){
    const raw=await file.arrayBuffer(),digest=await hash(raw);
    const parsed=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
    M.crossref(parsed);
    if(token!==version)return;
    if(body.value.trim()&&parsed.demo!==(sample||body.value===M.sample.join("\f")))throw Error("示例和自选材料不可混用。");
    snapshot=parsed;refHash=digest;hint();
    if(body.value.trim())return calculate();
    message.textContent="先载入论文或粘贴原文。"
   }else{
    let text,digest,cut=false,partial=false,readerEngine="";
    if(pdf){
     const d=await window.extractText50(file);
     text=d.pages.join("\f");digest=d.sha256;cut=d.truncated;partial=!!d.layoutPartial;readerEngine=d.engine||""
    }else{
     const raw=await file.arrayBuffer();digest=await hash(raw);
     text=new TextDecoder("utf-8",{fatal:true}).decode(raw)
    }
    if(token!==version)return;
    if(text.length>M.maxText||!text.trim()||text.includes("\0"))throw Error("请检查文字层和编码，每次最多 150 万字符。");
    if(body.value.trim()||snapshot?.demo){snapshot=null;refHash="";loc.value=""}
    forget();body.value=text;kind=pdf?"pdf":"text";sample=false;truncated=cut;fileHash=digest;engine=readerEngine;layoutPartial=partial;
    return calculate()
   }
  }catch(e){if(token===version)message.textContent=(e instanceof SyntaxError?"请选择参考文献报告 JSON。":
    e instanceof TypeError?"请检查文件编码和文字层。 Check encoding and text layer.":e.message)+" 本次未替换材料。 Previous inputs retained."}
  finally{if(token===version)busy(false)}
 }
 for(const el of [source,refs])el.onchange=()=>{const file=el.files[0];el.value="";if(file)load(file,el===refs)};
 const openBtn=do46("打开 PDF / TXT",()=>source.click()),attachBtn=do46("附加参考文献 JSON",()=>refs.click());
 const bodyLabel=label46("正文与参考文献",body),locLabel=label46("来源或版本（可选）",loc);
 const pageTitle=node("h1","正文引文定位"),pageLead=node("p","识别 [1, 3–5] 等数字引文并匹配文末条目，可离线读取带文字层的 PDF 或附加参考文献核对快照。");
 const alt=bar(openBtn,attachBtn,remove,source,refs);
 edit.append(bodyLabel,locLabel,alt,info,bar(run,demo,clear,guide));
 panel.append(pageTitle,pageLead,edit,message,out,reader);
 document.addEventListener("guidechange",()=>{
  hint();
  pageTitle.textContent=t("正文引文定位","Citation map");
  pageLead.textContent=t("识别 [1, 3–5] 等数字引文并匹配文末条目，可离线读取带文字层的 PDF 或附加参考文献核对快照。","Match numbered in-text citations to bibliography entries offline, with optional reference check JSON.");
  openBtn.textContent=t("打开 PDF / TXT","Open PDF / TXT");
  attachBtn.textContent=t("附加参考文献 JSON","Attach references JSON");
  remove.textContent=t("移除 JSON","Remove JSON");
  run.textContent=t("定位引文","Map citations");
  demo.textContent=t("试用虚构示例","Try sample");
  clear.textContent=t("清空","Clear");
  guide.textContent=t("使用说明 ↗","Guide ↗");
  bodyLabel.firstChild.nodeValue=t("正文与参考文献","Body and references");
  locLabel.firstChild.nodeValue=t("来源或版本（可选）","Source or version (optional)");
  loc.placeholder=t("论文题名、版本或页码","Title, version or page");
 });
 reset();
 function locationLabel(obj){return "第 "+obj.page+" 页 · 第 "+obj.line+" 行 · 第 "+obj.column+" 列"}
 function locate(obj){
  const heading=locationLabel(obj),mark=obj.context?.marker||obj.marker;
  const list=lines[obj.page-1],i=obj.line-1;
  const wrap=node("div","","cmReader");
  reader.replaceChildren(bar(node("b",heading),do46(t("关闭","Close"),()=>reader.close())),wrap);
  const start=Math.max(0,i-2),last=Math.min(i+3,list.length);
  for(let j=start;j<last;j++){
   const line=node("div"),full=list[j];line.append(node("small",String(j+1)));
   const span=node("span");
   if(j===i){
    const x=obj.column-1,y=x+mark.length;
    span.append(full.slice(Math.max(0,x-800),x),node("mark",mark),full.slice(y,y+800))
   }else span.textContent=full.length>1600?full.slice(0,1600)+"…":full;
   line.append(span);wrap.append(line)
  }
  reader.append(node("p","当前页文字层节选。PDF 页码按文件顺序计数。请对照排版、图表和脚注。","caption"));
  reader.showModal();reader.scrollTop=0
 }
 function imported(box,r){
  box.append(node("p","参考文献 JSON · "+captions[r.state],"caption"));
  if(r.state!=="attached")return;
  const d=node("details");
  d.append(node("summary","查看导入快照核对的字段 · Imported fields"),
   node("p","这些字段来自之前导入的查询。快照中的输入可能与此处的原始条目不同。","caption"));
  const values={title:r.indexed.title,author:r.indexed.authors.join(" / ")+(r.indexed.namesLimited?" …":""),year:r.indexed.years.join(" / ")};
  for(const [key,name] of [["title","题名"],["author","作者"],["year","年份"]]){
   d.append(node("p",name+" · "+known[r.checks[key]]+"　"+(r.input[key]||"—")+" → "+(values[key]||"—")))
  }
  box.append(d)
 }
 function card(row){
  const box=node("article","","cmRecord"),ctx=row.context,excerpt=node("p","","cmExcerpt");
  box.dataset.state=row.state;
  const name=row.number?"["+row.number+"]":"待辨认";
  box.append(bar(node("strong",name+"　"+M.states[row.state]),do46((row.type==="mention"?"正文":"文末")+" · "+locationLabel(row),()=>locate(row))));
  excerpt.append(ctx.before,node("mark",ctx.marker),ctx.after);
  if(row.type==="mention")box.append(excerpt);
  box.append(node("p",labels[row.state],"caption"));
  for(const id of row.entryIds){
   const e=report.entries[id],entry=node("div","","cmEntry");
   entry.append(node("p",e.text),do46("文末 · "+locationLabel(e),()=>locate(e)));
   if(e.reference)imported(entry,e.reference);
   box.append(entry)
  }
  const pick=node("select"),note=node("input");
  for(const [v,t] of Object.entries(decisions))pick.add(new Option(t,v));
  pick.value=row.review.state;pick.onchange=()=>{row.review.state=pick.value};
  pick.setAttribute("aria-label","第 "+(row.id+1)+" 条复核状态");
  note.maxLength=700;note.placeholder="复核笔记 · Review note";note.value=row.review.note;
  note.setAttribute("aria-label","第 "+(row.id+1)+" 条复核笔记");
  note.oninput=()=>{row.review.note=note.value};
  box.append(bar(pick,note));return box
 }
 function draw(){
  const d=report,s=d.summary,pageSize=8;
  const coverage={no_heading:"未找到独立成行的文末标题，请在列表前加上 References。",
   no_keys:"文末未找到支持的编号。作者年份制、上标和脚注需对照原文。",
   partial:"文末有未解析的文字，或 PDF 提取达到页数上限。",numbered:"只按可读的数字编号建立对应。"};
  message.textContent=(d.demo?"虚构示例 · ":"")+coverage[d.source.coverage]+(!s.mentions?" 未识别到明确的数字引文。":"");
  const stats=node("div","","cmStats");
  for(const [t,value] of [["正文编号记录",s.mentions],["唯一对应",s.linked],["文末条目",s.entries],["重复键",s.duplicateKeys]]){
   const v=node("div");v.append(node("b",String(value)),node("span",t));stats.append(v)
  }
  out.append(stats,node("p","合并标记按编号展开。待辨认的数值单列。双栏、换行、年份与公式都可能影响定位。字段相符不能证明被引文献支持正文观点。","caption"));
  if(d.source.references)out.append(node("p","导入字段已对应 "+s.attached+" 条。原查询时间 "+(d.source.references.checked_at||"未记录")+"。","caption"));
  const filter=tag("Filter",node("select"));
  filter.setAttribute("aria-label","定位状态 · Filter");
  filter.add(new Option("全部 "+s.total,""));
  for(const [k,name] of Object.entries(M.states))if(s[k])filter.add(new Option(name+" · "+s[k],k));
  const button=tag("JSON",do46("导出 · Export JSON",()=>save46((d.demo?"example-":"")+"cite-map.json",JSON.stringify(d,null,2),"application/json")));
  out.append(bar(filter,button,bundleButton("引文定位",()=>d,d.demo)),
   node("p","导出包含各页命中节选、完整解析条目、快照字段与复核笔记。编辑正文、换文或清空前请先保存。","caption"));
  const list=node("div"),count=node("span","","caption");
  let idx=0;
  const prev=do46("上一页",()=>{idx--;drawList()}),next=do46("下一页",()=>{idx++;drawList()}),nav=bar(prev,count,next);
  function drawList(){
   const records=d.rows.filter(r=>!filter.value||r.state===filter.value);
   list.replaceChildren(...records.slice(idx*pageSize,(idx+1)*pageSize).map(card));
   count.textContent=(idx+1)+" / "+Math.ceil(records.length/pageSize);nav.hidden=records.length<=pageSize;
   prev.disabled=idx===0;next.disabled=(idx+1)*pageSize>=records.length
  }
  filter.onchange=()=>{idx=0;drawList()};out.append(nav,list);drawList()
 }
})();
