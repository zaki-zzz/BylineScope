"use strict";
// The caller must first open the local ZIP with ReceivedBag.open. A receipt
// references its bytes, and never carries over source labels or file content.
const SecondReview=(()=>{
 const schema="bylinescope-second/1",limit=512*1024;
 const states={pending:["待复核","Pending"],confirmed:["已确认该项事实","Fact confirmed"],
  uncertain:["存疑","Uncertain"],excluded:["已排除该项疑点","Concern excluded"]};
 const digest=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
 const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
 const parseJSON=text=>(typeof module!=="undefined"?require("./received_bag.js"):ReceivedBag).parseJSON(text);
 function check(ok,code="format",index){
  if(!ok)throw Object.assign(Error("SecondReview "+code),{code,index})
 }
 // Keep each field on one printed line. Drop control and direction overrides
 // even when they were escaped in the input JSON.
 const line=x=>typeof x==="string"?x.replace(/[\p{Cc}\p{Cs}\p{Zl}\p{Zp}\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]+/gu," ").trim():"";
 function text(x,index){
  check(typeof x==="string","format",index);
  check(x.length<=2000,"limit",index);
  return line(x)
 }
 function decision(row,index){
  check(object(row)&&typeof row.status==="string"&&Object.hasOwn(states,row.status),"format",index);
  const note=text(row.note,index);
  check(row.status==="pending"||/[^\s\p{Cf}\p{Mn}]/u.test(note),"note",index);
  return {status:row.status,note}
 }
 function items(bag){
  const list=bag?.review?.items;
  check(digest(bag?.sha256)&&bag.review?.schema==="bylinescope-bag/1"&&Array.isArray(list)&&
   list.length>0&&list.length<=24,"bag");
  for(let i=0;i<list.length;i++){
   const r=list[i],start="data/items/"+String(i+1).padStart(3,"0")+".";
   check(digest(r?.sha256)&&typeof r.path==="string"&&r.path.startsWith(start)&&
    /^[a-z]+$/.test(r.path.slice(start.length)),"bag",i)
  }
  return list
 }
 function make(bag,entries,summary=""){
  const source=items(bag);
  check(Array.isArray(entries)&&entries.length===source.length);
  return {schema,bag_sha256:bag.sha256,created_utc:new Date().toISOString(),summary:text(summary),
   items:source.map(({path,sha256},i)=>({path,sha256,...decision(entries[i],i)}))}
 }
 function validate(bag,doc){
  const source=items(bag);
  check(exact(doc,["schema","bag_sha256","created_utc","summary","items"])&&doc.schema===schema);
  check(doc.bag_sha256===bag.sha256,"bag");
  check(typeof doc.created_utc==="string"&&doc.created_utc.length===24&&
   Number.isFinite(Date.parse(doc.created_utc))&&new Date(doc.created_utc).toISOString()===doc.created_utc);
  check(Array.isArray(doc.items)&&doc.items.length===source.length);
  return {schema,bag_sha256:bag.sha256,created_utc:doc.created_utc,summary:text(doc.summary),
   items:source.map(({path,sha256},i)=>{
    const row=doc.items[i];
    check(exact(row,["path","sha256","status","note"]),"format",i);
    check(row.path===path&&row.sha256===sha256,"bag",i);
    return {path,sha256,...decision(row,i)}
   })}
 }
 function parse(bag,raw){
  check(typeof raw==="string");
  check(raw.length<=limit&&new TextEncoder().encode(raw).length<=limit,"limit");
  let value;
  try{value=parseJSON(raw.replace(/^\ufeff/,""))}catch{check(false)}
  return validate(bag,value)
 }
 function compare(bag,first,second=null){
  const a=validate(bag,first),b=second===null?bag.review:validate(bag,second);
  return a.items.map((row,i)=>{
   const left=decision(row,i),right=decision(b.items[i],i);
   const state=left.status==="pending"||right.status==="pending"?"pending":
    left.status===right.status?"same":"different";
   return {path:row.path,first:left,second:right,state}
  })
 }
 // Quote only structured table snapshots. No nested ZIPs, PDF rendering,
 // code execution or automatic calculation on imported evidence.
 function calculation(bag,row,t){
  if(!row.path.endsWith(".json"))return [];
  const raw=bag.files?.get(row.path);
  if(!raw||raw.length>2*1024*1024)return [];
  let d;
  try{d=parseJSON(new TextDecoder("utf-8",{fatal:true}).decode(raw))}catch{return []}
  if(!object(d))return [];
  const demo=d.demo===true&&d.row==="Glider"&&d.operation==="mean";
  const blind=d.schema==="blind-review/1";
  if(!demo&&!blind&&!(d.position&&digest(d.sha256)))return [];
  const x=demo?{op:d.operation,inputs:d.inputs,expected:d.reported,value:d.recomputed}:d.result;
  const methods={mean:t("等权均值","Arithmetic mean"),sum:t("求和","Sum"),
   difference:"B − A",percent_change:"100 × (B / A − 1) %",percent_of:"100 × B / A %"};
  const number=n=>Number.isFinite(n)||typeof n==="string"&&n.length<=80&&/^[+−-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(n);
  if(!x||typeof x.op!=="string"||!Object.hasOwn(methods,x.op)||!Array.isArray(x.inputs)||
   x.inputs.length<2||x.inputs.length>40||(!["mean","sum"].includes(x.op)&&x.inputs.length!==2)||
   !x.inputs.every(number)||!number(x.value)||!number(x.expected))return [];
  const unit=i=>x.units?.[i]==="%"?"%":"";
  const last=unit(x.inputs.length),op=methods[x.op];
  const out=[t("复算记录摘录","Calculation as recorded")+"    "+op+"    "+
   x.inputs.map((n,i)=>n+unit(i)).join(", "),
   t("计算值","Computed")+"    "+x.value+last+"    "+t("报告值","Reported")+"    "+x.expected+last];
  if(Array.isArray(x.positions)&&x.positions.length===x.inputs.length+1&&x.positions.every(p=>
    Array.isArray(p)&&p.length===3&&p.every(n=>Number.isSafeInteger(n)&&n>0)))
   out.push(t("输入位置 → 报告位置","Input cells → reported cell")+"    "+
    x.positions.map(([p,l,c])=>"P"+p+" L"+l+" #"+c).join(" → "));
  if(blind&&typeof d.trace?.provider==="string")
   out.push(t("提案来源","Proposal source")+"    "+line(d.trace.provider).slice(0,80));
  return out
 }
 function report(bag,first,second=null,lang="zh"){
  const rows=compare(bag,first,second),a=first,b=second??bag.review;
  const t=(zh,en)=>lang==="en"?en:zh,blank=t("未填写","Not recorded");
  const origin={file:t("自选文件","Local file"),example:t("含虚构示例","Includes example"),
   snapshot:t("应用快照","App snapshot")};
  const labels={same:t("状态相同","Same status"),different:t("状态不同","Different status"),
   pending:t("待复核","Pending")};
  const count=state=>rows.filter(x=>x.state===state).length;
  const left=t("复核 A","Review A"),right=second===null?t("原包意见","Original review"):t("复核 B","Review B");
  const note=x=>line(x)||blank;
  const out=["BylineScope   /   "+t("逐项复核报告","Item review report"),note(bag.review.title),
   ...(bag.review.includes_examples?[t("含虚构示例","INCLUDES EXAMPLES")]:[]),
   "ZIP SHA-256    "+bag.sha256,
   bag.matched===true?t("整包与提供的摘要一致。","ZIP matches the supplied digest."):
    t("仅核对了包内一致性，未提供外部摘要。","Internal consistency only. No external digest supplied."),
   t("摘要只用于核对字节，复算数据摘自快照。","Digests compare bytes. Calculation details are quoted from snapshots."),
   t("状态相同仅表示双方选择相同，依据可能不同。任一方待复核时，单独计入待复核。",
    "Matching statuses only mean that both selections agree. Reasons may differ. If either review is pending, the item counts as pending."),
   "",t("合计","Total")+"    "+rows.length+"    "+Object.keys(labels).map(k=>labels[k]+" "+count(k)).join("    "),
   t("分歧条目","Items with different statuses")+"    "+(rows.filter(x=>x.state==="different").map(x=>x.path).join(", ")||t("无","None")),
   "",left+"    UTC    "+note(a.created_utc),left+"    "+note(a.summary),
   right+"    UTC    "+note(b.created_utc),right+"    "+note(b.summary)];
  rows.forEach((r,i)=>{
   const item=bag.review.items[i],src=Object.hasOwn(origin,item.origin)?origin[item.origin]:blank;
   out.push("","["+labels[r.state]+"]    "+r.path+"    "+src,
    t("材料","Material")+"    "+note(item.label),
    "SHA-256    "+item.sha256,
    t("来源或定位","Source or location")+"    "+note(item.locator),
    t("原包观察","Original observation")+"    "+note(item.observation),
    ...calculation(bag,item,t));
   for(const [name,d] of [[left,r.first],[right,r.second]])
    out.push(name+"    "+t(...states[d.status]),t("依据","Reason")+"    "+note(d.note))
  });
  return out.join("\n")+"\n"
 }
 return Object.freeze({make,parse,compare,report})
})();
if(typeof module!=="undefined")module.exports=SecondReview;
