"use strict";
// Keep only the bibliographic update fields. Never use names or titles to match.
const LocalNotices=(()=>{
 const example="Record ID,Title,RetractionDate,OriginalPaperDOI,RetractionDOI,RetractionNature,\n1,\"Synthetic, A\",1/2/2026,10.1234/EXAMPLE,10.1234/notice,Correction,\n2,\"Synthetic\nB\",2/2/2026,10.1234/example,10.1234/n2,Expression of concern,\n3,\"Synthetic \"\"C\"\"\",3/2/2026,10.1234/example,10.1234/n3,Retraction,\n4,Synthetic D,4/2/2026,10.1234/example,unavailable,Reinstatement,\n5,Original identifier absent,4/2/2026,Unavailable,10.1234/orphan,Retraction,\n";
 const limit=160*1024*1024;
 const headings=["Record ID","RetractionDate","OriginalPaperDOI","RetractionDOI","RetractionNature"];
 const types=["Retraction","Correction","Expression of concern","Reinstatement"];
 function requireValue(condition,code="schema"){
  if(!condition)throw new Error(code);
 }
 function doi(raw){
  const value=raw.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i,"").toLowerCase();
  return value.length<=512&&/^10\.[0-9]{4,9}\/[^\s\x00-\x1f\x7f\\]+$/.test(value)&&
   !value.split("/").some(s=>s==="."||s==="..")?value:"";
 }
 function* rows(s){
  let i=0;
  while(i<s.length){
   const row=[],start=i;
   for(;;){
    requireValue(row.length<96&&i-start<1048576,"row");
    let value;
    if(s[i]==='"'){
     const begin=++i;
     for(;;){
      const stop=s.indexOf('"',i);
      requireValue(stop!==-1&&stop-start<1048576,"row");
      if(s[stop+1]==='"'){i=stop+2;continue}
      value=s.slice(begin,stop).replaceAll('""','"');
      i=stop+1;
      break
     }
    }else{
     const begin=i;
     while(i<s.length&&s[i]!==","&&s[i]!=="\n"&&s[i]!=="\r"){
      requireValue(s[i]!=='"'&&i-start<1048576,"row");i++
     }
     value=s.slice(begin,i)
    }
    row.push(value);
    if(s[i]!==",")break;
    i++
   }
   if(i<s.length){
    requireValue(s[i]==="\r"||s[i]==="\n","row");
    if(s[i++]==="\r"&&s[i]==="\n")i++
   }
   if(row.length!==1||row[0]!=="")yield row
  }
 }
 async function build(bytes,previous=null,tick=()=>{}){
  requireValue(bytes.byteLength>0&&bytes.byteLength<=limit,"size");
  const sum=await crypto.subtle.digest("SHA-256",bytes);
  const sha256=Array.from(new Uint8Array(sum),b=>b.toString(16).padStart(2,"0")).join("");
  const data=rows(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
  const header=data.next().value;
  requireValue(header&&new Set(header).size===header.length);
  const fields=headings.map(h=>header.indexOf(h));
  requireValue(!fields.includes(-1));
  const records=new Map(),ids=new Set();
  let missing=0,malformed=0,noNotice=0;
  for(const row of data){
   requireValue(row.length===header.length&&ids.size<300000,"row");
   const [id,date,raw,notice,kind]=fields.map(k=>row[k].trim());
   requireValue(/^[0-9]{1,15}$/.test(id)&&!ids.has(id)&&types.includes(kind),"event");
   requireValue(/^[-/0-9 :APM]{0,48}$/.test(date),"date");
   ids.add(id);
   if(ids.size%2000===0)await tick(ids.size);
   const original=doi(raw);
   if(!original){
    if(!raw||raw.toLowerCase()==="unavailable")missing++;
    else malformed++;
    continue
   }
   const update=doi(notice);
   if(!update)noNotice++;
   if(!records.has(original))records.set(original,[]);
   records.get(original).push({id,date,kind,notice:update})
  }
  requireValue(records.size>0&&malformed*20<=ids.size-missing,"coverage");
  let lost=0;
  if(previous){
   for(const key of previous.records.keys())if(!records.has(key))lost++;
   requireValue(lost*20<=previous.records.size,"loss")
  }
  return {records,sha256,total:ids.size,missing,malformed,noNotice,lost}
 }
 function lookup(index,raw){
  const original=doi(raw);
  requireValue(original,"doi");
  return {original,events:index.records.get(original)||[],source:index.sha256}
 }
 return Object.freeze({build,lookup,limit,example,types:Object.freeze(types)})
})();
if(typeof module!=="undefined")module.exports=LocalNotices;
