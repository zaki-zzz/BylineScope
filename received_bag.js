"use strict";
// Read the stored ZIP32 subset produced by bundle.js. File contents remain inert bytes.
const ReceivedBag=(()=>{
 const B=typeof module!=="undefined"&&module.exports?require("./bundle.js"):BylineBag;
 const mib=1024*1024,zipLimit=67*mib,reportLimit=2*mib;
 const tagFiles=["bagit.txt","bag-info.txt","manifest-sha256.txt"];
 const tagManifest="tagmanifest-sha256.txt",reports=["data/review.json","data/report.txt"];
 const fixed=new Set([...tagFiles,tagManifest,...reports]);
 const itemPath=/^data\/items\/[0-9]{3}\.(?:json|txt|csv|pdf|png|jpg|jpeg|bib|ris|md|zip)$/;
 function fail(code){throw Object.assign(new Error("BylineScope: "+code),{code})}
 function check(ok,code){if(!ok)fail(code)}
 function decode(bytes,code){
  try{return new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes)}
  catch{fail(code)}
 }
 // In valid JSON each unquoted colon marks one property. The reviver visits only
 // surviving properties, plus an extra root wrapper. A duplicate (including an
 // escaped spelling) removes at least one visit. Array indices aren't properties
 // in the source. Count nesting first to bound the reviver's recursion.
 function parseJSON(text){return readJSON(text,false)}
 function readJSON(text,integerOnly){
  check(typeof text==="string","review");
  check(text.length<=reportLimit&&B.bytes(text).length<=reportLimit,"limit");
  let remaining=1,quoted=false,depth=0;
  for(let i=0;i<text.length;i++){
   const ch=text[i];
   if(quoted){
    if(ch==="\\")i++;
    else if(ch==='"')quoted=false
   }else if(ch==='"')quoted=true;
   else if(ch===":")remaining++;
   else if(ch==="{"||ch==="[")check(++depth<=64,"limit");
   else if(ch==="}"||ch==="]")depth--;
   // review.json has exactly one numeric field per item, an integer byte count.
   else if(integerOnly&&/[.eE]/.test(ch)&&/[0-9]/.test(text[i-1]))fail("review")
  }
  let result;
  try{
   result=JSON.parse(text,function(key,value){
    if(!Array.isArray(this))remaining--;
    if(typeof value==="number")check(Number.isFinite(value),"review");
    return value
   })
  }catch{fail("review")}
  check(remaining===0,"review");
  return result
 }
 const crcTable=Uint32Array.from({length:256},(_,x)=>{
  for(let i=0;i<8;i++)x=x&1?0xedb88320^(x>>>1):x>>>1;
  return x
 });
 function crc32(bytes){
  let sum=0xffffffff;
  for(let i=0;i<bytes.length;i++)sum=crcTable[(sum^bytes[i])&255]^(sum>>>8);
  return ~sum>>>0
 }
 function directory(raw){
  const view=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
  const u16=p=>view.getUint16(p,true),u32=p=>view.getUint32(p,true);
  const end=raw.length-22;
  check(end>=0&&u32(end)===0x06054b50&&u32(end+4)===0&&u16(end+20)===0,"zip");
  const count=u16(end+10),size=u32(end+12),start=u32(end+16);
  check(u16(end+8)===count&&start+size===end&&count>=7,"zip");
  check(count<=B.max+6&&size<=65536,"limit");
  const files=new Map(),items=[];
  let local=0,central=start,itemBytes=0,reportBytes=0;
  for(let i=0;i<count;i++){
   check(central+46<=end&&u32(central)===0x02014b50&&local+30<=start&&u32(local)===0x04034b50,"zip");
   const flags=u16(central+8),attrs=u32(central+38),crc=u32(central+16);
   const length=u32(central+24),n=u16(central+28);
   // No compression, ZIP64, descriptors, extra fields, per-file comments, links
   // or disk changes. Local records must be contiguous and in directory order.
   check((flags===0||flags===0x800)&&!(attrs&0x10)&&[0,8].includes(attrs>>>28)&&
    u16(central+10)===0&&u32(central+20)===length&&u32(central+30)===0&&u16(central+34)===0&&
    u32(central+42)===local&&central+46+n<=end&&local+30+n+length<=start,"zip");
   check(u16(local+4)===u16(central+6)&&u16(local+6)===flags&&u16(local+8)===0&&
    u32(local+10)===u32(central+12)&&u32(local+14)===crc&&u32(local+18)===length&&
    u32(local+22)===length&&u16(local+26)===n&&u16(local+28)===0,"zip");
   const path=decode(raw.subarray(central+46,central+46+n),"zip");
   check((fixed.has(path)||itemPath.test(path))&&!files.has(path)&&
    decode(raw.subarray(local+30,local+30+n),"zip")===path,"zip");
   if(!fixed.has(path)){
    items.push(path);
    itemBytes+=length;
    check(length>0&&items.length<=B.max&&itemBytes<=B.limit,"limit")
   }else if(reports.includes(path)){
    reportBytes+=length;check(reportBytes<=reportLimit,"limit")
   }else check(length<=65536,"limit");
   const from=local+30+n,data=raw.subarray(from,from+length);
   check(crc32(data)===crc,"checksum");
   files.set(path,data);local=from+length;central+=46+n
  }
  check(local===start&&central===end&&[...fixed].every(k=>files.has(k)),"zip");
  items.sort();
  check(items.every((k,i)=>k.startsWith("data/items/"+String(i+1).padStart(3,"0")+".")),"zip");
  return {files,items}
 }
 async function manifest(files,path,expected){
  const lines=decode(files.get(path),"manifest").split("\n");
  check(lines.pop()===""&&lines.length===expected.length,"manifest");
  const hashes=new Map();
  for(const line of lines){
   const record=/^([a-f0-9]{64})  ([a-z0-9./-]+)$/.exec(line);
   check(record&&expected.includes(record[2])&&!hashes.has(record[2]),"manifest");
   hashes.set(record[2],record[1])
  }
  for(const [name,digest] of hashes)check(await B.hash(files.get(name))===digest,"checksum");
  return hashes
 }
 function utc(s){
  return typeof s==="string"&&s.length<=27&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s
 }
 function record(value,fields){
  return value!==null&&typeof value==="object"&&!Array.isArray(value)&&
   Object.keys(value).length===fields.length&&fields.every(k=>Object.hasOwn(value,k))
 }
 function line(s,n){
  return typeof s==="string"&&s.length<=n&&!/[\u0000-\u001f\u007f-\u009f\u2028\u2029\u202a-\u202e\u2066-\u2069]/.test(s)
 }
 function validate(files,items,hashes){
  const review=readJSON(decode(files.get(reports[0]),"review"),true);
  check(record(review,["schema","created_utc","title","includes_examples","summary","items"])&&
   review.schema==="bylinescope-bag/1"&&utc(review.created_utc)&&line(review.title,120)&&review.title.trim()&&
   line(review.summary,2000)&&Array.isArray(review.items)&&review.items.length===items.length,"review");
  for(const [i,path] of items.entries()){
   const r=review.items[i],data=files.get(path);
   check(record(r,["path","bytes","sha256","origin","label","added_utc","locator","observation","status","note"])&&
    r.path===path&&r.bytes===data.length&&r.sha256===hashes.get(path)&&utc(r.added_utc)&&
    typeof r.origin==="string"&&Object.hasOwn(B.sources,r.origin)&&
    typeof r.status==="string"&&Object.hasOwn(B.states,r.status)&&
    line(r.label,100)&&r.label.trim()&&line(r.locator,500)&&line(r.observation,500)&&
    line(r.note,1500)&&(r.status==="pending"||r.note.trim()),"review");
   if(r.origin!=="example"&&path.endsWith(".json"))check(!B.example(data,"json"),"review")
  }
  check(review.includes_examples===review.items.some(r=>r.origin==="example"),"review");
  // Compare the emitted UTF-8 bytes. A metadata length cap can split a surrogate
  // pair, which JSON preserves as an escape and TextEncoder writes as U+FFFD.
  const expected=B.bytes(B.report(review)),actual=files.get(reports[1]);
  check(actual.length===expected.length&&expected.every((byte,i)=>byte===actual[i]),"review");
  return review
 }
 async function open(bytes,expectedHex=""){
  check(bytes instanceof Uint8Array&&bytes.byteLength>0,"zip");
  check(bytes.byteLength<=zipLimit,"limit");
  check(typeof expectedHex==="string"&&(expectedHex===""||/^[a-f0-9]{64}$/i.test(expectedHex)),"receipt");
  // Keep the same bytes across async checks, even if the caller reuses its buffer.
  const raw=new Uint8Array(bytes);
  const sha256=await B.hash(raw);
  const matched=expectedHex!=="";
  check(!matched||expectedHex.toLowerCase()===sha256,"receipt");
  const {files,items}=directory(raw),payload=[...reports,...items];
  await manifest(files,tagManifest,tagFiles);
  check(decode(files.get("bagit.txt"),"manifest")==="BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n","manifest");
  const hashes=await manifest(files,"manifest-sha256.txt",payload);
  const review=validate(files,items,hashes);
  const total=payload.reduce((n,k)=>n+files.get(k).length,0);
  check(decode(files.get("bag-info.txt"),"manifest")==="Bagging-Date: "+review.created_utc.slice(0,10)+
   "\nPayload-Oxum: "+total+"."+payload.length+"\n","manifest");
  return {sha256,matched,review,files}
 }
 return Object.freeze({open,parseJSON})
})();
if(typeof module!=="undefined")module.exports=ReceivedBag;
