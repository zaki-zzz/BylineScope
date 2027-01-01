"use strict";
// A saved identifier is a complete field. Only prose has sentence punctuation.
const CitationDoi=(()=>{
 const resolver=/^https?:\/\/(?:dx\.)?doi\.org\//i;
 const token=/(?:https?:\/\/(?:dx\.)?doi\.org\/|doi\s*[:：]\s*|\b)10\.\d{4,9}(?:\/|%2f)[^\s"“”，。；、【】]*/ig;
 const legacy=/^10\.\d{4,9}\/[a-z0-9.():;_+\/-]+<[a-z0-9.:-]+::[a-z0-9._:-]+>[a-z0-9.]+;[a-z0-9#+_-]+$/i;
 function key(s,prose=false){
  if(typeof s!=="string"||s.length>512)return "";
  let value=s.trim().replace(/^doi\s*[:：]\s*/i,"");
  const url=resolver.test(value);
  if(url){
   value=value.replace(resolver,"");
   if(/[?#]/.test(value))return ""
  }
  if(url||prose){
   try{value=decodeURIComponent(value)}catch{return ""}
  }
  if(!/^10\.\d{4,9}\/[^\s%@"＠\\，。；、【】\p{C}]+$/iu.test(value)||value.endsWith("/")||
     value.split("/").some(x=>x==="."||x===".."))return "";
  if(/[<>]/.test(value)&&!legacy.test(value))return "";
  return value.toLowerCase()
 }
 // PDF text extraction can put the SICI item number on the next line.
 const wrapped=/(10\.\d{4,9}(?:\/|%2f)[^\s<>"，。；、【】]{1,510})\s+(?=(?:<|%3c)[a-z0-9.:%-]{1,96}(?:::|%3a%3a))/ig;
 function joinable(last,line){
  if(/\/\(SICI\)$/i.test(last))return legacy.test(key(last+line,true));
  const numbered=/^[a-z0-9][a-z0-9.-]{0,120}\(\d{1,6}\)[a-z0-9-]{1,120}[.,;]?$/i;
  if(/^https?:\/\/(?:dx\.)?doi\.org\/10\.$/i.test(last)){
   const suffix=line.match(/^\d{4,9}\/(\S+)$/)?.[1];
   return !!suffix&&(/^[a-z0-9][a-z0-9._+%/:-]{0,495}[,;]?$/i.test(suffix)||numbered.test(suffix))
  }
  if(/^(?:<|%3c)/i.test(line))return (last+" "+line.slice(0,105)).search(wrapped)!==-1;
  if(/^-\d{1,32}$/.test(line))return /\b10\.\d{4,9}(?:\/|%2f)[a-z0-9._+/-]+$/i.test(last);
  // Require a standalone suffix. A second DOI starts a new token.
  if(!/\b10\.\d{4,9}(?:\/|%2f)(?:[^\s，。；、【】]*[-/])?$/i.test(last)||
     /^10\.\d{4,9}(?:\/|%2f)/i.test(line))return false;
  return /^[a-z0-9][a-z0-9._+%/-]{0,510}[.,;]?$/i.test(line)||numbered.test(line)
 }
 // Keep a possible continuation in the original entry in both the map and CV.
 // A page number and a numeric suffix can look identical after a period.
 function boundary(previous,line){
  const last=previous.slice(-525).match(/\S+$/)?.[0];
  if(!last||!line)return "";
  if(joinable(last,line))return "join";
  if(line.length>512||!/\b10\.\d{4,9}(?:\/|%2f)\S+$/i.test(last))return "";
  if(/^10\.\d{4,9}(?:\/|%2f)/i.test(line))return "";
  if(/\)$/.test(last)&&/^\d+(?:%3c|<|-)/i.test(line))return "review";
  if(/[._]$/.test(last)&&/^[a-z0-9][a-z0-9._+%/-]*[.,;]?$/i.test(line))return "review";
  return ""
 }
 function continues(previous,line){return !!boundary(previous,line)}
 function scan(text,cv=false){
  let ambiguous=false;
  if(text.includes("\n")){
   const lines=[];
   for(const line of text.split(/\r?\n/)){
    const action=lines.length&&boundary(lines.at(-1).trimEnd(),line.trim());
    if(action==="review")ambiguous=true;
    if(action==="join"){
     lines[lines.length-1]=lines.at(-1).trimEnd()+line.trim()
    }else lines.push(line)
   }
   text=lines.join("\n")
  }
  text=text.replace(wrapped,"$1");
  const tokens=[];
  const tail=text.replace(token,(raw,at)=>{
   const split=cv?raw.search(/[\u3000-\u303f，。：；！]/u):-1;
   const rest=split<0?"":raw.slice(split);
   if(rest)raw=raw.slice(0,split);
   let value=raw.replace(/[.,;:!?'’”]+$/g,"");
   if(text[at-1]==="<"&&value.endsWith(">"))value=value.slice(0,-1);
   for(const [a,b] of [["(",")"],["[","]"],["{","}"]]){
    const extra=value.split(b).length-value.split(a).length;
    for(let i=0;i<extra&&value.endsWith(b);i++)value=value.slice(0,-1)
   }
   tokens.push({value,doi:ambiguous?"":key(value,true)});
   return " "+rest
  });
  return {tokens,tail}
 }
 return Object.freeze({key,scan,continues})
})();

// Map explicit numeric keys in local text. A link describes a position only.
const CiteMap=(()=>{
 const sample=[
  "纸桥实验 · 虚构示例 / Fictional example\n纸桥的折法参考早期实验 [1, 3–5]。\n测量范围 x ∈ [0, 1]，图 [2] 为示意图。\nA later experiment uses the same clock [1].",
  "前人比较过第二种材料【2】。\nReferences\n[1] Example. Folding a clock. 2020. DOI: 10.0000/fold\n[2] Study of toy bridges, version A.\n[2] Study of toy bridges, version B.\n[3] Example. Toy index entry. DOI: 10.0000/absent\n[4] Glider tests.\n[6] An unused synthetic entry."
 ];
 const states={linked:"唯一对应 · Linked",missing:"未定位条目 · No entry found",duplicate:"重复编号 · Duplicate key",
  uncertain:"数字语境待辨 · Check context",unknown:"格式或覆盖待核 · Unresolved",unseen:"正文未定位 · No clear mention"};
 const maxText=1500000,maxRows=4000,maxEntries=1000;
 const heading=/^\s*(?:(?:\d{1,2}|[IVX]{1,5})[.、]?\s*)?(?:references(?:\s+cited)?|bibliography|[参參]\s*考\s*文\s*[献獻])\s*[:：]?\s*$/i;
 const end=/^\s*(?:appendi(?:x|ces)\b.{0,90}|acknowledg(?:e)?ments?|附[录錄].{0,90}|致[谢謝]|supplementary materials?)\s*$/i;
 const entryPattern=/^\s*(\[\s*\d{1,4}\s*\]|【\s*\d{1,4}\s*】|［\s*\d{1,4}\s*］|\(\d{1,4}\)|\d{1,4}[.、)](?=\s|$))\s*/;
 const bracket=/\[[^\[\]\r\n]{1,160}\]|【[^【】\r\n]{1,160}】|［[^［］\r\n]{1,160}］/g;
 const normalize=s=>s.normalize("NFKC").replace(/[–—−‑]/g,"-").replace(/[、;；]/g,",");
 function numbers(s){
  const list=new Set();
  for(const token of normalize(s).split(",")){
   const m=/^\s*(\d{1,4})(?:\s*-\s*(\d{1,4}))?\s*$/.exec(token);
   if(!m)return null;
   const lo=Number(m[1]),hi=Number(m[2]||m[1]);
   if(lo<1||hi<lo||hi-lo>=50)return null;
   for(let n=lo;n<=hi;n++)list.add(n);
   if(list.size>50)return null
  }
  return [...list]
 }
 function contexts(line,column,marker){
  const i=column-1,j=i+marker.length;
  return {before:line.slice(Math.max(0,i-120),i),marker,after:line.slice(j,j+120)}
 }
 function uncertain({before,after},ids){
  if(!ids||ids.some(n=>n>=1800&&n<=2199))return true;
  // Equations, indexing, cross-references and bare table cells need visual inspection.
  if(/(?:[=∈∉∩∪><≤≥±+\-×÷*/^_]|(?:\b(?:eq(?:uation)?s?|fig(?:ure)?s?|tables?|algorithm|section|range|interval|array|index|CI)\.?|公式|区间|数组|算法|图|表|第))\s*$/i.test(before))return true;
  if(/(?:^|[\s=(,])[a-zA-Z]\s*$|\w\.\w+$/.test(before)||/^\s*(?:[=<>≤≥+×÷*/^_]|行|列|页|章|节)/.test(after))return true;
  return !/[\p{L}]/u.test(before+after)
 }
 const bounded=(s,limit=240)=>typeof s==="string"?s.slice(0,limit):"";
 function crossref(snapshot){
  if(snapshot?.schema!=="references/1"||!Array.isArray(snapshot.rows)||snapshot.rows.length>120||!snapshot.rows.length||
     typeof snapshot.demo!=="boolean"||!snapshot.rows.every(r=>typeof r?.input?.doi==="string"&&Array.isArray(r.candidates)))
   throw Error("请使用「参考文献」导出的 references/1 JSON。");
  const groups=new Map();
  for(const row of snapshot.rows){
   const doi=CitationDoi.key(row.input.doi);
   if(!doi)continue;
   if(!groups.has(doi))groups.set(doi,[]);
   groups.get(doi).push(row)
  }
  return groups
 }
 function linkRecord(entry,groups,frequency){
  if(!entry.dois.length)return {state:"no_doi"};
  if(entry.dois.length!==1)return {state:"multiple_dois"};
  const [doi]=entry.dois,rows=groups.get(doi);
  if(frequency.get(doi)>1)return {state:"repeated_doi"};
  if(!rows)return {state:"no_row"};
  if(rows.length!==1)return {state:"repeated_row"};
  const [row]=rows, state=row.state;
  if(!["matched","partial","different"].includes(state))
   return {state:["not_indexed","unavailable","skipped","invalid"].includes(state)?state:"unverified"};
  if(row.candidates.length!==1||CitationDoi.key(row.candidates[0]?.doi)!==doi)return {state:"unverified"};
  const source=row.candidates[0],checks={},input={};
  for(const field of ["title","author","year"]){
   const v=row.checks?.[field];
   if(!["match","different","omitted","unknown"].includes(v)||v!==source.checks?.[field])return {state:"unverified"};
   checks[field]=v;input[field]=bounded(row.input[field],1000)
  }
  return {state:"attached",snapshotState:state,input,checks,doi,
   snapshotLine:Number.isSafeInteger(row.line)&&row.line>0?row.line:null,source:bounded(row.source,1200),
   indexed:{title:bounded(source.title,1200),authors:Array.isArray(source.authors)?source.authors.slice(0,12).map(s=>bounded(s)):[],
    namesLimited:!!source.authors_incomplete||source.authors?.length>12,
    years:Array.isArray(source.years)?source.years.slice(0,4).map(s=>bounded(s,4)):[]}}
 }
 function analyze(pages,{kind="text",truncated=false,layoutPartial=false,sha256="",locator="",snapshot=null,snapshotSha256="",demo=false}={}){
  if(!Array.isArray(pages)||!pages.length||pages.length>160||pages.some(p=>typeof p!=="string")||
    pages.reduce((n,p)=>n+p.length,0)>maxText)throw Error("请分批处理。每次最多 160 页、150 万个字符。");
  const lines=[];
  for(const [i,page] of pages.entries()){
   const source=page.split(/\r\n?|\n/);
   if(source.length+lines.length>60000)throw Error("超过 60,000 行，请缩小输入范围。");
   source.forEach((text,j)=>lines.push({page:i+1,line:j+1,text}))
  }
  if(!lines.some(s=>s.text.trim()))throw Error("请粘贴包含正文与参考文献的文字。");
  const split=lines.findIndex(s=>s.text.length<160&&heading.test(s.text));
  const entries=[],groups=new Map(),rows=[],incomplete=new Set();
  let current=null,unparsed=0,spans=0,links=0;
  function refsFor(number){
   const ids=groups.get(number)||[];
   links+=ids.length;
   if(links>12000)throw Error("重复编号关联过多，请检查文末分段或缩小输入范围。");
   return ids
  }
  function append(line){
   if(current.text.length+line.text.length>4095)throw Error("参考条目超过 4096 字符，请检查分栏、断行和标题。");
   current.text+="\n"+line.text;current.endPage=line.page;current.endLine=line.line
  }
  if(split>=0)for(const loc of lines.slice(split+1)){
   const {page,line,text}=loc;
   if(!text.trim()||text.length<160&&heading.test(text))continue;
   if(text.length<160&&end.test(text))break;
   const match=entryPattern.exec(text.normalize("NFKC").slice(0,160));
   if(match){
    const number=Number(/\d+/.exec(match[1])[0]);
    if(!number){unparsed++;current=null;continue}
    if(entries.length>=maxEntries||text.length>4096)throw Error("参考条目过多或过长，请分批处理。");
    // Keep the actual typed marker and all source text, even when numbering repeats.
    const original=(text.match(/^\s*(?:\[[^\]]{1,12}\]|【[^】]{1,12}】|［[^］]{1,12}］|[（(][^）)]{1,12}[）)]|[0-9０-９]{1,4}[.．、)）])/)||[])[0];
    if(!original){unparsed++;current=null;continue}
    current={id:entries.length,number,page,line,column:text.search(/\S/)+1,marker:original.trim(),
     endPage:page,endLine:line,text,mentions:[],possible:[]};
    entries.push(current);
    if(!groups.has(number))groups.set(number,[]);
    if(groups.get(number).push(current.id)>24)throw Error("同一编号超过 24 个条目，请检查分栏或拆分文档。")
   }else if(!current){unparsed++}
   else if(/^\s*[\[【［(（][^\]】］）)]{1,32}[\]】］）)]\s+\S/.test(text)){
    unparsed++;current=null
   }else if(CitationDoi.continues(current.text.trimEnd(),text.trim())){
    if(current.endPage!==page||current.endLine+1!==line)incomplete.add(current.id);
    append(loc)
   }else if(!/^\s*[-–—]?\s*\d{1,4}\s*[-–—]?\s*$/.test(text))append(loc)
  }
  const coverage=split<0?"no_heading":!entries.length?"no_keys":truncated||layoutPartial||unparsed?"partial":"numbered";
  const source={kind,locator:bounded(locator,400),sha256:bounded(sha256,64),pages:pages.length,truncated:!!truncated,...(layoutPartial?{layoutPartial:true}:{}),coverage,unparsed,
   heading:split>=0?{...lines[split]}:null};
  const summary={total:0,spans:0,entries:entries.length,duplicateKeys:[...groups.values()].filter(xs=>xs.length>1).length,attached:0};
  for(const k of Object.keys(states))summary[k]=0;
  function put(row){
   if(rows.length>=maxRows)throw Error("超过 4000 条定位记录，请缩小分析范围。");
   summary[row.state]++;
   rows.push({id:rows.length,...row,review:{state:"pending",note:""}})
  }
  for(const {text,page,line} of lines.slice(0,split<0?lines.length:split)){
   for(const match of text.matchAll(bracket)){
    const raw=match[0],inner=normalize(raw.slice(1,-1));
    if(!/^\s*[+\-]?\d/.test(inner))continue;
    const keys=numbers(inner),column=match.index+1,context=contexts(text,column,raw);
    const check=uncertain(context,keys);
    spans++;
    const loc={type:"mention",page,line,column,context};
    if(check){
     put({...loc,state:"uncertain",numbers:keys||[],entryIds:[]});
     for(const n of keys||[])for(const k of refsFor(n))entries[k].possible.push(rows.length-1);
     continue
    }
    for(const number of keys){
     const entryIds=refsFor(number);
     let state;
     if(entryIds.length>1)state="duplicate";
     else if(entryIds.length===1)state=entries[entryIds[0]].text.trim().length>entries[entryIds[0]].marker.length?"linked":"unknown";
     else state=coverage==="numbered"?"missing":"unknown";
     put({...loc,number,entryIds,state});
     for(const k of entryIds)entries[k].mentions.push(rows.length-1)
    }
   }
  }
  const mentions=rows.filter(row=>row.number).length;
  const frequency=new Map();
  for(const e of entries){
   const tokens=incomplete.has(e.id)?[]:CitationDoi.scan(e.text).tokens;
   if(tokens.some(t=>!t.doi))incomplete.add(e.id);
   e.dois=[...new Set(tokens.map(t=>t.doi).filter(Boolean))];
   for(const d of e.dois)frequency.set(d,(frequency.get(d)||0)+1);
   if(!e.mentions.length){
    const state=groups.get(e.number).length>1?"duplicate":(!mentions||e.possible.length||coverage!=="numbered")?"unknown":"unseen";
    put({type:"entry",number:e.number,page:e.page,line:e.line,column:e.column,state,
     context:contexts(e.text,e.column,e.marker),entryIds:[e.id]})
   }
  }
  const simulated=!!demo||pages.join("\f")===sample.join("\f");
  if(snapshot){
   const records=crossref(snapshot);
   if(snapshot.demo!==simulated)throw Error("示例与自选材料不可混用，请移除参考文献 JSON。");
   source.references={checked_at:bounded(snapshot.checked_at,64),sha256:bounded(snapshotSha256,64),demo:snapshot.demo};
   for(const e of entries){
    e.reference=incomplete.has(e.id)?{state:"unverified"}:linkRecord(e,records,frequency);
    if(e.reference.state==="attached")summary.attached++
   }
  }
  summary.total=rows.length;summary.spans=spans;summary.mentions=mentions;
  return {schema:"cite-map/1",generated:new Date().toISOString(),demo:simulated,source,summary,rows,entries,
   scope:"Numeric markers and bibliography keys in supplied text. Page, line and UTF-16 column are one-based. Imported field checks refer to the supplied snapshot only. Claim support is not assessed."}
 }
 return Object.freeze({analyze,crossref,states,sample,maxText})
})();
if(typeof module!=="undefined")module.exports=Object.freeze({...CiteMap,CitationDoi});
