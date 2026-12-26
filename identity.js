"use strict";
const states48={aligned:"目录与 DBLP 的 ORCID 和署名相符",conflict:"ORCID 不同",multiple:"档案标识不唯一或无效",shared:"同一 ORCID 关联多个 PID",
 different_name:"标识相符，署名待核",partial:"候选不完整",homepage:"主页路径相符，身份待核",institution:"机构名称相符，身份待核",unconfirmed:"仅供核对的候选"};
function showCandidates48(items,card){
 const list=$("list");
 if(items.length<5){for(const a of items)list.append(card(a));return}
 const panel=node("div","","actions48"),field=node("input"),count=node("span","","caption");
 const rows=node("div"),more=do46("再看 20 位候选",()=>append());
 field.type="search";field.placeholder="筛选机构、PID、ORCID 或主页";field.setAttribute("aria-label","进一步筛选候选");
 let visible=[],offset=0;
 function append(){
  const end=Math.min(offset+20,visible.length);
  for(;offset<end;offset++)rows.append(card(visible[offset]));
  count.textContent="显示 "+offset+" / "+visible.length+" 位候选";
  more.hidden=end>=visible.length
 }
 field.oninput=()=>{
  const q=field.value.trim().normalize("NFKC").toLowerCase();
  visible=items.filter(a=>[a.name,a.affiliation,a.pid,...(a.orcids||[]),...(a.homepages||[])].join(" ").normalize("NFKC").toLowerCase().includes(q));
  rows.replaceChildren();offset=0;append()
 };
 panel.append(field,count);list.append(panel,rows,more);field.oninput()
}
function directory48(dir,a,pid){
 if(!dir)return null;
 const match=dir.pid?dir.pid===pid:a?.pid===pid&&a.state==="aligned"&&dir.orcid&&a.orcids.length===1&&dir.orcid===a.orcids[0];
 if(!match)return null;
 return {country:dir.country,province:dir.province||"",label:location47(dir),institution:dir.institution,
  source:dir.location_source||dir.source||"",scope:"目录候选机构地点",basis:dir.pid?"DBLP PID":"CSRankings + DBLP ORCID",
  orcid:dir.orcid||"",entry:dir.name}
}
function showIdentity48(a,el){
 if(!a.orcids)return;
 const box=node("div","","match48"),tags=node("div","","evidence48");
 if(a.state){
  box.dataset.state=a.state;box.append(node("b",states48[a.state]||states48.unconfirmed));
  if(a.same_org)tags.append(node("span","机构名相符"));
  if(a.same_home)tags.append(node("span","个人主页路径相符"));
  if(a.state!=="aligned")box.append(node("p","打开此档案不会把此前浏览的机构写入论文清单。","caption"))
 }
 for(const oid of a.orcids)tags.append(link("https://orcid.org/"+oid,"ORCID "+oid+" ↗"));
 if(!a.orcids.length)tags.append(node("span","未取到有效 ORCID"));
 for(const url of a.homepages.slice(0,3))tags.append(external46(url,"DBLP 所列主页 ↗"));
 box.append(tags);el.append(box)
}
function profile48(p,demo,owner,dir){
 const section=$("history48"),heading=node("div","","actions48"),data=node("div"),exports=node("div","","actions48");
 const state=node("p","","caption");state.setAttribute("role","status");
 section.replaceChildren(heading,state,data,exports);
 const date=new Date().toISOString().slice(0,10);
 p.publicBio=null;p.publicHistory=null;
 const selected=p.directory;
 if(dir&&!selected)heading.append(node("p","所选 PID 与此前浏览的机构未核准关联。履历与导出清单只保留当前档案来源。","caution48"));
 if(selected)heading.append(node("p","目录机构　"+selected.label+" · "+selected.institution+"　／　"+selected.basis,"context48"));
 const owners={self:"本人填报",organization:"机构客户端提供",other:"其他人员提供",unknown:"提供者待核"};
 const kinds={employment:"任职",education:"教育",award:"荣誉与奖项",work:"任职"};
 const label=it=>kinds[it.kind]||it.kind;
 const span=it=>it.start&&it.end?it.start+" – "+it.end:it.start?it.start+" 起，结束时间未列":it.end?"开始时间未列，至 "+it.end:"起止时间未列";
 const messages={
  ok:"已读取公开履历。",partial:"部分字段未返回或达到显示上限。",empty:"该标识未返回公开教育或任职记录。",
  error:"ORCID 暂时不可用。",unknown:"DBLP 未列出有效 ORCID。",multiple:"DBLP 列有多个 ORCID，未选择其中一个导入履历。",
  shared:"未能从该 ORCID 唯一回查到所选 PID，未导入履历。",unavailable:"无法完整核对公开标识，未导入履历。"
 };
 function output(h){
  if(owner!==active)return;
  data.replaceChildren();p.publicHistory=h;
  state.textContent=(messages[h.state]||messages.unavailable)+" 缺少结束日期不能据此认定仍在职。";
  const urls=node("div","","evidence48");
  for(const id of h.orcids||[])urls.append(link("https://orcid.org/"+id,"ORCID "+id+" ↗"));
  for(const url of (h.homepages||[]).slice(0,4))urls.append(external46(url,"DBLP 所列主页 ↗"));
  data.append(urls);
  const items=[...(h.items||[])].sort((a,b)=>b.start.localeCompare(a.start)||b.end.localeCompare(a.end));
  for(const it of items){
   const row=node("article","","step48"),desc=node("div");
   row.append(node("small",label(it)+"　"+span(it)));
   desc.append(node("b",it.name),node("p",[it.department,it.role].filter(Boolean).join(" · ")));
   const origin=node("p","","caption");
   origin.append(link(it.source,owners[it.origin]+" ↗"));
   if(it.provider)origin.append("　"+it.provider);
   desc.append(origin);row.append(desc);data.append(row)
  }
  if(items.length)data.append(node("p","提供者是该条记录的录入来源。机构客户端可能是第三方服务。","caption"))
 }
 function snapshot(){
  const bio=p.publicBio;
  return {schema:"profile/1",date_utc:date,pid:p.pid,source:demo?"synthetic":"https://dblp.org/pid/"+p.pid+".html",
   name:p.name,aliases:p.aliases,affiliations:p.affiliations,directory:selected,
   wikidata:bio?{state:bio.state,entity:bio.entity,items:bio.items,photo:bio.photo?{source:bio.photo.source,
     credit:bio.photo.credit,license:bio.photo.license,license_url:bio.photo.license_url}:null}:null,
   orcid:p.publicHistory||{state:demo?"offline":"not_loaded"},
   works:{loaded:p.works.length,partial:!!p.partial},scope:"公开档案条目，与当前职位及个人行为判断分开。"}
 }
 function md(){
  const s=snapshot(),h=s.orcid,w=s.wikidata;
  const lines=["# 学者公开履历 / Public profile",s.name,s.source,"查阅日期 / Accessed (UTC)　"+date,
   "DBLP 机构标注 / Affiliations　"+(s.affiliations.join(" · ")||"—"),"署名书目 / Works loaded　"+s.works.loaded+(s.works.partial?" (partial)":"")];
  if(selected)lines.push("目录候选机构 / Directory　"+selected.label+" · "+selected.institution+" · "+selected.basis,selected.source);
  lines.push("## ORCID",h.state,...(h.orcids||[]).map(id=>"https://orcid.org/"+id),...(h.homepages||[]));
  for(const x of h.items||[])lines.push([label(x),x.kind,x.name,x.department,x.role,span(x),owners[x.origin],x.origin,x.provider].filter(Boolean).join(" · "),x.source);
  lines.push("## Wikidata",w?.state||"not loaded",w?.entity||"");
  for(const x of w?.items||[])lines.push([label(x),x.kind,x.name,x.year].join(" · "),x.source);
  if(w?.photo)lines.push("## 公开照片来源 / Photo credit",w.photo.credit,w.photo.source,w.photo.license,w.photo.license_url);
  lines.push("资料按来源分别记录。缺失的日期未作推定。 / A missing end date does not establish a current appointment.");
  return lines.map((s,i)=>i===0||/^## (ORCID|Wikidata|公开照片来源 \/ Photo credit)$/.test(s)?s:"    "+String(s).replace(/[\r\n\u0000-\u001f]/g," ")).join("\n\n")
 }
 const file="profile-"+p.pid.replace(/\W/g,"-");
 exports.append(do46("导出履历与来源 .md",()=>save46(file+".md",md(),"text/markdown")),
  do46("导出履历 JSON",()=>save46(file+".json",JSON.stringify(snapshot(),null,2),"application/json")));
 exports.append(node("span","仅导出已读取的记录，照片仅列来源。","caption"));
 if(demo){state.textContent="离线履历示例。联网查询后可另查 ORCID 任职与教育。";return}
 const button=do46("核对 ORCID 履历",async()=>{
  button.disabled=true;state.textContent="正在 DBLP 中核对 PID 与 ORCID 的对应关系，并查询公开任职和教育记录…";
  try{
   const h=await query("history",p.pid);
   if(h.pid!==p.pid)throw Error();
   output(h)
  }catch{output({state:"unavailable"})}
  finally{button.disabled=false}
 },"go");
 heading.append(button);
 state.textContent="先在 DBLP 中核对标识。唯一对应后才向 ORCID 请求教育与任职信息。"
}
