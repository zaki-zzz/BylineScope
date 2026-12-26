"use strict";
(()=>{
 const panel=$("artifactPanel");
 if(!panel)return;
 const titles={github:"GitHub",models:"Hugging Face · 模型",datasets:"Hugging Face · 数据集",spaces:"Hugging Face · Space"};
 const states={
  metadata:"已取得公开元数据",
  redirect:"原地址发生跳转，未跟随。请核对仓库是否迁移。",
  unavailable:"公开接口未提供记录。请核对地址、访问权限和项目公告。",
  rate_limited:"公开接口请求次数受限，请稍后再查。",
  network_error:"未能连接到数据源。",
  service_error:"数据源暂时无法完成请求。",
  too_large:"返回记录超过 1 MiB，本次未解析。",
  unverified:"无法确认公开元数据与输入仓库一致。"
 };
 let version=0,pending=false;
 const form=node("form"),url=node("input"),date=node("input");
 const submit=node("button","查询公开记录","go");
 const status=node("p","","caption"),result=node("div");
 const demo=do46("查看离线示例",()=>{invalidate();render(sample())});
 const clear=do46("清空",()=>{url.value=date.value="";invalidate();url.focus()});
 function label(text,field){
  const el=node("label",text);el.append(field);return el
 }
 function invalidate(){
  ++version;result.replaceChildren();status.textContent=""
 }
 function row(box,label,value){
  const line=node("div");
  line.append(node("dt",label),node("dd",value||"未列出"));box.append(line)
 }
 function format(t){return t?t.replace("T"," ").replace(/Z$/," UTC"):""}
 function flag(v){return v===true?"是":v===false?"否":"未列出"}
 function relation(d){
  if(d.relation==="history_floor")return "平台记录的创建时间处于早期数据下限，实际创建日期可能更早。";
  if(!d.accepted)return "可以填入论文录用日期，对照仓库的创建日期。";
  if(d.relation==="same_day")return "仓库创建与论文录用为同一天。";
  if(d.relation==="before"||d.relation==="after"){
   return "仓库创建日期比录用日期"+(d.relation==="after"?"晚 ":"早 ")+Math.abs(d.days)+" 天。"
  }
  return "缺少可用的创建日期，无法比较。"
 }
 function render(d){
  const card=node("article");
  const title=node("h2",d.name),links=node("div","","artifactControls");
  const button=do46("导出 JSON",()=>save46(d.demo?"artifact-demo.json":"artifact.json",JSON.stringify(d,null,2),"application/json"));
  button.id="artifactExport";
  if(!d.demo)links.append(link(d.url,"打开仓库 ↗"),link(d.source,"查看 API 来源 ↗"));
  links.append(button,bundleButton("论文仓库",()=>d,d.demo));
  const head=[d.demo?"虚构示例":format(d.checked_at),titles[d.kind]];
  if(d.http_status)head.push("HTTP "+d.http_status);
  card.append(node("small",head.join("　·　")),title,node("p",states[d.state]||states.unverified));
  if(d.state==="rate_limited"&&d.quota_reset_utc)card.append(node("p","平台标记的额度重置时间　"+format(d.quota_reset_utc)+"。本次未获取仓库记录。"));
  if(d.state==="metadata"){
   const info=node("dl");
   row(info,"仓库创建",format(d.created));
   row(info,d.kind==="github"?"仓库元数据更新":"最近修改",format(d.modified));
   if(d.kind==="github"){
    row(info,"最近推送",format(d.last_push));row(info,"已归档",flag(d.archived))
   }else{
    if(d.kind!=="spaces")row(info,"下载审批",d.gated===false?"未启用":d.gated==="auto"?"自动审批":d.gated==="manual"?"人工审批":"未列出");
    row(info,"当前修订",d.revision)
   }
   row(info,"已停用",flag(d.disabled));row(info,"录用日（自填）",d.accepted||"未填写");
   card.append(info,node("p",relation(d),"artifactCompare"),
    node("p","按 UTC 日历日比较。仓库可能迁移、换址或改为公开，创建日无法确认代码首次写成、首次发布或录用时的可用性。","caption"))
  }
  if(d.state==="unavailable")card.append(node("p","404 也可能意味着仓库私有，单次请求无法区分。","caption"));
  card.append(links);result.replaceChildren(card);
  status.textContent=d.demo?"离线示例 · 全部记录为虚构。":"已完成本次查询。"
 }
 url.id="artifactUrl";url.type="url";url.autocomplete="off";url.required=true;url.maxLength=280;
 url.placeholder="https://github.com/owner/repo";url.spellcheck=false;
 date.type="date";date.id="artifactDate";date.autocomplete="off";
 submit.type="submit";submit.id="artifactQuery";submit.disabled=!live;
 result.id="artifactResult";status.id="artifactStatus";status.setAttribute("role","status");
 demo.id="artifactDemo";clear.id="artifactClear";
 const fields=node("div","","artifactFields"),controls=node("div","","artifactControls");
 fields.append(label("公开仓库首页链接",url),label("论文录用日期（选填）",date));
 controls.append(submit,demo,clear);form.append(fields,controls);
 form.oninput=invalidate;
 form.onsubmit=async event=>{
  event.preventDefault();
  if(!live||pending)return;
  invalidate();
  const token=version;
  pending=submit.disabled=true;
  status.textContent="正在读取一个仓库的公开元数据…";
  try{
   const data=await request47("artifact",{url:url.value.trim(),accepted:date.value});
   if(token===version)render(data)
  }catch(e){
   if(token===version)status.textContent=e.message==="busy"?"上一次查询尚未结束，请稍后重试。":
    e.message==="invalid"?"请提供完整 HTTPS 仓库首页链接，去掉子目录、查询参数和锚点，检查日期格式。":"查询未完成，请检查本机服务。"
  }finally{pending=false;submit.disabled=!live}
 };
 panel.append(node("small","GITHUB　／　HUGGING FACE"),node("h1","论文里的仓库，今天还能访问吗？"),
  node("p","查看单个仓库的公开记录、创建日期和最近更新。文件下载权限、代码完整性和实验复现需另行确认。"),
  form,node("p",live?"支持 GitHub 和 Hugging Face 的模型、数据集及 Space 首页。仅点击查询时向对应平台发送仓库标识。录用日期仅在本机使用。":"当前为静态预览。可以试用离线示例，实时查询请先启动本机服务。","caption"),status,result);
 function sample(){
  return {schema:"artifact/1",demo:true,checked_at:null,kind:"github",name:"fictional-lab/glider",url:"",source:"synthetic",
   accepted:"2025-04-02",state:"metadata",http_status:null,created:"2025-04-09T12:00:00Z",modified:"2025-06-15T12:00:00Z",
   last_push:"2025-06-09T12:00:00Z",archived:true,disabled:false,gated:null,revision:"",relation:"after",days:7}
 }
})();
