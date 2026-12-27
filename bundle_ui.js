"use strict";
const bundleButton=(()=>{
 const B=BylineBag,panel=$("bundlePanel"),list=node("div"),status=node("p","","caption");
 const action=do46("导出证据包 ZIP",build,"go"),title=node("input"),summary=node("textarea");
 const count=node("strong"),bar=node("div","","bagBar"),results=node("div"),editor=node("div");
 const choose=node("input"),clear=do46("清空材料",reset),picker=do46("从本机添加",()=>choose.click());
 const sample=do46("加入虚构示例",()=>{try{
  add([snapshot("虚构表格 · Glider",{demo:true,page:1,row:"Glider",operation:"mean",inputs:[2,6],reported:4.8,recomputed:4},true)])
 }catch(e){say(e.message)}});
 const items=[];
 let busy=false;
 const human=n=>n<1024?n+" B":n<1048576?Math.ceil(n/1024)+" KiB":(n/1048576).toFixed(1)+" MiB";
 const labelled=(s,el)=>label46(s,el);
 const stamp=()=>new Date().toISOString();
 function say(s){status.textContent=s}
 function changed(){results.replaceChildren();say("")}
 function disable(val){busy=val;editor.inert=val}
 function details(el,title){
  const box=node("details");box.append(node("summary",title),el);return box
 }
 function snapshot(label,doc,demo){
  const data=B.bytes(JSON.stringify(doc,null,2)+"\n");
  return {data,...B.describe(label,doc),ext:"json",origin:demo||B.example(data,"json")?"example":"snapshot",added:stamp(),status:"pending"}
 }
 function add(batch){
  if(busy)throw Error("正在处理上一批材料。");
  B.check([...items,...batch].map(x=>({size:x.data.length})));
  items.push(...batch);draw();say("本次新增 "+batch.length+" 项，证据包共 "+items.length+" 项。")
 }
 function field(row,key,caption,limit,placeholder){
  const el=node(limit>500?"textarea":"input");el.value=row[key]||"";el.maxLength=limit;
  el.placeholder=placeholder;el.oninput=()=>{row[key]=el.value;changed()};
  return labelled(caption,el)
 }
 function card(row,i){
  const box=node("article"),top=node("div","","bagBar"),fields=node("div","","bagPair"),pick=node("select");
  for(const [v,s] of Object.entries(B.states))pick.add(new Option(s,v));
  pick.value=row.status;pick.onchange=()=>{row.status=pick.value;changed()};
  const badge=node("small","#"+(i+1)+" · "+B.sources[row.origin]+" · "+row.ext.toUpperCase()+" · "+human(row.data.length));
  const remove=do46("移除",()=>{items.splice(i,1);draw()});
  remove.setAttribute("aria-label","移除第 "+(i+1)+" 项");top.append(badge,remove);
  fields.append(field(row,"label","材料说明",100,"例如 表 2 的核对记录"),labelled("人工复核",pick));
  box.append(top);
  if(row.observation)box.append(node("p",row.observation,"bagObservation"));
  if(row.localName)box.append(node("p","本机文件名（不写入清单）　"+row.localName,"caption"));
  if(row.origin==="file"){
   const mark=node("input");mark.type="checkbox";
   mark.onchange=()=>{row.example=mark.checked;changed();update()};
   mark.checked=!!row.example;box.append(labelled("这份材料含有示例数据",mark))
  }
  box.append(fields,field(row,"locator","来源或定位",500,"DOI、版本、网址或页码，可留空"),
   field(row,"note","复核依据",1500,"写下核对的具体字段、原文位置和仍需确认的条件"));
  if(row.ext==="json"||row.ext==="txt"){
   const pre=node("pre");const preview=new TextDecoder().decode(row.data.subarray(0,8192));
   pre.textContent=preview+(row.data.length>8192?"\n… 仅显示前 8 KiB":"");
   box.append(details(pre,"查看材料内容"+(row.ext==="json"?" · JSON":"")))
  }
  list.append(box)
 }
 function update(){
  const n=items.length,example=items.some(r=>r.origin==="example"||r.example);
  $("bundleTab").textContent=(document.documentElement.dataset.guide==="en"?"Bundle":"证据包")+(n?" · "+n:"");
  count.textContent=n+BylineCopy.text(" / 24 项　·　"," / 24 items · ")+human(items.reduce((a,x)=>a+x.data.length,0))+(example?BylineCopy.text("　·　含虚构示例"," · Includes sample"):"");
  action.disabled=!n;clear.disabled=!n&&!summary.value&&!title.value;list.hidden=!n
 }
 function draw(){changed();list.replaceChildren();items.forEach(card);update()}
 function reset(){
  if(!window.confirm("清空本页证据包中的材料、文字与下载记录？已下载的文件和其他页面的内容会保留。"))return;
  items.length=0;title.value=summary.value=choose.value="";draw();say("证据包已清空。")
 }
 choose.type="file";choose.multiple=true;choose.hidden=true;choose.accept=B.extensions.map(x=>"."+x).join(",");
 choose.onchange=async()=>{
  const files=Array.from(choose.files);choose.value="";
  if(!files.length||busy)return;
  disable(true);
  let batch=[];
  try{
   B.check([...items.map(x=>({size:x.data.length})),...files]);
   const extensions=files.map(x=>B.extension(x.name));
   for(const [i,f] of files.entries()){
    const ext=extensions[i],data=new Uint8Array(await f.arrayBuffer());
    if(f.size!==data.length)throw Error("所选文件已变更，请重新选择。");
    batch.push({data,ext,label:"自选材料 "+(items.length+i+1),localName:f.name,status:"pending",
      added:stamp(),origin:B.example(data,ext)?"example":"file"})
   }
  }catch(e){say("本批未加入。"+e.message);return}
  finally{disable(false)}
  add(batch)
 };
 async function build(){
  if(busy)return;
  disable(true);changed();say("正在本机生成校验清单…");
  try{
   const bundle=await B.build(items.map(x=>x.example?{...x,origin:"example"}:x),title.value,summary.value);
   const file="byline-"+(bundle.review.includes_examples?"example-":"")+bundle.sha256.slice(0,12)+".zip";
   const download=()=>save46(file,new Blob([bundle.archive],{type:"application/zip"}));
   const receipt=do46("保存 SHA-256",()=>save46(file+".sha256",bundle.sha256+"  "+file+"\n","text/plain"));
   results.append(node("p",file+"　·　"+human(bundle.archive.length)),node("code",bundle.sha256),
    receipt,do46("再次下载",download),node("p","建议通过另一可信渠道保留或传递摘要。时间来自本机时钟。","caption"));
   say("已生成 "+items.length+" 项材料的 ZIP。请在浏览器中确认保存。");download()
  }catch(e){say("未导出。"+e.message)}
  finally{disable(false)}
 }
 function compare(){
  const form=node("form"),file=node("input"),expected=node("input"),out=node("p");
  const button=node("button","比对摘要");file.type="file";file.accept=".zip";file.required=expected.required=true;
  file.id="bagZip";expected.id="bagDigest";expected.maxLength=256;expected.placeholder="粘贴 64 位 SHA-256";
  out.setAttribute("role","status");
  form.oninput=()=>{out.textContent=""};
  form.onsubmit=async e=>{
   e.preventDefault();
   const f=file.files[0],sha=expected.value.trim().toLowerCase();
   if(!f||!f.size||f.size>67*1024*1024){out.textContent="请选择不超过 67 MiB 的证据包。";return}
   if(!/^[a-f0-9]{64}$/.test(sha)){out.textContent="请填入 64 位十六进制 SHA-256。";return}
   form.inert=true;
   try{
    const digest=await B.hash(await f.arrayBuffer());
    out.textContent=digest===sha?"一致。所选 ZIP 与填写的摘要相符。":"不一致。请检查文件及摘要的来源。"
   }catch{out.textContent="读取失败，请重新选择文件。"}
   finally{form.inert=false}
  };
  form.append(labelled("本机 ZIP",file),labelled("独立取得的摘要",expected),button,out,
   node("p","此处仅比对整个 ZIP。要核对包内材料和清单，可点上方「打开并独立复核」，也可运行 verify_bundle.py。","caption"));
  return details(form,"收到他人的 ZIP？在本机比对摘要")
 }
 title.placeholder="例如 论文修订版 · 表 2";title.maxLength=120;
 summary.placeholder="概括已核对的内容和未解决的问题，可留空";summary.maxLength=2000;
 title.oninput=summary.oninput=()=>{changed();update()};
 status.id="bagStatus";status.setAttribute("role","status");action.id="bagExport";results.id="bagResult";
 choose.id="bagFiles";sample.id="bagDemo";list.id="bagList";clear.id="bagClear";
 bar.append(count,picker,sample,clear,choose);
 const head=node("div","","bagHead");head.id="bundleHead";
 head.append(node("h1","证据包打包与校验"));
 const intro=node("p","汇总各页保存的核对快照或本机附件，导出带 SHA-256 清单的 ZIP（关闭或刷新标签页前请先导出）。");
 const guide=node("a","格式与复核说明 ↗");guide.href="BUNDLE.md";guide.target="_blank";guide.rel="noreferrer";
 editor.append(bar,node("p","最多 24 项、共 64 MiB，文件按原字节打包。请先移除无关个人信息与无权分享的原文。","caption"),
  labelled("记录标题",title),list,labelled("人工小结",summary),action,guide);
 panel.append(head,intro,compare(),editor,status,results);
 document.addEventListener("guidechange",update);
 draw();
 return function button(label,get,demo){
  const control=do46("加入证据包",()=>{
   try{
    add([snapshot(label,get(),demo)]);location.hash="bundle";fromLink();
    panel.scrollIntoView({block:"start"})
   }catch(e){window.alert(e.message)}
  });
  control.classList.add("toBag");return control
 }
})();
