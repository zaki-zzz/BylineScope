"use strict";
(()=>{
 const panel=$("bundlePanel"),root=node("section"),enter=node("button");
 root.id="receive58";enter.id="receiveOpen";enter.type="button";
 ($("bundleHead")||panel).append(enter);
 panel.prepend(root);
 const language=()=>document.documentElement.dataset.guide==="en"?"en":"zh";
 const t=(zh,en)=>language()==="en"?en:zh;
 const label=status=>language()==="en"?({pending:"To review",confirmed:"Fact checked",excluded:"Concern resolved",uncertain:"Uncertain"})[status]:BylineBag.states[status];
 const el=(tag,key="",cls="")=>{const v=node(tag,"",cls);if(key)v.id="rv"+key;return v};
 function button(id,text,onClick,cls=""){
  const b=el("button",id,cls);b.type="button";b.textContent=text;b.onclick=onClick;return b
 }
 function field(text,control){const l=node("label",text);l.append(control);return l}
 function write(name,data){save46(name+".json",JSON.stringify(data,null,2)+"\n","application/json;charset=utf-8")}
 function picker(key,accept,run){
  const input=el("input",key);input.type="file";input.accept=accept;input.hidden=true;
  input.onchange=()=>{const f=input.files[0];input.value="";if(f)run(f)};
  return input
 }
 const notice=el("p","Status");notice.setAttribute("role","status");
 function say(message="",failed=false){notice.textContent=message;notice.className=failed?"rvError":"rvInfo"}
 function error(e){
  const messages={
   zip:t("请选择 BylineScope 导出的原始证据包 ZIP。","Choose an original BylineScope evidence ZIP."),
   receipt:t("外部摘要不一致或格式错误。未打开该文件。","The external digest differs or is invalid. File not opened."),
   limit:t("文件、条数或文字超过限制。","File, entry or text limit exceeded."),
   manifest:t("清单或打包信息不完整。","Manifest or packing information is incomplete."),
   review:t("材料目录或报告内容不匹配。","Item index or report does not match."),
   checksum:t("文件校验失败。请重新取得原包。","File check failed. Obtain a fresh copy."),
   bag:t("这份回执与当前 ZIP 或材料编号不符。","This sheet belongs to another ZIP or item."),
   note:t("请为已选状态填写复核依据。","Give a reason for each decision."),
   format:t("无法读取这份复核回执。","Invalid review sheet.")
  };
  const msg=Object.hasOwn(messages,e?.code)?messages[e.code]:t("读取失败。请检查文件和浏览器。","Read failed. Check your file and browser.");
  say(msg,true);notice.scrollIntoView({block:"center"})
 }
 const title=el("div","","rvTitle"),intro=el("div","Start"),body=el("div","Body");
 root.append(title,intro,notice,body);
 let bag=null,entries=[],summary="",index=0,peer=null,compare=false,changed=false,busy=false,sheetCache=null;
 let mapOpen=false,mapModel=null;
 const key=()=>bag.sha256.slice(0,12);
 function drop(){
  if((changed||entries.some(r=>r.work?.text||r.work?.raw))&&!confirm(t("关闭当前记录？请先下载需要保留的回执和任务。","Close this review? Download any notes and tasks you want to keep first.")))return;
  mapOpen=false;mapModel=null;bag=null;entries=[];index=0;summary="";peer=null;compare=false;changed=false;sheetCache=null;
  collection.replaceChildren();detail.replaceChildren();comparison.replaceChildren();say();draw()
 }
 async function demo(){
  const a={demo:true,page:1,row:"Glider",operation:"mean",inputs:[2,6],reported:4.8,recomputed:4};
  const now=Date.parse("2026-01-05T08:00:00Z");
  return BylineBag.build([
   {data:BylineBag.bytes(JSON.stringify(a,null,2)),ext:"json",label:"Glider · Table 2",added:now,origin:"example",
    locator:"Table 2 / Glider",observation:"2, 6 → 4.8　·　equal weights?",status:"uncertain",
    note:"表中未注明权重。 / Weights are missing in the table."},
   {data:BylineBag.bytes("Glider · Appendix A\nRun A = 2 (weight 0.30)\nRun B = 6 (weight 0.70)\nReported score = 4.8\n"),
    ext:"txt",label:"Glider · Appendix A",added:now,origin:"example",locator:"Appendix A / L2–4",
    observation:"Run A × 0.30 + Run B × 0.70",status:"confirmed",
    note:"2 × 0.30 + 6 × 0.70 = 4.8"}
  ],"Glider　／　Synthetic example","",fflate.zipSync,new Date(now))
 }
 async function lock(fn){
  if(busy)return;
  try{busy=true;root.inert=true;say();await fn()}catch(e){error(e)}
  finally{root.inert=false;busy=false}
 }
 async function open(file,digest,showMap=false){
  await lock(async()=>{
   say(t("正在本机检查 ZIP、报告和逐项清单…","Checking the ZIP, reports and item manifests locally…"));
   if(file&&(!file.size||file.size>67*1024*1024))throw {code:"limit"};
   if(digest&&!/^([a-f0-9]{64})(?:[ \t]+\*?[^\r\n]+)?$/i.test(digest))throw {code:"receipt"};
   const data=file?new Uint8Array(await file.arrayBuffer()):(showMap?await EvidenceMap.sample(fflate.zipSync):await demo()).archive;
   const received=await ReceivedBag.open(data,digest.slice(0,64));
   bag={...received,sample:!file,archive:file?null:data};
   mapOpen=showMap;mapModel=null;
   entries=bag.review.items.map(()=>({status:"pending",note:""}));say();draw()
  })
 }
 function opening(){
  const card=el("div","","rvOpen"),controls=el("div","","rvRow");
  const file=el("input","Zip"),digest=el("input","Digest");
  file.type="file";file.accept=".zip";
  digest.type="text";digest.autocomplete="off";digest.spellcheck=false;digest.maxLength=512;
  digest.placeholder=t("可粘贴摘要文件的一整行","Paste the receipt line or 64 hex digits");
  file.onchange=digest.oninput=()=>say();
  const run=()=>file.files.length?open(file.files[0],digest.value.trim()):say(t("请先选择证据包。","Choose an evidence bundle first."),true);
  controls.append(button("CheckZip",t("校验并打开","Check and open"),run,"go"),
   button("Demo",t("试用虚构示例","Try example"),()=>open(null,"")),
   button("MapDemo",t("试用证据关系图","Try evidence map"),()=>open(null,"",true)));
  card.append(field(t("原始证据包　·　ZIP，最大 67 MiB","Original evidence ZIP　·　up to 67 MiB"),file),
   field(t("独立取得的 SHA-256　·　选填","Independent SHA-256　·　optional"),digest));
  intro.append(card,controls,node("p",t(
   "不填摘要时只检查内部一致性。校验不证明文件来源或内容真实。打开和写回执都在本机进行。",
   "Without a receipt, checks cover internal consistency only. They cannot establish origin or accuracy. Files and notes stay here."),"caption"))
 }
 function dirty(){sheetCache=null;changed=true;comparison.replaceChildren();compare=false;say()}
 const collection=el("div","Collection"),detail=el("div","Detail"),comparison=el("div","Comparison");
 function sidebar(){
  collection.replaceChildren();
  const total=entries.length,done=entries.filter(x=>x.status!=="pending"&&x.note.trim()).length;
  collection.append(node("small",t("已填依据","With reasons")+" "+done+" / "+total));
  bag.review.items.forEach((x,i)=>{
   const b=button("", "",()=>{index=i;sidebar();itemView();detail.focus()},"rvItem");
   b.dataset.pos=i;b.setAttribute("aria-pressed",String(i===index));
   b.append(node("strong","#"+(i+1)+" "+x.label),
    node("span",label(entries[i].status)+(entries[i].status!=="pending"&&!entries[i].note.trim()?t(" · 缺依据"," · reason needed"):"")));
   collection.append(b)
  })
 }
 function itemView(){
  const item=entries[index],row=bag.review.items[index],raw=bag.files.get(row.path);
  detail.replaceChildren();detail.tabIndex=-1;
  const head=el("div","","rvBetween"),ext=row.path.split(".").at(-1);
  head.append(node("small",t("材料","ITEM")+"　"+(index+1)+" / "+entries.length+"　·　"+ext.toUpperCase()+"　·　"+raw.length+" B"),
   button("Attachment",t("另存附件","Save attachment"),()=>{
    save46(row.path.split("/").at(-1),new Blob([raw],{type:"application/octet-stream"}))
   }));
  detail.append(head,node("h2",row.label),node("p",row.locator||row.path,"caption"));
  const details=node("details");
  details.append(node("summary",t("材料编号和摘要","Item ID and digest")),node("code",row.path+" · "+row.sha256));
  detail.append(details);
  let preview=null;
  if(/^(txt|md|json|csv|bib|ris)$/.test(ext)){
   const limit=196608;
   preview=el("textarea","Preview");preview.readOnly=true;preview.spellcheck=false;
   preview.value=new TextDecoder().decode(raw.subarray(0,limit));
   preview.rows=Math.min(10,Math.max(4,preview.value.split("\n",12).length));
   preview.setAttribute("aria-label",t("附件原文","Attachment text"));
   detail.append(preview);
   if(raw.length>limit)detail.append(node("p",t("仅显示前 192 KiB。请另存附件查看全文。","Showing the first 192 KiB. Save the attachment for the complete text."),"caption"))
  }else{
   detail.append(node("p",t("二进制文件保持原样。检查来源后再自行另存。PDF 可在本工具的阅读区打开。","Binary file left intact. Check its source before saving. Open PDFs in the local reader."),"caption"))
  }
  const select=el("select","State"),notes=el("textarea","Note");
  for(const k of Object.keys(BylineBag.states))select.add(new Option(label(k),k));
  select.value=item.status;select.onchange=()=>{item.status=select.value;dirty();sidebar()};
  notes.maxLength=2000;notes.rows=3;notes.value=item.note;
  notes.placeholder=t("记录依据、原文位置或需要补充的条件。","Record evidence, location or missing conditions.");
  notes.oninput=()=>{item.note=notes.value;dirty();sidebar()};
  const fields=el("div","","rvPair");
  fields.append(field(t("我的判断","My decision"),select),field(t("我的依据","My reasons"),notes));detail.append(fields);
  const addNote=s=>{
   const v=[notes.value,s].filter(Boolean).join("\n");
   if(v.length>2000)return false;
   notes.value=v;notes.oninput();return true
  };
  reviewQuestion58(detail,{t,item,preview,button,el,field,write,addNote,demo:bag.sample&&index===1})
 }
 function mySheet(){return sheetCache??=SecondReview.make(bag,entries,summary)}
 function checked(fn){
  try{say();fn(mySheet())}catch(e){
   if(e.code==="note"&&Number.isInteger(e.index)){
    index=e.index;sidebar();itemView();$("rvNote").focus()
   }
   error(e)
  }
 }
 function reviewRow(text,entry){
  const line=el("div");
  line.append(node("small",text),node("strong",label(entry.status)),node("p",entry.note||"—"));
  return line
 }
 function showComparison(sheet,scroll=false){
  const rows=SecondReview.compare(bag,sheet,peer),stats={same:0,different:0,pending:0};
  const other=peer||bag.review;
  compare=true;comparison.replaceChildren();
  for(const r of rows)stats[r.state]++;
  const statuses={same:t("选择相同","Same status"),different:t("选择不同","Different"),pending:t("待复核","Pending")};
  const name=peer?t("第二份回执","Other sheet"):t("原包意见","Original record");
  const intro=el("div","","rvBetween"),numbers=el("div","Counts","rvRow");
  intro.append(node("h2",t("对照","Compare")+"　/　"+name),
   button("Hide",t("收起对照","Close comparison"),()=>{comparison.replaceChildren();compare=false}));
  for(const [k,count] of Object.entries(stats))numbers.append(node("b",statuses[k]+"　"+count,"rv-"+k));
  comparison.append(intro,numbers,node("p",t(
   "只对比状态。任一方未决定就列为待复核。请逐项核对依据。",
   "Statuses only. An undecided review on either side counts as pending. Compare the reasons below."),"caption"));
  if(sheet.summary||other.summary){
   comparison.append(node("p",t("我的小结　","My summary　")+(sheet.summary||"—")),node("p",name+"　"+(other.summary||"—")))
  }
  for(const [i,r] of rows.entries()){
   const card=el("article","","rv-"+r.state),row=bag.review.items[i],cols=el("div","","rvSides");
   card.dataset.state=r.state;
   cols.append(reviewRow(t("我的回执","My sheet"),r.first),reviewRow(name,r.second));
   card.append(node("small",statuses[r.state]+"　·　"+r.path),node("h3",row.label));
   if(!peer&&row.observation)card.append(node("p",t("原始观察　","Original observation　")+row.observation));
   card.append(cols,button("",t("回看材料","View item"),()=>{index=i;sidebar();itemView();detail.focus()}));
   comparison.append(card)
  }
  comparison.append(button("Report",t("下载对照报告 TXT","Download report TXT"),()=>checked(first=>{
   save46("compare-"+key()+".txt",SecondReview.report(bag,first,peer,language()),"text/plain;charset=utf-8")
  }),"go"),node("p",t("报告含原始观察、定位和意见，分享前请检查。","Reports include source observations, locations and notes. Review before sharing."),"caption"));
  if(scroll)comparison.scrollIntoView({block:"start"})
 }
 async function importSheet(f,own){
  await lock(async()=>{
   comparison.replaceChildren();compare=false;peer=null;
   if(f.size>512*1024)throw {code:"limit"};
   const sheet=SecondReview.parse(bag,new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer()));
   if(own){
    if((changed||entries.some(x=>x.note||x.status!=="pending")||summary)&&!confirm(t(
     "用这份回执替换我的状态、依据和小结？","Replace my decisions, reasons and summary?")))return;
    entries=sheet.items.map(({status,note},i)=>({status,note,work:entries[i].work}));
    summary=sheet.summary;changed=false;sheetCache=sheet;draw();
    say(t("已恢复我的记录。","My sheet was restored."))
   }else{
    const first=mySheet();peer=sheet;showComparison(first,true)
   }
  })
 }
 function mapView(){
  const toggle=button("",mapOpen?t("收起证据关系图","Hide evidence map"):t("展开证据关系图","Show evidence map"),()=>{
   mapOpen=!mapOpen;draw();$("evToggle").focus()
  });
  toggle.id="evToggle";toggle.setAttribute("aria-expanded",String(mapOpen));
  const row=el("div","","rvRow");
  row.append(toggle);
  body.append(row);
  if(!mapOpen){
   row.append(node("small",t("展开后会看到附件中的复算结果。","Opening reveals replay results from the files.")));
   return
  }
  const host=el("div");host.id="evHost";
  const receipt=el("code");receipt.id="evChecksum";receipt.setAttribute("role","status");
  mapModel??=EvidenceMap.build(bag);
  const download=button("",t("保存关系图 JSON","Save map JSON"),()=>lock(async()=>{
   const bytes=BylineBag.bytes(JSON.stringify(mapModel,null,2)+"\n");
   receipt.textContent="SHA-256　"+await BylineBag.hash(bytes);
   save46("evidence-map-"+key()+".json",new Blob([bytes],{type:"application/json"}))
  }));
  download.id="evDownload";row.append(download);
  body.append(receipt,host);
  EvidenceView.render(host,mapModel,language(),(i,pointer)=>{
   index=i;mapOpen=false;draw();
   if(pointer){
    const path=el("code","Pointer");
    path.textContent=pointer;
    const fragment=ReceivedBag.parseJSON(new TextDecoder("utf-8",{fatal:true}).decode(bag.files.get(bag.review.items[i].path)));
    const value=pointer.slice(1).split("/").reduce((obj,part)=>obj[part],fragment);
    const excerpt=el("pre","Excerpt");
    const fragmentText=JSON.stringify(value,null,2);
    excerpt.textContent=fragmentText.length>2048?fragmentText.slice(0,2048)+"…":fragmentText;
    const focus=el("details","Location");
    focus.append(node("summary",t("图中定位 · 查看片段","Map location · View excerpt")),path,excerpt);
    detail.insertBefore(focus,$("rvPreview"))
   }
   detail.focus();detail.scrollIntoView({block:"nearest"})
  })
 }
 function working(){
  const doc=bag.review,live=el("div","","rvChecked"),top=el("div","","rvBetween");
  top.append(node("strong",bag.matched?t("外部摘要和包内清单均匹配","Receipt and internal checks matched"):
   t("已通过包内校验　·　未提供独立摘要","Internal checks passed　·　no independent digest")),
   button("Close",t("关闭并清除","Close and clear"),drop));
  live.append(top,node("h2",doc.title),node("code","SHA-256　"+bag.sha256));
  if(doc.includes_examples)live.append(node("small",t("含虚构示例","Includes synthetic material")));
  if(bag.sample)live.append(button("ExampleZip",t("保存虚构示例 ZIP","Save sample ZIP"),()=>
   save46("example-"+key()+".zip",new Blob([bag.archive],{type:"application/zip"}))));
  intro.append(live,node("p",t(
   "先查看附件，独立填写依据。原包的意见在点对照后显示，附件本身可能已含他人笔记。",
   "Review the attachments first. Original decisions appear on comparison. Attachments may already contain notes."),"caption"));
  const grid=el("div","","rvGrid");
  grid.append(collection,detail);sidebar();itemView();
  const done=el("div","","rvDone"),notes=el("textarea","Summary");
  notes.maxLength=2000;notes.rows=2;notes.value=summary;
  notes.oninput=()=>{summary=notes.value;dirty()};
  const mine=picker("MineFile",".json",f=>importSheet(f,true)),other=picker("OtherFile",".json",f=>importSheet(f,false));
  const actions=el("div","","rvRow");
  actions.append(button("Save",t("保存我的回执 JSON","Save my sheet JSON"),()=>checked(sheet=>{
   write("review-"+key(),sheet);
   say(t("已请求下载。请确认文件已保存，再关闭页面。","Download requested. Check the file before leaving."))
  }),"go"),button("Mine",t("恢复我的回执","Restore my sheet"),()=>mine.click()),mine,
  button("Compare",t("对照原包意见","Compare with original"),()=>checked(sheet=>{peer=null;showComparison(sheet,true)})),
  button("Other",t("对照另一份回执","Compare another sheet"),()=>other.click()),other);
  done.append(field(t("我的小结　·　选填","My summary　·　optional"),notes),actions,node("p",t(
   "回执只保留材料编号、摘要、状态和你写的内容。保管好原 ZIP。刷新会清空当前页，助手任务另存。",
   "Keep the original ZIP. The sheet includes IDs, digests, decisions and your notes. Save assistant tasks separately. Refreshing clears this page."),"caption"));
  mapView();
  body.append(grid,done,comparison);comparison.replaceChildren();
  if(compare)checked(sheet=>showComparison(sheet))
 }
 function draw(){
  enter.textContent=t("打开收到的证据包 →","Open received bundle →");
  const back=button("Back",t("← 返回打包证据包","← Build bundle"),()=>{location.hash="bundle"});
  const link=node("a",t("复核说明 ↗","Guide ↗"));link.href="REVIEW.md";link.target="_blank";link.rel="noreferrer";
  const nav=el("div","","rvBetween");nav.append(back,link);
  title.replaceChildren(nav,
   node("h1",bag?t("逐项独立复核","Independent evidence review"):t("打开收到的证据包","Open received bundle")));
  intro.replaceChildren();body.replaceChildren();
  if(bag)working();else opening()
 }
 const route=()=>{panel.classList.toggle("rvActive",location.hash==="#receive")};
 enter.onclick=()=>{location.hash="receive"};
 document.addEventListener("guidechange",()=>{
  if(!bag){
   const old=$("rvZip"),d=$("rvDigest").value;
   draw();$("rvDigest").value=d;
   if(old.files.length)$("rvZip").files=old.files
  }else draw();
  say()
 });
 window.addEventListener("hashchange",route);route();draw()
})();
