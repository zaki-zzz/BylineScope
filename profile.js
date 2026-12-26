"use strict";
function enrich(profile,sampleMode,owner){
 const frame=$("about");
 const extra=node("div","","facts"),works=node("div","","works");
 frame.after(extra);$("history48").after(works);extra.id="career";works.id="rank";
 function putBio(bio){
  if(owner!==active)return;
  profile.publicBio=bio;
  if(!bio?.entity){extra.replaceChildren(node("p",bio?.state==="unknown"?"未找到双向匹配的 Wikidata 档案。可另查 ORCID 履历。":"职业履历服务暂时不可用。","caption"));return}
  extra.replaceChildren();
  const block=node("div"),pic=bio.photo;
  if(pic){
   const card=node("figure"),img=node("img");
   img.alt=profile.name;img.referrerPolicy="no-referrer";img.onerror=()=>card.hidden=true;img.src=pic.url;
   const cap=node("figcaption");cap.append(link(pic.source,pic.credit),document.createTextNode(" · "),link(pic.license_url,pic.license));
   card.append(img,cap);extra.append(card)
  }
  block.append(node("small","公开履历　/　"),link(bio.entity,"Wikidata ↗"));
  for(const it of bio.items.filter(x=>x.kind!=="award")){
   const ln=node("p");ln.append(node("b",it.kind==="education"?"教育　":"任职　"),link(it.source,it.name+"　"+it.year));block.append(ln)
  }
  const awards=bio.items.filter(x=>x.kind==="award");
  if(awards.length){
   const list=node("details");list.append(node("summary","荣誉与奖项　"+awards.length));
   for(const it of awards){
    const ln=node("p");ln.append(link(it.source,[it.year,it.name].join("　")));list.append(ln)
   }
   block.append(list)
  }
  block.append(node("p","仅列有来源的公开条目。起止时间缺项留空，机构记录不代表现职。","caption"));extra.append(block)
 }
 function putRank(r){
  if(owner!==active)return;
  works.replaceChildren(node("h2","代表作候选"));
  if(!r||r.state==="error"){
   works.append(node("p","引用数据查询未完成。可以直接浏览下方署名著作。","caption"));return
  }
  const coverage=r.checked+"　·　OpenAlex　·　"+r.total+" 个不同 DOI，"+(r.truncated?"抽样查询 ":"查询 ")+r.attempted+" 个，匹配 "+r.matched+" 个。";
  works.append(node("p",coverage+"引用次数受学科和发表时间影响，不能单独衡量质量。","caption"));
  if(!r.items.length){works.append(node("p","暂无可排序的引用数据。可以直接浏览下方署名著作。","caption"));return}
  const controls=node("div"),data=node("div"),views=new Map();
  const totals=node("button","累计被引"),rates=node("button","年均被引");
  controls.setAttribute("role","group");controls.setAttribute("aria-label","代表作排序");
  controls.append(totals,document.createTextNode("　"),rates);works.append(controls,data);
  function switchMode(annual){
   if(owner!==active||totals.disabled)return;
   for(const b of [totals,rates]){
    const selected=b===(annual?rates:totals);
    b.classList.toggle("go",selected);b.setAttribute("aria-pressed",String(selected))
   }
   if(views.has(annual)){data.replaceChildren(views.get(annual));return}
   const panel=node("div"),items=annual?(r.annual||[]):r.items,mode=annual?rates.textContent:totals.textContent;
   const reason=annual
    ?"从发表年到 "+r.checked.slice(0,4)+" 年，首尾均计入。累计被引 ÷ 日历年数，按未舍入值排序。"+r.matched+" 篇中有 "+(r.eligible??0)+" 篇可计算，排除年份缺失、冲突或无效的记录。"
    :"按累计被引排序，较早发表的论文有更长的引用积累时间。";
   const info=node("p",reason+"显示 "+items.length+" 篇。","caption");
   info.setAttribute("role","status");panel.append(info);
   views.set(annual,panel);data.replaceChildren(panel);
   if(!items.length)return;
   items.forEach((w,i)=>{
    const line=node("div","","rankline"),title=node("button",w.title,"title");
    title.onclick=()=>{$("filter").value=w.doi;filterWorks();$("works").scrollIntoView({block:"center"})};
    const count=w.citations.toLocaleString("zh-CN");
    const metric=link(w.source,annual?(w.citations/w.years).toFixed(2)+" / 年 ↗":count+" 次 ↗");
    if(annual)metric.append(node("br"),node("div",count+" ÷ "+w.years,"caption"));
    const titleGroup=node("div","","workTitle");titleGroup.append(title,link(paperURL(profile.works.find(a=>a.doi===w.doi)||w),"论文 ↗"));
    line.append(node("code",String(i+1).padStart(2,"0")),titleGroup,node("span",w.year||"—"),metric);
    panel.append(line)
   });
   panel.append(node("p","点「论文」打开原文入口，点标题定位书目，点次数查看引用来源。","caption"));
   attachSignals(panel,{items,mode,coverage,reason},owner,loading=>{
    totals.disabled=rates.disabled=loading
   })
  }
  totals.onclick=()=>switchMode(false);rates.onclick=()=>switchMode(true);
  switchMode(false)
 }
 if(sampleMode){extra.remove();works.remove()}
 else{
  extra.textContent="核对职业档案与图片署名…";works.textContent="按 DOI 匹配公开引用记录…";
  query("career",profile.pid).then(putBio).catch(()=>putBio(null));
  query("influence",profile.pid).then(putRank).catch(()=>putRank(null));
 }
}
