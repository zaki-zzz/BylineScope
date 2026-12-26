"use strict";
(()=>{
const ops={mean:"等权平均",sum:"求和",difference:"差值 B − A",percent_change:"增幅 100 × (B − A) / A",percent_of:"占比 100 × B / A"};
const verdict={exact:"展示值一致",rounded:"按所示精度一致",tie:"恰在舍入边界",possible:"输入舍入可以解释",outside:"按所选公式和精度超出范围"};
const explains={
 exact:"可见数字的算术结果等于报告值。",
 rounded:"将复算值舍入到论文展示的位数就能得到报告值。",
 tie:"刚好在两个表示值中间。舍入规则与未公开的原始小数都会影响末位。",
 possible:"单按可见输入算出的结果有差别。考虑输入也可能经过舍入，两段范围存在交集。",
 outside:"两个范围不相交。先核对取数、单位、权重、样本和版本，再查原始记录。"
};
const reasons={
 no_pdf:"无法取得这个版本的公开 PDF。可从出版页获取后，选择本机 PDF。",
 size:"请选择 24 MiB 以内的 PDF。",not_pdf:"所选内容没有 PDF 文件头。",unreadable:"无法解析 PDF，可能受密码保护、损坏或文字过长。",
 no_text:"未提取到文字，请使用带文字层的版本。",need_poppler:"本机找不到 pdftotext。请安装 Poppler 并加入 PATH 后重启。",
 expired:"原文已从本机服务释放，请重新打开。",timeout:"解析超时，请试用较小的 PDF。",
 bad_math:"检查输入数量、符号和单位。比值与增幅需要两个输入，分母范围不能包含零。",
 need_codex:"没有找到本机 Codex CLI。可直接点选数字。",local_only:"本机 PDF 只支持手动复算。",
 busy:"上一项读取还在进行，请稍后重试。",no_suggestions:"没有返回可验证的坐标。",lookup:"请检查 DOI 或 arXiv 编号以及网络连接。"
};
let doc=null, page=0, blob="", selected=[], anchors=[], loading=false;
const msg=t=>$("paperMsg").textContent=t;
function btn(label,fn,cls=""){
 const b=node("button",label,cls);b.type="button";b.onclick=fn;return b
}
async function task(status,fn){
 if(loading)return;
 loading=true;msg(status);
 const lock=on=>{
  for(const id of ["findPaper","loaders","reader","interactive","edition","chosenCases"])$(id).inert=on;
  $("paper").setAttribute("aria-busy",String(on))
 };
 lock(true);
 try{await fn()}catch(err){
  msg(reasons[err.message]||"未取得结果。请核对网络、论文访问权限或本机工具。");
  $("paperMsg").scrollIntoView({block:"nearest"})
 }finally{lock(false);loading=false}
}
async function api(action,extra={},file=null){
 const r=await fetch(file?"/api/pdf":"/api/audit",{method:"POST",headers:{"X-Study":"1","Content-Type":file?"application/pdf":"application/json"},
  body:file||JSON.stringify({action,key:doc?.key,...extra})});
 const data=await r.json();
 if(!r.ok)throw Error(r.status===429?"busy":data.error);
 return data
}
function atPage(url,n){
 const a=link(url+"#page="+n,"原文第 "+n+" 页 ↗");
 if(url.startsWith("blob:")){a.href=url+"#page="+n;a.target="_blank";a.rel="noreferrer"}
 return a
}
function numbers(x){return x.inputs.map((v,k)=>v+x.units[k]).join("  ·  ")}
function focusLine(line){
 const item=$("row44-"+line);
 if(!item)return;
 for(const active of $("lines44").querySelectorAll(".target"))active.classList.remove("target");
 item.classList.add("target");
 $("lines44").scrollTop=Math.max(0,item.offsetTop-56);
}
function report(x,source,label,kind){
 const box=node("article","","math44");
 const n=x.positions[0][0],line=x.positions.at(-1)[1];
 const head=node("div","","row");
 head.append(node("small",label+"　／　"+ops[x.op]),atPage(source.url||blob,n));
 const value=node("div","","fig44");
 const unit=x.units.at(-1)||(["percent_change","percent_of"].includes(x.op)?"%":"");
 const v=x.value+unit, target=x.expected+unit;
 for(const [caption,result] of [["独立复算",v],["原文报告",target],["算术核对",verdict[x.status]]]){
  const item=node("div");item.append(node("span",caption),node("b",result));value.append(item)
 }
 const precision="输入按末位半个单位放宽，计算范围 ["+x.range.join(", ")+"]。报告值范围 ["+x.reported_range.join(", ")+"]。";
 const details=node("details");details.append(node("summary","输入、坐标与精度假设"),node("p",numbers(x)),node("p",precision));
 const pos=x.positions.map(p=>"p"+p[0]+" / L"+p[1]+" / #"+p[2]).join("  →  ");
 details.append(node("p",pos,"caption"),node("p","原文 SHA-256　"+source.sha,"caption"));
 const evidence=source.url||"Local PDF";
 const scope=x.scope||"公式与单位需对照原表确认。";
 const labels="";
 const expression=x.op==="mean"||x.op==="sum"?"("+x.inputs.join(" + ")+")"+(x.op==="mean"?" ÷ "+x.inputs.length:""):
  x.op==="difference"?x.inputs[1]+" − ("+x.inputs[0]+")":
  x.op==="percent_of"?"100 × "+x.inputs[1]+" / ("+x.inputs[0]+")":"100 × ("+x.inputs[1]+" − ("+x.inputs[0]+")) / ("+x.inputs[0]+")";
 const formula=node("p",expression+" ≈ "+x.value,"formula44");
 const demo=x.witness?"一组假设输入　"+x.witness.inputs.join(" · ")+"。这些数各自舍入后与原表相同，算出 "+x.witness.value+"，再舍入可得 "+x.expected+"。这组数是为验证舍入影响而构造的，原始数值未知。":"";
 const exportBtn=btn("导出中英记录",()=>saveNote("table-"+source.sha.slice(0,10)+"-p"+n+"-L"+line,[
  "表内复算 / Table arithmetic",label,"来源 / Source    "+evidence+(source.url?"#page="+n:""),"SHA-256    "+source.sha,
  "来源类型 / Selection    "+kind,"运算 / Operation    "+ops[x.op]+" / "+x.op,
  "输入 / Inputs    "+numbers(x),"报告值 / Reported    "+target,"计算值 / Computed    "+v,"精确值 / Exact fraction    "+x.fraction,
  "定位 / Page, extracted line, numeric token (1-based)    "+pos,"计算范围 / Computed interval    "+x.range.join(" ... "),
  "报告范围 / Reported interval    "+x.reported_range.join(" ... "),"状态 / Arithmetic    "+verdict[x.status]+" / "+x.status,
  expression+" ≈ "+x.value,labels,precision,x.assumption,scope,
  ...(demo?[demo,"Constructed example only. Not the original data. "+x.witness.inputs.join(" / ")+" -> "+x.witness.value+" -> "+x.expected]:[]),
  "Confirm the selected formula and units against the original table.",
  "只核对表内算术。 / Table arithmetic only. No rerun of training or evaluation."]));
 const actions=node("div","","row");actions.append(exportBtn);
 if(doc)actions.append(btn("在原文中看输入",()=>{focusLine(line);$("interactive").scrollIntoView({block:"start"})}));
 box.append(head,value);
 if(labels)box.append(node("p",labels,"caption"));
 box.append(formula,node("p",explains[x.status]));
 if(demo)box.append(node("p",demo,"witness44"));
 box.append(node("p",scope,"caption"),details,actions);
 $("report44").replaceChildren(box)
}
function mark(){
 for(const item of anchors){
  const n=selected.indexOf(item);
  item.b.setAttribute("aria-pressed",String(n>=0));
  item.b.classList.toggle("output44",n>=2&&n===selected.length-1)
 }
 const values=selected.map(x=>x.value);
 $("selections").textContent=values.length>=3?"输入　"+values.slice(0,-1).join(" · ")+"　→　报告值 "+values.at(-1):"已选 "+values.length+" 项　"+values.join(" · ");
 $("calculate").disabled=selected.length<3
}
function fill(x){
 selected=x.positions.map(p=>anchors.find(a=>String(a.pos)===String(p)));
 $("operation").value=x.op;mark();focusLine(x.positions.at(-1)[1])
}
function clearMath(){selected=[];mark();$("report44").replaceChildren()}
function renderRow(row){
 const item=node("div","","raw44");item.id="row44-"+row.number;
 const id=node("span",String(row.number).padStart(3,"0"),"num44");item.append(id);
 const chars=Array.from(row.text);
 let offset=0;
 for(const [i,c] of row.cells.entries()){
  const b=btn(chars.slice(c.start,c.end).join(""),()=>{
   const j=selected.indexOf(entry);
   if(j>=0)selected.splice(j,1);
   else if(selected.length<41)selected.push(entry);
   $("report44").replaceChildren();mark()
  },"cell44");
  const entry={b,pos:[page,row.number,i+1],value:c.text+c.unit};
  b.title="第 "+row.number+" 行，第 "+(i+1)+" 个数字";
  item.append(chars.slice(offset,c.start).join(""),b);offset=c.end;anchors.push(entry)
 }
 item.append(chars.slice(offset).join(""));return item
}
async function viewPage(n,line=0){
 const rows=await api("page",{page:n});page=n;
 $("jumpPage").replaceChildren(atPage(doc.url||blob,page));
 $("paperPage").value=String(page);
 $("pHeading").textContent="第 "+page+" 页　·　提取的文字";
 $("guesses").replaceChildren();anchors=[];
 $("lines44").replaceChildren(...rows.map(renderRow));
 if(!rows.length)$("lines44").append(node("p","此页未提取到文字。"));
 $("lines44").scrollTop=0;$("lines44").scrollLeft=0;clearMath();
 if(line)focusLine(line);
 $("blindMount").replaceChildren(blindReviewPanel(doc,page,rows,x=>{
  fill(x);report(x,doc,"盲选坐标 · 第 "+page+" 页","盲选 / Blind selection");
  $("lines44").scrollIntoView({block:"nearest"})
 }));
 show("interactive",true)
}
$("paperPage").onchange=()=>task("正在读取…",async()=>{const n=Number($("paperPage").value);$("paperPage").value=String(page);await viewPage(n);msg("")});
$("clearCells").onclick=clearMath;
$("operation").onchange=()=>$("report44").replaceChildren();
$("calculate").onclick=()=>task("正在复算…",async()=>{
 const x=await api("compute",{positions:selected.map(e=>e.pos),op:$("operation").value});
 report(x,doc,"手选第 "+page+" 页","手动 / Manual");msg("");
 $("report44").scrollIntoView({block:"nearest"})
});
$("suggest44").onclick=()=>task("正在用 Codex 检查本页坐标…",async()=>{
 const area=$("guesses");area.replaceChildren(node("p","正在寻找可复算项，最长约 3 分钟。"));
 try{
  const guesses=await api("suggest",{page});area.replaceChildren();
  if(!guesses.length)area.append(node("p","未取得可验证算式，可手选输入和报告值。"));
  for(const x of guesses){
   const label="第 "+x.positions.at(-1)[1]+" 行 · "+ops[x.op]+" → "+x.expected;
   area.append(btn(label,()=>{fill(x);report(x,doc,"Codex 提议 · 第 "+page+" 页","AI 选点 / AI proposal");$("report44").scrollIntoView({block:"nearest"})}))
  }
  msg("本页有 "+guesses.length+" 个候选。请对照表头确认公式。")
 }catch(err){area.replaceChildren();throw err}
});
$("inPDF").onsubmit=e=>{
 e.preventDefault();task("正在定位…",async()=>{
  const res=await api("search",{term:$("term").value});
  const area=$("pdfHits");
  area.replaceChildren(node("p",res.total+" 处匹配　·　显示 "+res.items.length+" 处","caption"));
  for(const hit of res.items)area.append(btn(hit.page+" 页 "+hit.line+" 行　"+hit.text,()=>task("正在定位…",async()=>{
   await viewPage(hit.page,hit.line);area.replaceChildren();msg("");$("interactive").scrollIntoView({block:"start"})
  })));
  msg("")
 })
};
async function resetPaper(){
 if(doc)await api("forget");
 if(blob)URL.revokeObjectURL(blob);
 doc=null;blob="";page=0;anchors=[];selected=[];
 $("blindMount").replaceChildren();
 for(const id of ["reader","interactive","clearPDF"])show(id,false);
 for(const id of ["edition","target47","report44","chosenCases","digest","guesses","selections","jumpPage","pdfHits","lines44","paperPage"])$(id).replaceChildren();
 $("term").value="";$("pdfFile").value=""
}
async function readPDF(id,file=null,demo=false){
 await resetPaper();
 if(file&&file.size>24*1024*1024)throw Error("size");
 doc=await api("public",{id},file);
 doc.example=demo;
 if(file)blob=URL.createObjectURL(file);
 const global=Boolean(doc.url);
 show("clearPDF",true);show("reader",true);show("suggest44",global);
 $("aiHint44").textContent=global?"「Codex 找可复算项」会发送本页至多 20 行候选数字、行号和少量表头词。如希望隐藏数值，请用上方盲选公式。":"本机可直接点选数字复算。上方盲选功能仅在点击发送后才会向助手提供表格结构。";
 $("digest").textContent=(global?"公开原文":"本机文件")+"　·　"+doc.pages.length+" 页"+(doc.truncated?"（已截取前 160 页）":"")+"　·　SHA-256 "+doc.sha.slice(0,14)+"…";
 $("digest").title=doc.sha;
 $("paperPage").replaceChildren(...doc.pages.map(p=>new Option(p.number+" 页"+(p.tables.length?" · 表题线索":"")+(p.rows?" · "+p.rows+" 数字行":""),String(p.number))));
 const snapshot=doc;
 const locate=(x,tag)=>task("正在定位原文…",async()=>{
  if(doc!==snapshot)return;
  const n=x.positions[0][0];
  if(page!==n)await viewPage(n);
  fill(x);report(x,doc,tag,"目标核查 / Target check");
  $("interactive").scrollIntoView({block:"start"});msg("")
 });
 const widget=targetBox47({remote:global,key:doc.key,demo,initial:demo?{page:1,value:"4.8"}:null,showResult:locate});
 $("target47").replaceChildren(widget);
 if(demo){
  widget.open=true;
  const help=node("p","虚构示例　·　点「本机复算」对照 Glider 行。两个输入是 2.0 和 6.0，表格报告 4.8。可下载同一份示例 PDF 和复核包，在另一台电脑重跑。");
  help.append(btn("保存示例 PDF",()=>save46("synthetic-flight.pdf",file,"application/pdf")));
  $("target47").prepend(help)
 }
 $("digest").append("　",btn("查看首页与脚注",()=>showPage49(id,[],file,doc.sha)));
 await viewPage(doc.pages.find(p=>p.tables.length&&p.rows)?.number||1);msg("")
}
function lookup(){
 task("正在核对标识与版本…",async()=>{
  await resetPaper();let paper;
  try{paper=await query("paper",$("paperId").value.trim())}catch{throw Error("lookup")}
  const e=node("article");
  e.append(node("small",[paper.source,paper.arxiv||paper.id,paper.year].filter(Boolean).join("　·　")),node("h2",paper.title||"已保留规范链接，未核实题名"));
  if(paper.authors.length)e.append(node("p",paper.authors.slice(0,8).join(" · ")+(paper.authors.length>8?" 等":"")));
  const actions=node("div","","row");actions.append(link(paper.paper_url,"论文落地页 ↗"));
  if(paper.pdf_url){
   actions.append(link(paper.pdf_url,"PDF ↗"));
   const status=node('span','','caption');
   if(paper.state==='ok')actions.append(btn('下载公开 PDF',()=>savePaperPDF(paper.pdf_url,status),'download46'),status);
   if(paper.state==="ok")actions.append(btn("读入公开 PDF",()=>task("正在读取公开 PDF…",()=>readPDF(paper.arxiv||paper.id)),"go"))
  }else e.append(node("p","书目未列出可直读的 PDF。可从出版页取得全文后选择本机文件。","caption"));
  e.append(actions);$("edition").replaceChildren(e);show("clearPDF",true);msg("")
 })
}
window.openPaper=doi=>{
 location.hash="paper";fromLink();window.scrollTo(0,0);
 if(loading)return;
 $("paperId").value=doi;lookup()
};
$("findPaper").onsubmit=e=>{e.preventDefault();lookup()};
$("pickPDF").onclick=()=>$("pdfFile").click();
$("walkthrough54").disabled=!live;
$("walkthrough54").onclick=async()=>{
 const status=$("walkStatus54"),button=$("walkthrough54");
 button.disabled=true;
 status.textContent="正在复算虚构 PDF 并测试换件… Testing the example and a changed copy…";
 try{
  const r=await fetch("/api/walkthrough",{method:"POST",headers:{"Content-Type":"application/json","X-Study":"1"},body:"{}"});
  if(!r.ok||r.headers.get("Content-Type")!=="application/zip")throw Error();
  save46("BylineScope-walkthrough.zip",await r.blob());
  status.textContent="自测通过。解压后打开 index.html 查看结果。 Passed. Extract the ZIP and open index.html."
 }catch{status.textContent="自测未完成，请检查 Poppler 或稍后重试。 Check Poppler or retry when the server is idle."}
 finally{button.disabled=false}
};
$("pdfFile").onchange=()=>{
 const file=$("pdfFile").files[0];if(!file)return;
 $("paperId").value="";task("正在本机提取文字…",()=>readPDF("",file))
};
$("clearPDF").onclick=()=>task("正在释放原文…",async()=>{
 await resetPaper();$("paperId").value="";msg("已清除。")
});
$("examplePDF").onclick=()=>task("正在准备虚构示例…",async()=>{
 const r=await fetch("example.pdf");
 if(!r.ok)throw Error();
 $("paperId").value="";
 await readPDF("",await r.blob(),true)
});
$("onlyPage").onclick=()=>$("pageFile").click();
$("pageFile").onchange=()=>{
 const f=$("pageFile").files[0];$("pageFile").value="";
 if(!f)return;
 if(f.size>24*1024*1024){msg(reasons.size);return}
 showPage49("",[],f)
};
for(const id of ["paperId","paperSearch","pickPDF","onlyPage","examplePDF"])$(id).disabled=!live;
$("sourceHint").textContent=live?"查询标识会访问 Crossref 或 arXiv。本机 PDF 仅发给本机服务，限 24 MiB，取前 160 页文字层。关闭即可清除。":"当前为离线预览。双击 start.cmd 启用论文检索和复算。读取 PDF 需要 pdftotext。";

})();
