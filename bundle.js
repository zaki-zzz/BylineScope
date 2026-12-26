"use strict";
// Build a local, complete BagIt 1.0 bag. Inputs are bytes, never executable code.
const BylineBag=(()=>{
 const extensions="json txt csv pdf png jpg jpeg bib ris md zip".split(" ");
 const limit=64*1024*1024,max=24;
 const states={pending:"待复核",confirmed:"已确认该项事实",uncertain:"存疑",excluded:"已排除该项疑点"};
 const sources={example:"含虚构示例",snapshot:"应用快照",file:"自选文件，来源待核实"};
 const bytes=s=>new TextEncoder().encode(s);
 async function hash(data){
  if(!globalThis.crypto?.subtle)throw Error("请使用新版浏览器在本机打开，启用 SHA-256。");
  const raw=await globalThis.crypto.subtle.digest("SHA-256",data);
  return Array.from(new Uint8Array(raw),b=>b.toString(16).padStart(2,"0")).join("")
 }
 function extension(name){
  const ext=/\.([a-z]+)$/i.exec(name)?.[1].toLowerCase();
  if(!extensions.includes(ext))throw Error("请检查文件类型，支持 "+extensions.join("、")+"。");
  return ext
 }
 function check(list){
  if(!list.length||list.length>max)throw Error("请选择 1 至 24 份材料。");
  if(list.some(x=>!Number.isSafeInteger(x.size)||x.size<=0))throw Error("不能加入空文件。");
  const size=list.reduce((n,x)=>n+x.size,0);
  if(size>limit)throw Error("材料合计超过 64 MiB，请分开导出。");
  return size
 }
 function example(data,ext){
  if(ext!=="json"||data.length>4*1024*1024)return false;
  try{
   const d=JSON.parse(new TextDecoder().decode(data));
   return d?.demo===true||d?.synthetic===true||d?.source==="synthetic"||d?.catalog?.synthetic===true||d?.includes_examples===true
  }catch{return false}
 }
 function text(s,n){
  return String(s??"").replace(/[\u0000-\u001F\u007F-\u009F\u2028\u2029\u202a-\u202e\u2066-\u2069]+/g," ").trim().slice(0,n)
 }
 // Only describe snapshots emitted by this app. Do not infer claims from uploaded text.
 function describe(label,d){
  let id="",locator="",observation="";
  if(d.schema==="authorship/1"){
   id=d.facts.title||"署名证据";locator=d.facts.doi||d.facts.pdf?.sha256||d.facts.tex?.sha256||"";
   observation="署名 "+d.facts.summary.authors+" 人，角色依据 "+d.facts.summary.entries+" 条，来源名单差异 "+d.facts.summary.differences+" 类。"
  }else if(d.schema==="blind-review/1"){
   id=d.trace.provider+" · "+d.trace.ticket.slice(0,12);locator="P"+d.target[0]+" L"+d.target[1]+" #"+d.target[2];
   observation=d.result?"盲选 "+d.result.op+"，本机计算 "+d.result.value+"，报告值 "+d.result.expected+"。请核对列含义与单位。":"本次没有提出公式。"
  }else if(d.schema==="paragraph-review/1"){
   id=d.generated;locator=[d.left.locator,d.right.locator].filter(Boolean).join(" / ");
   observation="共 "+d.pairs.length+" 对候选段落，已记录人工意见 "+d.pairs.filter(x=>x.review.note||x.review.state!=="pending").length+" 对。"
  }else if(d.schema==="cite-map/1"){
   id=d.generated;locator=d.source.locator;observation="引文定位记录 "+d.summary.total+" 条，唯一对应 "+d.summary.linked+" 条。请核对编号和原始上下文。"
  }else if(d.schema==="baseline-check/1"){
   id=d.generated;locator=d.locator;observation=d.reason
  }else if(d.schema==="metric-check/1"){
   id=d.generated;locator=d.locator;
   const s=d.summary;
   observation="共 "+s.total+" 行，所选口径下区间不相容 "+s.outside+" 行，未计算 "+(s.invalid+s.undefined+s.skipped)+" 行。"
  }else if(d.schema==="figure-pair/1"){
   id=d.pair;locator=[d.left.locator,d.right.locator].filter(Boolean).join(" / ");
   observation=d.observation
  }else if(d.schema==="figure-batch/1"){
   id=d.generated;observation="共 "+d.pairs.length+" 对图像，其中 "+d.pairs.filter(p=>p.match.status==="candidate").length+" 对需进一步比对。"
  }else if(d.schema==="artifact/1"){
   id=d.name;locator=d.url||d.name;
   const timing={after:"晚",before:"早"}[d.relation];
   if(timing&&Number.isFinite(d.days))observation="平台记录的创建日期比填写的录用日"+timing+" "+Math.abs(d.days)+" 天。创建日期不代表代码写作时间。";
   else if(d.relation==="same_day")observation="平台记录的创建日期与填写的录用日为同一天。";
   else observation=d.state==="metadata"?"已取得仓库记录，日期对照条件不完整。":"未取得可核对的仓库记录。"
  }else if(d.schema==="works/1"){
   id=d.profile;locator=d.pid;observation="此范围有 "+d.works.length+" 条署名记录。"+(d.partial?"档案不完整。":"")
  }else if(d.schema==="cv-diff/1"){
   id=d.catalog.profile;locator=d.catalog.pid;observation="对照 "+d.rows.length+" 条，字段有差异 "+d.summary.different+" 条，需选择候选 "+d.summary.candidate+" 条。"
  }else if(d.schema==="references/1"){
   id=d.checked_at;observation="本批有 "+d.rows.length+" 条参考文献，发起 "+d.summary.requests+" 次查询。"
  }else if(label==="批量核对"){
   id=d.generated;observation="已核对 "+d.summary.checked+" 篇，其中 "+d.summary.updated_works+" 篇有出版更新。"
  }else if(label==="版本比对"){
   id=d.base;locator=d.target?.url||d.first?.url||d.base;
   observation=d.diff?"比较首版与目标版的署名文本，缩写和同名需核对原文。":"版本信息不足，未完成署名比对。"
  }else if(label==="表格复算"){
   id=d.sha256.slice(0,10);locator="第 "+d.page+" 页，第 "+d.position.line+" 行，第 "+d.position.cell+" 个数字";
   observation="报告值 "+d.result.value+"，所选算式复算值 "+d.result.expected+"。"+(d.selection==="local"?"本机取数。":"模型辅助选点。")
  }else if(d.demo&&d.row==="Glider"){
   locator="第 1 页，Glider 行";observation="报告值 4.8，2 和 6 的等权均值为 4.0。"
  }
  return {label:text(label+(id?" · "+id:""),100),locator:text(locator,500),observation:text(observation,500)}
 }
 function report(doc){
  const lines=["BylineScope   /   复核记录 · Review record",doc.title,
   doc.includes_examples?"含虚构示例 / INCLUDES SYNTHETIC MATERIAL":"材料来源请逐项核对 / Check each source",
   "打包时间（本机时钟 UTC）  "+doc.created_utc,
   "人工小结  "+(doc.summary||"未填写"),"",
   "状态仅指记录的具体事实。文件摘要用于比对字节，不能证明来源、首次出现时间或结论。",
   "Digests compare bytes. Review decisions refer to individual observations only."];
  for(const x of doc.items)lines.push("",x.path+"   "+x.label+"   ["+sources[x.origin]+"]",
    "加入时间 UTC  "+x.added_utc,"来源或定位  "+(x.locator||"未填写"),
    "快照摘要  "+(x.observation||"查看原始材料"),"人工复核  "+states[x.status],"依据  "+(x.note||"未填写"),"SHA-256  "+x.sha256);
  return lines.join("\n")+"\n"
 }
 async function manifest(files){
  const entries=Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0);
  return bytes((await Promise.all(entries.map(async ([k,v])=>(await hash(v))+"  "+k+"\n"))).join(""))
 }
 async function build(input,title,summary,zip=fflate.zipSync,now=new Date()){
  check(input.map(x=>({size:x.data?.length})));
  const items=[],payload={};
  for(const source of input){
   const {data,ext,status}=source;
   if(!(data instanceof Uint8Array)||!extensions.includes(ext)||!Object.hasOwn(states,status)||!Object.hasOwn(sources,source.origin))
    throw Error("不支持的材料或复核状态。");
   const path="data/items/"+String(items.length+1).padStart(3,"0")+"."+ext;
   const note=text(source.note,1500);
   if(status!=="pending"&&!note)throw Error("请为第 "+(items.length+1)+" 项补充人工复核依据。");
   const origin=example(data,ext)?"example":source.origin;
   payload[path]=data;
   items.push({path,bytes:data.length,sha256:await hash(data),origin,label:text(source.label,100)||"材料 "+(items.length+1),
    added_utc:new Date(source.added).toISOString(),locator:text(source.locator,500),observation:text(source.observation,500),status,note})
  }
  const review={schema:"bylinescope-bag/1",created_utc:now.toISOString(),title:text(title,120)||"本地复核记录",
   includes_examples:items.some(i=>i.origin==="example"),summary:text(summary,2000),items};
  payload["data/review.json"]=bytes(JSON.stringify(review,null,2)+"\n");
  payload["data/report.txt"]=bytes(report(review));
  const size=Object.values(payload).reduce((n,b)=>n+b.length,0);
  const tags={
   "bagit.txt":bytes("BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n"),
   "bag-info.txt":bytes("Bagging-Date: "+review.created_utc.slice(0,10)+"\nPayload-Oxum: "+size+"."+Object.keys(payload).length+"\n"),
   "manifest-sha256.txt":await manifest(payload)
  };
  tags["tagmanifest-sha256.txt"]=await manifest(tags);
  // Actual capture times live in the report.
  const archive=zip({...tags,...payload},{level:0,mtime:new Date(2000,0,1)});
  return {archive,sha256:await hash(archive),review}
 }
 return {states,sources,extensions,extension,check,hash,build,bytes,example,describe,max,limit,report}
})();
if(typeof module!=="undefined")module.exports=BylineBag;
