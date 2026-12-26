"use strict";
// One instance per page. Disconnected views must not paint late responses.
function blindReviewPanel(doc,page,rows,locate){
 const demo=!!doc.example;
 const root=node("details","","blind54"),body=node("div"),message=node("p","","caption"),output=node("div");
 root.id="blindPanel";message.setAttribute("role","status");message.id="blindStatus";
 function tag(el,id){el.id="blind"+id;return el}
 function click(id,label,fn,cls=""){return tag(do46(label,fn,cls),id)}
 function bar(...items){const b=node("div","","blindBar");b.append(...items);return b}
 function guide(file,label){
  const a=node("a",label);a.href=file+".md";a.target="_blank";a.rel="noreferrer";return a
 }
 function download(name,obj){save46(name+".json",JSON.stringify(obj,null,2),"application/json")}
 const errors={
  invalid:"请重新选取含可读数字的行，或检查回复 JSON。 Check the selected row or reply JSON.",
  busy:"有复核正在运行。 Another review is running.",
  expired:"原文已释放，请重新打开。 Reopen the document.",
  stale_review:"原件或坐标已变，请重新预览。 The target changed. Preview again.",
  review_unavailable:"本机未找到命令行工具。可下载任务，手动导入回复。 CLI unavailable. Use a task file instead.",
  review_timeout:"本次等待超时，未重试。 The request timed out. No retry was made.",
  review_failed:"调用失败。请检查工具版本、登录和额度。 Check your CLI version, login and quota.",
  review_invalid_output:"未采用该回复。请检查任务编号、坐标、格式、单位或除数。 Check the ticket, coordinates, units, divisor and format."
 };
 let busy=false;
 async function run(status,work){
  if(busy)return;
  busy=true;body.inert=true;root.setAttribute("aria-busy","true");message.textContent=status;
  try{await work()}
  catch(e){message.textContent=(errors[e.message]||errors.invalid)+(output.childElementCount?" 下方仍是上次结果。 Previous result retained.":"")}
  finally{body.inert=false;busy=false;root.removeAttribute("aria-busy")}
 }
 const title=node("summary","盲选公式 · Hide values from the assistant");
 const text=node("p","先选一个报告值。助手只看表格结构，提出公式和坐标。数字由本机从 PDF 读取。 Choose a reported value. The assistant proposes a formula from the layout, then this computer reads the numbers.");
 const target=tag(node("select"),"Target"),hint=node("p","","blindLine");
 target.setAttribute("aria-label","报告值 / Target cell");
 const candidates=[];
 let sample="";
 for(const r of rows){
  if(!r.cells.length||r.cells.length>41||r.text.length>1200)continue;
  for(const [j,c] of r.cells.entries()){
   const key=r.number+"/"+(j+1);
   candidates.push({key,raw:r.text.trim(),line:r.number,cell:j+1,label:"L"+r.number+" · #"+(j+1)+"　"+c.text+c.unit});
   if(demo&&/Glider/.test(r.text)&&c.text==="4.8")sample=key
  }
 }
 if(!candidates.length){root.append(title,node("p","本页没有可用数字。 No eligible numeric cells on this page."));return root}
 const search=tag(node("input"),"Filter");search.type="search";search.maxLength=60;
 search.placeholder="筛选数字或同行文字 / Filter";search.setAttribute("aria-label",search.placeholder);
 const preview=click("Preview","预览任务 · Preview",()=>run("正在本机准备… Preparing locally…",prepare),"go");
 const step=tag(node("div"),"Ready");
 let current=null;
 function change(){
  current=candidates.find(c=>c.key===target.value)||null;
  hint.textContent=current?.raw||"未找到匹配数字。 No matching values.";
  preview.disabled=!current;message.textContent="";step.replaceChildren();output.replaceChildren()
 }
 function populate(){
  const term=search.value.trim().toLowerCase();
  const matched=term?candidates.filter(c=>c.raw.toLowerCase().includes(term)||c.label.toLowerCase().includes(term)):candidates;
  target.replaceChildren(...matched.slice(0,300).map(c=>new Option(c.label,c.key)));
  if(!term&&sample)target.value=sample;
  change();
  if(matched.length>300)message.textContent="仅列出前 300 格，请缩小范围。 Filter to reach cells beyond the first 300."
 }
 target.onchange=change;search.oninput=populate;populate();
 body.append(node("small","仅在本机 · Original on this computer"),bar(search,target,preview),hint,step);
 root.append(title,text,body,message,output);
 root.open=demo;
 const providers={codex:"Codex",claude:"Claude Code",antigravity:"Antigravity"};
 async function prepare(){
  const {line,cell}=current,request={key:doc.key,page,line,cell};
  const view=await request47("blind",{...request,action:"preview"});
  if(!root.isConnected)return;
  step.replaceChildren();output.replaceChildren();
  const payload=node("details"),pre=node("pre",JSON.stringify(view.handoff,null,2));
  payload.append(node("summary","查看完整外发内容 · Inspect exact prompt and schema"),pre);
  const info=node("div","","blindPreview");
  const layout=tag(node("div","","blindGrid"),"Layout");
  info.append(node("b","助手将看到的表格 · Layout shared with the assistant"),
   node("p","共 "+view.layout.rows.length+" 行结构。保留坐标、单位类别、预设表头词和可关联的任务编号。 No source text or values. Hints, units, coordinates and a linkable task ID remain.","caption"),layout);
  for(const r of view.layout.rows){
   const selected=r.line===line;
   const row=node("div","","blindRow");
   row.append(node("b","L"+r.line),node("span",r.hints.join(" · ")||"—"));
   const slots=node("div");
   for(const [j,u] of r.units.entries()){
    const report=selected&&j+1===cell;
    const description="#"+(j+1)+" "+(u==="%"?"%":"□")+(report?" · 目标 / Target":"");
    slots.append(node("span",description,report?"blindReport":""))
   }
   if(!r.units.length)slots.append(node("span","表头提示 / Header hint"));
   row.append(slots);layout.append(row)
  }
  info.append(node("div","□　隐藏数值 / Hidden number　　 %　隐藏百分数 / Hidden percentage","caption"));
  const tools=tag(node("select"),"Provider");
  tools.setAttribute("aria-label","选择助手 / Assistant");
  for(const [key,name] of Object.entries(providers)){
   const found=!!view.available[key],opt=new Option(name+(found?"":" · CLI 未找到 / missing"),key);
   opt.disabled=!found;tools.append(opt)
  }
  const send=click("Send","发送结构并复算 · Send layout",()=>run("等待 "+providers[tools.value]+"…",()=>review({action:"invoke",provider:tools.value,send:true})),"go");
  tools.value=Object.keys(providers).find(k=>view.available[k])||"codex";
  send.disabled=!view.available[tools.value];
  const save=click("Task","保存任务 JSON · Save task",()=>download("blind-task",view.handoff));
  const note=node("p","发送会调用所选 CLI 和模型服务，可能消耗个人额度。仅导出任务不会调用模型。 Sending uses your chosen CLI, provider and quota. Saving a task makes no call.","caption");
  step.append(info,payload,note,bar(tools,send,guide("CLI-SETUP","配置 · Setup ↗")));
  const manual=node("details"),input=tag(node("textarea"),"Reply"),picker=tag(node("input"),"File");
  picker.type="file";picker.accept=".json";picker.hidden=true;
  input.rows=4;input.maxLength=32768;input.spellcheck=false;
  input.placeholder='{"ticket":"…","checks":[]}';input.setAttribute("aria-label","回复 JSON / Proposal JSON");
  const load=click("Load","打开回复 · Load reply",()=>picker.click());
  const apply=click("Apply","按回复复算 · Apply",()=>run("正在本机核算… Checking…",()=>review({action:"import",reply:input.value})));
  picker.onchange=()=>{
   const file=picker.files[0];picker.value="";if(!file)return;
   run("正在读取… Reading…",async()=>{
    input.value="";
    if(!file.size||file.size>32768)throw Error("invalid");
    input.value=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
    message.textContent="已载入，请确认后复算。 Loaded. Inspect before applying."
   })
  };
  manual.append(node("summary","文件交接 · Use a different app"),node("p","将任务交给选定的助手。请它只按 schema 输出 JSON，粘贴或打开该回复。 Give the task to your assistant. Paste or load only the JSON it produces.","caption"),bar(save,load,picker),input,apply);
  step.append(manual);
  if(demo&&current.key===sample){
   const proposal={ticket:view.ticket,checks:[{op:"mean",points:[1,2,3].map(cell=>({line,cell}))}]};
   payload.after(bar(click("Demo","试用预设回复 · No AI call",()=>run("正在本机核算… Checking…",()=>{
    input.value=JSON.stringify(proposal);
    return review({action:"import",reply:input.value})
   })),node("span","虚构示例 · Fictional","caption")))
  }
  step.append(guide("BLIND","操作与边界 · Guide ↗"));
  message.textContent="尚未调用助手。 No call made.";
  async function review(extra){
   const data=await request47("blind",{...request,binding:view.binding,...extra});
   if(!root.isConnected)return;
   display(data);message.textContent=""
  }
 }
 function display({report,archive}){
  const x=report.result,tr=report.trace,source=providers[tr.provider]||"导入 · Imported";
  const result=tag(node("article"),"Result"),actions=bar();
  result.append(node("small",source+"　／　"+tr.ticket.slice(0,12)+(demo?"　·　虚构示例 / Example":"")));
  if(x){
   const label={exact:"展示值一致 / Equal",rounded:"舍入相符 / Rounded",tie:"舍入边界 / Rounding boundary",possible:"区间相交 / Intervals overlap",outside:"区间不相交 / Disjoint intervals"};
   const unit=x.units.at(-1)||(["percent_change","percent_of"].includes(x.op)?"%":"");
   const metrics=node("div","","blindNumbers");
   for(const [a,b] of [["本机计算 / Computed",x.value+unit],["原文报告 / Reported",x.expected+unit]]){
    const block=node("div");block.append(node("span",a),node("b",b));metrics.append(block)
   }
   const op={mean:"等权平均",sum:"求和",difference:"差值 B−A",percent_change:"增幅",percent_of:"占比"};
   result.append(metrics,node("b",label[x.status]),node("p",op[x.op]+" / "+x.op+"　"+x.inputs.map((n,i)=>n+x.units[i]).join(" · ")),
    node("p","P"+page+"　"+x.positions.map(p=>"L"+p[1]+" #"+p[2]).join(" → "),"caption"),
    node("p","计算范围 / Computed　["+x.range.join(", ")+"]　原文 / Reported　["+x.reported_range.join(", ")+"]","caption"),
    node("p","请核准列含义、基准、权重与单位。仅核对表内算术。 Check the headings, baseline, weighting and units. Table arithmetic only.","caption"));
   if(demo&&current.key===sample&&x.op==="mean"&&x.inputs.join(",")==="2.0,6.0"&&x.status==="outside"){
    result.append(node("p","试换一个假设。若两列分别代表 3 个和 7 个样本，加权后正好为 4.8。样本量为演示假设，需回看真实表头。 Illustrative weights of 3 and 7 would give 4.8. Check whether weights apply.","blindExample"))
   }
   actions.append(click("Locate","定位原文 · Locate",()=>locate(x)),click("Zip","离线复核包 · Replay ZIP",()=>{
    const bytes=Uint8Array.from(atob(archive),c=>c.charCodeAt(0));
    save46("table-replay-"+tr.ticket.slice(0,10)+".zip",new Blob([bytes],{type:"application/zip"}))
   }))
  }else result.append(node("p","助手或导入记录没有提出公式。可回到原文手选输入。 No formula proposed. Check the source and select cells manually."));
  const details=node("details");details.append(node("summary","采用的回复 · Accepted proposal"),node("pre",JSON.stringify(tr.proposal,null,2)));
  actions.append(click("JSON","保存记录 · Report JSON",()=>download("blind-review",report)),bundleButton("盲选复算",()=>report,report.demo));
  result.append(details,actions,node("p","报告和复核包含数字与原件摘要，请在本机保管。 These files include values and source hashes.","caption"));
  output.replaceChildren(result);result.scrollIntoView({block:"nearest"})
 }
 return root
}
