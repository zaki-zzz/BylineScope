"use strict";
(()=>{
 const root=$("labs49"),toggle=$("byLab");
 const kinds=["education","government","facility","company","nonprofit","healthcare","archive","funder","other"];
 const special={TW:"中国台湾",HK:"中国香港",MO:"中国澳门"};
 const language=new Intl.DisplayNames(["zh-CN"],{type:"region"});
 const label=code=>special[code]||language.of(code)||code;
 const t=BylineCopy.text;
 const country=node("select"),kind=node("select"),field=node("input"),form=node("form","","labsform49");
 const result=node("div","","labresults49"),people=node("div","","labresults49"),feedback=node("p","","caption"),explain=node("p","","caption");
 let owner=0,cursor=0,personToken=0;
 const codes="CN US GB CA FR DE JP SG KR AU CH IN AT BE BR DK ES FI IL IT NL NO SE AE AR BD BG CL CO CZ EE EG GR HU ID IE IR IS KE LT LU LV MA MX MY NG NZ PE PH PK PL PT QA RO RS RU SA SI SK TH TR UA UY VN ZA".split(" ");
 for(const code of ["",...codes,"TW","HK","MO"])country.add(new Option("",code));
 for(const code of ["",...kinds])kind.add(new Option("",code));
 field.maxLength=100;
 const submit=node("button","","go");submit.type="submit";
 form.append(field,country,kind,submit);
 const presets=node("div","","ops49");
 const sites=[["FAIR","Meta Platforms","https://ai.meta.com/research/"],["DeepMind","DeepMind","https://deepmind.google/"],
  ["MSR","Microsoft Research","https://www.microsoft.com/en-us/research/"],["Inria","Inria","https://www.inria.fr/en"],
  ["马普信息所","Max Planck Institute for Informatics","https://www.mpi-inf.mpg.de/"]];
 const pagebar=node("div","","ops49"),prev=do46("上一页",()=>load(cursor-1)),next=do46("下一页",()=>load(cursor+1)),count=node("span");
 pagebar.append(prev,count,next);pagebar.hidden=true;
 function normalize(x){
  return {...x,country:x.country==="CN"||special[x.country]?"中国":label(x.country),province:special[x.country]||x.province||""}
 }
 async function find(x){
  const ticket=++personToken;
  people.replaceChildren();explain.textContent="正在读取 "+x.name+" 的 DBLP 机构关联…";explain.scrollIntoView({block:"start"});
  try{
   const d=await query("lab-authors",x.id);if(ticket!==personToken)return;
   explain.textContent=x.name+"　·　"+d.items.length+" 条　"+d.note;
   for(const raw of d.items){
    const person=normalize(raw),card=node("article");
    card.append(node("small",location47(person)),node("h3",person.name),node("p",person.affiliation||person.institution,"caption"),
     link(person.source,t("DBLP 档案 ↗","DBLP profile ↗")),"　");
    if(person.paper_url)card.append(link(person.paper_url,t("关联论文 ↗","Related paper ↗")));
    card.append(do46("查看履历和论文",async()=>{
     const tick=reset();notice("按 DBLP 编号查找中…");
     try{
      const p=await query("person",person.pid);
      if(tick===active&&person.pid===p.pid)openProfile(p,false,person)
     }catch{if(tick===active)notice("暂时无法读取书目，请稍后再试。")}
    },"entry44"));people.append(card)
   }
  }catch{if(ticket===personToken)explain.textContent="作者关联查询未完成，请稍后再试。"}
 }
 async function load(page){
  const tick=++owner;personToken++;cursor=page;
  result.replaceChildren();people.replaceChildren();explain.textContent="";pagebar.hidden=true;
  feedback.textContent="正在查 ROR 和 DBLP…";
  try{
   const d=await query("labs",JSON.stringify([field.value.trim(),country.value,kind.value,page]));
   if(tick!==owner)return;
   feedback.textContent=d.total+" 条检索结果　·　"+d.note;
   for(const raw of d.items){
    const x=normalize(raw),card=node("article"),top=node("small",[location47(x),x.city].filter(Boolean).join(" · "));
    card.append(top,node("h3",x.name));
    if(x.zh&&x.zh!==x.name)card.append(node("p",x.zh));
    card.append(node("p",x.types.map(s=>atlas.typeLabel(s)).join(" · "),"caption"),link(x.source,t("ROR 机构页 ↗","ROR record ↗")),
      do46(x.linked?"查看关联作者":"查找署名关联",()=>find(x),"entry44"));
    result.append(card)
   }
   count.textContent="第 "+(page+1)+" 页";prev.disabled=!page;next.disabled=(page+1)*20>=d.total||page===499;
   pagebar.hidden=d.total<=20;if(page)feedback.scrollIntoView({block:"start"})
  }catch{if(tick===owner)feedback.textContent="查询失败，请用简短的中英文机构名称重试。"}
 }
 toggle.onclick=()=>{
  show("territory",false);show("byText",false);show("labs49",true);
  for(const b of [$("byName"),$("byRegion"),toggle])b.setAttribute("aria-pressed",String(b===toggle));
  show("reader56",false);show("authorIntro",false);
  reset();renderOrigin(null);atlas.activate();
  if(location.hash!=="#institutions")location.hash="institutions";
 };
 form.onsubmit=e=>{e.preventDefault();load(0)};
 for(const [short,term,url] of sites){
  const wrap=node("div");
  const btn=do46(short,()=>{field.value=term;country.value=kind.value="";load(0)});
  btn.disabled=!live;wrap.append(btn,link(url," 官网 ↗"));presets.append(wrap)
  if(short==="马普信息所")btn.id="mpiPreset";
 }
 submit.disabled=!live;
 feedback.setAttribute("role","status");explain.setAttribute("role","status");
 const online=node("details"),summary=node("summary");
 online.id="liveLabs";
 const help=node("p","","caption");
 online.append(summary,form,presets,help,feedback,result,pagebar);
 root.append(online,explain,people);
 const atlas=mountAtlas57(root,find);
 function translate(){
  const en=document.documentElement.dataset.guide==="en";
  // Keep the submitted registry codes and the current search intact.
  field.placeholder=t("输入研究院、实验室或单位名称","Enter an institute, lab or organization");
  field.setAttribute("aria-label",t("机构关键词","Institution keywords"));
  country.setAttribute("aria-label",t("机构国家或地区","Institution country or region"));
  kind.setAttribute("aria-label",t("机构类型","Institution type"));
  for(const opt of country.options)opt.textContent=opt.value?atlas.countryLabel(opt.value):t("全部国家与地区","All countries and regions");
  for(const opt of kind.options)opt.textContent=opt.value?atlas.typeLabel(opt.value):t("全部机构类型","All institution types");
  submit.textContent=t("查机构","Find institutions");
  for(const a of presets.querySelectorAll("a"))a.textContent=t(" 官网 ↗"," Website ↗");
  $("mpiPreset").textContent=t("马普信息所","MPI Informatics");
  help.textContent=live?t("ROR 按登记机构检索，DBLP 按机构标识查署名。实验室未单独登记时可查母机构。FAIR 快捷入口检索 Meta，归属具体实验室需核对官网。",
   "ROR lists registered organizations. DBLP matches bylines by institution ID. Look up a parent organization for an unlisted lab. The FAIR shortcut searches Meta. Verify lab details on its website."):
   t("启动本机服务可查机构及作者。官网链接可直接打开。","Run the local service to look up institutions and authors. Website links open directly.");
  toggle.textContent=en?"Global institutions":"全球机构与实验室";
  $("byName").textContent=en?"Name search":"姓名检索";
  $("byRegion").textContent=en?"Browse authors by region":"按国家与省份浏览";
  $("standardButton").textContent=en?"Review criteria":"核查标准";
  summary.textContent=en?"Live registry search and lab websites":"联网查 ROR 与实验室官网"
 }
 function route(){
  if(location.hash==="#institutions"&&root.hidden)toggle.click();
  if(!root.hidden&&location.hash==="#people")$("byName").click()
 }
 translate();document.addEventListener("guidechange",translate);
 window.addEventListener("hashchange",route);window.addEventListener("DOMContentLoaded",route)
})();
