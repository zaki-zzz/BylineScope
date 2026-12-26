"use strict";
function byline(pid,doi){
 const box=node("div","","id45"),b=node("button","核对署名与 ORCID","entry44"),out=node("div");
 box.append(b,out);
 const status={aligned:"作品署名标识相符",ambiguous:"多个署名位置待区分",conflict:"跨库标识不一致，待核对",partial:"只取得部分来源",unconfirmed:"身份尚未确认"};
 const basis={exact:"姓名一致",initials:"缩写相似",reversed:"姓名顺序有差异",orcid:"作品标识相符",profile:"作者档案线索",position:"相同序位",unknown:"原始署名"};
 function ids(values){
  const group=node("span");
  if(!values.length)group.textContent="未列出";
  for(const id of values)group.append(link("https://orcid.org/"+id,id)," ");
  return group
 }
 b.onclick=async()=>{
  b.disabled=true;out.replaceChildren(node("p","正在核对 DBLP、Crossref、OpenAlex 署名位置…","caption"));
  try{
   const d=await query("byline",pid+"|"+doi);
   if(!box.isConnected)return;
   const db=d.dblp;
   out.replaceChildren(node("h3",status[d.state]),node("p","档案与作品的标识分开列出。姓名、顺序和缩写只用来筛选候选。","caption"));
   const base=node("p");
   base.append(link(db.url,"DBLP 作者"),"　"+(db.name||pid)+"　·　"+(db.listed===true?"列有此 DOI":db.listed===false?"未列出此 DOI":"未取得完整记录"),"　·　档案 ORCID ",ids(db.orcids));
   out.append(base);
   for(const [title,src] of [["Crossref",d.crossref],["OpenAlex",d.openalex]]){
    const block=node("div","","source45");
    block.append(link(src.url,title+" ↗"),src.state==="ok"?"　返回 "+src.total+" 个署名":"　未取得完整记录");
    if(src.state==="ok"&&!src.items.length)block.append(node("p","未找到可与此作者对应的候选。"));
    for(const row of src.items){
     const p=node("p");
     p.append(node("b","第 "+row.position+" 位　"+(row.name||"未列署名")),"　"+(basis[row.match]||"候选"),node("br"),"作品署名 ORCID ",ids(row.raw_orcid?[row.raw_orcid]:[]));
     if(title==="OpenAlex")p.append(node("br"),link(row.profile_url,row.profile_name||"作者档案"),"　档案 ORCID ",ids(row.profile_orcid?[row.profile_orcid]:[]));
     if(row.conflict)p.append(node("span","　跨库差异待核","warn45"));
     block.append(p)
    }
    if(src.truncated)block.append(node("p","候选已截取，请查原始记录。","caption"));
    out.append(block)
   }
   const exportBtn=node("button","保存来源与署名记录");
   exportBtn.onclick=()=>saveNote("byline-check",["作品署名核对 / Byline sources",doi,d.checked,status[d.state],"档案标识与作品署名分列 / Work identifiers and author profiles are separate.",JSON.stringify(d,null,2)]);
   out.append(exportBtn);
   b.textContent="重新核对署名"
  }catch{out.replaceChildren(node("p","查不到完整记录，请稍后重试或打开出版页核对署名。"))}
  finally{b.disabled=false}
 };
 return box
}
