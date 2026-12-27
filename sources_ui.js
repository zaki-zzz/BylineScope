"use strict";
(()=>{
 const panel=$("localSources"),summary=panel.querySelector("summary");
 const english=()=>document.documentElement.dataset.guide==="en";
 const label=(a,b)=>english()?b:a;
 const content=node("div"),access=node("div"),notice=node("div");
 const file=node("input"),original=node("input"),key=node("input"),mail=node("input");
 const config=node("p","","caption"),status=node("p","","caption"),findings=node("div");
 let index=null,serial=0,progress=null,problem="",credentialState=null,accessError=false;
 let busy=false,match=null;
 const controls=[];
 function caption(tag,zh,en,cls=""){
  const item=node(tag,"",cls);
  controls.push(()=>{item.textContent=label(zh,en)});
  return item
 }
 function button(zh,en,handler,cls=""){
  const item=caption("button",zh,en,cls);
  item.type="button";item.onclick=handler;return item
 }
 function field(item,zh,en){
  const line=node("label"),title=caption("span",zh,en);
  line.append(title," ",item);
  return line
 }
 function row(...items){
  const line=node("div","","row");line.append(...items);return line
 }
 function reportCredentials(){
  if(!live){config.textContent=label("启动本机服务后可配置在线查询。","Start the local service to configure online lookups.");return}
  if(accessError){config.textContent=label("未更新，请检查密钥格式、邮箱或本机服务。","Settings unchanged. Check the input format and local service.");return}
  if(!credentialState)return;
  config.textContent="OpenAlex · "+(credentialState.openalex?label("已配置","Configured"):label("基础查询","Basic access"))+
   " / Crossref · "+(credentialState.crossref?label("已配置","Configured"):label("基础查询","Basic access"))
 }
 async function configure(action){
  if(!live||busy)return;
  busy=true;access.inert=true;
  const obj=action==="apply"?{action,openalex:key.value.trim(),crossref:mail.value.trim()}:{action};
  if(action!=="status"){key.value="";mail.value=""}
  try{
   const r=await fetch("/api/providers",{method:"POST",headers:{"Content-Type":"application/json","X-Study":"1"},
    body:JSON.stringify(obj),redirect:"error",cache:"no-store"});
   if(!r.ok)throw Error("config");
   credentialState=await r.json();accessError=false
  }catch{accessError=true}
  finally{access.inert=false;busy=false;reportCredentials()}
 }
 key.type="password";key.autocomplete="off";key.maxLength=256;key.spellcheck=false;
 mail.type="email";mail.autocomplete="off";mail.maxLength=254;mail.spellcheck=false;
 access.append(caption("h2","在线来源（选填）","Online sources (optional)"),
  caption("p","本机服务仅在内存中保存设置。重启后清除，或从专用环境变量读取。应用会替换两项，留空表示停用。仅向对应服务发送。配置状态不验证密钥有效性。",
   "The local service keeps settings in memory. On restart it reads dedicated environment variables if set. Apply replaces both fields. Blank disables a field. Values go only to their provider. Configured means present, validity unchecked.","caption"),
  row(field(key,"OpenAlex 密钥","OpenAlex key"),field(mail,"Crossref 联系邮箱","Crossref contact email"),
   button("应用到本次会话","Apply for this session",()=>configure("apply")),
   button("清除两项","Clear both",()=>configure("clear"))));
 access.hidden=!live;
 panel.addEventListener("toggle",()=>{if(panel.open&&live&&!credentialState)configure("status")});
 const types={"Retraction":"撤稿","Correction":"更正","Expression of concern":"关注声明","Reinstatement":"恢复"};
 function show(){
  status.replaceChildren();findings.replaceChildren();
  if(progress!==null)status.append(label("已解析记录 ","Records parsed ")+progress);
  if(problem){
   const msg=problem==="loss"?label("新版丢失超过 5% 的已索引 DOI，已保留旧版。","More than 5% of existing DOIs would be lost. Previous index retained."):
    problem==="doi"?label("请输入有效的原论文 DOI。","Enter a valid original DOI."):
    label("导入失败。请检查 UTF-8 编码、列名、记录内容和文件大小。","Import failed. Check UTF-8, columns, records and file size.");
   status.append(node("p",msg))
  }
  lookup.disabled=!index||progress!==null;
  demo.disabled=!!index||progress!==null;
  clear.disabled=!index&&progress===null;
  if(!index)return;
  if(index.synthetic)status.append(node("b",label("虚构示例 · 仅演示更新类型","Synthetic example · Notice types only")));
  const fields=[
   [label("记录","Rows"),index.total],[label("原文 DOI","Original DOIs"),index.records.size],
   [label("缺原文 DOI","Missing originals"),index.missing],[label("原文 DOI 无效","Invalid originals"),index.malformed],
   [label("已索引记录缺有效通知 DOI","Indexed rows without a valid notice DOI"),index.noNotice],
   [label("旧版未保留 DOI","Previous DOIs lost"),index.lost]];
  status.append(node("p",fields.map(([k,v])=>k+" "+v).join(" · ")),node("p","SHA-256 "+index.sha256));
  if(!match)return;
  findings.append(node("b",match.original));
  if(!match.events.length)findings.append(node("p",label("本索引未查到记录。缺失不能证明没有更新。","No record in this index. Other updates may exist.")));
  for(const event of match.events.slice(0,100)){
   const line=node("p",(english()?event.kind:types[event.kind])+" · #"+event.id+" · "+(event.date||"—")+" · ");
   line.append(index.synthetic&&event.notice?event.notice:event.notice?link("https://doi.org/"+encodeURIComponent(event.notice).replaceAll("%2F","/"),event.notice):
    label("未查到通知 DOI","Notice DOI unavailable"));
   findings.append(line)
  }
  if(match.events.length>100)findings.append(node("p",label("仅展示前 100 条。","Showing the first 100 records.")))
 }
 async function importFile(synthetic=false){
  const f=synthetic?new Blob([LocalNotices.example]):file.files[0];if(!f)return;
  file.value="";
  const seq=++serial;
  progress=0;problem="";match=null;show();
  try{
   if(f.size>LocalNotices.limit)throw Error("size");
   const bytes=await f.arrayBuffer();
   if(seq!==serial)return;
   const next=await LocalNotices.build(bytes,index?.synthetic?null:index,async n=>{
    if(seq!==serial)throw Error("cancelled");
    progress=n;show();
    await new Promise(resolve=>setTimeout(resolve,0))
   });
   if(seq===serial){
    index={...next,synthetic};
    if(synthetic){
     original.value="10.1234/example";
     match=LocalNotices.lookup(index,original.value)
    }else original.value=""
   }
  }catch(e){if(seq===serial)problem=e.message==="loss"?"loss":"invalid"}
  finally{if(seq===serial){progress=null;show()}}
 }
 file.type="file";file.accept=".csv,text/csv";file.onchange=()=>importFile();
 const demo=button("载入虚构示例","Try synthetic example",()=>importFile(true));
 original.type="text";original.maxLength=550;original.placeholder="10.1234/example";original.autocomplete="off";
 original.oninput=()=>{match=null;problem="";show()};
 const lookup=button("查本地索引","Check local index",()=>{
  problem="";match=null;
  try{match=LocalNotices.lookup(index,original.value)}catch{problem="doi"}
  show()
 },"go");
 original.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();lookup.click()}};
 const clear=button("清除索引","Clear index",()=>{
  serial++;progress=null;index=null;match=null;problem="";file.value="";original.value="";show()
 });
 status.setAttribute("role","status");findings.setAttribute("aria-live","polite");config.setAttribute("role","status");
 notice.append(caption("h2","离线核对出版更新","Check publication updates offline"),
  caption("p","导入 UTF-8 CSV，最大 160 MiB。文件只在本页解析，关闭即清除。按原文 DOI 显示记录，请查阅通知判断当前状态。",
   "Import a UTF-8 CSV up to 160 MiB. It stays in this tab until closed. Look up the original DOI and read the notices to establish current status.","caption"),
  link("https://gitlab.com/crossref/retraction-watch-data","Crossref · Retraction Watch CSV ↗"),
  row(field(file,"选择 CSV","Choose CSV"),demo,clear),status,
  row(field(original,"原论文 DOI","Original paper DOI"),lookup),findings);
 content.append(notice,access,config);panel.append(content);
 function draw(){
  summary.textContent=label("数据源与离线通告","Data sources and offline notices");
  for(const render of controls)render();
  reportCredentials();show()
 }
 document.addEventListener("guidechange",draw);draw()
})();
