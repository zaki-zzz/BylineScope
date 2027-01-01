"use strict";
// Pure comparison, with no DOM, storage or network access.
const CvDiff=(()=>{
 const trim=s=>typeof s==="string"?s.trim():"";
 const normalize=s=>trim(s).normalize("NFKC").toLowerCase().replace(/[\u200B-\u200D\uFEFF]/gu,"");
 const canonical=s=>normalize(s).replace(/[\p{Pd}“”‘’"'.,:;!?\s，、。！？：；·《》()[\]{}]/gu," ").trim();
 const identifiers=typeof module==="undefined"?CitationDoi:require("./cite_map.js").CitationDoi;
 const doiPattern=/\b10\.\d{4,9}(?:\/|%2f)/i;
 function doiKey(value){
  const {tokens,tail}=identifiers.scan(trim(value),true);
  return tokens.length===1&&!tail.trim()?tokens[0].doi:""
 }
 const unique=xs=>[...new Set(xs)];
 const allowedLink=value=>/^https:\/\/(?:dblp\.org|(?:dx\.)?doi\.org|www\.ebi\.ac\.uk|openalex\.org|arxiv\.org)\/[^\s\\]*$/i.test(trim(value))?trim(value):"";
 const outline=/^(?:[\[【]\s*\d{1,4}\s*[\]】]|[（(]\d{1,4}[)）]|[0-9]{1,3}[.)、]\s*|[•●▪◆·]\s*|[-*]\s+)/u;
 const heading=/^(?:selected\s+)?(?:peer[- ]reviewed\s+)?(?:publications?|papers?|journal articles|conference papers|代表性?论文|发表论文|论文列表|学术论文|科研论文|研究成果|论文发表|论文及著作|代表作)\s*[:：]?$/iu;
 const nextHeading=/^(?:education|work experience|teaching|awards?(?: and honors)?|professional service|patents?|projects?|skills|references|个人信息|教育经历|教育背景|工作经历|联系方式|科研项目|专利|获奖情况|奖项|社会服务|教学经历|个人技能|参考文献)\s*[:：]?$/iu;
 function entries(text){
  if(!trim(text)||text.length>200000)throw Error("请提供 1 至 200,000 字符的论文清单。");
  let rows=[],page=null;
  const lines=text.replace(/\r/g,"").split("\n");
  const sections=lines.some(s=>heading.test(s.trim()));
  let inside=!sections;
  for(const [index,value] of lines.entries()){
   const s=value.trim(),m=s.match(/^---\s*PDF\s+(\d+)\s*---$/);
   if(m){page=Number(m[1]);continue}
   if(heading.test(s)){inside=true;continue}
   if(nextHeading.test(s)){if(sections)inside=false;continue}
   if(!inside||!s)continue;
   const prev=rows.at(-1),marker=outline.test(s)&&!/^10\.\d{4,9}(?:\/|%2f)/i.test(s);
   const doiOnly=/^(?:doi\s*[:：]|https?:\/\/(?:dx\.)?doi\.org\/)/i.test(s);
   if(prev&&!marker&&prev.page===page&&(
      (prev.last===index&&identifiers.continues(prev.raw,s))||
      (doiOnly&&!prev.raw.match(doiPattern)&&prev.raw.length>=8)||
      (prev.numbered&&/^\s{2,}/.test(value)&&!prev.raw.match(doiPattern)&&!/^10\.\d{4,9}(?:\/|%2f)/i.test(s)))){
    prev.raw+="\n"+s;prev.last=index+1
   }else rows.push({line:index+1,last:index+1,page,raw:s,numbered:marker});
   if(rows.length>300)throw Error("超过 300 条，请分批对账，或先删除非论文文字。");
   if(rows.at(-1).raw.length>2500)throw Error("单条超过 2500 字符，请按论文分行。")
  }
  if(!rows.length)throw Error("没有识别到论文，请单独粘贴论文条目。");
  return rows
 }

 function selectWork(w,synthetic){
  if(!w||!trim(w.title)||w.title.length>2048)throw Error("书目中有标题缺失或过长的条目。");
  const b=w.byline||{},pos=b.position,valid=Number.isInteger(pos)&&pos>0&&Number.isInteger(b.count)&&pos<=b.count;
  const evidence=Array.isArray(b.evidence)?b.evidence:[];
  const flags=evidence.filter(e=>e?.target===true&&valid&&e.position===pos&&e.coverage==="ok"&&
   ["cofirst","equal","corresponding","cocorresponding"].includes(e.kind)&&
   (!b.correspondenceDiffers||!e.kind.includes("corresponding"))).map(e=>({
    role:e.kind,source:allowedLink(e.source),origin:trim(e.origin).slice(0,60),basis:trim(e.basis).slice(0,280)
   }));
  const inbound=(b.updates?.state==="found"&&Array.isArray(b.updates.items)?b.updates.items:[])
   .filter(e=>e?.direction==="updated-by").map(e=>({type:trim(e.type).slice(0,100),doi:identifiers.key(e.doi),date:trim(e.date).slice(0,40)}));
  const title=trim(w.title);
  return {title,doi:identifiers.key(w.doi),venue:trim(w.venue).slice(0,250),year:String(w.year??"").slice(0,8),
   track:["Main","Workshop","Findings","Demo","预印本"].includes(b.track)?b.track:null,position:valid?pos:null,
   count:valid?b.count:null,flags,inbound,noticeState:trim(b.updates?.state)||"not_checked",
   alphabetical:!!b.alpha,correspondenceDiffers:!!b.correspondenceDiffers,
   source:synthetic?"":allowedLink(w.dblp)||allowedLink(w.paper)}
 }
 function prepare(doc){
  if(!doc||doc.schema!=="works/1"||!Array.isArray(doc.works)||!doc.works.length||doc.works.length>12000||
     !trim(doc.profile)||!trim(doc.pid))throw Error("请选择 BylineScope 导出的论文 JSON，含 1 至 12,000 条作品。");
  const synthetic=doc.source==="synthetic";
  return {profile:trim(doc.profile).slice(0,200),pid:trim(doc.pid).slice(0,170),exported:trim(doc.exported_at).slice(0,40),
   synthetic,partial:doc.partial===true,works:doc.works.map(w=>selectWork(w,synthetic))}
 }
 function claims(text){
  let s=normalize(text).replace(/[\u2010-\u2015]/g,"-");
  if(/并非|不属|不是|非(?:一作|第|共同|通讯|主会)|未(?:标|列|声明)|\b(?:not|neither|except|non|without)\b|[?？]/.test(s))
   return {unclear:true,roles:[],positions:[],tracks:[]};
  const roles=[];
  s=s.replace(/(?:共同|并列|共)(?:第一作者|一作|一(?![二三]))|\b(?:co[- ]?first|joint first|shared first)(?: authors?)?\b/g,()=>{roles.push("cofirst");return " "});
  if(/通[讯信](?:作者)?|\b(?:co[- ]?)?corresponding author\b/.test(s))roles.push("corresponding");
  const pos=[];
  for(const m of s.matchAll(/(?<![零〇一二三四五六七八九十百千\d])第?\s*([一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九]|\d{1,3})\s*(?:作者|作(?!品))|\b(first|second|third|fourth|fifth|\d+(?:st|nd|rd|th)) author\b/g)){
   const val=m[1]||m[2];
   const digit=n=>" 一二三四五六七八九".indexOf(n);
   const [ten,unit]=val.split("十");
   const n=Number.parseInt(val)||(unit===undefined?digit(val):(ten?digit(ten):1)*10+digit(unit));
   const rank=n>0?n:["","first","second","third","fourth","fifth"].indexOf(val);
   if(rank>0)pos.push(rank)
  }
  const tracks=[];
  if(/\bmain (?:track|conference)\b|主会(?:议)?|主轨/.test(s))tracks.push("Main");
  if(/\bfindings\b/.test(s))tracks.push("Findings");
  if(/\bworkshops?\b|研讨会/.test(s))tracks.push("Workshop");
  if(/\bdemos?\b|\bdemonstrations?\b|演示轨/.test(s))tracks.push("Demo");
  if(/\bpreprint\b|预印本/.test(s))tracks.push("预印本");
  return {roles:unique(roles),positions:unique(pos),tracks:unique(tracks)}
 }

 function fields(claim,w){
  const checks=[];
  const add=(field,stated,listed,state,note="")=>checks.push({field,stated,listed,state,note});
  const flags=w.flags.map(e=>e.role);
  if(claim.unclear)add("语境","","","unknown","可能含有否定或疑问，请直接核对原文。");
  if(claim.positions.length>1)add("署名顺序",claim.positions.join(" / "),w.position,"unknown","多处标注，需确认对应作者。");
  if(claim.positions.length===1){
   const rank=claim.positions[0],cofirst=rank===1&&w.position>1&&flags.includes("cofirst");
   const state=rank===w.position?"match":!w.position?"unknown":cofirst?"context":"different";
   add("署名顺序",rank,w.position,state,cofirst?"排位靠后，但本人有明确共同一作标注。":w.alphabetical?"该会议常见字母序，请核对署名惯例。":"")
  }
  for(const role of claim.roles){
   const listed=flags.includes(role)||role==="corresponding"&&flags.includes("cocorresponding");
   const note=listed?"":role==="cofirst"&&flags.includes("equal")?"同等贡献不能直接换算成共同一作。":
    role==="corresponding"&&w.correspondenceDiffers?"通讯标注来源不一致。":"所选书目缺少明确的本人贡献标注。";
   add(role==="cofirst"?"共同一作":"通讯作者","有",listed?"明确标注":null,listed?"match":"unknown",note)
  }
  if(claim.tracks.length>1)add("会议类别",claim.tracks.join(" / "),w.track,"unknown","多种类别，请核对版本。");
  if(claim.tracks.length===1){
   const stated=claim.tracks[0];
   add("会议类别",stated,w.track,!w.track?"unknown":stated===w.track?"match":
    [stated,w.track].includes("预印本")?"context":"different")
  }
  if(w.inbound.length)add("收到出版更新","",w.inbound.map(e=>e.type).join(" / "),"context","查看通知及后续变更。书目主记录可能尚未同步。");
  return checks
 }
 function compare(text,catalog){
  const rows=entries(text),prefixes=new Map(),dois=new Map();
  const add=(map,k,i)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(i)};
  const titles=catalog.works.map((w,i)=>{
   const title=canonical(w.title);
   if(title.length>=5)add(prefixes,title.slice(0,5),i);
   if(w.doi)add(dois,w.doi,i);
   return title
  });
  const results=rows.map(row=>{
   const raw=normalize(row.raw);
   const {tokens,tail}=identifiers.scan(row.raw,true);
   const ids=unique(tokens.map(t=>t.doi).filter(Boolean));
   const phrase=canonical(tail.replace(outline,""));
   const starts=new Set(),full=[],similar=[];
   for(let j=0;j+5<=phrase.length;j++){
    const part=phrase.slice(j,j+5);
    if(!starts.has(part))starts.add(part);else continue;
    for(const i of prefixes.get(part)||[]){
     const key=titles[i];
     if((" "+phrase+" ").includes(" "+key+" "))full.push(i);
     else if(key.length>=14&&phrase.includes(key.slice(0,Math.min(24,Math.max(12,Math.ceil(key.length*.6))))))similar.push(i)
    }
   }
   const exact=unique(ids.flatMap(id=>dois.get(id)||[]));
   const options=unique([...exact,...full,...similar]);
   const result={...row,ids,match:"none",basis:"",work:null,candidates:[],count:options.length,checks:[]};
   const candidates=why=>{
    result.basis=why;result.match="candidate";
    result.candidates=options.slice(0,5).map(i=>{
     const w=catalog.works[i];
     return {title:w.title,year:w.year,doi:w.doi,venue:w.venue,source:w.source}
    });
    return result
   };
   if(tokens.some(t=>!t.doi))return candidates("DOI 不完整或无法识别，请核对原文。");
   if(ids.length>1)return candidates("同一行多个 DOI，请拆行核对。");
   if(!options.length){result.basis="在所选书目范围内未定位。请检查书目覆盖和版本。";return result}
   if(ids.length&&!exact.length)return candidates("题名有线索，但未匹配此 DOI，可能是不同版本。");
   if(exact.length>1)return candidates("同一 DOI 对应多条书目。");
   if(exact.length&&full.length&&!full.includes(exact[0]))return candidates("DOI 与题名指向不同记录。");
   if(!ids.length&&(full.length!==1||similar.length))return candidates("题名重复、部分匹配或版本有歧义。");
   if(!ids.length&&titles[full[0]].length<8&&!/[\u3400-\u9fff]/.test(titles[full[0]]))return candidates("题名太短，请补充 DOI。");
   const i=exact[0]??full[0],w=catalog.works[i];
   const inTitle=full.includes(i);
   result.work=w;
   result.basis=exact.length?"DOI":"题名";
   const left=phrase.replace(titles[i]," ").replace(/(?:https?\s*\/\/)?(?:dx\s+)?doi(?:\s+org\s*\/)?/ig," ");
   const claim=claims(left+(/[?？]/.test(raw)&&!w.title.includes("?")?"?":""));
   if(!inTitle&&left.replace(/\s/g,"").length>12){
    result.checks.push({field:"题名",state:"unknown",stated:"未识别完整题名",listed:w.title,note:"DOI 已定位，需确认题名或版本是否对应。"})
   }else result.checks.push(...fields(claim,w));
   result.match=["different","unknown","context"].find(s=>result.checks.some(c=>c.state===s))||
    (result.checks.length?"aligned":"located");
   return result
  });
  const summary={};
  for(const row of results)summary[row.match]=(summary[row.match]||0)+1;
  const {works,...meta}=catalog;
  return {schema:"cv-diff/1",catalog:{...meta,total:works.length},summary,rows:results}
 }
 return {entries,claims,prepare,compare,doiKey}
})();
if(typeof module!=="undefined")module.exports=CvDiff;
