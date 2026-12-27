"use strict";
(()=>{
 const source=$("cvSource"),paper=$("cvText"),file=$("cvFile"),db=$("cvCatalog"),info=$("cvFileInfo"),out=$("cvReport"),status=$("cvStatus");
 const names={located:"已定位",aligned:"所查字段相符",different:"字段有差异",unknown:"证据待补",context:"查看背景",candidate:"候选待选",none:"未定位"};
 const labels={match:"相符",context:"查看背景",different:"有差异",unknown:"待核"};
 const stages=["待核查","已确认具体差异","存疑","已排除"];
 let catalog=null,catalogTicket=0,pdfTicket=0,sourcePDF=null;
 const hint="简历的作者与对照档案是否为同一人，需自行确认。请先检查所选书目是否完整。";
 function reset(){
  catalogTicket++;pdfTicket++;catalog=null;sourcePDF=null;source.textContent="还未选择书目";
  paper.value=info.textContent=status.textContent=file.value=db.value="";
  out.replaceChildren();paper.disabled=false
 }
 function invalidate(){out.replaceChildren();status.textContent=""}
 function selected(doc){
  catalog=CvDiff.prepare(doc);
  renderSource();
  invalidate()
 }
 function renderSource(){
  if(!catalog)return;
  const w=catalog.works;
  if(BylineCopy.en()){
   source.textContent=[catalog.profile,catalog.pid,w.length+" papers","Positions: "+w.filter(x=>x.position).length,"Updates checked: "+w.filter(x=>["none","found"].includes(x.noticeState)).length,catalog.partial?"Partial catalog":"",catalog.synthetic?"Synthetic catalog":""].filter(Boolean).join(" · ");
   return
  }
  source.textContent=[catalog.profile,catalog.pid,w.length+" 篇","有序位 "+w.filter(x=>x.position).length+" 篇",
    "已查出版更新 "+w.filter(x=>["none","found"].includes(x.noticeState)).length+" 篇",catalog.partial?"档案不完整":"",catalog.synthetic?"虚构书目":""].filter(Boolean).join(" · ");
 }
 function replaceSource(){
  catalog=null;source.textContent="还未选择书目";invalidate();return ++catalogTicket
 }
 $("cvLoad").onclick=()=>db.click();
 db.onchange=async()=>{
  const file=db.files[0];if(!file)return;db.value="";
  const seq=replaceSource();
  try{
   if(file.size>20*1024*1024)throw Error("书目文件过大，请在论文列表缩小导出范围。");
   const data=JSON.parse((await file.text()).replace(/^\uFEFF/,""));
   if(catalogTicket===seq)selected(data)
  }catch(e){if(catalogTicket===seq)source.textContent=e instanceof SyntaxError?"请使用论文清单 JSON 文件。":e.message}
 };
 $("cvUse").onclick=()=>{
  replaceSource();
  if(!person||$("bio").hidden){source.textContent="请先在「作者与论文」打开档案，再读取书目。";return}
  try{
   selected({schema:"works/1",profile:person.name,pid:person.pid,source:person.demo?"synthetic":"DBLP",
    partial:!!person.partial,exported_at:new Date().toISOString(),works:person.works.map(w=>asRecord46(w,person))})
  }catch(e){source.textContent=e.message}
 };
 $("cvClear").onclick=reset;
 $("cvChoose").textContent="选择 PDF 或 TXT";
 document.addEventListener("guidechange",()=>{
  renderSource();
  $("cvChoose").textContent=document.documentElement.dataset.guide==="en"?"Open PDF or TXT":"选择 PDF 或 TXT";
 });
 $("cvChoose").onclick=()=>file.click();
 file.onchange=async()=>{
  const f=file.files[0];if(!f)return;file.value="";
  const seq=++pdfTicket;
  sourcePDF=null;invalidate();paper.value="";
  info.textContent="正在本机提取…";
  try{
   let value="",note="";
   if(/\.pdf$/i.test(f.name)||f.type==="application/pdf"){
    const d=await window.extractText50(f);
    if(pdfTicket!==seq)return;
    value=d.pages.map((s,i)=>"--- PDF "+(i+1)+" ---\n"+s).join("\n");
    note=(d.engine?d.engine+" · ":"")+d.pages.length+" 页 · "+(d.truncated?"仅前 160 页 · ":"")+(d.layoutPartial?"请核对文字框 · ":"")+"SHA-256 "+d.sha256;
    sourcePDF={sha256:d.sha256,pages:d.pages.length,truncated:d.truncated,edited:false,...(d.engine?{engine:d.engine,layoutPartial:!!d.layoutPartial}:{})}
   }else{
    if(f.size>1000000)throw Error("请改用精简的 TXT 论文清单。");
    value=await f.text();note="已导入文本，请检查分行。"
   }
   if(pdfTicket!==seq)return;
   if(value.length>paper.maxLength)throw Error("内容超过 200,000 字符，请只粘贴论文部分。");
   paper.value=value;info.textContent=note
  }catch(e){if(pdfTicket===seq){info.textContent=e.message;sourcePDF=null}}
 };
 paper.oninput=()=>{
  pdfTicket++;invalidate();
  if(sourcePDF){sourcePDF.edited=true;info.textContent="已编辑提取文字。页码来自预览标记，哈希只对应原文件。"}
  else info.textContent=""
 };
 function csv(report){
  const lines=[["预览行","页码","简历条目","状态","定位依据","题名","DOI","书目链接","字段","简历","书目","对比","说明","人工复核","笔记"]];
  for(const row of report.rows){
   for(const c of row.checks.length?row.checks:[{}])lines.push([row.line,row.page,row.raw,names[row.match],row.basis,
    row.work?.title,row.work?.doi,row.work?.source,c.field,c.stated,c.listed,labels[c.state],c.note,row.review.stage,row.review.note])
  }
  return "\uFEFF"+lines.map(line=>line.map(clean46).join(",")).join("\r\n")
 }
 const format=w=>[w.title,w.venue,w.year,w.doi].filter(Boolean).join(" · ");
 function render(report){
  invalidate();
  const controls=node("div","","cvActions"),list=node("div");
  const pick=node("select");pick.setAttribute("aria-label","筛选对账结果");
  pick.add(new Option("全部 "+report.rows.length+" 条",""));
  for(const [key,n] of Object.entries(report.summary))pick.add(new Option(names[key]+" "+n,key));
  const json=do46("导出 JSON",()=>save46("cv-diff.json",JSON.stringify(report,null,2),"application/json"));
  const table=do46("导出 CSV",()=>save46("cv-diff.csv",csv(report),"text/csv;charset=utf-8"));
  json.id="cvJSON";table.id="cvCSV";controls.append(pick,json,table,bundleButton("简历对账",()=>report,catalog.synthetic));
  const stats=node("div","","cvStats");
  for(const [key,n] of Object.entries(report.summary))stats.append(node("span",names[key]+"　"+n,key));
  out.append(stats,controls,node("p","导出包含所有条目与人工笔记。筛选只影响当前显示。编辑原始清单或更换书目会清除当前结果。","caption"),list);
  for(const row of report.rows){
   row.review={stage:stages[0],note:""};
   const card=node("article");card.dataset.match=row.match;
   const top=node("div","","cvActions");
   top.append(node("b",names[row.match],row.match),node("span",(row.page?"第 "+row.page+" 页 · ":"")+"预览行 "+row.line+(row.last===row.line?"":"–"+row.last),"caption"));
   card.append(top,node("p",row.raw,"cvOriginal"));
   if(row.work){
    const w=row.work;
    card.append(node("p",row.basis+" 定位　"+format(w)));
    if(w.source)card.append(link(w.source,"查看书目 ↗"));
    if(!row.checks.length)card.append(node("p","已定位题名或 DOI。未识别到可直接对照的角色或类别。","caption"));
    for(const c of row.checks){
     const line=node("div","","cvCheck");
     line.append(node("strong",c.field),node("span","简历　"+(c.stated||"—")),node("span","书目　"+(c.listed||"未列明")),node("b",labels[c.state],c.state));
     card.append(line);if(c.note)card.append(node("p",c.note,"caption"))
    }
    const details=node("details");details.append(node("summary","书目证据与覆盖"));
    const desc=[w.position?"第 "+w.position+" / "+w.count+" 作者":"位次待核",w.track||"未标明 Track",
     {none:"本次未查到更新",found:"已查到更新关系",error:"更新查询失败"}[w.noticeState]||"未查询更新"];
    details.append(node("p",desc.join(" · ")));
    const contributions={cofirst:"共同一作",corresponding:"通讯作者",cocorresponding:"共同通讯",equal:"同等贡献"};
    for(const e of w.flags){
     const s=[contributions[e.role],e.origin,e.basis].join(" · ");
     details.append(e.source&&!catalog.synthetic?link(e.source,s+" ↗"):node("p",s))
    }
    if(w.alphabetical)details.append(node("p","留意字母序。位次不能直接代表贡献比例。"));
    for(const ev of w.inbound){
     const p=node("p",ev.type+" "+ev.date+" ");
     if(ev.doi&&!catalog.synthetic)p.append(link("https://doi.org/"+encodeURI(ev.doi),ev.doi+" ↗"));
     details.append(p)
    }
    card.append(details)
   }else{
    card.append(node("p",row.basis));
    for(const w of row.candidates)card.append(node("p",format(w),"caption"));
    if(row.count>5)card.append(node("p","显示前 5 个候选，请用 DOI 缩小范围。","caption"))
   }
   const review=node("div","","cvActions"),stage=options46(stages),note=node("input");
   stage.setAttribute("aria-label","第 "+row.line+" 行复核状态");note.placeholder="记录具体证据、版本或解释";note.maxLength=1200;note.setAttribute("aria-label","第 "+row.line+" 行笔记");
   stage.onchange=()=>row.review.stage=stage.value;note.oninput=()=>row.review.note=note.value;
   review.append(stage,note);card.append(review);list.append(card)
  }
  pick.onchange=()=>{for(const x of list.children)x.hidden=!!pick.value&&pick.value!==x.dataset.match};
  status.textContent=hint;
  out.scrollIntoView({block:"start"})
 }

 function run(){
  invalidate();
  if(!catalog){status.textContent="请先读取当前档案或导入论文清单 JSON。";return}
  try{
   const report=CvDiff.compare(paper.value,catalog);
   report.pdf=sourcePDF;report.generated=new Date().toISOString();render(report)
  }catch(e){status.textContent=e.message}
 }
 $("cvRun").onclick=run;
 $("cvDemo").onclick=()=>{
  reset();
  const works=window.sample.works.map((w,i)=>{
   const d=window.SYNTHETIC_ORDERS[w.key],pos=d.order.positions[0];
   const evidence=d.jats.items[pos-1].roles.map(e=>({...e,origin:"演示注释",target:true,position:pos,coverage:"ok"}));
   return {...w,title:w.title.replace("[虚构] ",""),doi:"10.0000/fiction-"+i,
    byline:{position:pos,count:d.order.count,evidence,...track49(w),
     updates:i===2?{state:"found",items:[{type:"correction",date:"2000-01-01",direction:"updated-by"}]}:null}}
  });
  selected({schema:"works/1",profile:"示例甲（虚构）",source:"synthetic",pid:"demo/001",works});
  paper.value=["[1] 分布式纸飞机调度的五种策略，第一作者，通讯作者",
   "[2] 可折叠图书馆的最短路径，一作，SODA",
   "[3] 用三枚纽扣测量并行度，主会，第二作者",
   "[4] 积木城市的离线地图，通讯作者",
   "[5] 一张空白纸的压缩极限，10.0000/preprint",
   "[6] 月亮车站的换乘时间，二作"].join("\n");
  run()
 }
})();
