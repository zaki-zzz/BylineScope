"use strict";
// No PDF parser here. Each array position is an anchor into one bbox-layout line.
const PdfRoles=(()=>{
 const demo=Object.freeze([
  "BYLINESCOPE","/","FICTIONAL EXAMPLE","Timing a paper aeroplane",
  "Ada Demo *","Bo Example *","Cy Fixture","Paper Airfield Laboratory, Imaginary Campus",
  "Table 1. Two flights per design, in seconds","Design","Left","Right","Mean",
  "Kite","3.0","5.0","4.0","Glider","2.0","6.0","4.8",
  "Try the Glider row. Check the units and weighting before interpreting it.",
  "* Ada Demo and Bo Example contributed equally.",
  "Corresponding author: Cy Fixture, fixture@example.invalid",
  "Synthetic data for software testing. No real people, results or publications."
 ]);
 const labels=[
  ["cocorresponding",/\b(?:co[- ]?|joint |shared )corresponding authors?\b|(?:共同|并列|並列)通[讯信訊]作者/u],
  ["cofirst",/\b(?:(?:co[- ]?|joint |shared )first authors?|shared first authorship|share(?:d)? (?:the )?first authorship)\b|(?:共同|并列|並列)(?:第一作者|首位作者|一作)/u],
  ["colast",/\b(?:(?:co[- ]?|joint |shared )last authors?|shared last authorship|share(?:d)? (?:the )?last authorship)\b|(?:共同|并列|並列)(?:末位作者|最后作者|最後作者)/u],
  ["corresponding",/\b(?:corresponding authors?|correspondence (?:to|should be addressed to))\b|通[讯信訊]作者|联系作者|聯絡作者/u],
  ["equal",/\b(?:equal contributions?|equal contributors?|contribute(?:d|s)? equally|equally contributed|made equal contributions?)\b|同等贡[献獻]|同等貢獻|贡献(?:相同|相等)|貢獻(?:相同|相等)|等同贡献/u]
 ];
 // Consume the longest declaration at the current left edge so that
 // "co-corresponding" cannot turn into a second "corresponding" occurrence.
 const roles=new RegExp(labels.map(([,pattern])=>"("+pattern.source+")").join("|"),"gu");
 const mark=/[*†‡§¶#✉]/u;
 const lead=/^([*†‡§¶#✉])\1*/u;
 const normalize=s=>s.normalize("NFKC").replace(/[‐‑–]/gu,"-").replace(/\s+/gu," ")
  .replace(/(?<=\p{Script=Han}) (?=\p{Script=Han})/gu,"").trim().toLowerCase();
 const blocked=/\b(?:not|no|never|neither|without|except|excluded|former|previous|uncertain|unknown|possible|may|might|isn't|aren't|didn't)\b|不是|并非|並非|并不|並不|不属|不屬|否认|否認|未经|未經|未作|可能|曾任|尚未|没有|沒有|无此|無此|非(?:共同|通[讯信訊])|\?/u;
 const generic=/^(?:(?:the|these|both|all|two|these two|the two) authors?|authors?|上述作者|以上作者|这两位作者|這兩位作者|两位作者|兩位作者|作者|以上两位作者)$/u;
 const bodyStart=/^(?:[0-9ivx.]+ )?(?:abstract\b|introduction\b|keywords\b|references\b|摘要|关键词|關鍵詞|引言|参考文献|參考文獻)/u;
 const messages={
  none:"未提供可对应的姓名 / No roster",
  weak:"声明含否定或不确定措辞 / Qualified or negative wording",
  mixed:"同一行含多个角色 / Multiple roles on one line",
  unknown:"姓名或语句无法完整对应 / Incomplete name or statement",
  duplicate:"姓名重复或无法区分 / Ambiguous name",
  conflict:"符号重复、歧义或与姓名不一致 / Ambiguous marker or conflicting names",
  missing:"缺少唯一的姓名或符号对应 / No unambiguous link",
  count:"群组人数或单复数不明确 / Unclear group or singular reference"
 };
 function roster(names){
  const entries=new Map(),root=new Map();
  for(const original of names){
   if(typeof original!=="string"||original.length>240)throw TypeError("Invalid name");
   const key=normalize(original);
   if(!key||key.length>240||!/\p{L}/u.test(key)||mark.test(key)||key.includes("@"))continue;
   if(entries.has(key)){entries.get(key).duplicate=true;continue}
   const entry={name:original.trim(),duplicate:false};
   entries.set(key,entry);
   let at=root;
   for(let i=0;i<key.length;i++){
    if(!at.has(key[i]))at.set(key[i],new Map());
    at=at.get(key[i])
   }
   at.set(null,entry)
  }
  return {count:entries.size,read(text,offset){
   let at=root,found=null;
   for(let i=offset;i<text.length;i++){
    at=at.get(text[i]);if(!at)break;
    if(at.has(null))found={entry:at.get(null),end:i+1}
   }
   return found
  }}
 }
 // Consume the whole list. A known name buried in free prose or in a
 // longer, unrecognised name must not become an automatic attribution.
 function namesIn(text,book){
  const found=[];
  let i=0;
  function take(pattern){
   const m=pattern.exec(text.slice(i));if(!m)return "";
   i+=m[0].length;return m[0]
  }
  while(i<text.length){
   const name=book.read(text,i);
   if(!name)return null;
   i=name.end;
   const markers=[];
   take(/^ */u);
   take(/^(?:\[\d{1,3}(?:, *\d{1,3})*\]|\d{1,3}(?:, *\d{1,3})*) */u);
   take(/^, *(?=[*†‡§¶#✉])/u);
   while(mark.test(text[i]||"")){
    const token=take(lead);
    if(token.length>2||markers.includes(token))return null;
    markers.push(token);
    take(/^ */u);take(/^, *(?=[*†‡§¶#✉])/u)
   }
   found.push({entry:name.entry,markers});
   if(i===text.length)break;
   const punct=take(/^[,;、] */u);
   const conjunction=take(/^(?:and +|& *|和 *|与 *|與 *)/u);
   if(!punct&&!conjunction&&(!markers.length||text[i-1]!==" "))return null;
   if(i===text.length)return null
  }
  return found.length?found:null
 }
 function statement(text,hit,book){
  // Only narrowly enumerated grammatical frames qualify. Never join lines.
  if(/[:,、]$/u.test(text))return null;
  let left=text.slice(0,hit.index).trim(),right=text.slice(hit.index+hit[0].length).trim();
  left=left.replace(/(?:^| +)(?:are|were|is|was|have|has|as)$/u,"").trim()
           .replace(/(?:均为|均為|同为|同為|为|為|是|具有)$/u,"").trim();
  if(left.endsWith("(")&&right===")"){left=left.slice(0,-1).trim();right=""}
  left=left.replace(/[:;,]$/u,"").trim();
  right=right.replace(/^(?:to|in|on) (?:this|the) (?:work|paper|article|study|manuscript|project)$/u,"")
             .replace(/^(?:[:;,]|is |are |为|為|是) */u,"");
  if(left&&right)return null;
  const named=left||right;
  if(!named||generic.test(named))return [];
  return namesIn(named,book)
 }
 function cleanLine(text){
  // A trailing contact address does not provide evidence on its own.
  const s=text.replace(/[.。;；]+$/u,"").trim();
  return s.replace(/(?:,|;|:| ) *(?:(?:e-?mail|邮箱|郵箱) *: *)?[(<]?[^\s,;()<>@]+@[^\s,;()<>@]+[)>]?$/u,"").trim()
 }
 function scan(lines,names=[]){
  if(!Array.isArray(lines)||lines.length>4096||!Array.isArray(names)||names.length>512)throw RangeError("Invalid lines or roster size");
  let length=0;
  for(const s of lines){
   if(typeof s!=="string")throw TypeError("Expected one string per line");
   if((length+=s.length)>524288)throw RangeError("First-page text exceeds 512 Ki characters")
  }
  const book=roster(names),items=[],unbound=[],notes=[];
  const byName=new Map(),byMark=new Map(),definitions=new Map(),uncertain=new Set(),claims=[];
  let body=false,omitted=false,capped=false;
  for(let i=0;i<lines.length;i++){
   const raw=lines[i],line=i+1;
   if(raw.length>4096||/[\r\n\f]/u.test(raw)){omitted=true;continue}
   const normal=normalize(raw);if(!normal)continue;
   if(normal.length>4096){omitted=true;continue}
   const s=cleanLine(normal);
   const marker=s.match(lead)?.[0]||"";
   if(marker)definitions.set(marker,(definitions.get(marker)||0)+1);
   const text=s.slice(marker.length).replace(/^ *(?:[.:)] *)?/u,"");
   const matches=Array.from(text.matchAll(roles));
   if(matches.length){
    const basis=Array.from(raw.trim()).slice(0,220).join("");
    for(const hit of matches.slice(0,6)){
     if(claims.length>=512){capped=true;break}
     const kind=labels[hit.findIndex((m,j)=>j&&m!==undefined)-1][0];
     const reason=matches.length>1?"mixed":blocked.test(text)?"weak":!book.count?"none":"";
     const named=reason?null:statement(text,hit,book);
     claims.push({line,basis,marker,kind,named,reason,phrase:hit[0]})
    }
    if(matches.length>6)capped=true;
    continue
   }
   if(bodyStart.test(s))body=true;
   if(body||marker||!book.count)continue;
   const people=namesIn(s,book);
   if(!people){
    // An unparsed byline sharing the symbol makes a symbol-only inference unsafe.
    for(const tag of s.match(/([*†‡§¶#✉])\1*/gu)||[])uncertain.add(tag);
    continue
   }
   for(const {entry,markers} of people){
    if(byName.has(entry))entry.duplicate=true;
    byName.set(entry,line);
    for(const tag of markers){
     if(!byMark.has(tag))byMark.set(tag,new Set());
     byMark.get(tag).add(entry)
    }
   }
  }
  for(const claim of claims){
   const {line,basis,marker,kind,named,reason,phrase}=claim;
   const skip=code=>unbound.push({line,basis,kind,reason:messages[code]});
   if(reason){skip(reason);continue}
   if(!named){skip("unknown");continue}
   const tagged=byMark.get(marker),explicit=named.map(x=>x.entry);
   const people=explicit.length?explicit:Array.from(tagged||[]);
   if(marker&&(marker.length>2||definitions.get(marker)!==1||uncertain.has(marker)||omitted||
      people.some(entry=>byName.get(entry)>line)||
      (tagged&&explicit.length&&(explicit.length!==tagged.size||explicit.some(e=>!tagged.has(e)))))){
    skip("conflict");continue
   }
   if(!people.length){skip("missing");continue}
   if(people.some(e=>e.duplicate)||new Set(people).size!==people.length){skip("duplicate");continue}
   if((kind!=="corresponding"&&people.length<2)||
      (people.length>1&&phrase.endsWith(" author"))){
    skip("count");continue
   }
   if(items.length+people.length>512){capped=true;break}
   for(const entry of people){
    items.push({name:entry.name,kind,line,end:line,authorLine:byName.get(entry)||line,basis,marker})
   }
  }
  if(omitted)notes.push("已跳过超长或含换行的记录，暂停符号关联。 / Invalid or long rows skipped. Marker binding paused.");
  if(capped)notes.push("线索超出上限，请缩小范围。 / Evidence limits reached. Use a smaller input.");
  if(!book.count)notes.push("需提供署名名单才能关联角色。 / Supply a byline to link names.");
  if(!claims.length)notes.push("未识别到明确声明。 / No supported statements found.");
  return {items,unbound,notes}
 }
 return Object.freeze({demo,scan})
})();
if(typeof module!=="undefined"&&module.exports)module.exports=PdfRoles;
