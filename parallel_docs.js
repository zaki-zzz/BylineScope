"use strict";
// Keep matching text separate from its position in the physical page.
const ParallelDocs=(()=>{
 const maxParts=240,maxChars=480000,partSize=2000;
 const enc=new TextEncoder();
 const digest=async text=>BylineBag.hash(enc.encode(text));
 const reference=/^(?:(?:\d+(?:\.\d+)*[.、:]?|[IVXLCDM]+\.?)\s*)?(?:references|bibliography|works cited|参考文献|參考文獻)\s*[：:]?$/iu;
 const codes={empty:"Enter text on both sides.",large:"Reduce the input to 480,000 characters per side.",count:"Over 240 segments. Select a shorter passage.",format:"Invalid source or import.",binding:"This result is for different text or a different segment order.",shape:"The model report is incomplete or malformed."};
 function fail(code){const error=Error(codes[code]);error.code=code;throw error}
 function parts(source,{mode="paragraph",omit=true}={}){
  if(!Array.isArray(source)||!source.length||!["paragraph","line"].includes(mode)||source.some(s=>typeof s!=="string"))fail("format");
  if(source.reduce((n,p)=>n+p.length,0)>maxChars)fail("large");
  const segments=[];let excluded=null;
  for(const [p,raw] of source.entries()){
   const lines=raw.replace(/\r\n?/g,"\n").split("\n");
   let chunk="",start=0,end=0,part=0;
   const push=()=>{
    if(chunk.trim()){
     if(segments.length>=maxParts)fail("count");
     segments.push({text:chunk.trim(),page:p+1,from:start,to:end,part:++part})
    }
    chunk=""
   };
   for(const [i,value] of lines.entries()){
    const line=value.trim();
    if(omit&&reference.test(line)){push();excluded={page:p+1,line:i+1};break}
    if(!line){push();part=0;continue}
    if(chunk&&(mode==="line"||chunk.length+line.length+1>partSize))push();
    if(!chunk)start=i+1;
    end=i+1;
    let rest=line;
    while(rest.length>partSize){
     let cut=Math.max(rest.lastIndexOf("。",partSize-1),rest.lastIndexOf(". ",partSize-1),rest.lastIndexOf(" ",partSize-1));
     cut=cut<partSize*.55?partSize:cut+1;
     if(/[\uD800-\uDBFF]/.test(rest[cut-1]))cut--;
     chunk=rest.slice(0,cut);push();rest=rest.slice(cut).trimStart();start=i+1
    }
    if(rest)chunk+=(chunk?"\n":"")+rest;
    if(mode==="line"){push();part=0}
   }
   push();if(excluded)break
  }
  if(!segments.length)fail("empty");
  return {segments,excluded}
 }
 async function prepare(source,settings={},sha=digest){
  const {segments,excluded}=parts(source.pages,settings);
  const texts=segments.map(s=>s.text);
  const hashes=await Promise.all(texts.map(sha));
  const metadata={kind:source.kind,locator:String(source.locator||"").trim().slice(0,500),
   file_sha256:source.fileHash||null,text_sha256:await sha(JSON.stringify(source.pages)),pages:source.pages.length,
   truncated:!!source.truncated,...(source.engine?{engine:source.engine,layoutPartial:!!source.layoutPartial}:{}),mode:settings.mode||"paragraph",omit:settings.omit!==false,excluded,
   segments:segments.map(({text,...q},i)=>({...q,sha256:hashes[i]}))};
  return {metadata,texts,hashes}
 }
 function input(left,right){return {schema:"paragraphs/1",left:left.texts,right:right.texts}}
 function semantic(doc,left,right){
  if(!doc||doc.schema!=="semantic-pairs/1"||typeof doc.model!=="string"||!doc.model.trim()||doc.model.length>500)fail("shape");
  for(const [hashes,side] of [[doc.leftHashes,left],[doc.rightHashes,right]]){
   if(!Array.isArray(hashes)||hashes.length!==side.hashes.length||side.hashes.some((h,i)=>hashes[i]!==h))fail("binding")
  }
  if(!Array.isArray(doc.pairs)||doc.pairs.length!==left.texts.length*Math.min(3,right.texts.length))fail("shape");
  const seen=new Set(),tally=new Uint16Array(left.texts.length),pairs=[];
  for(const row of doc.pairs){
   if(!row||typeof row!=="object")fail("shape");
   const {a,b,score}=row;
   if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a>=left.texts.length||b>=right.texts.length||
      !Number.isFinite(score)||score< -1||score>1)fail("shape");
   const key=a+"/"+b;
   if(seen.has(key)||++tally[a]>3)fail("shape");
   seen.add(key);pairs.push({a,b,score})
  }
  const positions=(list,n)=>{
   if(!Array.isArray(list)||list.length>n||list.some(i=>!Number.isInteger(i)||i<0||i>=n)||new Set(list).size!==list.length)fail("shape");
   return list
  };
  const safe=s=>typeof s==="string"?s.slice(0,240):"";
  const fields=obj=>Object.fromEntries(Object.entries(obj||{}).slice(0,10).map(([k,v])=>[safe(k),safe(v)]));
  return {model:doc.model,revision:safe(doc.revision),method:safe(doc.method),
   tokenLimit:Number.isInteger(doc.tokenLimit)?doc.tokenLimit:null,files:fields(doc.files),runtime:fields(doc.runtime),
   leftTruncated:positions(doc.leftTruncated,left.texts.length),rightTruncated:positions(doc.rightTruncated,right.texts.length),pairs}
 }
 function numbers(text){
  const engine=typeof module==="undefined"?ParallelMatch:require("./parallel_match.js");
  return Array.from(new Set(engine.quantities(text).map(hit=>hit.raw))).slice(0,24)
 }
 function merge(left,right,lexical,model=null,previous=[]){
  const old=new Map(previous.map(x=>[x.a+"/"+x.b,x.review])),seen=new Map();
  function row(a,b){
   const key=a+"/"+b;
   if(!seen.has(key)){
    const x=left.texts[a],y=right.texts[b];
    seen.set(key,{a,b,left:x,right:y,rawNumbers:[numbers(x),numbers(y)],
     lexical:null,cosine:null,review:old.get(key)||{state:"pending",note:""}})
   }
   return seen.get(key)
  }
  for(const hit of lexical.pairs)row(hit.a,hit.b).lexical=hit;
  if(model)for(const hit of model.pairs)row(hit.a,hit.b).cosine=hit.score;
  // No combined likelihood. Keep both sources and their incompatible units visible.
  const tier=x=>x.lexical?(x.cosine===null?1:0):2;
  return Array.from(seen.values()).sort((x,y)=>tier(x)-tier(y)||
   (y.lexical?.score??y.cosine)-(x.lexical?.score??x.cosine)||x.a-y.a||x.b-y.b)
 }
 function summarize(rows){
  const both=rows.filter(x=>x.lexical&&x.cosine!==null).length;
  return {total:rows.length,lexicalOnly:rows.filter(x=>x.cosine===null).length,both,
   modelOnly:rows.filter(x=>!x.lexical).length,reviewed:rows.filter(x=>x.review.state!=="pending").length}
 }
 return {maxParts,maxChars,parts,prepare,input,semantic,merge,summarize,numbers}
})();
if(typeof module!=="undefined")module.exports=ParallelDocs;
