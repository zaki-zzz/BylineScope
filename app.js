"use strict";
const $=id=>document.getElementById(id);
const live=location.protocol==="http:"&&location.hostname==="127.0.0.1";
const node=(tag,text="",cls="")=>{const el=document.createElement(tag);el.textContent=text;el.className=cls;return el};
function link(url,text){
 const a=node("a",text);
 if(/^https:\/\//.test(url)){a.href=url;a.rel="noreferrer";a.target="_blank"}
 return a;
}
const show=(id,on)=>{$(id).hidden=!on};
const views50=[["people","authors","people"],["proof","proofPanel","proofTab"],["paper","paper","paperTab"],["versions","versions","versionsTab"],
 ["batch","batchPanel","batchTab"],["cv","cvPanel","cvTab"],["references","referencePanel","referenceTab"],
 ["artifact","artifactPanel","artifactTab"],["figures","figurePanel","figureTab"],
 ["metrics","metricPanel","metricTab"],["cite-map","citeMapPanel","citeMapTab"],
 ["parallel","parallelPanel","parallelTab"],["bundle","bundlePanel","bundleTab"]];
function fromLink(){
 const hash=location.hash.slice(1),activePage=hash==="receive"?"bundle":views50.some(([url])=>url===hash)?hash:"people";
 for(const [url,id,b] of views50){
  const on=url===activePage;
  show(id,on);$(b).classList.toggle("on",on);$(b).setAttribute("aria-pressed",String(on))
 }
}
for(const [url,,id] of views50)$(id).onclick=()=>{location.hash=url;fromLink()};
window.onhashchange=fromLink;fromLink();
let active=0,person,selection=[],page=0,lookups=new Map(),busy=false,drawId=0;
$("privacy").textContent=live?"姓名、DBLP 编号或 ORCID 用于查询 DBLP，中文署名还会查询 Wikidata。选定后会核对 Wikidata 和公开照片，并用 OpenAlex 匹配 DOI。无查询日志。":"本地文件可直接核对。实时检索需启动 start.cmd 或 sh start.sh。";
async function query(type,q){
 if(!live)throw Error();
 const r=await fetch("/api/"+type+"?q="+encodeURIComponent(q),{headers:{"X-Study":"1"}});
 if(!r.ok)throw Error();return r.json()
}
const notice=t=>$("status").textContent=t;
function reset(){

 $("career")?.remove();$("rank")?.remove();++drawId;busy=false;lookups.clear();show("bio",false);$("list").replaceChildren();notice("");return ++active;
}
async function search(region=null){
 const id=reset(),s=$("name").value.trim();
 if(typeof renderOrigin==="function")renderOrigin(region);
 if(!live){notice("要检索新作者，请先双击同目录的 start.cmd。");return}
 notice("正在读取 DBLP…");
 try{
  const data=region?.line?await query("candidates",String(region.line)):await query("search",s);
  if(active!==id)return;
  notice((data.mode?"本次返回候选 ":"DBLP 前缀匹配 ")+data.total+" 项，取回 "+data.items.length+" 项。"+(data.hints||[]).join(" "));
  showCandidates48(data.items,a=>{
   const el=node("article"),btn=node("button","选择这位作者");
   btn.onclick=async()=>{
    const pos=++active;notice("正在逐条核对署名…");
    try{const r=await query("person",a.pid);if(pos===active&&r.pid===a.pid)openProfile(r,false,region,a)}
    catch{if(pos===active)notice("作者目录暂时不可用或内容不完整。请稍后再试。")}
   };
   el.append(node("h2",a.name),node("p",a.affiliation||"暂无公开机构标注"),link("https://dblp.org/pid/"+a.pid,"DBLP　"+a.pid),document.createTextNode("　"),btn);
   if(a.via&&a.source)el.append(node("br"),link(a.source,a.via+" ↗"));
   showIdentity48(a,el);return el
  })
 }catch{if(active===id)notice("作者检索未完成。请检查网络或输入完整英文署名。")}
}
$("search").onsubmit=e=>{e.preventDefault();search()};
$("demo").onclick=()=>openProfile(window.sample,true);
function openProfile(data,demo,region=null,comparison=null){
 reset();person=data;person.demo=demo;
 person.directory=directory48(region,comparison,data.pid);
 show("bio",true);renderOrigin(person.directory?region:null);initDesk(data);init49(data,demo);
 profile48(data,demo,active,region);
 const panel=$("about");
 panel.replaceChildren(node("small",demo?"虚构示例　／　仅供操作演示":(data.source||"DBLP")+"　／　实时书目"+(data.partial?" · 部分记录":"")),node("h2",data.name),demo?node("b","合成书目"):link("https://dblp.org/pid/"+data.pid,data.pid));
 if(data.aliases.length)panel.append(node("p","其他署名　"+data.aliases.join(" · ")));
 panel.append(node("p","公开机构标注　"+(data.affiliations.join(" · ")||"暂无")+"　（仅为书目标注）"));
 enrich(data,demo,active);
 panel.append(node("p",data.total+" 条目录记录　·　"+data.works.length+" 条署名著作　·　"+data.works.filter(w=>w.doi).length+" 条含 DOI　·　排除 "+data.excluded+" 条编者等记录　·　"+data.unassigned+" 条归属待核","pill"));
 const countLinks=data.works.filter(w=>paperURL(w)).length;
 if(!demo)panel.append(node("p","已匹配论文入口 "+countLinks+" / "+data.works.length+"　·　明确标有 PDF 的记录 "+data.works.filter(w=>w.pdf_url).length+"。出版方可能要求订阅。","caption"));
 $("filter").value="";filterWorks();panel.scrollIntoView({block:"start"})
}
function paperURL(w){
 return w.paper_url||(w.doi?"https://doi.org/"+encodeURI(w.doi):"")
}
function filterWorks(){
 const q=$("filter").value.trim().toLowerCase();
 selection=person.works.filter(w=>accept49(w,person)&&[w.title,w.venue,w.year,w.doi].join(" ").toLowerCase().includes(q));
 page=0;draw()
}
$("filter").oninput=filterWorks;
$("prev").onclick=()=>{if(page>0){page--;draw()}};
$("next").onclick=()=>{if((page+1)*5<selection.length){page++;draw()}};
function draw(){
 const token=++drawId;
 const start=page*5,current=selection.slice(start,start+5),targets=[];
 $("range").textContent=selection.length?(start+1)+"–"+(start+current.length)+" / "+selection.length:"没有匹配条目";
 $("prev").disabled=!page;$("next").disabled=start+5>=selection.length;
 $("works").replaceChildren();refreshDesk();person.render49.clear();
 for(const w of current){
  const el=node("article"),line=node("div"),output=node("div");
  const uri=paperURL(w),heading=node("h2");
  heading.append(uri?link(uri,w.title):document.createTextNode(w.title));
  el.append(node("small",[w.year,w.venue||w.kind].join("　·　")),heading);bind49(w,el,person);el.append(line,output);
  if(w.pdf_url)line.append(link(w.pdf_url,"PDF ↗"));
  if(!person.demo&&!uri)line.append(node("span","未匹配原文入口　","caption"));
  if(!person.demo)line.append(link("https://dblp.org/rec/"+encodeURI(w.key),"DBLP 书目 ↗"));
  if(w.doi){
   line.append(link("https://doi.org/"+encodeURI(w.doi),w.doi+" ↗"));
   const d=lookups.get(w.doi);
   if(!d||d.state==="error")targets.push({doi:w.doi,output});
   if(d?.state==="found"){
    for(const ev of d.items){
     const pp=node("p",(ev.direction==="updated-by"?"本条被更新":"本条更新了另一作品")+" · "+({retraction:"撤稿",correction:"更正",erratum:"勘误",withdrawal:"撤回",reinstatement:"恢复",expression_of_concern:"关注声明"}[ev.type]||ev.type)+" · "+ev.date+" · "+ev.source+"　","caption");
     pp.append(ev.doi?link("https://doi.org/"+encodeURI(ev.doi),ev.doi):document.createTextNode("暂无公告 DOI"));output.append(pp)
    }
   }else if(d?.state==="none")output.append(node("p","本次未查到更新关联。","caption"));
   else if(d)output.append(node("p",d.reason==="not-indexed"?"Crossref 未收录此 DOI。":"查询未完成，请稍后重试。","caption"));
  }else if(!person.demo)output.append(node("span","未列出 DOI","pill"));

  if(w.doi&&live){
   const check=node("button","按 DOI 查原文","entry44");
   check.onclick=()=>openPaper(w.doi);el.append(check);
  }
  if(live&&!person.demo&&w.doi)el.append(byline(person.pid,w.doi));
  el.append(reviewDesk(w,person));$("works").append(el)
 }
 view49(current,person);
 $("audit").disabled=!live||!targets.length||busy;
 $("audit").textContent=busy?"正在核对…":"核对本页 DOI";
 $("batch").textContent=person.demo?"虚构书目不查询 DOI。":(live?("本页已读取 "+new Set(current.filter(w=>lookups.has(w.doi)&&lookups.get(w.doi).state!=="error").map(w=>w.doi)).size+" 个 DOI，累计读取  "+[...lookups.values()].filter(d=>d.state!=="error").length+" 个 DOI。"):"实时查询需用 start.cmd 打开。")+"Crossref 的更正等记录可能不全，点击原始公告核实范围和时间。";
 $("audit").onclick=async()=>{
  if(busy||!live)return;
  busy=true;$("audit").disabled=true;$("audit").textContent="正在核对…";
  const owner=active;
  for(const t of targets){
   if(token!==drawId)break;
   t.output.textContent="查询出版记录…";
   const r=await query("doi",t.doi).catch(()=>({state:"error"}));
   if(owner!==active)return;
   lookups.set(t.doi,r);
   await new Promise(resolve=>setTimeout(resolve,550));
  }
  if(owner===active){busy=false;draw()}
 }
}

function saveNote(name,lines){
 const b=new Blob(["\uFEFF"+lines.join("\n")],{type:"text/plain;charset=utf-8"});
 const a=document.createElement("a");a.download=name+".txt";a.href=URL.createObjectURL(b);a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
