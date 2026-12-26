"use strict";
function attachSignals(host,ranking,owner,setLoading){
 const section=node("article"),check=node("button","一键核对代表作的出版记录","go");
 const result=node("div"),summary=node("p",live?"按"+ranking.mode+"核对上方 "+ranking.items.length+" 篇的公开更新公告。":"离线示例。请用 start.cmd 开启出版记录查询。","caption");
 summary.setAttribute("role","status");
 check.disabled=!live;
 section.append(check,summary,result);
 host.append(section);
 check.onclick=async()=>{
  if(owner!==active||!section.isConnected||check.disabled||busy)return;
  check.disabled=true;busy=true;setLoading(true);draw();
  const notes=[],failed=[];
  let clear=0,n=0;
  result.replaceChildren();
  try{
   for(const work of ranking.items){
    if(owner!==active)return;
    summary.textContent="读取 Crossref　"+(n+1)+" / "+ranking.items.length;
    const d=await query("doi",work.doi).catch(()=>({state:"error",reason:"network"}));
    if(owner!==active)return;
    lookups.set(work.doi,d);n++;
    const row={doi:work.doi,title:work.title,state:d.state,records:d.items||[],reason:d.reason||""};
    if(d.state==="found")notes.push(row);
    else if(d.state==="error")failed.push(row);
    else clear++;
    if(n<ranking.items.length)await new Promise(done=>setTimeout(done,520))
   }
   summary.textContent=ranking.mode+"　·　已查 "+n+" 篇　·　有关联 "+notes.length+" 篇　·　未见关联 "+clear+" 篇　·　未能核对 "+failed.length+" 篇。仅反映当前 Crossref 元数据，未覆盖的更正需查出版方。";
   for(const it of [...notes,...failed]){
    const line=node("p");line.append(link("https://doi.org/"+encodeURI(it.doi),it.title));
    if(it.state==="error")line.append(document.createTextNode(it.reason==="not-indexed"?"　未收录 DOI":"　未完成"));
    for(const ev of it.records){
     line.append(node("br"),document.createTextNode((ev.direction==="updated-by"?"本条被更新":"本条更新另一作品")+" · "+ev.type+" · "+ev.date+"　"));
     if(ev.doi)line.append(link("https://doi.org/"+encodeURI(ev.doi),ev.doi))
    }
    result.append(line)
   }
   const download=node("button","保存本次查询明细");
   const rows=ranking.items.map(w=>({...w,update:lookups.get(w.doi)}));
   const stamp=new Date().toISOString();
   download.onclick=()=>saveNote("publication-events",[summary.textContent,stamp,ranking.coverage,ranking.reason,JSON.stringify(rows,null,2)]);
   result.append(download)
  }finally{if(owner===active){busy=false;check.disabled=false;setLoading(false);draw()}}
 }
}
