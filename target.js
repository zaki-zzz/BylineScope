"use strict";
async function request47(path,payload){
 const r=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-Study":"1"},body:JSON.stringify(payload)});
 const data=await r.json();if(!r.ok)throw Error(r.status===429?"busy":data.error);return data
}
async function references47(rows,file,format){
 const out=$("refMsg47"),button=$("export46");
 if(rows.length>8){out.textContent="完整署名逐项核对，每批最多 8 篇。请缩小筛选范围或勾选论文。";return}
 const items=rows.map(w=>({key:w.key,title:w.title,doi:w.doi||""}));
 button.disabled=true;out.textContent="正在向 DBLP 或 Crossref 核对题名和署名顺序…";
 try{
  const r=await request47("citations",{items,format});
  if(!out.isConnected)return;
  out.textContent="可导出 "+r.matched+" / "+r.total+" 条。";
  for(const row of r.items)if(row.state!=="ok")out.append(node("div",row.title+"　·　"+row.reason));
  if(r.matched)save46(file+"-"+r.matched+"."+format,r.text,format==="bib"?"application/x-bibtex":"application/x-research-info-systems")
 }catch{out.textContent="引用查询未完成。可先导出 CSV 或 JSON。"}
 finally{if(button.isConnected)refreshDesk()}
}
function targetBox47({id,key,remote,initial,readMark,showResult,attach,demo=false}){
 const box=node("details","","check47"),body=node("div","","fields47"),display=node("div","","output47");
 const page=node("input"),value=node("input"),anchor=node("input"),op=node("select");
 const ops={mean:"等权均值",sum:"总和",auto:"让 Codex 选算式",difference:"差值 B − A",percent_change:"增幅 100 × (B − A) / A",percent_of:"占比 100 × B / A"};
 const states={exact:"展示值一致",rounded:"舍入后一致",tie:"恰在舍入边界",possible:"输入舍入可能解释差异",outside:"所选假设下范围不相交"};
 const errors={busy:"有任务正在运行，请稍后重试。",local_only:"本机文件只支持本机复算。",need_codex:"本机未找到 Codex CLI。",invalid:"请输入 PDF 页码和原文数字，保留正负号、小数位与 %。",bad_page:"请检查 PDF 页号。",expired:"原文会话已释放，请重新读取。",need_poppler:"请先安装 pdftotext。",no_pdf:"没有找到可直接读取的公开版本。可转到「论文复算」打开本机副本。",no_text:"无法提取文字，请选有文字层的版本。"};
 for(const [k,v] of Object.entries(ops))if(remote||k==="mean"||k==="sum")op.add(new Option(v,k));
 page.type="number";page.min=1;page.max=160;page.placeholder="6";page.value=initial?.page||"";
 value.placeholder="89.0";value.maxLength=26;value.value=initial?.value||"";
 anchor.placeholder="可不填，如 LoRA";anchor.maxLength=96;
 body.append(label46("PDF 页码",page),label46("原文报告值",value),label46("同行关键词",anchor),label46("要核算的公式",op));
 display.setAttribute("role","status");
 const actions=node("div","","actions47");
 const local=do46("本机复算",()=>run("local"),"go"),agent=do46("用 Codex 选取输入并复算",()=>run("codex"));
 actions.append(local);if(remote)actions.append(agent);
 const summary=node("summary","核对一个报告值 · 定位原文并下载复核包");
 box.append(summary,node("p","按 PDF 页序从 1 开始。输入原文数字，保留小数位、符号与 %。本机模式把同一行最后一个数字作为报告值，其余数字全部作为输入。","caption"),body,actions);
 if(remote)box.append(node("p","仅点 Codex 按钮才会向模型发送公开原文中最多 20 行的数字、行号、预设表头词、目标坐标和公式。不会发送笔记。模型选坐标，本机取数。","caption"));
 box.append(display);
 let stamp=0;
 function invalidate(){
  stamp++;display.replaceChildren();body.inert=false;agent.disabled=false;
  local.disabled=!(op.value==="mean"||op.value==="sum")
 }
 body.oninput=invalidate;
 op.onchange=invalidate;
 box.resetCheck=invalidate;
 if(readMark)box.addEventListener("toggle",()=>{
  if(!box.open)return;
  const m=readMark();
  if(!page.value)page.value=m.where.match(/(?:第\s*|p\.?\s*)(\d{1,3})(?:\s*页)?/i)?.[1]||"";
  const nums=m.claim.match(/[+−-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)%?/g);
  if(!value.value&&nums?.length===1)value.value=nums[0]
 });
 async function run(engine,point=null,session=null){
  const entry=readMark?.();
  if(entry&&!entry.save()){display.textContent="先保存上方完整标注。";return}
  const v=++stamp;
  const req={page:Number(page.value),value:value.value.trim(),anchor:anchor.value.trim(),engine,op:op.value,point};
  if(!Number.isInteger(req.page)||req.page<1||req.page>160||!req.value){display.textContent=errors.invalid;return}
  body.inert=true;agent.disabled=local.disabled=true;
  display.textContent=engine==="codex"?"定位公开原文，再请求 Codex。最长约 3 分钟…":"正在核对原文数字…";
  try{
   const r=await request47("target",{...req,...(session||key?{key:session||key}:{id})});
   if(v!==stamp||!box.isConnected)return;
   display.replaceChildren();
   if(r.state==="absent"){display.textContent="该页没有精确匹配。请核对版本、页码、关键词、小数位和百分号。";return}
   if(r.state==="ambiguous"){
    display.append(node("p","找到 "+r.total+" 处，显示前 "+r.hits.length+" 处。点选一处继续。未调用模型。"));
    for(const hit of r.hits)display.append(do46("第 "+hit.line+" 行 / 数字 "+hit.cell+"　"+hit.text,()=>run(engine,[hit.line,hit.cell],r.key),"hit47"));
    return
   }
   const h=r.hits[0],pos="第 "+r.page+" 页 · 第 "+h.line+" 行 · 数字 "+h.cell;
   display.append(r.url?link(r.url+"#page="+r.page,pos+" ↗"):node("b",pos),node("p",h.text,"line47"));
   if(r.state!=="computed"){
    display.append(node("p",r.model_called?"Codex 没有给出唯一且符合目标的算式。请在原表中手选输入。":"不满足所选模式的取数条件。请在「论文复算」页手选输入。"));return
   }
   const x=r.result,tag=r.model_called?"Codex 选点 · 本机复算":"同行取数 · 本机复算";
   const fact={source:r.url,sha256:r.sha,page:r.page,selection:r.engine,checksum:r.checksum,result:x};
   attach?.(fact);
   display.append(node("small",tag+" / "+ops[x.op]),node("h3",x.value+"　对照　"+x.expected+x.units.at(-1)+" · "+states[x.status]));
   for(const t of r.excerpts)if(t.line!==h.line)display.append(node("p","第 "+t.line+" 行　"+t.text,"line47"));
   display.append(node("p","输入　"+x.inputs.map((s,k)=>s+x.units[k]).join(" · ")),
    node("p","输入和报告值均按末位半个单位放宽。计算范围 ["+x.range.join(", ")+"]，报告范围 ["+x.reported_range.join(", ")+"]。此处仅核对表内算术。请核准表头、权重、单位和实验条件。","caption"));
   if(x.witness)display.append(node("p","一种可能的未舍入均值或总和为 "+x.witness.value+"。这是构造的舍入示例，实际原始数值未知。"));
   const row=node("div","","actions47");
   row.append(do46("下载离线复核包",()=>{
    const bytes=Uint8Array.from(atob(r.archive),c=>c.charCodeAt(0));
    save46("table-"+r.sha.slice(0,10)+"-p"+r.page+"-L"+h.line+"-n"+h.cell+".zip",new Blob([bytes],{type:"application/zip"}))
   }));
   row.append(bundleButton("表格复算",()=>({...fact,position:h}),demo));
   if(showResult)row.append(do46("在原文中看输入",()=>showResult(x,tag)));
   display.append(row,node("p","复核包含坐标、记录与 Python 脚本，需自备同一 PDF 和 pdftotext。SHA-256　"+r.sha,"caption"))
  }catch(e){if(v===stamp)display.textContent=errors[e.message]||"未能完成核查，请检查论文访问权限、网络或模型状态。"}
  finally{if(v===stamp){body.inert=false;agent.disabled=false;local.disabled=!["mean","sum"].includes(op.value)}}
 }
 return box
}
