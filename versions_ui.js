"use strict";
(() => {
 const reason={
  rate_limited:"来源正在限流，请稍后重试。",not_found:"来源未找到该记录。",network:"暂时连接不上来源。",
  unconfirmed_metadata:"来源或元数据无法核实。",missing_or_incomplete_byline:"署名缺失或不完整。",author_limit:"署名数超过比对上限。"
 };
 const metadata={
  same:"两页列出的出版 DOI 相同。",different:"两页列出的出版 DOI 有差异，请核对原记录。",
  missing_on_one_page:"只有一页列出出版 DOI。",insufficient:"出版 DOI 信息不足，无法比较。"
 };
 const relation={
  listed_on_arxiv:"目标页列出了所填 DOI。",same_title_unverified:"题名相同，尚未确认出版关系。下方仅作候选对照。",
  multiple_listed_dois:"目标页有多个出版 DOI，未自动关联。",doi_conflict:"所填 DOI 与目标页标注不符，已跳过跨来源比对。",
  unverified:"题名有差异，且没有相同 DOI 佐证，已跳过跨来源比对。",insufficient:"记录不完整，无法核实出版关系。"
 };
 function example(){
  const record=(version,authors)=>({source:"合成数据",state:"ok",reason:"",url:"",source_url:"",id:"demo-"+version,
   version,authors,title:"合成样例 · 纸飞机的飞行轨迹",listed_dois:[]});
  const first=record("v1",["样例甲","样例乙","C. Demo","同名样例","同名样例","样例丙"]);
  const target=record("v2",["样例乙","样例甲","Case Demo","同名样例","样例丁"]);
  const row=(r,position)=>({position,name:r.authors[position-1]});
  return {demo:true,state:"partial",base:"demo",mode:"pinned",first,target,publication:null,publication_diff:null,
   doi_metadata:"insufficient",doi_relation:"not_requested",notes:["合成数据，有同名和缩写候选。"],
   scope:"只比较署名文本。请回到原始署名核对重名和缩写。",diff:{
    left:first.id,right:target.id,unique_shared:2,added:[row(target,5)],removed:[row(first,6)],
    reordered:[{name:"样例甲",before:1,after:2},{name:"样例乙",before:2,after:1}],
    duplicates:[{left:[4,5],right:[4]}],variants:[{left:row(first,3),right:row(target,3)}],
    limited:false,title_changed:false}};
 }
 function source(box,url,label,prefix){
  if(typeof url==="string" && url.startsWith(prefix) && !/[\s\\?#]/.test(url)) box.append(link(url,label));
 }
 function record(label,r,published=false){
  const box=node("article"), head=node("div","","row"), links=node("div");
  head.append(node("small",label),links);
  if(published){
   source(links,r.url,"出版 DOI","https://doi.org/10.");
   source(links,r.source_url,"Crossref 记录","https://api.crossref.org/works/10.");
  }else{
   if(r.id) source(links,r.url,"固定版本","https://arxiv.org/abs/");
   if(r.source_url!==r.url || !r.id) source(links,r.source_url,"查询页","https://arxiv.org/abs/");
  }
  box.append(head);
  if(r.id) box.append(node("b",r.id));
  if(r.title){const title=node("p",r.title);title.dataset.source="";box.append(title)}
  if(r.listed_dois?.length) box.append(node("p","页面出版 DOI · "+r.listed_dois.join(" / "),"caption"));
  if(r.state!=="ok") box.append(node("p",reason[r.reason]||"署名不可用。","changed"));
  else {
   const list=node("ol"), info=node("details");
   info.open=r.authors.length<=10;
   for(const name of r.authors) list.append(node("li",name));
   info.append(node("summary","原始署名顺序 · "+r.authors.length+" 条"),list);
   box.append(info);
  }
  if(r.sha256) box.append(node("p","元数据响应 SHA-256 · "+r.sha256,"caption"));
  return box;
 }
 function comparison(title,d,a,b){
  const box=node("article");
  box.append(node("small",title),node("h2",d.left+" → "+d.right));
  if(d.left===d.right){
   box.append(node("p","只确认了同一版本，未形成跨版对照。"));return box;
  }
  box.append(node("p",(d.title_changed?"题名有差异":"题名一致")+" · 两边均唯一的共有署名 "+d.unique_shared+" 条"));
  const totals=node("div","","metrics");
  for(const [label,count] of [["左侧独有",d.limited?"—":d.removed.length],["右侧独有",d.limited?"—":d.added.length],
    ["相对顺序变化",d.reordered.length],["重名组",d.duplicates.length]]){
   const cell=node("div");cell.append(node("b",String(count)),label);totals.append(cell);
  }
  box.append(totals,node("p","顺序仅比较两边均唯一的共有署名。下列序号取自各自的原始列表。","caption"));
  if(d.limited) box.append(node("p","变体候选过多，已停止匹配，独有数量未知。","changed"));
  const name=x=>"#"+x.position+" "+x.name;
  const group=(r,ids)=>ids.map(i=>name({position:i,name:r.authors[i-1]})).join("、")||"无";
  function rows(label,items,format){
   if(!items.length) return;
   const more=node("details"),list=node("ul");
   more.open=items.length<=8;
   for(const row of items) list.append(node("li",format(row)));
   more.append(node("summary",label+" · "+items.length),list);box.append(more);
  }
  if(!d.limited){
   rows("仅左侧出现的署名",d.removed,name);
   rows("仅右侧出现的署名",d.added,name);
  }
  rows("相对顺序变化",d.reordered,x=>x.name+"　#"+x.before+" → #"+x.after);
  rows("重名位置，需核对",d.duplicates,x=>group(a,x.left)+" → "+group(b,x.right));
  rows("可能的姓名变体，未合并",d.variants,x=>name(x.left)+" ↔ "+name(x.right));
  return box;
 }
 function render(out,r,demo){
  const head=node("div","","line"), view=document.createDocumentFragment();
  const state={ok:"比对完成",partial:"部分信息需核对",error:"暂无可比对的记录"};
  head.append(node("h2",(demo?"合成演示 · 未联网":r.base+" · "+state[r.state])),
   do46("下载 JSON",()=>save46(demo?"byline-demo.json":"byline-versions.json",JSON.stringify(r,null,2),"application/json;charset=utf-8")));
  head.append(bundleButton("版本比对",()=>r,demo));
  view.append(head,node("p",r.scope,"caption"));
  if(r.diff) view.append(comparison("arXiv · 首版 → 目标版",r.diff,r.first,r.target));
  view.append(node("p",metadata[r.doi_metadata]||metadata.insufficient));
  if(!demo) view.append(node("p","页面 DOI 可能在发表后更新。元数据摘要仅对应本次查询，不代表历史 PDF 内容。","caption"));
  if(r.publication){
   view.append(node("h2","正式出版候选"),node("p",relation[r.doi_relation]||relation.insufficient));
   if(r.publication_diff && ["listed_on_arxiv","same_title_unverified"].includes(r.doi_relation))
    view.append(comparison("目标版 → Crossref 候选",r.publication_diff,r.target,r.publication));
  }
  view.append(node("h2",demo?"示例署名":"来源与原始署名"),record("首版",r.first),
   record(r.mode==="latest"?"目标版 · 查询时最新版":"目标版 · 指定版本",r.target));
  if(r.publication) view.append(record("出版候选 · Crossref",r.publication,true));
  out.replaceChildren(view);
 }
 function init(){
  const form=$("versionsForm"),out=$("versionsResult");
  if(!form||!out) return;
  const submit=form.querySelector("button.go"),bar=node("div","","line");
  let revision=0,pending=false;
  function reset(){
   revision++;out.replaceChildren();
  }
  submit.disabled=!live;
  bar.append(node("span",live?"编号加 vN 可指定版本，如 v2。":"离线浏览中。启动本地服务后可查询公开记录。","caption"),
   do46("试用合成示例",()=>{reset();render(out,example(),true)}));
  form.after(bar);
  form.addEventListener("input",reset);
  form.addEventListener("submit",async event=>{
   event.preventDefault();
   if(!live||pending)return;
   const arxiv=$("arxiv").value.trim(),doi=$("finalDOI").value.trim();
   reset();
   if(!arxiv){out.textContent="请填写 arXiv 编号。";return}
   const run=revision;
   submit.disabled=pending=true;
   out.textContent=doi?"正在读取 arXiv 和 Crossref 的公开记录…":"正在读取 arXiv 版本记录…";
   try{
    const r=await request47("versions",{arxiv,doi});
    if(run===revision)render(out,r,false);
   }catch(err){
    if(run===revision)out.textContent=err.message==="busy"?"查询繁忙，请稍后重试。":"未能完成比对。请核对 arXiv 编号和可选的正式出版 DOI，再试一次。";
   }finally{
    pending=false;submit.disabled=false;
   }
  });
 }
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});
 else init();
})();
