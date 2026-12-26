"use strict";
function location47(r){
 return r.country==="中国"&&r.province?.startsWith("中国")?r.province:[r.country,r.province].filter(Boolean).join(" · ")
}
function renderOrigin(r){
 const panel=$("selectedRegion");panel.replaceChildren();panel.hidden=!r;
 if(!r)return;
 panel.append(node("small","地区目录候选　/　"+location47(r)),node("h2",r.name),node("p",(r.zh||r.institution)+"　·　"+(r.kind||"CSRankings 目录")+"。核实履历和作品后再确认同一人。"));
 if(r.source)panel.append(external46(r.source,"查看来源 ↗"));
 if(r.orcid)panel.append("　",link("https://orcid.org/"+r.orcid,"目录 ORCID "+r.orcid+" ↗"));
 const back=node("button","返回地区列表","entry44");back.onclick=()=>{$("territory").scrollIntoView({block:"start"})};panel.append(back)
}
function external46(href,caption){
 const a=link(href,caption);
 if(/^http:\/\/[^/]/.test(href)){a.href=href;a.target="_blank";a.rel="noreferrer"}
 return a
}
(()=>{
 let mode="global",page=0,ticket=0,loaded=false,regions=null;
 const sel=id=>$(id+"46");
 function selectMode(on){
  show("authorIntro",true);show("reader56",!on);
  if(location.hash==="#institutions")location.hash=on?"regions":"people";
  show("labs49",false);$("byLab").setAttribute("aria-pressed","false");
  show("territory",on);show("byText",!on);
  $("byName").setAttribute("aria-pressed",String(!on));$("byRegion").setAttribute("aria-pressed",String(on));
  if(!on)renderOrigin(null);
  if(on&&!loaded){loaded=true;load()}
 }
 $("byName").onclick=()=>selectMode(false);$("byRegion").onclick=()=>selectMode(true);
 function setOptions(el,items,initial,blank){
  el.replaceChildren();
  if(blank)el.append(new Option(blank,""));
  for(const [key,label] of items)el.append(new Option(label,key));
  if(items.some(([k])=>k===initial)||!initial&&blank)el.value=initial
 }
 function list(obj){return Object.entries(obj).sort((a,b)=>a[0].localeCompare(b[0],"zh-CN")).map(([k,v])=>[k,k+(v?" · "+v:"")])}
 async function choose(x){
  if(!live)return;
  if(!x.pid){
   $("name").value=x.name;
   const next=search(x);$("selectedRegion").scrollIntoView({block:"start"});await next;return
  }
  const n=reset();renderOrigin(x);notice("正在按 DBLP 标识读取作品…");$("selectedRegion").scrollIntoView({block:"start"});
  try{
   const v=await query("person",x.pid);
   if(n===active&&v.pid===x.pid)openProfile(v,false,x)
  }catch{if(n===active)notice("目录暂不可用。可直接打开 DBLP 档案。")}
 }
 function render(items,total){
  const cards=sel("roster");cards.replaceChildren();
  for(const x of items){
   const el=node("article"),start=node("button",x.pid?"查看履历和论文":"核对作者候选","entry44");
   el.append(node("small",location47(x)),node("h3",x.name),node("p",[x.zh,x.institution].filter(Boolean).join(" · "),"caption"));
   if(x.aliases?.length)el.append(node("p",x.aliases.slice(0,4).join(" · "),"caption"));
   const links=node("div","","row");
   if(x.source)links.append(external46(x.source,x.kind||"主页 ↗"));
   if(x.orcid)links.append(link("https://orcid.org/"+x.orcid,"ORCID ↗"));
   if(x.location_source)links.append(external46(x.location_source,"机构 ↗"));
   if(x.pid&&x.kind!=="DBLP 机构标注")links.append(link("https://dblp.org/pid/"+x.pid,"DBLP ↗"));
   start.onclick=()=>choose(x);el.append(links,start);cards.append(el)
  }
  show("paging46",total>16);sel("back").disabled=page===0;sel("more").disabled=(page+1)*16>=total;
  sel("bounds").textContent=(page*16+1)+" – "+Math.min((page+1)*16,total)+" / "+total
 }
 const quick=Array.from($("quick47").querySelectorAll("button"));
 function syncPlaces(){
  const china=sel("country").value==="中国";
  show("quick47",china);show("provinceLabel",china);
  for(const b of quick){
   b.disabled=!Array.from(sel("province").options).some(o=>o.value===b.dataset.area);
   b.setAttribute("aria-pressed",String(china&&b.dataset.area===sel("province").value))
  }
 }
 for(const b of quick)b.onclick=()=>{
  if(b.disabled)return;
  sel("province").value=b.dataset.area;sel("school").selectedIndex=0;sel("q").value="";
  page=0;load()
 };
 async function load(){
  const n=++ticket,cn=sel("country").value,pr=cn==="中国"?sel("province").value:"",sch=sel("school").value,term=sel("q").value.trim();
  const msg=$("locMsg"),credit=sel("credit");credit.replaceChildren();
  msg.textContent=mode==="global"?"正在读取 CSRankings 原始目录，首次需联网…":"正在读取机构与署名…";
  for(const key of ["global","live"])sel(key).setAttribute("aria-pressed",String(mode===key));
  render([],0);syncPlaces();
  sel("school").parentElement.hidden=mode==="live";
  sel("q").placeholder=mode==="live"?"学校中英文关键词，可不填":"学校中文名、英文名或论文署名";
  try{
   if(mode==="live"){
    regions??=await query("places","all");if(n!==ticket)return;
    const country=regions[cn]?cn:"中国";
    setOptions(sel("country"),Object.keys(regions).map(x=>[x,x]),country);
    show("provinceLabel",country==="中国");
    setOptions(sel("province"),regions[country].map(x=>[x,x]),pr,"全部");
    syncPlaces();
    const r=await query("region",[country,sel("province").value,term].join("|"));if(n!==ticket)return;
    msg.textContent=r.note;render(r.items,r.items.length);return
   }
   const r=await query("faculty",JSON.stringify([cn,pr,sch,term,page]));
   if(n!==ticket)return;
   setOptions(sel("country"),list(r.countries),cn,"全部国家与地区");
   setOptions(sel("province"),list(r.provinces),pr,"全部省级地区");
   setOptions(sel("school"),Object.entries(r.schools).map(([k,v])=>[k,v?v+" · "+k:k]).sort((a,b)=>a[1].localeCompare(b[1],"zh-CN")),sch,"全部机构");
   syncPlaces();
   msg.textContent="匹配 "+r.total.toLocaleString("zh-CN")+" 条　／　目录 "+r.rows.toLocaleString("zh-CN")+" 条署名"+(r.total?"":"。试试其他关键词或数据源。");
   render(r.items,r.total);
   if(mode==="global")credit.append(link(r.source,"CSRankings 原始目录 ↗")," · Emery Berger 等 · ",link("https://creativecommons.org/licenses/by-nc-nd/4.0/","CC BY-NC-ND 4.0"),"。本机按机构筛选。核对候选时使用公开署名与有效 ORCID 查询 DBLP。");

  }catch{if(n===ticket)msg.textContent="目录未能读取，可试用其他目录或姓名检索。"}
 }
 function turn(k){page=k;load();$("locMsg").scrollIntoView({block:"nearest"})}
 for(const key of ["global","live"])sel(key).onclick=()=>{
  mode=key;page=0;sel("school").selectedIndex=0;sel("q").value="";
  if(!sel("country").value){sel("country").value="中国";sel("province").selectedIndex=0}load()
 };
 show("live46",live);sel("global").disabled=!live;
 sel("back").onclick=()=>turn(page-1);sel("more").onclick=()=>turn(page+1);
 sel("country").onchange=()=>{sel("province").selectedIndex=0;sel("school").selectedIndex=0;page=0;load()};
 sel("province").onchange=()=>{sel("school").selectedIndex=0;page=0;load()};
 sel("school").onchange=()=>{page=0;load()};
 sel("term").onsubmit=e=>{e.preventDefault();page=0;load()};
 $("byRegion").disabled=!live;
 if(live&&location.hash==="#regions")selectMode(true)
})();
